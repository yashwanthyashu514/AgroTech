import React, { useState } from 'react';
import { api } from '../utils/api';

const CROP_EMOJIS = {
  rice: '🌾', maize: '🌽', chickpea: '🫘', pigeonpeas: '🫘',
  mungbean: '🌿', blackgram: '🫘', lentil: '🫘', mothbeans: '🫘',
  kidneybeans: '🫘', cotton: '🌸', jute: '🌿', banana: '🍌',
  mango: '🥭', grapes: '🍇', watermelon: '🍉', muskmelon: '🍈',
  papaya: '🍈', pomegranate: '🍎', coffee: '☕', coconut: '🥥',
  orange: '🍊', apple: '🍎',
};

function SuitabilityBar({ score }) {
  const pct = Math.round(score * 100);
  const color = pct >= 70 ? '#4a492b' : pct >= 40 ? '#92400e' : '#991b1b';
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
      <div className="progress-bar" style={{ flex: 1 }}>
        <div className="progress-fill" style={{ width: `${pct}%`, background: color }} />
      </div>
      <span style={{ minWidth: '3rem', color, fontWeight: 700, fontSize: '1.05rem' }}>{pct}%</span>
    </div>
  );
}

function ReasonList({ reasons }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem', marginTop: '0.75rem' }}>
      {reasons.map((r, i) => (
        <div key={i} style={{
          display: 'flex', alignItems: 'center', gap: '0.5rem',
          fontSize: '0.82rem', color: r.status === 'OK' ? '#242314' : '#991b1b',
          padding: '0.35rem 0.6rem',
          borderRadius: 'var(--radius-sm)',
          background: r.status === 'OK' ? '#efe7dc' : '#fef2f2',
          border: r.status === 'OK' ? '1px solid #d5c7b5' : '1px solid #fecaca',
        }}>
          <span>{r.status === 'OK' ? '✓' : '⚠'}</span>
          <span style={{ flex: 1 }}><strong>{r.feature}</strong>: {r.value}</span>
          <span style={{ opacity: 0.78 }}>Typical: {r.typical_range}</span>
        </div>
      ))}
    </div>
  );
}

