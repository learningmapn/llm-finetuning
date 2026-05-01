import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api } from '../services/api';
import { useI18n } from '../contexts/LanguageContext.jsx';

export default function DatasetDetailPage() {
  const { t } = useI18n();
  const { id } = useParams();
  const [ds, setDs] = useState(null);
  const [versions, setVersions] = useState([]);
  const [preview, setPreview] = useState([]);
  const [err, setErr] = useState(null);
  const [busy, setBusy] = useState(false);

  const [proc, setProc] = useState({
    tokenizer_id: 'Qwen/Qwen2.5-1.5B-Instruct',
    max_length: 2048,
    eval_ratio: 0.05,
  });

  const load = () => {
    Promise.all([api.getDataset(id), api.listVersions(id), api.previewDataset(id, 5)])
      .then(([d, v, p]) => { setDs(d); setVersions(v); setPreview(p.rows || []); })
      .catch((e) => setErr(e.message));
  };
  useEffect(() => { load(); }, [id]);

  const startProcess = async () => {
    setBusy(true); setErr(null);
    try {
      await api.processDataset(id, proc);
      await load();
    } catch (e) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  if (!ds) return <div className="text-slate-400">{t('common.loading')}</div>;

  return (
    <div className="space-y-5 fade-in">
      <div className="panel p-5">
        <div className="flex items-start justify-between">
          <div>
            <div className="text-xs text-slate-400">Dataset #{ds.id}</div>
            <h1 className="mt-1 text-xl font-semibold tracking-tight text-white">{ds.name}</h1>
            <div className="mt-1 text-xs text-slate-500 font-mono">{ds.source_path}</div>
            {ds.notes && <p className="mt-2 max-w-2xl text-sm text-slate-300">{ds.notes}</p>}
          </div>
          <Link to="/datasets" className="btn-ghost">{t('datasetDetail.back')}</Link>
        </div>
        <div className="mt-4 grid grid-cols-2 gap-4 md:grid-cols-4">
          <Stat label={t('datasetDetail.stats.format')} value={ds.format} />
          <Stat label={t('datasetDetail.stats.samples')} value={ds.num_samples} />
          <Stat label={t('datasetDetail.stats.tokens')} value={ds.stats?.estimated_total_tokens?.toLocaleString?.() ?? '—'} />
          <Stat label={t('datasetDetail.stats.duplicates')} value={ds.stats?.duplicates ?? 0} />
        </div>
      </div>

      <section className="panel p-5">
        <h2 className="text-sm font-semibold tracking-tight text-white">{t('datasetDetail.process.title')}</h2>
        <p className="mt-1 text-xs text-slate-400">{t('datasetDetail.process.desc')}</p>
        <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-3">
          <div>
            <label className="label">{t('datasetDetail.tokenizer')}</label>
            <input className="field mt-1 font-mono" value={proc.tokenizer_id}
                   onChange={(e) => setProc({ ...proc, tokenizer_id: e.target.value })} />
          </div>
          <div>
            <label className="label">{t('datasetDetail.maxLen')}</label>
            <input type="number" className="field mt-1 font-mono" value={proc.max_length}
                   onChange={(e) => setProc({ ...proc, max_length: +e.target.value })} />
          </div>
          <div>
            <label className="label">{t('datasetDetail.evalRatio')}</label>
            <input type="number" step="0.01" className="field mt-1 font-mono" value={proc.eval_ratio}
                   onChange={(e) => setProc({ ...proc, eval_ratio: +e.target.value })} />
          </div>
        </div>
        <div className="mt-4 flex justify-end">
          <button className="btn-primary" onClick={startProcess} disabled={busy}>
            {busy ? t('common.processing') : t('common.start')}
          </button>
        </div>
        {err && <p className="mt-3 text-sm text-danger">{err}</p>}
      </section>

      <section className="panel p-5">
        <h2 className="text-sm font-semibold tracking-tight text-white">{t('datasetDetail.versions')}</h2>
        <table className="mt-3 w-full text-sm">
          <thead className="text-[11px] uppercase tracking-wider text-slate-500">
            <tr>
              <th className="py-2 text-left">#</th>
              <th className="text-left">Tokenizer</th>
              <th className="text-right">{t('datasetDetail.versions.maxLen')}</th>
              <th className="text-right">{t('datasetDetail.versions.train')}</th>
              <th className="text-right">{t('datasetDetail.versions.eval')}</th>
              <th className="text-left">{t('common.created')}</th>
            </tr>
          </thead>
          <tbody>
            {versions.map((v) => (
              <tr key={v.id} className="border-t border-white/5">
                <td className="py-2 font-mono text-slate-400">{v.id}</td>
                <td className="font-mono text-xs text-slate-300">{v.tokenizer_id}</td>
                <td className="text-right text-slate-300">{v.max_length}</td>
                <td className="text-right text-slate-300">{v.num_train}</td>
                <td className="text-right text-slate-300">{v.num_eval}</td>
                <td className="text-slate-500 text-xs">{new Date(v.created_at).toLocaleString()}</td>
              </tr>
            ))}
            {versions.length === 0 && (
              <tr><td colSpan={6} className="py-6 text-center text-slate-500">{t('datasetDetail.versions.empty')}</td></tr>
            )}
          </tbody>
        </table>
      </section>

      <section className="panel p-5">
        <h2 className="text-sm font-semibold tracking-tight text-white">{t('datasetDetail.preview')}</h2>
        <div className="mt-3 space-y-3">
          {preview.map((p, i) => (
            <pre key={i} className="panel-tight max-h-44 overflow-auto p-3 text-[12px] font-mono text-slate-300">
{JSON.stringify(p, null, 2)}
            </pre>
          ))}
        </div>
      </section>
    </div>
  );
}

function Stat({ label, value }) {
  return (
    <div className="rounded-lg border border-white/5 bg-ink-800/50 px-3 py-2">
      <div className="label">{label}</div>
      <div className="mt-1 font-mono text-base text-white">{value}</div>
    </div>
  );
}
