import React, { useMemo } from 'react';

const STATUS_ORDER = ['pendiente', 'enviada', 'entregada', 'fallida'];

function NotificationStatus({ summary, failedNotifications = [], loading }) {
  const data = summary || { counters: {}, queueByStatus: {}, lastAudit: null };
  const total = useMemo(() => STATUS_ORDER.reduce((acc, key) => acc + (data.counters[key] || 0), 0), [data.counters]);

  const cards = useMemo(() => STATUS_ORDER.map((status) => ({
    status,
    count: data.counters[status] || 0,
    percentage: total ? Math.round(((data.counters[status] || 0) / total) * 100) : 0,
  })), [data.counters, total]);

  const lastAuditMessage = data.lastAudit
    ? `${new Date(data.lastAudit.timestamp).toLocaleTimeString()} · ${data.lastAudit.accion}`
    : 'Sin auditorías recientes';

  return (
    <section className="panel notification-status">
      <header className="panel-header">
        <div>
          <p className="panel-eyebrow">Notificaciones</p>
          <h2>Estado de entrega</h2>
        </div>
        <small>{lastAuditMessage}</small>
      </header>

      <div className="notification-grid">
        {cards.map((card) => (
          <NotificationCard key={card.status} {...card} />
        ))}
      </div>

      <div className="notification-footer">
        <div>
          <p className="panel-eyebrow">Fallidas recientes</p>
          <FailedList items={failedNotifications} loading={loading} />
        </div>
      </div>
    </section>
  );
}

function NotificationCard({ status, count, percentage }) {
  const palette = getPalette(status);
  return (
    <article className="notification-card" style={{ borderColor: palette.border }}>
      <header>
        <span style={{ color: palette.text }}>{palette.label}</span>
        <strong>{count}</strong>
      </header>
      <ProgressBar value={percentage} color={palette.fill} />
      <small>{percentage}% del total</small>
    </article>
  );
}

function ProgressBar({ value, color }) {
  return (
    <div className="progress-bar">
      <div className="track" />
      <div className="fill" style={{ width: `${value}%`, background: color }} />
    </div>
  );
}

function FailedList({ items, loading }) {
  if (loading) {
    return <p className="muted">Sincronizando métricas...</p>;
  }

  if (!items.length) {
    return <p className="muted">No se registran fallos en las últimas ejecuciones.</p>;
  }

  return (
    <ul className="failed-list">
      {items.map((item) => (
        <li key={item.id}>
          <div>
            <strong>Ticket #{item.ticketId}</strong>
            <p>{(item.mensaje || 'Mensaje no disponible').slice(0, 60)}...</p>
          </div>
          <small>{new Date(item.fecha_envio || Date.now()).toLocaleTimeString()}</small>
        </li>
      ))}
    </ul>
  );
}

function getPalette(status) {
  switch (status) {
    case 'pendiente':
      return { label: 'Pendientes', border: 'rgba(245, 158, 11, 0.4)', fill: '#f59e0b', text: '#92400e' };
    case 'enviada':
      return { label: 'Enviadas', border: 'rgba(37, 99, 235, 0.4)', fill: '#2563eb', text: '#1d4ed8' };
    case 'entregada':
      return { label: 'Entregadas', border: 'rgba(22, 163, 74, 0.4)', fill: '#16a34a', text: '#166534' };
    case 'fallida':
      return { label: 'Fallidas', border: 'rgba(220, 38, 38, 0.4)', fill: '#dc2626', text: '#991b1b' };
    default:
      return { label: status, border: 'rgba(15, 23, 42, 0.2)', fill: '#0f172a', text: '#0f172a' };
  }
}

export default NotificationStatus;
