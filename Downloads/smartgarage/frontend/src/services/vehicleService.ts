import api from './api';
import type { Vehicle, ServiceHistory, PaginatedResponse } from '@/types';

export const vehicleService = {
  getAll: (params: { customerId?: string; search?: string; page?: number; limit?: number } = {}) =>
    api.get<PaginatedResponse<Vehicle>>('/api/vehicles', { params }).then(r => r.data),

  getById: (id: string) =>
    api.get<Vehicle>(`/api/vehicles/${id}`).then(r => r.data),

  create: (data: Omit<Vehicle, 'id' | 'createdAt' | 'updatedAt' | 'serviceHistories'>) =>
    api.post<Vehicle>('/api/vehicles', data).then(r => r.data),

  update: (id: string, data: Partial<Vehicle>) =>
    api.put<Vehicle>(`/api/vehicles/${id}`, data).then(r => r.data),

  delete: (id: string) =>
    api.delete(`/api/vehicles/${id}`),

  addServiceHistory: (id: string, data: Omit<ServiceHistory, 'id' | 'vehicleId' | 'createdAt'>) =>
    api.post<ServiceHistory>(`/api/vehicles/${id}/service-history`, data).then(r => r.data),
};
