import { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { useVehicle, useAddServiceHistory } from '@/hooks';
import { Modal } from '@/components/ui';

export function VehicleDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { data: vehicle, isLoading } = useVehicle(id!);
  const [showServiceModal, setShowServiceModal] = useState(false);
  const addService = useAddServiceHistory();
  const { register, handleSubmit, reset } = useForm<any>();

  const onAddService = async (values: any) => {
    await addService.mutateAsync({ id: id!, data: { ...values, mileage: parseInt(values.mileage), cost: parseFloat(values.cost) } });
    reset();
    setShowServiceModal(false);
  };

  if (isLoading) return <div className="p-8 text-gray-400">Chargement…</div>;
  if (!vehicle) return <div className="p-8 text-gray-400">Véhicule introuvable</div>;

  return (
    <div className="p-8 max-w-4xl">
      <button onClick={() => navigate(-1)} className="text-sm text-gray-500 hover:text-gray-700 mb-6 flex items-center gap-1">
        ← Retour
      </button>

      {/* Header */}
      <div className="card p-6 mb-6">
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-2xl font-semibold text-gray-900">{vehicle.brand} {vehicle.model}</h1>
            <p className="text-gray-500 mt-1">{vehicle.year} · {vehicle.color ?? '—'} · <span className="badge-gray ml-1">{vehicle.fuelType}</span></p>
          </div>
          <button className="btn-primary" onClick={() => setShowServiceModal(true)}>+ Intervention</button>
        </div>

        <div className="grid grid-cols-3 gap-6 mt-6 pt-6 border-t border-gray-100">
          <div>
            <p className="text-xs text-gray-500 uppercase tracking-wider">Immatriculation</p>
            <p className="text-sm font-medium mt-1">{vehicle.licensePlate}</p>
          </div>
          <div>
            <p className="text-xs text-gray-500 uppercase tracking-wider">VIN</p>
            <p className="text-sm font-mono mt-1">{vehicle.vin}</p>
          </div>
          <div>
            <p className="text-xs text-gray-500 uppercase tracking-wider">Kilométrage</p>
            <p className="text-sm font-medium mt-1">{vehicle.mileage.toLocaleString('fr-FR')} km</p>
          </div>
        </div>
      </div>

      {/* Service history */}
      <div className="card p-6">
        <h2 className="font-medium text-gray-900 mb-4">Historique des interventions ({vehicle.serviceHistories?.length ?? 0})</h2>

        {(!vehicle.serviceHistories || vehicle.serviceHistories.length === 0) && (
          <p className="text-sm text-gray-400">Aucune intervention enregistrée</p>
        )}

        <div className="space-y-4">
          {vehicle.serviceHistories?.map(h => (
            <div key={h.id} className="border border-gray-100 rounded-lg p-4">
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <p className="text-sm text-gray-900">{h.description}</p>
                  <div className="flex gap-4 mt-2 text-xs text-gray-500">
                    <span>📅 {new Date(h.serviceDate).toLocaleDateString('fr-FR')}</span>
                    <span>🛣️ {h.mileage.toLocaleString('fr-FR')} km</span>
                  </div>
                </div>
                <span className="text-sm font-medium text-gray-900 ml-4">
                  {Number(h.cost).toLocaleString('fr-FR', { style: 'currency', currency: 'EUR' })}
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Add service modal */}
      <Modal
        open={showServiceModal}
        onClose={() => { setShowServiceModal(false); reset(); }}
        title="Ajouter une intervention"
        footer={
          <>
            <button className="btn-secondary" onClick={() => { setShowServiceModal(false); reset(); }}>Annuler</button>
            <button className="btn-primary" onClick={handleSubmit(onAddService)} disabled={addService.isPending}>
              {addService.isPending ? 'Enregistrement…' : 'Enregistrer'}
            </button>
          </>
        }
      >
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Description *</label>
            <textarea className="input min-h-[80px] resize-none" {...register('description', { required: true })} />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Date *</label>
              <input type="date" className="input" {...register('serviceDate', { required: true })} />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Kilométrage *</label>
              <input type="number" className="input" placeholder="45000" {...register('mileage', { required: true })} />
            </div>
            <div className="col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-1">Coût (€) *</label>
              <input type="number" step="0.01" className="input" placeholder="150.00" {...register('cost', { required: true })} />
            </div>
          </div>
        </div>
      </Modal>
    </div>
  );
}
