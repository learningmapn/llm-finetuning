import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../services/api';
import { useI18n } from '../contexts/LanguageContext.jsx';
import StatCard from '../components/StatCard.jsx';
import StatusBadge from '../components/StatusBadge.jsx';

export default function DashboardPage() {
  const { t } = useI18n();
  const [datasets, setDatasets] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [adapters, setAdapters] = useState([]);
  const [info, setInfo] = useState(null);
  const [err, setErr] = useState(null);

  useEffect(() => {
    Promise.all([api.listDatasets(), api.listJobs(), api.listAdapters(), api.systemInfo()])
      .then(([d, j, a, i]) => {
        setDatasets(d); setJobs(j); setAdapters(a); setInfo(i);
      })
      .catch((e) => setErr(e.message));
  }, []);

  const running = jobs.filter((j) => j.status === 'running' || j.status === 'queued').length;

  return (
    <div className="space-y-6 fade-in">
      {err && (
        <div className="panel-tight border-danger/40 bg-danger/10 px-4 py-3 text-sm text-danger">
          {err}
        </div>
      )}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
        <StatCard label={t('dashboard.stats.datasets')} value={datasets.length} hint={t('dashboard.stats.datasets.hint')} />
        <StatCard label={t('dashboard.stats.jobs')} value={jobs.length} hint={t('dashboard.stats.jobs.hint', { n: running })} accent="success" />
        <StatCard label={t('dashboard.stats.adapters')} value={adapters.length} hint={t('dashboard.stats.adapters.hint')} accent="warning" />
        <StatCard
          label={t('dashboard.stats.device')}
          value={info?.torch_device?.toUpperCase() || '?'}
          hint={info ? `${info.cuda_available ? 'CUDA' : info.mps_available ? 'MPS' : 'CPU'} · torch ${info.torch_version}` : ''}
        />
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <section className="panel p-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold tracking-tight text-white">{t('dashboard.recentJobs')}</h2>
            <Link to="/training" className="text-xs text-accent-300 hover:text-accent-200">{t('common.viewAll')}</Link>
          </div>
          <table className="w-full text-sm">
            <thead className="text-[11px] uppercase tracking-wider text-slate-500">
              <tr>
                <th className="py-2 text-left">{t('dashboard.col.name')}</th>
                <th className="text-left">{t('dashboard.col.model')}</th>
                <th>{t('dashboard.col.step')}</th>
                <th>{t('dashboard.col.loss')}</th>
                <th>{t('dashboard.col.status')}</th>
              </tr>
            </thead>
            <tbody>
              {jobs.slice(0, 6).map((j) => (
                <tr key={j.id} className="border-t border-white/5">
                  <td className="py-2">
                    <Link to={`/training/${j.id}`} className="text-slate-100 hover:text-accent-200">{j.name}</Link>
                  </td>
                  <td className="text-slate-400 font-mono text-xs">{j.base_model}</td>
                  <td className="text-center text-slate-300">{j.current_step}/{j.total_steps || '?'}</td>
                  <td className="text-center font-mono text-slate-300">
                    {j.latest_loss?.toFixed(4) ?? '—'}
                  </td>
                  <td className="text-center"><StatusBadge status={j.status} /></td>
                </tr>
              ))}
              {jobs.length === 0 && (
                <tr><td colSpan={5} className="py-6 text-center text-slate-500">{t('dashboard.empty.jobs')}</td></tr>
              )}
            </tbody>
          </table>
        </section>

        <section className="panel p-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold tracking-tight text-white">{t('dashboard.hardware')}</h2>
          </div>
          {info ? (
            <dl className="grid grid-cols-2 gap-y-2 text-sm">
              <dt className="text-slate-400">{t('dashboard.hw.platform')}</dt><dd className="text-slate-200">{info.platform}</dd>
              <dt className="text-slate-400">{t('dashboard.hw.python')}</dt><dd className="text-slate-200">{info.python_version}</dd>
              <dt className="text-slate-400">{t('dashboard.hw.torch')}</dt><dd className="text-slate-200">{info.torch_version}</dd>
              <dt className="text-slate-400">{t('dashboard.hw.cpu')}</dt><dd className="text-slate-200">{info.cpu_count} {t('dashboard.hw.cores')}</dd>
              <dt className="text-slate-400">{t('dashboard.hw.ram')}</dt><dd className="text-slate-200">{info.ram_total_gb} GB</dd>
              <dt className="text-slate-400">{t('dashboard.hw.cuda')}</dt><dd className="text-slate-200">{info.cuda_available ? t('dashboard.hw.yes') : t('dashboard.hw.no')}</dd>
              <dt className="text-slate-400">{t('dashboard.hw.mps')}</dt><dd className="text-slate-200">{info.mps_available ? t('dashboard.hw.yes') : t('dashboard.hw.no')}</dd>
              <dt className="text-slate-400">{t('dashboard.hw.bnb')}</dt><dd className="text-slate-200">{info.bnb_available ? t('dashboard.hw.yes') : t('dashboard.hw.no')}</dd>
              {info.gpus?.length > 0 && (
                <>
                  <dt className="text-slate-400">{t('dashboard.hw.gpu')}</dt>
                  <dd className="text-slate-200">{info.gpus.map((g) => `${g.name} (${g.total_memory_gb} GB)`).join(', ')}</dd>
                </>
              )}
            </dl>
          ) : (
            <div className="text-slate-500 text-sm">{t('common.loading')}</div>
          )}
        </section>
      </div>
    </div>
  );
}
