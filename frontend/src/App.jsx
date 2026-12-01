/**
 * Корневой компонент: маршруты и проверка сессии при старте.
 *
 * При загрузке страницы спрашиваем у сервера /api/auth/me/ — так после
 * перезагрузки браузера пользователь остаётся вошедшим, пока жива сессия.
 */

import { useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { Navigate, Route, Routes } from 'react-router-dom';

import Layout from './components/Layout';
import HomePage from './pages/HomePage';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import StoragePage from './pages/StoragePage';
import UsersPage from './pages/UsersPage';
import NotFoundPage from './pages/NotFoundPage';
import { fetchCurrentUser, selectAuthStatus, selectIsAdmin, selectIsAuthenticated } from './store/authSlice';

/** Заглушка на время проверки сессии — иначе меню «мигнёт» гостевой версией. */
function Splash() {
  return (
    <div className="splash">
      <div className="spinner" />
      <p>Загрузка…</p>
    </div>
  );
}

/** Маршрут только для вошедших. */
function PrivateRoute({ children }) {
  const isAuthenticated = useSelector(selectIsAuthenticated);
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return children;
}

/** Маршрут только для администратора. */
function AdminRoute({ children }) {
  const isAdmin = useSelector(selectIsAdmin);
  if (!isAdmin) return <Navigate to="/storage" replace />;
  return children;
}

export default function App() {
  const dispatch = useDispatch();
  const status = useSelector(selectAuthStatus);

  useEffect(() => {
    dispatch(fetchCurrentUser());
  }, [dispatch]);

  if (status === 'idle') return <Splash />;

  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<HomePage />} />
        <Route path="login" element={<LoginPage />} />
        <Route path="register" element={<RegisterPage />} />
        <Route
          path="storage"
          element={(
            <PrivateRoute>
              <StoragePage />
            </PrivateRoute>
          )}
        />
        <Route
          path="users"
          element={(
            <AdminRoute>
              <UsersPage />
            </AdminRoute>
          )}
        />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
