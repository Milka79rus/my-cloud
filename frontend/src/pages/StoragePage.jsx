/**
 * Интерфейс управления файловым хранилищем.
 *
 * Обычный пользователь видит только своё хранилище. Администратор может
 * открыть хранилище любого пользователя — переход приходит из админки
 * через query-параметр ?user_id=<id>, поэтому такую ссылку можно
 * скопировать и открыть в новой вкладке.
 */

import { useEffect, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { Link, useSearchParams } from 'react-router-dom';

import ErrorBanner from '../components/ErrorBanner';
import FileRow from '../components/FileRow';
import UploadForm from '../components/UploadForm';
import { downloadFile } from '../api/client';
import { filesApi } from '../api/endpoints';
import { formatSize, plural } from '../utils/format';
import {
  clearActionError,
  deleteFile,
  loadFiles,
  selectFiles,
  selectFilesActionError,
  selectFilesError,
  selectFilesOwner,
  selectFilesStats,
  selectFilesStatus,
  selectIsOwnStorage,
  selectUploading,
} from '../store/filesSlice';
import { selectIsAdmin } from '../store/authSlice';

export default function StoragePage() {
  const dispatch = useDispatch();
  const [searchParams] = useSearchParams();
  const userId = searchParams.get('user_id');

  const files = useSelector(selectFiles);
  const status = useSelector(selectFilesStatus);
  const error = useSelector(selectFilesError);
  const actionError = useSelector(selectFilesActionError);
  const owner = useSelector(selectFilesOwner);
  const stats = useSelector(selectFilesStats);
  const isOwnStorage = useSelector(selectIsOwnStorage);
  const uploading = useSelector(selectUploading);
  const isAdmin = useSelector(selectIsAdmin);

  const [downloadError, setDownloadError] = useState('');

  const reload = () => dispatch(loadFiles(isAdmin && userId ? { id: userId } : null));

  useEffect(() => {
    dispatch(loadFiles(isAdmin && userId ? { id: userId } : null));
    dispatch(clearActionError());
  }, [dispatch, userId, isAdmin]);

  const handleDownload = async (file) => {
    setDownloadError('');
    try {
      await downloadFile(filesApi.downloadUrl(file.id), file.original_name);
      // Дата скачивания изменилась на сервере — обновляем список.
      dispatch(loadFiles(isAdmin && userId ? { id: userId } : null));
    } catch (downloadFailure) {
      setDownloadError(downloadFailure.message);
    }
  };

  const handleDelete = (file) => {
    // Подтверждение: удаление необратимо.
    if (window.confirm(`Удалить файл «${file.original_name}»?`)) {
      dispatch(deleteFile(file.id));
    }
  };

  const isLoading = status === 'loading';

  return (
    <div className="storage-page">
      <div className="page-head">
        <div>
          <h1>{isOwnStorage ? 'Моё хранилище' : 'Хранилище пользователя'}</h1>

          {owner && !isOwnStorage && (
            <p className="page-subtitle">
              {owner.full_name} ({owner.login})
              {isAdmin && (
                <Link to="/users" className="back-link">← к списку пользователей</Link>
              )}
            </p>
          )}

          {owner && (
            <p className="muted">
              {stats.count} {plural(stats.count, 'файл', 'файла', 'файлов')}
              {' · '}
              {formatSize(stats.size)}
            </p>
          )}
        </div>
      </div>

      <UploadForm storageOwner={isAdmin && userId ? { id: userId } : null} uploading={uploading} />

      <ErrorBanner message={actionError} />
      <ErrorBanner message={downloadError} />

      {isLoading && (
        <div className="loading-block">
          <div className="spinner" />
          <p>Загружаем список файлов…</p>
        </div>
      )}

      {status === 'error' && !isLoading && <ErrorBanner message={error} onRetry={reload} />}

      {status === 'success' && files.length === 0 && (
        <div className="empty-state">
          <div className="empty-icon" aria-hidden="true">📁</div>
          <p>В этом хранилище пока нет файлов.</p>
          <p className="muted">Загрузите первый файл — форма выше.</p>
        </div>
      )}

      {files.length > 0 && (
        <div className="table-wrap">
          <table className="file-table">
            <thead>
              <tr>
                <th>Имя файла</th>
                <th>Комментарий</th>
                <th className="col-size">Размер</th>
                <th className="col-date">Загружен</th>
                <th className="col-date">Скачан</th>
                <th className="col-actions">Действия</th>
              </tr>
            </thead>
            <tbody>
              {files.map((file) => (
                <FileRow
                  key={file.id}
                  file={file}
                  onDownload={handleDownload}
                  onDelete={handleDelete}
                />
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
