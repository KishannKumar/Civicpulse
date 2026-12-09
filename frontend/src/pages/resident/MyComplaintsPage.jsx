import React, { useMemo, useState } from 'react';
import { Link, useOutletContext } from 'react-router-dom';
import { Search, PlusCircle, ArrowRight, Image } from 'lucide-react';
import { Card, EmptyState, Skeleton, Alert } from '../../components/ui/Card';
import { StatusBadge, CategoryBadge } from '../../components/ui/Badge';
import { useI18n } from '../../i18n';
import { CATEGORY_KEYS, STATUS_KEYS, formatDateTime } from '../../utils/formatters';

export default function MyComplaintsPage() {
  const { records, loading, error } = useOutletContext();
  const { t, lang, formatRegion } = useI18n();

  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [categoryFilter, setCategoryFilter] = useState('all');

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return records.filter((r) => {
      if (statusFilter !== 'all' && r.status !== statusFilter) return false;
      if (categoryFilter !== 'all' && r.category !== categoryFilter) return false;
      if (!q) return true;
      return [r.title, r.description, r.address, r.complaint_id].some((v) =>
        String(v || '').toLowerCase().includes(q)
      );
    });
  }, [records, search, statusFilter, categoryFilter]);

  return (
    <div className="cp-stack-lg">
      {error && <Alert variant="error">{error}</Alert>}

      <Card>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 12 }}>
          <div className="cp-field">
            <label className="cp-label" htmlFor="res-search">
              {t('common.search')}
            </label>
            <div style={{ position: 'relative' }}>
              <Search
                size={15}
                style={{
                  position: 'absolute',
                  left: 11,
                  top: '50%',
                  transform: 'translateY(-50%)',
                  color: 'var(--text-muted)',
                }}
              />
              <input
                id="res-search"
                type="search"
                className="cp-input"
                style={{ paddingLeft: 34 }}
                placeholder={t('resident.searchPlaceholder')}
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>
          </div>

          <div className="cp-field">
            <label className="cp-label" htmlFor="res-cat">
              {t('officer.filterCategory')}
            </label>
            <select
              id="res-cat"
              className="cp-select"
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
            >
              <option value="all">{t('common.all')}</option>
              {CATEGORY_KEYS.map((k) => (
                <option key={k} value={k}>
                  {t(`categories.${k}`)}
                </option>
              ))}
            </select>
          </div>

          <div className="cp-field">
            <label className="cp-label" htmlFor="res-status">
              {t('officer.filterStatus')}
            </label>
            <select
              id="res-status"
              className="cp-select"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="all">{t('common.all')}</option>
              {STATUS_KEYS.map((k) => (
                <option key={k} value={k}>
                  {t(`statuses.${k}`)}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="cp-flex-between" style={{ marginTop: 14 }}>
          <span style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
            {filtered.length} / {records.length}
          </span>
          <div style={{ display: 'flex', gap: 10 }}>
            {(search || statusFilter !== 'all' || categoryFilter !== 'all') && (
              <button
                type="button"
                className="cp-btn cp-btn-ghost cp-btn-sm"
                onClick={() => {
                  setSearch('');
                  setStatusFilter('all');
                  setCategoryFilter('all');
                }}
              >
                {t('common.resetFilters')}
              </button>
            )}
            <Link to="/resident/report" className="cp-btn cp-btn-primary cp-btn-sm" style={{ textDecoration: 'none' }}>
              <PlusCircle size={14} />
              <span>{t('resident.reportNewBtn')}</span>
            </Link>
          </div>
        </div>
      </Card>

      {loading ? (
        <div className="cp-stack-sm">
          <Skeleton height={86} />
          <Skeleton height={86} />
        </div>
      ) : filtered.length === 0 ? (
        <EmptyState
          title={records.length === 0 ? t('resident.noComplaintsYet') : t('resident.noFilteredComplaints')}
          action={
            records.length === 0 && (
              <Link to="/resident/report" className="cp-btn cp-btn-primary cp-btn-sm" style={{ textDecoration: 'none' }}>
                <PlusCircle size={14} />
                <span>{t('resident.reportNewBtn')}</span>
              </Link>
            )
          }
        />
      ) : (
        <div className="cp-grid-2">
          {filtered.map((item) => (
            <article key={item.complaint_id} className="cp-card cp-stack-sm">
              <div className="cp-flex-between">
                <h3 style={{ fontSize: 15.5 }}>{item.title}</h3>
                <StatusBadge status={item.status} />
              </div>

              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
                <CategoryBadge category={item.category} />
                {item.image_path && (
                  <span className="cp-badge cp-badge-neutral">
                    <Image size={11} />
                    <span>{t('common.photo')}</span>
                  </span>
                )}
                <span style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
                  {formatRegion(item.region)} {item.council ? `(${item.council})` : ''}
                </span>
              </div>

              <p style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
                {item.description?.length > 140 ? `${item.description.slice(0, 140)}…` : item.description}
              </p>

              <div style={{ fontSize: 12, color: 'var(--text-muted)', display: 'grid', gap: 3 }}>
                <span>
                  {t('resident.submittedOn')}: {formatDateTime(item.created_at, lang)}
                </span>
                <span>
                  {t('resident.lastUpdated')}: {formatDateTime(item.updated_at, lang)}
                </span>
                <span className="cp-mono" style={{ overflowWrap: 'anywhere' }}>
                  {item.complaint_id}
                </span>
              </div>

              <div style={{ paddingTop: 6 }}>
                <Link
                  to={`/resident/complaints/${item.complaint_id}`}
                  className="cp-btn cp-btn-secondary cp-btn-sm"
                  style={{ textDecoration: 'none' }}
                >
                  <span>{t('common.viewDetails')}</span>
                  <ArrowRight size={14} />
                </Link>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
