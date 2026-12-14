from datetime import date, timedelta
from decimal import Decimal
from io import BytesIO
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError
from django.test import override_settings
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from apps.catalog.models import (
    AttributeValue,
    Category,
    Product,
    ProductAttribute,
    ProductVariant,
    VariantAttributeValue,
)
from apps.custom_furniture.models import CustomDesign, CustomOrder
from apps.finance.models import ExpenseCategory, OperatingExpense
from apps.finance.services import calculate_financial_report
from apps.inventory.models import Inventory
from apps.manufacturing.services import record_manufacturing_batch
from apps.orders.models import Order
from apps.payments.models import Payment
from apps.purchasing.models import Purchase, PurchaseItem, Supplier

User = get_user_model()


class FurniturePlatformBusinessRuleTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="admin@test.et",
            password="Password123!",
            full_name="Admin User",
        )
        self.customer = User.objects.create_user(
            email="buyer@test.et",
            password="Password123!",
            full_name="Buyer User",
            phone="+251911111111",
        )
        self.seating = Category.objects.create(name="Seating")
        self.sofas = Category.objects.create(name="Sofas", parent_category=self.seating)
        self.product = Product.objects.create(
            name="Grey Sofa",
            category=self.sofas,
            product_code="SOFA-001",
            is_featured=True,
        )
        size_attr = ProductAttribute.objects.create(product=self.product, name="Size")
        large_val = AttributeValue.objects.create(attribute=size_attr, value="Large")
        self.variant = ProductVariant.objects.create(
            product=self.product,
            sku="SOFA-001-LG",
            selling_price=Decimal("48000.00"),
        )
        VariantAttributeValue.objects.create(variant=self.variant, attribute_value=large_val)
        self.inventory = Inventory.objects.create(
            variant=self.variant,
            quantity_on_hand=0,
            quantity_reserved=0,
            average_unit_cost=Decimal("0.00"),
            reorder_level=2,
        )

    def test_weighted_average_cost_and_ready_made_checkout_reservation(self):
        supplier = Supplier.objects.create(name="Addis Wood Co")
        p1 = Purchase.objects.create(
            supplier=supplier,
            purchase_number="PO-001",
            purchase_date=date.today(),
            created_by=self.admin,
        )
        PurchaseItem.objects.create(
            purchase=p1,
            product_variant=self.variant,
            quantity=5,
            unit_cost=Decimal("28000.00"),
            total_cost=Decimal("140000.00"),
        )
        self.client.force_authenticate(user=self.admin)
        resp = self.client.post(f"/api/purchasing/purchases/{p1.id}/receive/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        # Add workshop batch of 5 units at 32,000 ETB -> weighted avg should be 30,000.00 ETB
        record_manufacturing_batch(
            variant=self.variant,
            batch_number="MFG-001",
            material_cost=Decimal("100000.00"),
            labor_cost=Decimal("50000.00"),
            other_production_cost=Decimal("10000.00"),
            quantity_produced=5,
            production_date=date.today(),
            user=self.admin,
        )
        self.inventory.refresh_from_db()
        self.assertEqual(self.inventory.quantity_on_hand, 10)
        self.assertEqual(self.inventory.average_unit_cost, Decimal("30000.00"))

        # Customer adds 2 units to cart and checks out
        self.client.force_authenticate(user=self.customer)
        add_resp = self.client.post(
            "/api/cart/items/",
            {"product_variant": self.variant.id, "quantity": 2},
            format="json",
        )
        self.assertEqual(add_resp.status_code, status.HTTP_201_CREATED)

        checkout_resp = self.client.post(
            "/api/orders/checkout/",
            {
                "delivery_address": {
                    "recipient_name": "Buyer User",
                    "phone": "+251911111111",
                    "city": "Addis Ababa",
                    "address_line": "Bole Road",
                }
            },
            format="json",
        )
        self.assertEqual(checkout_resp.status_code, status.HTTP_201_CREATED)
        order_id = checkout_resp.data["id"]

        # Available should now be 10 - 2 = 8
        self.inventory.refresh_from_db()
        self.assertEqual(self.inventory.quantity_on_hand, 10)
        self.assertEqual(self.inventory.quantity_reserved, 2)
        self.assertEqual(self.inventory.quantity_available, 8)

        # Cancelling unpaid order releases stock back to 10 available
        cancel_resp = self.client.post(f"/api/orders/list/{order_id}/cancel/")
        self.assertEqual(cancel_resp.status_code, status.HTTP_200_OK)
        self.inventory.refresh_from_db()
        self.assertEqual(self.inventory.quantity_reserved, 0)
        self.assertEqual(self.inventory.quantity_available, 10)

    @override_settings(CHAPA_SECRET_KEY="CHASECK_TEST-mock")
    @patch("apps.payments.services.requests.get")
    @patch("apps.payments.services.requests.post")
    def test_chapa_payment_and_verified_review_and_profit_report(self, mock_post, mock_get):
        # Seed 10 units @ 30,000 ETB
        record_manufacturing_batch(
            variant=self.variant,
            batch_number="MFG-002",
            material_cost=Decimal("200000.00"),
            labor_cost=Decimal("80000.00"),
            other_production_cost=Decimal("20000.00"),
            quantity_produced=10,
            production_date=date.today(),
            user=self.admin,
        )

        # Customer checks out 10 units -> 480,000 ETB
        self.client.force_authenticate(user=self.customer)
        self.client.post(
            "/api/cart/items/",
            {"product_variant": self.variant.id, "quantity": 10},
            format="json",
        )
        order_resp = self.client.post(
            "/api/orders/checkout/",
            {"delivery_address": {"city": "Addis Ababa", "address_line": "Kazanchis"}},
            format="json",
        )
        self.assertEqual(order_resp.status_code, status.HTTP_201_CREATED)
        order_id = order_resp.data["id"]

        # Unverified review blocked before delivery
        rev_fail = self.client.post(
            "/api/reviews/",
            {"product": self.product.id, "rating": 5, "comment": "Great sofa"},
            format="json",
        )
        self.assertEqual(rev_fail.status_code, status.HTTP_400_BAD_REQUEST)

        # Initialize Chapa payment
        mock_post.return_value = Mock(
            ok=True,
            json=lambda: {
                "status": "success",
                "data": {"checkout_url": "https://checkout.chapa.co/checkout/payment/test"},
            },
        )
        pay_resp = self.client.post(
            "/api/payments/initialize/",
            {"ready_made_order_id": order_id},
            format="json",
        )
        self.assertEqual(pay_resp.status_code, status.HTTP_201_CREATED)
        tx_ref = pay_resp.data["transaction_reference"]

        # Verify Chapa payment server-side
        mock_get.return_value = Mock(
            ok=True,
            json=lambda: {
                "status": "success",
                "data": {"status": "success", "amount": "480000.00", "currency": "ETB"},
            },
        )
        ver_resp = self.client.get(f"/api/payments/verify/{tx_ref}/")
        self.assertEqual(ver_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(ver_resp.data["status"], "SUCCESS")

        self.inventory.refresh_from_db()
        self.assertEqual(self.inventory.quantity_on_hand, 0)
        self.assertEqual(self.inventory.quantity_reserved, 0)

        # Mark order delivered and submit review
        self.client.force_authenticate(user=self.admin)
        self.client.patch(
            f"/api/orders/list/{order_id}/status/",
            {"order_status": Order.OrderStatus.DELIVERED},
            format="json",
        )
        self.client.force_authenticate(user=self.customer)
        rev_ok = self.client.post(
            "/api/reviews/",
            {"product": self.product.id, "rating": 5, "comment": "Solid craftsmanship!"},
            format="json",
        )
        self.assertEqual(rev_ok.status_code, status.HTTP_201_CREATED)

        # Check monthly rent & profitability report
        ec = ExpenseCategory.objects.create(name="Showroom Rent")
        today = date.today()
        month_start = today.replace(day=1)
        OperatingExpense.objects.create(
            category=ec,
            description="Showroom monthly rent",
            amount=Decimal("44000.00"),
            expense_date=month_start,
            frequency=OperatingExpense.Frequency.MONTHLY,
            start_date=month_start,
            created_by=self.admin,
        )
        report = calculate_financial_report(start_date=month_start, end_date=today)
        self.assertEqual(Decimal(report["summary"]["total_revenue"]), Decimal("480000.00"))
        self.assertEqual(Decimal(report["summary"]["total_cogs"]), Decimal("300000.00"))
        self.assertEqual(Decimal(report["summary"]["gross_profit"]), Decimal("180000.00"))

    def test_custom_furniture_booking_quotation_and_payment_exclusivity(self):
        design = CustomDesign.objects.create(
            name="L-Shaped Sofa",
            category=self.sofas,
            description="Modern L-shape",
        )
        self.client.force_authenticate(user=self.customer)
        req_resp = self.client.post(
            "/api/custom-furniture/requests/",
            {
                "selected_design": design.id,
                "furniture_type": self.sofas.id,
                "description": "300cm x 200cm linen L-shaped sofa",
                "preferred_material": "Oak + Linen",
                "preferred_color": "Charcoal",
                "width": "300.00",
                "height": "85.00",
                "depth": "95.00",
                "quantity": 1,
                "contact_phone": "+251911111111",
                "preferred_contact_method": "PHONE",
            },
            format="json",
        )
        self.assertEqual(req_resp.status_code, status.HTTP_201_CREATED)
        req_id = req_resp.data["id"]

        # Booking alone does NOT create CustomOrder
        self.assertEqual(CustomOrder.objects.count(), 0)

        # Admin creates and sends quotation
        self.client.force_authenticate(user=self.admin)
        q_resp = self.client.post(
            "/api/custom-furniture/quotations/",
            {
                "request": req_id,
                "material_cost": "35000.00",
                "labor_cost": "15000.00",
                "other_cost": "5000.00",
                "delivery_cost": "2000.00",
                "total_amount": "75000.00",
                "deposit_amount": "37500.00",
                "valid_until": str(date.today() + timedelta(days=14)),
                "admin_notes": "Includes delivery & assembly.",
            },
            format="json",
        )
        self.assertEqual(q_resp.status_code, status.HTTP_201_CREATED)
        q_id = q_resp.data["id"]
        send_resp = self.client.post(f"/api/custom-furniture/quotations/{q_id}/send/")
        self.assertEqual(send_resp.status_code, status.HTTP_200_OK)

        # Customer accepts quotation -> creates CustomOrder
        self.client.force_authenticate(user=self.customer)
        acc_resp = self.client.post(
            f"/api/custom-furniture/quotations/{q_id}/accept/",
            {"delivery_address": {"city": "Addis Ababa", "address_line": "CMC"}},
            format="json",
        )
        self.assertEqual(acc_resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(CustomOrder.objects.count(), 1)
        custom_order = CustomOrder.objects.first()

        # Verify Payment XOR DB constraint prevents linking both orders
        rm_order = Order.objects.create(
            order_number="ORD-XOR-TEST",
            customer=self.customer,
            total_amount=Decimal("1000.00"),
        )
        with self.assertRaises(IntegrityError):
            Payment.objects.create(
                customer=self.customer,
                ready_made_order=rm_order,
                custom_order=custom_order,
                amount=Decimal("1000.00"),
                transaction_reference="TX-INVALID-XOR",
            )

    def test_signup_and_superuser_case_insensitive_login(self):
        # Signup returns JWT tokens immediately and normalizes email
        reg_resp = self.client.post(
            "/api/auth/register/",
            {
                "email": "NewCustomer@Test.ET",
                "full_name": "New Customer",
                "phone": "+251911223344",
                "password": "Password123!",
            },
            format="json",
        )
        self.assertEqual(reg_resp.status_code, status.HTTP_201_CREATED)
        self.assertIn("access", reg_resp.data)
        self.assertEqual(reg_resp.data["user"]["email"], "newcustomer@test.et")

        # Login works case-insensitively even with a stale Authorization header
        login_resp = self.client.post(
            "/api/auth/login/",
            {"email": "NEWCUSTOMER@TEST.ET", "password": "Password123!"},
            format="json",
            HTTP_AUTHORIZATION="Bearer stale-invalid-token",
        )
        self.assertEqual(login_resp.status_code, status.HTTP_200_OK)
        self.assertIn("access", login_resp.data)

        # Superuser created like `manage.py createsuperuser` can log in and is flagged admin
        User.objects.create_superuser(
            email="BossAdmin@Test.ET",
            password="AdminPassword123!",
            full_name="Boss Admin",
        )
        admin_login = self.client.post(
            "/api/auth/login/",
            {"email": "bossadmin@test.et", "password": "AdminPassword123!"},
            format="json",
        )
        self.assertEqual(admin_login.status_code, status.HTTP_200_OK)
        self.assertTrue(admin_login.data["user"]["is_admin_user"])
        self.assertEqual(admin_login.data["user"]["role"], User.Role.ADMIN)

    def test_variant_unique_combo_initial_stock_and_staff_management(self):
        # Create a second attribute (Color) and test duplicate combination rejection
        color_attr = ProductAttribute.objects.create(product=self.product, name="Color")
        grey_val = AttributeValue.objects.create(attribute=color_attr, value="Grey")
        size_attr = self.product.attributes.get(name="Size")
        medium_val = AttributeValue.objects.create(attribute=size_attr, value="Medium")

        self.client.force_authenticate(user=self.admin)
        v1 = self.client.post(
            "/api/catalog/variants/",
            {
                "product": self.product.id,
                "sku": "SOFA-001-MD-GRY",
                "selling_price": "41000.00",
                "attribute_value_ids": [medium_val.id, grey_val.id],
                "initial_stock": 4,
                "initial_unit_cost": "25000.00",
            },
            format="json",
        )
        self.assertEqual(v1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(v1.data["available_stock"], 4)

        # Duplicate attribute combo must fail
        v_dup = self.client.post(
            "/api/catalog/variants/",
            {
                "product": self.product.id,
                "sku": "SOFA-001-MD-GRY-DUP",
                "selling_price": "41000.00",
                "attribute_value_ids": [medium_val.id, grey_val.id],
            },
            format="json",
        )
        self.assertEqual(v_dup.status_code, status.HTTP_400_BAD_REQUEST)

        # Customer cannot access admin endpoints
        self.client.force_authenticate(user=self.customer)
        self.assertEqual(
            self.client.get("/api/inventory/materials/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_category_auto_unique_slug_and_duplicate_parent_name_guard(self):
        self.client.force_authenticate(user=self.admin)
        sectionals = Category.objects.create(name="Sectionals", parent_category=self.seating)

        c1 = self.client.post(
            "/api/catalog/categories/",
            {"name": "Corner", "parent_category": self.sofas.id},
            format="json",
        )
        self.assertEqual(c1.status_code, status.HTTP_201_CREATED)

        # Same child name under different parent succeeds with unique slug
        c2 = self.client.post(
            "/api/catalog/categories/",
            {"name": "Corner", "parent_category": sectionals.id},
            format="json",
        )
        self.assertEqual(c2.status_code, status.HTTP_201_CREATED)
        self.assertNotEqual(c1.data["slug"], c2.data["slug"])

        # Same child name under same parent fails cleanly
        c_dup = self.client.post(
            "/api/catalog/categories/",
            {"name": "Corner", "parent_category": sectionals.id},
            format="json",
        )
        self.assertEqual(c_dup.status_code, status.HTTP_400_BAD_REQUEST)

        # Child cannot have the same name as its parent (e.g., Sofas : Sofas)
        c_same_as_parent = self.client.post(
            "/api/catalog/categories/",
            {"name": "Sofas", "parent_category": self.sofas.id},
            format="json",
        )
        self.assertEqual(c_same_as_parent.status_code, status.HTTP_400_BAD_REQUEST)

        # Unpaginated list returns a list directly
        list_resp = self.client.get("/api/catalog/categories/")
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertIsInstance(list_resp.data, list)

    def test_product_gallery_allows_up_to_five_optional_images(self):
        self.client.force_authenticate(user=self.admin)

        def make_img(name):
            buf = BytesIO()
            Image.new("RGB", (20, 20), color="brown").save(buf, format="PNG")
            return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")

        for i in range(5):
            r = self.client.post(
                "/api/catalog/images/",
                {
                    "product": self.product.id,
                    "image": make_img(f"sofa_{i}.png"),
                    "is_primary": i == 0,
                    "display_order": i,
                },
                format="multipart",
            )
            self.assertEqual(r.status_code, status.HTTP_201_CREATED)

        # 6th gallery image must be rejected
        r6 = self.client.post(
            "/api/catalog/images/",
            {
                "product": self.product.id,
                "image": make_img("sofa_6.png"),
                "is_primary": False,
                "display_order": 5,
            },
            format="multipart",
        )
        self.assertEqual(r6.status_code, status.HTTP_400_BAD_REQUEST)

    def test_deletable_attributes_variant_dimensions_admin_only_edit_and_custom_loop(self):
        self.client.force_authenticate(user=self.admin)
        # Create attribute + values and delete an unused value + unused attribute
        attr_resp = self.client.post(
            "/api/catalog/attributes/",
            {"product": self.product.id, "name": "Material", "is_required": False},
            format="json",
        )
        self.assertEqual(attr_resp.status_code, status.HTTP_201_CREATED)
        attr_id = attr_resp.data["id"]

        val1 = self.client.post(
            "/api/catalog/attribute-values/",
            {"attribute": attr_id, "value": "Velvet"},
            format="json",
        )
        val2 = self.client.post(
            "/api/catalog/attribute-values/",
            {"attribute": attr_id, "value": "Linen"},
            format="json",
        )
        self.assertEqual(self.client.delete(f"/api/catalog/attribute-values/{val1.data['id']}/").status_code, 204)
        self.assertEqual(self.client.delete(f"/api/catalog/attribute-values/{val2.data['id']}/").status_code, 204)
        self.assertEqual(self.client.delete(f"/api/catalog/attributes/{attr_id}/").status_code, 204)

        # Create variant with height, width, depth, initial_stock
        size_attr = self.product.attributes.get(name="Size")
        xl_val = AttributeValue.objects.create(attribute=size_attr, value="XL")
        v_resp = self.client.post(
            "/api/catalog/variants/",
            {
                "product": self.product.id,
                "sku": "SOFA-XL-DIM",
                "selling_price": "55000.00",
                "height": "88.50",
                "width": "240.00",
                "depth": "98.00",
                "attribute_value_ids": [xl_val.id],
                "initial_stock": 3,
                "initial_unit_cost": "32000.00",
            },
            format="json",
        )
        self.assertEqual(v_resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(v_resp.data["height"], "88.50")
        self.assertEqual(v_resp.data["width"], "240.00")
        self.assertEqual(v_resp.data["depth"], "98.00")

        # Customer cannot edit/delete Ready-Made products; Admin can
        self.client.force_authenticate(user=self.customer)
        self.assertEqual(
            self.client.patch(f"/api/catalog/products/{self.product.id}/", {"name": "Blocked"}).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.client.force_authenticate(user=self.admin)
        self.assertEqual(
            self.client.patch(
                f"/api/catalog/products/{self.product.id}/", {"name": "Updated Grey Sofa"}, format="json"
            ).status_code,
            status.HTTP_200_OK,
        )

        # Full Custom Booking Flowchart: Request -> Contacted -> Quote -> Revision Loop -> Accept -> Production
        self.client.force_authenticate(user=self.customer)
        req_r = self.client.post(
            "/api/custom-furniture/requests/",
            {
                "furniture_type": self.sofas.id,
                "description": "Custom L-shaped sofa",
                "width": "300",
                "height": "85",
                "depth": "95",
                "quantity": 1,
                "contact_phone": "+251911111111",
            },
            format="json",
        )
        req_id = req_r.data["id"]

        self.client.force_authenticate(user=self.admin)
        self.assertEqual(
            self.client.patch(
                f"/api/custom-furniture/requests/{req_id}/admin-update/",
                {"status": "CONTACTED", "admin_notes": "Called customer"},
                format="json",
            ).data["status"],
            "CONTACTED",
        )
        q1 = self.client.post(
            "/api/custom-furniture/quotations/",
            {
                "request": req_id,
                "material_cost": "40000",
                "labor_cost": "20000",
                "total_amount": "70000",
                "deposit_amount": "35000",
                "valid_until": str(date.today() + timedelta(days=10)),
            },
            format="json",
        ).data
        self.client.post(f"/api/custom-furniture/quotations/{q1['id']}/send/")

        self.client.force_authenticate(user=self.customer)
        rev = self.client.post(
            f"/api/custom-furniture/quotations/{q1['id']}/request-revision/",
            {"notes": "Can we use oak legs?"},
            format="json",
        )
        self.assertEqual(rev.status_code, status.HTTP_200_OK)
        self.assertEqual(rev.data["status"], "REVISED")

        self.client.force_authenticate(user=self.admin)
        q2 = self.client.post(
            "/api/custom-furniture/quotations/",
            {
                "request": req_id,
                "material_cost": "42000",
                "labor_cost": "20000",
                "total_amount": "72000",
                "deposit_amount": "36000",
                "valid_until": str(date.today() + timedelta(days=10)),
            },
            format="json",
        ).data
        self.client.post(f"/api/custom-furniture/quotations/{q2['id']}/send/")

        self.client.force_authenticate(user=self.customer)
        co = self.client.post(f"/api/custom-furniture/quotations/{q2['id']}/accept/", {}, format="json")
        self.assertEqual(co.status_code, status.HTTP_201_CREATED)
        co_id = co.data["id"]

        self.client.force_authenticate(user=self.admin)
        prod = self.client.patch(
            f"/api/custom-furniture/orders/{co_id}/production-status/",
            {"production_status": "IN_PRODUCTION"},
            format="json",
        )
        self.assertEqual(prod.status_code, status.HTTP_200_OK)
        self.assertEqual(prod.data["production_status"], "IN_PRODUCTION")

    def test_raw_material_stock_in_out_and_design_arts_booking_flow(self):
        # Admin creates raw material, performs Stock In (weighted avg) and Stock Out
        self.client.force_authenticate(user=self.admin)
        mat_resp = self.client.post(
            "/api/inventory/materials/",
            {
                "name": "Wanza Timber",
                "sku": "MAT-TEST-01",
                "unit": "pcs",
                "quantity_on_hand": "10.00",
                "reorder_level": "5.00",
                "unit_cost": "1000.00",
            },
            format="json",
        )
        self.assertEqual(mat_resp.status_code, status.HTTP_201_CREATED)
        mat_id = mat_resp.data["id"]

        in_resp = self.client.post(
            f"/api/inventory/materials/{mat_id}/stock-in/",
            {"quantity": "10.00", "unit_cost": "1400.00", "reference": "PO-MAT-01"},
            format="json",
        )
        self.assertEqual(in_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(Decimal(in_resp.data["quantity_on_hand"]), Decimal("20.00"))
        self.assertEqual(Decimal(in_resp.data["unit_cost"]), Decimal("1200.00"))

        out_resp = self.client.post(
            f"/api/inventory/materials/{mat_id}/stock-out/",
            {"quantity": "4.00", "reference": "JOB-101"},
            format="json",
        )
        self.assertEqual(out_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(Decimal(out_resp.data["quantity_on_hand"]), Decimal("16.00"))

        # Admin posts an international Design Art; customer books it; Admin accepts
        art_resp = self.client.post(
            "/api/custom-furniture/arts/",
            {
                "title": "Milanese Velvet Sofa",
                "origin_country": "Italy",
                "category": self.sofas.id,
                "estimated_price": "95000.00",
                "lead_time_days": 21,
            },
            format="json",
        )
        self.assertEqual(art_resp.status_code, status.HTTP_201_CREATED)
        art_id = art_resp.data["id"]

        self.client.force_authenticate(user=self.customer)
        book_resp = self.client.post(
            "/api/custom-furniture/art-bookings/",
            {
                "design_art": art_id,
                "contact_phone": "+251911111111",
                "preferred_color": "Emerald Green",
                "quantity": 1,
            },
            format="json",
        )
        self.assertEqual(book_resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(book_resp.data["status"], "PENDING")
        booking_id = book_resp.data["id"]

        self.client.force_authenticate(user=self.admin)
        acc_resp = self.client.post(
            f"/api/custom-furniture/art-bookings/{booking_id}/accept/",
            {"agreed_price": "92000.00", "admin_notes": "Approved for production"},
            format="json",
        )
        self.assertEqual(acc_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(acc_resp.data["status"], "ACCEPTED")
        self.assertEqual(acc_resp.data["agreed_price"], "92000.00")

    def test_seed_default_categories_endpoint_and_empty_catalog_autoseed(self):
        # Customer cannot trigger seed-defaults
        self.client.force_authenticate(user=self.customer)
        cust_resp = self.client.post("/api/catalog/categories/seed-defaults/")
        self.assertEqual(cust_resp.status_code, status.HTTP_403_FORBIDDEN)

        # Admin seeds default categories idempotently
        self.client.force_authenticate(user=self.admin)
        first_resp = self.client.post("/api/catalog/categories/seed-defaults/")
        self.assertEqual(first_resp.status_code, status.HTTP_200_OK)
        self.assertGreater(first_resp.data["created_count"], 0)
        self.assertTrue(
            any(
                c["display_name"] == "Seating : Sofas"
                for c in first_resp.data["categories"]
            )
        )

        second_resp = self.client.post("/api/catalog/categories/seed-defaults/")
        self.assertEqual(second_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(second_resp.data["created_count"], 0)

        # Simulate fresh production DB (no categories yet) and verify GET auto-seeds
        self.inventory.delete()
        self.variant.delete()
        self.product.delete()
        Category.objects.filter(parent_category__isnull=False).delete()
        Category.objects.all().delete()
        self.assertEqual(Category.objects.count(), 0)

        with override_settings(IS_TESTING=False, AUTO_SEED_DEFAULT_CATEGORIES=True):
            list_resp = self.client.get("/api/catalog/categories/")
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertTrue(
            any(c["name"] == "Seating" and c["parent_category"] is None for c in list_resp.data)
        )
        self.assertTrue(
            any(c["display_name"] == "Seating : Sofas" for c in list_resp.data)
        )

    def test_uploaded_product_photo_served_when_debug_false(self):
        import tempfile
        from urllib.parse import urlparse
        from apps.catalog.models import StoredMediaFile

        buf = BytesIO()
        Image.new("RGB", (24, 24), color="saddlebrown").save(buf, format="PNG")
        img_bytes = buf.getvalue()
        img_file = SimpleUploadedFile(
            "sofa_prod.png", img_bytes, content_type="image/png"
        )

        with tempfile.TemporaryDirectory() as tmp_media, override_settings(
            DEBUG=False, MEDIA_ROOT=tmp_media, SERVE_MEDIA=True
        ):
            self.client.force_authenticate(user=self.admin)
            up_resp = self.client.post(
                "/api/catalog/images/",
                {
                    "product": self.product.id,
                    "image": img_file,
                    "is_primary": "true",
                    "display_order": 0,
                },
                format="multipart",
                HTTP_X_FORWARDED_PROTO="https",
            )
            self.assertEqual(up_resp.status_code, status.HTTP_201_CREATED)
            self.assertTrue(up_resp.data["image"].startswith("https://"))
            self.assertEqual(StoredMediaFile.objects.count(), 1)

            media_path = urlparse(up_resp.data["image"]).path

        # Even after tmp_media directory is wiped (simulating Render ephemeral disk reset),
        # the uploaded photo still serves 200 OK from StoredMediaFile in PostgreSQL.
        with override_settings(DEBUG=False, SERVE_MEDIA=True):
            self.client.force_authenticate(user=None)
            media_resp = self.client.get(media_path)
            self.assertEqual(media_resp.status_code, status.HTTP_200_OK)
            self.assertEqual(media_resp.content, img_bytes)
            self.assertEqual(media_resp.headers.get("Access-Control-Allow-Origin"), "*")
            media_resp.close()

    def test_delete_ready_made_product_with_variants_and_soft_deactivate_with_history(self):
        self.client.force_authenticate(user=self.admin)

        # Case 1: Product with attributes & variant (no order/stock history) hard-deletes cleanly
        temp_prod = Product.objects.create(
            name="Temp Bench",
            category=self.sofas,
            product_code="BENCH-TMP-01",
        )
        attr = ProductAttribute.objects.create(product=temp_prod, name="Size")
        val = AttributeValue.objects.create(attribute=attr, value="Medium")
        v = ProductVariant.objects.create(
            product=temp_prod, sku="BENCH-TMP-M", selling_price=Decimal("12000.00")
        )
        VariantAttributeValue.objects.create(variant=v, attribute_value=val)

        del_resp = self.client.delete(f"/api/catalog/products/{temp_prod.id}/")
        self.assertEqual(del_resp.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Product.objects.filter(id=temp_prod.id).exists())

        # Case 2: Product with StockMovement history soft-deactivates & hides from default Shop list
        record_manufacturing_batch(
            variant=self.variant,
            batch_number="MFG-DEL-01",
            material_cost=Decimal("10000.00"),
            labor_cost=Decimal("5000.00"),
            other_production_cost=Decimal("1000.00"),
            quantity_produced=2,
            production_date=date.today(),
            user=self.admin,
        )
        soft_resp = self.client.delete(f"/api/catalog/products/{self.product.id}/")
        self.assertEqual(soft_resp.status_code, status.HTTP_200_OK)
        self.product.refresh_from_db()
        self.assertFalse(self.product.is_active)
        self.assertTrue(
            VariantAttributeValue.objects.filter(variant=self.variant).exists()
        )

        shop_list = self.client.get("/api/catalog/products/").data["results"]
        self.assertFalse(any(p["id"] == self.product.id for p in shop_list))

        admin_all = self.client.get("/api/catalog/products/?include_inactive=true").data["results"]
        self.assertTrue(any(p["id"] == self.product.id for p in admin_all))
