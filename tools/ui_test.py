"""Проверка пользовательского интерфейса в реальном браузере.

Запускать при работающем сервере:
    python tools/ui_test.py [--base http://127.0.0.1:8000]

Проходит обязательные сценарии из задания: регистрация с проверкой
ограничений, вход, загрузка/скачивание/переименование файла, публичная
ссылка, админка, выход.

Важно про ожидания: приложение — SPA, поэтому переходы внутри React Router
не вызывают загрузку документа. Playwright по умолчанию ждёт навигацию
после клика и виснет до таймаута. Поэтому все внутренние переходы
выполняются с no_wait_after=True, а готовность страницы определяется
по появлению конкретного элемента.
"""

import argparse
import sys
import tempfile
import time
import uuid
from pathlib import Path

from playwright.sync_api import sync_playwright

passed = 0
failed = 0
shots = Path('ui_shots')


def check(name, condition, detail=''):
    global passed, failed
    if condition:
        passed += 1
        print(f'  [OK]   {name}')
    else:
        failed += 1
        print(f'  [FAIL] {name} {detail}')


def wait_for(page, selector, timeout=15):
    """Дождаться появления элемента.

    Используем опрос count(), а не page.wait_for_selector(): в этой сборке
    Playwright wait_for_selector зависает на SPA-страницах, хотя элемент
    уже в DOM. count() работает стабильно.
    """
    end = time.time() + timeout
    while time.time() < end:
        try:
            if page.locator(selector).count() > 0:
                return True
        except Exception:
            pass
        time.sleep(0.15)
    return False


def open_page(page, url, marker='.header'):
    """Открыть адрес и дождаться отрисовки страницы."""
    page.goto(url, wait_until='domcontentloaded')
    return wait_for(page, marker)


