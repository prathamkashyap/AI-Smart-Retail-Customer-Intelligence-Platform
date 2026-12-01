import axios from 'axios';

const API_BASE_URL = import.meta.env.DEV ? '/api' : (import.meta.env.VITE_API_URL || '/api');

const apiClient = axios.create({
  baseURL: API_BASE_URL,
});

export const api = {
  // Dashboard & Analytics
  getDashboardStats: async () => {
    const res = await apiClient.get('/dashboard/stats');
    return res.data;
  },

  getLogs: async (limit = 50) => {
    const res = await apiClient.get(`/dashboard/logs?limit=${limit}`);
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
