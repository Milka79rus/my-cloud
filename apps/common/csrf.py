"""CSRF-защита для представлений DRF, доступных без аутентификации.

Зачем отдельный декоратор, а не готовый csrf_protect из Django.

DRF снимает CSRF-проверку с каждой вьюхи: APIView.as_view() оборачивает
представление в csrf_exempt. SessionAuthentication проверяет CSRF только для аутентифицированных
пользователей. Поэтому для регистрации и входа требуется
отдельная проверка CSRF.
Для регистрации и входа пользователя ещё нет, поэтому DRF не проверяет
ничего, и запрос без токена проходит.

Почему JSON, а не csrf_protect напрямую: стандартный csrf_protect возвращает
HTML-страницу «CSRF verification failed». Задание требует, чтобы ошибки API
всегда были в JSON, поэтому результат проверки переупаковывается в тот же
формат, что и остальные ошибки проекта.

Проверка выполняется тем же классом, что и в middleware, а не самописным
сравнением токенов: так сохраняется поведение Django, включая флаг
_dont_enforce_csrf_checks, который выставляет тестовый клиент.
"""

from functools import wraps

from django.http import JsonResponse
from django.middleware.csrf import CsrfViewMiddleware

CSRF_FAILURE_MESSAGE = (
    'CSRF-токен отсутствует или устарел. Обновите страницу и повторите действие.'
)

# Отдельный экземпляр middleware: нужен только метод process_view.
_csrf_middleware = CsrfViewMiddleware(lambda request: None)


def csrf_protect_json(view_func):
    """Проверить CSRF-токен и вернуть ошибку в JSON, если он неверный."""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        response = _csrf_middleware.process_view(request, view_func, args, kwargs)
        if response is not None:
            return JsonResponse(
                {
                    'detail': CSRF_FAILURE_MESSAGE,
                    'errors': {'csrf': [CSRF_FAILURE_MESSAGE]},
                },
                status=403,
            )
        return view_func(request, *args, **kwargs)

    return wrapper
