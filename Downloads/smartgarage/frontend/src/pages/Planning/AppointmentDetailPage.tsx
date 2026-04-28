import { useParams, useNavigate } from 'react-router-dom';
import { useAppointment, useUpdateAppointmentStatus, useCancelAppointment } from '@/hooks';
import { StatusBadge } from '@/components/ui';
import { planningService } from '@/services/planningService';
import { useQueryClient } from '@tanstack/react-query';

export function AppointmentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const { data: appt, isLoading } = useAppointment(id!);
  const updateStatus = useUpdateAppointmentStatus();
  const cancelMutation = useCancelAppointment();

  const handleTaskToggle = async (taskId: string, currentStatus: string) => {
    const nextStatus = currentStatus === 'DONE' ? 'PENDING' : 'DONE';
    await planningService.updateTask(id!, taskId, { status: nextStatus });
    qc.invalidateQueries({ queryKey: ['appointments', id] });
  };

  const handleCancel = async () => {
    if (!confirm('Annuler ce rendez-vous ?')) return;
    await cancelMutation.mutateAsync(id!);
    navigate('/planning');
  };

  if (isLoading) return <div className="p-8 text-gray-400">Chargement…</div>;
  if (!appt) return <div className="p-8 text-gray-400">Rendez-vous introuvable</div>;

  const completedTasks = appt.tasks.filter(t => t.status === 'DONE').length;

  return (
    <div className="p-8 max-w-3xl">
      <button onClick={() => navigate(-1)} className="text-sm text-gray-500 hover:text-gray-700 mb-6 flex items-center gap-1">
        ← Retour au planning
      </button>

      {/* Header card */}
      <div className="card p-6 mb-6">
        <div className="flex items-start justify-between">
          <div>
            <div className="flex items-center gap-3 mb-2">
              <h1 className="text-xl font-semibold text-gray-900">{appt.title}</h1>
              <StatusBadge status={appt.status} />
            </div>
            {appt.description && <p className="text-sm text-gray-500">{appt.description}</p>}
          </div>

          <div className="flex gap-2">
            {appt.status === 'SCHEDULED' && (
              <button className="btn-secondary text-amber-700 border-amber-200"
                onClick={() => updateStatus.mutate({ id: id!, status: 'IN_PROGRESS' })}>
                Démarrer
              </button>
            )}
            {appt.status === 'IN_PROGRESS' && (
              <button className="btn-primary bg-green-600 hover:bg-green-700"
                onClick={() => updateStatus.mutate({ id: id!, status: 'COMPLETED' })}>
                Terminer
              </button>
            )}
            {['SCHEDULED', 'IN_PROGRESS'].includes(appt.status) && (
              <button className="btn-danger" onClick={handleCancel}>Annuler</button>
            )}
          </div>
        </div>

        <div className="grid grid-cols-3 gap-6 mt-6 pt-6 border-t border-gray-100 text-sm">
          <div>
            <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Planifié le</p>
            <p className="font-medium">{new Date(appt.scheduledAt).toLocaleString('fr-FR')}</p>
          </div>
          <div>
            <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Durée estimée</p>
            <p className="font-medium">{appt.estimatedDuration} min</p>
          </div>
          <div>
            <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Progression</p>
            <p className="font-medium">{completedTasks} / {appt.tasks.length} tâches</p>
          </div>
        </div>

        {/* Progress bar */}
        {appt.tasks.length > 0 && (
          <div className="mt-4">
            <div className="h-1.5 bg-gray-100 rounded-full overflow-hidden">
              <div
                className="h-full bg-primary-500 rounded-full transition-all"
                style={{ width: `${(completedTasks / appt.tasks.length) * 100}%` }}
              />
            </div>
          </div>
        )}
      </div>

      {/* Tasks */}
      {appt.tasks.length > 0 && (
        <div className="card p-6">
          <h2 className="font-medium text-gray-900 mb-4">Tâches</h2>
          <div className="space-y-2">
            {appt.tasks.map(task => (
              <div
                key={task.id}
                className="flex items-center gap-3 p-3 rounded-lg hover:bg-gray-50 cursor-pointer transition-colors"
                onClick={() => handleTaskToggle(task.id, task.status)}
              >
                <div className={`w-5 h-5 rounded border-2 flex items-center justify-center flex-shrink-0 transition-colors ${
                  task.status === 'DONE' ? 'bg-primary-600 border-primary-600' : 'border-gray-300'
                }`}>
                  {task.status === 'DONE' && <span className="text-white text-xs">✓</span>}
                </div>
                <span className={`text-sm flex-1 ${task.status === 'DONE' ? 'line-through text-gray-400' : 'text-gray-700'}`}>
                  {task.title}
                </span>
                {task.estimatedCost && (
                  <span className="text-xs text-gray-400">
                    {Number(task.estimatedCost).toLocaleString('fr-FR', { style: 'currency', currency: 'EUR' })}
                  </span>
                )}
                <StatusBadge status={task.status} />
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
