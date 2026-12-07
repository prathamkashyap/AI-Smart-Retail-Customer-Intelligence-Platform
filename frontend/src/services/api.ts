import axios from 'axios';
import type {
  ChatbotResponse,
  DashboardStatsResponse,
  HealthResponse,
  LogsResponse,
  ProductClassifyResponse,
  RetailSummaryResponse,
  RevenueTrendResponse,
  SentimentResponse,
  VisualSearchResponse,
} from '../types/api';

const API_ROOT = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '');
const API_BASE_URL = `${API_ROOT}/api/v1`;

const apiClient = axios.create({
  baseURL: API_BASE_URL,
});

export function getApiErrorMessage(err: unknown, fallback: string): string {
  if (axios.isAxiosError(err)) {
    const data = err.response?.data as { message?: unknown } | undefined;
    if (typeof data?.message === 'string' && data.message.trim()) {
      return data.message;
    }
  }
  return fallback;
}

export function isUnauthorizedError(err: unknown): boolean {
  return axios.isAxiosError(err) && err.response?.status === 401;
}

export const api = {
  getHealth: async (): Promise<HealthResponse> => {
    const res = await apiClient.get<HealthResponse>('/health');
    return res.data;
  },

  getDashboardStats: async (params?: { startDate?: string; endDate?: string }): Promise<DashboardStatsResponse> => {
    const query: Record<string, string> = {};
    if (params?.startDate) query.start_date = params.startDate;
    if (params?.endDate) query.end_date = params.endDate;
    const res = await apiClient.get<DashboardStatsResponse>('/dashboard/stats', { params: query });
    return res.data;
  },

  getLogs: async (limit = 50, offset = 0): Promise<LogsResponse> => {
    const res = await apiClient.get<LogsResponse>('/dashboard/logs', { params: { limit, offset } });
    return res.data;
  },

  classifyProduct: async (imageFile: File): Promise<ProductClassifyResponse> => {
    const formData = new FormData();
    formData.append('file', imageFile);
    const res = await apiClient.post<ProductClassifyResponse>('/classify-product', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return res.data;
  },

  searchProducts: async (imageFile: File, limit = 5): Promise<VisualSearchResponse> => {
    const formData = new FormData();
    formData.append('file', imageFile);
    const res = await apiClient.post<VisualSearchResponse>('/visual-search', formData, {
      params: { limit },
    });
    return res.data;
  },

  analyzeSentiment: async (text: string): Promise<SentimentResponse> => {
    const res = await apiClient.post<SentimentResponse>('/analyze-sentiment', { text });
    return res.data;
  },

  sendChatMessage: async (message: string): Promise<ChatbotResponse> => {
    const res = await apiClient.post<ChatbotResponse>('/chatbot', { message });
    return res.data;
  },

  getRetailSummary: async (): Promise<RetailSummaryResponse> => {
    const res = await apiClient.get<RetailSummaryResponse>('/retail-analytics/summary');
    return res.data;
  },

  getRetailRevenueTrend: async (granularity: 'daily' | 'weekly' = 'weekly'): Promise<RevenueTrendResponse> => {
    const res = await apiClient.get<RevenueTrendResponse>('/retail-analytics/revenue-trend', {
      params: { granularity },
    });
    return res.data;
  },
};
