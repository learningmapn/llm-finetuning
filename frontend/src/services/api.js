const BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1';

function getToken() {
  return localStorage.getItem('llmft.token') || '';
}

async function request(path, { method = 'GET', body, headers = {}, isForm = false } = {}) {
  const opts = { method, headers: { ...headers } };
  const token = getToken();
  if (token) opts.headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) {
    if (isForm) {
      opts.body = body; // FormData
    } else {
      opts.headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(body);
    }
  }
  const res = await fetch(`${BASE}${path}`, opts);
  const text = await res.text();
  let data;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = text;
  }
  if (!res.ok) {
    const message = data?.detail || data?.error?.message || res.statusText;
    const err = new Error(message);
    err.status = res.status;
    err.body = data;
    throw err;
  }
  return data;
}

export const api = {
  // System
  systemInfo: () => request('/system/info'),

  // Datasets
  listDatasets: () => request('/datasets'),
  getDataset: (id) => request(`/datasets/${id}`),
  uploadDataset: ({ name, format, notes, file }) => {
    const fd = new FormData();
    fd.append('name', name);
    fd.append('format', format);
    if (notes) fd.append('notes', notes);
    fd.append('file', file);
    return request('/datasets', { method: 'POST', body: fd, isForm: true });
  },
  previewDataset: (id, limit = 20, offset = 0) =>
    request(`/datasets/${id}/preview?limit=${limit}&offset=${offset}`),
  processDataset: (id, payload) =>
    request(`/datasets/${id}/process`, { method: 'POST', body: payload }),
  listVersions: (id) => request(`/datasets/${id}/versions`),

  // Training
  listJobs: () => request('/training/jobs'),
  createJob: (body) => request('/training/jobs', { method: 'POST', body }),
  getJob: (id) => request(`/training/jobs/${id}`),
  cancelJob: (id) => request(`/training/jobs/${id}/cancel`, { method: 'POST' }),
  getMetrics: (id, since = 0) => request(`/training/jobs/${id}/metrics?since_step=${since}`),
  getLogs: (id, tail = 200) => request(`/training/jobs/${id}/logs?tail=${tail}`),

  // Models
  listAdapters: () => request('/models/adapters'),
  getAdapter: (id) => request(`/models/adapters/${id}`),
  archiveAdapter: (id) => request(`/models/adapters/${id}`, { method: 'DELETE' }),
  infer: (id, body) => request(`/models/adapters/${id}/infer`, { method: 'POST', body }),

  // Docs
  listDocs: (lang = 'vi') => request(`/docs/list?lang=${lang}`),
  getDoc: (slug, lang = 'vi') => request(`/docs/${slug}?lang=${lang}`),
};

export const wsUrl = (jobId) => {
  const base = (import.meta.env.VITE_WS_BASE_URL || '/ws').replace(/^\//, '');
  const proto = location.protocol === 'https:' ? 'wss' : 'ws';
  const token = encodeURIComponent(getToken());
  return `${proto}://${location.host}/${base}/jobs/${jobId}?token=${token}`;
};
