from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsOwnerOrReadOnly(BasePermission):
    """O'qish hammaga; o'zgartirish faqat mashina egasiga."""

    message = "Bu amalni faqat mashina egasi bajara oladi."

    def has_object_permission(self, request, view, obj) -> bool:
        if request.method in SAFE_METHODS:
            return True
        return obj.owner_id == request.user.id