def click_spa(page, locator):
    """Клик по внутренней ссылке SPA: не ждём события навигации."""
    locator.click(no_wait_after=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--base', default='http://127.0.0.1:8000')
    args = parser.parse_args()
    base = args.base.rstrip('/')
    shots.mkdir(exist_ok=True)

    suffix = uuid.uuid4().hex[:6]
    login = f'uiuser{suffix}'
    email = f'ui{suffix}@mail.ru'
    password = 'Pass123!'

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={'width': 1280, 'height': 900})
        page = context.new_page()

        errors = []
        page.on('pageerror', lambda e: errors.append(f'pageerror: {e}'))
        page.on('console', lambda m: errors.append(f'console: {m.text}')
                if m.type == 'error' else None)

        print('\n=== 1. Главная страница ===')
        open_page(page, base)
        check('заголовок страницы', 'My Cloud' in page.title(), page.title())
        check('виден заголовок приложения', page.locator('.hero h1').is_visible())
        check('есть ссылка на регистрацию',
              page.locator('a[href="/register"]').count() > 0)
        check('есть ссылка на вход',
              page.locator('a[href="/login"]').count() > 0)
        page.screenshot(path=str(shots / '01-home.png'), full_page=True)

        print('\n=== 2. Проверка ограничений формы регистрации ===')
        click_spa(page, page.locator('a[href="/register"]').first)
        wait_for(page, '#field-login')
        check('открылась страница регистрации', '/register' in page.url)

        # Пустая форма — ошибки у полей.
        page.locator('.auth-card button[type="submit"]').click(no_wait_after=True)
        time.sleep(300 / 1000)
        check('пустая форма показывает ошибки',
              page.locator('.field-error').count() >= 3,
              f'(найдено {page.locator(".field-error").count()})')

        # Логин: начинается с цифры.
        page.fill('#field-login', '1abcd')
        page.locator('.auth-card button[type="submit"]').click(no_wait_after=True)
        time.sleep(300 / 1000)
        check('логин с цифры -> ошибка',
              page.locator('#field-login-error').is_visible())
        check('текст ошибки объясняет правило',
              'латинские' in page.locator('#field-login-error').inner_text().lower())

        # Логин: слишком короткий.
        page.fill('#field-login', 'ab')
        page.locator('.auth-card button[type="submit"]').click(no_wait_after=True)
        time.sleep(300 / 1000)
        check('короткий логин -> ошибка',
              page.locator('#field-login-error').is_visible())

        # Email неверного формата.
        page.fill('#field-login', login)
        page.fill('#field-fullName', 'Пользователь Интерфейса')
        page.fill('#field-email', 'not-an-email')
        page.fill('#field-password', password)
        page.locator('.auth-card button[type="submit"]').click(no_wait_after=True)
        time.sleep(300 / 1000)
        check('плохой email -> ошибка',
              page.locator('#field-email-error').is_visible())

        # Пароль без цифры.
        page.fill('#field-email', email)
        page.fill('#field-password', 'Password!')
        page.locator('.auth-card button[type="submit"]').click(no_wait_after=True)
        time.sleep(300 / 1000)
        check('пароль без цифры -> ошибка',
              page.locator('#field-password-error').is_visible())

        # Пароль без спецсимвола.
        page.fill('#field-password', 'Password1')
        page.locator('.auth-card button[type="submit"]').click(no_wait_after=True)
        time.sleep(300 / 1000)
        check('пароль без спецсимвола -> ошибка',
              page.locator('#field-password-error').is_visible())

        page.screenshot(path=str(shots / '02-register-errors.png'), full_page=True)

        print('\n=== 3. Успешная регистрация ===')
        page.fill('#field-password', password)
        page.locator('.auth-card button[type="submit"]').click(no_wait_after=True)
        wait_for(page, '.storage-page')
        check('после регистрации открылось хранилище', '/storage' in page.url)
        check('имя пользователя в шапке',
              'Пользователь Интерфейса' in page.locator('.header-user').inner_text())
        check('видно пустое состояние', wait_for(page, '.empty-state'))
        page.screenshot(path=str(shots / '03-storage-empty.png'), full_page=True)

        print('\n=== 4. Загрузка файла ===')
        test_file = Path(tempfile.gettempdir()) / 'ui-test-file.txt'
        test_file.write_text('Содержимое тестового файла My Cloud', encoding='utf-8')

        page.set_input_files('#upload-file', str(test_file))
        page.fill('#upload-comment', 'Загружено через интерфейс')
        page.locator('.upload-form button[type="submit"]').click(no_wait_after=True)
        wait_for(page, '.file-table')

        check('файл появился в таблице',
              page.locator('.file-name', has_text='ui-test-file.txt').count() == 1)
        check('комментарий отображается',
              'Загружено через интерфейс' in page.locator('.file-table').inner_text())
        check('счётчик файлов обновился',
              '1 файл' in page.locator('.storage-page').inner_text())
        page.screenshot(path=str(shots / '04-storage-file.png'), full_page=True)

        print('\n=== 5. Переименование ===')
        page.get_by_role('button', name='Имя').first.click(no_wait_after=True)
        wait_for(page, '.inline-input')
        page.fill('.inline-input', 'переименовано.txt')
        page.locator('.inline-input').press('Enter')
        time.sleep(1200 / 1000)
        check('имя изменилось в таблице',
              page.locator('.file-name', has_text='переименовано.txt').count() == 1)

        print('\n=== 6. Изменение комментария ===')
        page.get_by_role('button', name='Коммент.').first.click(no_wait_after=True)
        wait_for(page, '.inline-input')
        page.fill('.inline-input', 'Новый комментарий')
        page.locator('.inline-input').press('Enter')
        time.sleep(1200 / 1000)
        check('комментарий обновился',
              'Новый комментарий' in page.locator('.file-table').inner_text())

        print('\n=== 7. Специальная ссылка ===')
        page.get_by_role('button', name='Ссылка').first.click(no_wait_after=True)
        time.sleep(800 / 1000)
        copied = 'Скопировано' in page.locator('.file-table').inner_text()
        shown = page.locator('.link-output').count() == 1
        check('ссылка скопирована или показана для копирования', copied or shown,
              f'(copied={copied}, shown={shown})')
        if shown:
            link_value = page.locator('.link-output').input_value()
            check('ссылка ведёт на публичный адрес файла',
                  '/api/public/' in link_value, f'({link_value})')
            page.locator('.link-output').press('Escape')

        print('\n=== 8. Скачивание ===')
        with page.expect_download(timeout=15000) as download_info:
            page.get_by_role('button', name='Скачать').first.click(no_wait_after=True)
        download = download_info.value
        check('скачался файл с оригинальным именем',
              download.suggested_filename == 'переименовано.txt',
              f'(имя: {download.suggested_filename})')

        print('\n=== 9. Выход и вход ===')
        page.get_by_role('button', name='Выход').click(no_wait_after=True)
        wait_for(page, 'a[href="/login"]')
        check('после выхода гостевое меню',
              page.locator('a[href="/register"]').count() > 0)

        open_page(page, f'{base}/storage')
        wait_for(page, '#field-login')
        check('хранилище без входа -> форма входа', '/login' in page.url)

        page.fill('#field-login', login)
        page.fill('#field-password', 'WrongPass1!')
        page.locator('.auth-card button[type="submit"]').click(no_wait_after=True)
        wait_for(page, '.field-error')
        check('неверный пароль -> сообщение у поля пароля',
              'пароль' in page.locator('#field-password-error').inner_text().lower())
        page.screenshot(path=str(shots / '05-login-error.png'), full_page=True)

        page.fill('#field-password', password)
        page.locator('.auth-card button[type="submit"]').click(no_wait_after=True)
        wait_for(page, '.storage-page')
        check('вход выполнен', '/storage' in page.url)

        print('\n=== 10. Административный интерфейс ===')
        admin_context = browser.new_context(viewport={'width': 1280, 'height': 900})
        admin = admin_context.new_page()
        open_page(admin, f'{base}/login')
        admin.fill('#field-login', 'admin')
        admin.fill('#field-password', 'Admin123!')
        admin.locator('.auth-card button[type="submit"]').click(no_wait_after=True)
        wait_for(admin, '.users-page')

        check('админ попал в список пользователей', '/users' in admin.url)
        wait_for(admin, '.user-table')
        check('в таблице есть наш пользователь',
              admin.locator('.user-table td', has_text=login).count() >= 1)
        check('виден признак администратора',
              admin.locator('.badge-admin').count() >= 1)
        check('видна статистика хранилища',
              admin.locator('.user-table').inner_text().count('1') >= 1)
        admin.screenshot(path=str(shots / '06-users.png'), full_page=True)

        print('\n=== 11. Админ открывает чужое хранилище ===')
        admin.get_by_role('link', name='Хранилище').last.click(no_wait_after=True)
        wait_for(admin, '.file-table')
        check('в адресе есть user_id',
              'user_id=' in admin.url, f'(url: {admin.url})')
        check('видно файл пользователя',
              admin.locator('.file-name', has_text='переименовано.txt').count() == 1)
        admin.screenshot(path=str(shots / '07-admin-storage.png'), full_page=True)

        print('\n=== 12. Ошибки JavaScript ===')
        # Сетевые 401/403 при проверке сессии — ожидаемое поведение.
        real_errors = [
            e for e in errors
            if 'Failed to load resource' not in e
            and 'net::ERR' not in e
        ]
        check('нет ошибок JavaScript', len(real_errors) == 0,
              f'({real_errors[:3]})')

        browser.close()

    print(f'\n{"=" * 55}')
    print(f'ПРОЙДЕНО: {passed}   ПРОВАЛЕНО: {failed}')
    print(f'Скриншоты: {shots.resolve()}')
    print(f'{"=" * 55}')
    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
