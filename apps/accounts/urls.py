"""Маршруты приложения accounts."""

from django.urls import path

from apps.accounts import views

urlpatterns = [
    # Регистрация — единственный вызов без аутентификации.
    path('auth/register/', views.RegisterView.as_view(), name='auth-register'),
    path('auth/login/', views.LoginView.as_view(), name='auth-login'),
    path('auth/logout/', views.LogoutView.as_view(), name='auth-logout'),
    path('auth/me/', views.CurrentUserView.as_view(), name='auth-me'),
    path('auth/csrf/', views.CsrfTokenView.as_view(), name='auth-csrf'),

    # Управление пользователями — только администратор.
    path('users/', views.UserListView.as_view(), name='user-list'),
    path('users/<int:pk>/', views.UserDetailView.as_view(), name='user-detail'),
    path(
        'users/<int:pk>/files-count/',
        views.UserFilesCountView.as_view(), name='user-files-count',
    ),
]
