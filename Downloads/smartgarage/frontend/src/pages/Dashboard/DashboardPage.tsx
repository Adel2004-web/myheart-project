import { useCustomers } from '@/hooks';
import { useVehicles } from '@/hooks';
import { useAppointments } from '@/hooks';

export function DashboardPage() {
  const { data: customers } = useCustomers({ limit: 1 });
  const { data: vehicles } = useVehicles({ limit: 1 });
  const { data: scheduled } = useAppointments({ status: 'SCHEDULED', limit: 1 });
  const { data: inProgress } = useAppointments({ status: 'IN_PROGRESS', limit: 5 });

  const stats = [
    { label: 'Clients', value: customers?.meta.total ?? '—', color: 'bg-blue-50 text-blue-700' },
    { label: 'Véhicules', value: vehicles?.meta.total ?? '—', color: 'bg-violet-50 text-violet-700' },
    { label: 'RDV planifiés', value: scheduled?.meta.total ?? '—', color: 'bg-amber-50 text-amber-700' },
    { label: 'En atelier', value: inProgress?.meta.total ?? '—', color: 'bg-green-50 text-green-700' },
  ];

  return (
    <div className="p-8">
      <div className="mb-8">
        <h1 className="text-2xl font-semibold text-gray-900">Tableau de bord</h1>
        <p className="text-sm text-gray-500 mt-1">Vue d'ensemble de l'activité</p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        {stats.map(s => (
          <div key={s.label} className="card p-5">
            <p className="text-sm text-gray-500">{s.label}</p>
            <p className={`text-3xl font-semibold mt-1 ${s.color.split(' ')[1]}`}>{s.value}</p>
          </div>
        ))}
      </div>

      {/* In progress appointments */}
      <div className="card p-6">
        <h2 className="text-base font-medium text-gray-900 mb-4">Véhicules en atelier</h2>
        {inProgress?.data.length === 0 && (
          <p className="text-sm text-gray-400">Aucun véhicule en cours de traitement</p>
        )}
        <div className="space-y-3">
          {inProgress?.data.map(appt => (
            <div key={appt.id} className="flex items-center justify-between py-3 border-b border-gray-50 last:border-0">
              <div>
                <p className="text-sm font-medium text-gray-900">{appt.title}</p>
                <p className="text-xs text-gray-500 mt-0.5">
                  RDV {new Date(appt.scheduledAt).toLocaleString('fr-FR')}
                </p>
              </div>
              <span className="badge-warning">En cours</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
