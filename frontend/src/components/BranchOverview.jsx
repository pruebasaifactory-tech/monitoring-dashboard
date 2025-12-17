import React, { useMemo } from 'react';

function BranchOverview({ branches = [], loading, audits = [] }) {
  const orderedAudits = useMemo(() => [...audits].sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp)), [audits]);

  const cards = useMemo(
    () =>
      branches.map((branch) => {
        const latestEvent = orderedAudits.find(
          (audit) =>
            audit.entidad_id === branch.sucursalId ||
            audit?.datos_nuevos?.sucursal_id === branch.sucursalId ||
            audit?.datos_anteriores?.sucursal_id === branch.sucursalId,
        );
        return {
          ...branch,
          latestAction: latestEvent
            ? `${latestEvent.accion} · ${new Date(latestEvent.timestamp).toLocaleTimeString()}`
            : 'Sin actividad reciente',
          activityLevel: branch.total > 10 ? 'alto' : branch.total > 5 ? 'medio' : 'bajo',
        };
      }),
    [branches, orderedAudits],
  );

  return (
    <section className="panel branch-overview">
      <header className="panel-header">
        <div>
          <p className="panel-eyebrow">Sucursales</p>
          <h2>Actividad por sucursal</h2>
        </div>
        <small>{loading ? 'Calculando métricas...' : `${branches.length} sucursales monitoreadas`}</small>
      </header>

      {cards.length === 0 ? (
        <p className="muted">No hay datos de sucursales disponibles.</p>
      ) : (
        <div className="branch-grid">
          {cards.map((branch) => (
            <BranchCard key={branch.sucursalId} branch={branch} />
          ))}
        </div>
      )}
    </section>
  );
}

function BranchCard({ branch }) {
  const estados = branch.estados || { pendiente: 0, activo: 0, atendido: 0, cancelado: 0 };
  const breakdown = Object.entries(estados);
  const busiestStatus = breakdown.reduce((acc, [estado, value]) => (value > acc.value ? { estado, value } : acc), { estado: 'pendiente', value: 0 });

  return (
    <article className="branch-card">
      <header>
        <div>
          <p className="panel-eyebrow">Sucursal</p>
          <h3>#{branch.sucursalId}</h3>
        </div>
        <ActivityBadge level={branch.activityLevel} />
      </header>
      <p className="muted">{branch.latestAction}</p>
      <div className="branch-metrics">
        <div>
          <small>Total tickets</small>
          <strong>{branch.total}</strong>
        </div>
        <div>
          <small>Mayor carga</small>
          <strong>{busiestStatus.estado}</strong>
        </div>
      </div>
      <StatusBreakdown estados={estados} />
    </article>
  );
}

function StatusBreakdown({ estados }) {
  const total = Object.values(estados).reduce((acc, value) => acc + value, 0) || 1;
  return (
    <ul className="status-breakdown">
      {Object.entries(estados).map(([estado, value]) => (
        <li key={estado}>
          <span>{estado}</span>
          <progress max="100" value={(value / total) * 100} />
          <span>{value}</span>
        </li>
      ))}
    </ul>
  );
}

function ActivityBadge({ level }) {
  const config = {
    alto: { label: 'Alta', color: '#dc2626' },
    medio: { label: 'Media', color: '#f59e0b' },
    bajo: { label: 'Baja', color: '#16a34a' },
  }[level] || { label: 'Sin datos', color: '#94a3b8' };

  return (
    <span className="activity-badge" style={{ borderColor: config.color, color: config.color }}>
      {config.label}
    </span>
  );
}

export default BranchOverview;
