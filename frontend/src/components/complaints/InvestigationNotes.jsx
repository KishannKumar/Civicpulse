import React, { useState } from 'react';
import { FileText } from 'lucide-react';
import { addInvestigationNote, fetchInvestigationNotes } from '../../api';
import { useI18n } from '../../i18n';
import { formatDateTime } from '../../utils/formatters';
import { Card, Alert, EmptyState, Skeleton } from '../ui/Card';
import { useComplaintActivity } from './useComplaintActivity';

const MAX_NOTE_LENGTH = 4000;

export default function InvestigationNotes({ complaintId }) {
  const { t, lang } = useI18n();
  const { items, loading, failed, reload } = useComplaintActivity(fetchInvestigationNotes, complaintId);
  const [draft, setDraft] = useState('');
  const [saving, setSaving] = useState(false);
  const [result, setResult] = useState(null);

  async function handleSubmit(event) {
    event.preventDefault();
    const text = draft.trim();
    if (!text || saving) return;
    setSaving(true);
    setResult(null);
    try {
      await addInvestigationNote(complaintId, text);
      setDraft('');
      setResult({ variant: 'success', key: 'activity.noteSaved' });
      reload();
    } catch (error) {
      setResult({ variant: 'error', key: error.status === 422 ? 'activity.noteInvalid' : 'activity.noteSaveError' });
    } finally {
      setSaving(false);
    }
  }

  return (
    <Card title={t('activity.notesTitle')} subtitle={t('activity.notesPrivate')}>
      <div className="cp-stack-md">
        {loading ? (
          <div role="status">
            <p className="cp-help">{t('activity.notesLoading')}</p>
            <Skeleton height={56} />
          </div>
        ) : failed ? (
          <Alert variant="error">
            <div className="cp-stack-sm">
              <p>{t('activity.notesError')}</p>
              <button type="button" className="cp-btn cp-btn-secondary cp-btn-sm" onClick={reload}>
                {t('activity.retry')}
              </button>
            </div>
          </Alert>
        ) : items.length === 0 ? (
          <EmptyState title={t('activity.notesEmpty')} icon={FileText} />
        ) : (
          <ol className="cp-investigation-notes cp-stack-sm">
            {items.map((note) => (
              <li className="cp-card-elevated cp-stack-sm" key={note.note_id}>
                <div className="cp-activity-meta cp-flex-between">
                  <strong>{note.officer_name}</strong>
                  <time dateTime={note.created_at}>{formatDateTime(note.created_at, lang)}</time>
                </div>
                <p className="cp-investigation-note-text">{note.note_text}</p>
              </li>
            ))}
          </ol>
        )}

        <form className="cp-stack-sm" onSubmit={handleSubmit}>
          <div className="cp-field">
            <label className="cp-label" htmlFor="investigation-note">{t('activity.noteLabel')}</label>
            <textarea id="investigation-note" className="cp-textarea" rows={4} value={draft}
              maxLength={MAX_NOTE_LENGTH} required disabled={saving}
              onChange={(event) => { setDraft(event.target.value); setResult(null); }} />
            <p className="cp-help">{t('activity.noteLimit', { limit: MAX_NOTE_LENGTH })}</p>
          </div>
          {result && <Alert variant={result.variant}>{t(result.key)}</Alert>}
          <div>
            <button type="submit" className="cp-btn cp-btn-primary cp-btn-sm" disabled={saving || !draft.trim()}>
              {t(saving ? 'activity.noteSaving' : 'activity.noteSave')}
            </button>
          </div>
        </form>
      </div>
    </Card>
  );
}
