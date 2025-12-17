import axios from 'axios';

const DEFAULT_TIMEOUT = 12000;

function resolveApiBaseUrl() {
  if (typeof window !== 'undefined' && window.__APP_CONFIG__?.apiBaseUrl) {
    return window.__APP_CONFIG__.apiBaseUrl;
  }
  const envUrl = import.meta?.env?.VITE_API_URL;
  return (envUrl || 'http://localhost:8000').replace(/\/$/, '');
}

export const API_BASE_URL = resolveApiBaseUrl();

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: DEFAULT_TIMEOUT,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use((config) => {
  const updated = { ...config };
  updated.headers = {
    ...updated.headers,
    'X-Dashboard-Client': 'react-monitor',
  };
  return updated;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const message = error?.response?.data?.detail || error.message || 'Error de red no controlado';
    return Promise.reject(new Error(message));
  },
);

function unwrap(promise) {
  return promise.then((response) => response.data);
}

export function getTickets({ limit = 50, offset = 0 } = {}) {
  return unwrap(apiClient.get('/api/tickets', { params: { limit, offset } }));
}

export function getTicketDetails(ticketId) {
  return unwrap(apiClient.get(`/api/tickets/${ticketId}/cliente`));
}

export function getNotificationsByTicket(ticketId) {
  return unwrap(apiClient.get(`/api/notificaciones/ticket/${ticketId}`));
}

export function getAuditLogs({ limit = 40, offset = 0 } = {}) {
  return unwrap(apiClient.get('/api/auditoria', { params: { limit, offset } }));
}

export function getHealthStatus() {
  return unwrap(apiClient.get('/api/tickets/health/ping'));
}

export async function batchFetchNotifications(ticketIds = []) {
  const promises = ticketIds.map((ticketId) =>
    getNotificationsByTicket(ticketId)
      .then((data) => ({ ticketId, items: data.items || [] }))
      .catch(() => ({ ticketId, items: [] })),
  );
  return Promise.all(promises);
}

export function getDashboardSnapshot() {
  return Promise.all([getTickets({ limit: 60 }), getAuditLogs({ limit: 25 }), getHealthStatus()])
    .then(([tickets, audit, health]) => ({ tickets, audit, health }))
    .catch((error) => {
      console.error('Error construyendo el snapshot del dashboard', error);
      throw error;
    });
}

export function normalizeTicketCollection(response) {
  if (!response?.items) {
    return { items: [], meta: response?.meta || { total: 0, limit: 0, offset: 0 } };
  }
  return {
    items: response.items,
    meta: response.meta || { total: response.items.length, limit: response.items.length, offset: 0 },
  };
}

export function groupTicketsByBranch(tickets = []) {
  return tickets.reduce((acc, ticket) => {
    const key = ticket.sucursal_id || 'sin_sucursal';
    if (!acc[key]) {
      acc[key] = [];
    }
    acc[key].push(ticket);
    return acc;
  }, {});
}

export function getQueueSnapshot(params = {}) {
  return getTickets(params).then((response) => {
    const normalized = normalizeTicketCollection(response);
    return {
      total: normalized.meta.total,
      branches: groupTicketsByBranch(normalized.items),
    };
  });
}

const api = {
  getTickets,
  getTicketDetails,
  getNotificationsByTicket,
  batchFetchNotifications,
  getAuditLogs,
  getHealthStatus,
  getDashboardSnapshot,
  normalizeTicketCollection,
  groupTicketsByBranch,
  getQueueSnapshot,
};

export default api;
