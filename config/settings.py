"""Настройки Django для проекта My Cloud.

Все прикладные параметры (БД, хранилище, лимиты, администратор) собраны
в config/app_settings.py — этого требует задание. Здесь только их
подстановка в стандартные настройки Django.
"""

import sys

from config import app_settings as app

BASE_DIR = app.BASE_DIR

# --- Безопасность ----------------------------------------------------------

SECRET_KEY = app.SECRET_KEY
DEBUG = app.DEBUG
ALLOWED_HOSTS = app.ALLOWED_HOSTS
CSRF_TRUSTED_ORIGINS = app.CSRF_TRUSTED_ORIGINS

# --- Приложения ------------------------------------------------------------

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'corsheaders',
    'apps.accounts',
    'apps.storage',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# --- База данных -----------------------------------------------------------

DATABASES = {
    'default': {
        'ENGINE': app.DB_ENGINE,
        'NAME': app.DB_NAME,
        'USER': app.DB_USER,
        'PASSWORD': app.DB_PASSWORD,
        'HOST': app.DB_HOST,
        'PORT': app.DB_PORT,
    },
}

# --- Аутентификация --------------------------------------------------------

AUTH_USER_MODEL = 'accounts.User'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
     'OPTIONS': {'min_length': 6}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LOGIN_URL = '/api/auth/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/'

# --- Интернационализация ---------------------------------------------------

LANGUAGE_CODE = 'ru-ru'
TIME_ZONE = 'Europe/Moscow'
USE_I18N = True
USE_TZ = True

# --- Статика и медиа -------------------------------------------------------

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static'] if (BASE_DIR / 'static').exists() else []

# Собранный фронтенд. Vite кладёт сборку сюда (см. frontend/vite.config.js),
# Django отдаёт index.html и ассеты из этой папки.
FRONTEND_DIST = app.env('FRONTEND_DIST', str(BASE_DIR / 'frontend_dist'))

# Файлы пользователей лежат вне MEDIA_ROOT — ими управляет приложение,
# а не стандартный FileField, см. apps/storage/models.py.
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Базовая папка файлового хранилища. Требование задания:
# настраивается как параметр системы (см. config/app_settings.py).
STORAGE_ROOT = app.STORAGE_ROOT

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# --- Django REST Framework -------------------------------------------------

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
    # Ошибки всегда в JSON — требование задания.
    'EXCEPTION_HANDLER': 'apps.common.exceptions.json_exception_handler',
    'UNAUTHENTICATED_USER': 'django.contrib.auth.models.AnonymousUser',
}

# --- Сессии ----------------------------------------------------------------

SESSION_ENGINE = 'django.contrib.sessions.backends.db'
SESSION_COOKIE_AGE = app.SESSION_COOKIE_AGE
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = 'Lax'

# --- Загрузка файлов -------------------------------------------------------

# Лимит на один файл — используется в сериализаторе загрузки.
MAX_UPLOAD_SIZE = app.MAX_UPLOAD_SIZE

DATA_UPLOAD_MAX_MEMORY_SIZE = app.MAX_UPLOAD_SIZE
FILE_UPLOAD_MAX_MEMORY_SIZE = 2.5 * 1024 * 1024  # крупные файлы сразу на диск

# --- CORS (нужен только при разработке, когда фронт на другом порту) ------

CORS_ALLOWED_ORIGINS = app.env_list(
    'CORS_ALLOWED_ORIGINS',
    ['http://localhost:5173', 'http://127.0.0.1:5173'],
)
CORS_ALLOW_CREDENTIALS = True

# --- Логирование -----------------------------------------------------------

LOG_LEVEL = app.LOG_LEVEL

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{asctime} [{levelname}] {name}: {message}',
            'datefmt': '%Y-%m-%d %H:%M:%S',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
            'stream': sys.stdout,
        },
    },
    'root': {
        'handlers': ['console'],
        'level': LOG_LEVEL,
    },
    'loggers': {
        'django.request': {
            'handlers': ['console'],
            'level': 'WARNING',
            'propagate': False,
        },
        'mycloud': {
            'handlers': ['console'],
            'level': LOG_LEVEL,
            'propagate': False,
        },
    },
}
