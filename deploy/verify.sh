#!/usr/bin/env bash
# Проверка развёрнутого приложения My Cloud.
#
# Запускать на сервере из каталога проекта:
#   cd /home/mycloud/my-cloud
#   bash deploy/verify.sh
#
# Скрипт ничего не меняет — только проверяет и печатает отчёт.
# Если какой-то пункт упал, в конце будет подсказка, куда смотреть.

set -uo pipefail

APP_URL="${APP_URL:-http://127.0.0.1:8000}"
WEB_URL="${WEB_URL:-http://127.0.0.1}"
STORE_DIR="${STORE_DIR:-$(pwd)/storage_data}"

PASS=0
FAIL=0

ok() {
    printf '  \033[32m[ OK ]\033[0m %s\n' "$1"
    PASS=$((PASS + 1))
}

bad() {
    printf '  \033[31m[FAIL]\033[0m %s\n' "$1"
    if [ -n "${2:-}" ]; then
        printf '         %s\n' "$2"
    fi
    FAIL=$((FAIL + 1))
}

# Код ответа HTTP. Пустая строка, если соединения нет.
http_code() {
    curl -s -o /dev/null -w '%{http_code}' --max-time 10 "$1" 2>/dev/null
}

echo
echo "=============================================="
echo " Проверка My Cloud"
echo " gunicorn: $APP_URL"
echo " nginx:    $WEB_URL"
echo "=============================================="
echo

# --- 1. Служба systemd ----------------------------------------------------
echo "1. Служба mycloud"
if systemctl is-active --quiet mycloud 2>/dev/null; then
    ok "служба запущена"
else
    bad "служба не запущена" \
        "sudo systemctl status mycloud — и смотри причину; логи: journalctl -u mycloud -n 50"
fi

if systemctl is-enabled --quiet mycloud 2>/dev/null; then
    ok "автозапуск включён"
else
    bad "автозапуск выключен" "sudo systemctl enable mycloud"
fi

# --- 2. PostgreSQL --------------------------------------------------------
echo
echo "2. PostgreSQL"
if pg_isready -q 2>/dev/null; then
    ok "сервер PostgreSQL принимает подключения"
else
    bad "PostgreSQL не отвечает" "sudo systemctl status postgresql"
fi

if .venv/bin/python -c "
import django, os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()
from django.db import connection
connection.ensure_connection()
" 2>/dev/null; then
    ok "Django подключается к базе"
else
    bad "Django не может подключиться к базе" \
        "проверь DB_* в .env и права пользователя в psql"
fi

# --- 3. gunicorn напрямую -------------------------------------------------
echo
echo "3. gunicorn (в обход nginx)"
CODE=$(http_code "$APP_URL/api/health/")
if [ "$CODE" = "200" ]; then
    ok "/api/health/ отвечает 200"
else
    bad "/api/health/ вернул ${CODE:-нет ответа}" \
        "journalctl -u mycloud -n 50 — обычно ошибка в .env или ALLOWED_HOSTS"
fi

BODY=$(curl -s --max-time 10 "$APP_URL/api/health/" 2>/dev/null)
if [ "$BODY" = '{"status": "ok"}' ]; then
    ok "тело ответа соответствует ожидаемому"
else
    bad "неожиданное тело ответа: ${BODY:0:80}"
fi

# --- 4. Настройки Django --------------------------------------------------
echo
echo "4. Настройки"
DBG=$(.venv/bin/python -c "
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django; django.setup()
from django.conf import settings
print(str(settings.DEBUG).lower())
" 2>/dev/null)

if [ "$DBG" = "false" ]; then
    ok "DEBUG=False"
else
    bad "DEBUG=${DBG:-неизвестно}" "в .env должно быть DJANGO_DEBUG=False"
fi

HOSTS=$(.venv/bin/python -c "
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django; django.setup()
from django.conf import settings
print(','.join(settings.ALLOWED_HOSTS))
" 2>/dev/null)

if [ -n "$HOSTS" ] && [ "$HOSTS" != "[]" ]; then
    ok "ALLOWED_HOSTS = $HOSTS"
else
    bad "ALLOWED_HOSTS пуст" "впиши IP сервера в DJANGO_ALLOWED_HOSTS"
fi

# --- 5. nginx и SPA -------------------------------------------------------
echo
echo "5. nginx и страница"
CODE=$(http_code "$WEB_URL/")
if [ "$CODE" = "200" ]; then
    ok "главная страница отвечает 200"
else
    bad "главная страница вернула ${CODE:-нет ответа}" \
        "sudo nginx -t; sudo systemctl status nginx; sudo tail -20 /var/log/nginx/error.log"
fi

HTML=$(curl -s --max-time 10 "$WEB_URL/" 2>/dev/null)
if printf '%s' "$HTML" | grep -q 'id="root"'; then
    ok "отдан index.html сборки фронтенда"
elif printf '%s' "$HTML" | grep -q 'Фронтенд не собран'; then
    bad "фронтенд не собран" \
        "собери локально (npm run build) и загрузи папку: scp -r frontend_dist mycloud@IP:/home/mycloud/my-cloud/"
else
    bad "в ответе нет точки монтирования React" "проверь frontend_dist/index.html"
fi

ASSET=$(printf '%s' "$HTML" | grep -o '/assets/[^"]*\.js' | head -1)
if [ -n "$ASSET" ]; then
    CODE=$(http_code "$WEB_URL$ASSET")
    if [ "$CODE" = "200" ]; then
        ok "JS-бандл отдаётся: $ASSET"
    else
        bad "JS-бандл вернул ${CODE:-нет ответа}" \
            "проверь alias /assets/ в nginx и наличие frontend_dist/assets"
    fi
else
    bad "в index.html не найден путь к JS-бандлу"
fi

# --- 6. Статика django-admin ---------------------------------------------
echo
echo "6. Статика django-admin"
CODE=$(http_code "$WEB_URL/static/admin/css/base.css")
if [ "$CODE" = "200" ]; then
    ok "admin/css/base.css отдаётся"
else
    bad "admin/css/base.css вернул ${CODE:-нет ответа}" \
        "python manage.py collectstatic --no-input, затем проверь alias /static/"
fi

# --- 7. Каталог файлов пользователей -------------------------------------
echo
echo "7. Каталог хранилища"
if [ -d "$STORE_DIR" ]; then
    ok "каталог существует: $STORE_DIR"
    if [ -w "$STORE_DIR" ]; then
        ok "каталог доступен на запись"
    else
        bad "нет прав на запись" "sudo chown -R mycloud:mycloud $STORE_DIR"
    fi
else
    bad "каталог не найден: $STORE_DIR" \
        "mkdir -p $STORE_DIR && sudo chown mycloud:mycloud $STORE_DIR"
fi

# --- Итог -----------------------------------------------------------------
echo
echo "=============================================="
printf ' Пройдено: %d   Провалено: %d\n' "$PASS" "$FAIL"
echo "=============================================="
echo

if [ "$FAIL" -eq 0 ]; then
    echo "Всё в порядке. Открой сайт в браузере: $WEB_URL"
    exit 0
fi

echo "Есть проблемы — смотри строки [FAIL] выше."
echo "Полезные команды:"
echo "  sudo systemctl status mycloud"
echo "  sudo journalctl -u mycloud -n 50 --no-pager"
echo "  sudo tail -30 /var/log/nginx/error.log"
exit 1
