import { useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import clsx from 'clsx';
import { api } from '../services/api';
import { useI18n } from '../contexts/LanguageContext.jsx';
import Markdown from '../components/Markdown.jsx';

export default function HelpPage() {
  const { t, lang } = useI18n();
  const [params, setParams] = useSearchParams();
  const [items, setItems] = useState([]);
  const [active, setActive] = useState(params.get('slug') || 'user_guide');
  const [doc, setDoc] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);
  const [query, setQuery] = useState('');

  // Load list khi đổi lang
  useEffect(() => {
    api.listDocs(lang).then((d) => setItems(d.items)).catch((e) => setErr(e.message));
  }, [lang]);

  // Load nội dung khi đổi slug hoặc lang
  useEffect(() => {
    if (!active) return;
    setBusy(true); setErr(null);
    api.getDoc(active, lang)
      .then((d) => setDoc(d))
      .catch((e) => setErr(e.message))
      .finally(() => setBusy(false));
  }, [active, lang]);

  const filtered = useMemo(() => {
    if (!query.trim()) return items;
    const q = query.toLowerCase();
    return items.filter((i) => i.title.toLowerCase().includes(q) || i.slug.includes(q));
  }, [items, query]);

  const select = (slug) => {
    setActive(slug);
    setParams({ slug });
  };

  return (
    <div className="grid grid-cols-1 gap-5 lg:grid-cols-[260px_1fr] fade-in">
      {/* Sidebar */}
      <aside className="panel h-fit p-4">
        <input
          className="field mb-3"
          placeholder={t('help.searchPlaceholder')}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <nav className="flex flex-col gap-1">
          {filtered.map((it) => (
            <button
              key={it.slug}
              type="button"
              onClick={() => select(it.slug)}
              className={clsx(
                'group flex items-start gap-2.5 rounded-lg px-3 py-2 text-left text-sm transition',
                active === it.slug
                  ? 'bg-accent-600/15 text-white shadow-inner shadow-accent-500/10'
                  : 'text-slate-300 hover:bg-white/5 hover:text-slate-100'
              )}
            >
              <span className="grid h-7 w-7 shrink-0 place-items-center rounded-md border border-white/5 bg-ink-800/60 text-base">
                {it.icon}
              </span>
              <span className="flex-1">
                <div className="leading-tight">{it.title}</div>
                <div className="font-mono text-[10px] text-slate-500">{it.slug}</div>
              </span>
            </button>
          ))}
          {filtered.length === 0 && (
            <div className="px-3 py-6 text-center text-xs text-slate-500">{t('common.empty')}</div>
          )}
        </nav>
        <div className="mt-4 rounded-lg border border-white/5 bg-ink-800/40 p-3 text-[11px] text-slate-400">
          {t('help.fileSourceHint')}{' '}
          <code className="font-mono text-slate-300">docs/{lang === 'en' ? 'en/' : ''}</code>
        </div>
      </aside>

      {/* Content */}
      <section className="panel min-h-[60vh] p-6">
        {err && (
          <div className="panel-tight border-danger/40 bg-danger/10 px-4 py-3 text-sm text-danger">
            {err}
          </div>
        )}
        {busy && !doc && <div className="text-slate-400">{t('common.loading')}</div>}
        {doc && (
          <>
            <div className="mb-4 flex items-center justify-between gap-3 border-b border-white/5 pb-4">
              <div className="flex items-center gap-3">
                <div className="grid h-10 w-10 place-items-center rounded-xl bg-gradient-to-br from-accent-500/30 to-accent-700/10 text-xl">
                  {doc.icon}
                </div>
                <div>
                  <h1 className="text-lg font-semibold tracking-tight text-white">{doc.title}</h1>
                  <p className="text-[11px] text-slate-500">
                    {t('help.lang')}:&nbsp;
                    <span className="font-mono uppercase text-slate-300">{doc.lang}</span>
                    {doc.lang !== doc.requested_lang && (
                      <span className="ml-2 rounded-md bg-warning/15 px-1.5 py-0.5 text-warning">
                        {t('help.fallback')}
                      </span>
                    )}
                  </p>
                </div>
              </div>
              <div className="text-[10px] text-slate-500">
                {t('help.langs')}: {doc.available_langs.map((l) => l.toUpperCase()).join(' · ')}
              </div>
            </div>
            <Markdown content={doc.content} />
          </>
        )}
      </section>
    </div>
  );
}
