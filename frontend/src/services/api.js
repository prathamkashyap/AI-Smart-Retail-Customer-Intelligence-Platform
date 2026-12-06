import axios from 'axios';

const API_ROOT = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '');
const API_BASE_URL = `${API_ROOT}/api/v1`;

const apiClient = axios.create({
  baseURL: API_BASE_URL,
});

export const api = {
  // Dashboard & Analytics
  getDashboardStats: async () => {
    const res = await apiClient.get('/dashboard/stats');
    return res.data;
  },

  getLogs: async (limit = 50, offset = 0) => {
    const res = await apiClient.get('/dashboard/logs', { params: { limit, offset } });
    return res.data;
  },

  // Vision Endpoints
  classifyProduct: async (imageFile) => {
    const formData = new FormData();
    formData.append('file', imageFile);
    const res = await apiClient.post('/classify-product', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return res.data;
  },
  searchProducts: async (imageFile, limit = 5) => {
    const formData = new FormData();
    formData.append('file', imageFile);
    const res = await apiClient.post('/visual-search', formData, { params: { limit } });
    return res.data;
  },

  // NLP & Sentiment
  analyzeSentiment: async (text) => {
    const res = await apiClient.post('/analyze-sentiment', { text });
    return res.data;
  },

  // Chatbot
  sendChatMessage: async (message) => {
    const res = await apiClient.post('/chatbot', { message });
    return res.data;
  },
};
