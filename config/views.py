"""Представление, отдающее собранный фронтенд.

Единый сервер должен отдавать и API, и статику React-приложения.
Собранный фронтенд лежит в frontend_dist/ — туда его кладёт
команда `npm run build` из папки frontend/ (см. README).
"""

import logging
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404, HttpResponse

logger = logging.getLogger('mycloud')

# Куда Vite складывает сборку. Путь настраивается в app_settings.
FRONTEND_DIST = Path(settings.FRONTEND_DIST)


def spa_index(request, *args, **kwargs):
    """Отдать index.html фронтенда.

    Если сборки нет — вернуть понятную подсказку вместо 500:
    это частая ситуация при первом запуске после клонирования.
    """
    index_file = FRONTEND_DIST / 'index.html'

    if not index_file.exists():
        logger.warning('Фронтенд не собран: %s отсутствует', index_file)
        return HttpResponse(
            '<!doctype html><html lang="ru"><head><meta charset="utf-8">'
            '<title>My Cloud — фронтенд не собран</title></head><body>'
            '<h1>Фронтенд не собран</h1>'
            '<p>Соберите его командой:</p>'
            '<pre>cd frontend\nnpm install\nnpm run build</pre>'
            '<p>Или запустите dev-сервер отдельно: <code>npm run dev</code> '
            'на <a href="http://localhost:5173">localhost:5173</a>.</p>'
            '<p>API при этом работает: <a href="/api/health/">/api/health/</a></p>'
            '</body></html>',
            status=200,
            content_type='text/html; charset=utf-8',
        )

    return FileResponse(open(index_file, 'rb'), content_type='text/html; charset=utf-8')


def spa_asset(request, path):
    """Отдать файл сборки из frontend_dist/assets.

    Vite складывает js и css в подпапку assets, поэтому маршрут
    /assets/<path> соответствует файлу frontend_dist/assets/<path>.
    Проверка «не выходим за пределы папки» защищает от запросов
    вида /assets/../../etc/passwd.
    """
    assets_dir = (FRONTEND_DIST / 'assets').resolve()
    file_path = (assets_dir / path).resolve()

    if not str(file_path).startswith(str(assets_dir)):
        logger.warning('Попытка выйти за пределы папки assets: %s', path)
        raise Http404('Файл не найден.')

    if not file_path.is_file():
        raise Http404(f'Файл не найден: {path}')

    return FileResponse(open(file_path, 'rb'))
