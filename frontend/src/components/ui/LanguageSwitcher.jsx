import React from 'react';
import { useI18n } from '../../i18n';

export default function LanguageSwitcher() {
  const { lang, setLang, t } = useI18n();
  return (
    <div className="cp-lang-switch" role="group" aria-label={t('common.languageLabel')}>
      <button
        type="button"
        className={`cp-lang-btn ${lang === 'en' ? 'active' : ''}`}
        onClick={() => setLang('en')}
        aria-pressed={lang === 'en'}
      >
        {t('common.english')}
      </button>
      <button
        type="button"
        className={`cp-lang-btn ${lang === 'ms' ? 'active' : ''}`}
        onClick={() => setLang('ms')}
        aria-pressed={lang === 'ms'}
      >
        {t('common.malay')}
      </button>
    </div>
  );
}
