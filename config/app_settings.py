"""Параметры приложения My Cloud.

Требование задания: настройки приложения (подключение к БД, размещение
файлового хранилища, лимиты, данные администратора) должны быть вынесены
в отдельный модуль, а не размазаны по коду.

Значения читаются из переменных окружения. Для локального запуска
переменные берутся из файла .env (см. .env.example), который
подхватывается функцией load_dotenv() ниже. На сервере те же значения
задаются через systemd EnvironmentFile или панель хостинга.
"""

import os
from pathlib import Path

# Корень репозитория: .../my-cloud
BASE_DIR = Path(__file__).resolve().parent.parent


def load_dotenv(path: Path = BASE_DIR / '.env') -> None:
    """Простой парсер .env без внешних зависимостей.

    Формат строки: KEY=value. Пустые строки и строки, начинающиеся с #,
    пропускаются. Уже заданные переменные окружения не перезаписываются,
    чтобы приоритет оставался за настоящим окружением системы.
    """
    if not path.exists():
        return
    for line in path.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, _, value = line.partition('=')
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


load_dotenv()


def env(name: str, default=None) -> str | None:
    """Вернуть значение переменной окружения или значение по умолчанию."""
    value = os.environ.get(name)
    return default if value is None or value == '' else value


def env_bool(name: str, default: bool = False) -> bool:
    raw = env(name)
    if raw is None:
        return default
    return raw.strip().lower() in {'1', 'true', 'yes', 'on'}


def env_int(name: str, default: int) -> int:
    raw = env(name)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def env_list(name: str, default: list[str] | None = None) -> list[str]:
    raw = env(name)
    if raw is None:
        return list(default or [])
    return [item.strip() for item in raw.split(',') if item.strip()]


# --- Общие настройки Django ------------------------------------------------

SECRET_KEY = env('DJANGO_SECRET_KEY', 'dev-insecure-key-change-me-in-production')
DEBUG = env_bool('DJANGO_DEBUG', True)
ALLOWED_HOSTS = env_list('DJANGO_ALLOWED_HOSTS', ['localhost', '127.0.0.1'])
CSRF_TRUSTED_ORIGINS = env_list('DJANGO_CSRF_TRUSTED_ORIGINS', [])

# --- Подключение к PostgreSQL ---------------------------------------------

DB_ENGINE = env('DB_ENGINE', 'django.db.backends.postgresql')
DB_NAME = env('DB_NAME', 'mycloud')
DB_USER = env('DB_USER', 'mycloud_user')
DB_PASSWORD = env('DB_PASSWORD', 'mycloud_pass')
DB_HOST = env('DB_HOST', 'localhost')
DB_PORT = env('DB_PORT', '5432')

# --- Файловое хранилище ----------------------------------------------------

# Базовая папка, внутри которой лежат папки пользователей.
STORAGE_ROOT = Path(env('STORAGE_ROOT', str(BASE_DIR / 'storage_data'))).resolve()

# Максимальный размер одного загружаемого файла, байт (по умолчанию 100 МБ).
MAX_UPLOAD_SIZE = env_int('MAX_UPLOAD_SIZE', 100 * 1024 * 1024)

# Сколько секунд живёт сессия пользователя (по умолчанию 7 суток).
SESSION_COOKIE_AGE = env_int('SESSION_COOKIE_AGE', 60 * 60 * 24 * 7)

# --- Учётная запись администратора, создаваемая миграцией ------------------

ADMIN_LOGIN = env('ADMIN_LOGIN', 'admin')
ADMIN_PASSWORD = env('ADMIN_PASSWORD', 'Admin123!')
ADMIN_EMAIL = env('ADMIN_EMAIL', 'admin@mycloud.local')
ADMIN_FULL_NAME = env('ADMIN_FULL_NAME', 'Администратор системы')

# --- Уровень логирования ---------------------------------------------------

# DEBUG | INFO | WARNING | ERROR
LOG_LEVEL = env('LOG_LEVEL', 'INFO').upper()
