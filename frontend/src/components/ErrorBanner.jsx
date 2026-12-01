/** Плашка с ошибкой и кнопкой повтора — для неудачных запросов. */

export default function ErrorBanner({ message, onRetry }) {
  if (!message) return null;

  return (
    <div className="alert alert-error alert-row" role="alert">
      <span>{message}</span>
      {onRetry && (
        <button type="button" className="btn btn-small btn-outline" onClick={onRetry}>
          Повторить
        </button>
      )}
    </div>
  );
}
