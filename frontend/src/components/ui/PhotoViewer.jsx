import React, { useEffect, useState } from 'react';
import { ImageOff, Maximize2 } from 'lucide-react';
import { fetchAuthorizedComplaintPhoto, fetchOfficerPhoto } from '../../api';
import { useI18n } from '../../i18n';
import Modal from './Modal';
import { Skeleton, Alert } from './Card';

export default function PhotoViewer({
  complaintId,
  hasPhoto,
  mode = 'resident',
  maxHeight = 320,
  alt = 'Complaint photograph',
}) {
  const { t } = useI18n();
  const [url, setUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [expanded, setExpanded] = useState(false);

  useEffect(() => {
    if (!complaintId || !hasPhoto) {
      setUrl('');
      setError('');
      setLoading(false);
      return undefined;
    }

    const controller = new AbortController();
    let objectUrl = '';

    setLoading(true);
    setError('');

    const loader =
      mode === 'officer'
        ? fetchOfficerPhoto(complaintId, controller.signal)
        : fetchAuthorizedComplaintPhoto(complaintId, controller.signal);

    loader
      .then((blob) => {
        if (controller.signal.aborted) return;
        objectUrl = URL.createObjectURL(blob);
        setUrl(objectUrl);
      })
      .catch((err) => {
        if (!controller.signal.aborted) {
          setError(err.message || t('common.notAvailable'));
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => {
      controller.abort();
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [complaintId, hasPhoto, mode]);

  if (!hasPhoto) {
    return (
      <div
        style={{
          padding: 24,
          borderRadius: 'var(--radius-md)',
          border: '1px dashed var(--border-default)',
          background: 'var(--bg-secondary)',
          display: 'flex',
          alignItems: 'center',
          gap: 10,
          color: 'var(--text-secondary)',
          fontSize: 13,
        }}
      >
        <ImageOff size={18} />
        <span>{t('common.notAvailable')}</span>
      </div>
    );
  }

  if (loading) {
    return <Skeleton height={maxHeight > 220 ? 220 : maxHeight} />;
  }

  if (error) {
    return <Alert variant="warning">{error}</Alert>;
  }

  if (!url) return null;

  return (
    <>
      <div
        style={{
          position: 'relative',
          borderRadius: 'var(--radius-md)',
          overflow: 'hidden',
          border: '1px solid var(--border-default)',
          background: '#050b13',
        }}
      >
        <img
          src={url}
          alt={alt}
          style={{
            display: 'block',
            width: '100%',
            maxHeight,
            objectFit: 'contain',
          }}
        />
        <button
          type="button"
          className="cp-btn cp-btn-secondary cp-btn-sm"
          onClick={() => setExpanded(true)}
          style={{
            position: 'absolute',
            right: 10,
            bottom: 10,
            background: 'rgba(8, 15, 25, 0.85)',
          }}
        >
          <Maximize2 size={14} />
          <span>{t('common.expandPhoto')}</span>
        </button>
      </div>

      <Modal open={expanded} onClose={() => setExpanded(false)} title={alt}>
        <img
          src={url}
          alt={alt}
          style={{
            display: 'block',
            width: '100%',
            maxHeight: '76vh',
            objectFit: 'contain',
            borderRadius: 'var(--radius-md)',
          }}
        />
      </Modal>
    </>
  );
}
