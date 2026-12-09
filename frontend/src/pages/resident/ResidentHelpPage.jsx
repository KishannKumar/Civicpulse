import React from 'react';
import { Card, Alert } from '../../components/ui/Card';
import { useI18n } from '../../i18n';
import { CATEGORY_KEYS } from '../../utils/formatters';

export default function ResidentHelpPage() {
  const { t } = useI18n();
  const tips = t('resident.reportingGuideItems');

  return (
    <div className="cp-stack-lg" style={{ maxWidth: 880 }}>
      <Card title={t('resident.helpTitle')} subtitle={t('resident.helpSubtitle')}>
        <div className="cp-stack-sm">
          {Array.isArray(tips) &&
            tips.map((tip, i) => (
              <div key={i} className="cp-card-elevated" style={{ fontSize: 13.5, color: 'var(--text-secondary)' }}>
                {i + 1}. {tip}
              </div>
            ))}
        </div>
      </Card>

      <Card title={t('landing.categoriesTitle')}>
        <div className="cp-grid-2">
          {CATEGORY_KEYS.map((key) => (
            <div key={key} className="cp-card-elevated">
              <strong style={{ display: 'block', marginBottom: 4 }}>{t(`categories.${key}`)}</strong>
              <p style={{ fontSize: 13, color: 'var(--text-secondary)' }}>{t(`categoryDescriptions.${key}`)}</p>
            </div>
          ))}
        </div>
      </Card>

      <Alert variant="info">{t('common.disclaimerAcademic')}</Alert>
    </div>
  );
}
