const API_BASE = '/api';

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, options);
  const contentType = res.headers.get('content-type') || '';
  const data = contentType.includes('application/json')
    ? await res.json()
    : await res.text();

  if (!res.ok) {
    const detail =
      typeof data === 'object' && data !== null
        ? data.detail || data.message || JSON.stringify(data)
        : String(data);
    throw new Error(detail || `HTTP ${res.status}`);
  }
  return data;
}

export const api = {
  health: () => request('/health'),

  getOverview: (query = '') =>
    request(`/analytics/overview${query ? `?${query}` : ''}`),

  getSegmentation: (query = '') =>
    request(`/analytics/segmentation${query ? `?${query}` : ''}`),

  getCampaigns: (query = '') =>
    request(`/campaigns${query ? `?${query}` : ''}`),

  createCampaign: (payload) =>
    request('/campaigns', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  getCampaignDetail: (campaignId, days = 90) =>
    request(`/campaigns/${encodeURIComponent(campaignId)}?days=${days}`),

  generateDataset: (payload = { days: 90, seed: 42, reset_existing: true }) =>
    request('/ingestion/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  uploadCsv: (file, platform = '') => {
    const form = new FormData();
    form.append('file', file);
    if (platform) form.append('platform', platform);
    return request('/ingestion/upload-csv', {
      method: 'POST',
      body: form,
    });
  },

  getIngestionLogs: () => request('/ingestion/logs'),

  getMlEvaluation: (retrain = false) =>
    request(`/ml/evaluation?retrain=${retrain ? 'true' : 'false'}`),

  retrainMl: () =>
    request('/ml/train', {
      method: 'POST',
    }),

  predictConversion: (payload) =>
    request('/ml/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  getAnomalies: (query = '') =>
    request(`/anomalies${query ? `?${query}` : ''}`),

  getRecommendations: (query = '') =>
    request(`/recommendations${query ? `?${query}` : ''}`),

  getBudgetPreview: (days = 90) =>
    request(`/budget/optimize?days=${days}`),

  optimizeBudget: (payload) =>
    request('/budget/optimize', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  getCreativeTextAnalysis: (query = '') =>
    request(`/creatives/text-analysis${query ? `?${query}` : ''}`),

  uploadCreativeImage: (file, campaignId = '') => {
    const form = new FormData();
    form.append('file', file);
    if (campaignId) form.append('campaign_id', campaignId);
    return request('/creatives/upload-image', {
      method: 'POST',
      body: form,
    });
  },

  getCreativeImages: () => request('/creatives/images'),

  getStrategy: (days = 90) => request(`/strategy?days=${days}`),

  generateReport: (payload) =>
    request('/reports/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  getReports: () => request('/reports'),

  getSettings: () => request('/settings'),

  updateSettings: (payload) =>
    request('/settings', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
};
