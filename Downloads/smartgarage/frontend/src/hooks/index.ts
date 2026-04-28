import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { customerService, CustomerFilters } from '@/services/customerService';
import { vehicleService } from '@/services/vehicleService';
import { planningService } from '@/services/planningService';
import type { AppointmentStatus } from '@/types';

// ─── Customer hooks ──────────────────────────────────────────────────────────

export const useCustomers = (filters: CustomerFilters = {}) =>
  useQuery({
    queryKey: ['customers', filters],
    queryFn: () => customerService.getAll(filters),
  });

export const useCustomer = (id: string) =>
  useQuery({
    queryKey: ['customers', id],
    queryFn: () => customerService.getById(id),
    enabled: !!id,
  });

export const useCreateCustomer = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: customerService.create,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['customers'] }),
  });
};

export const useUpdateCustomer = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: any }) => customerService.update(id, data),
    onSuccess: (_data: any, { id }: { id: string; data: any }) => {
      qc.invalidateQueries({ queryKey: ['customers'] });
      qc.invalidateQueries({ queryKey: ['customers', id] });
    },
  });
};

export const useDeleteCustomer = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: customerService.delete,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['customers'] }),
  });
};

// ─── Vehicle hooks ───────────────────────────────────────────────────────────

export interface VehicleFilters {
  customerId?: string;
  search?: string;
  page?: number;
  limit?: number;
}

export const useVehicles = (params: VehicleFilters = {}) =>
  useQuery({
    queryKey: ['vehicles', params],
    queryFn: () => vehicleService.getAll(params),
  });

export const useVehicle = (id: string) =>
  useQuery({
    queryKey: ['vehicles', id],
    queryFn: () => vehicleService.getById(id),
    enabled: !!id,
  });

export const useCreateVehicle = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: vehicleService.create,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['vehicles'] }),
  });
};

export const useUpdateVehicle = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: any }) => vehicleService.update(id, data),
    onSuccess: (_data: any, { id }: { id: string; data: any }) => {
      qc.invalidateQueries({ queryKey: ['vehicles'] });
      qc.invalidateQueries({ queryKey: ['vehicles', id] });
    },
  });
};

export const useAddServiceHistory = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: any }) => vehicleService.addServiceHistory(id, data),
    onSuccess: (_data: any, { id }: { id: string; data: any }) =>
      qc.invalidateQueries({ queryKey: ['vehicles', id] }),
  });
};

// ─── Planning hooks ──────────────────────────────────────────────────────────

export interface AppointmentFilters {
  customerId?: string;
  vehicleId?: string;
  status?: AppointmentStatus;
  from?: string;
  to?: string;
  page?: number;
  limit?: number;
}

export const useAppointments = (params: AppointmentFilters = {}) =>
  useQuery({
    queryKey: ['appointments', params],
    queryFn: () => planningService.getAll(params),
  });

export const useAppointment = (id: string) =>
  useQuery({
    queryKey: ['appointments', id],
    queryFn: () => planningService.getById(id),
    enabled: !!id,
  });

export const useCreateAppointment = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: planningService.create,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['appointments'] }),
  });
};

export const useUpdateAppointmentStatus = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, status }: { id: string; status: AppointmentStatus }) =>
      planningService.updateStatus(id, status),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['appointments'] }),
  });
};

export const useCancelAppointment = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: planningService.cancel,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['appointments'] }),
  });
};
