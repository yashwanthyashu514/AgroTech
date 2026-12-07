import React, { useState, useEffect } from 'react';
import { useHealth } from '../hooks/useAgrotech';

const NAV_ITEMS = [
  { id: 'home',      label: 'Home',              icon: '🏠' },
  { id: 'assistant', label: 'AI Assistant (ರೈತಣ್ಣ)', icon: '👨‍🌾', badge: 'AI' },
  { id: 'recommend', label: 'Get Recommendations', icon: '🌾' },
  { id: 'weather',   label: 'Weather',            icon: '🌦️' },
  { id: 'about',     label: 'About',              icon: 'ℹ️' },
];

export function Navbar({ currentPage, onNavigate }) {
  const health = useHealth();
  const online = health?.status === 'healthy';
  const [scrolled, setScrolled] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 20);
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  return (
    <nav style={{
      position: 'sticky', top: 0, zIndex: 100,
      height: '68px',
      background: scrolled
        ? 'rgba(74, 73, 43, 0.97)'
        : '#4a492b',
      backdropFilter: 'blur(20px)',
      WebkitBackdropFilter: 'blur(20px)',
      borderBottom: '3px solid #bcaa94',
      transition: 'all 0.3s ease',
      boxShadow: scrolled ? '0 6px 24px rgba(36,35,20,0.28)' : '0 2px 10px rgba(36,35,20,0.12)',
      display: 'flex', alignItems: 'center',
    }}>
      <div style={{
        width: '100%', maxWidth: '1200px', margin: '0 auto',
        padding: '0 1.5rem',
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
      }}>
        {/* Logo */}
        <button
          onClick={() => onNavigate('home')}
          style={{
            display: 'flex', alignItems: 'center', gap: '0.6rem',
            background: 'none', border: 'none', cursor: 'pointer', padding: 0,
          }}
        >
          <div style={{
            width: 38, height: 38,
            background: 'rgba(188, 170, 148, 0.22)',
            border: '1px solid #bcaa94',
            borderRadius: 'var(--radius-sm)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontSize: '1.3rem',
          }}>🌾</div>
          <div style={{ textAlign: 'left' }}>
            <div style={{
              fontFamily: "'Space Grotesk', sans-serif",
              fontWeight: 800, fontSize: '1.2rem',
              color: '#fcfaf6',
              lineHeight: 1.1,
            }}>
              AgroTech
            </div>
            <div style={{ fontSize: '0.62rem', color: '#e6d9c9', fontWeight: 500, letterSpacing: '0.08em' }}>
              AI Agriculture Intelligence
            </div>
          </div>
        </button>

        {/* Desktop Nav */}
        <ul style={{ display: 'flex', alignItems: 'center', gap: '0.25rem', listStyle: 'none', margin: 0, padding: 0 }}>
          {NAV_ITEMS.map(({ id, label }) => (
            <li key={id}>
              <a
                href="#"
                onClick={e => { e.preventDefault(); onNavigate(id); }}
                style={{
                  display: 'inline-flex', alignItems: 'center',
                  padding: '0.45rem 0.9rem',
                  borderRadius: 'var(--radius-sm)',
                  fontSize: '0.9rem', fontWeight: currentPage === id ? 700 : 500,
                  color: currentPage === id ? '#242314' : '#f5efe6',
                  background: currentPage === id ? '#bcaa94' : 'transparent',
                  border: currentPage === id ? '1px solid #e6d9c9' : '1px solid transparent',
                  transition: 'all 0.2s ease',
                  textDecoration: 'none',
                }}
                onMouseEnter={e => { if (currentPage !== id) { e.currentTarget.style.color = '#ffffff'; e.currentTarget.style.background = 'rgba(188,170,148,0.18)'; } }}
                onMouseLeave={e => { if (currentPage !== id) { e.currentTarget.style.color = '#f5efe6'; e.currentTarget.style.background = 'transparent'; } }}
              >
                {label}
              </a>
            </li>
          ))}
        </ul>

        {/* Status + CTA */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          <div style={{
            display: 'flex', alignItems: 'center', gap: '0.45rem',
            fontSize: '0.78rem', color: online ? '#e9ded0' : '#fecaca',
          }}>
            <div style={{
              width: 7, height: 7, borderRadius: '50%',
              background: online ? '#bcaa94' : '#ef4444',
              boxShadow: online ? '0 0 8px rgba(188,170,148,0.85)' : '0 0 8px rgba(239,68,68,0.7)',
              animation: online ? 'pulse 2s infinite' : 'none',
            }} />
            <span>{online ? `AI Ready · ${health?.crops_available ?? 0} crops` : 'Connecting…'}</span>
          </div>

          <button
            className="btn"
            onClick={() => onNavigate('recommend')}
            style={{
              padding: '0.45rem 1.1rem',
              fontSize: '0.85rem',
              background: '#bcaa94',
              color: '#242314',
              fontWeight: 700,
              border: '1px solid #e9ded0',
              boxShadow: '0 2px 10px rgba(0,0,0,0.2)',
            }}
          >
            🌱 Analyse Farm
          </button>
        </div>
      </div>
    </nav>
  );
}
