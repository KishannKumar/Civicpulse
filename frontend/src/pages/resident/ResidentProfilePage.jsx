import React from 'react';
import { Card } from '../../components/ui/Card';
import { useAuth } from '../../context/AuthContext';
import { useI18n } from '../../i18n';

export default function ResidentProfilePage() {
  const { user } = useAuth();
  const { t } = useI18n();

  return (
    <div style={{ maxWidth: 680 }}>
      <Card title={t('resident.profileTitle')} subtitle={t('resident.profileSubtitle')}>
        <div className="cp-stack-md">
          <div className="cp-card-elevated cp-flex-between">
            <span style={{ color: 'var(--text-secondary)' }}>{t('auth.fullName')}</span>
            <strong>{user?.full_name}</strong>
          </div>
          <div className="cp-card-elevated cp-flex-between">
            <span style={{ color: 'var(--text-secondary)' }}>{t('auth.email')}</span>
            <strong>{user?.email}</strong>
          </div>
          <div className="cp-card-elevated cp-flex-between">
            <span style={{ color: 'var(--text-secondary)' }}>{t('resident.accountRole')}</span>
            <span className="cp-badge cp-badge-cyan">{t('resident.portalLabel')}</span>
          </div>
          <div className="cp-card-elevated cp-flex-between">
            <span style={{ color: 'var(--text-secondary)' }}>{t('resident.accountStatus')}</span>
            <span className="cp-badge cp-badge-success">{t('resident.active')}</span>
          </div>
          <div className="cp-card-elevated cp-flex-between">
            <span style={{ color: 'var(--text-secondary)' }}>{t('common.userId')}</span>
            <span className="cp-mono">{user?.user_id}</span>
          </div>
        </div>
      </Card>
    </div>
  );
}
