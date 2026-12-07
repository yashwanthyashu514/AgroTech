import React, { useEffect, useRef } from 'react';

export function HomePage({ onNavigate }) {
  const heroRef = useRef(null);

  // Parallax effect on hero image
  useEffect(() => {
    const handleScroll = () => {
      if (heroRef.current) {
        heroRef.current.style.transform = `translateY(${window.scrollY * 0.35}px)`;
      }
    };
    window.addEventListener('scroll', handleScroll, { passive: true });
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const features = [
    {
      code: '01',
      title: 'Location Intelligence',
      desc: 'Maps all 175 Karnataka taluks to agro-climatic zones, soil types, pH, NPK and organic carbon automatically.',
    },
    {
      code: '02',
      title: 'Crop Recommendation',
      desc: 'AI ranks 22 crops by suitability for your soil, season and climate — with downloadable crop PDF advisories.',
    },
    {
      code: '03',
      title: 'Weather Forecasting',
      desc: '60-day live-date district forecast with rain probability, mm estimates, irrigation advisories and PDF export.',
    },
    {
      code: '04',
      title: 'Growth Stage Prediction',
      desc: 'GDD heat-unit model calculates exact germination-to-harvest dates for every recommended crop.',
    },
    {
      code: '05',
      title: 'Yield Estimation',
      desc: 'LightGBM / XGBoost predicts tonnes per hectare from soil chemistry, rainfall and 18k historical records.',
    },
    {
      code: '06',
      title: 'Multimodal Farmer AI',
      desc: 'Raitanna identifies plants, detects foliar diseases, reads Soil Health Card PDFs & speaks Kannada, English, and Hindi.',
    },
  ];

  const stats = [
    { val: '22', label: 'Crops', sub: 'Supported' },
    { val: '30', label: 'Districts', sub: 'Karnataka' },
    { val: '34yr', label: 'Weather', sub: 'History' },
    { val: '99.5%', label: 'Accuracy', sub: 'Model Score' },
  ];

  return (
    <div style={{ overflow: 'hidden', width: '100%', minWidth: 0 }}>
      {/* ═══ HERO ═══ */}
      <section style={{ position: 'relative', minHeight: '620px', padding: '4.5rem 0', display: 'flex', alignItems: 'center', overflow: 'hidden', borderBottom: '3px solid #b89446' }}>
        <div
          ref={heroRef}
          style={{
            position: 'absolute',
            inset: '-15% 0',
            backgroundImage: 'url(/agriculture.jpg)',
            backgroundSize: 'cover',
            backgroundPosition: 'center 40%',
            filter: 'brightness(0.35) saturate(1.1)',
            willChange: 'transform',
          }}
        />

        <div style={{
          position: 'absolute', inset: 0,
          background: 'linear-gradient(180deg, rgba(74,73,43,0.78) 0%, rgba(53,52,31,0.88) 60%, rgba(36,35,20,0.96) 100%)',
        }} />

        <div className="container" style={{ position: 'relative', zIndex: 2 }}>
          <div style={{ maxWidth: '720px' }}>
            <div style={{ marginBottom: '1.5rem', display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
              <span style={{ background: '#bcaa94', color: '#242314', border: '1.5px solid #b89446', borderRadius: '999px', fontWeight: 700, fontSize: '0.8rem', padding: '0.4rem 1rem' }}>
                Karnataka Agriculture AI
              </span>
              <span style={{ background: 'rgba(252,250,246,0.12)', color: '#f5efe6', border: '1.5px solid #b89446', borderRadius: '999px', fontWeight: 600, fontSize: '0.8rem', padding: '0.4rem 1rem' }}>
                Olive, Sand &amp; Gold Edition
              </span>
            </div>

            <h1 style={{
              fontSize: 'clamp(2.4rem, 6vw, 4rem)',
              fontWeight: 900,
              lineHeight: 1.1,
              marginBottom: '1.5rem',
              letterSpacing: '-0.03em',
            }}>
              <span style={{ color: '#fcfaf6' }}>Grow Smarter,</span>
              <br />
              <span style={{ color: '#bcaa94' }}>Not by Chance</span>
            </h1>

            <p style={{
              fontSize: 'clamp(1rem, 2vw, 1.15rem)',
              color: '#e9ded0',
              lineHeight: 1.7,
              marginBottom: '2.25rem',
              maxWidth: '580px',
            }}>
              Enter your location and season. Our AI analyses 34 years of weather,
              soil chemistry and 18,000+ yield records to tell you exactly what to grow,
              when to grow it, and download ready-to-print field PDF reports.
            </p>

            <div style={{ display: 'flex', gap: '0.9rem', flexWrap: 'wrap', marginBottom: '3rem' }}>
              <button
                className="btn btn-lg"
                onClick={() => onNavigate('assistant')}
                style={{
                  background: '#bcaa94',
                  color: '#242314',
                  fontWeight: 800,
                  border: '2px solid #b89446',
                  boxShadow: '0 8px 28px rgba(0,0,0,0.3)',
                  fontSize: '1rem',
                  padding: '0.9rem 1.85rem',
                }}
              >
                Open AI Agriculture Assistant (ರೈತಣ್ಣ)
              </button>
              <button
                className="btn btn-lg"
                onClick={() => onNavigate('recommend')}
                style={{
                  background: 'rgba(252,250,246,0.12)',
                  color: '#fcfaf6',
                  border: '1.5px solid #b89446',
                  fontSize: '1rem',
                  padding: '0.9rem 1.75rem',
                }}
              >
                Crop Recommendation
              </button>
              <button
                className="btn btn-lg"
                onClick={() => onNavigate('weather')}
                style={{
                  background: 'rgba(252,250,246,0.08)',
                  border: '1.5px solid #bcaa94',
                  color: '#f5efe6',
                  fontSize: '1rem',
                  padding: '0.9rem 1.75rem',
                }}
              >
                Check Weather Forecast
              </button>
            </div>

            {/* Stats Row */}
            <div style={{ display: 'flex', gap: '2.5rem', flexWrap: 'wrap' }}>
              {stats.map(({ val, label, sub }) => (
                <div key={label} style={{ borderLeft: '2px solid #b89446', paddingLeft: '0.85rem' }}>
                  <div style={{
                    fontSize: 'clamp(1.7rem,4vw,2.2rem)',
                    fontWeight: 900,
                    color: '#d4b46a',
                    lineHeight: 1,
                  }}>{val}</div>
                  <div style={{ fontSize: '0.9rem', fontWeight: 700, color: '#fcfaf6', marginTop: '0.2rem' }}>{label}</div>
                  <div style={{ fontSize: '0.75rem', color: '#e9ded0' }}>{sub}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* ═══ FEATURES ═══ */}
      <section style={{ padding: '5rem 0', position: 'relative', background: 'var(--bg-base)' }}>
        <div className="container">
          <div style={{ textAlign: 'center', marginBottom: '3.25rem' }}>
            <span className="badge badge-green" style={{ marginBottom: '1rem' }}>Platform Capabilities</span>
            <h2 style={{
              fontSize: 'clamp(1.8rem, 4vw, 2.7rem)',
              fontWeight: 900,
              marginBottom: '1rem',
              color: '#242314',
            }}>
              Five AI Modules, One Platform
            </h2>
            <p style={{ maxWidth: '500px', margin: '0 auto', fontSize: '1.02rem', color: 'var(--text-secondary)' }}>
              End-to-end decision support — from soil analysis to harvest yield estimation.
            </p>
          </div>

          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(290px, 1fr))',
            gap: '1.5rem',
          }}>
            {features.map(({ code, title, desc }, i) => (
              <div
                key={title}
                className="card"
                style={{
                  cursor: 'default',
                  animation: 'fadeIn 0.5s ease forwards',
                  animationDelay: `${i * 0.08}s`,
                  opacity: 0,
                  border: '1.5px solid #242314',
                }}
              >
                <div style={{
                  display: 'inline-block',
                  padding: '0.35rem 0.75rem',
                  background: '#4a492b',
                  border: '1.5px solid #b89446',
                  borderRadius: 'var(--radius-sm)',
                  fontSize: '0.82rem',
                  fontWeight: 800,
                  color: '#fcfaf6',
                  marginBottom: '1rem',
                  letterSpacing: '0.08em',
                }}>
                  MODULE {code}
                </div>
                <h3 style={{ marginBottom: '0.6rem', fontSize: '1.1rem', color: '#242314' }}>{title}</h3>
                <p style={{ fontSize: '0.88rem', margin: 0, lineHeight: 1.65, color: 'var(--text-secondary)' }}>{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ═══ HOW IT WORKS ═══ */}
      <section style={{
        padding: '5rem 0',
        background: '#e9ded0',
        borderTop: '2px solid #b89446',
        borderBottom: '2px solid #b89446',
        position: 'relative',
        overflow: 'hidden',
      }}>
        <div style={{
          position: 'absolute', right: 0, top: 0, bottom: 0, width: '45%',
          backgroundImage: 'url(/agriculture.jpg)',
          backgroundSize: 'cover',
          backgroundPosition: 'center',
          opacity: 0.14,
          maskImage: 'linear-gradient(to left, rgba(0,0,0,0.8) 0%, transparent 100%)',
          WebkitMaskImage: 'linear-gradient(to left, rgba(0,0,0,0.8) 0%, transparent 100%)',
        }} />

        <div className="container" style={{ position: 'relative' }}>
          <div style={{ maxWidth: '560px' }}>
            <span className="badge badge-green" style={{ marginBottom: '1rem' }}>How It Works</span>
            <h2 style={{ marginBottom: '1rem', fontWeight: 900, color: '#242314' }}>From Field to Forecast in 30 Seconds</h2>
            <p style={{ marginBottom: '2.5rem', color: '#4a492b' }}>
              No sensors. No field visits. Just your district and season — the AI handles everything else.
            </p>

            {[
              { num: '01', title: 'Select Your Location', desc: 'Pick your Karnataka district and taluk. AI auto-loads your soil chemistry, agro zone and 34-yr rainfall baseline.' },
              { num: '02', title: 'Choose Your Season', desc: 'Kharif, Rabi or Summer. Add your sowing date for precision GDD-based growth stage timelines.' },
              { num: '03', title: 'Get AI Recommendations & PDFs', desc: 'Ranked crop list with suitability scores, yield estimates, growth stages and downloadable PDF reports.' },
            ].map(({ num, title, desc }) => (
              <div key={num} style={{ display: 'flex', gap: '1.25rem', marginBottom: '1.85rem' }}>
                <div style={{
                  flexShrink: 0,
                  width: 48, height: 48,
                  background: '#4a492b',
                  color: '#fcfaf6',
                  border: '2px solid #b89446',
                  borderRadius: '50%',
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  fontSize: '0.9rem', fontWeight: 800,
                }}>
                  {num}
                </div>
                <div>
                  <div style={{ fontSize: '0.7rem', fontWeight: 700, color: '#4a492b', letterSpacing: '0.15em', marginBottom: '0.25rem' }}>STEP {num}</div>
                  <h3 style={{ fontSize: '1.1rem', marginBottom: '0.35rem', color: '#242314' }}>{title}</h3>
                  <p style={{ fontSize: '0.9rem', margin: 0, color: '#4a492b' }}>{desc}</p>
                </div>
              </div>
            ))}

            <button
              className="btn btn-primary btn-lg"
              onClick={() => onNavigate('recommend')}
              style={{ marginTop: '0.75rem' }}
            >
              Start Now — It&apos;s Free
            </button>
          </div>
        </div>
      </section>

      {/* ═══ CTA BANNER ═══ */}
      <section style={{
        padding: '4.5rem 0',
        position: 'relative',
        overflow: 'hidden',
        background: '#4a492b',
        color: '#fcfaf6',
      }}>
        <div style={{
          position: 'absolute', inset: 0,
          backgroundImage: 'url(/agriculture.jpg)',
          backgroundSize: 'cover',
          backgroundPosition: 'center 60%',
          opacity: 0.14,
        }} />

        <div className="container" style={{ position: 'relative', textAlign: 'center' }}>
          <div style={{
            display: 'inline-block',
            padding: '0.45rem 1.2rem',
            background: '#bcaa94',
            color: '#242314',
            fontWeight: 700,
            border: '1.5px solid #b89446',
            borderRadius: '999px',
            fontSize: '0.85rem',
            marginBottom: '1.5rem',
          }}>
            Free · Instant PDF Advisory Reports
          </div>
          <h2 style={{
            fontSize: 'clamp(1.8rem,4vw,3rem)',
            fontWeight: 900,
            marginBottom: '1rem',
            color: '#fcfaf6',
          }}>
            Ready to know what to plant?
          </h2>
          <p style={{ maxWidth: '480px', margin: '0 auto 2.5rem', fontSize: '1.05rem', color: '#e9ded0' }}>
            Takes 30 seconds. Pick your district and season — the AI does the rest.
          </p>
          <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center', flexWrap: 'wrap' }}>
            <button
              className="btn btn-lg"
              onClick={() => onNavigate('recommend')}
              style={{ background: '#bcaa94', color: '#242314', fontWeight: 800, border: '2px solid #b89446' }}
            >
              Analyse My Farm
            </button>
            <button
              className="btn btn-lg"
              onClick={() => onNavigate('about')}
              style={{ background: 'transparent', border: '1.5px solid #b89446', color: '#fcfaf6' }}
            >
              Learn How It Works
            </button>
          </div>
        </div>
      </section>
    </div>
  );
}
