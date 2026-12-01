/**
 * Общий каркас страниц: шапка с навигацией и подвал.
 *
 * Состав меню зависит от состояния аутентификации — требование задания:
 * «все страницы должны содержать навигационное меню, формируемое
 * в зависимости от состояния аутентификации пользователя».
 */

import { useDispatch, useSelector } from 'react-redux';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';

import {
  logoutUser,
  selectIsAdmin,
  selectIsAuthenticated,
  selectUser,
} from '../store/authSlice';

export default function Layout() {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const user = useSelector(selectUser);
  const isAuthenticated = useSelector(selectIsAuthenticated);
  const isAdmin = useSelector(selectIsAdmin);

  const handleLogout = async () => {
    await dispatch(logoutUser());
    navigate('/');
  };

  return (
    <div className="app">
      <header className="header">
        <div className="header-inner">
          <Link to="/" className="logo">
            <span className="logo-icon" aria-hidden="true">☁</span>
            <span>My Cloud</span>
          </Link>

          <nav className="nav" aria-label="Основная навигация">
            {isAuthenticated && (
              <>
                <NavLink to="/storage" className="nav-link">Моё хранилище</NavLink>
                {isAdmin && <NavLink to="/users" className="nav-link">Пользователи</NavLink>}
              </>
            )}
          </nav>

          <div className="header-user">
            {isAuthenticated ? (
              <>
                <span className="user-name" title={user.email}>
                  {user.full_name || user.login}
                  {isAdmin && <span className="badge-admin">админ</span>}
                </span>
                <button type="button" className="btn btn-ghost" onClick={handleLogout}>
                  Выход
                </button>
              </>
            ) : (
              <>
                <Link to="/login" className="btn btn-ghost">Вход</Link>
                <Link to="/register" className="btn btn-primary">Регистрация</Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="main">
        <Outlet />
      </main>

      <footer className="footer">
        <p>My Cloud — учебный проект. Облачное хранилище файлов.</p>
      </footer>
    </div>
  );
}
