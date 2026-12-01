"""Юнит-тесты приложения accounts.

Три уровня проверки:

1. валидаторы из apps/common/validators.py — правила из задания
   (логин, email, пароль);
2. RegisterSerializer — проверка входных данных и создание пользователя;
3. API и права доступа — регистрация, вход, выход и запрет на раздел
   управления пользователями всем, кроме администратора.

Запуск: python manage.py test apps.accounts -v 2
"""

from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient, APIRequestFactory, APITestCase

from apps.accounts.models import User
from apps.accounts.permissions import IsAdmin
from apps.accounts.serializers import RegisterSerializer
from apps.common.validators import (
    validate_email,
    validate_login,
    validate_password,
)

VALID_PASSWORD = 'Passw0rd!'


class PasswordValidatorTests(SimpleTestCase):
    """Правила пароля: ≥ 6 символов, заглавная буква, цифра, спецсимвол."""

    def test_strong_password_accepted(self):
        self.assertEqual(validate_password(VALID_PASSWORD), VALID_PASSWORD)

    def test_password_of_min_length_accepted(self):
        # Ровно 6 символов — нижняя граница из задания.
        self.assertEqual(validate_password('Pa0!aa'), 'Pa0!aa')

    def test_short_password_rejected(self):
        with self.assertRaises(ValidationError):
            validate_password('Pa0!')

    def test_password_without_uppercase_rejected(self):
        with self.assertRaises(ValidationError):
            validate_password('passw0rd!')

    def test_password_without_digit_rejected(self):
        with self.assertRaises(ValidationError):
            validate_password('Password!')

    def test_password_without_special_char_rejected(self):
        with self.assertRaises(ValidationError):
            validate_password('Passw0rd')

    def test_empty_password_rejected(self):
        with self.assertRaises(ValidationError):
            validate_password('')


class LoginAndEmailValidatorTests(SimpleTestCase):
    """Правила логина и email из задания."""

    def test_valid_logins_accepted(self):
        for login in ('user1', 'User123', 'a' + '1' * 19):
            with self.subTest(login=login):
                self.assertEqual(validate_login(login), login)

    def test_invalid_logins_rejected(self):
        invalid = (
            '1user',          # начинается с цифры
            'us',             # короче 4 символов
            'a' + '1' * 20,   # длиннее 20 символов
            'user_name',      # подчёркивание
            'user name',      # пробел
            'юзер1',          # кириллица
        )
        for login in invalid:
            with self.subTest(login=login):
                with self.assertRaises(ValidationError):
                    validate_login(login)

    def test_valid_email_accepted(self):
        self.assertEqual(validate_email('user@example.com'), 'user@example.com')

    def test_invalid_emails_rejected(self):
        for email in ('user@example', 'user.example.com', 'user@.com', '@example.com'):
            with self.subTest(email=email):
                with self.assertRaises(ValidationError):
                    validate_email(email)


class RegisterSerializerTests(TestCase):
    """Сериализатор регистрации: проверка данных и создание пользователя."""

    def setUp(self):
        self.payload = {
            'login': 'Ivan1',
            'full_name': 'Иван Иванов',
            'email': 'ivan@example.com',
            'password': VALID_PASSWORD,
        }

    def test_valid_data_creates_user(self):
        serializer = RegisterSerializer(data=self.payload)
        self.assertTrue(serializer.is_valid(), serializer.errors)

        user = serializer.save()

        self.assertEqual(user.login, 'Ivan1')
        self.assertEqual(user.email, 'ivan@example.com')
        self.assertTrue(user.check_password(VALID_PASSWORD), 'пароль должен быть захеширован')
        self.assertFalse(user.is_admin, 'новый пользователь не администратор')
        self.assertTrue(user.storage_path, 'папка хранилища должна быть создана')

    def test_password_is_write_only(self):
        serializer = RegisterSerializer(data=self.payload)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        self.assertNotIn('password', serializer.data)

    def test_weak_password_rejected(self):
        for password in ('Pa0!', 'passw0rd!', 'Password!', 'Passw0rd'):
            with self.subTest(password=password):
                serializer = RegisterSerializer(data={**self.payload, 'password': password})
                self.assertFalse(serializer.is_valid())
                self.assertIn('password', serializer.errors)

    def test_duplicate_login_rejected_case_insensitive(self):
        User.objects.create_user(
            login='Ivan1', password=VALID_PASSWORD,
            full_name='Иван', email='first@example.com',
        )
        serializer = RegisterSerializer(data={**self.payload, 'login': 'ivan1'})

        self.assertFalse(serializer.is_valid())
        self.assertIn('login', serializer.errors)

    def test_duplicate_email_rejected_case_insensitive(self):
        User.objects.create_user(
            login='Petr1', password=VALID_PASSWORD,
            full_name='Пётр', email='ivan@example.com',
        )
        serializer = RegisterSerializer(data={**self.payload, 'email': 'IVAN@example.com'})

        self.assertFalse(serializer.is_valid())
        self.assertIn('email', serializer.errors)

    def test_short_full_name_rejected(self):
        serializer = RegisterSerializer(data={**self.payload, 'full_name': ' A '})

        self.assertFalse(serializer.is_valid())
        self.assertIn('full_name', serializer.errors)


