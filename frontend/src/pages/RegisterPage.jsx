/**
 * Форма регистрации.
 *
 * Проверки дублируют серверные правила (см. utils/validators.js): так
 * пользователь видит ошибку до отправки. Сервер проверяет всё заново.
 * Ошибки показываются у конкретного поля с подсказкой, что именно не так.
 */

import { useEffect, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { Link, Navigate, useNavigate } from 'react-router-dom';

import FormField from '../components/FormField';
import { ensureCsrf } from '../api/client';
import { validateRegisterForm } from '../utils/validators';
import {
  clearAuthError,
  registerUser,
  selectAuthError,
  selectAuthSubmitting,
  selectIsAuthenticated,
} from '../store/authSlice';

const HINTS = {
  login: 'Латинские буквы и цифры, начинается с буквы, 4–20 символов',
  email: 'Например: ivan@mail.ru',
  password: 'Не короче 6 символов: заглавная буква, цифра, спецсимвол',
};

export default function RegisterPage() {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const isAuthenticated = useSelector(selectIsAuthenticated);
  const serverError = useSelector(selectAuthError);
  const submitting = useSelector(selectAuthSubmitting);

  const [form, setForm] = useState({
    login: '',
    fullName: '',
    email: '',
    password: '',
  });
  const [errors, setErrors] = useState({});

  useEffect(() => {
    ensureCsrf();
    dispatch(clearAuthError());
  }, [dispatch]);

  if (isAuthenticated) return <Navigate to="/storage" replace />;

  const handleChange = (event) => {
    const { name, value } = event.target;
    setForm((prev) => ({ ...prev, [name]: value }));
    setErrors((prev) => ({ ...prev, [name]: '' }));
    if (serverError) dispatch(clearAuthError());
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    const nextErrors = validateRegisterForm(form);
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) return;

    await ensureCsrf();
    const result = await dispatch(registerUser(form));

    if (registerUser.fulfilled.match(result)) {
      navigate('/storage');
    }
  };

  return (
    <div className="auth-page">
      <form className="card auth-card" onSubmit={handleSubmit} noValidate>
        <h1>Регистрация</h1>

        {serverError && <div className="alert alert-error" role="alert">{serverError}</div>}

        <FormField
          label="Логин"
          name="login"
          value={form.login}
          onChange={handleChange}
          error={errors.login}
          hint={HINTS.login}
          autoComplete="username"
          autoFocus
        />

        <FormField
          label="Полное имя"
          name="fullName"
          value={form.fullName}
          onChange={handleChange}
          error={errors.full_name}
          autoComplete="name"
        />

        <FormField
          label="Email"
          name="email"
          type="email"
          value={form.email}
          onChange={handleChange}
          error={errors.email}
          hint={HINTS.email}
          autoComplete="email"
        />

        <FormField
          label="Пароль"
          name="password"
          type="password"
          value={form.password}
          onChange={handleChange}
          error={errors.password}
          hint={HINTS.password}
          autoComplete="new-password"
        />

        <button type="submit" className="btn btn-primary btn-block" disabled={submitting}>
          {submitting ? 'Регистрация…' : 'Зарегистрироваться'}
        </button>

        <p className="auth-switch">
          Уже есть учётная запись? <Link to="/login">Войдите</Link>
        </p>
      </form>
    </div>
  );
}
