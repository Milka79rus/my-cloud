"""Менеджер для работы с файлами на диске.

Вся файловая логика собрана здесь, чтобы вьюхи оставались тонкими
и не знали, как именно устроены папки.
"""

import logging
import os
import uuid
from pathlib import Path

from django.conf import settings
from django.db import models
from django.utils import timezone

logger = logging.getLogger('mycloud')


def user_directory(user) -> Path:
    """Абсолютный путь к папке хранилища пользователя."""
    return Path(settings.STORAGE_ROOT) / user.storage_path


def ensure_user_directory(user) -> Path:
    """Создать папку пользователя, если её ещё нет."""
    path = user_directory(user)
    path.mkdir(parents=True, exist_ok=True)
    return path


def make_stored_name(original_name: str) -> str:
    """Сгенерировать безопасное уникальное имя файла на диске.

    Расширение сохраняем — по нему сервер и браузер определяют тип
    файла. Остальное заменяем на UUID, поэтому:
    * имена не конфликтуют никогда;
    * в имени нет пользовательских данных и путей;
    * невозможно подсунуть «../» и выйти за пределы папки.
    """
    suffix = Path(original_name).suffix.lower()
    # Ограничим расширение разумной длиной, чтобы не поймать мусор.
    if len(suffix) > 16 or not suffix.replace('.', '').isalnum():
        suffix = ''
    return f'{uuid.uuid4().hex}{suffix}'


class StoredFileManager(models.Manager):
    """Операции с файлами: создание, удаление, отметка скачивания."""

    def create_file(self, *, owner, uploaded_file, comment: str = ''):
        """Сохранить загруженный файл на диск и создать запись в БД."""
        from apps.storage.models import StoredFile

        directory = ensure_user_directory(owner)
        original_name = os.path.basename(uploaded_file.name) or 'file'
        stored_name = make_stored_name(original_name)
        target = directory / stored_name

        size = 0
        with open(target, 'wb') as destination:
            for chunk in uploaded_file.chunks():
                destination.write(chunk)
                size += len(chunk)

        relative_path = f'{owner.storage_path}/{stored_name}'

        record = self.create(
            owner=owner,
            original_name=original_name[:255],
            stored_name=stored_name,
            relative_path=relative_path,
            size=size,
            comment=comment or '',
        )
        logger.info('Файл загружен: %s -> %s (%d байт)', original_name, relative_path, size)
        return record

    def mark_downloaded(self, record):
        """Отметить дату последнего скачивания."""
        record.last_downloaded_at = timezone.now()
        record.save(update_fields=['last_downloaded_at'])
        return record

    def delete_file(self, record):
        """Удалить файл с диска и запись из БД."""
        path = Path(settings.STORAGE_ROOT) / record.relative_path
        try:
            if path.exists():
                path.unlink()
        except OSError as error:
            # Не роняем запрос из-за файловой системы: запись всё равно
            # удалим, иначе пользователь увидит файл, который уже не открыть.
            logger.error('Не удалось удалить файл с диска %s: %s', path, error)
        logger.info('Файл удалён: %s', record.relative_path)
        return self._delete_record(record)

    def _delete_record(self, record):
        record.delete()
        return None
