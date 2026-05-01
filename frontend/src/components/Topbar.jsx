import { useAuth } from '../contexts/AuthContext.jsx';
import { useI18n } from '../contexts/LanguageContext.jsx';
import LanguageToggle from './LanguageToggle.jsx';

export default function Topbar({ title, subtitle, right }) {
  const { token, setToken } = useAuth();
  const { t } = useI18n();
  return (
    <header className="sticky top-0 z-20 flex items-center justify-between border-b border-white/5 bg-ink-950/60 px-6 py-4 backdrop-blur-xl">
      <div>
        <h1 className="text-lg font-semibold tracking-tight text-white">{title}</h1>
        {subtitle && <p className="mt-0.5 text-xs text-slate-400">{subtitle}</p>}
      </div>
      <div className="flex items-center gap-3">
        {right}
        <LanguageToggle />
        <div className="flex items-center gap-2 rounded-lg border border-white/10 bg-ink-800/60 px-2 py-1.5 text-xs">
          <span className="text-slate-400">{t('common.tokenLabel')}</span>
          <input
            value={token}
            onChange={(e) => setToken(e.target.value)}
            placeholder={t('common.tokenPlaceholder')}
            className="w-44 bg-transparent font-mono text-slate-200 placeholder:text-slate-600 focus:outline-none"
          />
          {token ? (
            <span className="rounded-md bg-success/15 px-1.5 py-0.5 text-success">●</span>
          ) : (
            <span className="rounded-md bg-warning/15 px-1.5 py-0.5 text-warning">!</span>
          )}
        </div>
      </div>
    </header>
  );
}
