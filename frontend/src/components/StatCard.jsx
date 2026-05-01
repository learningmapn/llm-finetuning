export default function StatCard({ label, value, hint, accent = 'accent' }) {
  const accentMap = {
    accent: 'from-accent-500/30 to-accent-700/0',
    success: 'from-success/30 to-success/0',
    warning: 'from-warning/30 to-warning/0',
    danger: 'from-danger/30 to-danger/0',
  };
  return (
    <div className="panel relative overflow-hidden p-5">
      <div className={`absolute inset-x-0 top-0 h-px bg-gradient-to-r ${accentMap[accent]}`} />
      <div className="label">{label}</div>
      <div className="mt-2 flex items-baseline gap-2">
        <span className="stat-num">{value}</span>
        {hint && <span className="text-xs text-slate-400">{hint}</span>}
      </div>
    </div>
  );
}
