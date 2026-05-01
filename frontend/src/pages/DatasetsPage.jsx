import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../services/api';
import { useI18n } from '../contexts/LanguageContext.jsx';
import StatusBadge from '../components/StatusBadge.jsx';

export default function DatasetsPage() {
  const { t } = useI18n();
  const [items, setItems] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);
  const [form, setForm] = useState({ name: '', format: 'alpaca', notes: '' });
  const fileRef = useRef(null);

  const load = () => api.listDatasets().then(setItems).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);

  const submit = async (e) => {
    e.preventDefault();
    if (!fileRef.current?.files?.[0]) {
      setErr(t('datasets.fileRequired'));
      return;
    }
    setBusy(true); setErr(null);
    try {
      await api.uploadDataset({
        name: form.name,
        format: form.format,
        notes: form.notes,
        file: fileRef.current.files[0],
      });
      setShowForm(false);
      setForm({ name: '', format: 'alpaca', notes: '' });
      if (fileRef.current) fileRef.current.value = '';
      await load();
    } catch (e) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5 fade-in">
      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-400">{t('datasets.intro')}</p>
        <button className="btn-primary" onClick={() => setShowForm((v) => !v)}>
          {showForm ? t('common.close') : t('datasets.new')}
        </button>
      </div>

      {err && (
        <div className="panel-tight border-danger/40 bg-danger/10 px-4 py-3 text-sm text-danger">{err}</div>
      )}

      {showForm && (
        <form onSubmit={submit} className="panel grid grid-cols-1 gap-4 p-5 md:grid-cols-3 fade-in">
          <div>
            <label className="label">{t('common.name')}</label>
            <input className="field mt-1" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
          </div>
          <div>
            <label className="label">{t('common.format')}</label>
            <select className="field mt-1" value={form.format} onChange={(e) => setForm({ ...form, format: e.target.value })}>
              <option value="alpaca">alpaca</option>
              <option value="sharegpt">sharegpt</option>
              <option value="chatml">chatml</option>
              <option value="freeform_jsonl">freeform_jsonl</option>
            </select>
          </div>
          <div>
            <label className="label">{t('datasets.fileLabel')}</label>
            <input ref={fileRef} type="file" accept=".json,.jsonl,.ndjson,.csv,.tsv" className="field mt-1" required />
          </div>
          <div className="md:col-span-3">
            <label className="label">{t('common.note')}</label>
            <textarea className="field mt-1" rows={2} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
          </div>
          <div className="md:col-span-3 flex justify-end gap-2">
            <button type="button" className="btn-ghost" onClick={() => setShowForm(false)} disabled={busy}>{t('common.cancel')}</button>
            <button className="btn-primary" disabled={busy}>{busy ? t('common.uploading') : t('common.start')}</button>
          </div>
        </form>
      )}

      <div className="panel">
        <table className="w-full text-sm">
          <thead className="text-[11px] uppercase tracking-wider text-slate-500">
            <tr>
              <th className="px-4 py-3 text-left">{t('datasets.col.id')}</th>
              <th className="px-4 py-3 text-left">{t('datasets.col.name')}</th>
              <th className="px-4 py-3 text-left">{t('datasets.col.format')}</th>
              <th className="px-4 py-3 text-right">{t('datasets.col.samples')}</th>
              <th className="px-4 py-3 text-right">{t('datasets.col.tokens')}</th>
              <th className="px-4 py-3 text-center">{t('datasets.col.status')}</th>
              <th className="px-4 py-3" />
            </tr>
          </thead>
          <tbody>
            {items.map((d) => (
              <tr key={d.id} className="border-t border-white/5">
                <td className="px-4 py-3 font-mono text-slate-400">{d.id}</td>
                <td className="px-4 py-3">
                  <Link to={`/datasets/${d.id}`} className="text-slate-100 hover:text-accent-200">{d.name}</Link>
                  {d.notes && <div className="text-xs text-slate-500">{d.notes}</div>}
                </td>
                <td className="px-4 py-3 text-slate-300 font-mono text-xs">{d.format}</td>
                <td className="px-4 py-3 text-right text-slate-200 font-mono">{d.num_samples}</td>
                <td className="px-4 py-3 text-right text-slate-400 font-mono text-xs">
                  {d.stats?.estimated_total_tokens?.toLocaleString?.() ?? '—'}
                </td>
                <td className="px-4 py-3 text-center"><StatusBadge status={d.status} /></td>
                <td className="px-4 py-3 text-right">
                  <Link className="btn-ghost" to={`/datasets/${d.id}`}>{t('common.openArrow')}</Link>
                </td>
              </tr>
            ))}
            {items.length === 0 && (
              <tr><td colSpan={7} className="py-10 text-center text-slate-500">{t('datasets.empty')}</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
