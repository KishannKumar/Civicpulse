import React from 'react';
import { ArrowRight, History } from 'lucide-react';
import { fetchComplaintStatusHistory } from '../../api';
import { useI18n } from '../../i18n';
import { formatDateTime } from '../../utils/formatters';
import { Card, Alert, EmptyState, Skeleton } from '../ui/Card';
import { StatusBadge } from '../ui/Badge';
import { useComplaintActivity } from './useComplaintActivity';

export default function ComplaintStatusTimeline({ complaintId, currentStatus, revision }) {
  const { t, lang } = useI18n();
  const { items, loading, failed, reload } = useComplaintActivity(fetchComplaintStatusHistory, complaintId, revision);

  return (
    <Card title={t('activity.historyTitle')}>
      <div className="cp-stack-md">
        <div className="cp-activity-meta">
          <span>{t('activity.currentStatus')}</span>
          <StatusBadge status={currentStatus} />
        </div>
        {loading ? (
          <div role="status">
            <p className="cp-help">{t('activity.historyLoading')}</p>
            <Skeleton height={56} />
          </div>
        ) : failed ? (
          <Alert variant="error">
            <div className="cp-stack-sm">
              <p>{t('activity.historyError')}</p>
              <button type="button" className="cp-btn cp-btn-secondary cp-btn-sm" onClick={reload}>
                {t('activity.retry')}
              </button>
            </div>
          </Alert>
        ) : items.length === 0 ? (
          <EmptyState title={t('activity.historyEmpty')} icon={History} />
        ) : (
          <ol className="cp-status-timeline">
            {items.map((entry) => (
              <li key={entry.history_id}>
                <div className="cp-card-elevated cp-stack-sm">
                  <div className="cp-activity-meta">
                    <StatusBadge status={entry.previous_status} />
                    <ArrowRight size={15} aria-hidden="true" />
                    <StatusBadge status={entry.new_status} />
                  </div>
                  <div className="cp-activity-meta">
                    <time dateTime={entry.changed_at}>{formatDateTime(entry.changed_at, lang)}</time>
                    {entry.officer_name && <span>{t('activity.changedBy', { name: entry.officer_name })}</span>}
                  </div>
                </div>
              </li>
            ))}
          </ol>
        )}
      </div>
    </Card>
  );
}