function CropCard({ rec, rank, isTop, defaultExpanded, onDownloadPdf, downloadingCrop }) {
  const [expanded, setExpanded] = useState(defaultExpanded || false);
  const emoji = CROP_EMOJIS[rec.crop] || '🌱';
  const isDownloading = downloadingCrop === rec.crop;

  return (
    <div className="card fade-in" style={{
      border: isTop ? '2px solid #4a492b' : '1px solid #bcaa94',
      boxShadow: isTop ? '0 8px 28px rgba(74, 73, 43, 0.16)' : undefined,
      background: '#fcfaf6',
    }}>
      {/* header */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1rem', flexWrap: 'wrap' }}>
        <div style={{
          width: 52, height: 52, borderRadius: 'var(--radius-md)',
          background: isTop ? '#4a492b' : '#efe7dc',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          fontSize: '1.7rem', flexShrink: 0,
          border: isTop ? '1px solid #242314' : '1px solid #bcaa94',
        }}>
          {emoji}
        </div>
        <div style={{ flex: 1, minWidth: '200px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
            <h3 style={{ margin: 0, textTransform: 'capitalize', color: '#242314' }}>
              #{rank} {rec.crop}
            </h3>
            {isTop && <span className="badge badge-green">Top Pick</span>}
            <span className="badge badge-blue">{rec.season}</span>
          </div>
          {rec.duration_days && (
            <p style={{ margin: '0.2rem 0 0', fontSize: '0.83rem', color: 'var(--text-muted)' }}>
              Duration: ~{rec.duration_days} days
              {rec.water_requirement && ` · ${rec.water_requirement}`}
            </p>
          )}
          <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap', marginTop: '0.35rem' }}>
            {rec.profit_estimate && (
              <span className="badge badge-green" style={{ fontSize: '0.72rem', padding: '0.15rem 0.5rem' }}>
                💰 {rec.profit_estimate}
              </span>
            )}
            {rec.ease_of_growth && (
              <span className="badge badge-sky" style={{ fontSize: '0.72rem', padding: '0.15rem 0.5rem' }}>
                🌱 {rec.ease_of_growth.split('(')[0].trim()}
              </span>
            )}
          </div>
        </div>
        <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', flexWrap: 'wrap' }}>
          <button
            onClick={() => onDownloadPdf(rec.crop)}
            disabled={Boolean(downloadingCrop)}
            className="btn"
            style={{
              padding: '0.45rem 0.85rem',
              fontSize: '0.82rem',
              background: '#4a492b',
              color: '#fcfaf6',
              border: '1px solid #35341f',
              fontWeight: 600,
            }}
          >
            {isDownloading ? '⏳ PDF…' : `📄 ${rec.crop.charAt(0).toUpperCase() + rec.crop.slice(1)} PDF`}
          </button>
          <button
            onClick={() => setExpanded(e => !e)}
            className="btn btn-secondary"
            style={{ padding: '0.45rem 0.8rem', fontSize: '0.82rem' }}>
            {expanded ? 'Less' : 'Details'}
          </button>
        </div>
      </div>

      <SuitabilityBar score={rec.suitability_score} />

      {/* Multi-Criteria Intelligence: Soil, Ease, Market */}
      <div style={{
        marginTop: '0.75rem',
        padding: '0.7rem 0.9rem',
        background: '#f5efe6',
        borderRadius: 'var(--radius-sm)',
        border: '1px solid #d5c7b5',
        display: 'flex',
        flexDirection: 'column',
        gap: '0.35rem',
        fontSize: '0.83rem',
      }}>
        {rec.soil_suitability && (
          <div style={{ display: 'flex', alignItems: 'flex-start', gap: '0.45rem' }}>
            <span>🌍</span>
            <span style={{ color: 'var(--text-primary)' }}><strong>Soil Match:</strong> {rec.soil_suitability}</span>
          </div>
        )}
        {rec.ease_of_growth && (
          <div style={{ display: 'flex', alignItems: 'flex-start', gap: '0.45rem' }}>
            <span>🛠️</span>
            <span style={{ color: 'var(--text-primary)' }}><strong>Cultivation:</strong> {rec.ease_of_growth}</span>
          </div>
        )}
        {rec.market_demand && (
          <div style={{ display: 'flex', alignItems: 'flex-start', gap: '0.45rem' }}>
            <span>📈</span>
            <span style={{ color: 'var(--text-primary)' }}><strong>Mandi & Returns:</strong> {rec.market_demand}</span>
          </div>
        )}
      </div>

      {/* Temp & Rain range */}
      {(rec.min_temp_c || rec.min_rainfall_mm) && (
        <div style={{ display: 'flex', gap: '0.75rem', marginTop: '0.75rem', flexWrap: 'wrap' }}>
          {rec.min_temp_c && (
            <span className="tag">🌡 {rec.min_temp_c}°–{rec.max_temp_c}°C</span>
          )}
          {rec.min_rainfall_mm && (
            <span className="tag">🌧 {rec.min_rainfall_mm}–{rec.max_rainfall_mm} mm/yr</span>
          )}
        </div>
      )}

      {/* Yield */}
      {rec.yield_prediction && (
        <div style={{
          marginTop: '0.75rem', padding: '0.75rem 1rem',
          background: '#efe7dc',
          borderRadius: 'var(--radius-sm)',
          border: '1px solid #bcaa94',
          display: 'flex', gap: '1.5rem', flexWrap: 'wrap',
        }}>
          <div>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '0.2rem' }}>
              Predicted Yield
            </div>
            <div style={{ fontSize: '1.3rem', fontWeight: 700, color: '#4a492b' }}>
              {rec.yield_prediction.predicted_t_ha} t/ha
            </div>
          </div>
          {rec.yield_prediction.district_avg_3yr_t_ha && (
            <div>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '0.2rem' }}>
                District 3-yr Avg
              </div>
              <div style={{ fontSize: '1.1rem', fontWeight: 600, color: 'var(--text-primary)' }}>
                {rec.yield_prediction.district_avg_3yr_t_ha} t/ha
              </div>
            </div>
          )}
          {rec.yield_prediction.based_on_year && (
            <div>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '0.2rem' }}>
                Data up to
              </div>
              <div style={{ fontSize: '1rem', color: 'var(--text-secondary)' }}>
                {rec.yield_prediction.based_on_year}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Expanded: reasons */}
      {expanded && (
        <div style={{ marginTop: '1rem' }}>
          <div style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-muted)',
            marginBottom: '0.5rem', textTransform: 'uppercase', letterSpacing: '0.06em' }}>
            Why this crop?
          </div>
          <ReasonList reasons={rec.reasons} />
        </div>
      )}
    </div>
  );
}

