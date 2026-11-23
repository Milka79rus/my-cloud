"""Корневые маршруты проекта My Cloud.

Единый сервер отдаёт и API, и статику собранного фронтенда —
этого требует задание. Поэтому здесь два вида маршрутов:

1. /api/... — REST API для React-приложения;
2. всё остальное — index.html собранного фронтенда (SPA),
   чтобы React Router обрабатывал адреса на клиенте.
"""

from django.conf import settings
from django.contrib import admin
from django.http import HttpResponse, JsonResponse
from django.urls import include, path, re_path
from django.views.static import serve

from config.views import spa_asset, spa_index

urlpatterns = [
    path('admin/', admin.site.urls),

    # --- API ---
    path('api/', include('apps.accounts.urls')),
    path('api/', include('apps.storage.urls')),

    # --- Служебные проверки ---
    path('api/health/', lambda request: JsonResponse({'status': 'ok'}), name='health'),
]

# Раздача статики в режиме разработки и при DEBUG=False на сервере
# без nginx. На reg.ru обычно nginx раздаёт статику сам, но этот
# вариант оставлен как рабочий «из коробки».
if settings.DEBUG:
    urlpatterns += [
        re_path(r'^static/(?P<path>.*)$', serve, {'document_root': settings.STATIC_ROOT}),
    ]

# Файлы сборки фронтенда: /assets/index-*.js, /assets/index-*.css.
# Маршрут стоит до перехвата всех адресов, иначе запрос за JS
# получил бы index.html и приложение не запустилось бы.
urlpatterns += [
    path('assets/<path:path>', spa_asset, name='spa-asset'),
]

# SPA-роутинг: любой не-API адрес отдаёт index.html.
# Регулярное выражение исключает /api/ и /admin/, чтобы не перехватывать их.
urlpatterns += [
    re_path(r'^(?!api/|admin/|static/).*$', spa_index, name='spa'),
]