class AuthApiTests(APITestCase):
    """Регистрация, вход и выход через API."""

    def setUp(self):
        self.client = APIClient()
        self.credentials = {'login': 'Ivan1', 'password': VALID_PASSWORD}

    def test_register_returns_201_and_signs_in(self):
        response = self.client.post('/api/auth/register/', {
            'login': 'Ivan1',
            'full_name': 'Иван Иванов',
            'email': 'ivan@example.com',
            'password': VALID_PASSWORD,
        }, format='json')

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['login'], 'Ivan1')
        self.assertNotIn('password', response.data)
        self.assertTrue(User.objects.filter(login='Ivan1').exists())

        # Пользователь сразу авторизован — fetch без повторного входа.
        me = self.client.get('/api/auth/me/')
        self.assertTrue(me.data['authenticated'])
        self.assertEqual(me.data['user']['login'], 'Ivan1')

    def test_register_with_weak_password_returns_400(self):
        response = self.client.post('/api/auth/register/', {
            'login': 'Ivan1',
            'full_name': 'Иван Иванов',
            'email': 'ivan@example.com',
            'password': '123456',
        }, format='json')

        self.assertEqual(response.status_code, 400)
        # Обработчик ошибок (apps/common/exceptions.py) кладёт поля в 'errors'.
        self.assertIn('password', response.data['errors'])
        self.assertFalse(User.objects.filter(login='Ivan1').exists())

    def test_login_success(self):
        User.objects.create_user(
            login='Ivan1', password=VALID_PASSWORD,
            full_name='Иван', email='ivan@example.com',
        )

        response = self.client.post('/api/auth/login/', self.credentials, format='json')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['login'], 'Ivan1')
        self.assertTrue(self.client.get('/api/auth/me/').data['authenticated'])

    def test_login_with_unknown_login_returns_401(self):
        response = self.client.post('/api/auth/login/', self.credentials, format='json')

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data['field'], 'login')

    def test_login_with_wrong_password_returns_401(self):
        User.objects.create_user(
            login='Ivan1', password=VALID_PASSWORD,
            full_name='Иван', email='ivan@example.com',
        )

        response = self.client.post(
            '/api/auth/login/',
            {'login': 'Ivan1', 'password': 'Wrong0rd!'},
            format='json',
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data['field'], 'password')

    def test_logout_ends_session(self):
        User.objects.create_user(
            login='Ivan1', password=VALID_PASSWORD,
            full_name='Иван', email='ivan@example.com',
        )
        self.client.post('/api/auth/login/', self.credentials, format='json')

        response = self.client.post('/api/auth/logout/')

        self.assertEqual(response.status_code, 204)
        self.assertFalse(self.client.get('/api/auth/me/').data['authenticated'])


class AdminPermissionTests(APITestCase):
    """Права доступа: раздел пользователей только для администратора."""

    def setUp(self):
        self.client = APIClient()
        self.factory = APIRequestFactory()

        self.admin = User.objects.create_user(
            login='Admin1', password=VALID_PASSWORD,
            full_name='Администратор', email='admin@example.com',
            is_admin=True,
        )
        self.regular = User.objects.create_user(
            login='User1', password=VALID_PASSWORD,
            full_name='Обычный', email='user@example.com',
        )

    # --- сам класс разрешения ---

    def test_permission_denies_anonymous(self):
        request = self.factory.get('/api/users/')
        request.user = AnonymousUser()

        self.assertFalse(IsAdmin().has_permission(request, None))

    def test_permission_denies_regular_user(self):
        request = self.factory.get('/api/users/')
        request.user = self.regular

        self.assertFalse(IsAdmin().has_permission(request, None))

    def test_permission_allows_admin(self):
        request = self.factory.get('/api/users/')
        request.user = self.admin

        self.assertTrue(IsAdmin().has_permission(request, None))

    # --- проверка через API ---

    def test_user_list_forbidden_for_anonymous(self):
        response = self.client.get('/api/users/')

        self.assertIn(response.status_code, (401, 403))

    def test_user_list_forbidden_for_regular_user(self):
        self.client.force_authenticate(self.regular)

        response = self.client.get('/api/users/')

        self.assertEqual(response.status_code, 403)

    def test_user_list_allowed_for_admin(self):
        self.client.force_authenticate(self.admin)

        response = self.client.get('/api/users/')

        self.assertEqual(response.status_code, 200)
        logins = {row['login'] for row in response.data}
        # В тестовой БД уже есть администратор из миграции 0002_create_admin,
        # поэтому проверяем вхождение, а не точный состав списка.
        self.assertIn('Admin1', logins)
        self.assertIn('User1', logins)
        # Статистика по хранилищу приходит вместе со списком.
        self.assertIn('files_count', response.data[0])
        self.assertIn('files_size', response.data[0])

    def test_regular_user_cannot_delete_other_user(self):
        self.client.force_authenticate(self.regular)

        response = self.client.delete(f'/api/users/{self.admin.pk}/')

        self.assertEqual(response.status_code, 403)
        self.assertTrue(User.objects.filter(pk=self.admin.pk).exists())

    def test_admin_cannot_delete_self(self):
        self.client.force_authenticate(self.admin)

        response = self.client.delete(f'/api/users/{self.admin.pk}/')

        self.assertEqual(response.status_code, 409)
        self.assertTrue(User.objects.filter(pk=self.admin.pk).exists())

    def test_admin_can_delete_regular_user(self):
        self.client.force_authenticate(self.admin)

        response = self.client.delete(f'/api/users/{self.regular.pk}/')

        self.assertEqual(response.status_code, 204)
        self.assertFalse(User.objects.filter(pk=self.regular.pk).exists())

