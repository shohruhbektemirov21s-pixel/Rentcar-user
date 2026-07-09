from rest_framework.permissions import BasePermission

from apps.disputes.services import is_admin


class IsAdminRole(BasePermission):
    """Faqat admin (is_staff yoki role='admin') ruxsat etiladi."""

    message = "Bu amalni faqat administrator bajaradi."

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(user and user.is_authenticated and is_admin(user))
