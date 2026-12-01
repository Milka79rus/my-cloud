/**
 * Строка таблицы файлов.
 *
 * Действия: скачать, открыть в браузере, скопировать специальную ссылку,
 * переименовать, изменить комментарий, удалить.
 *
 * Переименование и правка комментария происходят прямо в строке:
 * так пользователь не теряет контекст списка. Enter сохраняет,
 * Escape отменяет — привычное поведение для таблиц.
 */

import { useEffect, useRef, useState } from 'react';
import { useDispatch } from 'react-redux';

import { formatDate, formatSize } from '../utils/format';
import { renameFile, updateComment } from '../store/filesSlice';

/** Кнопка «Скопировать ссылку».

    Буфер обмена может быть недоступен (нет https, запрет браузера).
    В этом случае не показываем модальное окно — оно блокирует работу
    со страницей. Вместо этого раскрываем поле с готовой ссылкой:
    пользователь скопирует её вручную. */
function CopyLinkButton({ file }) {
  const [copied, setCopied] = useState(false);
  const [shown, setShown] = useState(false);

  const url = file.public_url || `${window.location.origin}/api/public/${file.public_token}/`;

  useEffect(() => {
    if (!copied) return undefined;
    const timer = setTimeout(() => setCopied(false), 2000);
    return () => clearTimeout(timer);
  }, [copied]);

  const handleCopy = async () => {
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(url);
        setCopied(true);
        setShown(false);
        return;
      }
      const area = document.createElement('textarea');
      area.value = url;
      area.style.position = 'fixed';
      area.style.opacity = '0';
      document.body.appendChild(area);
      area.select();
      const ok = document.execCommand('copy');
      area.remove();
      if (ok) {
        setCopied(true);
        setShown(false);
        return;
      }
      setShown(true);
    } catch {
      setShown(true);
    }
  };

  return (
    <>
      <button
        type="button"
        className="btn btn-small btn-outline"
        onClick={handleCopy}
        title="Специальная ссылка для доступа без входа"
      >
        {copied ? 'Скопировано' : 'Ссылка'}
      </button>

      {shown && (
        <input
          className="link-output"
          value={url}
          readOnly
          onFocus={(event) => event.target.select()}
          aria-label="Специальная ссылка на файл"
        />
      )}
    </>
  );
}

export default function FileRow({ file, onDownload, onDelete }) {
  const dispatch = useDispatch();

  const [mode, setMode] = useState(null); // null | 'rename' | 'comment'
  const [draft, setDraft] = useState('');
  const inputRef = useRef(null);

  useEffect(() => {
    if (mode && inputRef.current) {
      inputRef.current.focus();
      inputRef.current.select();
    }
  }, [mode]);

  const startRename = () => {
    setDraft(file.original_name);
    setMode('rename');
  };

  const startComment = () => {
    setDraft(file.comment || '');
    setMode('comment');
  };

  const cancel = () => {
    setMode(null);
    setDraft('');
  };

  const save = async () => {
    if (mode === 'rename') {
      const value = draft.trim();
      if (!value || value === file.original_name) {
        cancel();
        return;
      }
      await dispatch(renameFile({ id: file.id, originalName: value }));
    } else if (mode === 'comment') {
      if (draft === (file.comment || '')) {
        cancel();
        return;
      }
      await dispatch(updateComment({ id: file.id, comment: draft }));
    }
    cancel();
  };

  const handleKeyDown = (event) => {
    if (event.key === 'Enter') {
      event.preventDefault();
      save();
    } else if (event.key === 'Escape') {
      event.preventDefault();
      cancel();
    }
  };

  return (
    <tr>
      <td className="col-name">
        {mode === 'rename' ? (
          <input
            ref={inputRef}
            className="inline-input"
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={handleKeyDown}
            onBlur={save}
            maxLength={255}
            aria-label="Новое имя файла"
          />
        ) : (
          <span className="file-name" title={file.original_name}>{file.original_name}</span>
        )}
      </td>

      <td className="col-comment">
        {mode === 'comment' ? (
          <input
            ref={inputRef}
            className="inline-input"
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={handleKeyDown}
            onBlur={save}
            maxLength={2000}
            aria-label="Комментарий к файлу"
          />
        ) : (
          <span className={file.comment ? '' : 'muted'}>
            {file.comment || '—'}
          </span>
        )}
      </td>

      <td className="col-size">{formatSize(file.size)}</td>
      <td className="col-date">{formatDate(file.uploaded_at)}</td>
      <td className="col-date">{formatDate(file.last_downloaded_at)}</td>

      <td className="col-actions">
        <div className="actions">
          <button
            type="button"
            className="btn btn-small btn-outline"
            onClick={() => onDownload(file)}
            title="Скачать на компьютер"
          >
            Скачать
          </button>

          <a
            className="btn btn-small btn-outline"
            href={`/api/public/${file.public_token}/preview/`}
            target="_blank"
            rel="noreferrer"
            title="Открыть в новой вкладке браузера"
          >
            Открыть
          </a>

          <CopyLinkButton file={file} />

          <button
            type="button"
            className="btn btn-small btn-outline"
            onClick={startRename}
            title="Переименовать файл"
          >
            Имя
          </button>

          <button
            type="button"
            className="btn btn-small btn-outline"
            onClick={startComment}
            title="Изменить комментарий"
          >
            Коммент.
          </button>

          <button
            type="button"
            className="btn btn-small btn-danger"
            onClick={() => onDelete(file)}
            title="Удалить файл"
          >
            Удалить
          </button>
        </div>
      </td>
    </tr>
  );
}
