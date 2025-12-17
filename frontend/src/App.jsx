import React, { useEffect, useMemo, useState } from 'react';
import { BrowserRouter as Router, Routes, Route, Link, Navigate, useLocation } from 'react-router-dom';
import DashboardPage from './pages/Dashboard.jsx';

const NAV_LINKS = [
  { label: 'Dashboard', to: '/' },
  { label: 'Auditoría', to: '/auditoria' },
  { label: 'Configuración', to: '/configuracion' },
];

const GLOBAL_STYLES = `
:root { --bg:#f5f7fb; --bg-dark:#0f172a; --surface:#ffffff; --surface-dark:#111827; --text:#0f172a; --text-light:#f8fafc; --muted:#64748b; --border:rgba(15,23,42,.08); --shadow:0 18px 45px rgba(15,23,42,.12); --primary:#2563eb; --primary-soft:rgba(37,99,235,.12); --warning:#f59e0b; --danger:#dc2626; --success:#16a34a; font-family:'Inter',system-ui,sans-serif; }
body { margin:0; background:var(--bg); color:var(--text); font-family:'Inter',system-ui,sans-serif; }
.app-layout { min-height:100vh; padding:2rem clamp(1rem,3vw,3rem); display:flex; flex-direction:column; gap:1.5rem; }
.app-header { display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:1rem; }
.app-header h1 { margin:0; font-size:clamp(1.5rem,2.5vw,2.2rem); }
.app-header p { margin:0; color:var(--muted); }
.app-nav { display:flex; gap:1rem; flex-wrap:wrap; }
.app-nav a { padding:.6rem 1.2rem; border-radius:999px; border:1px solid transparent; background:var(--surface); color:var(--text); text-decoration:none; font-weight:500; transition:all .2s ease; box-shadow:0 6px 20px rgba(15,23,42,.08); }
.app-nav a.active { border-color:var(--primary); color:var(--primary); box-shadow:0 8px 30px rgba(37,99,235,.25); }
.status-badge { display:inline-flex; align-items:center; gap:.5rem; padding:.4rem .9rem; border-radius:999px; font-weight:600; box-shadow:inset 0 0 0 1px var(--border); }
.status-badge .dot { width:.55rem; height:.55rem; border-radius:50%; background:var(--warning); }
.status-badge.ok .dot { background:var(--success); box-shadow:0 0 0 4px rgba(22,163,74,.15); }
.status-badge.ko .dot { background:var(--danger); box-shadow:0 0 0 4px rgba(220,38,38,.12); }
.app-content { flex:1; }
.app-footer { text-align:center; color:var(--muted); font-size:.85rem; }
.panel { background:var(--surface); border-radius:1.5rem; padding:2rem; box-shadow:var(--shadow); border:1px solid var(--border); }
.panel-header { display:flex; justify-content:space-between; gap:1rem; flex-wrap:wrap; align-items:center; margin-bottom:1.5rem; }
.panel-eyebrow { text-transform:uppercase; letter-spacing:.2em; color:var(--muted); font-size:.75rem; margin:0 0 .35rem; }
.panel-header h2 { margin:0; }
.panel-meta { display:flex; align-items:center; gap:.75rem; color:var(--muted); font-size:.85rem; }
.summary-cards { display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:1rem; }
.summary-card { background:linear-gradient(120deg,rgba(37,99,235,.08),rgba(15,23,42,.06)); padding:1.25rem; border-radius:1.2rem; box-shadow:inset 0 0 0 1px rgba(37,99,235,.15); }
.summary-card p { margin:0; color:var(--muted); font-size:.85rem; }
.summary-card strong { display:block; font-size:2rem; margin-top:.15rem; }
.summary-card small { color:var(--muted); }
.alert { padding:.9rem 1.1rem; border-radius:.9rem; font-weight:500; }
.alert-danger { background:rgba(220,38,38,.08); color:#991b1b; border:1px solid rgba(220,38,38,.3); }
.ghost-button { border:1px solid var(--border); background:transparent; padding:.5rem 1rem; border-radius:999px; font-weight:600; cursor:pointer; }
.ghost-button:disabled { opacity:.6; cursor:not-allowed; }
.filters { display:flex; gap:1rem; flex-wrap:wrap; margin-bottom:1rem; }
.filter-tabs { display:flex; gap:.5rem; flex-wrap:wrap; }
.filter-tabs button { border:1px solid var(--border); border-radius:.9rem; padding:.4rem .9rem; background:transparent; cursor:pointer; display:inline-flex; align-items:center; gap:.35rem; }
.filter-tabs button.active { border-color:var(--primary); color:var(--primary); background:var(--primary-soft); }
.filters input[type=\"search\"] { min-width:220px; padding:.5rem .9rem; border-radius:.9rem; border:1px solid var(--border); }
.ticket-list { display:flex; flex-direction:column; gap:.5rem; }
.empty-state { text-align:center; padding:1rem 0; color:var(--muted); }
.ticket-row { display:flex; justify-content:space-between; align-items:center; padding:1rem 1.25rem; border-radius:1rem; background:rgba(15,23,42,.02); }
.ticket-title { margin:0; font-weight:600; }
.ticket-row small { color:var(--muted); }
.ticket-meta { display:flex; align-items:center; gap:.75rem; font-size:.88rem; color:var(--muted); }
.status-pill { display:inline-flex; align-items:center; gap:.35rem; border-radius:999px; padding:.3rem .8rem; font-weight:600; border:1px solid var(--border); }
.status-pill i { display:inline-block; width:.55rem; height:.55rem; border-radius:50%; background:var(--badge-color,var(--primary)); }
.insights { display:grid; grid-template-columns:repeat(auto-fit,minmax(140px,1fr)); gap:1rem; margin-bottom:1rem; }
.insights article { padding:1rem; border-radius:1rem; background:rgba(15,23,42,.03); }
.dashboard-grid { display:flex; flex-direction:column; gap:1.5rem; }
.split-panels { display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:1.5rem; }
.notification-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:1rem; }
.notification-card { border:1px solid var(--border); border-radius:1rem; padding:1rem; background:rgba(255,255,255,.6); display:flex; flex-direction:column; gap:.5rem; }
.notification-card header { display:flex; justify-content:space-between; align-items:center; }
.notification-footer { margin-top:1.5rem; }
.progress-bar { position:relative; height:6px; border-radius:999px; overflow:hidden; }
.progress-bar .track { position:absolute; inset:0; background:rgba(15,23,42,.08); }
.progress-bar .fill { position:absolute; inset:0; width:0; transition:width .3s ease; }
.failed-list { list-style:none; margin:0; padding:0; display:flex; flex-direction:column; gap:.75rem; }
.failed-list li { display:flex; align-items:center; justify-content:space-between; gap:1rem; padding-bottom:.5rem; border-bottom:1px solid rgba(15,23,42,.05); }
.failed-list strong { display:block; margin-bottom:.2rem; }
.muted { color:var(--muted); font-size:.9rem; }
.branch-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); gap:1rem; }
.branch-card { border-radius:1.2rem; border:1px solid var(--border); padding:1.25rem; display:flex; flex-direction:column; gap:.75rem; background:rgba(15,23,42,.02); }
.branch-card header { display:flex; justify-content:space-between; align-items:center; }
.activity-badge { border:1px solid currentColor; border-radius:999px; padding:.15rem .7rem; font-weight:600; font-size:.75rem; }
.branch-metrics { display:flex; justify-content:space-between; gap:1rem; }
.branch-metrics strong { display:block; font-size:1.3rem; }
.status-breakdown { list-style:none; padding:0; margin:0; display:flex; flex-direction:column; gap:.35rem; }
.status-breakdown li { display:grid; grid-template-columns:1fr 3fr auto; gap:.5rem; align-items:center; }
.status-breakdown progress { width:100%; appearance:none; height:6px; border-radius:999px; background:rgba(15,23,42,.08); }
.status-breakdown progress::-webkit-progress-bar { background:rgba(15,23,42,.08); border-radius:999px; }
.status-breakdown progress::-webkit-progress-value { background:var(--primary); border-radius:999px; }
.not-found { text-align:center; }
`;

