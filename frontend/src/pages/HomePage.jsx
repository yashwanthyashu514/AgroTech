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
      icon: '📍',
      title: 'Location Intelligence',
      desc: 'Maps all 175 Karnataka taluks to agro-climatic zones, soil types, pH, NPK and organic carbon automatically.',
      color: '#4a492b',
    },
    {
      icon: '🌾',
      title: 'Crop Recommendation',
      desc: 'AI ranks 22 crops by suitability for your soil, season and climate — with downloadable crop PDF advisories.',
      color: '#5f5e39',
    },
    {
      icon: '🌦️',
      title: 'Weather Forecasting',
      desc: '60-day live-date district forecast with rain probability, mm estimates, irrigation advisories and PDF export.',
      color: '#2c5f78',
    },
    {
      icon: '📅',
      title: 'Growth Stage Prediction',
      desc: 'GDD heat-unit model calculates exact germination-to-harvest dates for every recommended crop.',
      color: '#73634f',
    },
    {
      icon: '📊',
      title: 'Yield Estimation',
      desc: 'LightGBM / XGBoost predicts tonnes per hectare from soil chemistry, rainfall and 18k historical records.',
      color: '#92400e',
    },
    {
      icon: '💡',
      title: 'Multimodal Farmer AI',
      desc: 'Raitanna identifies plants, detects foliar diseases, reads Soil Health Card PDFs & speaks Kannada, English, and Hindi.',
      color: '#4a492b',
    },
  ];

  const stats = [
    { val: '22', label: 'Crops', sub: 'Supported' },
    { val: '30', label: 'Districts', sub: 'Karnataka' },
    { val: '34yr', label: 'Weather', sub: 'History' },
    { val: '99.5%', label: 'Accuracy', sub: 'Model Score' },
  ];

  return (
    <div style={{ overflow: 'hidden' }}>
      {/* ═══ HERO ═══ */}
      <section style={{ position: 'relative', height: '100vh', minHeight: '650px', display: 'flex', alignItems: 'center', overflow: 'hidden' }}>
        {/* Parallax background */}
        <div
          ref={heroRef}
          style={{
            position: 'absolute',
            inset: '-15% 0',
            backgroundImage: 'url(/agriculture.jpg)',
            backgroundSize: 'cover',
            backgroundPosition: 'center 40%',
            filter: 'brightness(0.35) saturate(1.2)',
            willChange: 'transform',
          }}
        />

        {/* Overlays */}
        <div style={{
          position: 'absolute', inset: 0,
          background: 'linear-gradient(180deg, rgba(74,73,43,0.72) 0%, rgba(53,52,31,0.82) 60%, rgba(36,35,20,0.95) 100%)',
        }} />
        <div style={{
          position: 'absolute', inset: 0,
          background: 'radial-gradient(ellipse 60% 70% at 30% 40%, rgba(188,170,148,0.18) 0%, transparent 65%)',
        }} />

        {/* Floating particles */}
        {[...Array(6)].map((_, i) => (
          <div key={i} style={{
            position: 'absolute',
            width: `${[6,4,8,5,7,4][i]}px`,
            height: `${[6,4,8,5,7,4][i]}px`,
            borderRadius: '50%',
            background: `rgba(188,170,148,${[0.6,0.4,0.5,0.7,0.3,0.5][i]})`,
            left: `${[15,72,88,8,55,40][i]}%`,
            top: `${[25,40,65,70,20,55][i]}%`,
            animation: `float-particle ${[4,5,6,4.5,5.5,6.5][i]}s ease-in-out infinite`,
            animationDelay: `${[0,1,2,0.5,1.5,2.5][i]}s`,
            boxShadow: '0 0 10px rgba(188,170,148,0.5)',
          }} />
        ))}

        <div className="container" style={{ position: 'relative', zIndex: 2 }}>
          <div style={{ maxWidth: '720px' }}>
            <div style={{ marginBottom: '1.5rem', display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
              <span style={{ background: '#bcaa94', color: '#242314', borderRadius: '999px', fontWeight: 700, fontSize: '0.8rem', padding: '0.4rem 1rem' }}>
                🌱 Karnataka Agriculture AI
              </span>
              <span style={{ background: 'rgba(252,250,246,0.15)', color: '#f5efe6', border: '1px solid #bcaa94', borderRadius: '999px', fontWeight: 600, fontSize: '0.8rem', padding: '0.4rem 1rem' }}>
                Olive & Sand Editorial Edition
              </span>
            </div>

            <h1 style={{
              fontSize: 'clamp(2.4rem, 6vw, 4rem)',
              fontWeight: 900,
              lineHeight: 1.1,
              marginBottom: '1.5rem',
              letterSpacing: '-0.03em',
            }}>
              <span style={{ color: '#fcfaf6' }}>
                Grow Smarter,
              </span>
              <br />
              <span style={{ color: '#bcaa94' }}>Not by Chance</span>
            </h1>

            <p style={{
              fontSize: 'clamp(1rem, 2vw, 1.2rem)',
              color: '#e9ded0',
              lineHeight: 1.7,
              marginBottom: '2.5rem',
              maxWidth: '580px',
            }}>
              Enter your location and season. Our AI analyses 34 years of weather,
              soil chemistry and 18,000+ yield records to tell you exactly what to grow,
              when to grow it, and download ready-to-print field PDF reports.
            </p>

            <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', marginBottom: '3.5rem' }}>
              <button
                className="btn btn-lg"
                onClick={() => onNavigate('assistant')}
                style={{
                  background: '#bcaa94',
                  color: '#242314',
                  fontWeight: 800,
                  border: '1px solid #fcfaf6',
                  boxShadow: '0 8px 28px rgba(0,0,0,0.3)',
                  fontSize: '1.05rem',
                  padding: '1rem 2.2rem',
                }}
              >
                👨‍🌾 Open AI Agriculture Assistant (ರೈತಣ್ಣ)
              </button>
              <button
                className="btn btn-lg"
                onClick={() => onNavigate('recommend')}
                style={{
                  background: 'rgba(252,250,246,0.12)',
                  color: '#fcfaf6',
                  border: '1px solid #bcaa94',
                  fontSize: '1.05rem',
                  padding: '1rem 2rem',
                }}
              >
                🌱 Crop Recommendation
              </button>
              <button
                className="btn btn-lg"
                onClick={() => onNavigate('weather')}
                style={{
                  background: 'rgba(252,250,246,0.08)',
                  border: '1px solid rgba(252,250,246,0.3)',
                  color: '#f5efe6',
                }}
              >
                🌦️ Check Weather Forecast
              </button>
            </div>

            {/* Stats Row */}
            <div style={{ display: 'flex', gap: '2.5rem', flexWrap: 'wrap' }}>
              {stats.map(({ val, label, sub }) => (
                <div key={label}>
                  <div style={{
                    fontSize: 'clamp(1.8rem,4vw,2.4rem)',
                    fontWeight: 900,
                    color: '#bcaa94',
                    lineHeight: 1,
                  }}>{val}</div>
                  <div style={{ fontSize: '0.9rem', fontWeight: 700, color: '#fcfaf6', marginTop: '0.2rem' }}>{label}</div>
                  <div style={{ fontSize: '0.75rem', color: '#e9ded0' }}>{sub}</div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Scroll indicator */}
        <div style={{
          position: 'absolute', bottom: '2.5rem', left: '50%', transform: 'translateX(-50%)',
          display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '0.5rem',
          color: 'rgba(255,255,255,0.4)', fontSize: '0.75rem', letterSpacing: '0.1em',
          animation: 'bounce-down 2s ease-in-out infinite',
        }}>
          <span>SCROLL</span>
          <svg width="16" height="20" viewBox="0 0 16 20" fill="none">
            <path d="M8 0v16M1 9l7 7 7-7" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
          </svg>
        </div>
      </section>

      {/* ═══ FEATURES ═══ */}
      <section style={{ padding: '5.5rem 0', position: 'relative', background: 'var(--bg-base)' }}>
        <div className="container">
          <div style={{ textAlign: 'center', marginBottom: '3.5rem' }}>
            <span className="badge badge-green" style={{ marginBottom: '1rem' }}>Platform Capabilities</span>
            <h2 style={{
              fontSize: 'clamp(1.8rem, 4vw, 2.8rem)',
              fontWeight: 900,
              marginBottom: '1rem',
              color: '#242314',
            }}>
              Five AI Modules, One Platform
            </h2>
            <p style={{ maxWidth: '500px', margin: '0 auto', fontSize: '1.05rem', color: 'var(--text-secondary)' }}>
              End-to-end decision support — from soil analysis to harvest yield estimation.
            </p>
          </div>

          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
            gap: '1.5rem',
          }}>
            {features.map(({ icon, title, desc, color }, i) => (
              <div
                key={title}
                className="card"
                style={{
                  cursor: 'default',
                  animation: 'fadeIn 0.5s ease forwards',
                  animationDelay: `${i * 0.08}s`,
                  opacity: 0,
                  border: '1px solid #bcaa94',
                }}
              >
                <div style={{
                  width: 56, height: 56,
                  background: '#efe7dc',
                  border: `1px solid ${color}55`,
                  borderRadius: 'var(--radius-md)',
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  fontSize: '1.7rem', marginBottom: '1.25rem',
                }}>
                  {icon}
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
        padding: '5.5rem 0',
        background: '#e9ded0',
        borderTop: '2px solid #bcaa94',
        borderBottom: '2px solid #bcaa94',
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
              { num: '01', title: 'Select Your Location', desc: 'Pick your Karnataka district and taluk. AI auto-loads your soil chemistry, agro zone and 34-yr rainfall baseline.', icon: '📍' },
              { num: '02', title: 'Choose Your Season', desc: 'Kharif, Rabi or Summer. Add your sowing date for precision GDD-based growth stage timelines.', icon: '📅' },
              { num: '03', title: 'Get AI Recommendations & PDFs', desc: 'Ranked crop list with suitability scores, yield estimates, growth stages and downloadable PDF reports.', icon: '🌾' },
            ].map(({ num, title, desc, icon }) => (
              <div key={num} style={{ display: 'flex', gap: '1.5rem', marginBottom: '2rem' }}>
                <div style={{
                  flexShrink: 0,
                  width: 56, height: 56,
                  background: '#4a492b',
                  color: '#fcfaf6',
                  border: '2px solid #bcaa94',
                  borderRadius: '50%',
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  fontSize: '1.3rem',
                }}>
                  {icon}
                </div>
                <div>
                  <div style={{ fontSize: '0.7rem', fontWeight: 700, color: '#4a492b', letterSpacing: '0.15em', marginBottom: '0.35rem' }}>STEP {num}</div>
                  <h3 style={{ fontSize: '1.1rem', marginBottom: '0.4rem', color: '#242314' }}>{title}</h3>
                  <p style={{ fontSize: '0.9rem', margin: 0, color: '#4a492b' }}>{desc}</p>
                </div>
              </div>
            ))}

            <button
              className="btn btn-primary btn-lg"
              onClick={() => onNavigate('recommend')}
              style={{ marginTop: '1rem' }}
            >
              🌱 Start Now — It&apos;s Free
            </button>
          </div>
        </div>
      </section>

      {/* ═══ CTA BANNER ═══ */}
      <section style={{
        padding: '5rem 0',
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
            borderRadius: '999px',
            fontSize: '0.85rem',
            marginBottom: '1.5rem',
          }}>
            ✨ Free · Instant PDF Advisory Reports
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
              style={{ background: '#bcaa94', color: '#242314', fontWeight: 800 }}
            >
              🌾 Analyse My Farm
            </button>
            <button
              className="btn btn-lg"
              onClick={() => onNavigate('about')}
              style={{ background: 'transparent', border: '1px solid #bcaa94', color: '#fcfaf6' }}
            >
              Learn How It Works
            </button>
          </div>
        </div>
      </section>

      {/* Keyframe styles */}
      <style>{`
        @keyframes float-particle {
          0%, 100% { transform: translateY(0px) scale(1); opacity: 0.6; }
          50% { transform: translateY(-20px) scale(1.2); opacity: 1; }
        }
        @keyframes bounce-down {
          0%, 100% { transform: translateX(-50%) translateY(0); }
          50% { transform: translateX(-50%) translateY(8px); }
        }
        .btn-ghost {
          background: transparent;
          border: 1px solid var(--border);
          color: var(--text-secondary);
        }
        .btn-ghost:hover {
          background: rgba(34,197,94,0.07);
          border-color: var(--border-hover);
          color: var(--green-400);
        }
      `}</style>
    </div>
  );
}
