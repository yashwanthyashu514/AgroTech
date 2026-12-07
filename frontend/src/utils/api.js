/**
 * AgroTech API client
 * Connects to FastAPI backend at /api/v1
 */

const BASE = '/api/v1';

async function request(method, path, body = null) {
  const opts = {
    method,
    headers: { 'Content-Type': 'application/json' },
  };
  if (body) opts.body = JSON.stringify(body);

  const res = await fetch(`${BASE}${path}`, opts);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

async function downloadPdf(path, filename, method = 'GET', body = null) {
  const opts = { method, headers: {} };
  if (body) {
    opts.headers['Content-Type'] = 'application/json';
    opts.body = JSON.stringify(body);
  }
  const res = await fetch(`${BASE}${path}`, opts);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `PDF download failed (HTTP ${res.status})`);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export const api = {
  recommend: (payload) => request('POST', '/recommend', payload),
  weather:   (district, days = 15) => request('GET', `/weather/${encodeURIComponent(district)}?days=${days}`),
  growth:    (payload) => request('POST', '/growth', payload),
  taluks:    (district) => request('GET', `/location/taluks${district ? `?district=${district}` : ''}`),
  districts: () => request('GET', '/location/districts'),
  crops:     () => request('GET', '/location/crops'),
  health:    () => fetch('/health').then(r => r.json()),
  downloadWeatherPdf: (district, days = 15, forecastFrom = '') => {
    const safeDist = String(district || 'Karnataka').replace(/\s+/g, '_');
    const suffix = forecastFrom ? `_${forecastFrom}` : '';
    return downloadPdf(
      `/weather/${encodeURIComponent(district)}/report.pdf?days=${days}`,
      `AgroTech_Weather_${safeDist}_${days}d${suffix}.pdf`,
      'GET'
    );
  },
  downloadRecommendPdf: (payload, focusCrop = null) => {
    const query = focusCrop ? `?focus_crop=${encodeURIComponent(focusCrop)}` : '';
    const cropSlug = (focusCrop || 'Crop_Advisory').replace(/\s+/g, '_');
    const distSlug = String(payload?.district || 'Karnataka').replace(/\s+/g, '_');
    return downloadPdf(
      `/recommend/report.pdf${query}`,
      `AgroTech_${cropSlug}_${distSlug}.pdf`,
      'POST',
      payload
    );
  },
};
