import React, { useCallback, useEffect, useMemo, useState } from 'react';
import TicketQueue from '../components/TicketQueue.jsx';
import NotificationStatus from '../components/NotificationStatus.jsx';
import BranchOverview from '../components/BranchOverview.jsx';
import api, { batchFetchNotifications } from '../services/api.js';

const REFRESH_INTERVAL_MS = 8000;

function DashboardPage() {
  const {
    loading,
    error,
    tickets,
    notifications,
    auditLogs,
    branchStats,
    notificationSummary,
    failedNotifications,
    systemMetrics,
    lastUpdated,
    refresh,
  } = useDashboardData(REFRESH_INTERVAL_MS);

  return (
    <div className="dashboard-grid">
      <section className="panel">
        <header className="panel-header">
          <div>
            <p className="panel-eyebrow">Estado general</p>
            <h2>Resumen operativo</h2>
          </div>
          <div className="panel-meta">
            <span>Actualizado {lastUpdated ? new Date(lastUpdated).toLocaleTimeString() : 'n/a'}</span>
            <button type="button" onClick={refresh} className="ghost-button">
              Actualizar
            </button>
          </div>
        </header>
        {error && (
          <div className="alert alert-danger">
            <strong>Falló la sincronización:</strong> {error}
          </div>
        )}
        <div className="summary-cards">
          {systemMetrics.map((metric) => (
            <article key={metric.label} className="summary-card">
              <p>{metric.label}</p>
              <strong>{metric.value}</strong>
              {metric.helper && <small>{metric.helper}</small>}
            </article>
          ))}
        </div>
      </section>

      <TicketQueue
        tickets={tickets}
        loading={loading}
        lastUpdated={lastUpdated}
        onRefresh={refresh}
      />

      <div className="split-panels">
        <NotificationStatus
          summary={notificationSummary}
          failedNotifications={failedNotifications}
          loading={loading}
        />
        <BranchOverview branches={branchStats} loading={loading} audits={auditLogs} />
      </div>
    </div>
  );
}

function useDashboardData(refreshInterval) {
  const [state, setState] = useState({
    loading: true,
    error: null,
    tickets: [],
    notifications: [],
    auditLogs: [],
    health: null,
    lastUpdated: null,
  });

  const fetchData = useCallback(async () => {
    setState((prev) => ({ ...prev, loading: true, error: null }));
    try {
      const [ticketsResponse, auditResponse, healthResponse] = await Promise.all([
        api.getTickets({ limit: 60, offset: 0 }),
        api.getAuditLogs({ limit: 25, offset: 0 }),
        api.getHealthStatus(),
      ]);

      const tickets = ticketsResponse.items || [];
      const notificationBatches = await batchFetchNotifications(tickets.map((ticket) => ticket.id));
      const notifications = notificationBatches.flatMap((batch) => batch.items.map((item) => ({ ...item, ticketId: batch.ticketId })));

      setState({
        loading: false,
        error: null,
        tickets,
        notifications,
        auditLogs: auditResponse.items || [],
        health: healthResponse,
        lastUpdated: Date.now(),
      });
    } catch (err) {
      setState((prev) => ({ ...prev, loading: false, error: err.message }));
    }
  }, []);

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, refreshInterval);
    return () => clearInterval(interval);
  }, [fetchData, refreshInterval]);

  const derived = useMemo(() => {
    const branchMap = new Map();
    const queueByStatus = { pendiente: 0, activo: 0, atendido: 0, cancelado: 0 };

    state.tickets.forEach((ticket) => {
      queueByStatus[ticket.estado] = (queueByStatus[ticket.estado] || 0) + 1;
      const entry = branchMap.get(ticket.sucursal_id) || {
        sucursalId: ticket.sucursal_id,
        total: 0,
        estados: { pendiente: 0, activo: 0, atendido: 0, cancelado: 0 },
      };
      entry.total += 1;
      entry.estados[ticket.estado] += 1;
      branchMap.set(ticket.sucursal_id, entry);
    });

    const notificationCounters = state.notifications.reduce(
      (acc, notification) => {
        acc[notification.estado] = (acc[notification.estado] || 0) + 1;
        return acc;
      },
      { pendiente: 0, enviada: 0, entregada: 0, fallida: 0 },
    );

    const failedNotifications = state.notifications
      .filter((notification) => notification.estado === 'fallida')
      .sort((a, b) => (b.fecha_envio || 0) - (a.fecha_envio || 0))
      .slice(0, 5);

    const branchStats = Array.from(branchMap.values()).sort((a, b) => b.total - a.total);

    const notificationCount = state.notifications.length;
    const totalNotifications = notificationCount || 1;
    const avgAttempts = (state.notifications.reduce((acc, notification) => acc + (notification.intentos || 0), 0) / totalNotifications).toFixed(1);
    const failureRate = notificationCount ? ((notificationCounters.fallida || 0) / totalNotifications) * 100 : 0;

    const systemMetrics = [
      {
        label: 'Tickets pendientes',
        value: queueByStatus.pendiente,
        helper: 'En cola por sucursal',
      },
      {
        label: 'Tickets activos',
        value: queueByStatus.activo,
        helper: 'Atendidos durante la última hora',
      },
      {
        label: 'Tickets atendidos',
        value: queueByStatus.atendido,
        helper: 'Marcados como completados',
      },
      {
        label: 'Alertas críticas',
        value: notificationCounters.fallida,
        helper: 'Notificaciones fallidas detectadas',
      },
      {
        label: 'Intentos promedio',
        value: avgAttempts,
        helper: 'RN-03 (máximo 3 intentos)',
      },
      {
        label: 'Tasa de fallo',
        value: `${failureRate.toFixed(1)}%`,
        helper: 'Sobre total de notificaciones',
      },
      {
        label: 'Salud API',
        value: state.health?.status ? (state.health.status === 'ok' ? 'Operativa' : 'Degradada') : 'Sin datos',
        helper: state.health?.status ? `Estado ${state.health.status}` : 'Health check pendiente',
      },
    ];

    return {
      branchStats,
      notificationSummary: {
        counters: notificationCounters,
        queueByStatus,
        lastAudit: state.auditLogs[0] || null,
      },
      failedNotifications,
      systemMetrics,
    };
  }, [state.tickets, state.notifications, state.auditLogs]);

  return {
    ...state,
    ...derived,
    refresh: fetchData,
  };
}

export default DashboardPage;
