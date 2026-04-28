import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { DataTable, Modal, SearchInput, Pagination } from '@/components/ui';
import { useCustomers, useCreateCustomer } from '@/hooks';
import type { Customer } from '@/types';
import type { Column } from '@/components/ui';

const columns: Column<Customer>[] = [
  { key: 'lastName',  header: 'Nom', render: r => `${r.firstName} ${r.lastName}` },
  { key: 'email',     header: 'Email' },
  { key: 'phone',     header: 'Téléphone', render: r => r.phone ?? '—' },
  { key: 'city',      header: 'Ville',     render: r => r.city ?? '—' },
  { key: 'createdAt', header: 'Créé le',   render: r => new Date(r.createdAt).toLocaleDateString('fr-FR') },
];

export function CustomersPage() {
  const navigate = useNavigate();
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [showModal, setShowModal] = useState(false);

  const { data, isLoading } = useCustomers({ search, page, limit: 20 });
  const createMutation = useCreateCustomer();

  const { register, handleSubmit, reset, formState: { errors } } = useForm<Omit<Customer, 'id' | 'createdAt' | 'updatedAt'>>();

  const onSubmit = async (values: any) => {
    await createMutation.mutateAsync(values);
    reset();
    setShowModal(false);
  };

  return (
    <div className="p-8">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-semibold text-gray-900">Clients</h1>
          <p className="text-sm text-gray-500 mt-1">{data?.meta.total ?? 0} clients enregistrés</p>
        </div>
        <button className="btn-primary" onClick={() => setShowModal(true)}>+ Nouveau client</button>
      </div>

      <div className="mb-4">
        <SearchInput value={search} onChange={v => { setSearch(v); setPage(1); }} placeholder="Rechercher un client…" />
      </div>

      <DataTable
        columns={columns}
        data={data?.data ?? []}
        loading={isLoading}
        onRowClick={row => navigate(`/customers/${row.id}`)}
        emptyMessage="Aucun client trouvé"
      />

      <Pagination
        page={page}
        totalPages={data?.meta.totalPages ?? 1}
        onChange={setPage}
      />

      <Modal
        open={showModal}
        onClose={() => { setShowModal(false); reset(); }}
        title="Nouveau client"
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
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Prénom *</label>
            <input className="input" {...register('firstName', { required: true })} />
            {errors.firstName && <p className="text-xs text-red-500 mt-1">Requis</p>}
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Nom *</label>
            <input className="input" {...register('lastName', { required: true })} />
            {errors.lastName && <p className="text-xs text-red-500 mt-1">Requis</p>}
          </div>
          <div className="col-span-2">
            <label className="block text-sm font-medium text-gray-700 mb-1">Email *</label>
            <input type="email" className="input" {...register('email', { required: true })} />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Téléphone</label>
            <input className="input" {...register('phone')} />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Ville</label>
            <input className="input" {...register('city')} />
          </div>
          <div className="col-span-2">
            <label className="block text-sm font-medium text-gray-700 mb-1">Adresse</label>
            <input className="input" {...register('address')} />
          </div>
        </div>
        {createMutation.isError && (
          <p className="text-sm text-red-600 mt-3">Erreur lors de la création du client.</p>
        )}
      </Modal>
    </div>
  );
}
