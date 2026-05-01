import { NavLink } from 'react-router-dom';
import clsx from 'clsx';
import { useI18n } from '../contexts/LanguageContext.jsx';

const items = [
  { to: '/', key: 'nav.dashboard', icon: '◧' },
  { to: '/datasets', key: 'nav.datasets', icon: '▤' },
  { to: '/training', key: 'nav.training', icon: '⚙' },
  { to: '/models', key: 'nav.models', icon: '◇' },
  { to: '/playground', key: 'nav.playground', icon: '✦' },
  { to: '/help', key: 'nav.help', icon: '?' },
];

export default function Sidebar() {
  const { t } = useI18n();
  return (
    <aside className="w-60 shrink-0 border-r border-white/5 bg-ink-950/40 backdrop-blur-xl">
      <div className="flex items-center gap-2.5 px-5 py-5">
        <div className="grid h-9 w-9 place-items-center rounded-xl bg-gradient-to-br from-accent-500 to-accent-700 text-white shadow-glow">
          <span className="font-mono text-lg">λ</span>
        </div>
        <div>
          <div className="text-sm font-semibold tracking-tight text-white">{t('app.title')}</div>
          <div className="text-[11px] text-slate-400">{t('app.subtitle')}</div>
        </div>
      </div>

      <nav className="mt-2 flex flex-col gap-1 px-3">
        {items.map((it) => (
          <NavLink
            key={it.to}
            to={it.to}
            end={it.to === '/'}
            className={({ isActive }) =>
              clsx(
                'group flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition',
                isActive
                  ? 'bg-accent-600/15 text-white shadow-inner shadow-accent-500/10'
                  : 'text-slate-400 hover:bg-white/5 hover:text-slate-100'
              )
            }
          >
            <span className="grid h-7 w-7 place-items-center rounded-md border border-white/5 bg-ink-800/60 font-mono text-xs">
              {it.icon}
            </span>
            <span>{t(it.key)}</span>
          </NavLink>
        ))}
      </nav>

      <div className="mt-auto px-5 py-5 text-[11px] text-slate-500">
        <div className="flex items-center gap-2">
          <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-success" />
          {t('common.connected')}
        </div>
        <div className="mt-1 font-mono">v0.1.0</div>
      </div>
    </aside>
  );
}
