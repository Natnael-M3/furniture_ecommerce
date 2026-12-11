from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.payments.views import (
    ChapaWebhookView,
    PaymentInitializeView,
    PaymentVerifyView,
    PaymentViewSet,
)

router = DefaultRouter()
router.register("list", PaymentViewSet, basename="payment")

urlpatterns = [
    path("initialize/", PaymentInitializeView.as_view(), name="payment-initialize"),
    path("verify/<str:tx_ref>/", PaymentVerifyView.as_view(), name="payment-verify"),
    path("chapa/webhook/", ChapaWebhookView.as_view(), name="chapa-webhook"),
    path("chapa/callback/", ChapaWebhookView.as_view(), name="chapa-callback"),
    path("", include(router.urls)),
]
