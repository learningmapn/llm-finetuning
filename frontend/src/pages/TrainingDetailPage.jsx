import { useEffect, useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api } from '../services/api';
import { useI18n } from '../contexts/LanguageContext.jsx';
import StatusBadge from '../components/StatusBadge.jsx';
import MetricChart from '../components/MetricChart.jsx';
import LogStream from '../components/LogStream.jsx';
import { useJobStream } from '../hooks/useJobStream';

export default function TrainingDetailPage() {
  const { t } = useI18n();
  const { id } = useParams();
  const [job, setJob] = useState(null);
  const [historyMetrics, setHistoryMetrics] = useState([]);
  const [historyLogs, setHistoryLogs] = useState([]);
  const { metrics: live, logs: liveLogs, status: liveStatus, connected } = useJobStream(id);

  useEffect(() => {
    api.getJob(id).then(setJob);
    api.getMetrics(id, 0).then(setHistoryMetrics);
    api.getLogs(id, 200).then(setHistoryLogs);
    const t = setInterval(() => api.getJob(id).then(setJob).catch(() => {}), 5000);
    return () => clearInterval(t);
  }, [id]);

  const allMetrics = useMemo(() => {
    const seen = new Map();
    [...historyMetrics, ...live].forEach((m) => {
      const k = m.step;
      if (k == null) return;
      seen.set(k, { ...(seen.get(k) || {}), ...m });
    });
    return [...seen.values()].sort((a, b) => a.step - b.step);
  }, [historyMetrics, live]);

  const allLogs = useMemo(() => {
    const seen = [];
    historyLogs.forEach((l) => seen.push(l));
    liveLogs.forEach((l) => seen.push(l));
    return seen;
  }, [historyLogs, liveLogs]);

  const cancel = async () => {
    try { await api.cancelJob(id); } catch (e) { alert(e.message); }
  };

  if (!job) return <div className="text-slate-400">{t('common.loading')}</div>;

  const stepProgress = job.total_steps > 0 ? Math.min(100, (job.current_step / job.total_steps) * 100) : 0;

  return (
    <div className="space-y-5 fade-in">
      <div className="panel p-5">
        <div className="flex items-start justify-between gap-4">
          <div>
            <div className="text-xs text-slate-400">Job #{job.id}</div>
            <h1 className="mt-1 text-xl font-semibold tracking-tight text-white">{job.name}</h1>
            <div className="mt-1 font-mono text-xs text-slate-500">{job.base_model}</div>
          </div>
          <div className="flex items-center gap-2">
            <StatusBadge status={liveStatus.status !== '?' ? liveStatus.status : job.status} />
            <span className={`badge ${connected ? 'border-success/40 text-success' : 'border-white/10 text-slate-400'}`}>
              <span className={`h-1.5 w-1.5 rounded-full ${connected ? 'bg-success animate-pulse' : 'bg-slate-500'}`} />
              {connected ? t('trainingDetail.connected') : t('trainingDetail.disconnected')}
            </span>
            {(job.status === 'running' || job.status === 'queued') && (
              <button className="btn-danger" onClick={cancel}>{t('trainingDetail.cancel')}</button>
            )}
            <Link to="/training" className="btn-ghost">{t('common.back')}</Link>
          </div>
        </div>

        <div className="mt-4 grid grid-cols-2 gap-4 md:grid-cols-4">
          <Stat label={t('trainingDetail.stats.step')} value={`${job.current_step}/${job.total_steps || '?'}`} />
          <Stat label={t('trainingDetail.stats.lossLatest')} value={job.latest_loss?.toFixed(4) ?? '—'} />
          <Stat label={t('trainingDetail.stats.evalLoss')} value={job.eval_loss?.toFixed(4) ?? '—'} />
          <Stat label={t('trainingDetail.stats.created')} value={new Date(job.created_at).toLocaleString()} />
        </div>

        <div className="mt-4 h-1 w-full overflow-hidden rounded-full bg-white/5">
          <div className="h-full bg-gradient-to-r from-accent-500 to-accent-300 transition-all" style={{ width: `${stepProgress}%` }} />
        </div>
        {job.error_message && (
          <div className="mt-4 panel-tight border-danger/40 bg-danger/10 px-4 py-3 text-sm text-danger">
            {job.error_message}
          </div>
        )}
      </div>

      <section className="panel p-5">
        <h2 className="text-sm font-semibold tracking-tight text-white">{t('trainingDetail.charts.loss')}</h2>
        <MetricChart
          data={allMetrics}
          series={[
            { key: 'loss', color: '#6a7eff' },
            { key: 'eval_loss', color: '#22c55e' },
          ]}
          height={260}
        />
      </section>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <section className="panel p-5">
          <h2 className="text-sm font-semibold tracking-tight text-white">{t('trainingDetail.charts.lr')}</h2>
          <MetricChart data={allMetrics} series={[{ key: 'lr', color: '#f59e0b' }]} height={200} />
        </section>
        <section className="panel p-5">
          <h2 className="text-sm font-semibold tracking-tight text-white">{t('trainingDetail.charts.gradNorm')}</h2>
          <MetricChart data={allMetrics} series={[{ key: 'grad_norm', color: '#a78bfa' }]} height={200} />
        </section>
      </div>

      <section>
        <LogStream logs={allLogs} height={320} />
      </section>

      <section className="panel p-5">
        <h2 className="text-sm font-semibold tracking-tight text-white">{t('trainingDetail.config')}</h2>
        <pre className="panel-tight mt-3 max-h-72 overflow-auto p-3 font-mono text-xs text-slate-300">
{JSON.stringify(job.config, null, 2)}
        </pre>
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
