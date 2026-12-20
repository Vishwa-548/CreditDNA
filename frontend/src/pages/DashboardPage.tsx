import { useEffect, useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  RadarChart, PolarGrid, PolarAngleAxis, Radar, ResponsiveContainer,
} from 'recharts';
import { getDashboard } from '../lib/api';
import { useAuth } from '../contexts/AuthContext';
import type { AssessmentResponse, DimensionKey } from '../lib/types';
import { DIMENSION_KEYS } from '../lib/types';

const DIM_ICONS: Record<DimensionKey, string> = {
  revenue_stability: 'trending_up',
  cash_flow_health: 'water_drop',
  debt_pressure: 'compress',
  payment_discipline: 'event_available',
  customer_stability: 'groups',
};

const CONFIDENCE_COLOR: Record<string, string> = { High: '#34d399', Medium: '#ffb77d', Low: 'rgba(196,199,200,0.5)' };

function bandFor(score: number): { color: string; label: string; glow: string } {
  if (score >= 65) return { color: '#34d399', label: 'Strong', glow: 'rgba(52,211,153,0.25)' };
  if (score >= 40) return { color: '#ffb77d', label: 'Moderate', glow: 'rgba(255,183,125,0.25)' };
  return { color: '#ff6b6b', label: 'Needs attention', glow: 'rgba(255,107,107,0.25)' };
}

