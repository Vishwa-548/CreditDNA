import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getDashboard } from '../lib/api';
import type { AssessmentResponse, DimensionKey } from '../lib/types';
import { DIMENSION_KEYS } from '../lib/types';

export default function AssessmentPage() {
  const navigate = useNavigate();
  const [data, setData] = useState<AssessmentResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    getDashboard()
      .then(setData)
      .catch(() => setError('Could not load the assessment explanation.'))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="page-root" style={{ background: '#0B0C10' }}>
      <div className="env-glow" />
      <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=swap" rel="stylesheet" />

      <header className="top-bar">
        <button onClick={() => navigate('/dashboard')} className="btn-icon" id="back-to-dashboard-btn">
          <span className="material-symbols-outlined" style={{ fontSize: 20 }}>arrow_back</span>
        </button>
        <div style={{ textAlign: 'center' }}>
          <h1 className="font-headline-sm" style={{ color: '#ffffff', fontSize: 16 }}>Why This Assessment?</h1>
          <p className="font-label" style={{ color: 'rgba(196,199,200,0.45)', fontSize: 10 }}>Full explanation</p>
        </div>
        <div style={{ width: 40 }} />
      </header>

      <main className="page-content">
        {loading && (
          <div style={{ display: 'flex', justifyContent: 'center', padding: 40 }}>
            <div style={{ width: 28, height: 28, border: '2px solid rgba(255,255,255,0.2)', borderTopColor: '#ffffff', borderRadius: '50%', animation: 'spin 0.8s linear infinite' }} />
          </div>
        )}

        {error && <p className="font-body" style={{ color: 'rgba(196,199,200,0.7)' }}>{error}</p>}

        {data && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>

            <div className="glass-card anim-fade-up" style={{ padding: '20px 24px' }}>
              <p className="font-label" style={{ color: 'rgba(196,199,200,0.5)', marginBottom: 6 }}>CreditDNA vs. ML Risk</p>
              <p className="font-body" style={{ color: 'rgba(227,226,232,0.8)', fontSize: 13, lineHeight: 1.6 }}>
                <strong style={{ color: '#ffffff' }}>CreditDNA ({data.creditdna_score}/100)</strong> is a transparent,
                deterministic score built from this MSME's reported financial and operational indicators.{' '}
                <strong style={{ color: '#ffffff' }}>ML Credit Risk ({data.risk_probability != null ? `${Math.round(data.risk_probability * 100)}%` : 'n/a'})</strong>{' '}
                is a separate statistical estimate learned from historical SBA loan outcomes ({data.model}).
                Neither one approves or rejects a loan — the lender makes that decision.
              </p>
            </div>

            <div className="glass-card anim-fade-up delay-100" style={{ padding: '20px 24px' }}>
              <p className="font-label" style={{ color: '#34d399', marginBottom: 12 }}>Positive Factors</p>
              {data.positive_factors.length === 0 && (
                <p className="font-body" style={{ color: 'rgba(196,199,200,0.5)', fontSize: 13 }}>None identified.</p>
              )}
              {data.positive_factors.map((f, i) => (
                <div key={i} style={{ display: 'flex', gap: 8, alignItems: 'flex-start', marginBottom: 10 }}>
                  <span className="material-symbols-outlined" style={{ fontSize: 16, color: '#34d399', flexShrink: 0 }}>check_circle</span>
                  <p className="font-body" style={{ color: 'rgba(227,226,232,0.85)', fontSize: 13 }}>{f.text}</p>
                </div>
              ))}
            </div>

            <div className="glass-card anim-fade-up delay-150" style={{ padding: '20px 24px' }}>
              <p className="font-label" style={{ color: '#ff6b6b', marginBottom: 12 }}>Risk Factors</p>
              {data.risk_factors.length === 0 && (
                <p className="font-body" style={{ color: 'rgba(196,199,200,0.5)', fontSize: 13 }}>None identified.</p>
              )}
              {data.risk_factors.map((f, i) => (
                <div key={i} style={{ display: 'flex', gap: 8, alignItems: 'flex-start', marginBottom: 10 }}>
                  <span className="material-symbols-outlined" style={{ fontSize: 16, color: '#ff6b6b', flexShrink: 0 }}>warning</span>
                  <p className="font-body" style={{ color: 'rgba(227,226,232,0.85)', fontSize: 13 }}>{f.text}</p>
                </div>
              ))}
            </div>

            <div className="glass-card anim-fade-up delay-200" style={{ padding: '20px 24px' }}>
              <p className="font-label" style={{ color: 'rgba(196,199,200,0.5)', marginBottom: 14 }}>ML Model Factors</p>
              <p className="font-body" style={{ color: 'rgba(196,199,200,0.45)', fontSize: 12, marginBottom: 12 }}>
                Top features driving the {data.model ?? ''} default-risk prediction (SHAP), translated from this MSME's
                onboarding data into the SBA loan feature schema.
              </p>
              {data.ml_factors.length === 0 && (
                <p className="font-body" style={{ color: 'rgba(196,199,200,0.5)', fontSize: 13 }}>Not available.</p>
              )}
              {data.ml_factors.map((f, i) => (
                <div key={i} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                  <span className="font-body" style={{ color: 'rgba(227,226,232,0.8)', fontSize: 13 }}>{f.label}</span>
                  <span className="font-label" style={{ color: f.direction === 'increases_risk' ? '#ff6b6b' : '#34d399', fontSize: 10 }}>
                    {f.direction === 'increases_risk' ? '↑ risk' : '↓ risk'}
                  </span>
                </div>
              ))}
            </div>

            <p className="font-body" style={{ color: 'rgba(196,199,200,0.4)', fontSize: 11, lineHeight: 1.5, margin: '4px 4px 0' }}>
              Confidence below reflects how well each score is backed by verified documents — not whether the score
              itself is good or bad. A dimension can score well from self-reported data alone (Low confidence) or
              score modestly while being confirmed by a verified document (High confidence).
            </p>
            {DIMENSION_KEYS.map((key: DimensionKey) => (
              <div key={key} className="glass-panel anim-fade-up" style={{ padding: '18px 20px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                  <p className="font-body" style={{ color: '#ffffff', fontWeight: 600, fontSize: 14 }}>{data.dimensions[key].label}</p>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <span className="font-label" style={{ fontSize: 9, color: 'rgba(196,199,200,0.45)' }}>{data.dimensions[key].confidence} confidence</span>
                    <span className="font-label" style={{ color: '#ffb77d' }}>{data.dimensions[key].score}</span>
                  </div>
                </div>
                <p className="font-body" style={{ color: 'rgba(196,199,200,0.65)', fontSize: 13, lineHeight: 1.55 }}>{data.dimensions[key].explanation}</p>
              </div>
            ))}
          </div>
        )}
      </main>

      <nav className="bottom-nav">
        <div className="bottom-nav-item" onClick={() => navigate('/dashboard')} style={{ cursor: 'pointer' }}>
          <span className="material-symbols-outlined" style={{ fontSize: 22 }}>insights</span>
          DNA
        </div>
        <div className="bottom-nav-item" onClick={() => navigate('/digital-twin')} style={{ cursor: 'pointer' }}>
          <span className="material-symbols-outlined" style={{ fontSize: 22 }}>hub</span>
          Twin
        </div>
        <div className="bottom-nav-item active">
          <span className="material-symbols-outlined material-fill" style={{ fontSize: 22 }}>fact_check</span>
          How
        </div>
        <div className="bottom-nav-item" onClick={() => navigate('/kyc/documents')} style={{ cursor: 'pointer' }}>
          <span className="material-symbols-outlined" style={{ fontSize: 22 }}>folder_shared</span>
          Documents
        </div>
      </nav>
    </div>
  );
}
