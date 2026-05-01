import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../services/api';
import { useI18n } from '../contexts/LanguageContext.jsx';

export default function ModelsPage() {
  const { t } = useI18n();
  const [items, setItems] = useState([]);
  const [err, setErr] = useState(null);

  const load = () => api.listAdapters().then(setItems).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);

  return (
    <div className="space-y-5 fade-in">
      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-400">{t('models.intro')}</p>
      </div>
      {err && <div className="panel-tight border-danger/40 bg-danger/10 px-4 py-3 text-sm text-danger">{err}</div>}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
        {items.map((a) => (
          <div key={a.id} className="panel p-5">
            <div className="flex items-center justify-between">
              <div className="text-xs text-slate-400">Adapter #{a.id}</div>
              <div className="text-[10px] uppercase tracking-widest text-slate-500">{(a.size_bytes / 1024 / 1024).toFixed(1)} MB</div>
            </div>
            <h3 className="mt-1 text-base font-semibold tracking-tight text-white">{a.name}</h3>
            <div className="mt-1 font-mono text-xs text-slate-500">{a.base_model}</div>
            <dl className="mt-4 grid grid-cols-2 gap-y-1.5 text-xs">
              <dt className="text-slate-500">{t('models.evalLoss')}</dt><dd className="font-mono text-slate-200">{a.eval_loss?.toFixed(4) ?? '—'}</dd>
              <dt className="text-slate-500">{t('models.job')}</dt><dd className="font-mono text-slate-200">{a.job_id ?? '—'}</dd>
              <dt className="text-slate-500">{t('models.created')}</dt><dd className="text-slate-300">{new Date(a.created_at).toLocaleString()}</dd>
            </dl>
            <div className="mt-4 flex gap-2">
              <Link className="btn-primary" to={`/playground?adapter=${a.id}`}>{t('models.toPlayground')}</Link>
              <button className="btn-ghost" onClick={() => api.archiveAdapter(a.id).then(load)}>{t('common.archive')}</button>
            </div>
          </div>
        ))}
        {items.length === 0 && (
          <div className="panel col-span-full p-10 text-center text-slate-500">{t('models.empty')}</div>
        )}
      </div>
    </div>
  );
}
