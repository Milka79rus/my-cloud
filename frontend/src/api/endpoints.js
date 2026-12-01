/** Функции работы с API. Каждая — тонкая обёртка над request(). */

import { request } from './client';

export const authApi = {
  me: () => request('/auth/me/'),

  login: (login, password) => request('/auth/login/', {
    method: 'POST',
    body: { login, password },
  }),

  register: ({ login, fullName, email, password }) => request('/auth/register/', {
    method: 'POST',
    body: {
      login,
      full_name: fullName,
      email,
      password,
    },
  }),

  logout: () => request('/auth/logout/', { method: 'POST' }),
};

export const usersApi = {
  list: (search = '') => {
    const query = search ? `?search=${encodeURIComponent(search)}` : '';
    return request(`/users/${query}`);
  },

  setAdmin: (id, isAdmin) => request(`/users/${id}/`, {
    method: 'PATCH',
    body: { is_admin: isAdmin },
  }),

  remove: (id) => request(`/users/${id}/`, { method: 'DELETE' }),
};

export const filesApi = {
  /** Список файлов. storageOwner — {id} или {login} для админа. */
  list: (storageOwner = null) => {
    let query = '';
    if (storageOwner && storageOwner.id) query = `?user_id=${storageOwner.id}`;
    else if (storageOwner && storageOwner.login) {
      query = `?login=${encodeURIComponent(storageOwner.login)}`;
    }
    return request(`/files/${query}`);
  },

  upload: (file, comment, storageOwner = null) => {
    const form = new FormData();
    form.append('file', file);
    form.append('comment', comment || '');

    let query = '';
    if (storageOwner && storageOwner.id) query = `?user_id=${storageOwner.id}`;

    return request(`/files/${query}`, { method: 'POST', body: form, isForm: true });
  },

  rename: (id, originalName) => request(`/files/${id}/rename/`, {
    method: 'PATCH',
    body: { original_name: originalName },
  }),

  setComment: (id, comment) => request(`/files/${id}/comment/`, {
    method: 'PATCH',
    body: { comment },
  }),

  remove: (id) => request(`/files/${id}/`, { method: 'DELETE' }),

  downloadUrl: (id) => `/api/files/${id}/download/`,
};
