import React from 'react';
import { AlertTriangle, Info, CheckCircle2, Inbox } from 'lucide-react';

export function Card({ title, subtitle, action, children, className = '', style }) {
  return (
    <section className={`cp-card ${className}`} style={style}>
      {(title || subtitle || action) && (
        <div className="cp-card-header">
          <div>
            {title && <h2 className="cp-card-title">{title}</h2>}
            {subtitle && <p className="cp-card-subtitle">{subtitle}</p>}
          </div>
          {action && <div>{action}</div>}
        </div>
      )}
      {children}
    </section>
  );
}

export function StatCard({ label, value, hint, icon: Icon, accentColor }) {
  return (
    <div className="cp-kpi-card">
      <div className="cp-kpi-top">
        <span>{label}</span>
        {Icon && (
          <span
            className="cp-kpi-icon"
            style={
              accentColor
                ? { color: accentColor, backgroundColor: `${accentColor}22` }
                : undefined
            }
          >
            <Icon size={17} />
          </span>
        )}
      </div>
      <div className="cp-kpi-value">{value}</div>
      {hint && <div className="cp-kpi-hint">{hint}</div>}
    </div>
  );
}

export function EmptyState({ title, description, action, icon: Icon = Inbox }) {
  return (
    <div className="cp-empty">
      <div className="cp-empty-icon">
        <Icon size={22} />
      </div>
      <h3>{title}</h3>
      {description && <p>{description}</p>}
      {action && <div style={{ marginTop: 8 }}>{action}</div>}
    </div>
  );
}

export function Skeleton({ height = 20, width = '100%', style }) {
  return <div className="cp-skeleton" style={{ height, width, ...style }} aria-hidden="true" />;
}

export function Alert({ variant = 'info', children, style }) {
  const Icon =
    variant === 'error' || variant === 'warning'
      ? AlertTriangle
      : variant === 'success'
        ? CheckCircle2
        : Info;
  return (
    <div
      className={`cp-alert cp-alert-${variant}`}
      role={variant === 'error' ? 'alert' : 'status'}
      style={style}
    >
      <Icon size={17} style={{ flexShrink: 0, marginTop: 2 }} />
      <div style={{ flex: 1 }}>{children}</div>
    </div>
  );
}
