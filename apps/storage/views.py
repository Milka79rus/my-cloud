"""API файлового хранилища.

Права доступа — ключевая часть этого модуля:

* обычный пользователь видит и меняет только своё хранилище;
* администратор может обратиться к хранилищу любого пользователя,
  передав параметр ?user_id=<id> или ?login=<логин>;
* без параметра администратор работает со своим хранилищем.

Проверка вынесена в метод resolve_owner(), чтобы не дублировать её
в каждом обработчике.
"""

import logging
import mimetypes
from pathlib import Path

from django.conf import settings
from django.http import FileResponse
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.storage.models import StoredFile
from apps.storage.serializers import (
    FileCommentSerializer,
    FileRenameSerializer,
    FileUploadSerializer,
    StoredFileSerializer,
)

logger = logging.getLogger('mycloud')
# Предпросмотр отдаётся inline только для типов, которые браузер показывает
# без исполнения скриптов. SVG сюда намеренно не входит: внутри может быть
# <script>, и он выполнился бы в origin приложения.
INLINE_SAFE_TYPES = frozenset({
    'application/pdf',
    'image/gif',
    'image/jpeg',
    'image/png',
    'image/webp',
})


def get_file_for_user(request, file_id: int):
    """Найти файл и проверить, что у пользователя есть к нему доступ.

    Возвращает (record, None) при успехе или (None, Response) при ошибке.
    """
    try:
        record = StoredFile.objects.select_related('owner').get(pk=file_id)
    except StoredFile.DoesNotExist:
        return None, Response(
            {'detail': 'Файл не найден.'},
            status=status.HTTP_404_NOT_FOUND,
        )

    if record.owner_id != request.user.pk and not request.user.is_admin:
        logger.warning(
            'Отказ в доступе к файлу %s: пользователь %s не владелец',
            file_id, request.user.login,
        )
        return None, Response(
            {'detail': 'Нет доступа к этому файлу.'},
            status=status.HTTP_403_FORBIDDEN,
        )

    return record, None


class FileListView(APIView):
    """GET /api/files/ — список, POST /api/files/ — загрузка.

    Один класс на оба метода: Django выбирает обработчик по HTTP-методу
    внутри view, а не по отдельным маршрутам с одинаковым адресом.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user_id = request.query_params.get('user_id')
        login_value = request.query_params.get('login')

        if (user_id or login_value) and not request.user.is_admin:
            return Response(
                {'detail': 'Просмотр чужих хранилищ доступен только администратору.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        owner = request.user

        if request.user.is_admin and (user_id or login_value):
            try:
                if user_id:
                    owner = User.objects.get(pk=user_id)
                else:
                    owner = User.objects.get(login__iexact=login_value)
            except (User.DoesNotExist, ValueError):
                return Response(
                    {'detail': 'Пользователь не найден.'},
                    status=status.HTTP_404_NOT_FOUND,
                )

        records = StoredFile.objects.filter(owner=owner).order_by('-uploaded_at')
        serializer = StoredFileSerializer(records, many=True, context={'request': request})

        total_size = sum(record.size for record in records)

        return Response({
            'owner': {
                'id': owner.pk,
                'login': owner.login,
                'full_name': owner.full_name,
                'storage_path': owner.storage_path,
            },
            'files': serializer.data,
            'files_count': len(serializer.data),
            'files_size': total_size,
            'is_own_storage': owner.pk == request.user.pk,
        })

    def post(self, request):
        """Загрузить файл в хранилище (своё или чужое, если админ)."""
        user_id = request.query_params.get('user_id') or request.data.get('user_id')

        owner = request.user
        if user_id:
            if not request.user.is_admin:
                return Response(
                    {'detail': 'Загрузка в чужое хранилище доступна только администратору.'},
                    status=status.HTTP_403_FORBIDDEN,
                )
            try:
                owner = User.objects.get(pk=user_id)
            except (User.DoesNotExist, ValueError):
                return Response(
                    {'detail': 'Пользователь не найден.'},
                    status=status.HTTP_404_NOT_FOUND,
                )

        serializer = FileUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        record = StoredFile.objects.create_file(
            owner=owner,
            uploaded_file=serializer.validated_data['file'],
            comment=serializer.validated_data.get('comment', ''),
        )

        logger.info(
            'Загрузка: %s загрузил «%s» (%d байт) в хранилище %s',
            request.user.login, record.original_name, record.size, owner.login,
        )

        return Response(
            StoredFileSerializer(record, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class FileDetailView(APIView):
    """DELETE /api/files/<id>/ — удалить файл."""

    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        record, error = get_file_for_user(request, pk)
        if error:
            return error

        name = record.original_name
        StoredFile.objects.delete_file(record)
        logger.info('Файл «%s» удалён пользователем %s', name, request.user.login)
        return Response(status=status.HTTP_204_NO_CONTENT)


class FileRenameView(APIView):
    """PATCH /api/files/<id>/rename/ — переименовать файл."""

    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        record, error = get_file_for_user(request, pk)
        if error:
            return error

        serializer = FileRenameSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        old_name = record.original_name
        record.original_name = serializer.validated_data['original_name']
        record.save(update_fields=['original_name'])

        logger.info(
            'Файл переименован: «%s» -> «%s» (пользователь %s)',
            old_name, record.original_name, request.user.login,
        )

        return Response(StoredFileSerializer(record, context={'request': request}).data)


class FileCommentView(APIView):
    """PATCH /api/files/<id>/comment/ — изменить комментарий."""

    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        record, error = get_file_for_user(request, pk)
        if error:
            return error

        serializer = FileCommentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        record.comment = serializer.validated_data.get('comment', '')
        record.save(update_fields=['comment'])

        logger.info('Комментарий к файлу %s изменён', record.original_name)

        return Response(StoredFileSerializer(record, context={'request': request}).data)


class FileDownloadView(APIView):
    """GET /api/files/<id>/download/ — скачать файл (с проверкой прав)."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        record, error = get_file_for_user(request, pk)
        if error:
            return error

        path = Path(settings.STORAGE_ROOT) / record.relative_path
        if not path.exists():
            logger.error('Файл отсутствует на диске: %s', path)
            return Response(
                {'detail': 'Файл отсутствует на диске сервера.'},
                status=status.HTTP_410_GONE,
            )

        StoredFile.objects.mark_downloaded(record)
        logger.info(
            'Скачивание файла «%s» пользователем %s',
            record.original_name, request.user.login,
        )

        # Имя в ответе — оригинальное, а не UUID на диске. Требование задания.
        return FileResponse(
            open(path, 'rb'),
            as_attachment=True,
            filename=record.original_name,
            content_type='application/octet-stream',
        )


