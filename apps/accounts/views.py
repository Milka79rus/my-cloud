"""API приложения accounts: регистрация, вход, выход, управление пользователями.

Все адреса — из задания. Коды ответов семантические:
201 — создано, 200 — успех, 204 — без тела, 400 — ошибка валидации,
401 — не аутентифицирован, 403 — нет прав, 404 — не найдено, 409 — конфликт.
"""

import logging

from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.db.models import Q
from django.utils.decorators import method_decorator
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsAdmin
from apps.accounts.serializers import (
    AdminUserUpdateSerializer,
    CurrentUserSerializer,
    LoginSerializer,
    RegisterSerializer,
    UserSerializer,
    WithStorageStats,
)
from apps.common.csrf import csrf_protect_json
from apps.storage.models import StoredFile
from apps.storage.services import remove_user_storage

logger = logging.getLogger('mycloud')


@method_decorator(csrf_protect_json, name='dispatch')
class RegisterView(APIView):
    """POST /api/auth/register/ — регистрация.

    Единственный вызов без требования аутентификации.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        logger.info('Зарегистрирован пользователь %s', user.login)

        # Сразу авторизуем: пользователю не нужно вводить пароль повторно.
        auth_login(request, user, backend='django.contrib.auth.backends.ModelBackend')

        return Response(
            CurrentUserSerializer(user).data,
            status=status.HTTP_201_CREATED,
        )


@method_decorator(csrf_protect_json, name='dispatch')
class LoginView(APIView):
    """POST /api/auth/login/ — вход по логину и паролю."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        login_value = serializer.validated_data['login'].strip()
        password = serializer.validated_data['password']

        # Разделяем «нет такого логина» и «неверный пароль»: задание
        # требует проверять наличие логина в БД отдельно от пароля.
        user_exists = User.objects.filter(login__iexact=login_value).exists()
        if not user_exists:
            logger.warning('Попытка входа с несуществующим логином: %s', login_value)
            return Response(
                {'detail': 'Пользователь с таким логином не найден.', 'field': 'login'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        user = authenticate(request, username=login_value, password=password)
        if user is None:
            logger.warning('Неверный пароль для логина %s', login_value)
            return Response(
                {'detail': 'Неверный пароль.', 'field': 'password'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not user.is_active:
            return Response(
                {'detail': 'Учётная запись заблокирована.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        auth_login(request, user, backend='django.contrib.auth.backends.ModelBackend')
        logger.info('Вход выполнен: %s', user.login)

        return Response(CurrentUserSerializer(user).data, status=status.HTTP_200_OK)


class LogoutView(APIView):
    """POST /api/auth/logout/ — выход из системы."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        login_value = request.user.login
        auth_logout(request)
        logger.info('Выход выполнен: %s', login_value)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CurrentUserView(APIView):
    """GET /api/auth/me/ — кто я сейчас.

    Нужен клиенту при загрузке страницы, чтобы нарисовать меню
    в зависимости от состояния аутентификации.
    """

    permission_classes = [AllowAny]

    def get(self, request):
        if not request.user.is_authenticated:
            return Response({'authenticated': False, 'user': None})
        return Response({
            'authenticated': True,
            'user': CurrentUserSerializer(request.user).data,
        })


class UserListView(APIView):
    """GET /api/users/ — список пользователей. Только для администратора."""

    permission_classes = [IsAdmin]

    def get(self, request):
        queryset = WithStorageStats.annotate_users(User.objects.all())

        search = request.query_params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(login__icontains=search)
                | Q(full_name__icontains=search)
                | Q(email__icontains=search),
            )

        serializer = UserSerializer(queryset, many=True)
        return Response(serializer.data)


class UserDetailView(APIView):
    """DELETE /api/users/<id>/ — удалить, PATCH — сменить признак администратора."""

    permission_classes = [IsAdmin]

    def get_object(self, pk):
        try:
            return User.objects.get(pk=pk)
        except User.DoesNotExist:
            return None

    def delete(self, request, pk):
        user = self.get_object(pk)
        if user is None:
            return Response(
                {'detail': 'Пользователь не найден.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        if user.pk == request.user.pk:
            return Response(
                {'detail': 'Нельзя удалить собственную учётную запись.'},
                status=status.HTTP_409_CONFLICT,
            )
        if user.is_admin and User.objects.filter(is_admin=True).count() == 1:
            return Response(
                {'detail': 'Нельзя удалить последнего администратора.'},
                status=status.HTTP_409_CONFLICT,
            )

        login_value = user.login
        remove_user_storage(user)
        user.delete()
        logger.info('Пользователь удалён: %s (кем: %s)', login_value, request.user.login)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def patch(self, request, pk):
        user = self.get_object(pk)
        if user is None:
            return Response(
                {'detail': 'Пользователь не найден.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = AdminUserUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        is_admin = serializer.validated_data['is_admin']

        if user.pk == request.user.pk and not is_admin:
            return Response(
                {'detail': 'Нельзя снять права администратора с себя.'},
                status=status.HTTP_409_CONFLICT,
            )
        if user.is_admin and not is_admin and User.objects.filter(is_admin=True).count() == 1:
            return Response(
                {'detail': 'Нельзя снять права с последнего администратора.'},
                status=status.HTTP_409_CONFLICT,
            )

        user.is_admin = is_admin
        # Снятому администратору закрываем и django-admin.
        if not is_admin:
            user.is_staff = False
            user.is_superuser = False
        user.save(update_fields=['is_admin', 'is_staff', 'is_superuser'])

        logger.info(
            'Пользователю %s установлен is_admin=%s (кем: %s)',
            user.login, is_admin, request.user.login,
        )

        stats = WithStorageStats.annotate_users(User.objects.filter(pk=user.pk)).first()
        return Response(UserSerializer(stats).data)


class UserFilesCountView(APIView):
    """Служебный эндпоинт: сколько файлов у пользователя (для админки)."""

    permission_classes = [IsAdmin]

    def get(self, request, pk):
        count = StoredFile.objects.filter(owner_id=pk).count()
        return Response({'user_id': pk, 'files_count': count})


class CsrfTokenView(APIView):
    """GET /api/auth/csrf/ — выдать CSRF-токен и поставить cookie.

    Django защищает POST/PATCH/DELETE от CSRF. Для SPA это значит:
    клиент сначала забирает токен, а затем отправляет его в заголовке
    X-CSRFToken с каждым изменяющим запросом. Так защита остаётся
    включённой, а не отключается ради удобства.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        from django.middleware.csrf import get_token

        token = get_token(request)
        return Response({'csrfToken': token})
