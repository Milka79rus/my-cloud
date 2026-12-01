#!/bin/bash
# Проверка продакшн-режима: gunicorn + DEBUG=False + collectstatic.
# Только Linux/macOS: gunicorn не работает на Windows.
#
# Запуск из корня проекта после `migrate` и `npm run build`:
#     bash tools/test_prod.sh
#
# Использует базу из .env, поднимает gunicorn на порту 8050,
# прогоняет tools/smoke_test.py и останавливает сервер.
set -e

cd "$(dirname "$0")/.."

PORT=8050
PIDFILE=/tmp/mycloud-gunicorn-check.pid

export DJANGO_DEBUG=False
export DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost

.venv/bin/python manage.py collectstatic --no-input > /dev/null

.venv/bin/gunicorn config.wsgi:application \
    --bind "127.0.0.1:$PORT" \
    --workers 2 \
    --daemon \
    --pid "$PIDFILE"

sleep 3

set +e
.venv/bin/python tools/smoke_test.py --base "http://127.0.0.1:$PORT"
STATUS=$?
set -e

kill "$(cat "$PIDFILE")"
exit $STATUS
