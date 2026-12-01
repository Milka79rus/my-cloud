/**
 * Валидация на клиенте.
 *
 * Правила повторяют серверные (apps/common/validators.py) один в один,
 * чтобы пользователь видел ошибку сразу, не отправляя запрос.
 * Сервер проверяет всё заново — клиентскую проверку можно обойти.
 */

export const LOGIN_RE = /^[A-Za-z][A-Za-z0-9]{3,19}$/;
export const EMAIL_RE = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/;
const SPECIAL_RE = /[!@#$%^&*()_+\-=[\]{};:'",.<>/?\\|`~]/;

export const LOGIN_MESSAGE =
  'Логин: только латинские буквы и цифры, первый символ — буква, от 4 до 20 символов.';
export const EMAIL_MESSAGE = 'Введите корректный email, например user@example.com.';
export const PASSWORD_MESSAGE =
  'Пароль: не короче 6 символов, минимум одна заглавная буква, одна цифра и один специальный символ.';

export function validateLogin(value) {
  if (!LOGIN_RE.test(value || '')) return LOGIN_MESSAGE;
  return '';
}

export function validateEmail(value) {
  if (!EMAIL_RE.test(value || '')) return EMAIL_MESSAGE;
  return '';
}

export function validatePassword(value) {
  const password = value || '';
  if (password.length < 6) return PASSWORD_MESSAGE;
  if (!/[A-ZА-ЯЁ]/.test(password)) return PASSWORD_MESSAGE;
  if (!/\d/.test(password)) return PASSWORD_MESSAGE;
  if (!SPECIAL_RE.test(password)) return PASSWORD_MESSAGE;
  return '';
}

export function validateFullName(value) {
  if ((value || '').trim().length < 2) return 'Укажите полное имя.';
  return '';
}

/** Проверить всю форму регистрации. Возвращает объект {поле: сообщение}. */
export function validateRegisterForm({ login, fullName, email, password }) {
  const errors = {};
  const loginError = validateLogin(login);
  const nameError = validateFullName(fullName);
  const emailError = validateEmail(email);
  const passwordError = validatePassword(password);

  if (loginError) errors.login = loginError;
  if (nameError) errors.full_name = nameError;
  if (emailError) errors.email = emailError;
  if (passwordError) errors.password = passwordError;

  return errors;
}
