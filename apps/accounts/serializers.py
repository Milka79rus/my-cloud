"""Сериализаторы приложения accounts."""

from django.db.models import Count, Sum
from rest_framework import serializers

from apps.accounts.models import User
from apps.common.validators import (
    validate_email,
    validate_login,
    validate_password,
)


class UserSerializer(serializers.ModelSerializer):
    """Пользователь в списке администратора.

    Пароль не отдаём никогда — требование задания.
    Вместе с пользователем отдаём сводку по его хранилищу.
    """

    files_count = serializers.SerializerMethodField()
    files_size = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            'id', 'login', 'full_name', 'email',
            'is_admin', 'date_joined',
            'files_count', 'files_size',
        )
        read_only_fields = fields

    def get_files_count(self, user) -> int:
        return getattr(user, 'files_count', None) or 0

    def get_files_size(self, user) -> int:
        return getattr(user, 'files_size', None) or 0


class RegisterSerializer(serializers.Serializer):
    """Регистрация нового пользователя с валидацией из задания."""

    login = serializers.CharField(min_length=4, max_length=20)
    full_name = serializers.CharField(max_length=150)
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, min_length=6)

    def validate_login(self, value: str) -> str:
        validate_login(value)
        if User.objects.filter(login__iexact=value).exists():
            raise serializers.ValidationError('Пользователь с таким логином уже существует.')
        return value

    def validate_email(self, value: str) -> str:
        validate_email(value)
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('Пользователь с таким email уже существует.')
        return value

    def validate_password(self, value: str) -> str:
        validate_password(value)
        return value

    def validate_full_name(self, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError('Укажите полное имя.')
        return value

    def create(self, validated_data):
        return User.objects.create_user(
            login=validated_data['login'],
            password=validated_data['password'],
            full_name=validated_data['full_name'],
            email=validated_data['email'],
        )


class LoginSerializer(serializers.Serializer):
    """Вход в систему."""

    login = serializers.CharField()
    password = serializers.CharField(write_only=True)


class CurrentUserSerializer(serializers.ModelSerializer):
    """Текущий пользователь — для навигации на клиенте."""

    class Meta:
        model = User
        fields = ('id', 'login', 'full_name', 'email', 'is_admin', 'date_joined')
        read_only_fields = fields


class AdminUserUpdateSerializer(serializers.Serializer):
    """Изменение признака администратора."""

    is_admin = serializers.BooleanField(required=True)


class WithStorageStats:
    """Миксин с аннотациями статистики по хранилищу.

    Считается одним запросом, а не по запросу на пользователя —
    иначе список из сотни пользователей сделал бы сотню запросов.
    """

    @staticmethod
    def annotate_users(queryset):
        return queryset.annotate(
            files_count=Count('files', distinct=True),
            files_size=Sum('files__size'),
        )


__all__ = [
    'UserSerializer',
    'RegisterSerializer',
    'LoginSerializer',
    'CurrentUserSerializer',
    'AdminUserUpdateSerializer',
    'WithStorageStats',
]
