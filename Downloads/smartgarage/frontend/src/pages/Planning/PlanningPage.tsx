import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { DataTable, Modal, StatusBadge, Pagination } from '@/components/ui';
import { useAppointments, useCreateAppointment, useCustomers, useVehicles, useUpdateAppointmentStatus } from '@/hooks';
import type { Appointment, AppointmentStatus } from '@/types';
import type { Column } from '@/components/ui';

const STATUS_FILTERS: { label: string; value: AppointmentStatus | '' }[] = [
  { label: 'Tous', value: '' },
  { label: 'Planifiés', value: 'SCHEDULED' },
  { label: 'En cours', value: 'IN_PROGRESS' },
  { label: 'Terminés', value: 'COMPLETED' },
  { label: 'Annulés', value: 'CANCELLED' },
];

export function PlanningPage() {
  const navigate = useNavigate();
  const [status, setStatus] = useState<AppointmentStatus | ''>('');
  const [page, setPage] = useState(1);
  const [showModal, setShowModal] = useState(false);

  const { data, isLoading } = useAppointments({ status: status || undefined, page, limit: 20 });
  const { data: customers } = useCustomers({ limit: 100 });
  const [selectedCustomerId, setSelectedCustomerId] = useState('');
  const { data: vehicles } = useVehicles({ customerId: selectedCustomerId || undefined });
  const createMutation = useCreateAppointment();
  const updateStatus = useUpdateAppointmentStatus();

  const { register, handleSubmit, reset, watch } = useForm<any>();

  const watchedCustomer = watch('customerId');

  const columns: Column<Appointment>[] = [
    { key: 'title',       header: 'Titre' },
    { key: 'status',      header: 'Statut',      render: r => <StatusBadge status={r.status} /> },
    { key: 'scheduledAt', header: 'Planifié le',  render: r => new Date(r.scheduledAt).toLocaleString('fr-FR') },
    { key: 'estimatedDuration', header: 'Durée', render: r => `${r.estimatedDuration} min` },
    {
      key: 'id', header: 'Action',
      render: r => r.status === 'SCHEDULED' ? (
        <button
          className="badge-warning cursor-pointer hover:opacity-80"
          onClick={e => { e.stopPropagation(); updateStatus.mutate({ id: r.id, status: 'IN_PROGRESS' }); }}
        >
          Démarrer
        </button>
      ) : r.status === 'IN_PROGRESS' ? (
        <button
          className="badge-success cursor-pointer hover:opacity-80"
          onClick={e => { e.stopPropagation(); updateStatus.mutate({ id: r.id, status: 'COMPLETED' }); }}
        >
          Terminer
        </button>
      ) : null,
    },
  ];

  const onSubmit = async (values: any) => {
    await createMutation.mutateAsync({
      ...values,
      estimatedDuration: parseInt(values.estimatedDuration || '60'),
    });
    reset();
    setShowModal(false);
  };

  return (
    <div className="p-8">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-semibold text-gray-900">Planning</h1>
          <p className="text-sm text-gray-500 mt-1">{data?.meta.total ?? 0} rendez-vous</p>
        </div>
        <button className="btn-primary" onClick={() => setShowModal(true)}>+ Nouveau RDV</button>
      </div>

      {/* Status filter tabs */}
      <div className="flex gap-2 mb-6">
        {STATUS_FILTERS.map(f => (
          <button
            key={f.value}
            onClick={() => { setStatus(f.value as AppointmentStatus | ''); setPage(1); }}
            className={`px-4 py-1.5 rounded-full text-sm font-medium transition-colors ${
              status === f.value
                ? 'bg-primary-600 text-white'
                : 'bg-white border border-gray-200 text-gray-600 hover:bg-gray-50'
            }`}
          >
            {f.label}
          </button>
        ))}
      </div>

      <DataTable
        columns={columns}
        data={data?.data ?? []}
        loading={isLoading}
        onRowClick={row => navigate(`/planning/${row.id}`)}
        emptyMessage="Aucun rendez-vous"
      />

      <Pagination page={page} totalPages={data?.meta.totalPages ?? 1} onChange={setPage} />

      <Modal
        open={showModal}
        onClose={() => { setShowModal(false); reset(); setSelectedCustomerId(''); }}
        title="Nouveau rendez-vous"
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
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Titre *</label>
            <input className="input" placeholder="Vidange + filtres" {...register('title', { required: true })} />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Client *</label>
              <select
                className="input"
                {...register('customerId', { required: true })}
                onChange={e => setSelectedCustomerId(e.target.value)}
              >
                <option value="">Sélectionner…</option>
                {customers?.data.map(c => (
                  <option key={c.id} value={c.id}>{c.firstName} {c.lastName}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Véhicule *</label>
              <select className="input" {...register('vehicleId', { required: true })} disabled={!watchedCustomer}>
                <option value="">Sélectionner…</option>
                {vehicles?.data.map(v => (
                  <option key={v.id} value={v.id}>{v.brand} {v.model} — {v.licensePlate}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Date et heure *</label>
              <input type="datetime-local" className="input" {...register('scheduledAt', { required: true })} />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Durée estimée (min)</label>
              <input type="number" className="input" defaultValue={60} {...register('estimatedDuration')} />
            </div>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
            <textarea className="input min-h-[80px] resize-none" {...register('description')} />
          </div>
        </div>
        {createMutation.isError && (
          <p className="text-sm text-red-600 mt-3">Erreur lors de la création du rendez-vous.</p>
        )}
      </Modal>
    </div>
  );
}
