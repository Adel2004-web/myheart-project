import { useParams, useNavigate } from 'react-router-dom';
import { useCustomer, useVehicles, useAppointments } from '@/hooks';
import { StatusBadge } from '@/components/ui';

export function CustomerDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { data: customer, isLoading } = useCustomer(id!);
  const { data: vehicles } = useVehicles({ customerId: id });
  const { data: appointments } = useAppointments({ customerId: id, limit: 5 });

  if (isLoading) return <div className="p-8 text-gray-400">Chargement…</div>;
  if (!customer) return <div className="p-8 text-gray-400">Client introuvable</div>;

  return (
    <div className="p-8 max-w-4xl">
      <button onClick={() => navigate(-1)} className="text-sm text-gray-500 hover:text-gray-700 mb-6 flex items-center gap-1">
        ← Retour
      </button>

      <div className="flex items-start gap-6 mb-8">
        <div className="w-14 h-14 rounded-full bg-primary-100 flex items-center justify-center text-lg font-medium text-primary-700">
          {customer.firstName[0]}{customer.lastName[0]}
        </div>
        <div>
          <h1 className="text-2xl font-semibold text-gray-900">{customer.firstName} {customer.lastName}</h1>
          <p className="text-gray-500 text-sm mt-1">{customer.email} · {customer.phone ?? '—'}</p>
          {customer.city && <p className="text-gray-400 text-sm">{customer.address}, {customer.city} {customer.postalCode}</p>}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-6">
        {/* Vehicles */}
        <div className="card p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-medium text-gray-900">Véhicules ({vehicles?.meta.total ?? 0})</h2>
            <button className="text-sm text-primary-600 hover:text-primary-700" onClick={() => navigate('/vehicles')}>
              Voir tout
            </button>
          </div>
          <div className="space-y-3">
            {vehicles?.data.map(v => (
              <div key={v.id} className="flex items-center justify-between py-2 border-b border-gray-50 last:border-0 cursor-pointer hover:bg-gray-50 -mx-2 px-2 rounded" onClick={() => navigate(`/vehicles/${v.id}`)}>
                <div>
                  <p className="text-sm font-medium text-gray-900">{v.brand} {v.model} {v.year}</p>
                  <p className="text-xs text-gray-500">{v.licensePlate} · {v.mileage.toLocaleString('fr-FR')} km</p>
                </div>
                <span className="badge-gray text-xs">{v.fuelType}</span>
              </div>
            ))}
            {vehicles?.data.length === 0 && <p className="text-sm text-gray-400">Aucun véhicule</p>}
          </div>
        </div>

        {/* Last appointments */}
        <div className="card p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-medium text-gray-900">Derniers RDV</h2>
            <button className="text-sm text-primary-600 hover:text-primary-700" onClick={() => navigate('/planning')}>
              Voir tout
            </button>
          </div>
          <div className="space-y-3">
            {appointments?.data.map(a => (
              <div key={a.id} className="flex items-center justify-between py-2 border-b border-gray-50 last:border-0">
                <div>
                  <p className="text-sm font-medium text-gray-900">{a.title}</p>
                  <p className="text-xs text-gray-500">{new Date(a.scheduledAt).toLocaleDateString('fr-FR')}</p>
                </div>
                <StatusBadge status={a.status} />
              </div>
            ))}
            {appointments?.data.length === 0 && <p className="text-sm text-gray-400">Aucun rendez-vous</p>}
          </div>
        </div>
      </div>
    </div>
  );
}
