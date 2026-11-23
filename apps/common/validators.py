"""Валидаторы входных данных.

Ограничения взяты дословно из задания:

* логин — только латинские буквы и цифры, первый символ — буква,
  длина от 4 до 20 символов;
* email — соответствие формату адреса электронной почты;
* пароль — не менее 6 символов, минимум одна заглавная буква,
  одна цифра и один специальный символ.

Валидаторы продублированы на клиенте (frontend/src/utils/validators.js),
чтобы пользователь видел ошибку до отправки запроса. Серверная проверка
остаётся главной: клиентскую можно обойти.
"""

import re

from django.core.exceptions import ValidationError

# Логин: первая буква, дальше буквы и цифры, всего 4–20 символов.
LOGIN_RE = re.compile(r'^[A-Za-z][A-Za-z0-9]{3,19}$')

# Email: намеренно строгий, но без фанатизма — проверяем общую структуру.
EMAIL_RE = re.compile(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')

SPECIAL_CHARS = r'!@#$%^&*()_+\-=\[\]{};:\'",.<>/?\\|`~'

LOGIN_MESSAGE = (
    'Логин должен содержать только латинские буквы и цифры, '
    'начинаться с буквы и иметь длину от 4 до 20 символов.'
)
EMAIL_MESSAGE = 'Введите корректный email, например user@example.com.'
PASSWORD_MESSAGE = (
    'Пароль должен быть не короче 6 символов и содержать '
    'как минимум одну заглавную букву, одну цифру и один специальный символ.'
)


def validate_login(value: str) -> str:
    """Проверить логин по требованиям задания."""
    if not LOGIN_RE.match(value or ''):
        raise ValidationError(LOGIN_MESSAGE)
    return value


def validate_email(value: str) -> str:
    """Проверить email по требованиям задания."""
    if not EMAIL_RE.match(value or ''):
        raise ValidationError(EMAIL_MESSAGE)
    return value


def validate_password(value: str) -> str:
    """Проверить пароль по требованиям задания.

    Проверяем именно требования задания, а не набор валидаторов Django:
    так сообщение об ошибке объясняет пользователю, что не так.
    """
    value = value or ''
    if len(value) < 6:
        raise ValidationError(PASSWORD_MESSAGE)
    if not re.search(r'[A-ZА-ЯЁ]', value):
        raise ValidationError(PASSWORD_MESSAGE)
    if not re.search(r'\d', value):
        raise ValidationError(PASSWORD_MESSAGE)
    if not re.search(f'[{SPECIAL_CHARS}]', value):
        raise ValidationError(PASSWORD_MESSAGE)
    return value
