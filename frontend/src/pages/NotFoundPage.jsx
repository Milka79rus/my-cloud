/** Страница 404 для несуществующих адресов. */

import { Link } from 'react-router-dom';

export default function NotFoundPage() {
  return (
    <div className="center-page">
      <h1>404</h1>
      <p>Такой страницы нет.</p>
      <Link to="/" className="btn btn-primary">На главную</Link>
    </div>
  );
}
