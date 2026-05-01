import { useState } from 'react';
import { useAuth } from '../contexts/AuthContext.jsx';
import { useI18n } from '../contexts/LanguageContext.jsx';
import LanguageToggle from './LanguageToggle.jsx';

export default function TokenGate({ children }) {
  const { token, setToken } = useAuth();
  const { t } = useI18n();
  const [draft, setDraft] = useState('');

  if (token) return children;

  return (
    <div className="grid min-h-screen place-items-center bg-aurora">
      <div className="panel w-[420px] p-7 fade-in">
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="grid h-10 w-10 place-items-center rounded-xl bg-gradient-to-br from-accent-500 to-accent-700 text-white shadow-glow">
              λ
            </div>
            <div>
              <div className="text-base font-semibold tracking-tight text-white">
                {t('app.brandFull')}
              </div>
              <div className="text-xs text-slate-400">{t('login.subtitle')}</div>
            </div>
          </div>
          <LanguageToggle />
        </div>
        <div className="mt-6">
          <label className="label">{t('login.tokenLabel')}</label>
          <input
            autoFocus
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            placeholder={t('login.tokenPlaceholder')}
            className="field-mono mt-1"
          />
          <button
            className="btn-primary mt-4 w-full"
            disabled={!draft.trim()}
            onClick={() => setToken(draft.trim())}
          >
            {t('login.submit')}
          </button>
          <p className="mt-3 text-[11px] text-slate-500">
            {t('login.hint')} <code className="font-mono text-slate-300">APP_API_TOKEN</code>.
          </p>
        </div>
      </div>
    </div>
  );
}
