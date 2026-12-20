import { useState, useCallback, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell,
} from 'recharts';
import { runStressTest, getScenarios } from '../lib/api';
import type { ScenarioId, ScenarioInfo, StressTestResult, DimensionKey } from '../lib/types';
import { DIMENSION_KEYS } from '../lib/types';

// Icons are a presentation-only concern, not part of the scenario data the
// backend owns — labels/descriptions are fetched from GET /api/stress-test/scenarios
// (backend/app/services/stress_testing.py::SCENARIOS) so they're never duplicated here.
const SCENARIO_ICONS: Record<ScenarioId, string> = {
  revenue_drop_20: 'trending_down',
  revenue_drop_30: 'trending_down',
  major_customer_lost: 'person_remove',
  expenses_increase_20: 'trending_up',
  supplier_costs_increase_15: 'local_shipping',
  debt_payment_increase: 'payments',
  cash_reserves_decrease: 'account_balance_wallet',
};

const DIM_SHORT: Record<DimensionKey, string> = {
  revenue_stability: 'Revenue',
  cash_flow_health: 'Cash Flow',
  debt_pressure: 'Debt',
  payment_discipline: 'Payment',
  customer_stability: 'Customer',
};

export default function StressTestPage() {
  const navigate = useNavigate();
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [scenariosError, setScenariosError] = useState('');
  const [selected, setSelected] = useState<ScenarioId | null>(null);
  const [result, setResult] = useState<StressTestResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    getScenarios().then(setScenarios).catch(() => setScenariosError('Could not load stress scenarios.'));
  }, []);

  const runTest = useCallback(async (scenario: ScenarioId) => {
    setSelected(scenario);
    setLoading(true);
    setError('');
    setResult(null);
    try {
      setResult(await runStressTest(scenario));
    } catch {
      setError('Simulation failed. Please try again.');
    } finally {
      setLoading(false);
    }
  }, []);

  const deltaIsNeg = result ? result.score_change < 0 : false;
  const deltaColor = deltaIsNeg ? '#ff6b6b' : '#34d399';

  const chartData = result
    ? DIMENSION_KEYS.map((k) => ({ dim: DIM_SHORT[k], delta: result.dimension_deltas[k] }))
    : [];

  return (
    <div className="page-root" style={{ background: '#0B0C10' }}>
      <div className="env-glow" />
      <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=swap" rel="stylesheet" />

      <header className="top-bar">
        <button onClick={() => navigate('/dashboard')} className="btn-icon" id="back-to-dashboard-btn">
          <span className="material-symbols-outlined" style={{ fontSize: 20 }}>arrow_back</span>
        </button>
        <div style={{ textAlign: 'center' }}>
          <h1 className="font-headline-sm" style={{ color: '#ffffff', fontSize: 16 }}>MSME Stress Test</h1>
          <p className="font-label" style={{ color: 'rgba(196,199,200,0.45)', fontSize: 10 }}>Simulate business shocks</p>
        </div>
        <div style={{ width: 40 }} />
      </header>

      <main className="page-content">

        <section className="anim-fade-up" style={{ marginBottom: 20 }}>
          <p className="font-label" style={{ color: 'rgba(196,199,200,0.45)', marginBottom: 12 }}>Choose a scenario</p>
          {scenariosError && (
            <p className="font-body" style={{ color: 'rgba(196,199,200,0.5)', fontSize: 13, marginBottom: 12 }}>{scenariosError}</p>
          )}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
            {scenarios.map((s) => {
              const active = selected === s.id;
              return (
                <button
                  key={s.id}
                  id={`scenario-${s.id}`}
                  onClick={() => runTest(s.id)}
                  style={{
                    padding: '14px 16px', borderRadius: 14, textAlign: 'left', cursor: 'pointer',
                    background: active ? 'rgba(255,255,255,0.1)' : 'rgba(255,255,255,0.04)',
                    border: active ? '1px solid rgba(255,255,255,0.25)' : '1px solid rgba(255,255,255,0.08)',
                    transition: 'all 0.2s ease',
                    transform: active ? 'scale(1.02)' : 'scale(1)',
                  }}
                >
                  <div style={{ marginBottom: 8 }}>
                    <span className="material-symbols-outlined material-fill" style={{ fontSize: 22, color: active ? '#ffb77d' : 'rgba(196,199,200,0.5)', transition: 'color 0.2s ease' }}>{SCENARIO_ICONS[s.id] ?? 'bolt'}</span>
                  </div>
                  <p className="font-body" style={{ color: active ? '#ffffff' : 'rgba(227,226,232,0.8)', fontWeight: active ? 600 : 400, fontSize: 13, marginBottom: 2 }}>{s.label}</p>
                  <p className="font-label" style={{ color: 'rgba(196,199,200,0.4)', fontSize: 10, textTransform: 'none' }}>{s.description}</p>
                </button>
              );
            })}
          </div>
        </section>

        {loading && (
          <div className="anim-fade-in" style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 20 }}>
            <div style={{ width: 16, height: 16, border: '2px solid rgba(255,255,255,0.2)', borderTopColor: '#ffb77d', borderRadius: '50%', animation: 'spin 0.7s linear infinite' }} />
            <span className="font-label" style={{ color: 'rgba(196,199,200,0.5)', fontSize: 11 }}>Running simulation…</span>
          </div>
        )}

        {result && !loading && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>

            <div className="glass-card anim-fade-up" style={{ padding: '32px 24px', textAlign: 'center', position: 'relative', overflow: 'hidden' }}>
              <div style={{ position: 'absolute', inset: 0, background: 'linear-gradient(135deg, rgba(255,183,125,0.06) 0%, transparent 60%)' }} />
              <p className="font-label" style={{ color: 'rgba(196,199,200,0.5)', marginBottom: 16 }}>{result.scenario_label}</p>
              <p className="font-body" style={{ color: 'rgba(196,199,200,0.55)', fontSize: 12, marginBottom: 16 }}>{result.scenario_description}</p>
              <div style={{ display: 'flex', alignItems: 'flex-end', justifyContent: 'center', gap: 24 }}>
                <div>
                  <p className="font-label" style={{ color: 'rgba(196,199,200,0.4)', fontSize: 10 }}>Baseline</p>
                  <p className="font-display-lg" style={{ color: 'rgba(255,255,255,0.6)', fontSize: 34 }}>{result.baseline_score.toFixed(0)}</p>
                </div>
                <span className="material-symbols-outlined" style={{ fontSize: 24, color: 'rgba(196,199,200,0.3)', marginBottom: 10 }}>arrow_forward</span>
                <div>
                  <p className="font-label" style={{ color: 'rgba(196,199,200,0.4)', fontSize: 10 }}>Scenario</p>
                  <p className="font-display-xl" style={{ color: deltaColor, fontSize: 44 }}>{result.scenario_score.toFixed(0)}</p>
                </div>
              </div>
              <p style={{ marginTop: 14, fontFamily: 'JetBrains Mono,monospace', fontSize: 14, color: deltaColor }}>
                {result.score_change > 0 ? '+' : ''}{result.score_change.toFixed(1)} points
              </p>
            </div>

            <div className="glass-panel anim-fade-up delay-100" style={{ padding: '18px 20px' }}>
              <p className="font-label" style={{ color: 'rgba(196,199,200,0.5)', marginBottom: 14 }}>Dimension impact</p>
              <div style={{ height: 180 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData} layout="vertical" margin={{ left: 10 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" horizontal={false} />
                    <XAxis type="number" tick={{ fontSize: 9, fill: 'rgba(196,199,200,0.4)', fontFamily: 'JetBrains Mono' }} axisLine={false} tickLine={false} />
                    <YAxis type="category" dataKey="dim" tick={{ fontSize: 10, fill: 'rgba(196,199,200,0.6)', fontFamily: 'Manrope' }} axisLine={false} tickLine={false} width={70} />
                    <Tooltip
                      contentStyle={{ background: 'rgba(18,19,23,0.95)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 10 }}
                      labelStyle={{ color: 'rgba(196,199,200,0.6)' }}
                    />
                    <Bar dataKey="delta" radius={[0, 4, 4, 0]}>
                      {chartData.map((d, i) => (
                        <Cell key={i} fill={d.delta < 0 ? '#ff6b6b' : '#34d399'} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {result.explanation_text && (
              <div className="glass-panel anim-fade-up delay-200" style={{ padding: '18px 20px' }}>
                <p className="font-body" style={{ color: 'rgba(227,226,232,0.85)', fontSize: 14, lineHeight: 1.65 }}>{result.explanation_text}</p>
                <div style={{ marginTop: 14, display: 'flex', alignItems: 'center', gap: 6 }}>
                  <span style={{ width: 6, height: 6, borderRadius: '50%', background: '#34d399', flexShrink: 0 }} />
                  <span className="font-label" style={{ color: 'rgba(52,211,153,0.6)', fontSize: 10 }}>Analysis by CreditDNA Engine</span>
                </div>
              </div>
            )}

            {error && (
              <div style={{ background: 'rgba(255,180,171,0.08)', border: '1px solid rgba(255,180,171,0.2)', borderRadius: 12, padding: '12px 16px', color: '#ffb4ab', fontFamily: 'Manrope,sans-serif', fontSize: 13 }}>
                {error}
              </div>
            )}
          </div>
        )}

        {!result && !loading && (
          <p className="font-body anim-fade-up delay-100" style={{ color: 'rgba(196,199,200,0.45)', fontSize: 13, textAlign: 'center', marginTop: 20 }}>
            Select a scenario above to run a live simulation.
          </p>
        )}
      </main>

      <nav className="bottom-nav">
        <div className="bottom-nav-item" onClick={() => navigate('/dashboard')} style={{ cursor: 'pointer' }}>
          <span className="material-symbols-outlined" style={{ fontSize: 22 }}>insights</span>
          DNA
        </div>
        <div className="bottom-nav-item active">
          <span className="material-symbols-outlined material-fill" style={{ fontSize: 22 }}>speed</span>
          Stress
        </div>
        <div className="bottom-nav-item" onClick={() => navigate('/assessment')} style={{ cursor: 'pointer' }}>
          <span className="material-symbols-outlined" style={{ fontSize: 22 }}>fact_check</span>
          Why
        </div>
        <div className="bottom-nav-item" onClick={() => navigate('/model-info')} style={{ cursor: 'pointer' }}>
          <span className="material-symbols-outlined" style={{ fontSize: 22 }}>query_stats</span>
          Model
        </div>
      </nav>
    </div>
  );
}
