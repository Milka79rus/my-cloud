/**
 * Состояние файлового хранилища.
 *
 * storageOwner — чьё хранилище открыто. null значит «своё».
 * Это позволяет администратору перейти в хранилище любого пользователя,
 * не заводя отдельного экземпляра состояния.
 */

import { createAsyncThunk, createSlice } from '@reduxjs/toolkit';

import { filesApi } from '../api/endpoints';
import { loginUser, logoutUser, registerUser } from './authSlice';

export const loadFiles = createAsyncThunk(
  'files/load',
  async (storageOwner, { rejectWithValue }) => {
    try {
      return await filesApi.list(storageOwner);
    } catch (error) {
      return rejectWithValue(error.message);
    }
  },
);

export const uploadFile = createAsyncThunk(
  'files/upload',
  async ({ file, comment, storageOwner }, { rejectWithValue }) => {
    try {
      return await filesApi.upload(file, comment, storageOwner);
    } catch (error) {
      return rejectWithValue(error.message);
    }
  },
);

export const renameFile = createAsyncThunk(
  'files/rename',
  async ({ id, originalName }, { rejectWithValue }) => {
    try {
      return await filesApi.rename(id, originalName);
    } catch (error) {
      return rejectWithValue(error.message);
    }
  },
);

export const updateComment = createAsyncThunk(
  'files/updateComment',
  async ({ id, comment }, { rejectWithValue }) => {
    try {
      return await filesApi.setComment(id, comment);
    } catch (error) {
      return rejectWithValue(error.message);
    }
  },
);

export const deleteFile = createAsyncThunk(
  'files/delete',
  async (id, { rejectWithValue }) => {
    try {
      await filesApi.remove(id);
      return id;
    } catch (error) {
      return rejectWithValue(error.message);
    }
  },
);

const initialState = {
  items: [],
  owner: null,
  filesCount: 0,
  filesSize: 0,
  isOwnStorage: true,
  status: 'idle', // idle | loading | success | error
  requestId: null, // id последнего запроса списка: отсекает запоздавшие ответы
  error: null,
  actionError: null,
  uploading: false,
  storageOwner: null, // {id, login} — чужое хранилище для админа
};

const filesSlice = createSlice({
  name: 'files',
  initialState,
  reducers: {
    clearActionError(state) {
      state.actionError = null;
    },
    setStorageOwner(state, action) {
      state.storageOwner = action.payload;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(loadFiles.pending, (state, action) => {
        state.status = 'loading';
        state.error = null;
        state.requestId = action.meta.requestId;

        // Хранилище могло смениться: администратор открыл чужое, не выходя
        // из аккаунта. Файлы, владельца и статистику предыдущего показывать
        // нельзя — иначе на экране останутся данные прошлого пользователя.
        state.items = [];
        state.owner = null;
        state.filesCount = 0;
        state.filesSize = 0;
        // Признак «своё хранилище» известен уже из аргумента: null — своё,
        // {id} — чужое. Иначе заголовок успел бы показать «Моё хранилище».
        state.isOwnStorage = !action.meta.arg;
      })
      .addCase(loadFiles.fulfilled, (state, action) => {
        // Пока запрос шёл, список могли запросить заново: ответ устаревшего
        // запроса не должен перетирать актуальные данные.
        if (action.meta.requestId !== state.requestId) return;

        state.status = 'success';
        state.items = action.payload.files;
        state.owner = action.payload.owner;
        state.filesCount = action.payload.files_count;
        state.filesSize = action.payload.files_size;
        state.isOwnStorage = action.payload.is_own_storage;
      })
      .addCase(loadFiles.rejected, (state, action) => {
        if (action.meta.requestId !== state.requestId) return;

        state.status = 'error';
        state.error = action.payload || 'Не удалось загрузить файлы.';
      })

      .addCase(uploadFile.pending, (state) => {
        state.uploading = true;
        state.actionError = null;
      })
      .addCase(uploadFile.fulfilled, (state, action) => {
        state.uploading = false;
        // Новый файл — в начало списка, как на сервере (сортировка по дате).
        state.items.unshift(action.payload);
        state.filesCount += 1;
        state.filesSize += action.payload.size;
      })
      .addCase(uploadFile.rejected, (state, action) => {
        state.uploading = false;
        state.actionError = action.payload || 'Не удалось загрузить файл.';
      })

      .addCase(renameFile.fulfilled, (state, action) => {
        const index = state.items.findIndex((item) => item.id === action.payload.id);
        if (index !== -1) state.items[index] = action.payload;
      })
      .addCase(renameFile.rejected, (state, action) => {
        state.actionError = action.payload || 'Не удалось переименовать файл.';
      })

      .addCase(updateComment.fulfilled, (state, action) => {
        const index = state.items.findIndex((item) => item.id === action.payload.id);
        if (index !== -1) state.items[index] = action.payload;
      })
      .addCase(updateComment.rejected, (state, action) => {
        state.actionError = action.payload || 'Не удалось изменить комментарий.';
      })

      .addCase(deleteFile.fulfilled, (state, action) => {
        const removed = state.items.find((item) => item.id === action.payload);
        state.items = state.items.filter((item) => item.id !== action.payload);
        if (removed) {
          state.filesCount = Math.max(0, state.filesCount - 1);
          state.filesSize = Math.max(0, state.filesSize - removed.size);
        }
      })
      .addCase(deleteFile.rejected, (state, action) => {
        state.actionError = action.payload || 'Не удалось удалить файл.';
      })

      // Данные прошлой сессии не должны переезжать в новую: после выхода
      // в сторе остаются файлы и чужое хранилище, при смене пользователя —
      // данные предыдущего аккаунта.
      .addCase(logoutUser.fulfilled, () => initialState)
      .addCase(loginUser.fulfilled, () => initialState)
      .addCase(registerUser.fulfilled, () => initialState);
  },
});

export const { clearActionError, setStorageOwner } = filesSlice.actions;

export const selectFiles = (state) => state.files.items;
export const selectFilesStatus = (state) => state.files.status;
export const selectFilesError = (state) => state.files.error;
export const selectFilesActionError = (state) => state.files.actionError;
export const selectFilesOwner = (state) => state.files.owner;
export const selectFilesStats = (state) => ({
  count: state.files.filesCount,
  size: state.files.filesSize,
});
export const selectIsOwnStorage = (state) => state.files.isOwnStorage;
export const selectUploading = (state) => state.files.uploading;

export default filesSlice.reducer;
