import React from 'react';

const MODULE_COLORS = [
  { bg: '#f5efe6', border: '#242314', accent: '#4a492b' },
  { bg: '#efe7dc', border: '#242314', accent: '#35341f' },
  { bg: '#f5efe6', border: '#242314', accent: '#2c5f78' },
  { bg: '#efe7dc', border: '#242314', accent: '#73634f' },
  { bg: '#f5efe6', border: '#242314', accent: '#92400e' },
];

const modules = [
  {
    num: '01',
    title: 'Location & Soil Intelligence',
    subtitle: 'Module 1',
    desc: 'Curated database covering 175 Karnataka taluks across 10 agro-climatic zones. Maps each taluk to dominant soil type, pH, Nitrogen (N), Phosphorus (P), Potassium (K), and organic carbon with zone-level fallbacks.',
    tags: ['175 Taluks', '10 Agro Zones', 'NPK Profiles', 'Auto-mapping'],
  },
  {
    num: '02',
    title: 'Crop Recommendation',
    subtitle: 'Module 2',
    desc: 'Multinomial classifier trained on 22 major Karnataka crops evaluated against soil chemistry, season and weather variables. Yields a calibrated suitability score with ICAR range-checking explainability.',
    tags: ['22 Crops', 'Random Forest', '99.5% Accuracy', 'ICAR Ranges'],
  },
  {
    num: '03',
    title: 'Weather & Rainfall Forecasting',
    subtitle: 'Module 3',
    desc: 'Time-series models trained on 383,520 daily observations (1991–2025) across 30 Karnataka districts. Predicts rainfall probability, mm precipitation and temperatures up to 60 days ahead starting from the current date.',
    tags: ['383K+ Records', '30 Districts', '60-day Horizon', 'XGBoost'],
  },
  {
    num: '04',
    title: 'Phenological Growth Staging',
    subtitle: 'Module 4',
    desc: 'Growing Degree Day (GDD) thermal accumulation model coupled with FAO-56 crop coefficients (Kc). Calculates exact calendar dates for germination, vegetative, flowering and harvest, plus critical irrigation alerts.',
    tags: ['GDD Model', 'FAO-56 Kc', '±3.2 Day Error', 'BBCH Stages'],
  },
  {
    num: '05',
    title: 'Empirical Yield Prediction',
    subtitle: 'Module 5',
    desc: 'Ensemble regression trained on 18,957 Karnataka district historical yields (1998–2014) combined with soil NPK, rainfall and thermal profiles. Outputs expected Tonnes/Hectare with confidence intervals.',
    tags: ['18,957 Records', 'LightGBM', 'R² = 0.94', 'Tonnes/Ha'],
  },
];

const benchmarks = [
  { task: 'Crop Suitability', algo: 'Random Forest (100 trees)', metric: 'Accuracy / Macro F1', score: '99.5% / 0.994', data: '2,200 multi-soil records' },
  { task: 'Yield Estimation', algo: 'LightGBM / XGBoost Regressor', metric: 'R² / RMSE', score: 'R² = 0.94', data: '18,957 Karnataka yields' },
  { task: 'Rain Day Classification', algo: 'XGBoost Multi-Horizon', metric: 'ROC-AUC', score: '0.86 – 0.91', data: '383,520 district-days' },
  { task: 'Thermal Growth Stages', algo: 'GDD Thermal Accumulation', metric: 'Mean Stage Error', score: '± 3.2 days', data: 'ICAR / FAO phenology' },
];

