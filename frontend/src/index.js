import React, { StrictMode, Suspense, createContext, useCallback, useContext, useEffect, useMemo, useReducer, useState } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App.jsx';

const ThemeContext = createContext({ theme: 'system', toggleTheme: () => {}, setTheme: () => {} });
const DiagnosticsContext = createContext({ lastError: null, clearError: () => {} });
const BootContext = createContext({ ready: false });

export const useTheme = () => useContext(ThemeContext);
export const useDiagnostics = () => useContext(DiagnosticsContext);
export const useBootStatus = () => useContext(BootContext);

function ThemeProvider({ children }) {
  const [theme, setTheme] = useState(() => window.localStorage.getItem('dashboard:theme') || 'system');

  useEffect(() => {
    const resolvedTheme = theme === 'system' ? (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light') : theme;
    document.body.dataset.theme = resolvedTheme;
    window.localStorage.setItem('dashboard:theme', theme);
  }, [theme]);

  useEffect(() => {
    const listener = (event) => {
      if (event.matches && theme === 'system') {
        document.body.dataset.theme = 'dark';
      } else if (!event.matches && theme === 'system') {
        document.body.dataset.theme = 'light';
      }
    };
    const media = window.matchMedia('(prefers-color-scheme: dark)');
    media.addEventListener('change', listener);
    return () => media.removeEventListener('change', listener);
  }, [theme]);

  const value = useMemo(() => ({
    theme,
    setTheme,
    toggleTheme: () => setTheme((current) => (current === 'dark' ? 'light' : current === 'light' ? 'system' : 'dark')),
  }), [theme]);

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

function DiagnosticsProvider({ children }) {
  const [state, dispatch] = useReducer((prev, action) => {
    switch (action.type) {
      case 'error':
        return { ...prev, lastError: action.payload, history: [...prev.history, action.payload].slice(-20) };
      case 'clear':
        return { ...prev, lastError: null };
      default:
        return prev;
    }
  }, { lastError: null, history: [] });

  const captureError = useCallback((error) => dispatch({ type: 'error', payload: { error, timestamp: Date.now() } }), []);
  const clearError = useCallback(() => dispatch({ type: 'clear' }), []);

  const value = useMemo(() => ({ ...state, captureError, clearError }), [state, captureError, clearError]);

  return <DiagnosticsContext.Provider value={value}>{children}</DiagnosticsContext.Provider>;
}

function BootProvider({ children }) {
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => setReady(true), 150);
    return () => clearTimeout(timer);
  }, []);

  const value = useMemo(() => ({ ready }), [ready]);
  return <BootContext.Provider value={value}>{children}</BootContext.Provider>;
}

class RootErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, info) {
    console.error('Error renderizando la aplicación', error, info);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div style={{ padding: '2rem', fontFamily: 'Inter, sans-serif' }}>
          <h1>Ocurrió un error inesperado</h1>
          <p>Recarga la página o revisa la consola para más detalles.</p>
        </div>
      );
    }
    return this.props.children;
  }
}

function Providers({ children }) {
  return (
    <RootErrorBoundary>
      <DiagnosticsProvider>
        <ThemeProvider>
          <BootProvider>
            {children}
          </BootProvider>
        </ThemeProvider>
      </DiagnosticsProvider>
    </RootErrorBoundary>
  );
}

function LoadingFallback() {
  return (
    <div style={{ padding: '2rem', textAlign: 'center', fontFamily: 'Inter, sans-serif' }}>
      <p>Cargando interfaz de monitoreo...</p>
    </div>
  );
}

function Root() {
  return (
    <StrictMode>
      <Providers>
        <Suspense fallback={<LoadingFallback />}>
          <App />
        </Suspense>
      </Providers>
    </StrictMode>
  );
}

const container = document.getElementById('root');
if (!container) {
  throw new Error('No se encontró el contenedor raíz para React.');
}

const root = createRoot(container);
root.render(<Root />);

if (import.meta?.hot) {
  import.meta.hot.accept();
}

function reportWebVitals(callback) {
  if (!callback || typeof callback !== 'function') {
    return;
  }
  if (typeof PerformanceObserver === 'undefined') {
    return;
  }
  try {
    const observer = new PerformanceObserver((entryList) => {
      entryList.getEntries().forEach((entry) => callback(entry));
    });
    observer.observe({ type: 'largest-contentful-paint', buffered: true });
    observer.observe({ type: 'first-input', buffered: true });
    observer.observe({ type: 'layout-shift', buffered: true });
  } catch (error) {
    console.warn('No fue posible capturar métricas de rendimiento', error);
  }
}

reportWebVitals((metric) => {
  if (metric.value && metric.value > (metric.hadRecentInput ? 200 : 0)) {
    console.info('Métrica registrada', metric);
  }
});
