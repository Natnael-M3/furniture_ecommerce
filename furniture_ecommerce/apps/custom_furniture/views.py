from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.accounts.permissions import IsAdminOrReadOnly, IsAdminOrStaff, IsOwnerOrAdmin
from apps.custom_furniture.models import (
    CustomDesign,
    CustomFurnitureRequest,
    CustomOrder,
    CustomRequestImage,
    DesignArt,
    DesignArtBooking,
    Quotation,
)
from apps.custom_furniture.serializers import (
    CustomDesignImageSerializer,
    CustomDesignSerializer,
    CustomFurnitureRequestSerializer,
    CustomOrderSerializer,
    CustomRequestImageSerializer,
    DesignArtBookingSerializer,
    DesignArtSerializer,
    QuotationSerializer,
)
from apps.custom_furniture.services import (
    accept_quotation_to_custom_order,
    reject_quotation,
    request_quotation_revision,
)


class CustomDesignViewSet(viewsets.ModelViewSet):
    serializer_class = CustomDesignSerializer
    permission_classes = [IsAdminOrReadOnly]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filterset_fields = ["category", "is_active"]
    search_fields = ["name", "description"]

    def get_queryset(self):
        qs = CustomDesign.objects.select_related("category").prefetch_related("images")
        user = self.request.user
        if not (user.is_authenticated and user.is_admin_user):
            qs = qs.filter(is_active=True)
        return qs

    @action(
        detail=True,
        methods=["post"],
        url_path="images",
        permission_classes=[IsAdminOrStaff],
    )
    def upload_image(self, request, pk=None):
        design = self.get_object()
        serializer = CustomDesignImageSerializer(
            data={
                "design": design.id,
                "image": request.data.get("image"),
                "display_order": request.data.get("display_order", 0),
            }
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CustomFurnitureRequestViewSet(viewsets.ModelViewSet):
    serializer_class = CustomFurnitureRequestSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]
    filterset_fields = ["status", "furniture_type"]
    search_fields = ["request_number", "description", "customer__email"]

    def get_queryset(self):
        qs = CustomFurnitureRequest.objects.select_related(
            "customer", "selected_design", "furniture_type"
        ).prefetch_related("images", "quotations")
        if self.request.user.is_admin_user:
            return qs
        return qs.filter(customer=self.request.user)

    @action(
        detail=True,
        methods=["post"],
        url_path="images",
        parser_classes=[MultiPartParser, FormParser],
    )
    def upload_reference_image(self, request, pk=None):
        req_obj = self.get_object()
        image = request.FILES.get("image")
        if not image:
            return Response({"detail": "Image file is required."}, status=status.HTTP_400_BAD_REQUEST)
        img = CustomRequestImage.objects.create(request=req_obj, image=image)
        return Response(CustomRequestImageSerializer(img).data, status=status.HTTP_201_CREATED)

    @action(
        detail=True,
        methods=["patch"],
        url_path="admin-update",
        permission_classes=[IsAdminOrStaff],
    )
    def admin_update(self, request, pk=None):
        req_obj = self.get_object()
        new_status = request.data.get("status")
        if new_status:
            if new_status not in CustomFurnitureRequest.Status.values:
                return Response({"detail": "Invalid status."}, status=status.HTTP_400_BAD_REQUEST)
            req_obj.status = new_status
        if "admin_notes" in request.data:
            req_obj.admin_notes = request.data["admin_notes"]
        req_obj.save()
        return Response(CustomFurnitureRequestSerializer(req_obj).data)


class QuotationViewSet(viewsets.ModelViewSet):
    serializer_class = QuotationSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["request", "status"]

    def get_queryset(self):
        qs = Quotation.objects.select_related("request__customer")
        if self.request.user.is_admin_user:
            return qs
        return qs.filter(request__customer=self.request.user)

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy", "send_to_customer"}:
            return [IsAdminOrStaff()]
        return super().get_permissions()

    @action(detail=True, methods=["post"], url_path="send", permission_classes=[IsAdminOrStaff])
    def send_to_customer(self, request, pk=None):
        quotation = self.get_object()
        Quotation.objects.filter(
            request=quotation.request, status=Quotation.Status.SENT
        ).exclude(pk=quotation.pk).update(status=Quotation.Status.REVISED)
        quotation.status = Quotation.Status.SENT
        quotation.save(update_fields=["status", "updated_at"])
        req_obj = quotation.request
        req_obj.status = CustomFurnitureRequest.Status.QUOTED
        req_obj.save(update_fields=["status", "updated_at"])
        return Response(QuotationSerializer(quotation).data)

    @action(detail=True, methods=["post"], url_path="accept")
    def accept(self, request, pk=None):
        delivery_address = request.data.get("delivery_address") or {}
        try:
            custom_order = accept_quotation_to_custom_order(
                quotation_id=pk,
                customer=request.user,
                delivery_address_snapshot=delivery_address,
            )
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_400_BAD_REQUEST)
        return Response(CustomOrderSerializer(custom_order).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="reject")
    def reject(self, request, pk=None):
        try:
            quotation = reject_quotation(quotation_id=pk, customer=request.user)
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_400_BAD_REQUEST)
        return Response(QuotationSerializer(quotation).data)

    @action(detail=True, methods=["post"], url_path="request-revision")
    def request_revision(self, request, pk=None):
        notes = request.data.get("notes", "")
        try:
            quotation = request_quotation_revision(
                quotation_id=pk, customer=request.user, notes=notes
            )
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_400_BAD_REQUEST)
        return Response(QuotationSerializer(quotation).data)


class CustomOrderViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CustomOrderSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]
    filterset_fields = ["production_status", "delivery_status"]
    search_fields = ["order_number", "customer__email"]

    def get_queryset(self):
        qs = CustomOrder.objects.select_related("customer", "request", "accepted_quotation")
        if self.request.user.is_admin_user:
            return qs
        return qs.filter(customer=self.request.user)

    @action(
        detail=True,
        methods=["patch"],
        url_path="production-status",
        permission_classes=[IsAdminOrStaff],
    )
    def update_production_status(self, request, pk=None):
        from django.utils import timezone
        from apps.deliveries.models import Delivery

        order = self.get_object()
        new_status = request.data.get("production_status")
        if new_status not in CustomOrder.ProductionStatus.values:
            return Response({"detail": "Invalid production status."}, status=status.HTTP_400_BAD_REQUEST)
        order.production_status = new_status
        if new_status == CustomOrder.ProductionStatus.DELIVERED:
            order.delivery_status = CustomOrder.DeliveryStatus.DELIVERED
            Delivery.objects.filter(custom_order=order).update(
                delivery_status=Delivery.Status.DELIVERED,
                delivered_at=timezone.now(),
            )
        elif new_status == CustomOrder.ProductionStatus.READY:
            order.delivery_status = CustomOrder.DeliveryStatus.SCHEDULED
            Delivery.objects.filter(custom_order=order).update(
                delivery_status=Delivery.Status.SCHEDULED,
            )
        order.save(update_fields=["production_status", "delivery_status", "updated_at"])
        return Response(CustomOrderSerializer(order).data)


class DesignArtViewSet(viewsets.ModelViewSet):
    serializer_class = DesignArtSerializer
    permission_classes = [IsAdminOrReadOnly]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filterset_fields = ["origin_country", "category", "is_active"]
    search_fields = ["title", "origin_country", "description"]

    def get_queryset(self):
        qs = DesignArt.objects.select_related("category")
        user = self.request.user
        if not (user.is_authenticated and user.is_admin_user):
            qs = qs.filter(is_active=True)
        return qs


class DesignArtBookingViewSet(viewsets.ModelViewSet):
    serializer_class = DesignArtBookingSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]
    filterset_fields = ["status", "design_art"]
    search_fields = ["booking_number", "design_art__title", "customer__email"]

    def get_queryset(self):
        qs = DesignArtBooking.objects.select_related("design_art", "customer")
        if self.request.user.is_admin_user:
            return qs
        return qs.filter(customer=self.request.user)

    @action(detail=True, methods=["post"], url_path="accept", permission_classes=[IsAdminOrStaff])
    def accept(self, request, pk=None):
        booking = self.get_object()
        booking.status = DesignArtBooking.Status.ACCEPTED
        if request.data.get("agreed_price"):
            booking.agreed_price = request.data["agreed_price"]
        if "admin_notes" in request.data:
            booking.admin_notes = request.data["admin_notes"]
        booking.save()
        return Response(DesignArtBookingSerializer(booking).data)

    @action(detail=True, methods=["post"], url_path="reject", permission_classes=[IsAdminOrStaff])
    def reject(self, request, pk=None):
        booking = self.get_object()
        booking.status = DesignArtBooking.Status.REJECTED
        if "admin_notes" in request.data:
            booking.admin_notes = request.data["admin_notes"]
        booking.save()
        return Response(DesignArtBookingSerializer(booking).data)

    @action(detail=True, methods=["patch"], url_path="status", permission_classes=[IsAdminOrStaff])
    def update_status(self, request, pk=None):
        booking = self.get_object()
        new_status = request.data.get("status")
        if new_status not in DesignArtBooking.Status.values:
            return Response({"detail": "Invalid booking status."}, status=status.HTTP_400_BAD_REQUEST)
        booking.status = new_status
        if "admin_notes" in request.data:
            booking.admin_notes = request.data["admin_notes"]
        booking.save()
        return Response(DesignArtBookingSerializer(booking).data)
