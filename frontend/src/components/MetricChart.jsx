import { useMemo } from 'react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  Legend,
} from 'recharts';

export default function MetricChart({ data = [], series = [], height = 240 }) {
  const merged = useMemo(() => {
    const byStep = new Map();
    for (const d of data) {
      const step = d.step;
      if (step == null) continue;
      const cur = byStep.get(step) || { step };
      Object.assign(cur, d);
      byStep.set(step, cur);
    }
    return [...byStep.values()].sort((a, b) => a.step - b.step);
  }, [data]);

  return (
    <div style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={merged} margin={{ top: 10, right: 18, left: 0, bottom: 0 }}>
          <CartesianGrid stroke="rgba(255,255,255,0.04)" vertical={false} />
          <XAxis
            dataKey="step"
            tick={{ fill: '#94a3b8', fontSize: 11 }}
            stroke="rgba(255,255,255,0.08)"
          />
          <YAxis
            tick={{ fill: '#94a3b8', fontSize: 11 }}
            stroke="rgba(255,255,255,0.08)"
            domain={['auto', 'auto']}
          />
          <Tooltip
            contentStyle={{
              background: '#0b0d18',
              border: '1px solid rgba(255,255,255,0.08)',
              borderRadius: 8,
              fontSize: 12,
            }}
            labelStyle={{ color: '#94a3b8' }}
          />
          <Legend wrapperStyle={{ fontSize: 11, color: '#94a3b8' }} />
          {series.map((s) => (
            <Line
              key={s.key}
              type="monotone"
              dataKey={s.key}
              stroke={s.color}
              strokeWidth={1.6}
              dot={false}
              isAnimationActive={false}
              connectNulls
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
