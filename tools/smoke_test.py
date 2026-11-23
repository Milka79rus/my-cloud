"""Сквозной тест API My Cloud без внешних зависимостей.

Запускать при работающем сервере:
    python tools/smoke_test.py [--base http://127.0.0.1:8000]

Проверяет обязательный функционал из задания:
регистрацию, вход, загрузку файла, список, переименование,
изменение комментария, скачивание, публичную ссылку,
права обычного пользователя и администратора.
"""

import argparse
import http.cookiejar
import json
import sys
import urllib.error
import urllib.request
import uuid
from typing import Any

BASE = 'http://127.0.0.1:8000'

passed = 0
failed = 0


def check(name, condition, detail=''):
    global passed, failed
    if condition:
        passed += 1
        print(f'  [OK]   {name}')
    else:
        failed += 1
        print(f'  [FAIL] {name} {detail}')


class Client:
    """HTTP-клиент с cookie и CSRF-токеном."""

    def __init__(self, base=BASE):
        self.base = base
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.jar),
        )
        self.csrf = None

    def _url(self, path):
        return f'{self.base}{path}'

    def fetch_csrf(self):
        code, data = self.request('GET', '/api/auth/csrf/')
        if code == 200:
            self.csrf = data.get('csrfToken')
        return self.csrf

    def request(self, method, path, json_data=None, files=None, raw=False) -> tuple[int, Any]:
        url = self._url(path)
        headers = {}
        body = None

        if json_data is not None:
            body = json.dumps(json_data).encode()
            headers['Content-Type'] = 'application/json'
        elif files is not None:
            boundary = f'----{uuid.uuid4().hex}'
            parts = []
            for name, value in files.get('fields', {}).items():
                parts.append(
                    f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n'
                    f'{value}\r\n'.encode()
                )
            fname, fcontent = files['file']
            parts.append(
                f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
                f'filename="{fname}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode()
                + fcontent + b'\r\n'
            )
            parts.append(f'--{boundary}--\r\n'.encode())
            body = b''.join(parts)
            headers['Content-Type'] = f'multipart/form-data; boundary={boundary}'

        if self.csrf and method in ('POST', 'PATCH', 'DELETE', 'PUT'):
            headers['X-CSRFToken'] = self.csrf

        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with self.opener.open(req) as resp:
                raw_data = resp.read()
                code = resp.status
        except urllib.error.HTTPError as error:
            raw_data = error.read()
            code = error.code

        if raw:
            return code, raw_data
        if not raw_data:
            return code, None
        try:
            return code, json.loads(raw_data)
        except json.JSONDecodeError:
            return code, raw_data[:200].decode('utf-8', 'replace')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--base', default=BASE)
    args = parser.parse_args()

    anon = Client(args.base)
    user = Client(args.base)
    admin = Client(args.base)

    suffix = uuid.uuid4().hex[:6]
    login = f'testuser{suffix}'
    email = f'test{suffix}@mail.ru'

    print('\n=== 1. CSRF и анонимный доступ ===')
    token = anon.fetch_csrf()
    check('CSRF-токен выдан', bool(token))
    code, data = anon.request('GET', '/api/auth/me/')
    check('аноним: /me возвращает authenticated=false',
          code == 200 and data.get('authenticated') is False)
    code, _ = anon.request('GET', '/api/files/')
    check('аноним: файлы недоступны', code in (401, 403), f'(код {code})')
    code, _ = anon.request('GET', '/api/users/')
    check('аноним: список пользователей недоступен', code in (401, 403), f'(код {code})')

    print('\n=== 2. Валидация регистрации ===')
    user.fetch_csrf()
    cases = [
        ('логин короче 4', {'login': 'ab', 'full_name': 'Тест', 'email': 'a@b.ru', 'password': 'Pass123!'}, 'login'),
        ('логин начинается с цифры', {'login': '1abcd', 'full_name': 'Тест', 'email': 'a@b.ru', 'password': 'Pass123!'}, 'login'),
        ('логин с недопустимым символом', {'login': 'ab_cd', 'full_name': 'Тест', 'email': 'a@b.ru', 'password': 'Pass123!'}, 'login'),
        ('плохой email', {'login': 'abcd', 'full_name': 'Тест', 'email': 'not-an-email', 'password': 'Pass123!'}, 'email'),
        ('пароль без заглавной', {'login': 'abcd', 'full_name': 'Тест', 'email': 'a@b.ru', 'password': 'pass123!'}, 'password'),
        ('пароль без цифры', {'login': 'abcd', 'full_name': 'Тест', 'email': 'a@b.ru', 'password': 'Password!'}, 'password'),
        ('пароль без спецсимвола', {'login': 'abcd', 'full_name': 'Тест', 'email': 'a@b.ru', 'password': 'Password1'}, 'password'),
        ('пароль короче 6', {'login': 'abcd', 'full_name': 'Тест', 'email': 'a@b.ru', 'password': 'Pa1!'}, 'password'),
    ]
    for name, payload, field in cases:
        code, data = user.request('POST', '/api/auth/register/', json_data=payload)
        ok = code == 400 and isinstance(data, dict) and field in (data.get('errors') or {})
        check(name, ok, f'(код {code}, ответ {data})')

    print('\n=== 3. Регистрация и вход ===')
    code, data = user.request('POST', '/api/auth/register/', json_data={
        'login': login, 'full_name': 'Тестовый Пользователь',
        'email': email, 'password': 'Pass123!',
    })
    check('регистрация успешна', code == 201, f'(код {code}, {data})')
    check('пароль не возвращается', isinstance(data, dict) and 'password' not in data)
    user.fetch_csrf()  # Django ротирует токен после входа

    code, _ = user.request('POST', '/api/auth/register/', json_data={
        'login': login, 'full_name': 'Другой', 'email': f'other{suffix}@mail.ru',
        'password': 'Pass123!',
    })
    check('повторный логин отклонён', code == 400, f'(код {code})')

    other = Client(args.base)
    other.fetch_csrf()
    code, data = other.request('POST', '/api/auth/login/', json_data={
        'login': 'nosuchuser', 'password': 'Pass123!',
    })
    check('вход с несуществующим логином', code == 401, f'(код {code})')

    code, data = other.request('POST', '/api/auth/login/', json_data={
        'login': login, 'password': 'WrongPass1!',
    })
    check('вход с неверным паролем', code == 401, f'(код {code})')

    code, data = other.request('POST', '/api/auth/login/', json_data={
        'login': login, 'password': 'Pass123!',
    })
    check('вход с верным паролем', code == 200, f'(код {code})')
    other.fetch_csrf()

    print('\n=== 4. Загрузка и список файлов ===')
    content = b'Hello My Cloud! ' * 100
    code, data = user.request('POST', '/api/files/', files={
        'file': ('документ.txt', content),
        'fields': {'comment': 'Первый файл'},
    })
    check('файл загружен', code == 201, f'(код {code}, {data})')
    file_id = data.get('id') if isinstance(data, dict) else None

    if file_id:
        check('оригинальное имя сохранено', data.get('original_name') == 'документ.txt')
        check('комментарий сохранён', data.get('comment') == 'Первый файл')
        check('размер верный', data.get('size') == len(content), f"({data.get('size')} vs {len(content)})")
        check('есть публичная ссылка', bool(data.get('public_url')))
        check('дата загрузки есть', bool(data.get('uploaded_at')))
        check('дата скачивания пуста', data.get('last_downloaded_at') is None)

    code, data = user.request('GET', '/api/files/')
    check('список содержит файл', code == 200 and data.get('files_count') == 1)
    check('владелец в ответе — текущий', data.get('is_own_storage') is True)

    print('\n=== 5. Переименование, комментарий, скачивание ===')
    if file_id:
        code, data = user.request('PATCH', f'/api/files/{file_id}/rename/', json_data={
            'original_name': 'переименован.txt',
        })
        check('переименование', code == 200 and data.get('original_name') == 'переименован.txt')

        code, data = user.request('PATCH', f'/api/files/{file_id}/comment/', json_data={
            'comment': 'Новый комментарий',
        })
        check('изменение комментария', code == 200 and data.get('comment') == 'Новый комментарий')

        code, raw = user.request('GET', f'/api/files/{file_id}/download/', raw=True)
        check('скачивание файла', code == 200 and raw == content, f'(код {code})')

        code, data = user.request('GET', '/api/files/')
        rec = next((f for f in data['files'] if f['id'] == file_id), None)
        check('дата скачивания проставлена', rec is not None and rec.get('last_downloaded_at') is not None)

    print('\n=== 6. Публичная ссылка ===')
    if file_id:
        code, data = user.request('GET', '/api/files/')
        rec = next((f for f in data['files'] if f['id'] == file_id), None)
        token_value = rec.get('public_token') if rec else None
        check('токен не содержит логина', login not in (token_value or ''))
        check('токен не содержит имени файла', 'txt' not in (token_value or ''))

        public = Client(args.base)
        code, raw = public.request('GET', f'/api/public/{token_value}/', raw=True)
        check('скачивание по публичной ссылке без входа',
              code == 200 and raw == content, f'(код {code})')

        code, _ = public.request('GET', '/api/public/deadbeefdeadbeef/')
        check('неверный токен -> 404', code == 404, f'(код {code})')

    print('\n=== 7. Права: чужой пользователь ===')
    stranger = Client(args.base)
    stranger.fetch_csrf()
    stranger_login = f'stranger{suffix}'
    code, _ = stranger.request('POST', '/api/auth/register/', json_data={
        'login': stranger_login, 'full_name': 'Посторонний',
        'email': f'str{suffix}@mail.ru', 'password': 'Pass123!',
    })
    check('второй пользователь создан', code == 201, f'(код {code})')
    stranger.fetch_csrf()

    if file_id:
        code, _ = stranger.request('GET', f'/api/files/{file_id}/download/')
        check('чужой не может скачать файл', code == 403, f'(код {code})')
        code, _ = stranger.request('DELETE', f'/api/files/{file_id}/')
        check('чужой не может удалить файл', code == 403, f'(код {code})')
        code, _ = stranger.request('PATCH', f'/api/files/{file_id}/rename/',
                                   json_data={'original_name': 'hack.txt'})
        check('чужой не может переименовать', code == 403, f'(код {code})')

    code, _ = stranger.request('GET', '/api/users/')
    check('обычный пользователь не видит список', code == 403, f'(код {code})')

    code, _ = stranger.request('GET', '/api/files/?user_id=1')
    check('обычный не может смотреть чужое хранилище', code == 403, f'(код {code})')

    print('\n=== 8. Администратор ===')
    admin.fetch_csrf()
    code, data = admin.request('POST', '/api/auth/login/', json_data={
        'login': 'admin', 'password': 'Admin123!',
    })
    check('вход администратора', code == 200 and data.get('is_admin') is True, f'(код {code})')
    admin.fetch_csrf()

    code, data = admin.request('GET', '/api/users/')
    ok = code == 200 and isinstance(data, list) and len(data) >= 2
    check('админ видит список пользователей', ok, f'(код {code})')

    if ok:
        entry = next((u for u in data if u['login'] == login), None)
        check('в списке есть наш пользователь', entry is not None)
        if entry:
            check('признак администратора в списке', entry.get('is_admin') is False)
            check('статистика хранилища в списке',
                  'files_count' in entry and 'files_size' in entry,
                  f'({entry.get("files_count")}, {entry.get("files_size")})')
            check('пароль не отдаётся в списке', 'password' not in entry)

    code, data = admin.request('GET', f'/api/files/?login={login}')
    check('админ видит чужое хранилище',
          code == 200 and data.get('is_own_storage') is False, f'(код {code})')

    if file_id:
        code, raw = admin.request('GET', f'/api/files/{file_id}/download/', raw=True)
        check('админ может скачать чужой файл', code == 200, f'(код {code})')

    code, data = admin.request('GET', '/api/auth/me/')
    admin_id = data['user']['id']

    code, _ = admin.request('DELETE', f'/api/users/{admin_id}/')
    check('админ не может удалить себя', code == 409, f'(код {code})')

    print('\n=== 9. Удаление файла и пользователя ===')
    if file_id:
        code, _ = user.request('DELETE', f'/api/files/{file_id}/')
        check('владелец удаляет файл', code == 204, f'(код {code})')

        code, data = user.request('GET', '/api/files/')
        check('список пуст после удаления', data.get('files_count') == 0)

    code, data = admin.request('GET', '/api/users/')
    target = next((u for u in data if u['login'] == stranger_login), None)
    if target:
        code, _ = admin.request('DELETE', f'/api/users/{target["id"]}/')
        check('админ удаляет пользователя', code == 204, f'(код {code})')

    print('\n=== 10. Выход ===')
    code, _ = user.request('POST', '/api/auth/logout/')
    check('выход выполнен', code == 204, f'(код {code})')
    code, data = user.request('GET', '/api/auth/me/')
    check('после выхода не аутентифицирован', data.get('authenticated') is False)
    code, _ = user.request('GET', '/api/files/')
    check('после выхода файлы недоступны', code in (401, 403), f'(код {code})')

    print(f'\n{"=" * 50}')
    print(f'ПРОЙДЕНО: {passed}   ПРОВАЛЕНО: {failed}')
    print(f'{"=" * 50}')
    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
