"""Сервисные функции хранилища: доступ к папкам, проверка прав, очистка."""

import logging
import shutil
from pathlib import Path

from django.conf import settings
from django.db.models import Count, Sum

logger = logging.getLogger('mycloud')


def storage_root() -> Path:
    """Базовый путь к хранилищу всех пользователей."""
    return Path(settings.STORAGE_ROOT)


def user_directory(user) -> Path:
    """Путь к папке хранилища пользователя."""
    return storage_root() / user.storage_path


def remove_user_storage(user) -> None:
    """Удалить папку пользователя со всеми файлами.

    Вызывается при удалении пользователя администратором, чтобы
    на диске не оставались «осиротевшие» файлы.
    """
    directory = user_directory(user)
    try:
        if directory.exists():
            shutil.rmtree(directory)
            logger.info('Папка хранилища удалена: %s', directory)
    except OSError as error:
        logger.error('Не удалось удалить папку %s: %s', directory, error)


def storage_stats(user) -> dict:
    """Количество и суммарный размер файлов пользователя."""
    from apps.storage.models import StoredFile

    aggregate = StoredFile.objects.filter(owner=user).aggregate(
        count=Count('id'),
        total=Sum('size'),
    )
    return {
        'files_count': aggregate['count'] or 0,
        'files_size': aggregate['total'] or 0,
    }
