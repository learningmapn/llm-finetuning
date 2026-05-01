import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { api } from '../services/api';
import { useI18n } from '../contexts/LanguageContext.jsx';

export default function PlaygroundPage() {
  const { t, lang } = useI18n();
  const [params, setParams] = useSearchParams();
  const [adapters, setAdapters] = useState([]);
  const [adapterId, setAdapterId] = useState(params.get('adapter') || '');
  const [system, setSystem] = useState(
    lang === 'vi'
      ? 'Bạn là trợ lý hữu ích, trả lời ngắn gọn, súc tích.'
      : 'You are a helpful assistant. Be concise.'
  );
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [gen, setGen] = useState({ temperature: 0.7, top_p: 0.9, max_new_tokens: 256, repetition_penalty: 1.05 });
  const [err, setErr] = useState(null);

  useEffect(() => { api.listAdapters().then(setAdapters); }, []);

  const send = async () => {
    if (!adapterId) { setErr(t('playground.error.noAdapter')); return; }
    if (!input.trim()) return;
    const next = [...messages, { role: 'user', content: input }];
    setMessages(next);
    setInput('');
    setBusy(true); setErr(null);
    try {
      const body = {
        messages: [{ role: 'system', content: system }, ...next],
        generation: gen,
      };
      const out = await api.infer(adapterId, body);
      setMessages([...next, { role: 'assistant', content: out.response }]);
    } catch (e) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="grid grid-cols-1 gap-5 lg:grid-cols-[1fr_300px] fade-in">
      <section className="panel flex flex-col p-5" style={{ minHeight: '70vh' }}>
        <div className="mb-3 flex items-center gap-2">
          <select className="field max-w-xs" value={adapterId}
                  onChange={(e) => { setAdapterId(e.target.value); setParams({ adapter: e.target.value }); }}>
            <option value="">{t('playground.choose')}</option>
            {adapters.map((a) => (
              <option key={a.id} value={a.id}>#{a.id} {a.name} ({a.base_model})</option>
            ))}
          </select>
          <button className="btn-ghost" onClick={() => setMessages([])}>{t('common.reset')}</button>
        </div>

        <div className="mb-3">
          <label className="label">{t('playground.system')}</label>
          <textarea className="field mt-1" rows={2} value={system} onChange={(e) => setSystem(e.target.value)} />
        </div>

        <div className="flex-1 space-y-3 overflow-y-auto rounded-xl border border-white/5 bg-ink-950/40 p-4">
          {messages.length === 0 && <div className="text-sm text-slate-500">{t('playground.start')}</div>}
          {messages.map((m, i) => (
            <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[78%] whitespace-pre-wrap rounded-2xl px-4 py-2.5 text-sm ${
                m.role === 'user'
                  ? 'bg-gradient-to-r from-accent-600 to-accent-500 text-white shadow-glow'
                  : 'border border-white/10 bg-ink-800/70 text-slate-100'
              }`}>
                {m.content}
              </div>
            </div>
          ))}
        </div>

        {err && <div className="mt-3 panel-tight border-danger/40 bg-danger/10 px-4 py-2 text-sm text-danger">{err}</div>}

        <div className="mt-3 flex gap-2">
          <input className="field flex-1" placeholder={t('playground.placeholder')} value={input}
                 onChange={(e) => setInput(e.target.value)}
                 onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(); } }} />
          <button className="btn-primary" onClick={send} disabled={busy}>
            {busy ? '⏳' : t('common.send')}
          </button>
        </div>
      </section>

      <aside className="panel p-5">
        <h3 className="text-sm font-semibold tracking-tight text-white">{t('playground.gen')}</h3>
        <div className="mt-3 space-y-3 text-sm">
          <Slider label={t('playground.gen.temperature')} value={gen.temperature} min={0} max={1.5} step={0.05}
                  onChange={(v) => setGen({ ...gen, temperature: v })} />
          <Slider label={t('playground.gen.topP')} value={gen.top_p} min={0} max={1} step={0.05}
                  onChange={(v) => setGen({ ...gen, top_p: v })} />
          <NumberRow label={t('playground.gen.maxNew')} value={gen.max_new_tokens} onChange={(v) => setGen({ ...gen, max_new_tokens: v })} />
          <Slider label={t('playground.gen.repPenalty')} value={gen.repetition_penalty} min={1} max={1.5} step={0.01}
                  onChange={(v) => setGen({ ...gen, repetition_penalty: v })} />
        </div>
      </aside>
    </div>
  );
}

function Slider({ label, value, min, max, step, onChange }) {
  return (
    <div>
      <div className="flex items-center justify-between text-xs text-slate-400">
        <span>{label}</span>
        <span className="font-mono text-slate-200">{value}</span>
      </div>
      <input type="range" className="mt-1 w-full accent-accent-500" min={min} max={max} step={step}
             value={value} onChange={(e) => onChange(+e.target.value)} />
    </div>
  );
}

function NumberRow({ label, value, onChange }) {
  return (
    <div>
      <div className="text-xs text-slate-400">{label}</div>
      <input type="number" className="field mt-1 font-mono" value={value} onChange={(e) => onChange(+e.target.value)} />
    </div>
  );
}
