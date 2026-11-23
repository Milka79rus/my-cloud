"""Миграция создаёт учётную запись администратора.

Этого прямо требует задание:

    «В проекте созданы все миграции, необходимые для инициализации БД
    в работоспособное состояние, — создание БД, таблиц, пользователя
    admin с правами администратора.»

Данные берутся из config/app_settings.py, то есть из переменных
окружения ADMIN_LOGIN / ADMIN_PASSWORD / ADMIN_EMAIL / ADMIN_FULL_NAME.
Поэтому на сервере можно задать свой пароль, не меняя код.

Миграция обратима: при откате администратор удаляется.
"""

from django.db import migrations


def create_admin(apps, schema_editor):
    """Создать администратора, если его ещё нет."""
    from config import app_settings

    User = apps.get_model('accounts', 'User')

    login = app_settings.ADMIN_LOGIN
    if User.objects.filter(login__iexact=login).exists():
        # Миграция должна быть идемпотентной: повторный запуск
        # (например, после отката) не должен падать.
        return

    # Пароль хешируется, иначе пользователь не сможет войти.
    from django.contrib.auth.hashers import make_password

    User.objects.create(
        login=login,
        email=app_settings.ADMIN_EMAIL,
        full_name=app_settings.ADMIN_FULL_NAME,
        password=make_password(app_settings.ADMIN_PASSWORD),
        is_admin=True,
        is_superuser=True,
        is_staff=True,
        is_active=True,
    )


def remove_admin(apps, schema_editor):
    """Удалить администратора при откате миграции."""
    from config import app_settings

    User = apps.get_model('accounts', 'User')
    User.objects.filter(login__iexact=app_settings.ADMIN_LOGIN).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('accounts', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(create_admin, remove_admin),
    ]
