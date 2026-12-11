from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from apps.accounts.views import (
    AdminUserListView,
    CustomerAddressViewSet,
    CustomTokenObtainPairView,
    ProfileView,
    RegisterView,
)

router = DefaultRouter()
router.register("addresses", CustomerAddressViewSet, basename="customer-address")

urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("login/", CustomTokenObtainPairView.as_view(), name="auth-login"),
    path("refresh/", TokenRefreshView.as_view(), name="auth-refresh"),
    path("me/", ProfileView.as_view(), name="auth-profile"),
    path("users/", AdminUserListView.as_view(), name="admin-user-list"),
    path("", include(router.urls)),
]
