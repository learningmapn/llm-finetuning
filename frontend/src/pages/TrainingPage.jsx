import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api } from '../services/api';
import { useI18n } from '../contexts/LanguageContext.jsx';
import StatusBadge from '../components/StatusBadge.jsx';
import HelpTip from '../components/HelpTip.jsx';

export default function TrainingPage() {
  const { t } = useI18n();
  const [items, setItems] = useState([]);
  const [datasets, setDatasets] = useState([]);
  const [versions, setVersions] = useState([]);
  const [sysInfo, setSysInfo] = useState(null);
  const [showForm, setShowForm] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);
  const navigate = useNavigate();

  const [form, setForm] = useState({
    name: '',
    base_model: 'Qwen/Qwen2.5-1.5B-Instruct',
    dataset_id: '',
    dataset_version_id: '',
    device: 'auto',
    lora: { r: 16, alpha: 32, dropout: 0.05 },
    training: {
      num_train_epochs: 3,
      learning_rate: 2e-4,
      per_device_train_batch_size: 1,
      gradient_accumulation_steps: 16,
      max_seq_length: 2048,
      packing: true,
      gradient_checkpointing: true,
      bf16: true,
      eval_steps: 50,
      save_steps: 100,
      logging_steps: 5,
      max_steps: -1,
    },
    quantization: { load_in_4bit: false },
    notes: '',
  });

  const load = () =>
    Promise.all([api.listJobs(), api.listDatasets(), api.systemInfo()])
      .then(([j, d, s]) => { setItems(j); setDatasets(d); setSysInfo(s); })
      .catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);

  // Khi dò xong info, đặt mặc định bf16 / 4bit hợp lý theo device khả dụng
  useEffect(() => {
    if (!sysInfo) return;
    setForm((p) => ({
      ...p,
      training: {
        ...p.training,
        bf16: sysInfo.cuda_available ? p.training.bf16 : false,
      },
      quantization: {
        ...p.quantization,
        load_in_4bit: sysInfo.cuda_available && sysInfo.bnb_available
          ? p.quantization.load_in_4bit
          : false,
      },
    }));
  }, [sysInfo]);

  const deviceOptions = useMemo(() => {
    const opts = [{ value: 'auto', label: t('training.form.deviceAuto') }];
    if (!sysInfo) return opts;
    if (sysInfo.cuda_available && Array.isArray(sysInfo.gpus)) {
      sysInfo.gpus.forEach((g) => {
        opts.push({
          value: `cuda:${g.index}`,
          label: `CUDA:${g.index} — ${g.name} (${g.total_memory_gb} GB)`,
        });
      });
    }
    if (sysInfo.mps_available) {
      opts.push({ value: 'mps', label: t('training.form.deviceMps') });
    }
    opts.push({ value: 'cpu', label: t('training.form.deviceCpu') });
    return opts;
  }, [sysInfo, t]);

  useEffect(() => {
    if (form.dataset_id) api.listVersions(form.dataset_id).then(setVersions);
    else setVersions([]);
  }, [form.dataset_id]);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setErr(null);
    try {
      const payload = {
        name: form.name,
        base_model: form.base_model,
        dataset_version_id: +form.dataset_version_id,
        device: form.device,
        lora: form.lora,
        training: form.training,
        quantization: form.quantization,
        notes: form.notes,
      };
      const job = await api.createJob(payload);
      navigate(`/training/${job.id}`);
    } catch (e) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  const upd = (path, value) => {
    setForm((prev) => {
      const c = structuredClone(prev);
      const parts = path.split('.');
      let cur = c;
      for (let i = 0; i < parts.length - 1; i++) cur = cur[parts[i]];
      cur[parts.at(-1)] = value;
      return c;
    });
  };

  return (
    <div className="space-y-5 fade-in">
      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-400">{t('training.intro')}</p>
        <button className="btn-primary" onClick={() => setShowForm((v) => !v)}>
          {showForm ? t('common.close') : t('training.new')}
        </button>
      </div>

      {err && <div className="panel-tight border-danger/40 bg-danger/10 px-4 py-3 text-sm text-danger">{err}</div>}

      {showForm && (
        <form onSubmit={submit} className="panel grid grid-cols-1 gap-4 p-5 md:grid-cols-3 fade-in">
          <Field label={t('training.form.name')}>
            <input className="field" required value={form.name} onChange={(e) => upd('name', e.target.value)} />
          </Field>
          <Field label={t('training.form.baseModel')} tip={t('tip.baseModel')}>
            <select className="field font-mono" value={form.base_model} onChange={(e) => upd('base_model', e.target.value)}>
              <option>Qwen/Qwen2.5-1.5B-Instruct</option>
              <option>Qwen/Qwen2.5-3B-Instruct</option>
            </select>
          </Field>
          <Field label={t('training.form.dataset')} tip={t('tip.dataset')}>
            <select className="field" value={form.dataset_id} onChange={(e) => upd('dataset_id', e.target.value)}>
              <option value="">{t('training.form.choose')}</option>
              {datasets.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
            </select>
          </Field>
          <Field label={t('training.form.version')} tip={t('tip.version')}>
            <select className="field" required value={form.dataset_version_id} onChange={(e) => upd('dataset_version_id', e.target.value)}>
              <option value="">{t('training.form.choose')}</option>
              {versions.map((v) => (
                <option key={v.id} value={v.id}>v{v.id} — {v.tokenizer_id} (max={v.max_length})</option>
              ))}
            </select>
          </Field>
          <Field label={t('training.form.device')} tip={t('tip.device')}>
            <select
              className="field font-mono"
              value={form.device}
              onChange={(e) => upd('device', e.target.value)}
              disabled={!sysInfo}
            >
              {!sysInfo && <option>{t('training.form.deviceLoading')}</option>}
              {deviceOptions.map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </select>
          </Field>
          <Field label={t('training.form.loraR')} tip={t('tip.loraR')}><Num value={form.lora.r} onChange={(v) => upd('lora.r', v)} /></Field>
          <Field label={t('training.form.loraAlpha')} tip={t('tip.loraAlpha')}><Num value={form.lora.alpha} onChange={(v) => upd('lora.alpha', v)} /></Field>

          <Field label={t('training.form.epochs')} tip={t('tip.epochs')}><Num step="0.1" value={form.training.num_train_epochs} onChange={(v) => upd('training.num_train_epochs', v)} /></Field>
          <Field label={t('training.form.lr')} tip={t('tip.lr')}><Num step="1e-5" value={form.training.learning_rate} onChange={(v) => upd('training.learning_rate', v)} /></Field>
          <Field label={t('training.form.maxSteps')} tip={t('tip.maxSteps')}><Num value={form.training.max_steps} onChange={(v) => upd('training.max_steps', v)} /></Field>

          <Field label={t('training.form.batch')} tip={t('tip.batch')}><Num value={form.training.per_device_train_batch_size} onChange={(v) => upd('training.per_device_train_batch_size', v)} /></Field>
          <Field label={t('training.form.gradAccum')} tip={t('tip.gradAccum')}><Num value={form.training.gradient_accumulation_steps} onChange={(v) => upd('training.gradient_accumulation_steps', v)} /></Field>
          <Field label={t('training.form.maxSeq')} tip={t('tip.maxSeq')}><Num value={form.training.max_seq_length} onChange={(v) => upd('training.max_seq_length', v)} /></Field>

          <Toggle label={t('training.form.q4bit')} tip={t('tip.q4bit')} checked={form.quantization.load_in_4bit} onChange={(v) => upd('quantization.load_in_4bit', v)} />
          <Toggle label={t('training.form.gradCheckpoint')} tip={t('tip.gradCheckpoint')} checked={form.training.gradient_checkpointing} onChange={(v) => upd('training.gradient_checkpointing', v)} />
          <Toggle label={t('training.form.packing')} tip={t('tip.packing')} checked={form.training.packing} onChange={(v) => upd('training.packing', v)} />
          <Toggle label={t('training.form.bf16')} tip={t('tip.bf16')} checked={form.training.bf16} onChange={(v) => upd('training.bf16', v)} />

          <Field label={t('training.form.evalSteps')} tip={t('tip.evalSteps')}><Num value={form.training.eval_steps} onChange={(v) => upd('training.eval_steps', v)} /></Field>
          <Field label={t('training.form.saveSteps')} tip={t('tip.saveSteps')}><Num value={form.training.save_steps} onChange={(v) => upd('training.save_steps', v)} /></Field>
          <Field label={t('training.form.logSteps')} tip={t('tip.logSteps')}><Num value={form.training.logging_steps} onChange={(v) => upd('training.logging_steps', v)} /></Field>

          <div className="md:col-span-3">
            <label className="label">{t('training.form.note')}</label>
            <textarea className="field mt-1" rows={2} value={form.notes} onChange={(e) => upd('notes', e.target.value)} />
          </div>
          <div className="md:col-span-3 flex justify-end gap-2">
            <button type="button" className="btn-ghost" onClick={() => setShowForm(false)} disabled={busy}>{t('common.cancel')}</button>
            <button className="btn-primary" disabled={busy}>{busy ? t('common.creating') : t('training.form.start')}</button>
          </div>
        </form>
      )}

      <div className="panel">
        <table className="w-full text-sm">
          <thead className="text-[11px] uppercase tracking-wider text-slate-500">
            <tr>
              <th className="px-4 py-3 text-left">{t('training.col.id')}</th>
              <th className="px-4 py-3 text-left">{t('training.col.name')}</th>
              <th className="px-4 py-3 text-left">{t('training.col.base')}</th>
              <th className="px-4 py-3 text-right">{t('training.col.step')}</th>
              <th className="px-4 py-3 text-right">{t('training.col.loss')}</th>
              <th className="px-4 py-3 text-right">{t('training.col.eval')}</th>
              <th className="px-4 py-3 text-center">{t('training.col.status')}</th>
              <th className="px-4 py-3" />
            </tr>
          </thead>
          <tbody>
            {items.map((j) => (
              <tr key={j.id} className="border-t border-white/5">
                <td className="px-4 py-3 font-mono text-slate-400">{j.id}</td>
                <td className="px-4 py-3">
                  <Link className="text-slate-100 hover:text-accent-200" to={`/training/${j.id}`}>{j.name}</Link>
                </td>
                <td className="px-4 py-3 font-mono text-xs text-slate-400">{j.base_model}</td>
                <td className="px-4 py-3 text-right text-slate-300 font-mono">{j.current_step}/{j.total_steps || '?'}</td>
                <td className="px-4 py-3 text-right text-slate-300 font-mono">{j.latest_loss?.toFixed(4) ?? '—'}</td>
                <td className="px-4 py-3 text-right text-slate-300 font-mono">{j.eval_loss?.toFixed(4) ?? '—'}</td>
                <td className="px-4 py-3 text-center"><StatusBadge status={j.status} /></td>
                <td className="px-4 py-3 text-right"><Link className="btn-ghost" to={`/training/${j.id}`}>{t('common.openArrow')}</Link></td>
              </tr>
            ))}
            {items.length === 0 && (
              <tr><td colSpan={8} className="py-10 text-center text-slate-500">{t('training.empty')}</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function Field({ label, tip, children }) {
  return (
    <div>
      <label className="label inline-flex items-center">
        <span>{label}</span>
        {tip && <HelpTip text={tip} />}
      </label>
      <div className="mt-1">{children}</div>
    </div>
  );
}
function Num({ value, onChange, step = '1' }) {
  return <input type="number" step={step} className="field font-mono" value={value} onChange={(e) => onChange(+e.target.value)} />;
}
function Toggle({ label, tip, checked, onChange }) {
  return (
    <label className="flex cursor-pointer items-center justify-between rounded-lg border border-white/10 bg-ink-800/40 px-3 py-2.5 text-sm text-slate-200">
      <span className="inline-flex items-center">
        {label}
        {tip && <HelpTip text={tip} />}
      </span>
      <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} className="h-4 w-4 accent-accent-500" />
    </label>
  );
}
