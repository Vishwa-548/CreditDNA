import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getDigitalTwin } from '../lib/api';
import type { DigitalTwin, EconomicActivityEdge } from '../lib/types';

const NODE_LABELS: Record<string, string> = {
  business: 'Business',
  customers: 'Customers',
  suppliers: 'Suppliers',
  bank_accounts: 'Bank Accounts',
  gst: 'GST',
  loans: 'Loans',
};

const STATUS_COLOR: Record<EconomicActivityEdge['status'], string> = {
  connected: '#34d399',
  pending_verification: '#ffb77d',
  not_connected: 'rgba(196,199,200,0.3)',
};

const STATUS_LABEL: Record<EconomicActivityEdge['status'], string> = {
  connected: 'Connected',
  pending_verification: 'Pending Verification',
  not_connected: 'Not Connected',
};

function ActivityGraph({ edges }: { edges: EconomicActivityEdge[] }) {
  const cx = 150, cy = 150, r = 108;
  const nodePositions = edges.map((edge, i) => {
    const angle = (i * (360 / edges.length) - 90) * (Math.PI / 180);
    return { edge, x: cx + r * Math.cos(angle), y: cy + r * Math.sin(angle) };
  });

  return (
    <svg viewBox="0 0 300 300" style={{ width: '100%', maxWidth: 320, margin: '0 auto', display: 'block' }}>
      {nodePositions.map(({ edge, x, y }) => (
        <line
          key={`line-${edge.to}`}
          x1={cx} y1={cy} x2={x} y2={y}
          stroke={STATUS_COLOR[edge.status]}
          strokeWidth={2}
          strokeDasharray={edge.status === 'not_connected' ? '4 4' : undefined}
        />
      ))}
      <circle cx={cx} cy={cy} r={30} fill="rgba(255,183,125,0.12)" stroke="#ffb77d" strokeWidth={1.5} />
      <text x={cx} y={cy + 4} textAnchor="middle" fontSize={11} fontFamily="Manrope,sans-serif" fill="#ffffff" fontWeight={600}>
        Business
      </text>
      {nodePositions.map(({ edge, x, y }) => (
        <g key={`node-${edge.to}`}>
          <circle cx={x} cy={y} r={26} fill="rgba(255,255,255,0.04)" stroke={STATUS_COLOR[edge.status]} strokeWidth={1.5} />
          <text x={x} y={y + 4} textAnchor="middle" fontSize={9.5} fontFamily="Manrope,sans-serif" fill="#ffffff">
            {NODE_LABELS[edge.to] || edge.to}
          </text>
        </g>
      ))}
    </svg>
  );
}