function ScoreOrb({ score }: { score: number }) {
  const b = bandFor(score);
  const r = 72;
  const circ = 2 * Math.PI * r;
  const offset = circ - (score / 100) * circ;

  return (
    <div style={{ position: 'relative', display: 'inline-flex', flexDirection: 'column', alignItems: 'center' }}>
      <div style={{
        position: 'absolute', width: 200, height: 200, borderRadius: '50%',
        background: `radial-gradient(circle, ${b.glow} 0%, transparent 65%)`,
        filter: 'blur(20px)', top: '50%', left: '50%',
        transform: 'translate(-50%,-50%)', zIndex: 0,
        animation: 'orbPulse 4s ease-in-out infinite',
      }} />
      <svg width={180} height={180} viewBox="0 0 180 180" style={{ zIndex: 1, transform: 'rotate(-90deg)' }}>
        <circle cx={90} cy={90} r={r} fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth={10} />
        <circle
          cx={90} cy={90} r={r} fill="none"
          stroke={b.color} strokeWidth={10}
          strokeLinecap="round"
          strokeDasharray={circ}
          strokeDashoffset={offset}
          style={{ transition: 'stroke-dashoffset 1.2s cubic-bezier(0.16,1,0.3,1)' }}
        />
      </svg>
      <div style={{ position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%,-50%)', textAlign: 'center', zIndex: 2 }}>
        <div className="font-display-xl anim-score" style={{ color: '#ffffff', fontSize: 52, lineHeight: 1 }}>{score}</div>
        <div className="font-label" style={{ color: 'rgba(196,199,200,0.5)', marginTop: 4, fontSize: 10 }}>out of 100</div>
      </div>
    </div>
  );
}

function DimCard({ label, score, explanation, confidence, icon, idx }: {
  key?: string; label: string; score: number; explanation: string; confidence: string; icon: string; idx: number;
}) {
  const [open, setOpen] = useState(false);
  const color = score >= 70 ? '#34d399' : score >= 45 ? '#ffb77d' : '#ff6b6b';

  return (
    <div className="dim-card anim-fade-up" style={{ animationDelay: `${idx * 60}ms`, cursor: 'pointer' }} onClick={() => setOpen((v) => !v)}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
        <span className="material-symbols-outlined" style={{ fontSize: 20, color: 'rgba(196,199,200,0.5)' }}>{icon}</span>
        <span className="font-label" style={{ color, fontSize: 12 }}>{score}</span>
      </div>
      <p className="font-body" style={{ color: 'rgba(227,226,232,0.85)', fontSize: 13, marginBottom: 6 }}>{label}</p>
      <div style={{ height: 3, background: 'rgba(255,255,255,0.08)', borderRadius: 2, overflow: 'hidden', marginBottom: 8 }}>
        <div style={{ height: '100%', width: `${score}%`, background: color, borderRadius: 2, transition: 'width 0.8s cubic-bezier(0.16,1,0.3,1)', boxShadow: `0 0 8px ${color}66` }} />
      </div>
      <span className="font-label" style={{ fontSize: 9, color: CONFIDENCE_COLOR[confidence] || 'rgba(196,199,200,0.5)' }}>
        {confidence} confidence
      </span>
      {open && (
        <p className="font-body anim-slide-down" style={{ color: 'rgba(196,199,200,0.7)', fontSize: 12, marginTop: 10, borderTop: '1px solid rgba(255,255,255,0.06)', paddingTop: 10 }}>
          {explanation}
        </p>
      )}
    </div>
  );
}

export default function DashboardPage() {
  const { signOut } = useAuth();
  const navigate = useNavigate();
  const [data, setData] = useState<AssessmentResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      setData(await getDashboard());
    } catch {
      setError('Could not load your MSME assessment. Please try again.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const handleSignOut = async () => {
    await signOut();
    navigate('/login', { replace: true });
  };

  if (loading) return (
    <div style={{ minHeight: '100dvh', display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#0B0C10' }}>
      <div style={{ width: 36, height: 36, border: '2px solid rgba(255,255,255,0.2)', borderTopColor: '#ffffff', borderRadius: '50%', animation: 'spin 0.8s linear infinite' }} />
    </div>
  );

  if (error || !data) return (
    <div style={{ minHeight: '100dvh', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', background: '#0B0C10', gap: 16, padding: 24 }}>
      <p className="font-body" style={{ color: 'rgba(196,199,200,0.7)' }}>{error || 'No data available'}</p>
      <button onClick={load} className="btn-glass">Retry</button>
    </div>
  );

  const band = bandFor(data.creditdna_score);
  const radarData = DIMENSION_KEYS.map((k) => ({ subject: data.dimensions[k].label, A: data.dimensions[k].score }));
  const riskPct = data.risk_probability != null ? Math.round(data.risk_probability * 100) : null;

  return (
    <div className="page-root" style={{ background: '#0B0C10' }}>
      <div className="env-glow" />
      <div className="env-glow-bottom" />
      <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=swap" rel="stylesheet" />

      <header className="top-bar">
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <div style={{ width: 34, height: 34, borderRadius: 10, background: 'rgba(255,255,255,0.08)', border: '1px solid rgba(255,255,255,0.12)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <span className="material-symbols-outlined material-fill" style={{ fontSize: 18, color: '#ffb77d' }}>insights</span>
          </div>
          <span className="font-headline-sm" style={{ color: '#ffffff', fontSize: 17, letterSpacing: '-0.01em' }}>CreditDNA · MSME</span>
        </div>
        <button id="sign-out-btn" onClick={handleSignOut} className="btn-glass" style={{ padding: '7px 14px', fontSize: 13 }}>
          <span className="material-symbols-outlined" style={{ fontSize: 16 }}>logout</span>
          Sign out
        </button>
      </header>

      <main className="page-content" style={{ paddingTop: 88, paddingBottom: 100 }}>

        {/* MSME Overview */}
        <div className="anim-fade-up" style={{ padding: '12px 16px', marginBottom: 20, background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.07)', borderRadius: 12 }}>
          <p style={{ color: '#ffffff', fontFamily: 'Hanken Grotesk,sans-serif', fontWeight: 600, fontSize: 16 }}>{data.business_name}</p>
          <p className="font-label" style={{ color: 'rgba(196,199,200,0.5)', fontSize: 10, marginTop: 2 }}>
            {data.msme_profile.industry.replace('_', ' ')} · {data.msme_profile.business_age_years}y · {data.msme_profile.employee_count} employees
          </p>
          <p className="font-body" style={{ color: 'rgba(196,199,200,0.55)', fontSize: 12, marginTop: 8 }}>
            Monthly revenue ₹{data.msme_profile.monthly_revenue.toLocaleString('en-IN')} · PAN {data.msme_profile.pan_masked}
          </p>
          <p className="font-body" style={{ color: '#ffffff', fontSize: 13, marginTop: 6, fontWeight: 600 }}>
            Requested Loan ₹{data.msme_profile.requested_loan_amount.toLocaleString('en-IN')} · {data.msme_profile.loan_term_months} months
          </p>
        </div>

        {/* CreditDNA Score Hero */}
        <section className="glass-card anim-fade-up delay-100" style={{ textAlign: 'center', padding: '40px 28px', marginBottom: 20, position: 'relative', overflow: 'hidden' }}>
          <div className="orb-glow" style={{ width: 300, height: 300 }} />
          <p className="font-label" style={{ color: 'rgba(196,199,200,0.5)', marginBottom: 28 }}>CreditDNA Score</p>
          <ScoreOrb score={Math.round(data.creditdna_score)} />
          <div style={{ marginTop: 20 }}>
            <span style={{
              display: 'inline-flex', alignItems: 'center', gap: 6, padding: '6px 16px', borderRadius: 999,
              background: band.glow, border: `1px solid ${band.color}33`, color: band.color,
              fontFamily: 'JetBrains Mono,monospace', fontSize: 11, fontWeight: 500, letterSpacing: '0.06em', textTransform: 'uppercase',
            }}>
              <span style={{ width: 6, height: 6, borderRadius: '50%', background: band.color, flexShrink: 0 }} />
              {band.label}
            </span>
          </div>
          <div style={{ marginTop: 16, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6 }}>
            <span style={{ width: 6, height: 6, borderRadius: '50%', background: '#34d399' }} />
            <span className="font-label" style={{ color: 'rgba(52,211,153,0.6)', fontSize: 10 }}>Computed by CreditDNA Engine</span>
          </div>
        </section>

        {/* Dimensions */}
        <section className="glass-card anim-fade-up delay-200" style={{ padding: '24px', marginBottom: 20 }}>
          <p className="font-label" style={{ color: 'rgba(196,199,200,0.5)', marginBottom: 4 }}>CreditDNA Dimensions</p>
          <p className="font-body" style={{ color: 'rgba(196,199,200,0.4)', fontSize: 11, marginBottom: 20, lineHeight: 1.5 }}>
            Confidence reflects how well a score is backed by verified documents — not whether the score itself is good or bad.
          </p>
          <div style={{ height: 220, margin: '0 -8px 24px' }}>
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={radarData} outerRadius="68%">
                <PolarGrid stroke="rgba(255,255,255,0.07)" strokeWidth={1} />
                <PolarAngleAxis dataKey="subject" tick={{ fill: 'rgba(196,199,200,0.55)', fontSize: 9, fontFamily: 'Manrope' }} />
                <Radar name="CreditDNA" dataKey="A" stroke="#ffb77d" fill="#ffb77d" fillOpacity={0.08} strokeWidth={1.5} />
              </RadarChart>
            </ResponsiveContainer>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
            {DIMENSION_KEYS.map((key, i) => (
              <DimCard
                key={key}
                label={data.dimensions[key].label}
                score={data.dimensions[key].score}
                explanation={data.dimensions[key].explanation}
                confidence={data.dimensions[key].confidence}
                icon={DIM_ICONS[key]}
                idx={i}
              />
            ))}
          </div>
        </section>

        {/* ML Credit Risk */}
        <section className="glass-card glass-card-hover anim-fade-up delay-300" style={{ padding: '22px 24px', marginBottom: 20 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12 }}>
            <span className="material-symbols-outlined" style={{ fontSize: 18, color: 'rgba(196,199,200,0.5)' }}>model_training</span>
            <p className="font-label" style={{ color: 'rgba(196,199,200,0.5)', fontSize: 10 }}>ML Credit Risk (separate from CreditDNA)</p>
          </div>
          {riskPct != null ? (
            <>
              <p className="font-display-lg" style={{ color: '#ffffff', fontSize: 36 }}>{riskPct}%</p>
              <p className="font-body" style={{ color: 'rgba(196,199,200,0.55)', fontSize: 13, marginTop: 4 }}>
                Predicted default-risk probability
              </p>
              <p className="font-body" style={{ color: 'rgba(196,199,200,0.4)', fontSize: 12, marginTop: 8, lineHeight: 1.5 }}>
                A statistical estimate learned from historical loan outcomes — not a guarantee or
                an automated approve/reject decision. The final lending decision remains with the lender.
              </p>
            </>
          ) : (
            <p className="font-body" style={{ color: 'rgba(196,199,200,0.5)', fontSize: 13 }}>
              Risk model unavailable for this assessment.
            </p>
          )}
        </section>

        {/* Digital Twin CTA */}
        <button id="open-digital-twin-btn" onClick={() => navigate('/digital-twin')} className="anim-fade-up delay-350" style={{
          width: '100%', padding: '22px 24px',
          background: 'linear-gradient(135deg, rgba(255,183,125,0.12) 0%, rgba(11,12,16,0.8) 100%)',
          border: '1px solid rgba(255,183,125,0.2)', borderRadius: 20, cursor: 'pointer',
          display: 'flex', alignItems: 'center', justifyContent: 'space-between', transition: 'all 0.25s ease', marginBottom: 20,
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
            <div style={{ width: 44, height: 44, borderRadius: 12, background: 'rgba(255,183,125,0.12)', border: '1px solid rgba(255,183,125,0.2)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <span className="material-symbols-outlined material-fill" style={{ fontSize: 22, color: '#ffb77d' }}>hub</span>
            </div>
            <div style={{ textAlign: 'left' }}>
              <p className="font-headline-sm" style={{ color: '#ffffff', marginBottom: 4 }}>MSME Digital Twin</p>
              <p className="font-body" style={{ color: 'rgba(196,199,200,0.6)', fontSize: 13 }}>Evidence graph, business health, financing capacity</p>
            </div>
          </div>
          <span className="material-symbols-outlined" style={{ fontSize: 20, color: 'rgba(255,183,125,0.6)', flexShrink: 0 }}>arrow_forward</span>
        </button>

        {/* Why this assessment */}
        <section className="glass-card anim-fade-up delay-400" style={{ padding: '24px', marginBottom: 20 }}>
          <p className="font-label" style={{ color: 'rgba(196,199,200,0.5)', marginBottom: 16 }}>Why This Assessment?</p>
          {data.positive_factors.length > 0 && (
            <div style={{ marginBottom: 14 }}>
              {data.positive_factors.map((f, i) => (
                <div key={i} style={{ display: 'flex', gap: 8, alignItems: 'flex-start', marginBottom: 8 }}>
                  <span className="material-symbols-outlined" style={{ fontSize: 16, color: '#34d399', flexShrink: 0 }}>check_circle</span>
                  <p className="font-body" style={{ color: 'rgba(227,226,232,0.8)', fontSize: 13 }}>{f.text}</p>
                </div>
              ))}
            </div>
          )}
          {data.risk_factors.length > 0 && (
            <div>
              {data.risk_factors.map((f, i) => (
                <div key={i} style={{ display: 'flex', gap: 8, alignItems: 'flex-start', marginBottom: 8 }}>
                  <span className="material-symbols-outlined" style={{ fontSize: 16, color: '#ff6b6b', flexShrink: 0 }}>warning</span>
                  <p className="font-body" style={{ color: 'rgba(227,226,232,0.8)', fontSize: 13 }}>{f.text}</p>
                </div>
              ))}
            </div>
          )}
          {data.positive_factors.length === 0 && data.risk_factors.length === 0 && (
            <p className="font-body" style={{ color: 'rgba(196,199,200,0.5)', fontSize: 13 }}>No standout factors identified.</p>
          )}
          <button id="view-full-explanation-btn" onClick={() => navigate('/assessment')} className="btn-glass" style={{ marginTop: 14, width: '100%', justifyContent: 'center' }}>
            View full explanation
          </button>
        </section>

        <button id="open-documents-btn" onClick={() => navigate('/kyc/documents')} className="btn-glass anim-fade-up delay-500" style={{ width: '100%', justifyContent: 'center', height: 46 }}>
          <span className="material-symbols-outlined" style={{ fontSize: 16 }}>folder_shared</span>
          Document Verification
        </button>
      </main>

      <nav className="bottom-nav" style={{ display: 'flex' }}>
        <div className="bottom-nav-item active">
          <span className="material-symbols-outlined material-fill" style={{ fontSize: 22 }}>insights</span>
          DNA
        </div>
        <div className="bottom-nav-item" onClick={() => navigate('/digital-twin')} style={{ cursor: 'pointer' }}>
          <span className="material-symbols-outlined" style={{ fontSize: 22 }}>hub</span>
          Twin
        </div>
        <div className="bottom-nav-item" onClick={() => navigate('/assessment')} style={{ cursor: 'pointer' }}>
          <span className="material-symbols-outlined" style={{ fontSize: 22 }}>fact_check</span>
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
