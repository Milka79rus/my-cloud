"""Права доступа для API."""

from rest_framework.permissions import BasePermission


class IsAdmin(BasePermission):
    """Доступ только пользователям с признаком администратора."""

    message = 'Действие доступно только администратору.'

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated and request.user.is_admin)
