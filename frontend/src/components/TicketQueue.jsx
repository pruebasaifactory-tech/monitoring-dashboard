import React, { useMemo, useState } from 'react';

const STATUS_FILTERS = [
  { label: 'Todos', value: 'todos' },
  { label: 'Pendientes', value: 'pendiente' },
  { label: 'Activos', value: 'activo' },
  { label: 'Atendidos', value: 'atendido' },
  { label: 'Cancelados', value: 'cancelado' },
];

const STATUS_STYLES = {
  pendiente: { label: 'Pendiente', color: '#f59e0b' },
  activo: { label: 'Activo', color: '#2563eb' },
  atendido: { label: 'Atendido', color: '#16a34a' },
  cancelado: { label: 'Cancelado', color: '#dc2626' },
};

function TicketQueue({ tickets = [], loading, lastUpdated, onRefresh }) {
  const [statusFilter, setStatusFilter] = useState('todos');
  const [query, setQuery] = useState('');

  const filteredTickets = useMemo(() => {
    return tickets
      .filter((ticket) => (statusFilter === 'todos' ? true : ticket.estado === statusFilter))
      .filter((ticket) => (ticket.numero_ticket || `${ticket.id}`).toLowerCase().includes(query.toLowerCase()))
      .sort((a, b) => new Date(b.fecha_creacion) - new Date(a.fecha_creacion));
  }, [tickets, statusFilter, query]);

  const groupedByStatus = useMemo(() => {
    return tickets.reduce(
      (acc, ticket) => ({
        ...acc,
        [ticket.estado]: (acc[ticket.estado] || 0) + 1,
      }),
      { pendiente: 0, activo: 0, atendido: 0, cancelado: 0 },
    );
  }, [tickets]);

  return (
    <section className="panel ticket-queue">
      <header className="panel-header">
        <div>
          <p className="panel-eyebrow">Flujo de tickets</p>
          <h2>Cola en tiempo real</h2>
        </div>
        <div className="panel-meta">
          <small>Última actualización: {lastUpdated ? new Date(lastUpdated).toLocaleTimeString() : 'n/a'}</small>
          <button type="button" onClick={onRefresh} className="ghost-button" disabled={loading}>
            {loading ? 'Sincronizando...' : 'Actualizar'}
          </button>
        </div>
      </header>

      <div className="filters">
        <div className="filter-tabs">
          {STATUS_FILTERS.map((filter) => (
            <button
              key={filter.value}
              type="button"
              className={filter.value === statusFilter ? 'active' : ''}
              onClick={() => setStatusFilter(filter.value)}
            >
              {filter.label}
              <span>{filter.value === 'todos' ? tickets.length : groupedByStatus[filter.value]}</span>
            </button>
          ))}
        </div>
        <input
          type="search"
          placeholder="Buscar por número de ticket"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
      </div>

      <QueueInsights groupedByStatus={groupedByStatus} />

      <div className="ticket-list" aria-live="polite" aria-busy={loading}>
        {filteredTickets.length === 0 && !loading && (
          <p className="empty-state">No hay tickets que coincidan con el filtro seleccionado.</p>
        )}
        {filteredTickets.slice(0, 20).map((ticket) => (
          <TicketRow key={ticket.id} ticket={ticket} />
        ))}
      </div>
    </section>
  );
}

function QueueInsights({ groupedByStatus }) {
  const items = [
    { label: 'Pendientes', value: groupedByStatus.pendiente, description: 'En espera de notificación' },
    { label: 'Activos', value: groupedByStatus.activo, description: 'Cliente en sucursal' },
    { label: 'Atendidos', value: groupedByStatus.atendido, description: 'Procesos completados' },
    { label: 'Cancelados', value: groupedByStatus.cancelado, description: 'Sesiones cerradas' },
  ];

  return (
    <div className="insights">
      {items.map((item) => (
        <article key={item.label}>
          <p>{item.label}</p>
          <strong>{item.value}</strong>
          <small>{item.description}</small>
        </article>
      ))}
    </div>
  );
}

function TicketRow({ ticket }) {
  const status = STATUS_STYLES[ticket.estado] || { label: ticket.estado, color: '#475569' };
  return (
    <article className="ticket-row">
      <div>
        <p className="ticket-title">Ticket #{ticket.numero_ticket || ticket.id}</p>
        <small>
          Servicio #{ticket.servicio_id} • Sucursal #{ticket.sucursal_id}
        </small>
      </div>
      <div className="ticket-meta">
        <StatusBadge color={status.color} label={status.label} />
        <span>{new Date(ticket.fecha_creacion).toLocaleTimeString()}</span>
      </div>
    </article>
  );
}

function StatusBadge({ color, label }) {
  return (
    <span className="status-pill" style={{ '--badge-color': color }}>
      <i />
      {label}
    </span>
  );
}

export default TicketQueue;