function useNavigationHighlight() {
  const location = useLocation();
  return useMemo(() => location.pathname, [location.pathname]);
}

function useConnectivityStatus() {
  const [online, setOnline] = useState(navigator.onLine);

  useEffect(() => {
    const handleOnline = () => setOnline(true);
    const handleOffline = () => setOnline(false);

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);
    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  return online;
}

function Navigation() {
  const activePath = useNavigationHighlight();
  return (
    <nav className="app-nav">
      {NAV_LINKS.map((link) => (
        <Link
          key={link.to}
          to={link.to}
          className={activePath === link.to ? 'active' : ''}
        >
          {link.label}
        </Link>
      ))}
    </nav>
  );
}

function StatusBadge() {
  const online = useConnectivityStatus();
  const label = online ? 'Conectado' : 'Sin conexión';
  return (
    <div className={`status-badge ${online ? 'ok' : 'ko'}`}>
      <span className="dot" />
      <span>{label}</span>
    </div>
  );
}

function Layout({ children }) {
  return (
    <div className="app-layout">
      <header className="app-header">
        <div>
          <p>Monitor en tiempo real</p>
          <h1>Ticket & Notification Watcher</h1>
        </div>
        <StatusBadge />
      </header>
      <Navigation />
      <section className="app-content">{children}</section>
      <footer className="app-footer">
        <p>© {new Date().getFullYear()} - Plataforma de Tickets y Notificaciones</p>
      </footer>
    </div>
  );
}

function NotFound() {
  return (
    <div className="panel not-found">
      <h2>Página no encontrada</h2>
      <p>La ruta solicitada no existe en el dashboard.</p>
      <Link to="/">Volver al panel principal</Link>
    </div>
  );
}

function AuditPlaceholder() {
  return (
    <div className="panel">
      <h2>Auditoría</h2>
      <p>El detalle de auditoría se habilitará en el siguiente hito del plan.</p>
    </div>
  );
}

function ConfigPlaceholder() {
  return (
    <div className="panel">
      <h2>Configuración</h2>
      <p>El panel de configuración se gestiona desde la aplicación Vue admin.</p>
    </div>
  );
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<DashboardPage />} />
      <Route path="/auditoria" element={<AuditPlaceholder />} />
      <Route path="/configuracion" element={<ConfigPlaceholder />} />
      <Route path="/dashboard" element={<Navigate to="/" replace />} />
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}

function App() {
  useGlobalStyles();

  return (
    <Router>
      <Layout>
        <AppRoutes />
      </Layout>
    </Router>
  );
}

function useGlobalStyles() {
  useEffect(() => {
    let styleTag = document.querySelector('style[data-app-global-styles=\"true\"]');
    if (!styleTag) {
      styleTag = document.createElement('style');
      styleTag.dataset.appGlobalStyles = 'true';
      document.head.appendChild(styleTag);
    }
    styleTag.textContent = GLOBAL_STYLES;
    return () => {
      styleTag.textContent = GLOBAL_STYLES;
    };
  }, []);
}

export default App;
