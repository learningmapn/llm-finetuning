import clsx from 'clsx';

const map = {
  queued: 'border-slate-500/30 bg-slate-500/10 text-slate-300',
  running: 'border-accent-500/40 bg-accent-500/15 text-accent-200',
  completed: 'border-success/40 bg-success/15 text-success',
  failed: 'border-danger/40 bg-danger/15 text-danger',
  cancelling: 'border-warning/40 bg-warning/15 text-warning',
  cancelled: 'border-warning/40 bg-warning/15 text-warning',
  ready: 'border-success/40 bg-success/10 text-success',
};

export default function StatusBadge({ status }) {
  const cls = map[status] || 'border-white/10 bg-white/5 text-slate-300';
  const dot =
    status === 'running'
      ? 'bg-accent-300 animate-pulse'
      : status === 'completed'
      ? 'bg-success'
      : status === 'failed'
      ? 'bg-danger'
      : 'bg-slate-400';
  return (
    <span className={clsx('badge', cls)}>
      <span className={clsx('h-1.5 w-1.5 rounded-full', dot)} />
      {status || 'unknown'}
    </span>
  );
}