class PublicFileDownloadView(APIView):
    """GET /api/public/<token>/ — скачивание по специальной ссылке.

    Доступ без аутентификации: ссылка сама по себе является пропуском.
    Токен случаен, не содержит ни логина, ни имени папки, ни имени файла.
    """

    permission_classes = []
    authentication_classes = []

    def get(self, request, token):
        try:
            record = StoredFile.objects.select_related('owner').get(public_token=token)
        except StoredFile.DoesNotExist:
            logger.warning('Запрос по несуществующей ссылке: %s', token)
            return Response(
                {'detail': 'Ссылка недействительна.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        path = Path(settings.STORAGE_ROOT) / record.relative_path
        if not path.exists():
            logger.error('Файл по ссылке отсутствует на диске: %s', path)
            return Response(
                {'detail': 'Файл отсутствует на диске сервера.'},
                status=status.HTTP_410_GONE,
            )

        StoredFile.objects.mark_downloaded(record)
        logger.info(
            'Скачивание по публичной ссылке: «%s» (владелец %s)',
            record.original_name, record.owner.login,
        )

        return FileResponse(
            open(path, 'rb'),
            as_attachment=True,
            filename=record.original_name,
            content_type='application/octet-stream',
        )


class PublicFilePreviewView(APIView):
    """GET /api/public/<token>/preview/ — открыть в браузере.

    Отличие от download: Content-Disposition inline, браузер пытается
    показать файл сам (полезно для картинок и PDF).
    """

    permission_classes = []
    authentication_classes = []

    def get(self, request, token):
        try:
            record = StoredFile.objects.get(public_token=token)
        except StoredFile.DoesNotExist:
            return Response(
                {'detail': 'Ссылка недействительна.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        path = Path(settings.STORAGE_ROOT) / record.relative_path
        if not path.exists():
            return Response(
                {'detail': 'Файл отсутствует на диске сервера.'},
                status=status.HTTP_410_GONE,
            )

        mime, _ = mimetypes.guess_type(record.original_name)
        inline = mime in INLINE_SAFE_TYPES

        response = FileResponse(
            open(path, 'rb'),
            as_attachment=not inline,
            filename=record.original_name,
            content_type=mime if inline else 'application/octet-stream',
        )
        # Браузер не должен угадывать тип сам: иначе загруженный .svg или .html
        # исполнится в origin приложения.
        response['X-Content-Type-Options'] = 'nosniff'
        return response
