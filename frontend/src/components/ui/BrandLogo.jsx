import React from 'react';
import { Link } from 'react-router-dom';
import { useI18n } from '../../i18n';

export default function BrandLogo({ to = '/', compact = false }) {
  const { t } = useI18n();
  return (
    <Link
      to={to}
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: 11,
        textDecoration: 'none',
        color: 'var(--text-primary)',
      }}
    >
      <div
        style={{
          width: 38,
          height: 38,
          borderRadius: 10,
          background: 'linear-gradient(135deg, rgba(34,211,238,0.22), rgba(20,184,166,0.28))',
          border: '1px solid rgba(34,211,238,0.45)',
          display: 'grid',
          placeItems: 'center',
          flexShrink: 0,
        }}
      >
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
          <path
            d="M12 2L20 6.5V17.5L12 22L4 17.5V6.5L12 2Z"
            stroke="#22D3EE"
            strokeWidth="1.8"
          />
          <path
            d="M4.5 12H8.5L10.5 8.5L13.5 15.5L15.5 12H19.5"
            stroke="#14B8A6"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </div>
      {!compact && (
        <div style={{ minWidth: 0 }}>
          <div style={{ fontWeight: 800, fontSize: 15.5, letterSpacing: '-0.01em', color: 'var(--text-primary)' }}>
            {t('brand.name')}
          </div>
          <div style={{ fontSize: 11, color: 'var(--text-secondary)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
            {t('brand.tagline')}
          </div>
        </div>
      )}
    </Link>
  );
}
