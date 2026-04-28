import api from './api';
import type { Customer, PaginatedResponse } from '@/types';

export interface CustomerFilters {
  search?: string;
  page?: number;
  limit?: number;
}

export const customerService = {
  getAll: (filters: CustomerFilters = {}) =>
    api.get<PaginatedResponse<Customer>>('/api/customers', { params: filters }).then(r => r.data),

  getById: (id: string) =>
    api.get<Customer>(`/api/customers/${id}`).then(r => r.data),

  create: (data: Omit<Customer, 'id' | 'createdAt' | 'updatedAt'>) =>
    api.post<Customer>('/api/customers', data).then(r => r.data),

  update: (id: string, data: Partial<Customer>) =>
    api.put<Customer>(`/api/customers/${id}`, data).then(r => r.data),

  delete: (id: string) =>
    api.delete(`/api/customers/${id}`),
};
