import React, { useState } from 'react';
import { Navbar } from './components/Navbar';
import { HomePage } from './pages/HomePage';
import { RecommendPage } from './pages/RecommendPage';
import { WeatherPage } from './pages/WeatherPage';
import { AboutPage } from './pages/AboutPage';
import { AIAssistantPage } from './pages/AIAssistantPage';
import { RaithannaChatWidget } from './components/RaithannaChatWidget';

export default function App() {
  const [currentPage, setCurrentPage] = useState('assistant');

  const navigateTo = (page) => {
    setCurrentPage(page);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      <Navbar currentPage={currentPage} onNavigate={navigateTo} />

      <main style={{ flex: 1 }}>
        {currentPage === 'home' && <HomePage onNavigate={navigateTo} />}
        {currentPage === 'assistant' && <AIAssistantPage />}
        {currentPage === 'recommend' && <RecommendPage />}
        {currentPage === 'weather' && <WeatherPage />}
        {currentPage === 'about' && <AboutPage />}
      </main>

      {/* Raithanna (ರೈತಣ್ಣ) AI Farmer Assistant Chatbot Plugin - Only show floating widget when not on full assistant page */}
      {currentPage !== 'assistant' && <RaithannaChatWidget />}

      <footer style={{
        borderTop: '3px solid #bcaa94',
        padding: '2.25rem 1.5rem',
        background: '#4a492b',
        color: '#f5efe6',
        marginTop: 'auto'
      }}>
        <div style={{
          maxWidth: '1200px',
          margin: '0 auto',
          display: 'flex',
          flexWrap: 'wrap',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: '1rem',
          fontSize: '0.85rem',
          color: '#e6d9c9'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
            <span style={{ fontSize: '1.2rem' }}>🌾</span>
            <span style={{ fontWeight: 700, color: '#fcfaf6' }}>AgroTech</span>
            <span>· AI Decision Support for Sustainable Agriculture</span>
          </div>
          <div>
            Powered by IMD, ICAR & ISRIC SoilGrids datasets · Production v1.0
          </div>
        </div>
      </footer>
    </div>
  );
}
