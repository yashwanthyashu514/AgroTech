import React, { useEffect, useRef, useState } from 'react';

const KEYPAD_BUTTONS = [
  { digit: '1', sub: 'Weather' },
  { digit: '2', sub: 'Crops' },
  { digit: '3', sub: 'Disease' },
  { digit: '4', sub: 'Schemes' },
  { digit: '5', sub: 'Mandi' },
  { digit: '6', sub: 'Soil NPK' },
  { digit: '7', sub: 'Pests' },
  { digit: '8', sub: 'Organic' },
  { digit: '9', sub: 'Credits' },
  { digit: '*', sub: 'Repeat' },
  { digit: '0', sub: 'Live AI' },
  { digit: '#', sub: 'End Call' },
];

export function VoiceIVRPage() {
  const [regionsData, setRegionsData] = useState(null);
  const [stateName, setStateName] = useState('Karnataka');
  const [district, setDistrict] = useState('Haveri');
  const [preferredLang, setPreferredLang] = useState('auto');

  const [wallet, setWallet] = useState(null);
  const [callSession, setCallSession] = useState(null);
  const [transcript, setTranscript] = useState([]);
  const [recentCalls, setRecentCalls] = useState([]);

  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [elapsedSec, setElapsedSec] = useState(0);
  const [listening, setListening] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [autoListen, setAutoListen] = useState(true);

  const recognitionRef = useRef(null);
  const lastBilledSecRef = useRef(0);
  const callSessionRef = useRef(null);
  const transcriptEndRef = useRef(null);

  useEffect(() => {
    callSessionRef.current = callSession;
  }, [callSession]);

  useEffect(() => {
    transcriptEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [transcript, loading]);

  const loadWalletAndCalls = async () => {
    try {
      const [wRes, cRes] = await Promise.all([
        fetch('/api/v1/ivr/wallet'),
        fetch('/api/v1/ivr/calls?limit=10'),
      ]);
      if (wRes.ok) setWallet(await wRes.json());
      if (cRes.ok) {
        const cj = await cRes.json();
        setRecentCalls(cj.calls || []);
      }
    } catch {
      // ignore initial load error
    }
  };

  useEffect(() => {
    fetch('/api/v1/ivr/regions')
      .then(r => r.json())
      .then(d => {
        setRegionsData(d);
        if (d.states?.Karnataka?.districts?.includes('Haveri')) {
          setStateName('Karnataka');
          setDistrict('Haveri');
        }
      })
      .catch(() => {});
    loadWalletAndCalls();
  }, []);

  // Call timer
  useEffect(() => {
    if (!callSession || callSession.status !== 'active') return;
    const timer = setInterval(() => {
      setElapsedSec(s => s + 1);
    }, 1000);
    return () => clearInterval(timer);
  }, [callSession]);

  const statesList = regionsData ? Object.keys(regionsData.states) : ['Karnataka', 'Jammu & Kashmir'];
  const currentStateMeta = regionsData?.states?.[stateName];
  const districtsList = currentStateMeta?.districts || ['Haveri', 'Davanagere'];
  const languagesMap = regionsData?.languages || {};

  const speakResponse = (text, locale, resumeMic = false) => {
    if (!window.speechSynthesis || !text) {
      if (resumeMic && autoListen && callSessionRef.current?.status === 'active') {
        startVoiceRecognition(locale);
      }
      return;
    }
    window.speechSynthesis.cancel();
    const clean = text.replace(/[*_`#[\]]/g, '');
    const utt = new SpeechSynthesisUtterance(clean);
    utt.lang = locale || 'kn-IN';
    utt.rate = 0.98;
    utt.onend = () => {
      setSpeaking(false);
      if (resumeMic && autoListen && callSessionRef.current?.status === 'active') {
        startVoiceRecognition(locale);
      }
    };
    utt.onerror = () => setSpeaking(false);
    setSpeaking(true);
    window.speechSynthesis.speak(utt);
  };

  const handleStartCall = async () => {
    setError(null);
    setLoading(true);
    try {
      const res = await fetch('/api/v1/ivr/call/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          state_name: stateName,
          district,
          preferred_lang: preferredLang === 'auto' ? null : preferredLang,
          channel: 'web_ivr',
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);

      setElapsedSec(0);
      lastBilledSecRef.current = 0;
      setCallSession({
        call_id: data.call_id,
        booking_ref: data.booking_ref,
        status: data.status,
        detected_lang: data.detected_lang,
        speech_locale: data.speech_locale,
        region: data.region,
      });
      setWallet(data.wallet);
      setTranscript([
        {
          id: `ivr-${Date.now()}`,
          sender: 'ivr',
          text: data.reply,
          speakText: data.speakable_reply,
          locale: data.speech_locale,
          lang: data.detected_lang,
          stage: 'MAIN_MENU',
        },
      ]);
      speakResponse(data.speakable_reply, data.speech_locale, autoListen);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleTurn = async ({ digit = null, text = null }) => {
    const activeCall = callSessionRef.current;
    if (!activeCall || activeCall.status !== 'active') {
      setError('Start an IVR call first before sending keypad digits or voice queries.');
      return;
    }
    if (!digit && !text?.trim()) return;

    if (window.speechSynthesis) window.speechSynthesis.cancel();
    setSpeaking(false);

    const callerLabel = digit ? `[DTMF KEY ${digit}]` : text.trim();
    setTranscript(prev => [
      ...prev,
      { id: `caller-${Date.now()}`, sender: 'caller', text: callerLabel },
    ]);
    if (text) setInput('');
    setLoading(true);
    setError(null);

    const deltaSecs = Math.max(15, elapsedSec - lastBilledSecRef.current);
    lastBilledSecRef.current = elapsedSec;

    try {
      const res = await fetch('/api/v1/ivr/call/turn', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          call_id: activeCall.call_id,
          digit,
          transcript: text ? text.trim() : null,
          elapsed_seconds: deltaSecs,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);

      setWallet(data.wallet);
      setCallSession(prev => prev ? {
        ...prev,
        status: data.status,
        detected_lang: data.detected_lang,
        speech_locale: data.speech_locale,
        region: data.region,
      } : null);

      setTranscript(prev => [
        ...prev,
        {
          id: `ivr-${Date.now()}`,
          sender: 'ivr',
          text: data.reply,
          speakText: data.speakable_reply,
          locale: data.speech_locale,
          lang: data.detected_lang,
          langName: data.language_name,
          stage: data.ivr_stage,
          sources: data.sources || [],
        },
      ]);

      if (data.should_end) {
        if (recognitionRef.current) recognitionRef.current.stop();
        setListening(false);
        loadWalletAndCalls();
      }
      speakResponse(data.speakable_reply, data.speech_locale, !data.should_end && autoListen);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleEndCall = async () => {
    const activeCall = callSessionRef.current;
    if (!activeCall) return;
    if (recognitionRef.current) recognitionRef.current.stop();
    if (window.speechSynthesis) window.speechSynthesis.cancel();
    setListening(false);
    setSpeaking(false);

    try {
      const res = await fetch('/api/v1/ivr/call/end', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          call_id: activeCall.call_id,
          total_duration_seconds: elapsedSec,
        }),
      });
      const data = await res.json();
      if (res.ok) {
        setWallet(data.wallet);
        setCallSession(prev => prev ? { ...prev, status: 'completed' } : null);
        setTranscript(prev => [
          ...prev,
          {
            id: `end-${Date.now()}`,
            sender: 'ivr',
            text: `Call Ended. Ref: ${data.booking_ref} | Duration: ${data.duration_seconds}s | Billed: Rs ${data.credits_deducted_rs} | Remaining Balance: Rs ${data.wallet.balance_rupees} (${data.wallet.minutes_remaining} Min)`,
            stage: 'COMPLETED',
          },
        ]);
        loadWalletAndCalls();
      }
    } catch (e) {
      setError(e.message);
    }
  };

  const handleRecharge = async (packId) => {
    setError(null);
    try {
      const res = await fetch('/api/v1/ivr/wallet/recharge', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ wallet_id: 'default_farmer', pack_id: packId }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
      setWallet(data);
    } catch (e) {
      setError(e.message);
    }
  };

  const startVoiceRecognition = (overrideLocale = null) => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setError('Browser Speech Recognition is unavailable. Type your question in any language below.');
      return;
    }
    try {
      if (window.speechSynthesis) window.speechSynthesis.cancel();
      setSpeaking(false);
      const rec = new SpeechRecognition();
      rec.continuous = false;
      rec.interimResults = false;
      rec.lang = overrideLocale || callSessionRef.current?.speech_locale || 'kn-IN';

      rec.onresult = (evt) => {
        const spoken = evt.results?.[0]?.[0]?.transcript;
        setListening(false);
        if (spoken && spoken.trim()) {
          handleTurn({ text: spoken.trim() });
        }
      };
      rec.onerror = () => setListening(false);
      rec.onend = () => setListening(false);

      recognitionRef.current = rec;
      rec.start();
      setListening(true);
    } catch {
      setListening(false);
    }
  };

  const formatTimer = (secs) => {
    const m = String(Math.floor(secs / 60)).padStart(2, '0');
    const s = String(secs % 60).padStart(2, '0');
    return `${m}:${s}`;
  };

  return (
    <div style={{ width: '100%', maxWidth: '1200px', minWidth: 0, margin: '0 auto', padding: '1.75rem 1.25rem 4rem' }}>

      {/* Hero Header */}
      <div style={{
        background: 'linear-gradient(135deg, #4a492b 0%, #35341f 100%)',
        border: '2px solid #b89446',
        borderRadius: '18px',
        padding: '1.5rem 1.75rem',
        marginBottom: '1.5rem',
        color: '#fcfaf6',
        display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '1rem',
        boxShadow: '0 8px 28px rgba(36, 35, 20, 0.2)',
      }}>
        <div style={{ minWidth: '260px', flex: 1 }}>
          <div style={{ fontSize: '0.75rem', fontWeight: 700, letterSpacing: '0.1em', color: '#d4b46a', textTransform: 'uppercase', marginBottom: '0.35rem' }}>
            All-India Multilingual IVR &amp; Voice Call Agent · Terminal &amp; Web Ready
          </div>
          <h1 style={{ fontSize: 'clamp(1.5rem, 3vw, 2.1rem)', fontWeight: 900, margin: '0 0 0.4rem', color: '#fcfaf6' }}>
            Kisan Voice IVR Helpline Desk
          </h1>
          <p style={{ margin: 0, fontSize: '0.92rem', color: '#e9ded0', maxWidth: '720px' }}>
            Guided cylinder-booking style IVR keypad + real-time multilingual voice AI. Automatically detects your spoken or typed language
            by State &amp; District (Karnataka 30 districts, Jammu &amp; Kashmir, and pan-India states) and replies vice versa in your language.
          </p>
        </div>

        {/* Call Credit Wallet Badge */}
        <div style={{
          background: '#fcfaf6', color: '#242314', border: '2px solid #b89446',
          borderRadius: '14px', padding: '0.9rem 1.2rem', minWidth: '235px',
        }}>
          <div style={{ fontSize: '0.7rem', fontWeight: 700, color: '#6e6552', textTransform: 'uppercase', letterSpacing: '0.06em' }}>
            Call Credit Wallet (Rs 1 / Min)
          </div>
          <div style={{ fontSize: '1.55rem', fontWeight: 900, color: '#4a492b', lineHeight: 1.2 }}>
            Rs {wallet ? wallet.balance_rupees.toFixed(2) : '100.00'}
          </div>
          <div style={{ fontSize: '0.8rem', fontWeight: 700, color: '#242314' }}>
            {wallet ? wallet.minutes_remaining : 100} Minutes Remaining
          </div>
        </div>
      </div>

      {error && (
        <div className="alert alert-error" style={{ border: '1.5px solid #991b1b', marginBottom: '1.25rem' }}>
          {error}
        </div>
      )}

      {/* Main 2-Column Responsive Layout */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(310px, 1fr))',
        gap: '1.5rem',
        alignItems: 'start',
        width: '100%',
        minWidth: 0,
      }}>

        {/* LEFT COLUMN: Region Selector + Wallet Recharge + Cylinder-Style DTMF Keypad */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem', minWidth: 0 }}>

          {/* State & District Dialer */}
          <div className="card">
            <div className="card-header">
              <span className="card-icon">01</span>
              <h3 style={{ margin: 0 }}>State, District &amp; Dialect Selector</h3>
            </div>

            <div className="grid-2" style={{ marginBottom: '0.9rem' }}>
              <div className="form-group">
                <label className="form-label">Indian State / UT</label>
                <select
                  className="form-select"
                  value={stateName}
                  disabled={callSession?.status === 'active'}
                  onChange={e => {
                    const ns = e.target.value;
                    setStateName(ns);
                    const firstD = regionsData?.states?.[ns]?.districts?.[0] || '';
                    if (firstD) setDistrict(firstD);
                  }}
                >
                  {statesList.map(s => <option key={s} value={s}>{s}</option>)}
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">District</label>
                <select
                  className="form-select"
                  value={district}
                  disabled={callSession?.status === 'active'}
                  onChange={e => setDistrict(e.target.value)}
                >
                  {districtsList.map(d => <option key={d} value={d}>{d}</option>)}
                </select>
              </div>
            </div>

            <div className="form-group" style={{ marginBottom: '1rem' }}>
              <label className="form-label">Language Preference (or Auto-Detect by Speech)</label>
              <select
                className="form-select"
                value={preferredLang}
                disabled={callSession?.status === 'active'}
                onChange={e => setPreferredLang(e.target.value)}
              >
                <option value="auto">Auto-Detect by District &amp; Spoken Language</option>
                {Object.entries(languagesMap).map(([code, meta]) => (
                  <option key={code} value={code}>{meta.name} ({meta.native}) [{meta.locale}]</option>
                ))}
              </select>
            </div>

            <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
              {callSession?.status !== 'active' ? (
                <button className="btn btn-primary" onClick={handleStartCall} disabled={loading} style={{ flex: 1 }}>
                  {loading ? 'Connecting Call…' : 'Start Kisan Voice Call'}
                </button>
              ) : (
                <button
                  className="btn"
                  onClick={handleEndCall}
                  style={{ flex: 1, background: '#991b1b', color: '#fff', border: '1.5px solid #242314', fontWeight: 700 }}
                >
                  End Call (#) · {formatTimer(elapsedSec)}
                </button>
              )}
            </div>
          </div>

          {/* Cylinder-Booking-Style DTMF Phone Keypad */}
          <div className="card">
            <div className="card-header">
              <span className="card-icon">02</span>
              <h3 style={{ margin: 0, flex: 1 }}>IVR DTMF Keypad</h3>
              {callSession && (
                <span className="badge badge-green">
                  {callSession.status === 'active' ? `LIVE · ${formatTimer(elapsedSec)}` : 'ENDED'}
                </span>
              )}
            </div>

            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(3, minmax(0, 1fr))',
              gap: '0.6rem',
              marginBottom: '0.85rem',
            }}>
              {KEYPAD_BUTTONS.map(({ digit, sub }) => (
                <button
                  key={digit}
                  onClick={() => handleTurn({ digit })}
                  disabled={!callSession || callSession.status !== 'active' || loading}
                  style={{
                    background: digit === '#' ? '#fef2f2' : '#f5efe6',
                    border: '1.5px solid #242314',
                    borderRadius: '10px',
                    padding: '0.55rem 0.35rem',
                    cursor: (!callSession || callSession.status !== 'active') ? 'not-allowed' : 'pointer',
                    opacity: (!callSession || callSession.status !== 'active') ? 0.55 : 1,
                    textAlign: 'center',
                    boxShadow: 'inset 0 0 0 1px rgba(184,148,70,0.28)',
                  }}
                >
                  <div style={{ fontSize: '1.1rem', fontWeight: 900, color: digit === '#' ? '#991b1b' : '#242314' }}>{digit}</div>
                  <div style={{ fontSize: '0.68rem', fontWeight: 700, color: '#6e6552', textTransform: 'uppercase' }}>{sub}</div>
                </button>
              ))}
            </div>

            <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)', lineHeight: 1.45 }}>
              Works like LPG cylinder booking IVR: tap any digit <strong>1-9, *, 0, #</strong> OR simply speak/type directly in your language.
            </div>
          </div>

          {/* Credit Recharge & Terminal CLI Guide */}
          <div className="card">
            <div className="card-header">
              <span className="card-icon">03</span>
              <h3 style={{ margin: 0 }}>Credit Packs &amp; Terminal CLI</h3>
            </div>

            <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginBottom: '0.9rem' }}>
              <button className="btn btn-secondary" onClick={() => handleRecharge('pack_50')} style={{ flex: 1, padding: '0.5rem', fontSize: '0.8rem' }}>
                + Rs 50 (50 Min)
              </button>
              <button className="btn btn-primary" onClick={() => handleRecharge('pack_100')} style={{ flex: 1, padding: '0.5rem', fontSize: '0.8rem' }}>
                + Rs 100 (100 Min)
              </button>
              <button className="btn btn-secondary" onClick={() => handleRecharge('pack_250')} style={{ flex: 1, padding: '0.5rem', fontSize: '0.8rem' }}>
                + Rs 250 (300 Min)
              </button>
            </div>

            <div style={{
              background: '#efe7dc', border: '1px solid #b89446', borderRadius: '8px',
              padding: '0.7rem 0.85rem', fontSize: '0.78rem', color: '#242314', lineHeight: 1.5,
            }}>
              <div><strong>Billing Note:</strong> Local Web &amp; Terminal sessions run locally at zero telecom fee while tracking wallet minutes (`Rs 100 = 100 min`). Live mobile dialing uses Twilio/Exotel SIP credits via <code>/api/v1/ivr/webhook</code>.</div>
              <div style={{ marginTop: '0.4rem' }}><strong>Run in Terminal:</strong> <code>python voice_ivr_terminal.py</code></div>
            </div>
          </div>
        </div>

        {/* RIGHT COLUMN: Live Multilingual Conversation & Speech Controls */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem', minWidth: 0 }}>
          <div className="card" style={{ padding: '1.25rem' }}>
            <div className="card-header" style={{ flexWrap: 'wrap' }}>
              <span className="card-icon">LIVE</span>
              <div style={{ flex: 1, minWidth: '180px' }}>
                <h3 style={{ margin: 0 }}>Live Voice &amp; Transcript Console</h3>
                <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                  {callSession
                    ? `${callSession.region?.dialect_note || `${district}, ${stateName}`} · Ref: ${callSession.booking_ref}`
                    : 'Click "Start Kisan Voice Call" to connect'}
                </div>
              </div>
              {callSession && (
                <span className="badge badge-sky">
                  Lang: {callSession.detected_lang?.toUpperCase()} ({callSession.speech_locale})
                </span>
              )}
            </div>

            {/* Transcript Feed */}
            <div style={{
              background: '#f5efe6',
              border: '1.5px solid #242314',
              borderRadius: '12px',
              padding: '1rem',
              minHeight: '350px',
              maxHeight: '480px',
              overflowY: 'auto',
              display: 'flex',
              flexDirection: 'column',
              gap: '0.75rem',
              marginBottom: '1rem',
            }}>
              {transcript.length === 0 ? (
                <div style={{ margin: 'auto', textAlign: 'center', color: 'var(--text-muted)', maxWidth: '400px', fontSize: '0.88rem' }}>
                  Select your State &amp; District on the left and press <strong>Start Kisan Voice Call</strong>.
                  Speak Kannada, Kashmiri/Urdu, Hindi, Tamil, Telugu, Marathi, or English — the agent detects your language and answers in the same language.
                </div>
              ) : (
                transcript.map((item) => (
                  <div
                    key={item.id}
                    style={{
                      alignSelf: item.sender === 'caller' ? 'flex-end' : 'flex-start',
                      maxWidth: '88%',
                      background: item.sender === 'caller' ? '#4a492b' : '#fcfaf6',
                      color: item.sender === 'caller' ? '#fcfaf6' : '#242314',
                      border: item.sender === 'caller' ? '1.5px solid #b89446' : '1.5px solid #242314',
                      borderRadius: '10px',
                      padding: '0.75rem 0.95rem',
                      fontSize: '0.88rem',
                      lineHeight: 1.5,
                      whiteSpace: 'pre-wrap',
                    }}
                  >
                    <div style={{ fontSize: '0.7rem', fontWeight: 800, marginBottom: '0.25rem', color: item.sender === 'caller' ? '#d4b46a' : '#4a492b', textTransform: 'uppercase' }}>
                      {item.sender === 'caller' ? 'Caller (Farmer)' : `Kisan IVR Agent${item.langName ? ` · ${item.langName}` : ''}`}
                    </div>
                    {item.text}
                    {item.sources && item.sources.length > 0 && (
                      <div style={{ marginTop: '0.45rem', fontSize: '0.72rem', color: '#6e6552', borderTop: '1px dashed #b89446', paddingTop: '0.3rem' }}>
                        Sources: {item.sources.join(' · ')}
                      </div>
                    )}
                    {item.sender === 'ivr' && item.speakText && (
                      <div style={{ marginTop: '0.4rem' }}>
                        <button
                          onClick={() => speakResponse(item.speakText, item.locale, false)}
                          style={{ background: '#efe7dc', border: '1px solid #242314', color: '#242314', fontSize: '0.72rem', fontWeight: 700, padding: '2px 8px', borderRadius: '6px', cursor: 'pointer' }}
                        >
                          Listen Aloud
                        </button>
                      </div>
                    )}
                  </div>
                ))
              )}
              {loading && (
                <div style={{ alignSelf: 'flex-start', background: '#efe7dc', border: '1px solid #b89446', padding: '0.6rem 0.9rem', borderRadius: '8px', fontSize: '0.84rem', color: '#4a492b', fontWeight: 600 }}>
                  Processing voice turn &amp; checking district AI models…
                </div>
              )}
              <div ref={transcriptEndRef} />
            </div>

            {/* Speech + Input Bar */}
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.55rem', alignItems: 'center' }}>
              <button
                onClick={() => listening ? recognitionRef.current?.stop() : startVoiceRecognition()}
                disabled={!callSession || callSession.status !== 'active' || loading}
                style={{
                  background: listening ? '#991b1b' : '#4a492b',
                  color: '#fcfaf6',
                  border: '1.5px solid #b89446',
                  borderRadius: '8px',
                  padding: '0.6rem 0.95rem',
                  fontSize: '0.82rem',
                  fontWeight: 700,
                  cursor: 'pointer',
                }}
              >
                {listening ? 'Listening… (Stop)' : (speaking ? 'Speaking…' : 'Speak Mic')}
              </button>

              <label style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', fontSize: '0.76rem', color: '#4a492b', fontWeight: 600, cursor: 'pointer' }}>
                <input type="checkbox" checked={autoListen} onChange={e => setAutoListen(e.target.checked)} />
                Auto-Reply Loop
              </label>

              <input
                type="text"
                className="form-input"
                style={{ flex: 1, minWidth: '180px' }}
                placeholder="Or type in Kannada, Hindi, Urdu, Tamil, Telugu, Marathi, English…"
                value={input}
                disabled={!callSession || callSession.status !== 'active' || loading}
                onChange={e => setInput(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && handleTurn({ text: input })}
              />

              <button
                className="btn btn-primary"
                onClick={() => handleTurn({ text: input })}
                disabled={!callSession || callSession.status !== 'active' || !input.trim() || loading}
                style={{ padding: '0.6rem 1.1rem' }}
              >
                Send
              </button>
            </div>
          </div>

          {/* Call Log & Billing Table */}
          <div className="card" style={{ padding: '1.25rem' }}>
            <div className="card-header">
              <span className="card-icon">LOG</span>
              <h3 style={{ margin: 0 }}>Recent IVR Call History &amp; Credit Billing</h3>
            </div>
            {recentCalls.length === 0 ? (
              <div style={{ fontSize: '0.84rem', color: 'var(--text-muted)' }}>No calls recorded yet.</div>
            ) : (
              <div style={{ overflowX: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.8rem', textAlign: 'left' }}>
                  <thead>
                    <tr style={{ background: '#4a492b', color: '#fcfaf6' }}>
                      {['Booking Ref', 'District / State', 'Lang', 'Channel', 'Duration', 'Billed'].map(h => (
                        <th key={h} style={{ padding: '0.55rem 0.65rem', borderBottom: '2px solid #b89446' }}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {recentCalls.map(c => (
                      <tr key={c.call_id} style={{ borderBottom: '1px solid rgba(184,148,70,0.4)' }}>
                        <td style={{ padding: '0.5rem 0.65rem', fontWeight: 700 }}>{c.booking_ref}</td>
                        <td style={{ padding: '0.5rem 0.65rem' }}>{c.district}, {c.state}</td>
                        <td style={{ padding: '0.5rem 0.65rem', textTransform: 'uppercase', fontWeight: 700 }}>{c.detected_lang}</td>
                        <td style={{ padding: '0.5rem 0.65rem' }}>{c.channel}</td>
                        <td style={{ padding: '0.5rem 0.65rem' }}>{c.duration_seconds}s</td>
                        <td style={{ padding: '0.5rem 0.65rem', fontWeight: 700, color: '#4a492b' }}>Rs {c.credits_deducted_rs}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>

      </div>
    </div>
  );
}
