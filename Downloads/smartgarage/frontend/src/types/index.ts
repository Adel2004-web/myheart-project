export interface Customer {
  id: string;
  firstName: string;
  lastName: string;
  email: string;
  phone?: string;
  address?: string;
  city?: string;
  postalCode?: string;
  createdAt: string;
  updatedAt: string;
}

export interface Vehicle {
  id: string;
  customerId: string;
  brand: string;
  model: string;
  year: number;
  vin: string;
  licensePlate: string;
  mileage: number;
  fuelType: 'GASOLINE' | 'DIESEL' | 'ELECTRIC' | 'HYBRID' | 'LPG';
  color?: string;
  notes?: string;
  createdAt: string;
  serviceHistories?: ServiceHistory[];
}

export interface ServiceHistory {
  id: string;
  vehicleId: string;
  description: string;
  mileage: number;
  cost: number;
  serviceDate: string;
  createdAt: string;
}

export type AppointmentStatus = 'SCHEDULED' | 'IN_PROGRESS' | 'COMPLETED' | 'CANCELLED';
export type TaskStatus = 'PENDING' | 'IN_PROGRESS' | 'DONE';

export interface Task {
  id: string;
  appointmentId: string;
  title: string;
  status: TaskStatus;
  estimatedCost?: number;
  actualCost?: number;
}

export interface Appointment {
  id: string;
  customerId: string;
  vehicleId: string;
  mechanicId?: string;
  title: string;
  description?: string;
  status: AppointmentStatus;
  scheduledAt: string;
  startedAt?: string;
  completedAt?: string;
  estimatedDuration: number;
  createdAt: string;
  tasks: Task[];
}

export interface PaginatedResponse<T> {
  data: T[];
  meta: {
    total: number;
    page: number;
    limit: number;
    totalPages?: number;
  };
}

export interface AuthUser {
  id: string;
  email: string;
  role: string;
  token: string;
}
