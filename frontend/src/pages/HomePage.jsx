/** Главная страница: общая информация о приложении и переходы к входу/регистрации. */

import { useSelector } from 'react-redux';
import { Link } from 'react-router-dom';

import { selectIsAdmin, selectIsAuthenticated, selectUser } from '../store/authSlice';

const FEATURES = [
  { icon: '⬆', title: 'Загрузка', text: 'Загружайте файлы любого типа и добавляйте к ним комментарии.' },
  { icon: '✎', title: 'Управление', text: 'Переименовывайте, редактируйте комментарии и удаляйте файлы.' },
  { icon: '⬇', title: 'Скачивание', text: 'Скачивайте файлы на компьютер или открывайте в браузере.' },
  { icon: '🔗', title: 'Ссылки', text: 'Делитесь файлом по специальной ссылке — без регистрации получателя.' },
];

export default function HomePage() {
  const isAuthenticated = useSelector(selectIsAuthenticated);
  const isAdmin = useSelector(selectIsAdmin);
  const user = useSelector(selectUser);

  return (
    <div className="home">
      <section className="hero">
        <h1>My Cloud — ваше облачное хранилище</h1>
        <p className="hero-text">
          Храните файлы на сервере, получайте к ним доступ из браузера
          и делитесь ими по ссылке.
        </p>

        {isAuthenticated ? (
          <div className="hero-actions">
            <p>
              Вы вошли как <strong>{user.full_name || user.login}</strong>.
            </p>
            <Link to="/storage" className="btn btn-primary btn-lg">Открыть хранилище</Link>
            {isAdmin && (
              <Link to="/users" className="btn btn-secondary btn-lg">Управление пользователями</Link>
            )}
          </div>
        ) : (
          <div className="hero-actions">
            <Link to="/register" className="btn btn-primary btn-lg">Зарегистрироваться</Link>
            <Link to="/login" className="btn btn-secondary btn-lg">Войти</Link>
          </div>
        )}
      </section>

      <section className="features">
        {FEATURES.map((feature) => (
          <article key={feature.title} className="feature">
            <div className="feature-icon" aria-hidden="true">{feature.icon}</div>
            <h3>{feature.title}</h3>
            <p>{feature.text}</p>
          </article>
        ))}
      </section>

      <section className="info">
        <h2>Как начать</h2>
        <ol>
          <li>Зарегистрируйтесь: укажите логин, полное имя, email и пароль.</li>
          <li>Откройте «Моё хранилище» и загрузите первый файл.</li>
          <li>Нажмите «Ссылка» у файла, чтобы скопировать адрес для скачивания.</li>
        </ol>
      </section>
    </div>
  );
}
