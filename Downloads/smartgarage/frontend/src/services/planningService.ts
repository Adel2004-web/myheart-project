import api from './api';
import type { Appointment, AppointmentStatus, PaginatedResponse } from '@/types';

export const planningService = {
  getAll: (params: {
    customerId?: string; vehicleId?: string;
    status?: AppointmentStatus; from?: string; to?: string;
    page?: number; limit?: number;
  } = {}) =>
    api.get<PaginatedResponse<Appointment>>('/api/appointments', { params }).then(r => r.data),

  getById: (id: string) =>
    api.get<Appointment>(`/api/appointments/${id}`).then(r => r.data),

  create: (data: Omit<Appointment, 'id' | 'createdAt' | 'tasks' | 'status'> & { tasks?: { title: string }[] }) =>
    api.post<Appointment>('/api/appointments', data).then(r => r.data),

  update: (id: string, data: Partial<Appointment>) =>
    api.put<Appointment>(`/api/appointments/${id}`, data).then(r => r.data),

  updateStatus: (id: string, status: AppointmentStatus) =>
    api.patch<Appointment>(`/api/appointments/${id}/status`, { status }).then(r => r.data),

  cancel: (id: string) =>
    api.delete(`/api/appointments/${id}`),

  updateTask: (appointmentId: string, taskId: string, data: object) =>
    api.patch(`/api/appointments/${appointmentId}/tasks/${taskId}`, data).then(r => r.data),
};
