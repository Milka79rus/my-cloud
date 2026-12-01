/**
 * Форма входа.
 *
 * Сервер различает «нет такого логина» и «неверный пароль» и сообщает,
 * к какому полю относится ошибка. Показываем сообщение у этого поля —
 * пользователь сразу видит, что исправлять, и может отправить форму снова.
 */

import { useEffect, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { Link, Navigate, useNavigate } from 'react-router-dom';

import FormField from '../components/FormField';
import { ensureCsrf } from '../api/client';
import {
  clearAuthError,
  loginUser,
  selectAuthError,
  selectAuthErrorField,
  selectAuthSubmitting,
  selectIsAuthenticated,
} from '../store/authSlice';

export default function LoginPage() {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const isAuthenticated = useSelector(selectIsAuthenticated);
  const serverError = useSelector(selectAuthError);
  const serverField = useSelector(selectAuthErrorField);
  const submitting = useSelector(selectAuthSubmitting);

  const [form, setForm] = useState({ login: '', password: '' });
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

    const nextErrors = {};
    if (!form.login.trim()) nextErrors.login = 'Введите логин.';
    if (!form.password) nextErrors.password = 'Введите пароль.';
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) return;

    await ensureCsrf();
    const result = await dispatch(loginUser({ login: form.login.trim(), password: form.password }));

    if (loginUser.fulfilled.match(result)) {
      // Переход зависит от прав: администратор — к пользователям.
      navigate(result.payload.is_admin ? '/users' : '/storage');
    }
  };

  const fieldError = (name) => errors[name] || (serverField === name ? serverError : '');
  const commonError = serverError && !serverField ? serverError : '';

  return (
    <div className="auth-page">
      <form className="card auth-card" onSubmit={handleSubmit} noValidate>
        <h1>Вход</h1>

        {commonError && <div className="alert alert-error" role="alert">{commonError}</div>}

        <FormField
          label="Логин"
          name="login"
          value={form.login}
          onChange={handleChange}
          error={fieldError('login')}
          autoComplete="username"
          autoFocus
        />

        <FormField
          label="Пароль"
          name="password"
          type="password"
          value={form.password}
          onChange={handleChange}
          error={fieldError('password')}
          autoComplete="current-password"
        />

        <button type="submit" className="btn btn-primary btn-block" disabled={submitting}>
          {submitting ? 'Вход…' : 'Войти'}
        </button>

        <p className="auth-switch">
          Нет учётной записи? <Link to="/register">Зарегистрируйтесь</Link>
        </p>
      </form>
    </div>
  );
}
