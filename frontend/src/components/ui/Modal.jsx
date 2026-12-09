import React, { useEffect } from 'react';
import { useI18n } from '../../i18n';
import { X } from 'lucide-react';

export default function Modal({ open, onClose, title, children }) {
  const { t } = useI18n();
  useEffect(() => {
    if (!open) return undefined;
    const onKey = (e) => {
      if (e.key === 'Escape') onClose?.();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="cp-modal-overlay"
      role="dialog"
      aria-modal="true"
      aria-label={title}
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose?.();
      }}
    >
      <div className="cp-modal">
        <div className="cp-modal-header">
          <h3 style={{ fontSize: 16 }}>{title}</h3>
          <button
            type="button"
            className="cp-btn cp-btn-ghost cp-btn-sm"
            onClick={onClose}
            aria-label={t('common.close')}
          >
            <X size={18} />
          </button>
        </div>
        <div className="cp-modal-body">{children}</div>
      </div>
    </div>
  );
}
