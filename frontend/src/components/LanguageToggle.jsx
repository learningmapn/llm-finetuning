import clsx from 'clsx';
import { useI18n } from '../contexts/LanguageContext.jsx';

export default function LanguageToggle({ className = '' }) {
  const { lang, setLang } = useI18n();
  return (
    <div
      role="group"
      aria-label="language"
      className={clsx(
        'flex items-center gap-0.5 rounded-lg border border-white/10 bg-ink-800/60 p-0.5 text-xs',
        className
      )}
    >
      {['vi', 'en'].map((code) => (
        <button
          key={code}
          type="button"
          onClick={() => setLang(code)}
          className={clsx(
            'rounded-md px-2 py-1 font-mono uppercase transition',
            lang === code
              ? 'bg-accent-600/30 text-accent-100 shadow-inner shadow-accent-500/10'
              : 'text-slate-400 hover:bg-white/5 hover:text-slate-200'
          )}
          aria-pressed={lang === code}
        >
          {code}
        </button>
      ))}
    </div>
  );
}
