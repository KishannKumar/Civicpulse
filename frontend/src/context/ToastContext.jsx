import React, { createContext, useContext, useState, useCallback } from 'react';
import { CheckCircle2, AlertTriangle, Info, X } from 'lucide-react';

const ToastContext = createContext(null);

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);

  const dismiss = useCallback((id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const notify = useCallback(
    (message, type = 'info') => {
      const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
      setToasts((prev) => [...prev.slice(-3), { id, message, type }]);
      setTimeout(() => dismiss(id), 5000);
    },
    [dismiss]
  );

  return (
    <ToastContext.Provider value={{ notify }}>
      {children}
      {toasts.length > 0 && (
        <div className="cp-toast-stack" role="status" aria-live="polite">
          {toasts.map((t) => {
            const Icon =
              t.type === 'success'
                ? CheckCircle2
                : t.type === 'error'
                  ? AlertTriangle
                  : Info;
            const color =
              t.type === 'success'
                ? 'var(--color-success)'
                : t.type === 'error'
                  ? 'var(--color-critical)'
                  : 'var(--accent-cyan)';
            return (
              <div className="cp-toast" key={t.id}>
                <Icon size={18} style={{ color, flexShrink: 0, marginTop: 2 }} />
                <span style={{ flex: 1 }}>{t.message}</span>
                <button
                  type="button"
                  className="cp-btn cp-btn-ghost cp-btn-sm"
                  style={{ padding: 2 }}
                  onClick={() => dismiss(t.id)}
                  aria-label="Dismiss notification"
                >
                  <X size={14} />
                </button>
              </div>
            );
          })}
        </div>
      )}
    </ToastContext.Provider>
  );
}

export function useToast() {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error('useToast must be used within ToastProvider');
  return ctx;
}
