/**
 * Административная панель: список пользователей.
 *
 * Показывает логин, полное имя, email, признак администратора и сводку
 * по хранилищу (количество и размер файлов). Отсюда можно перейти
 * к файлам любого пользователя, изменить признак администратора
 * и удалить учётную запись.
 */

import { useEffect, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { Link, Navigate } from 'react-router-dom';

import ErrorBanner from '../components/ErrorBanner';
import { formatDate, formatSize, plural } from '../utils/format';
import { selectIsAdmin, selectUser } from '../store/authSlice';
import {
  clearUsersError,
  loadUsers,
  removeUser,
  selectUsers,
  selectUsersActionError,
  selectUsersBusyId,
  selectUsersError,
  selectUsersSearch,
  selectUsersStatus,
  setSearch,
  toggleAdmin,
} from '../store/usersSlice';

export default function UsersPage() {
  const dispatch = useDispatch();
  const isAdmin = useSelector(selectIsAdmin);
  const currentUser = useSelector(selectUser);

  const users = useSelector(selectUsers);
  const status = useSelector(selectUsersStatus);
  const error = useSelector(selectUsersError);
  const actionError = useSelector(selectUsersActionError);
  const busyId = useSelector(selectUsersBusyId);
  const search = useSelector(selectUsersSearch);

  const [searchInput, setSearchInput] = useState(search);

  useEffect(() => {
    if (isAdmin) dispatch(loadUsers(search));
  }, [dispatch, isAdmin, search]);

  // Поиск с задержкой: не шлём запрос на каждое нажатие клавиши.
  useEffect(() => {
    const timer = setTimeout(() => {
      if (searchInput !== search) dispatch(setSearch(searchInput.trim()));
    }, 400);
    return () => clearTimeout(timer);
  }, [searchInput, search, dispatch]);

  // Проверка прав — после всех хуков, иначе при смене пользователя
  // изменится порядок вызова хуков и React выдаст ошибку.
  if (!isAdmin) return <Navigate to="/storage" replace />;

  const handleToggleAdmin = (user) => {
    dispatch(clearUsersError());
    dispatch(toggleAdmin({ id: user.id, isAdmin: !user.is_admin }));
  };

  const handleRemove = (user) => {
    const confirmed = window.confirm(
      `Удалить пользователя «${user.login}» вместе со всеми его файлами?\n`
      + 'Действие необратимо.',
    );
    if (confirmed) {
      dispatch(clearUsersError());
      dispatch(removeUser(user.id));
    }
  };

  const reload = () => dispatch(loadUsers(search));

  return (
    <div className="users-page">
      <div className="page-head">
        <div>
          <h1>Пользователи</h1>
          <p className="muted">
            {users.length} {plural(users.length, 'учётная запись', 'учётные записи', 'учётных записей')}
          </p>
        </div>

        <div className="search-box">
          <input
            type="search"
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
            placeholder="Поиск по логину, имени, email"
            aria-label="Поиск пользователей"
          />
        </div>
      </div>

      <ErrorBanner message={actionError} />

      {status === 'loading' && (
        <div className="loading-block">
          <div className="spinner" />
          <p>Загружаем список…</p>
        </div>
      )}

      {status === 'error' && <ErrorBanner message={error} onRetry={reload} />}

      {status === 'success' && users.length === 0 && (
        <div className="empty-state">
          <p>Пользователи не найдены.</p>
          {search && <p className="muted">Попробуйте изменить запрос.</p>}
        </div>
      )}

      {users.length > 0 && (
        <div className="table-wrap">
          <table className="user-table">
            <thead>
              <tr>
                <th>Логин</th>
                <th>Полное имя</th>
                <th>Email</th>
                <th className="col-center">Админ</th>
                <th className="col-center">Файлы</th>
                <th className="col-size">Размер</th>
                <th className="col-date">Регистрация</th>
                <th className="col-actions">Действия</th>
              </tr>
            </thead>
            <tbody>
              {users.map((user) => {
                const isSelf = currentUser && currentUser.id === user.id;
                const busy = busyId === user.id;

                return (
                  <tr key={user.id} className={isSelf ? 'row-self' : undefined}>
                    <td>
                      <strong>{user.login}</strong>
                      {isSelf && <span className="badge-self">это вы</span>}
                    </td>
                    <td>{user.full_name}</td>
                    <td className="col-email">{user.email}</td>

                    <td className="col-center">
                      {user.is_admin ? (
                        <span className="badge-admin">да</span>
                      ) : (
                        <span className="muted">нет</span>
                      )}
                    </td>

                    <td className="col-center">
                      {user.files_count > 0 ? (
                        <Link
                          to={`/storage?user_id=${user.id}`}
                          title="Открыть хранилище пользователя"
                        >
                          {user.files_count}
                        </Link>
                      ) : (
                        <span className="muted">0</span>
                      )}
                    </td>

                    <td className="col-size">{formatSize(user.files_size)}</td>
                    <td className="col-date">{formatDate(user.date_joined)}</td>

                    <td className="col-actions">
                      <div className="actions">
                        <Link
                          to={`/storage?user_id=${user.id}`}
                          className="btn btn-small btn-outline"
                          title="Открыть файлы пользователя"
                        >
                          Хранилище
                        </Link>

                        <button
                          type="button"
                          className="btn btn-small btn-outline"
                          onClick={() => handleToggleAdmin(user)}
                          disabled={busy || isSelf}
                          title={isSelf ? 'Нельзя изменить свои права' : 'Изменить признак администратора'}
                        >
                          {user.is_admin ? 'Снять админа' : 'Сделать админом'}
                        </button>

                        <button
                          type="button"
                          className="btn btn-small btn-danger"
                          onClick={() => handleRemove(user)}
                          disabled={busy || isSelf}
                          title={isSelf ? 'Нельзя удалить себя' : 'Удалить пользователя'}
                        >
                          Удалить
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
