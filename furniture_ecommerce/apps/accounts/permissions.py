from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdminOnly(BasePermission):
    """Allow access only to admin/superuser accounts."""

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and (user.is_superuser or user.role == user.Role.ADMIN)
        )


IsSuperuserOrAdmin = IsAdminOnly
IsAdminOrStaff = IsAdminOnly


class IsAdminOrReadOnly(BasePermission):
    """Allow read-only access to anyone, write access to admins/staff."""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        user = request.user
        return bool(user and user.is_authenticated and user.is_admin_user)


class IsOwnerOrAdmin(BasePermission):
    """Object-level permission allowing owner or admin/staff access."""

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_admin_user:
            return True
        owner = getattr(obj, "customer", None) or getattr(obj, "user", None)
        return owner == user
