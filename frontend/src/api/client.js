/**
 * HTTP-клиент для общения с Django API.
 *
 * Два момента, которые важны для Django:
 *
 * 1. Сессия. Аутентификация хранится в cookie sessionid, поэтому каждый
 *    запрос идёт с credentials: 'include'. Без этого браузер не приложит
 *    cookie и сервер будет считать нас анонимом.
 *
 * 2. CSRF. Django отклоняет POST/PATCH/DELETE без заголовка X-CSRFToken.
 *    Токен берём из cookie csrftoken, которую ставит GET /api/auth/csrf/.
 *    Токен меняется после входа и выхода — поэтому читаем его из cookie
 *    перед каждым запросом, а не кэшируем один раз.
 */

const API_BASE = '/api';

/** Прочитать cookie по имени. */
function getCookie(name) {
  const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : null;
}

/** Ошибка API с полем и статусом — чтобы форма показала её у нужного поля. */
export class ApiError extends Error {
  constructor(message, status, field) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.field = field;
  }
}

/** Запросить у сервера CSRF-токен и получить cookie. */
export async function ensureCsrf() {
  if (getCookie('csrftoken')) return;
  try {
    await fetch(`${API_BASE}/auth/csrf/`, { credentials: 'include' });
  } catch {
    // Если сеть недоступна, ошибку покажет основной запрос — здесь молчим.
  }
}

/**
 * Основная функция запроса.
 * @param {string} path — путь относительно /api, например '/files/'
 * @param {object} options — { method, body, isForm }
 */
export async function request(path, options = {}) {
  const { method = 'GET', body, isForm = false } = options;

  const headers = {};
  const isMutating = ['POST', 'PATCH', 'PUT', 'DELETE'].includes(method);

  if (isMutating) {
    const token = getCookie('csrftoken');
    if (token) headers['X-CSRFToken'] = token;
  }

  let payload;
  if (body !== undefined) {
    if (isForm) {
      // FormData: Content-Type выставляет браузер (с boundary).
      payload = body;
    } else {
      headers['Content-Type'] = 'application/json';
      payload = JSON.stringify(body);
    }
  }

  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      body: payload,
      credentials: 'include',
    });
  } catch {
    throw new ApiError('Нет связи с сервером. Проверьте подключение к интернету.', 0);
  }

  // 204 — успех без тела (удаление, выход).
  if (response.status === 204) return null;

  let data = null;
  const contentType = response.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    try {
      data = await response.json();
    } catch {
      data = null;
    }
  }

  if (!response.ok) {
    const message = (data && data.detail)
      || 'Произошла ошибка. Попробуйте ещё раз.';
    throw new ApiError(message, response.status, data && data.field);
  }

  return data;
}

/** Скачать файл по ссылке, сохранив оригинальное имя. */
export async function downloadFile(url, fallbackName = 'file') {
  const response = await fetch(url, { credentials: 'include' });

  if (!response.ok) {
    let message = 'Не удалось скачать файл.';
    try {
      const data = await response.json();
      if (data && data.detail) message = data.detail;
    } catch {
      // Тело не JSON — оставляем сообщение по умолчанию.
    }
    throw new ApiError(message, response.status);
  }

  // Имя берём из Content-Disposition, если сервер его прислал.
  let filename = fallbackName;
  const disposition = response.headers.get('content-disposition') || '';
  const utf8Match = disposition.match(/filename\*=UTF-8''([^;]+)/i);
  const plainMatch = disposition.match(/filename="?([^";]+)"?/i);

  if (utf8Match) {
    filename = decodeURIComponent(utf8Match[1]);
  } else if (plainMatch) {
    filename = plainMatch[1];
  }

  const blob = await response.blob();
  const objectUrl = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = objectUrl;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  // Освобождаем память, когда браузер уже начал скачивание.
  setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);

  return filename;
}
