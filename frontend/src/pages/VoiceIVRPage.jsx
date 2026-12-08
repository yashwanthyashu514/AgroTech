import React, { useEffect, useState } from 'react';

export function VoiceIVRPage() {
  const [regionsData, setRegionsData] = useState(null);
  const [statusData, setStatusData] = useState(null);

  const [stateName, setStateName] = useState('Karnataka');
  const [district, setDistrict] = useState('Haveri');
  const [preferredLang, setPreferredLang] = useState('kn');

  const [toggling, setToggling] = useState(false);
  const [loadingStatus, setLoadingStatus] = useState(false);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);

  // Admin-only Expenditure Dashboard state
  const [showAdmin, setShowAdmin] = useState(false);
  const [adminKey, setAdminKey] = useState('');
  const [adminUnlocked, setAdminUnlocked] = useState(false);
  const [adminUsage, setAdminUsage] = useState(null);
  const [adminError, setAdminError] = useState(null);
  const [budgetForm, setBudgetForm] = useState({ monthly_budget_rs: '1000', alert_threshold_pct: '80' });

  const fetchPhoneAIStatus = async () => {
    setLoadingStatus(true);
    try {
      const res = await fetch('/api/v1/ivr/phone-ai/status');
      if (res.ok) {
        const d = await res.json();
        setStatusData(d);
        if (d.default_state) setStateName(d.default_state);
        if (d.default_district) setDistrict(d.default_district);
        if (d.default_lang) setPreferredLang(d.default_lang);
      }
    } catch {
      // ignore initial polling error
    } finally {
      setLoadingStatus(false);
    }
  };

  useEffect(() => {
    fetch('/api/v1/ivr/regions')
      .then(r => r.json())
      .then(setRegionsData)
      .catch(() => {});
    fetchPhoneAIStatus();
  }, []);

  const handleTogglePhoneAI = async () => {
    const nextActive = !(statusData?.active);
    setToggling(true);
    setError(null);
    setNotice(null);
    try {
      const res = await fetch('/api/v1/ivr/phone-ai/toggle', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          active: nextActive,
          default_state: stateName,
          default_district: district,
          default_lang: preferredLang,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
      setNotice(data.status_message);
      await fetchPhoneAIStatus();
    } catch (e) {
      setError(e.message);
    } finally {
      setToggling(false);
    }
  };

  const loadAdminUsage = async (keyOverride = null) => {
    const keyToUse = (keyOverride ?? adminKey).trim();
    if (!keyToUse) {
      setAdminError('Enter your Admin passkey (ADMIN_DASHBOARD_KEY) to unlock.');
      return;
    }
    setAdminError(null);
    try {
      const res = await fetch('/api/v1/ivr/admin/usage', {
        headers: { 'X-Admin-Key': keyToUse },
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
      setAdminUsage(data);
      setAdminUnlocked(true);
      setBudgetForm({
        monthly_budget_rs: String(data.monthly_budget_rs ?? 1000),
        alert_threshold_pct: String(data.alert_threshold_pct ?? 80),
      });
    } catch (e) {
      setAdminUnlocked(false);
      setAdminError(e.message);
    }
  };

  const saveAdminBudget = async (e) => {
    e.preventDefault();
    setAdminError(null);
    try {
      const res = await fetch('/api/v1/ivr/admin/budget', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-Admin-Key': adminKey.trim() },
        body: JSON.stringify({
          monthly_budget_rs: parseFloat(budgetForm.monthly_budget_rs),
          alert_threshold_pct: parseFloat(budgetForm.alert_threshold_pct),
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
      setAdminUsage(prev => ({ ...prev, ...data }));
    } catch (e2) {
      setAdminError(e2.message);
    }
  };

  const statesList = regionsData ? Object.keys(regionsData.states) : ['Karnataka', 'Jammu & Kashmir'];
  const districtsList = regionsData?.states?.[stateName]?.districts || ['Haveri', 'Davanagere'];
  const languagesMap = regionsData?.languages || {};

  const isActive = Boolean(statusData?.active);
  const provider = statusData?.provider_status || {};
  const recentCalls = statusData?.recent_telephony_calls || [];
  const activeCalls = statusData?.active_calls || [];

  return (
    <div style={{ width: '100%', maxWidth: '1200px', minWidth: 0, margin: '0 auto', padding: '1.75rem 1.25rem 4rem' }}>

      {/* Top Banner & Primary ACTIVATE / DEACTIVATE Control */}
      <div style={{
        background: 'linear-gradient(135deg, #4a492b 0%, #35341f 100%)',
        border: '2px solid #b89446',
        borderRadius: '18px',
        padding: '1.65rem 1.85rem',
        marginBottom: '1.5rem',
        color: '#fcfaf6',
        boxShadow: '0 8px 28px rgba(36, 35, 20, 0.22)',
      }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '1.25rem' }}>
          <div style={{ minWidth: '260px', flex: 1 }}>
            <div style={{
              display: 'inline-block', padding: '0.25rem 0.75rem',
              background: '#bcaa94', color: '#242314', border: '1px solid #b89446',
              borderRadius: '999px', fontSize: '0.74rem', fontWeight: 800,
              letterSpacing: '0.06em', textTransform: 'uppercase', marginBottom: '0.55rem',
            }}>
              Kisan Voice – Free Agricultural AI Helpline. No charges for farmers.
            </div>
            <h1 style={{ fontSize: 'clamp(1.6rem, 3vw, 2.2rem)', fontWeight: 900, margin: '0 0 0.45rem', color: '#fcfaf6' }}>
              Phone Call AI Auto-Answer Control
            </h1>
            <p style={{ margin: 0, fontSize: '0.94rem', color: '#e9ded0', maxWidth: '720px', lineHeight: 1.55 }}>
              Click Activate below when you want Raitanna AI to answer incoming Exotel telephone calls automatically after pickup,
              speak with farmers in their regional language (Kannada, Hindi, Urdu/Kashmiri, Tamil, Telugu, Marathi, English), and answer agriculture questions end to end.
              No web call simulation runs here — Exotel credits are used ONLY on real incoming telephone calls while Activated.
            </p>
          </div>

          {/* Primary Single Activation Card */}
          <div style={{
            background: '#fcfaf6', color: '#242314', border: '2px solid #b89446',
            borderRadius: '14px', padding: '1.15rem 1.35rem', minWidth: '275px', textAlign: 'center',
          }}>
            <div style={{ fontSize: '0.72rem', fontWeight: 800, color: '#6e6552', textTransform: 'uppercase', letterSpacing: '0.08em', marginBottom: '0.35rem' }}>
              Incoming Phone AI Status
            </div>
            <div style={{
              fontSize: '1.15rem', fontWeight: 900, marginBottom: '0.75rem',
              color: isActive ? '#3f6212' : '#991b1b',
            }}>
              {isActive ? 'ACTIVE — Answering Calls' : 'INACTIVE — Standby (0 Credits Used)'}
            </div>
            <button
              className="btn"
              onClick={handleTogglePhoneAI}
              disabled={toggling}
              style={{
                width: '100%',
                padding: '0.85rem 1.25rem',
                fontSize: '0.95rem',
                fontWeight: 800,
                background: isActive ? '#991b1b' : '#4a492b',
                color: '#fcfaf6',
                border: '2px solid #b89446',
                cursor: 'pointer',
              }}
            >
              {toggling ? 'Updating…' : (isActive ? 'Deactivate AI Call Answering' : 'Activate AI Call Answering')}
            </button>
          </div>
        </div>
      </div>

      {error && (
        <div className="alert alert-error" style={{ border: '1.5px solid #991b1b', marginBottom: '1.25rem' }}>
          {error}
        </div>
      )}
      {notice && (
        <div className="alert alert-success" style={{ border: '1.5px solid #242314', background: '#efe7dc', color: '#242314', marginBottom: '1.25rem', fontWeight: 600 }}>
          {notice}
        </div>
      )}

      {/* Default Call Answering Region & Exotel Provider Status */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(310px, 1fr))',
        gap: '1.5rem',
        marginBottom: '1.5rem',
      }}>

        {/* Card 1: Phone Answering Language & Region Defaults */}
        <div className="card">
          <div className="card-header">
            <span className="card-icon">01</span>
            <h3 style={{ margin: 0 }}>Call Answering Region &amp; Language</h3>
          </div>

          <div className="grid-2" style={{ marginBottom: '0.9rem' }}>
            <div className="form-group">
              <label className="form-label">Default State</label>
              <select
                className="form-select"
                value={stateName}
                onChange={e => {
                  const ns = e.target.value;
                  setStateName(ns);
                  const firstD = regionsData?.states?.[ns]?.districts?.[0];
                  const defL = regionsData?.states?.[ns]?.default_lang;
                  if (firstD) setDistrict(firstD);
                  if (defL) setPreferredLang(defL);
                }}
              >
                {statesList.map(s => <option key={s} value={s}>{s}</option>)}
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Default District</label>
              <select className="form-select" value={district} onChange={e => setDistrict(e.target.value)}>
                {districtsList.map(d => <option key={d} value={d}>{d}</option>)}
              </select>
            </div>
          </div>

          <div className="form-group" style={{ marginBottom: '1rem' }}>
            <label className="form-label">Opening Greeting Language (Auto-Switches on Caller Speech)</label>
            <select className="form-select" value={preferredLang} onChange={e => setPreferredLang(e.target.value)}>
              {Object.entries(languagesMap).map(([code, meta]) => (
                <option key={code} value={code}>{meta.name} ({meta.native}) [{meta.locale}]</option>
              ))}
            </select>
          </div>

          <button className="btn btn-secondary" onClick={async () => {
            await fetch('/api/v1/ivr/phone-ai/toggle', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ active: isActive, default_state: stateName, default_district: district, default_lang: preferredLang }),
            });
            setNotice(`Saved call answering defaults: ${district}, ${stateName} (${preferredLang.toUpperCase()}).`);
            fetchPhoneAIStatus();
          }} style={{ width: '100%' }}>
            Save Region &amp; Greeting Preferences
          </button>
        </div>

        {/* Card 2: Real Exotel Telephony Status & Integration Endpoints */}
        <div className="card">
          <div className="card-header">
            <span className="card-icon">02</span>
            <h3 style={{ margin: 0, flex: 1 }}>Exotel Telephony &amp; Helpline Number</h3>
            <button className="btn btn-secondary" onClick={fetchPhoneAIStatus} disabled={loadingStatus} style={{ padding: '0.35rem 0.75rem', fontSize: '0.78rem' }}>
              {loadingStatus ? 'Refreshing…' : 'Refresh'}
            </button>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.55rem', fontSize: '0.86rem', marginBottom: '1rem' }}>
            <div style={{ padding: '0.6rem 0.8rem', background: '#efe7dc', border: '1px solid #242314', borderRadius: '8px' }}>
              <strong>Public Helpline Number:</strong>{' '}
              <span>{provider.public_helpline_number || 'Not provisioned yet (Set EXOTEL_CALLER_ID in .env)'}</span>
            </div>
            <div><strong>Provider Status:</strong> {provider.status_label || 'Loading…'}</div>
            <div><strong>Exotel Region:</strong> {provider.exotel_region || '—'}</div>
            <div><strong>Credentials Set in .env:</strong> {provider.credentials_configured ? 'Yes' : 'No (Add Exotel keys to .env)'}</div>
            <div><strong>Sarvam Speech Key Set:</strong> {provider.sarvam_configured ? 'Yes' : 'Optional (Not set)'}</div>
          </div>

          <div style={{ background: '#f5efe6', border: '1px solid #b89446', borderRadius: '8px', padding: '0.75rem', fontSize: '0.76rem', color: '#242314', lineHeight: 1.55 }}>
            <div><strong>Exotel Webhooks to connect (requires HTTPS public URL e.g. ngrok / cloud server):</strong></div>
            <div>Incoming Call: <code>/api/v1/ivr/exotel/incoming</code></div>
            <div>Voice Agent Tool: <code>/api/v1/ivr/exotel/tool</code></div>
            <div>Call Status Callback: <code>/api/v1/ivr/exotel/status</code></div>
            <div>Audio Stream WS: <code>/api/v1/ivr/ws/telephony</code></div>
          </div>
        </div>
      </div>

      {/* Incoming Telephone Calls Dashboard */}
      <div className="card" style={{ marginBottom: '1.5rem' }}>
        <div className="card-header">
          <span className="card-icon">03</span>
          <h3 style={{ margin: 0, flex: 1 }}>Real Incoming Phone Call Monitor</h3>
          <span className="badge badge-sky">Active Calls: {activeCalls.length}</span>
        </div>

        {recentCalls.length === 0 ? (
          <div style={{ padding: '1.5rem', textAlign: 'center', color: 'var(--text-muted)', fontSize: '0.88rem', background: '#f5efe6', borderRadius: '10px', border: '1px solid #b89446' }}>
            No incoming telephone calls logged yet. Activate AI Call Answering above and route your Exotel number webhook to <code>/api/v1/ivr/exotel/incoming</code> to receive live farmer calls.
          </div>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.84rem', textAlign: 'left' }}>
              <thead>
                <tr style={{ background: '#4a492b', color: '#fcfaf6' }}>
                  {['Booking Ref', 'Call SID', 'Caller', 'Region', 'Language', 'Duration', 'Status'].map(h => (
                    <th key={h} style={{ padding: '0.65rem 0.75rem', borderBottom: '2px solid #b89446' }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {recentCalls.map(c => (
                  <tr key={c.call_sid} style={{ borderBottom: '1px solid rgba(184,148,70,0.4)' }}>
                    <td style={{ padding: '0.6rem 0.75rem', fontWeight: 700 }}>{c.booking_ref}</td>
                    <td style={{ padding: '0.6rem 0.75rem', fontFamily: 'monospace', fontSize: '0.78rem' }}>{c.call_sid}</td>
                    <td style={{ padding: '0.6rem 0.75rem' }}>{c.caller}</td>
                    <td style={{ padding: '0.6rem 0.75rem' }}>{c.region}</td>
                    <td style={{ padding: '0.6rem 0.75rem', textTransform: 'uppercase', fontWeight: 700 }}>{c.lang}</td>
                    <td style={{ padding: '0.6rem 0.75rem' }}>{c.duration_seconds}s</td>
                    <td style={{ padding: '0.6rem 0.75rem', fontWeight: 700, color: c.status === 'failed' ? '#991b1b' : '#4a492b' }}>{c.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Admin-Only Expenditure & Budget Dashboard */}
      <div className="card">
        <div className="card-header" style={{ cursor: 'pointer', marginBottom: showAdmin ? '1rem' : 0 }} onClick={() => setShowAdmin(s => !s)}>
          <span className="card-icon">ADMIN</span>
          <h3 style={{ margin: 0, flex: 1 }}>Owner-Only Usage &amp; Expenditure Dashboard</h3>
          <span style={{ fontSize: '0.82rem', fontWeight: 700, color: '#4a492b' }}>
            {showAdmin ? 'Hide' : 'Open Admin Panel'}
          </span>
        </div>

        {showAdmin && (
          <div>
            {!adminUnlocked ? (
              <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap', alignItems: 'center' }}>
                <input
                  type="password"
                  className="form-input"
                  style={{ flex: 1, minWidth: '220px' }}
                  placeholder="Enter Admin Passkey (ADMIN_DASHBOARD_KEY from .env)"
                  value={adminKey}
                  onChange={e => setAdminKey(e.target.value)}
                  onKeyDown={e => e.key === 'Enter' && loadAdminUsage()}
                />
                <button className="btn btn-primary" onClick={() => loadAdminUsage()}>
                  Unlock Admin Expenditure
                </button>
                {adminError && <div style={{ width: '100%', color: '#991b1b', fontSize: '0.84rem', fontWeight: 600 }}>{adminError}</div>}
              </div>
            ) : adminUsage && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
                <div style={{ padding: '0.65rem 0.9rem', background: '#efe7dc', border: '1px solid #b89446', borderRadius: '8px', fontSize: '0.84rem', fontWeight: 700 }}>
                  {adminUsage.farmer_charge} · Owner Operating Budget Tracker
                  {adminUsage.alert_active && (
                    <span style={{ marginLeft: '0.75rem', color: '#991b1b' }}>[ALERT: Monthly budget threshold reached!]</span>
                  )}
                </div>

                <div className="grid-4">
                  {[
                    ['Total Incoming Calls', adminUsage.total_incoming_calls],
                    ['Total Minutes Used', `${adminUsage.total_conversation_minutes} min`],
                    ['Telephony Expenditure', `Rs ${adminUsage.telephony_expenditure_rs}`],
                    ['AI Voice Expenditure', `Rs ${adminUsage.ai_voice_expenditure_rs}`],
                    ['Total Operating Cost', `Rs ${adminUsage.total_operating_expenditure_rs}`],
                    ['Remaining Monthly Budget', `Rs ${adminUsage.remaining_budget_rs}`],
                    ['Avg Cost Per Call', `Rs ${adminUsage.cost_per_call_rs}`],
                    ['Daily / Monthly Spend', `Rs ${adminUsage.daily_expenditure_rs} / Rs ${adminUsage.monthly_expenditure_rs}`],
                  ].map(([lbl, val]) => (
                    <div key={lbl} style={{ padding: '0.85rem', background: '#f5efe6', border: '1.5px solid #242314', borderRadius: '10px' }}>
                      <div style={{ fontSize: '0.7rem', color: '#6e6552', fontWeight: 700, textTransform: 'uppercase' }}>{lbl}</div>
                      <div style={{ fontSize: '1.15rem', fontWeight: 900, color: '#242314', marginTop: '0.2rem' }}>{val}</div>
                    </div>
                  ))}
                </div>

                {/* Budget & Alert Limits */}
                <form onSubmit={saveAdminBudget} style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap', alignItems: 'flex-end', background: '#f5efe6', padding: '1rem', borderRadius: '10px', border: '1px solid #b89446' }}>
                  <div className="form-group" style={{ flex: 1, minWidth: '160px' }}>
                    <label className="form-label">Monthly Budget Cap (Rs)</label>
                    <input type="number" className="form-input" value={budgetForm.monthly_budget_rs} onChange={e => setBudgetForm({ ...budgetForm, monthly_budget_rs: e.target.value })} />
                  </div>
                  <div className="form-group" style={{ flex: 1, minWidth: '160px' }}>
                    <label className="form-label">Spending Alert (%)</label>
                    <input type="number" className="form-input" value={budgetForm.alert_threshold_pct} onChange={e => setBudgetForm({ ...budgetForm, alert_threshold_pct: e.target.value })} />
                  </div>
                  <button type="submit" className="btn btn-primary">Save Limits</button>
                  <button type="button" className="btn btn-secondary" onClick={() => loadAdminUsage()}>Refresh Metrics</button>
                </form>

                {/* Failed Calls / Error Logs */}
                <div>
                  <div style={{ fontWeight: 700, fontSize: '0.88rem', marginBottom: '0.5rem' }}>
                    Failed Calls ({adminUsage.failed_calls_count}) &amp; Provider Error Logs ({adminUsage.error_logs?.length || 0})
                  </div>
                  {(!adminUsage.error_logs || adminUsage.error_logs.length === 0) ? (
                    <div style={{ fontSize: '0.8rem', color: '#6e6552' }}>No provider errors recorded.</div>
                  ) : (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
                      {adminUsage.error_logs.map(err => (
                        <div key={err.id} style={{ padding: '0.5rem 0.75rem', background: '#fef2f2', border: '1px solid #991b1b', borderRadius: '6px', fontSize: '0.78rem', color: '#991b1b' }}>
                          <strong>[{err.error_code}]</strong> {err.endpoint} — {err.error_message}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}
      </div>

    </div>
  );
}
