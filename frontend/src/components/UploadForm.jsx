/**
 * Форма загрузки файла с комментарием.
 *
 * Файл хранится в локальном состоянии компонента, а не в Redux:
 * объект File нельзя сериализовать, и держать его в глобальном store
 * бессмысленно — он нужен ровно до отправки.
 */

import { useRef, useState } from 'react';
import { useDispatch } from 'react-redux';

import { clearActionError, uploadFile } from '../store/filesSlice';
import { formatSize } from '../utils/format';

export default function UploadForm({ storageOwner, uploading }) {
  const dispatch = useDispatch();
  const inputRef = useRef(null);

  const [file, setFile] = useState(null);
  const [comment, setComment] = useState('');
  const [localError, setLocalError] = useState('');

  const handleFileChange = (event) => {
    const selected = event.target.files && event.target.files[0];
    setFile(selected || null);
    setLocalError('');
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    if (!file) {
      setLocalError('Выберите файл для загрузки.');
      return;
    }

    dispatch(clearActionError());
    setLocalError('');

    const result = await dispatch(uploadFile({ file, comment, storageOwner }));

    if (uploadFile.fulfilled.match(result)) {
      // Очищаем форму только при успехе — при ошибке пользователь
      // не должен выбирать файл заново.
      setFile(null);
      setComment('');
      if (inputRef.current) inputRef.current.value = '';
    }
  };

  return (
    <form className="card upload-form" onSubmit={handleSubmit}>
      <h2>Загрузить файл</h2>

      <div className="upload-row">
        <div className="form-field upload-file">
          <label htmlFor="upload-file">Файл</label>
          <input
            id="upload-file"
            ref={inputRef}
            type="file"
            onChange={handleFileChange}
            disabled={uploading}
          />
          {file && (
            <small className="field-hint">
              {file.name} ({formatSize(file.size)})
            </small>
          )}
          {localError && <small className="field-error" role="alert">{localError}</small>}
        </div>

        <div className="form-field upload-comment">
          <label htmlFor="upload-comment">Комментарий</label>
          <input
            id="upload-comment"
            type="text"
            value={comment}
            onChange={(event) => setComment(event.target.value)}
            placeholder="Необязательно"
            maxLength={2000}
            disabled={uploading}
          />
        </div>

        <button type="submit" className="btn btn-primary" disabled={uploading || !file}>
          {uploading ? 'Загрузка…' : 'Загрузить'}
        </button>
      </div>
    </form>
  );
}
