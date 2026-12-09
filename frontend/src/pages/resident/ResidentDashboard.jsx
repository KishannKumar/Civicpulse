import React from 'react';
import { Link, useOutletContext } from 'react-router-dom';
import {
  FileText,
  Clock,
  Wrench,
  CheckCircle2,
  XCircle,
  PlusCircle,
  ArrowRight,
  Info,
} from 'lucide-react';
import { Card, StatCard, EmptyState, Skeleton, Alert } from '../../components/ui/Card';
import { StatusBadge, CategoryBadge } from '../../components/ui/Badge';
import { useI18n } from '../../i18n';
import { formatDateTime } from '../../utils/formatters';

export default function ResidentDashboard() {
  const { records, loading, error } = useOutletContext();
  const { t, lang, formatRegion } = useI18n();

  const total = records.length;
  const underReview = records.filter((r) => r.status === 'under_review').length;
  const inProgress = records.filter((r) => r.status === 'in_progress').length;
  const resolved = records.filter((r) => r.status === 'resolved').length;
  const rejected = records.filter((r) => r.status === 'rejected').length;

  const recent = records.slice(0, 5);
  const tips = t('resident.reportingGuideItems');

  return (
    <div className="cp-stack-lg">
      {/* Header Banner */}
      <div
        className="cp-card cp-flex-between"
        style={{
          background: 'linear-gradient(135deg, rgba(34,211,238,0.09), rgba(20,184,166,0.08))',
          borderColor: 'var(--border-strong)',
        }}
      >
        <div>
          <h2 style={{ fontSize: 21, marginBottom: 4 }}>{t('resident.dashboardTitle')}</h2>
          <p style={{ color: 'var(--text-secondary)', fontSize: 13.5 }}>{t('resident.dashboardSubtitle')}</p>
        </div>
        <Link to="/resident/report" className="cp-btn cp-btn-primary" style={{ textDecoration: 'none' }}>
          <PlusCircle size={17} />
          <span>{t('resident.reportNewBtn')}</span>
        </Link>
      </div>

      {error && <Alert variant="error">{error}</Alert>}

      {/* KPI Cards */}
      <div className="cp-kpi-grid">
        <StatCard label={t('resident.totalSubmitted')} value={loading ? '—' : total} icon={FileText} />
        <StatCard
          label={t('resident.underReview')}
          value={loading ? '—' : underReview}
          icon={Clock}
          accentColor="#f59e0b"
        />
        <StatCard
          label={t('resident.inProgress')}
          value={loading ? '—' : inProgress}
          icon={Wrench}
          accentColor="#14b8a6"
        />
        <StatCard
          label={t('resident.resolved')}
          value={loading ? '—' : resolved}
          icon={CheckCircle2}
          accentColor="#22c55e"
        />
        {rejected > 0 && (
          <StatCard
            label={t('resident.rejected')}
            value={rejected}
            icon={XCircle}
            accentColor="#ef4444"
          />
        )}
      </div>

      <div className="cp-grid-2" style={{ alignItems: 'start' }}>
        {/* Recent Complaints */}
        <Card
          title={t('resident.recentActivity')}
          action={
            records.length > 0 && (
              <Link to="/resident/complaints" className="cp-btn cp-btn-ghost cp-btn-sm" style={{ textDecoration: 'none' }}>
                <span>{t('nav.myComplaints')}</span>
                <ArrowRight size={14} />
              </Link>
            )
          }
        >
          {loading ? (
            <div className="cp-stack-sm">
              <Skeleton height={64} />
              <Skeleton height={64} />
              <Skeleton height={64} />
            </div>
          ) : recent.length === 0 ? (
            <EmptyState
              title={t('resident.noComplaintsYet')}
              action={
                <Link to="/resident/report" className="cp-btn cp-btn-primary cp-btn-sm" style={{ textDecoration: 'none' }}>
                  <PlusCircle size={14} />
                  <span>{t('resident.reportNewBtn')}</span>
                </Link>
              }
            />
          ) : (
            <div className="cp-stack-sm">
              {recent.map((item) => (
                <Link
                  key={item.complaint_id}
                  to={`/resident/complaints/${item.complaint_id}`}
                  style={{
                    display: 'block',
                    padding: '12px 14px',
                    borderRadius: 'var(--radius-md)',
                    background: 'var(--bg-secondary)',
                    border: '1px solid var(--border-subtle)',
                    textDecoration: 'none',
                    color: 'inherit',
                  }}
                >
                  <div className="cp-flex-between" style={{ marginBottom: 6 }}>
                    <strong style={{ fontSize: 14, color: 'var(--text-primary)' }}>{item.title}</strong>
                    <StatusBadge status={item.status} />
                  </div>
                  <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center', fontSize: 12, color: 'var(--text-secondary)' }}>
                    <CategoryBadge category={item.category} />
                    <span>{formatRegion(item.region)}</span>
                    <span>{formatDateTime(item.created_at, lang)}</span>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </Card>

        {/* Quick Reporting Guide */}
        <Card title={t('resident.reportingGuideTitle')}>
          <div className="cp-stack-sm">
            {Array.isArray(tips) &&
              tips.map((tip, i) => (
                <div
                  key={i}
                  style={{
                    display: 'flex',
                    alignItems: 'flex-start',
                    gap: 10,
                    padding: '12px 14px',
                    borderRadius: 'var(--radius-md)',
                    background: 'var(--bg-secondary)',
                    border: '1px solid var(--border-subtle)',
                    fontSize: 13.5,
                    color: 'var(--text-secondary)',
                  }}
                >
                  <Info size={16} style={{ color: 'var(--accent-cyan)', flexShrink: 0, marginTop: 2 }} />
                  <span>{tip}</span>
                </div>
              ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
