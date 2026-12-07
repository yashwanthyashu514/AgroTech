import React, { useState, useEffect } from 'react';
import { useDistricts } from '../hooks/useAgrotech';
import { api } from '../utils/api';

const HORIZONS = [7, 15, 30, 45, 60];

const RISK_CONFIG = {
  'High':     { bg: '#fef2f2', border: '#fca5a5', color: '#991b1b', icon: '🌧️', label: 'High Rain' },
  'Moderate': { bg: '#fffbeb', border: '#fcd34d', color: '#92400e', icon: '🌦️', label: 'Moderate' },
  'Low':      { bg: '#fcfaf6', border: '#bcaa94', color: '#4a492b', icon: '☀️', label: 'Low Risk' },
};

function KPICard({ label, value, sub, icon, color }) {
  return (
    <div className="card" style={{
      padding: '1.4rem',
      border: '1px solid #bcaa94',
      background: 'linear-gradient(145deg, #fcfaf6 0%, #efe7dc 100%)',
      position: 'relative', overflow: 'hidden',
    }}>
      <div style={{
        position: 'absolute', top: '-16px', right: '-8px',
        fontSize: '3.8rem', opacity: 0.12, userSelect: 'none',
        lineHeight: 1,
      }}>{icon}</div>
      <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.08em', marginBottom: '0.45rem' }}>
        {label}
      </div>
      <div style={{ fontSize: '1.85rem', fontWeight: 900, color: color || '#4a492b', lineHeight: 1.15, marginBottom: '0.35rem' }}>
        {value}
      </div>
      <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', lineHeight: 1.4 }}>{sub}</div>
    </div>
  );
}