export function CropResults({ data, requestPayload }) {
  const [downloadingCrop, setDownloadingCrop] = useState(null);
  const [pdfError, setPdfError] = useState(null);

  if (!data) return null;
  const { location, season, soil, weather, recommendations, growth_plan, weather_forecast, model_info } = data;

  const effectivePayload = requestPayload || {
    district: location?.district,
    taluk: location?.taluk,
    season,
    N: soil?.N,
    P: soil?.P,
    K: soil?.K,
    ph: soil?.ph,
    temperature: weather?.temperature,
    humidity: weather?.humidity,
    rainfall: weather?.rainfall,
    sow_date: growth_plan?.sow_date,
    top_n: recommendations?.length || 5,
  };

  const handleDownloadPdf = async (focusCrop = null) => {
    setDownloadingCrop(focusCrop || '__all__');
    setPdfError(null);
    try {
      await api.downloadRecommendPdf(effectivePayload, focusCrop);
    } catch (e) {
      setPdfError(e.message);
    } finally {
      setDownloadingCrop(null);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>

      {pdfError && (
        <div className="alert alert-error" style={{ marginBottom: 0 }}>
          ⚠️ PDF Export Error: {pdfError}
        </div>
      )}

      {/* Summary bar */}
      <div className="card glass-card" style={{ padding: '1.25rem 1.5rem', border: '1px solid #bcaa94' }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '1.5rem', alignItems: 'center' }}>
          <div>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em' }}>Location</div>
            <div style={{ fontWeight: 700, fontSize: '1.05rem', color: '#242314' }}>{location.taluk}, {location.district}</div>
            <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>{location.agro_zone}</div>
          </div>
          <div>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em' }}>Soil</div>
            <div style={{ fontWeight: 600, color: '#242314' }}>{location.dominant_soil}</div>
            <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
              N:{soil.N} · P:{soil.P} · K:{soil.K} · pH:{soil.ph}
            </div>
          </div>
          <div>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em' }}>Weather ({season})</div>
            <div style={{ fontWeight: 600, color: '#242314' }}>🌡 {weather.temperature}°C · 💧 {weather.humidity}% · 🌧 {weather.rainfall} mm/mo</div>
            <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>{weather.source}</div>
          </div>
          <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: '0.9rem', flexWrap: 'wrap' }}>
            <div style={{ textAlign: 'right' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Model</div>
              <div style={{ fontSize: '0.82rem', fontWeight: 600, color: '#4a492b' }}>{model_info.crop_model}</div>
            </div>
            <button
              className="btn"
              onClick={() => handleDownloadPdf(null)}
              disabled={Boolean(downloadingCrop)}
              style={{
                background: '#4a492b',
                color: '#fcfaf6',
                border: '1px solid #bcaa94',
                padding: '0.55rem 1.05rem',
                fontSize: '0.84rem',
              }}
            >
              {downloadingCrop === '__all__' ? '⏳ Preparing PDF…' : '📄 Full Report PDF'}
            </button>
          </div>
        </div>
      </div>

      {/* Crop recommendations */}
      <div>
        <div className="section-title" style={{ justifyContent: 'space-between', flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <div className="icon">🌾</div>
            <div>
              <h2 style={{ margin: 0 }}>Crop Recommendations</h2>
              <p style={{ margin: 0, fontSize: '0.85rem' }}>Ranked by AI suitability score · Download respective PDF report per crop</p>
            </div>
          </div>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          {recommendations.map((rec, i) => (
            <CropCard
              key={rec.crop}
              rec={rec}
              rank={i + 1}
              isTop={i === 0}
              defaultExpanded={i === 0}
              onDownloadPdf={handleDownloadPdf}
              downloadingCrop={downloadingCrop}
            />
          ))}
        </div>
      </div>

      {/* Growth Plan */}
      {growth_plan && growth_plan.stages.length > 0 && (
        <GrowthPlanSection plan={growth_plan} />
      )}

      {/* Weather Forecast */}
      {weather_forecast && weather_forecast.days.length > 0 && (
        <WeatherForecastSection forecast={weather_forecast} />
      )}
    </div>
  );
}

function GrowthPlanSection({ plan }) {
  const totalDays = plan.total_duration_days;
  return (
    <div>
      <div className="section-title">
        <div className="icon">📅</div>
        <div>
          <h2 style={{ margin: 0 }}>Growth Timeline – {plan.crop}</h2>
          <p style={{ margin: 0, fontSize: '0.85rem' }}>
            Sown {plan.sow_date} · {plan.prediction_type}
            {totalDays ? ` · ~${totalDays} days total` : ''}
          </p>
        </div>
      </div>
      <div className="card">
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0' }}>
          {plan.stages.map((stage, i) => (
            <StageRow key={i} stage={stage} isLast={i === plan.stages.length - 1} />
          ))}
        </div>
      </div>
    </div>
  );
}

function StageRow({ stage, isLast }) {
  const water_colors = {
    'Low': '#2c5f78', 'Medium': '#92400e',
    'High': '#991b1b', 'Very Low': '#4a492b', 'Stop irrigation': 'var(--text-muted)',
  };
  const wc = Object.entries(water_colors).find(([k]) => stage.water_need?.includes(k))?.[1] || 'var(--text-secondary)';
  return (
    <div style={{
      display: 'flex', alignItems: 'flex-start', gap: '1rem',
      paddingBottom: isLast ? 0 : '1.25rem',
      borderBottom: isLast ? 'none' : '1px solid var(--border)',
      marginBottom: isLast ? 0 : '1.25rem',
    }}>
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', flexShrink: 0 }}>
        <div style={{
          width: 12, height: 12, borderRadius: '50%',
          background: '#4a492b', border: '2px solid #bcaa94',
          marginTop: '0.3rem',
        }} />
        {!isLast && <div style={{ width: 2, flex: 1, background: '#bcaa94', marginTop: '4px' }} />}
      </div>
      <div style={{ flex: 1 }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem', alignItems: 'center' }}>
          <strong style={{ fontSize: '0.95rem', color: '#242314' }}>{stage.stage}</strong>
          {stage.critical_irrigation === 'Yes' && (
            <span className="badge badge-blue">Critical Irrigation</span>
          )}
          {stage.water_need && (
            <span style={{ fontSize: '0.8rem', color: wc, fontWeight: 600 }}>
              💧 {stage.water_need}
            </span>
          )}
        </div>
        <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginTop: '0.2rem' }}>
          {stage.start_date} → {stage.end_date || 'TBD'}
          {stage.days_after_sowing && ` · DAS ${stage.days_after_sowing}`}
          {stage.kc && ` · Kc=${stage.kc}`}
        </div>
      </div>
    </div>
  );
}

function WeatherForecastSection({ forecast }) {
  const { summary, days } = forecast;
  const risk_colors = { Low: '#4a492b', Moderate: '#92400e', High: '#991b1b' };
  return (
    <div>
      <div className="section-title">
        <div className="icon">🌦️</div>
        <div>
          <h2 style={{ margin: 0 }}>15-Day Weather Forecast</h2>
          <p style={{ margin: 0, fontSize: '0.85rem' }}>{forecast.district} · starting {forecast.forecast_from}</p>
        </div>
      </div>
      {/* Summary */}
      <div className="grid-3" style={{ marginBottom: '1.5rem' }}>
        <div className="card" style={{ padding: '1rem', border: '1px solid #bcaa94' }}>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Avg Rain Probability</div>
          <div style={{ fontSize: '1.8rem', fontWeight: 700, color: '#4a492b' }}>{summary.avg_rain_probability_pct}%</div>
        </div>
        <div className="card" style={{ padding: '1rem', border: '1px solid #bcaa94' }}>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Total Expected Rain</div>
          <div style={{ fontSize: '1.8rem', fontWeight: 700, color: '#2c5f78' }}>{summary.total_expected_rain_mm} mm</div>
        </div>
        <div className="card" style={{ padding: '1rem', border: '1px solid #bcaa94' }}>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Irrigation Advisory</div>
          <div style={{ fontSize: '0.88rem', color: 'var(--text-primary)', marginTop: '0.25rem', lineHeight: 1.5 }}>{summary.irrigation_advisory}</div>
        </div>
      </div>
      {/* Day cards */}
      <div style={{ overflowX: 'auto' }}>
        <div style={{ display: 'flex', gap: '0.7rem', paddingBottom: '0.5rem', minWidth: 'max-content' }}>
          {days.map((day, i) => (
            <div key={i} className="card" style={{
              padding: '0.9rem', minWidth: '110px', textAlign: 'center',
              background: day.rain_risk === 'High' ? '#fef2f2' : '#fcfaf6',
              border: day.rain_risk === 'High' ? '1px solid #fca5a5' : '1px solid #bcaa94',
            }}>
              <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginBottom: '0.3rem', fontWeight: 600 }}>
                {new Date(`${day.date}T00:00:00`).toLocaleDateString('en-IN', { month: 'short', day: 'numeric' })}
              </div>
              <div style={{ fontSize: '1.6rem', margin: '0.3rem 0' }}>
                {day.rain_probability_pct >= 65 ? '🌧' : day.rain_probability_pct >= 35 ? '🌤' : '☀️'}
              </div>
              <div style={{ fontSize: '0.9rem', fontWeight: 700, color: risk_colors[day.rain_risk] }}>
                {day.rain_probability_pct}%
              </div>
              {day.temp_max_c !== null && day.temp_max_c !== undefined && (
                <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '0.25rem' }}>
                  {day.temp_min_c}°–{day.temp_max_c}°C
                </div>
              )}
              <div style={{ fontSize: '0.72rem', color: '#2c5f78', fontWeight: 600, marginTop: '0.2rem' }}>
                {day.expected_rain_mm} mm
              </div>
              <div style={{
                fontSize: '0.65rem', marginTop: '0.3rem',
                color: risk_colors[day.rain_risk], fontWeight: 700,
              }}>
                {day.rain_risk}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
