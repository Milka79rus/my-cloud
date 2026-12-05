/**
 * Состояние аутентификации.
 *
 * user === null означает «не вошёл». Отдельного флага isAuthenticated нет:
 * два источника правды пришлось бы синхронизировать, и рано или поздно
 * они разъедутся.
 */

import { createAsyncThunk, createSlice } from '@reduxjs/toolkit';

import { authApi } from '../api/endpoints';

export const fetchCurrentUser = createAsyncThunk(
  'auth/fetchCurrentUser',
  async (_, { rejectWithValue }) => {
    try {
      const data = await authApi.me();
      return data.authenticated ? data.user : null;
    } catch (error) {
      return rejectWithValue(error.message);
    }
  },
);

export const loginUser = createAsyncThunk(
  'auth/login',
  async ({ login, password }, { rejectWithValue }) => {
    try {
      return await authApi.login(login, password);
    } catch (error) {
      return rejectWithValue({ message: error.message, field: error.field });
    }
  },
);

export const registerUser = createAsyncThunk(
  'auth/register',
  async (form, { rejectWithValue }) => {
    try {
      return await authApi.register(form);
    } catch (error) {
      return rejectWithValue({ message: error.message, field: error.field });
    }
  },
);

export const logoutUser = createAsyncThunk(
  'auth/logout',
  async (_, { rejectWithValue }) => {
    try {
      await authApi.logout();
      return true;
    } catch (error) {
      return rejectWithValue(error.message);
    }
  },
);

const initialState = {
  user: null,
  status: 'idle', // idle | loading | authenticated | anonymous
  error: null,
  errorField: null,
  submitting: false,
};

const authSlice = createSlice({
  name: 'auth',
  initialState,
  reducers: {
    clearAuthError(state) {
      state.error = null;
      state.errorField = null;
    },
  },
  extraReducers: (builder) => {
    builder
      // Проверка сессии при загрузке страницы.
      .addCase(fetchCurrentUser.fulfilled, (state, action) => {
        state.user = action.payload;
        state.status = action.payload ? 'authenticated' : 'anonymous';
      })
      .addCase(fetchCurrentUser.rejected, (state) => {
        state.user = null;
        state.status = 'anonymous';
      })

      // Вход.
      .addCase(loginUser.pending, (state) => {
        state.submitting = true;
        state.error = null;
        state.errorField = null;
      })
      .addCase(loginUser.fulfilled, (state, action) => {
        state.submitting = false;
        state.user = action.payload;
        state.status = 'authenticated';
      })
      .addCase(loginUser.rejected, (state, action) => {
        state.submitting = false;
        state.error = action.payload?.message || 'Не удалось войти.';
        state.errorField = action.payload?.field || null;
      })

      // Регистрация.
      .addCase(registerUser.pending, (state) => {
        state.submitting = true;
        state.error = null;
        state.errorField = null;
      })
      .addCase(registerUser.fulfilled, (state, action) => {
        state.submitting = false;
        state.user = action.payload;
        state.status = 'authenticated';
      })
      .addCase(registerUser.rejected, (state, action) => {
        state.submitting = false;
        state.error = action.payload?.message || 'Не удалось зарегистрироваться.';
        state.errorField = action.payload?.field || null;
      })

      // Выход. Обработчика rejected намеренно нет: если сервер не закрыл
      // сессию, пользователь остаётся вошедшим — иначе после перезагрузки
      // он окажется авторизованным, считая себя вышедшим. Текст ошибки
      // показывает Layout, он локальный и не смешивается с ошибками входа.
      .addCase(logoutUser.fulfilled, (state) => {
        state.user = null;
        state.status = 'anonymous';
        state.error = null;
        state.errorField = null;
      });
  },
});

export const { clearAuthError } = authSlice.actions;

export const selectUser = (state) => state.auth.user;
export const selectIsAdmin = (state) => Boolean(state.auth.user && state.auth.user.is_admin);
export const selectIsAuthenticated = (state) => Boolean(state.auth.user);
export const selectAuthStatus = (state) => state.auth.status;
export const selectAuthError = (state) => state.auth.error;
export const selectAuthErrorField = (state) => state.auth.errorField;
export const selectAuthSubmitting = (state) => state.auth.submitting;

export default authSlice.reducer;
