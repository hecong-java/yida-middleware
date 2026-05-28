import axios from 'axios';

const api = axios.create({
  baseURL: '/admin/api',
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
});

// Request interceptor: inject JWT
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('admin_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor: handle 401
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('admin_token');
      window.location.href = '/admin/login';
    }
    return Promise.reject(error);
  }
);

// Auth API
export const authApi = {
  login: (username: string, password: string) =>
    api.post('/login', new URLSearchParams({ username, password }), {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    }),
  changePassword: (old_password: string, new_password: string) =>
    api.post('/change-password', { old_password, new_password }),
};

// Schemes API
export const schemesApi = {
  list: () => api.get('/schemes'),
  get: (id: string) => api.get(`/schemes/${id}`),
  create: (data: Record<string, unknown>) => api.post('/schemes', data),
  update: (id: string, data: Record<string, unknown>) => api.put(`/schemes/${id}`, data),
  delete: (id: string) => api.delete(`/schemes/${id}`),
  updateFieldConfig: (id: string, data: Record<string, unknown>) =>
    api.put(`/schemes/${id}`, data),
  getMappings: (id: string) => api.get(`/schemes/${id}/mappings`),
  updateMappings: (id: string, data: Record<string, unknown>) => api.put(`/schemes/${id}/mappings`, data),
  syncComponents: (id: string) => api.post(`/schemes/${id}/sync-components`),
  getComponents: (id: string) => api.get(`/schemes/${id}/components`),
  getSteps: (id: string) => api.get(`/schemes/${id}/steps`),
  updateSteps: (id: string, data: Record<string, unknown>) => api.put(`/schemes/${id}/steps`, data),
  previewMapping: (id: string, data: Record<string, unknown>) => api.post(`/schemes/${id}/preview-mapping`, data),
  testFlow: (id: string, data: Record<string, unknown>) => api.post(`/schemes/${id}/test-flow`, data),
};

// Kingdee Field Catalog API
export const kingdeeApi = {
  getFields: () => api.get('/kingdee-fields'),
};

// Logs API
export const logsApi = {
  list: (params: Record<string, unknown>) => api.get('/logs', { params }),
  get: (id: number) => api.get(`/logs/${id}`),
};

// Dashboard API
export const dashboardApi = {
  getStats: () => api.get('/dashboard'),
};

// Alerts API
export const alertsApi = {
  getConfig: () => api.get('/alerts/config'),
  updateConfig: (data: Record<string, unknown>) => api.put('/alerts/config', data),
  testAlert: () => api.post('/alerts/test'),
};

// WritebackRules API
export const writebackRulesApi = {
  list: () => api.get('/writeback-rules'),
  get: (id: string) => api.get(`/writeback-rules/${id}`),
  create: (data: Record<string, unknown>) => api.post('/writeback-rules', data),
  update: (id: string, data: Record<string, unknown>) => api.put(`/writeback-rules/${id}`, data),
  delete: (id: string) => api.delete(`/writeback-rules/${id}`),
  getLogs: (id: string) => api.get(`/writeback-rules/${id}/logs`),
  syncComponents: (id: string) => api.post(`/writeback-rules/${id}/sync-components`),
  getComponents: (id: string) => api.get(`/writeback-rules/${id}/components`),
};

export default api;
