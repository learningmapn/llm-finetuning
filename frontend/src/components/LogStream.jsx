import { useEffect, useRef } from 'react';
import clsx from 'clsx';
import { useI18n } from '../contexts/LanguageContext.jsx';

const colorByLevel = {
  info: 'text-slate-200',
  warning: 'text-warning',
  error: 'text-danger',
  debug: 'text-slate-500',
};

export default function LogStream({ logs = [], height = 260 }) {
  const ref = useRef(null);
  const { t } = useI18n();
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.scrollTop = el.scrollHeight;
  }, [logs]);

  return (
    <div
      ref={ref}
      className="panel-tight font-mono text-[12.5px] leading-relaxed"
      style={{ height, overflowY: 'auto' }}
    >
      <div className="border-b border-white/5 bg-ink-800/40 px-3 py-1.5 text-[10px] uppercase tracking-widest text-slate-500">
        {t('common.logsTitle')}
      </div>
      <div className="px-3 py-2">
        {logs.length === 0 && <div className="text-slate-500">{t('common.logsEmpty')}</div>}
        {logs.map((l, i) => (
          <div key={i} className="flex gap-2">
            <span className="shrink-0 text-slate-600">
              {new Date(l.ts || Date.now()).toLocaleTimeString()}
            </span>
            <span className={clsx('shrink-0 w-12 uppercase text-[10px] pt-1', colorByLevel[l.level] || 'text-slate-300')}>
              {l.level || 'info'}
            </span>
            <span className="whitespace-pre-wrap break-words text-slate-200">{l.message}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
