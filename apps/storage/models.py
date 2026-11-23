"""Модели файлового хранилища.

Задание требует хранить по каждому файлу: оригинальное имя, размер,
дату загрузки, дату последнего скачивания, комментарий, путь к файлу
в хранилище и специальную ссылку для внешнего доступа.
"""

import uuid

from django.conf import settings
from django.db import models

from apps.storage.managers import StoredFileManager


def generate_public_token() -> str:
    """Токен для специальной ссылки.

    Требование: ссылка максимально обезличена — без логина, без имени
    папки хранилища и без оригинального имени файла. Поэтому это просто
    случайный UUID4 в hex-виде.
    """
    return uuid.uuid4().hex


class StoredFile(models.Model):
    """Файл, загруженный пользователем в своё хранилище."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='files',
        verbose_name='владелец',
    )

    original_name = models.CharField('оригинальное имя', max_length=255)

    # Имя файла на диске внутри папки пользователя. Не совпадает
    # с оригинальным: два пользователя могут загрузить «отчёт.pdf»,
    # а внутри одной папки файлы с одинаковыми именами тоже не должны
    # конфликтовать при повторной загрузке.
    stored_name = models.CharField('имя на диске', max_length=255, unique=True)

    # Путь относительно STORAGE_ROOT. Дублирует owner.storage_path
    # и stored_name, но хранится явно — так требует задание.
    relative_path = models.CharField('путь в хранилище', max_length=512)

    size = models.BigIntegerField('размер, байт')
    comment = models.TextField('комментарий', blank=True, default='')

    public_token = models.CharField(
        'токен специальной ссылки',
        max_length=64,
        unique=True,
        default=generate_public_token,
        editable=False,
    )

    uploaded_at = models.DateTimeField('дата загрузки', auto_now_add=True)
    last_downloaded_at = models.DateTimeField('дата последнего скачивания', null=True, blank=True)

    objects = StoredFileManager()

    class Meta:
        verbose_name = 'файл'
        verbose_name_plural = 'файлы'
        ordering = ['-uploaded_at']
        indexes = [
            models.Index(fields=['owner', '-uploaded_at']),
        ]

    def __str__(self) -> str:
        return f'{self.original_name} ({self.owner.login})'

    @property
    def public_url_path(self) -> str:
        """Относительный адрес скачивания по специальной ссылке."""
        return f'/api/public/{self.public_token}/'
