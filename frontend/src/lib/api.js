import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API_BASE = `${BACKEND_URL}/api`;

const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('nebrya_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle auth errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('nebrya_token');
      localStorage.removeItem('nebrya_user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Auth
export const authAPI = {
  register: (data) => api.post('/auth/register', data),
  login: (data) => api.post('/auth/login', data),
  getMe: () => api.get('/auth/me'),
};

// Episodes
export const episodesAPI = {
  getAll: () => api.get('/episodes'),
  getOne: (id) => api.get(`/episodes/${id}`),
  create: (data) => api.post('/episodes', data),
  update: (id, data) => api.put(`/episodes/${id}`, data),
  delete: (id) => api.delete(`/episodes/${id}`),
  generateScript: (id) => api.post(`/episodes/${id}/generate-script`),
  generateScriptPreview: (id) => api.post(`/episodes/${id}/generate-script-preview`),
  getScript: (id) => api.get(`/episodes/${id}/script`),
  updateScript: (id, script) => api.put(`/episodes/${id}/script`, { script }),
  getCostEstimate: (id) => api.get(`/episodes/${id}/cost-estimate`),
  launchProduction: (id) => api.post(`/episodes/${id}/launch-production`),
  startFullProduction: (id) => api.post(`/episodes/${id}/start-full-production`),
};

// Settings
export const settingsAPI = {
  get: () => api.get('/settings'),
  update: (data) => api.put('/settings', data),
};

// Voices
export const voicesAPI = {
  getAll: () => api.get('/voices'),
};

// Activity logs
export const activityAPI = {
  getLogs: (limit = 20) => api.get(`/activity-logs?limit=${limit}`),
};

// Stats
export const statsAPI = {
  get: () => api.get('/stats'),
};

export default api;
