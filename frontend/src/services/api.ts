import axios from 'axios';
import AsyncStorage from '@react-native-async-storage/async-storage';
import Constants from 'expo-constants';
import type { User, Mission, Message, AuthResponse } from '../types';

const API_URL = Constants.expoConfig?.extra?.EXPO_PUBLIC_BACKEND_URL || process.env.EXPO_PUBLIC_BACKEND_URL || '';

const api = axios.create({
  baseURL: `${API_URL}/api`,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add token to requests
api.interceptors.request.use(
  async (config) => {
    const token = await AsyncStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Auth API
export const authAPI = {
  register: async (data: {
    name: string;
    email: string;
    password: string;
    phone: string;
    user_type: string;
  }): Promise<AuthResponse> => {
    const response = await api.post('/auth/register', data);
    return response.data;
  },

  login: async (email: string, password: string): Promise<AuthResponse> => {
    const response = await api.post('/auth/login', { email, password });
    return response.data;
  },

  getMe: async (): Promise<User> => {
    const response = await api.get('/auth/me');
    return response.data;
  },

  updateMe: async (data: any): Promise<User> => {
    const response = await api.put('/auth/me', data);
    return response.data;
  },
};

// User API
export const userAPI = {
  updateLocation: async (lat: number, lng: number): Promise<void> => {
    await api.post('/users/location', { lat, lng });
  },

  getHelpers: async (lat?: number, lng?: number): Promise<User[]> => {
    const params = lat && lng ? { lat, lng } : {};
    const response = await api.get('/users/helpers', { params });
    return response.data;
  },
};

// Mission API
export const missionAPI = {
  create: async (data: {
    title: string;
    description: string;
    category: string;
    urgency: string;
    location: { lat: number; lng: number; address?: string };
    price_offered: number;
  }): Promise<Mission> => {
    const response = await api.post('/missions', data);
    return response.data;
  },

  getAll: async (statusFilter?: string): Promise<Mission[]> => {
    const params = statusFilter ? { status_filter: statusFilter } : {};
    const response = await api.get('/missions', { params });
    return response.data;
  },

  getMy: async (): Promise<Mission[]> => {
    const response = await api.get('/missions/my');
    return response.data;
  },

  getById: async (id: string): Promise<Mission> => {
    const response = await api.get(`/missions/${id}`);
    return response.data;
  },

  accept: async (id: string): Promise<void> => {
    await api.put(`/missions/${id}/accept`);
  },

  updateStatus: async (id: string, status: string): Promise<void> => {
    await api.put(`/missions/${id}/status`, { status });
  },
};

// Message API
export const messageAPI = {
  send: async (data: {
    mission_id: string;
    receiver_id: string;
    message: string;
  }): Promise<Message> => {
    const response = await api.post('/messages', data);
    return response.data;
  },

  getByMission: async (missionId: string): Promise<Message[]> => {
    const response = await api.get(`/messages/${missionId}`);
    return response.data;
  },
};

export default api;
