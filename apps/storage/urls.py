"""Маршруты файлового хранилища."""

from django.urls import path

from apps.storage import views

urlpatterns = [
    # Хранилище текущего пользователя (или чужое, если админ).
    path('files/', views.FileListView.as_view(), name='file-list'),

    # Действия над конкретным файлом.
    path('files/<int:pk>/', views.FileDetailView.as_view(), name='file-detail'),
    path('files/<int:pk>/rename/', views.FileRenameView.as_view(), name='file-rename'),
    path('files/<int:pk>/comment/', views.FileCommentView.as_view(), name='file-comment'),
    path('files/<int:pk>/download/', views.FileDownloadView.as_view(), name='file-download'),

    # Публичный доступ по специальной ссылке — без аутентификации.
    path('public/<str:token>/', views.PublicFileDownloadView.as_view(), name='public-download'),
    path(
        'public/<str:token>/preview/',
        views.PublicFilePreviewView.as_view(), name='public-preview',
    ),
]
