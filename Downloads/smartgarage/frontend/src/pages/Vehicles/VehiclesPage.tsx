import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { DataTable, Modal, SearchInput, Pagination, StatusBadge } from '@/components/ui';
import { useVehicles, useCreateVehicle, useCustomers } from '@/hooks';
import type { Vehicle } from '@/types';
import type { Column } from '@/components/ui';

const FUEL_TYPES = ['GASOLINE', 'DIESEL', 'ELECTRIC', 'HYBRID', 'LPG'];

const columns: Column<Vehicle>[] = [
  { key: 'brand',        header: 'Véhicule', render: r => `${r.brand} ${r.model} (${r.year})` },
  { key: 'licensePlate', header: 'Immatriculation' },
  { key: 'vin',          header: 'VIN', className: 'font-mono text-xs' },
  { key: 'mileage',      header: 'Kilométrage', render: r => `${r.mileage.toLocaleString('fr-FR')} km` },
  { key: 'fuelType',     header: 'Carburant',   render: r => <span className="badge-gray">{r.fuelType}</span> },
];

export function VehiclesPage() {
  const navigate = useNavigate();
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [showModal, setShowModal] = useState(false);

  const { data, isLoading } = useVehicles({ search, page, limit: 20 });
  const { data: customers } = useCustomers({ limit: 100 });
  const createMutation = useCreateVehicle();

  const { register, handleSubmit, reset, formState: { errors } } = useForm<any>();

  const onSubmit = async (values: any) => {
    await createMutation.mutateAsync({ ...values, year: parseInt(values.year), mileage: parseInt(values.mileage || '0') });
    reset();
    setShowModal(false);
  };

  return (
    <div className="p-8">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-semibold text-gray-900">Véhicules</h1>
          <p className="text-sm text-gray-500 mt-1">{data?.meta.total ?? 0} véhicules enregistrés</p>
        </div>
        <button className="btn-primary" onClick={() => setShowModal(true)}>+ Nouveau véhicule</button>
      </div>

      <div className="mb-4">
        <SearchInput value={search} onChange={v => { setSearch(v); setPage(1); }} placeholder="Marque, immatriculation, VIN…" />
      </div>

      <DataTable
        columns={columns}
        data={data?.data ?? []}
        loading={isLoading}
        onRowClick={row => navigate(`/vehicles/${row.id}`)}
        emptyMessage="Aucun véhicule trouvé"
      />

      <Pagination page={page} totalPages={data?.meta.totalPages ?? 1} onChange={setPage} />

      <Modal
        open={showModal}
        onClose={() => { setShowModal(false); reset(); }}
        title="Nouveau véhicule"
        size="lg"
        footer={
          <>
            <button className="btn-secondary" onClick={() => { setShowModal(false); reset(); }}>Annuler</button>
            <button className="btn-primary" onClick={handleSubmit(onSubmit)} disabled={createMutation.isPending}>
              {createMutation.isPending ? 'Enregistrement…' : 'Enregistrer'}
            </button>
          </>
        }
      >
        <div className="grid grid-cols-2 gap-4">
          <div className="col-span-2">
            <label className="block text-sm font-medium text-gray-700 mb-1">Client *</label>
            <select className="input" {...register('customerId', { required: true })}>
              <option value="">Sélectionner un client…</option>
              {customers?.data.map(c => (
                <option key={c.id} value={c.id}>{c.firstName} {c.lastName} — {c.email}</option>
              ))}
            </select>
            {errors.customerId && <p className="text-xs text-red-500 mt-1">Requis</p>}
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Marque *</label>
            <input className="input" placeholder="Renault" {...register('brand', { required: true })} />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Modèle *</label>
            <input className="input" placeholder="Clio" {...register('model', { required: true })} />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Année *</label>
            <input type="number" className="input" placeholder="2020" {...register('year', { required: true, min: 1900 })} />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Carburant</label>
            <select className="input" {...register('fuelType')}>
              {FUEL_TYPES.map(f => <option key={f} value={f}>{f}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">VIN * (17 car.)</label>
            <input className="input font-mono text-sm" placeholder="WBA3A5C50CF256456" {...register('vin', { required: true, minLength: 17, maxLength: 17 })} />
            {errors.vin && <p className="text-xs text-red-500 mt-1">17 caractères requis</p>}
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Immatriculation *</label>
            <input className="input uppercase" placeholder="AB-123-CD" {...register('licensePlate', { required: true })} />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Kilométrage</label>
            <input type="number" className="input" placeholder="0" {...register('mileage')} />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Couleur</label>
            <input className="input" placeholder="Noir" {...register('color')} />
          </div>
        </div>
        {createMutation.isError && (
          <p className="text-sm text-red-600 mt-3">Erreur lors de la création. VIN ou immatriculation déjà enregistré ?</p>
        )}
      </Modal>
    </div>
  );
}