export function WeatherPage() {
  const districts = useDistricts();
  const [district, setDistrict] = useState('Davanagere');
  const [days, setDays] = useState(15);
  const [forecast, setForecast] = useState(null);
  const [loading, setLoading] = useState(false);
  const [pdfLoading, setPdfLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleDownloadPdf = async () => {
    if (!district) return;
    setPdfLoading(true);
    try {
      await api.downloadWeatherPdf(district, days, forecast?.forecast_from || '');
    } catch (e) {
      setError(e.message);
    } finally {
      setPdfLoading(false);
    }
  };

  const fetchWeather = (dist, horizon) => {
    if (!dist) return;
    setLoading(true);
    setError(null);
    api.weather(dist, horizon)
      .then(setForecast)
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (districts.length > 0 && !district) {
      setDistrict(districts[0]);
      fetchWeather(districts[0], days);
    } else if (district) {
      fetchWeather(district, days);
    }
  }, [district, days]);

  const summary = forecast?.summary || {};
  const dayList = forecast?.days || [];

  return (
    <div style={{ overflow: 'hidden' }}>
      {/* ─── Page Hero (Deep Olive & Warm Sand) ─── */}
      <section style={{
        position: 'relative',
        padding: '3.5rem 0 2.75rem',
        background: 'linear-gradient(135deg, #4a492b 0%, #35341f 100%)',
        borderBottom: '4px solid #bcaa94',
        overflow: 'hidden',
      }}>
        <div style={{
          position: 'absolute', inset: 0,
          backgroundImage: 'url(/agriculture.jpg)',
          backgroundSize: 'cover',
          backgroundPosition: 'center 25%',
          opacity: 0.14,
        }} />

        <div className="container" style={{ position: 'relative' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '0.75rem', flexWrap: 'wrap' }}>
            <span style={{
              background: '#bcaa94', color: '#242314', padding: '0.25rem 0.75rem',
              borderRadius: '999px', fontSize: '0.75rem', fontWeight: 700,
            }}>Module 3 · Time-Series ML</span>
            <span style={{ fontSize: '0.82rem', color: '#e9ded0' }}>34-Year IMD Climate Reanalysis · 30 Karnataka Districts · Live Date Forecast</span>
          </div>
          <h1 style={{
            fontWeight: 900, marginBottom: '0.75rem',
            color: '#fcfaf6',
          }}>
            District Agro-Weather Forecasting
          </h1>
          <p style={{ maxWidth: '680px', fontSize: '1.02rem', lineHeight: 1.6, color: '#e9ded0' }}>
            Multi-horizon rainfall probability and temperature predictions starting from today&apos;s date,
            calibrated for dry-spell detection, irrigation scheduling, and downloadable field reports.
          </p>
        </div>
      </section>

      {/* ─── Control Bar ─── */}
      <div className="container" style={{ marginTop: '-1.25rem', marginBottom: '2rem', position: 'relative', zIndex: 2 }}>
        <div className="card glass-card" style={{ padding: '1.5rem', border: '1px solid #bcaa94', background: '#fcfaf6' }}>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '1.25rem', alignItems: 'flex-end' }}>
            <div style={{ minWidth: '210px', flex: 1 }}>
              <label className="form-label">📍 Karnataka District</label>
              <select
                className="form-select"
                value={district}
                onChange={e => setDistrict(e.target.value)}
                style={{ borderColor: '#bcaa94' }}
              >
                {districts.map(d => <option key={d} value={d}>{d}</option>)}
              </select>
            </div>

            <div>
              <label className="form-label">📅 Forecast Horizon</label>
              <div style={{ display: 'flex', gap: '0.45rem', flexWrap: 'wrap' }}>
                {HORIZONS.map(h => (
                  <button
                    key={h}
                    onClick={() => setDays(h)}
                    style={{
                      padding: '0.5rem 0.95rem',
                      borderRadius: 'var(--radius-sm)',
                      border: days === h ? '1px solid #4a492b' : '1px solid #bcaa94',
                      background: days === h ? '#4a492b' : '#f5efe6',
                      color: days === h ? '#fcfaf6' : '#4a492b',
                      fontWeight: 700,
                      fontSize: '0.88rem',
                      cursor: 'pointer',
                      transition: 'var(--transition)',
                    }}
                  >
                    +{h}d
                  </button>
                ))}
              </div>
            </div>

            <div style={{ display: 'flex', gap: '0.65rem', flexWrap: 'wrap' }}>
              <button
                className="btn btn-primary"
                onClick={() => fetchWeather(district, days)}
                disabled={loading}
                style={{ padding: '0.65rem 1.25rem' }}
              >
                {loading ? '⏳ Loading…' : '🔄 Refresh'}
              </button>
              <button
                className="btn"
                onClick={handleDownloadPdf}
                disabled={loading || pdfLoading || !forecast}
                style={{
                  background: '#bcaa94',
                  color: '#242314',
                  border: '1px solid #4a492b',
                  padding: '0.65rem 1.25rem',
                  fontWeight: 700,
                }}
              >
                {pdfLoading ? '⏳ Preparing PDF…' : '📄 Download Weather PDF'}
              </button>
            </div>
          </div>
        </div>
      </div>

      <div className="container" style={{ paddingBottom: '4rem' }}>
        {/* Loading */}
        {loading && (
          <div className="card glass-card" style={{ padding: '4rem', textAlign: 'center', border: '1px solid #bcaa94' }}>
            <div className="spinner" style={{ width: 48, height: 48, margin: '0 auto 1.25rem', borderWidth: 3, borderColor: 'rgba(188,170,148,0.4)', borderTopColor: '#4a492b' }} />
            <p style={{ margin: 0, fontSize: '1rem', color: 'var(--text-secondary)' }}>
              Generating {days}-day meteorological forecast for <strong style={{ color: '#4a492b' }}>{district}</strong>…
            </p>
          </div>
        )}

        {/* Error */}
        {error && !loading && (
          <div className="card" style={{ padding: '1.5rem', border: '1px solid #fca5a5', background: '#fef2f2' }}>
            <div style={{ color: '#991b1b', fontWeight: 700, marginBottom: '0.25rem' }}>⚠️ Weather request failed</div>
            <div style={{ fontSize: '0.88rem', color: '#7f1d1d' }}>{error}</div>
          </div>
        )}

        {/* Forecast data */}
        {!loading && forecast && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>

            {/* KPI Row */}
            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
              gap: '1.25rem',
            }}>
              <KPICard
                label="Mean Rain Probability"
                value={`${summary.avg_rain_probability_pct ?? 0}%`}
                sub={`Averaged over next ${days} days`}
                icon="🌧️"
                color="#4a492b"
              />
              <KPICard
                label="Total Expected Rainfall"
                value={`${summary.total_expected_rain_mm ?? 0} mm`}
                sub={`${summary.rainy_days_forecast ?? 0} rainy days forecast`}
                icon="💧"
                color="#2c5f78"
              />
              <KPICard
                label="Avg Max Temperature"
                value={summary.avg_temp_max_c ? `${summary.avg_temp_max_c}°C` : '—'}
                sub="Average daily high"
                icon="🌡️"
                color="#92400e"
              />
              <KPICard
                label="Irrigation Advisory"
                value={summary.irrigation_advisory?.split('—')[0]?.trim() || 'Monitor'}
                sub={summary.irrigation_advisory || 'Keep monitoring soil moisture.'}
                icon="🚿"
                color="#35341f"
              />
            </div>

            {/* Daily grid */}
            <div>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem', marginBottom: '1.5rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                  <div style={{
                    width: 42, height: 42,
                    background: '#4a492b',
                    color: '#fcfaf6',
                    border: '1px solid #bcaa94',
                    borderRadius: 'var(--radius-sm)',
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                    fontSize: '1.2rem',
                  }}>🌦️</div>
                  <div>
                    <h2 style={{ margin: 0, fontSize: '1.35rem', color: '#242314' }}>{district} · {days}-Day Outlook</h2>
                    <p style={{ margin: 0, fontSize: '0.84rem', color: 'var(--text-muted)' }}>
                      Starting {forecast.forecast_from} (Current Date)
                    </p>
                  </div>
                </div>
                <button
                  className="btn btn-secondary"
                  onClick={handleDownloadPdf}
                  disabled={pdfLoading}
                  style={{ fontSize: '0.86rem', padding: '0.5rem 1rem' }}
                >
                  {pdfLoading ? '⏳ Exporting PDF…' : `📄 Export ${days}-Day Forecast PDF`}
                </button>
              </div>

              <div style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fill, minmax(138px, 1fr))',
                gap: '0.85rem',
              }}>
                {dayList.map((d, i) => {
                  const conf = RISK_CONFIG[d.rain_risk] || RISK_CONFIG['Low'];
                  const dateObj = new Date(`${d.date}T00:00:00`);
                  const dateStr = dateObj.toLocaleDateString('en-IN', { month: 'short', day: 'numeric' });
                  const weekday = dateObj.toLocaleDateString('en-IN', { weekday: 'short' });
                  return (
                    <div
                      key={i}
                      className="card"
                      style={{
                        padding: '1rem 0.85rem',
                        textAlign: 'center',
                        background: conf.bg,
                        border: `1px solid ${conf.border}`,
                        cursor: 'default',
                        animation: 'fadeIn 0.4s ease forwards',
                        animationDelay: `${i * 0.015}s`,
                        opacity: 0,
                      }}
                    >
                      <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', fontWeight: 700, letterSpacing: '0.04em' }}>
                        {weekday}
                      </div>
                      <div style={{ fontSize: '0.85rem', color: 'var(--text-primary)', fontWeight: 600, marginBottom: '0.4rem' }}>
                        {dateStr}
                      </div>

                      <div style={{ fontSize: '1.9rem', margin: '0.25rem 0' }}>{conf.icon}</div>

                      <div style={{ fontSize: '1.25rem', fontWeight: 900, color: conf.color, lineHeight: 1 }}>
                        {d.rain_probability_pct}%
                      </div>
                      <div style={{ fontSize: '0.68rem', color: 'var(--text-muted)', marginBottom: '0.6rem' }}>rain prob.</div>

                      <div style={{ borderTop: '1px solid rgba(74,73,43,0.16)', paddingTop: '0.5rem', marginBottom: '0.5rem' }}>
                        <div style={{ fontSize: '0.88rem', fontWeight: 700, color: '#2c5f78' }}>
                          {d.expected_rain_mm} mm
                        </div>
                        {d.temp_max_c !== null && d.temp_max_c !== undefined && (
                          <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginTop: '0.2rem' }}>
                            {d.temp_min_c}° – {d.temp_max_c}°C
                          </div>
                        )}
                      </div>

                      <span style={{
                        display: 'inline-block',
                        padding: '0.18rem 0.55rem',
                        background: '#efe7dc',
                        border: `1px solid ${conf.border}`,
                        color: conf.color,
                        borderRadius: '999px',
                        fontSize: '0.65rem',
                        fontWeight: 700,
                      }}>
                        {conf.label}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>

          </div>
        )}

        {/* Empty state */}
        {!loading && !forecast && !error && (
          <div className="card glass-card" style={{ padding: '4rem', textAlign: 'center', border: '1px solid #bcaa94' }}>
            <div style={{ fontSize: '3.5rem', marginBottom: '1rem' }}>🌦️</div>
            <h3 style={{ marginBottom: '0.5rem' }}>Select a District</h3>
            <p style={{ margin: 0 }}>Choose a Karnataka district above to load the AI weather forecast.</p>
          </div>
        )}
      </div>
    </div>
  );
}