export default function DigitalTwinPage() {
  const navigate = useNavigate();
  const [twin, setTwin] = useState<DigitalTwin | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    getDigitalTwin()
      .then(setTwin)
      .catch(() => setError('Could not load the Digital Twin.'))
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
          <h1 className="font-headline-sm" style={{ color: '#ffffff', fontSize: 16 }}>MSME Digital Twin</h1>
          <p className="font-label" style={{ color: 'rgba(196,199,200,0.45)', fontSize: 10 }}>Evidence-based business representation</p>
        </div>
        <div style={{ width: 40 }} />
      </header>

      <main className="page-content">
        {loading && (
          <div style={{ display: 'flex', justifyContent: 'center', padding: 40 }}>
            <div style={{ width: 28, height: 28, border: '2px solid rgba(255,255,255,0.2)', borderTopColor: '#ffffff', borderRadius: '50%', animation: 'spin 0.8s linear infinite' }} />
          </div>
        )}
        {error && <p className="font-body" style={{ color: 'rgba(196,199,200,0.7)', textAlign: 'center' }}>{error}</p>}

        {twin && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>

            {/* Economic Activity Graph */}
            <section className="glass-card anim-fade-up" style={{ padding: '24px 20px' }}>
              <p className="font-label" style={{ color: 'rgba(196,199,200,0.5)', marginBottom: 16 }}>Economic Activity Graph</p>
              <ActivityGraph edges={twin.economic_activity_graph} />
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, justifyContent: 'center', marginTop: 16 }}>
                {(['connected', 'pending_verification', 'not_connected'] as const).map((s) => (
                  <div key={s} style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                    <span style={{ width: 8, height: 8, borderRadius: '50%', background: STATUS_COLOR[s] }} />
                    <span className="font-label" style={{ fontSize: 10, color: 'rgba(196,199,200,0.5)' }}>{STATUS_LABEL[s]}</span>
                  </div>
                ))}
              </div>
            </section>

            {/* Business Truth Engine: 3 metrics */}
            <section style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
              <div className="glass-panel anim-fade-up delay-100" style={{ padding: '16px 18px', textAlign: 'center' }}>
                <p className="font-label" style={{ fontSize: 10, color: 'rgba(196,199,200,0.45)', marginBottom: 8 }}>Business Health</p>
                <p className="font-display-lg" style={{ color: '#ffffff', fontSize: 30 }}>{twin.business_health.score}</p>
                <p className="font-label" style={{ fontSize: 10, color: '#ffb77d' }}>{twin.business_health.label}</p>
              </div>
              <div className="glass-panel anim-fade-up delay-150" style={{ padding: '16px 18px', textAlign: 'center' }}>
                <p className="font-label" style={{ fontSize: 10, color: 'rgba(196,199,200,0.45)', marginBottom: 8 }}>Evidence Confidence</p>
                <p className="font-display-lg" style={{ color: '#ffffff', fontSize: 30 }}>{twin.evidence_confidence.score}</p>
                <p className="font-label" style={{ fontSize: 10, color: '#ffb77d' }}>{twin.evidence_confidence.label} · {twin.evidence_confidence.completeness_pct}% complete</p>
              </div>
            </section>

            <section className="glass-panel anim-fade-up delay-200" style={{ padding: '18px 20px' }}>
              <p className="font-label" style={{ fontSize: 10, color: 'rgba(196,199,200,0.45)', marginBottom: 10 }}>Financing Capacity (Estimate)</p>
              <p className="font-display-lg" style={{ color: '#ffffff', fontSize: 28 }}>
                ₹{(twin.financing_capacity.estimated_principal_capacity / 100000).toFixed(1)}L
              </p>
              <p className="font-body" style={{ color: 'rgba(196,199,200,0.55)', fontSize: 12, marginTop: 4 }}>
                Requested: ₹{(twin.financing_capacity.requested_amount / 100000).toFixed(1)}L ·{' '}
                <span style={{ color: twin.financing_capacity.within_estimated_capacity ? '#34d399' : '#ff6b6b' }}>
                  {twin.financing_capacity.within_estimated_capacity ? 'Within estimated capacity' : 'Above estimated capacity'}
                </span>
              </p>
              <p className="font-body" style={{ color: 'rgba(196,199,200,0.4)', fontSize: 11, marginTop: 10, fontStyle: 'italic' }}>
                {twin.financing_capacity.disclaimer}
              </p>
            </section>

            {/* Evidence Reconciliation */}
            <section className="glass-panel anim-fade-up delay-250" style={{ padding: '18px 20px' }}>
              <p className="font-label" style={{ fontSize: 10, color: 'rgba(196,199,200,0.45)', marginBottom: 10 }}>Evidence Reconciliation — Turnover</p>
              {twin.evidence_reconciliation.sources.length === 0 ? (
                <p className="font-body" style={{ color: 'rgba(196,199,200,0.5)', fontSize: 13 }}>No sources yet.</p>
              ) : (
                twin.evidence_reconciliation.sources.map((s, i) => (
                  <div key={i} style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                    <span className="font-body" style={{ fontSize: 12, color: 'rgba(227,226,232,0.75)' }}>{s.source}</span>
                    <span className="font-body" style={{ fontSize: 12, color: '#fff' }}>₹{s.value.toLocaleString('en-IN')}</span>
                  </div>
                ))
              )}
              {twin.evidence_reconciliation.consistency_pct != null && (
                <p className="font-label" style={{ fontSize: 11, color: '#ffb77d', marginTop: 8 }}>
                  {twin.evidence_reconciliation.consistency_pct}% consistency
                </p>
              )}
              <p className="font-body" style={{ color: 'rgba(196,199,200,0.5)', fontSize: 12, marginTop: 8, lineHeight: 1.5 }}>
                {twin.evidence_reconciliation.note}
              </p>
            </section>

            {/* Data Contradictions */}
            {twin.data_contradictions.length > 0 && (
              <section className="glass-panel anim-fade-up delay-300" style={{ padding: '18px 20px' }}>
                <p className="font-label" style={{ fontSize: 10, color: '#ff6b6b', marginBottom: 10 }}>Potential Data Inconsistencies</p>
                {twin.data_contradictions.map((c, i) => (
                  <div key={i} style={{ display: 'flex', gap: 8, alignItems: 'flex-start', marginBottom: 8 }}>
                    <span className="material-symbols-outlined" style={{ fontSize: 15, color: '#ff6b6b', flexShrink: 0 }}>warning</span>
                    <p className="font-body" style={{ color: 'rgba(227,226,232,0.8)', fontSize: 12 }}>{c.description}</p>
                  </div>
                ))}
              </section>
            )}

            {/* Sector note */}
            {twin.sector_note && (
              <section className="glass-panel anim-fade-up delay-350" style={{ padding: '18px 20px' }}>
                <p className="font-label" style={{ fontSize: 10, color: 'rgba(196,199,200,0.45)', marginBottom: 8 }}>Sector Context</p>
                <p className="font-body" style={{ color: 'rgba(227,226,232,0.75)', fontSize: 12, lineHeight: 1.55 }}>{twin.sector_note}</p>
              </section>
            )}
          </div>
        )}
      </main>

      <nav className="bottom-nav">
        <div className="bottom-nav-item" onClick={() => navigate('/dashboard')} style={{ cursor: 'pointer' }}>
          <span className="material-symbols-outlined" style={{ fontSize: 22 }}>insights</span>
          DNA
        </div>
        <div className="bottom-nav-item active">
          <span className="material-symbols-outlined material-fill" style={{ fontSize: 22 }}>hub</span>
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
