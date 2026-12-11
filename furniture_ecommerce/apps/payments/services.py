import hashlib
import hmac
import uuid
from decimal import Decimal
import requests
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.custom_furniture.services import apply_custom_order_payment
from apps.orders.services import cancel_order_and_release_stock, confirm_order_payment
from apps.payments.models import Payment, PaymentAttempt, PaymentWebhookEvent


class ChapaIntegrationError(Exception):
    """Raised when Chapa configuration or API communication fails."""


def _chapa_headers():
    secret = settings.CHAPA_SECRET_KEY
    if not secret:
        raise ChapaIntegrationError("CHAPA_SECRET_KEY is not configured in environment.")
    return {
        "Authorization": f"Bearer {secret}",
        "Content-Type": "application/json",
    }


def _safe_json(response):
    try:
        return response.json()
    except ValueError:
        return {"message": response.text or f"HTTP {response.status_code}"}


def initialize_chapa_payment(
    *,
    customer,
    amount,
    payment_type=Payment.PaymentType.FULL,
    ready_made_order=None,
    custom_order=None,
    return_url=None,
):
    """Create a Payment record and initialize a Chapa checkout session."""
    if bool(ready_made_order) == bool(custom_order):
        raise ValidationError("Payment must target either ready_made_order or custom_order.")

    amount = Decimal(amount).quantize(Decimal("0.01"))
    if amount <= Decimal("0.00"):
        raise ValidationError("Payment amount must be greater than zero.")

    tx_ref = f"CHAPA-{uuid.uuid4().hex[:14].upper()}"
    payment = Payment.objects.create(
        customer=customer,
        ready_made_order=ready_made_order,
        custom_order=custom_order,
        amount=amount,
        currency=settings.DEFAULT_CURRENCY,
        payment_provider=Payment.Provider.CHAPA,
        transaction_reference=tx_ref,
        payment_type=payment_type,
        status=Payment.Status.PENDING,
    )

    first_name = (customer.full_name or "Customer").split()[0]
    last_name = " ".join((customer.full_name or "").split()[1:]) or "Buyer"
    callback_url = f"{settings.BACKEND_BASE_URL}/api/payments/chapa/callback/"
    redirect_url = return_url or f"{settings.FRONTEND_BASE_URL}/?tx_ref={tx_ref}"

    payload = {
        "amount": str(amount),
        "currency": payment.currency,
        "email": customer.email,
        "first_name": first_name,
        "last_name": last_name,
        "phone_number": customer.phone or "0900000000",
        "tx_ref": tx_ref,
        "callback_url": callback_url,
        "return_url": redirect_url,
        "customization": {
            "title": "ND Furniture",
            "description": f"{payment_type} payment {tx_ref}",
        },
    }

    try:
        response = requests.post(
            f"{settings.CHAPA_BASE_URL}/transaction/initialize",
            json=payload,
            headers=_chapa_headers(),
            timeout=20,
        )
    except requests.RequestException as exc:
        raise ChapaIntegrationError(f"Could not reach Chapa API: {exc}") from exc

    data = _safe_json(response)
    attempt_ref = f"ATT-{uuid.uuid4().hex[:10].upper()}"
    PaymentAttempt.objects.create(
        payment=payment,
        attempt_reference=attempt_ref,
        status="INITIALIZED" if response.ok and data.get("status") == "success" else "INIT_FAILED",
        gateway_response=data,
    )

    if not response.ok or data.get("status") != "success":
        msg = data.get("message") or "Failed to initialize Chapa payment."
        raise ChapaIntegrationError(str(msg))

    checkout_url = data.get("data", {}).get("checkout_url", "")
    payment.checkout_url = checkout_url
    payment.save(update_fields=["checkout_url"])
    return payment


@transaction.atomic
def verify_and_apply_chapa_payment(*, tx_ref):
    """Verify a Chapa transaction server-side and apply order/stock updates idempotently."""
    payment = Payment.objects.select_for_update().get(transaction_reference=tx_ref)
    if payment.status == Payment.Status.SUCCESS:
        return payment

    try:
        response = requests.get(
            f"{settings.CHAPA_BASE_URL}/transaction/verify/{tx_ref}",
            headers=_chapa_headers(),
            timeout=20,
        )
    except requests.RequestException as exc:
        raise ChapaIntegrationError(f"Could not reach Chapa verify API: {exc}") from exc

    data = _safe_json(response)
    tx_data = data.get("data") or {}
    verified_status = str(tx_data.get("status", "")).lower()
    verified_amount = Decimal(str(tx_data.get("amount") or "0.00")).quantize(Decimal("0.01"))
    verified_currency = tx_data.get("currency", "")

    PaymentAttempt.objects.create(
        payment=payment,
        attempt_reference=f"VER-{uuid.uuid4().hex[:10].upper()}",
        status=verified_status.upper() or "VERIFY_FAILED",
        gateway_response=data,
    )

    if (
        response.ok
        and data.get("status") == "success"
        and verified_status == "success"
        and verified_amount == payment.amount
        and verified_currency == payment.currency
    ):
        payment.status = Payment.Status.SUCCESS
        payment.paid_at = timezone.now()
        payment.save(update_fields=["status", "paid_at"])

        if payment.ready_made_order_id:
            confirm_order_payment(order_id=payment.ready_made_order_id, user=payment.customer)
        elif payment.custom_order_id:
            apply_custom_order_payment(
                custom_order_id=payment.custom_order_id, amount=payment.amount
            )
    elif verified_status in {"failed", "cancelled"}:
        payment.status = Payment.Status.FAILED
        payment.save(update_fields=["status"])
        if payment.ready_made_order_id:
            cancel_order_and_release_stock(
                order_id=payment.ready_made_order_id, user=payment.customer
            )

    return payment


def verify_chapa_webhook_signature(
    raw_body: bytes, chapa_signature: str = "", x_chapa_signature: str = ""
) -> bool:
    """Validate Chapa webhook signature when CHAPA_WEBHOOK_SECRET is configured."""
    secret = settings.CHAPA_WEBHOOK_SECRET
    if not secret:
        return False
    if chapa_signature:
        expected_body = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
        if hmac.compare_digest(expected_body, chapa_signature):
            return True
    if x_chapa_signature:
        expected_secret = hmac.new(
            secret.encode("utf-8"), secret.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        if hmac.compare_digest(expected_secret, x_chapa_signature):
            return True
    return False


@transaction.atomic
def process_webhook_event(*, event_reference, payload):
    """Record webhook idempotently and trigger server-side verification."""
    event, _ = PaymentWebhookEvent.objects.get_or_create(
        event_reference=event_reference,
        defaults={"payload": payload, "processed": False},
    )
    if event.processed:
        return event

    tx_ref = payload.get("tx_ref") or payload.get("trx_ref")
    if tx_ref:
        verify_and_apply_chapa_payment(tx_ref=tx_ref)
        event.processed = True
        event.save(update_fields=["processed"])
    return event
