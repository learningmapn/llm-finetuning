import { useEffect, useRef, useState } from 'react';
import { wsUrl } from '../services/api';

export function useJobStream(jobId) {
  const [metrics, setMetrics] = useState([]); // {step, loss, lr, grad_norm, eval_loss?}
  const [logs, setLogs] = useState([]); // {ts, level, message}
  const [status, setStatus] = useState({ status: '?', current_step: 0, total_steps: 0 });
  const [connected, setConnected] = useState(false);
  const wsRef = useRef(null);

  useEffect(() => {
    if (!jobId) return;
    let alive = true;

    const open = () => {
      const ws = new WebSocket(wsUrl(jobId));
      wsRef.current = ws;
      ws.onopen = () => alive && setConnected(true);
      ws.onclose = () => alive && setConnected(false);
      ws.onmessage = (e) => {
        try {
          const ev = JSON.parse(e.data);
          if (ev.type === 'metric') {
            setMetrics((prev) => [...prev.slice(-999), ev]);
          } else if (ev.type === 'eval') {
            setMetrics((prev) => [...prev, { step: ev.step, eval_loss: ev.eval_loss }]);
          } else if (ev.type === 'log') {
            setLogs((prev) => [...prev.slice(-499), ev]);
          } else if (ev.type === 'status') {
            setStatus((prev) => ({ ...prev, ...ev }));
          } else if (ev.type === 'done') {
            setStatus((p) => ({ ...p, status: 'completed' }));
          } else if (ev.type === 'error') {
            setStatus((p) => ({ ...p, status: 'failed' }));
            setLogs((prev) => [...prev, { ts: new Date().toISOString(), level: 'error', message: ev.message || 'error' }]);
          }
        } catch {
          /* ignore */
        }
      };
    };

    open();
    const ka = setInterval(() => {
      if (wsRef.current?.readyState === 1) {
        try { wsRef.current.send('ka'); } catch { /* */ }
      }
    }, 25000);

    return () => {
      alive = false;
      clearInterval(ka);
      try { wsRef.current?.close(); } catch { /* */ }
    };
  }, [jobId]);

  return { metrics, logs, status, connected };
}
