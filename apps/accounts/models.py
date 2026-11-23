"""Модель пользователя My Cloud.

Задание требует, чтобы в БД хранились: логин, полное имя, email, пароль,
признак администратора и путь к хранилищу пользователя относительно
общего пути. Поэтому используется кастомная модель на базе AbstractBaseUser,
а не стандартная django.contrib.auth.models.User — в ней нет поля
«путь к хранилищу» и логин называется username.
"""

import uuid

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models

from apps.common.validators import validate_login


def user_storage_dir() -> str:
    """Сгенерировать имя папки хранилища для нового пользователя.

    Используется UUID, а не логин: во-первых, логин можно поменять
    (в будущем), во-вторых, UUID гарантирует отсутствие конфликтов имён
    папок и не содержит ничего, что раскрывало бы данные пользователя.
    """
    return uuid.uuid4().hex


class UserManager(BaseUserManager):
    """Менеджер пользователей с логином вместо username."""

    use_in_migrations = True

    def _create_user(self, login, password, **extra_fields):
        if not login:
            raise ValueError('Логин обязателен.')
        validate_login(login)
        user = self.model(login=login, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, login, password=None, **extra_fields):
        extra_fields.setdefault('is_admin', False)
        extra_fields.setdefault('is_superuser', False)
        extra_fields.setdefault('is_active', True)
        return self._create_user(login, password, **extra_fields)

    def create_superuser(self, login, password=None, **extra_fields):
        extra_fields.setdefault('is_admin', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        if extra_fields.get('is_admin') is not True:
            raise ValueError('Суперпользователь должен иметь is_admin=True.')
        return self._create_user(login, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Пользователь облачного хранилища."""

    login = models.CharField(
        'логин',
        max_length=20,
        unique=True,
        validators=[validate_login],
        help_text='Латинские буквы и цифры, первый символ — буква, 4–20 символов.',
    )
    full_name = models.CharField('полное имя', max_length=150)
    email = models.EmailField('email', unique=True)

    # Признак администратора. Отдельно от is_superuser: superuser нужен
    # только для доступа в django-admin, а is_admin — прикладной флаг.
    is_admin = models.BooleanField('администратор', default=False)

    is_active = models.BooleanField('активен', default=True)
    is_staff = models.BooleanField(
        'доступ в django-admin',
        default=False,
        help_text='Включается только для служебных учётных записей.',
    )

    # Путь к папке пользователя относительно STORAGE_ROOT.
    storage_path = models.CharField(
        'путь к хранилищу',
        max_length=64,
        unique=True,
        default=user_storage_dir,
        editable=False,
        help_text='Имя папки пользователя относительно общей папки хранилища.',
    )

    date_joined = models.DateTimeField('дата регистрации', auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = 'login'
    REQUIRED_FIELDS = ['email', 'full_name']

    class Meta:
        verbose_name = 'пользователь'
        verbose_name_plural = 'пользователи'
        ordering = ['login']

    def __str__(self) -> str:
        return f'{self.login} ({self.full_name})'

    def save(self, *args, **kwargs):
        if not self.storage_path:
            self.storage_path = user_storage_dir()
        super().save(*args, **kwargs)
