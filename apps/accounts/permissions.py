"""Rolga asoslangan ruxsatlar."""

from rest_framework.permissions import BasePermission

from .models import User


class IsAdminOrManager(BasePermission):
    """Faqat Admin (3) yoki Menejer (2) uchun."""

    message = "Bu amal uchun ruxsatingiz yo'q."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in (User.Role.MANAGER, User.Role.ADMIN)
        )
