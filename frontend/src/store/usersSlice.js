/** Список пользователей для административной панели. */

import { createAsyncThunk, createSlice } from '@reduxjs/toolkit';

import { usersApi } from '../api/endpoints';
import { loginUser, logoutUser, registerUser } from './authSlice';
export const loadUsers = createAsyncThunk(
  'users/load',
  async (search, { rejectWithValue }) => {
    try {
      return await usersApi.list(search);
    } catch (error) {
      return rejectWithValue(error.message);
    }
  },
);

export const toggleAdmin = createAsyncThunk(
  'users/toggleAdmin',
  async ({ id, isAdmin }, { rejectWithValue }) => {
    try {
      return await usersApi.setAdmin(id, isAdmin);
    } catch (error) {
      return rejectWithValue(error.message);
    }
  },
);

export const removeUser = createAsyncThunk(
  'users/remove',
  async (id, { rejectWithValue }) => {
    try {
      await usersApi.remove(id);
      return id;
    } catch (error) {
      return rejectWithValue(error.message);
    }
  },
);

const initialState = {
  items: [],
  status: 'idle',
  error: null,
  actionError: null,
  search: '',
  busyId: null,
};

const usersSlice = createSlice({
  name: 'users',
  initialState,
  reducers: {
    setSearch(state, action) {
      state.search = action.payload;
    },
    clearUsersError(state) {
      state.actionError = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(loadUsers.pending, (state) => {
        state.status = 'loading';
        state.error = null;
      })
      .addCase(loadUsers.fulfilled, (state, action) => {
        state.status = 'success';
        state.items = action.payload;
      })
      .addCase(loadUsers.rejected, (state, action) => {
        state.status = 'error';
        state.error = action.payload || 'Не удалось загрузить список пользователей.';
      })

      .addCase(toggleAdmin.pending, (state, action) => {
        state.busyId = action.meta.arg.id;
        state.actionError = null;
      })
      .addCase(toggleAdmin.fulfilled, (state, action) => {
        state.busyId = null;
        const index = state.items.findIndex((item) => item.id === action.payload.id);
        if (index !== -1) state.items[index] = action.payload;
      })
      .addCase(toggleAdmin.rejected, (state, action) => {
        state.busyId = null;
        state.actionError = action.payload || 'Не удалось изменить права.';
      })

      .addCase(removeUser.pending, (state, action) => {
        state.busyId = action.meta.arg;
        state.actionError = null;
      })
      .addCase(removeUser.fulfilled, (state, action) => {
        state.busyId = null;
        state.items = state.items.filter((item) => item.id !== action.payload);
      })
      .addCase(removeUser.rejected, (state, action) => {
        state.busyId = null;
        state.actionError = action.payload || 'Не удалось удалить пользователя.';
      })

      // Данные прошлой сессии не должны переезжать в новую: после выхода
      // в сторе остаются список пользователей и строка поиска администратора.
      .addCase(logoutUser.fulfilled, () => initialState)
      .addCase(loginUser.fulfilled, () => initialState)
      .addCase(registerUser.fulfilled, () => initialState);
  },
});

export const { setSearch, clearUsersError } = usersSlice.actions;

export const selectUsers = (state) => state.users.items;
export const selectUsersStatus = (state) => state.users.status;
export const selectUsersError = (state) => state.users.error;
export const selectUsersActionError = (state) => state.users.actionError;
export const selectUsersSearch = (state) => state.users.search;
export const selectUsersBusyId = (state) => state.users.busyId;

export default usersSlice.reducer;
