import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Layout } from '@/components/Layout/Layout';
import { PrivateRoute } from '@/components/Layout/PrivateRoute';
import { LoginPage } from '@/pages/Auth/LoginPage';
import { DashboardPage } from '@/pages/Dashboard/DashboardPage';
import { CustomersPage } from '@/pages/Customers/CustomersPage';
import { CustomerDetailPage } from '@/pages/Customers/CustomerDetailPage';
import { VehiclesPage } from '@/pages/Vehicles/VehiclesPage';
import { VehicleDetailPage } from '@/pages/Vehicles/VehicleDetailPage';
import { PlanningPage } from '@/pages/Planning/PlanningPage';
import { AppointmentDetailPage } from '@/pages/Planning/AppointmentDetailPage';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route element={<PrivateRoute />}>
          <Route element={<Layout />}>
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/customers" element={<CustomersPage />} />
            <Route path="/customers/:id" element={<CustomerDetailPage />} />
            <Route path="/vehicles" element={<VehiclesPage />} />
            <Route path="/vehicles/:id" element={<VehicleDetailPage />} />
            <Route path="/planning" element={<PlanningPage />} />
            <Route path="/planning/:id" element={<AppointmentDetailPage />} />
          </Route>
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
