import axios from 'axios';
import { supabase } from './supabaseClient';

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(
  /\/+$/,
  ''
);

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120000,
});

// Automatically attach the active Supabase JWT token to every backend request
apiClient.interceptors.request.use(async (config) => {
  if (supabase) {
    const {
      data: { session },
    } = await supabase.auth.getSession();
    if (session?.access_token) {
      config.headers.Authorization = `Bearer ${session.access_token}`;
    }
  }
  return config;
});

// Normalize API error messages
export function extractErrorMessage(error, fallback = 'An unexpected error occurred.') {
  if (error?.response?.data?.detail) {
    const detail = error.response.data.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) {
      return detail.map((d) => d.msg || JSON.stringify(d)).join(', ');
    }
  }
  if (error?.message) return error.message;
  return fallback;
}

// System Health
export const systemApi = {
  health: async () => (await apiClient.get('/health')).data,
};

// Documents
export const documentsApi = {
  list: async (params = {}) => {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined)
    );
    return (await apiClient.get('/api/documents', { params: cleanParams })).data;
  },
  getDetail: async (documentId) =>
    (await apiClient.get(`/api/documents/${documentId}`)).data,
  upload: async (file, vehicleModel, onProgress) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('vehicle_model', vehicleModel);
    return (
      await apiClient.post('/api/documents/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: onProgress,
      })
    ).data;
  },
  retry: async (documentId) =>
    (await apiClient.post(`/api/documents/${documentId}/retry`)).data,
  remove: async (documentId) =>
    (await apiClient.delete(`/api/documents/${documentId}`)).data,
};

// Chat & Conversations
export const chatApi = {
  sendMessage: async (payload) =>
    (await apiClient.post('/api/chat', payload)).data,
  listConversations: async () =>
    (await apiClient.get('/api/conversations')).data,
  getConversation: async (conversationId) =>
    (await apiClient.get(`/api/conversations/${conversationId}`)).data,
  deleteConversation: async (conversationId) =>
    (await apiClient.delete(`/api/conversations/${conversationId}`)).data,
};

// Automotive Agent (Features, Comparisons, Recommendations)
export const vehiclesApi = {
  getFeatures: async (payload) =>
    (await apiClient.post('/api/vehicles/features', payload)).data,
  compare: async (payload) =>
    (await apiClient.post('/api/vehicles/compare', payload)).data,
  recommend: async (payload) =>
    (await apiClient.post('/api/vehicles/recommend', payload)).data,
};
