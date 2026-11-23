"""Единый обработчик исключений DRF.

Задание требует, чтобы все ошибки API возвращались в формате JSON
вместе с корректным HTTP-статусом. DRF по умолчанию так и делает, но
для необработанных исключений (500) отдаёт HTML или пустой ответ.
Здесь мы приводим любой ответ к единому виду:

    {"detail": "...", "errors": {...}}

Поле errors присутствует только для ошибок валидации.
"""

import logging

from django.http import Http404
from rest_framework import status
from rest_framework.exceptions import APIException, PermissionDenied
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger('mycloud')


def json_exception_handler(exc, context):
    """Обёртка над стандартным обработчиком DRF."""
    response = drf_exception_handler(exc, context)

    view_name = context.get('view').__class__.__name__ if context.get('view') else 'unknown'

    if response is None:
        # Необработанное исключение — не отдаём трейсбек пользователю.
        logger.error('Необработанная ошибка в %s: %s', view_name, exc, exc_info=True)
        return Response(
            {'detail': 'Внутренняя ошибка сервера.'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    data = response.data

    # Ошибки валидации приходят словарём {поле: [сообщения]}.
    if isinstance(data, dict) and 'detail' not in data:
        first_error = _first_message(data)
        response.data = {'detail': first_error, 'errors': data}
    elif isinstance(data, list):
        response.data = {'detail': _first_message({'non_field_errors': data}), 'errors': data}
    elif isinstance(data, dict) and 'detail' in data:
        response.data = {'detail': str(data['detail'])}

    status_code = response.status_code
    if status_code >= status.HTTP_500_INTERNAL_SERVER_ERROR:
        logger.error('%s в %s: %s', status_code, view_name, exc)
    elif status_code in (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN):
        logger.warning('%s в %s: %s', status_code, view_name, exc)
    else:
        logger.info('%s в %s: %s', status_code, view_name, exc)

    return response


def _first_message(errors) -> str:
    """Достать первое человекочитаемое сообщение из структуры ошибок."""
    if isinstance(errors, str):
        return errors
    if isinstance(errors, list):
        for item in errors:
            message = _first_message(item)
            if message:
                return message
        return 'Ошибка валидации.'
    if isinstance(errors, dict):
        for field, value in errors.items():
            message = _first_message(value)
            if message:
                return f'{field}: {message}' if field != 'non_field_errors' else message
    return 'Ошибка валидации.'


__all__ = ['json_exception_handler', 'Http404', 'PermissionDenied', 'APIException']