export function AboutPage() {
  return (
    <div style={{ overflow: 'hidden', width: '100%', minWidth: 0 }}>
      {/* ─── Hero Banner ─── */}
      <section style={{
        position: 'relative',
        padding: '4.5rem 0 3.5rem',
        background: 'linear-gradient(135deg, #4a492b 0%, #35341f 100%)',
        borderBottom: '3px solid #b89446',
        overflow: 'hidden',
      }}>
        <div style={{
          position: 'absolute', inset: 0,
          backgroundImage: 'url(/agriculture.jpg)',
          backgroundSize: 'cover',
          backgroundPosition: 'center 30%',
          opacity: 0.14,
        }} />

        <div className="container" style={{ position: 'relative', textAlign: 'center' }}>
          <span style={{ background: '#bcaa94', color: '#242314', border: '1.5px solid #b89446', padding: '0.28rem 0.9rem', borderRadius: '999px', fontWeight: 700, display: 'inline-block', marginBottom: '1.25rem', fontSize: '0.82rem' }}>
            System Architecture &amp; Engineering
          </span>
          <h1 style={{ fontWeight: 900, marginBottom: '1.25rem', color: '#fcfaf6' }}>
            AgroTech Intelligence System
          </h1>
          <p style={{ fontSize: '1.1rem', maxWidth: '680px', margin: '0 auto', lineHeight: 1.7, color: '#e9ded0' }}>
            An end-to-end AI decision-support platform replacing agricultural guesswork with rigorous
            machine learning and climatological intelligence for Karnataka farmers.
          </p>

          {/* Quick stats */}
          <div style={{
            display: 'flex', flexWrap: 'wrap', justifyContent: 'center',
            gap: '1.25rem', marginTop: '2.75rem',
          }}>
            {[
              { val: '5', label: 'AI Modules' },
              { val: '175', label: 'Taluks Mapped' },
              { val: '383K+', label: 'Weather Records' },
              { val: '18,957', label: 'Yield Records' },
              { val: '22', label: 'Crops Supported' },
            ].map(({ val, label }) => (
              <div key={label} style={{
                padding: '1rem 1.4rem',
                background: 'rgba(252,250,246,0.1)',
                border: '1.5px solid #b89446',
                borderRadius: 'var(--radius-md)',
                textAlign: 'center',
                backdropFilter: 'blur(8px)',
              }}>
                <div style={{ fontSize: '1.65rem', fontWeight: 900, color: '#d4b46a' }}>{val}</div>
                <div style={{ fontSize: '0.78rem', color: '#f5efe6', marginTop: '0.2rem' }}>{label}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ─── 5 Modules ─── */}
      <section style={{ padding: '4rem 0' }}>
        <div className="container">
          <div style={{ textAlign: 'center', marginBottom: '3rem' }}>
            <span className="badge badge-green" style={{ marginBottom: '0.75rem' }}>Technical Architecture</span>
            <h2 style={{ fontWeight: 900 }}>The 5 Production AI Modules</h2>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
            {modules.map(({ num, title, subtitle, desc, tags }, i) => {
              const c = MODULE_COLORS[i];
              return (
                <div
                  key={num}
                  className="card"
                  style={{
                    display: 'grid',
                    gridTemplateColumns: '80px minmax(0, 1fr)',
                    gap: '1.25rem',
                    alignItems: 'start',
                    border: `1.5px solid ${c.border}`,
                    background: c.bg,
                    transition: 'var(--transition)',
                  }}
                >
                  <div style={{ textAlign: 'center' }}>
                    <div style={{
                      width: 56, height: 56,
                      background: '#4a492b',
                      color: '#fcfaf6',
                      border: '2px solid #b89446',
                      borderRadius: 'var(--radius-md)',
                      display: 'flex', alignItems: 'center', justifyContent: 'center',
                      fontSize: '1.2rem', fontWeight: 800, margin: '0 auto 0.4rem',
                    }}>
                      {num}
                    </div>
                  </div>

                  <div style={{ minWidth: 0 }}>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '0.3rem', textTransform: 'uppercase', letterSpacing: '0.08em' }}>
                      {subtitle}
                    </div>
                    <h3 style={{ fontSize: '1.2rem', marginBottom: '0.6rem', color: '#242314' }}>{title}</h3>
                    <p style={{ fontSize: '0.9rem', margin: '0 0 1rem', lineHeight: 1.65, color: 'var(--text-secondary)' }}>{desc}</p>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
                      {tags.map(t => (
                        <span key={t} style={{
                          padding: '0.2rem 0.7rem',
                          background: '#fcfaf6',
                          border: '1px solid #b89446',
                          borderRadius: '999px',
                          fontSize: '0.75rem',
                          color: c.accent,
                          fontWeight: 600,
                        }}>{t}</span>
                      ))}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* ─── Model Benchmarks ─── */}
      <section style={{
        padding: '4rem 0',
        background: '#e9ded0',
        borderTop: '2px solid #b89446', borderBottom: '2px solid #b89446',
      }}>
        <div className="container">
          <div style={{ textAlign: 'center', marginBottom: '2.5rem' }}>
            <span className="badge badge-sky" style={{ marginBottom: '0.75rem' }}>Validated Performance</span>
            <h2 style={{ fontWeight: 900, color: '#242314' }}>Empirical Model Evaluation</h2>
          </div>

          <div className="card" style={{ padding: '0', overflow: 'hidden', border: '1.5px solid #242314' }}>
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.9rem' }}>
                <thead>
                  <tr style={{ background: '#4a492b', color: '#fcfaf6' }}>
                    {['Task', 'Algorithm', 'Metric', 'Score', 'Dataset'].map(h => (
                      <th key={h} style={{ padding: '1rem 1.25rem', fontSize: '0.75rem', fontWeight: 700, color: '#f5efe6', textTransform: 'uppercase', letterSpacing: '0.06em', borderBottom: '2px solid #b89446', whiteSpace: 'nowrap' }}>
                        {h}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {benchmarks.map(({ task, algo, metric, score, data }, i) => (
                    <tr key={task} style={{ borderBottom: i < benchmarks.length - 1 ? '1px solid rgba(184,148,70,0.45)' : 'none', transition: 'var(--transition)' }}
                      onMouseEnter={e => e.currentTarget.style.background = '#f5efe6'}
                      onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
                    >
                      <td style={{ padding: '1rem 1.25rem', fontWeight: 700, color: '#242314' }}>{task}</td>
                      <td style={{ padding: '1rem 1.25rem', color: 'var(--text-secondary)', fontSize: '0.87rem' }}>{algo}</td>
                      <td style={{ padding: '1rem 1.25rem', color: 'var(--text-secondary)', fontSize: '0.87rem' }}>{metric}</td>
                      <td style={{ padding: '1rem 1.25rem' }}>
                        <span style={{
                          color: '#242314', fontWeight: 800, fontSize: '0.92rem',
                          background: '#efe7dc',
                          padding: '0.2rem 0.6rem',
                          borderRadius: '6px',
                          border: '1px solid #b89446',
                        }}>{score}</span>
                      </td>
                      <td style={{ padding: '1rem 1.25rem', color: 'var(--text-muted)', fontSize: '0.82rem' }}>{data}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </section>

      {/* ─── Data Sources ─── */}
      <section style={{ padding: '4rem 0 5rem' }}>
        <div className="container">
          <div style={{ textAlign: 'center', marginBottom: '2.5rem' }}>
            <span className="badge badge-green" style={{ marginBottom: '0.75rem' }}>Verified Data</span>
            <h2 style={{ fontWeight: 900, color: '#242314' }}>Data Sources &amp; References</h2>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '1.25rem' }}>
            {[
              {
                title: 'Agricultural & Soil Databases',
                color: '#4a492b',
                items: [
                  'ICAR agronomic handbooks & crop calendars',
                  'ISRIC World Soil Information (SoilGrids 250m)',
                  'Karnataka State Dept. of Agriculture (KSDA)',
                  'Ministry of Agriculture & Farmers Welfare',
                ],
              },
              {
                title: 'Meteorological & Satellite Data',
                color: '#2c5f78',
                items: [
                  'India Meteorological Department (IMD) 1991–2025',
                  'NASA POWER Agroclimatology archive',
                  'NOAA Global Surface Summary of the Day',
                  'FAO-56 Irrigation & Drainage methodology',
                ],
              },
              {
                title: 'Yield & Production Records',
                color: '#92400e',
                items: [
                  'Karnataka Directorate of Economics & Statistics',
                  'GoI – District-wise area and production 1998–2014',
                  'APEDA commodity export records',
                  'APMC mandi price archives',
                ],
              },
            ].map(({ title, color, items }) => (
              <div key={title} className="card" style={{
                border: '1.5px solid #242314',
                background: 'linear-gradient(145deg, #fcfaf6 0%, #f2e8da 100%)',
              }}>
                <div style={{
                  marginBottom: '1rem', paddingBottom: '0.75rem',
                  borderBottom: '1px solid #b89446',
                }}>
                  <h4 style={{ margin: 0, color, fontSize: '0.98rem' }}>{title}</h4>
                </div>
                <ul style={{ margin: 0, paddingLeft: '1.2rem', color: 'var(--text-secondary)', fontSize: '0.87rem', lineHeight: 1.8 }}>
                  {items.map(item => <li key={item}>{item}</li>)}
                </ul>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
