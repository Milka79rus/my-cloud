"""Сериализаторы файлового хранилища."""

from django.conf import settings
from rest_framework import serializers

from apps.storage.models import StoredFile


class StoredFileSerializer(serializers.ModelSerializer):
    """Файл в списке хранилища.

    Все поля из требований задания присутствуют: оригинальное имя,
    комментарий, размер, дата загрузки, дата последнего скачивания,
    специальная ссылка. Путь к файлу на диске и stored_name наружу
    не отдаём — это внутренние детали.
    """

    public_url = serializers.SerializerMethodField()
    owner_login = serializers.CharField(source='owner.login', read_only=True)

    class Meta:
        model = StoredFile
        fields = (
            'id', 'original_name', 'comment', 'size',
            'uploaded_at', 'last_downloaded_at',
            'public_token', 'public_url', 'owner_login',
        )
        read_only_fields = fields

    def get_public_url(self, record) -> str:
        """Полная специальная ссылка для внешних пользователей."""
        request = self.context.get('request')
        path = record.public_url_path
        if request is not None:
            return request.build_absolute_uri(path)
        return path


class FileUploadSerializer(serializers.Serializer):
    """Загрузка файла с комментарием."""

    file = serializers.FileField(required=True)
    comment = serializers.CharField(required=False, allow_blank=True, max_length=2000)

    def validate_file(self, value):
        if value.size == 0:
            raise serializers.ValidationError('Файл пустой.')
        if value.size > settings.MAX_UPLOAD_SIZE:
            limit_mb = settings.MAX_UPLOAD_SIZE // (1024 * 1024)
            raise serializers.ValidationError(
                f'Размер файла превышает {limit_mb} МБ.',
            )
        return value


class FileRenameSerializer(serializers.Serializer):
    """Переименование файла."""

    original_name = serializers.CharField(max_length=255)

    def validate_original_name(self, value: str) -> str:
        value = value.strip()
        if not value:
            raise serializers.ValidationError('Имя файла не может быть пустым.')
        if '/' in value or '\\' in value:
            raise serializers.ValidationError('Имя файла не должно содержать символов пути.')
        return value


class FileCommentSerializer(serializers.Serializer):
    """Изменение комментария."""

    comment = serializers.CharField(required=False, allow_blank=True, max_length=2000)


__all__ = [
    'StoredFileSerializer',
    'FileUploadSerializer',
    'FileRenameSerializer',
    'FileCommentSerializer',
]
