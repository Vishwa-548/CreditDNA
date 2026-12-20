import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { getModelInfo } from '../lib/api';
import type { ModelInfo, ModelMetrics } from '../lib/types';

const METRIC_KEYS = ['accuracy', 'precision', 'recall', 'f1', 'roc_auc'] as const;

export default function ModelInfoPage() {
  const navigate = useNavigate();
  const [info, setInfo] = useState<ModelInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    getModelInfo().then(setInfo).catch(() => setError('No trained model found. Run `python ml/train.py`.')).finally(() => setLoading(false));
  }, []);

  const chartData = info
    ? Object.entries(info.results).map(([name, m]: [string, ModelMetrics]) => ({
        model: name.replace('_', ' '),
        ...METRIC_KEYS.reduce((acc, k) => ({ ...acc, [k]: m[k] }), {} as Record<string, number>),
      }))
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
          <h1 className="font-headline-sm" style={{ color: '#ffffff', fontSize: 16 }}>ML Model Info</h1>
          <p className="font-label" style={{ color: 'rgba(196,199,200,0.45)', fontSize: 10 }}>Transparency &amp; metrics</p>
        </div>
        <div style={{ width: 40 }} />
      </header>

      <main className="page-content-wide">
        {loading && (
          <div style={{ display: 'flex', justifyContent: 'center', padding: 40 }}>
            <div style={{ width: 28, height: 28, border: '2px solid rgba(255,255,255,0.2)', borderTopColor: '#ffffff', borderRadius: '50%', animation: 'spin 0.8s linear infinite' }} />
          </div>
        )}
        {error && <p className="font-body" style={{ color: 'rgba(196,199,200,0.7)', textAlign: 'center' }}>{error}</p>}

        {info && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>

            <div className="glass-card anim-fade-up" style={{ padding: '22px 24px' }}>
              <p className="font-label" style={{ color: 'rgba(196,199,200,0.5)', marginBottom: 14 }}>Dataset</p>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: 14 }}>
                <div>
                  <p className="font-label" style={{ fontSize: 10, color: 'rgba(196,199,200,0.4)' }}>Source</p>
                  <p className="font-body" style={{ color: '#ffffff', fontSize: 13 }}>{info.dataset}</p>
                </div>
                <div>
                  <p className="font-label" style={{ fontSize: 10, color: 'rgba(196,199,200,0.4)' }}>Records</p>
                  <p className="font-body" style={{ color: '#ffffff', fontSize: 13 }}>{info.n_records.toLocaleString()}</p>
                </div>
                <div>
                  <p className="font-label" style={{ fontSize: 10, color: 'rgba(196,199,200,0.4)' }}>Train / Test</p>
                  <p className="font-body" style={{ color: '#ffffff', fontSize: 13 }}>{info.n_train.toLocaleString()} / {info.n_test.toLocaleString()}</p>
                </div>
                <div>
                  <p className="font-label" style={{ fontSize: 10, color: 'rgba(196,199,200,0.4)' }}>Target</p>
                  <p className="font-body" style={{ color: '#ffffff', fontSize: 13 }}>{info.target}</p>
                </div>
                <div>
                  <p className="font-label" style={{ fontSize: 10, color: 'rgba(196,199,200,0.4)' }}>Best model</p>
                  <p className="font-body" style={{ color: '#ffb77d', fontSize: 13, textTransform: 'capitalize' }}>{info.best_model.replace('_', ' ')}</p>
                </div>
                <div>
                  <p className="font-label" style={{ fontSize: 10, color: 'rgba(196,199,200,0.4)' }}>Version</p>
                  <p className="font-body" style={{ color: '#ffffff', fontSize: 13 }}>{info.model_version}</p>
                </div>
              </div>
              <p className="font-body" style={{ color: 'rgba(196,199,200,0.45)', fontSize: 12, marginTop: 14, lineHeight: 1.5 }}>{info.dataset_source}</p>
            </div>

            <div className="glass-card anim-fade-up delay-100" style={{ padding: '22px 24px' }}>
              <p className="font-label" style={{ color: 'rgba(196,199,200,0.5)', marginBottom: 14 }}>Model Performance</p>
              <div style={{ height: 260 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" vertical={false} />
                    <XAxis dataKey="model" tick={{ fontSize: 10, fill: 'rgba(196,199,200,0.55)', fontFamily: 'Manrope' }} axisLine={false} tickLine={false} />
                    <YAxis domain={[0, 1]} tick={{ fontSize: 9, fill: 'rgba(196,199,200,0.4)' }} axisLine={false} tickLine={false} />
                    <Tooltip contentStyle={{ background: 'rgba(18,19,23,0.95)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 10 }} />
                    <Legend wrapperStyle={{ fontSize: 11, fontFamily: 'Manrope' }} />
                    <Bar dataKey="accuracy" fill="#8ecae6" radius={[3, 3, 0, 0]} />
                    <Bar dataKey="precision" fill="#ffb77d" radius={[3, 3, 0, 0]} />
                    <Bar dataKey="recall" fill="#34d399" radius={[3, 3, 0, 0]} />
                    <Bar dataKey="f1" fill="#c792ea" radius={[3, 3, 0, 0]} />
                    <Bar dataKey="roc_auc" fill="#ffffff" radius={[3, 3, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {Object.entries(info.results).map(([name, m]: [string, ModelMetrics], i) => (
              <div key={name} className="glass-panel anim-fade-up" style={{ padding: '18px 20px', animationDelay: `${i * 60}ms` }}>
                <p className="font-body" style={{ color: '#ffffff', fontWeight: 600, fontSize: 14, marginBottom: 12, textTransform: 'capitalize' }}>{name.replace('_', ' ')}</p>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: 10, marginBottom: 14 }}>
                  {METRIC_KEYS.map((k) => (
                    <div key={k} style={{ textAlign: 'center' }}>
                      <p className="font-label" style={{ fontSize: 9, color: 'rgba(196,199,200,0.4)', marginBottom: 4 }}>{k.replace('_', ' ')}</p>
                      <p className="font-body" style={{ color: '#ffb77d', fontSize: 15, fontWeight: 600 }}>{(m[k] * 100).toFixed(1)}%</p>
                    </div>
                  ))}
                </div>
                <p className="font-label" style={{ fontSize: 10, color: 'rgba(196,199,200,0.4)', marginBottom: 8 }}>Confusion Matrix</p>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6, maxWidth: 280 }}>
                  <div style={{ background: 'rgba(52,211,153,0.1)', border: '1px solid rgba(52,211,153,0.2)', borderRadius: 8, padding: 10, textAlign: 'center' }}>
                    <p className="font-label" style={{ fontSize: 9, color: 'rgba(196,199,200,0.5)' }}>True Neg</p>
                    <p style={{ color: '#34d399', fontSize: 16, fontWeight: 700 }}>{m.confusion_matrix.true_negative.toLocaleString()}</p>
                  </div>
                  <div style={{ background: 'rgba(255,107,107,0.1)', border: '1px solid rgba(255,107,107,0.2)', borderRadius: 8, padding: 10, textAlign: 'center' }}>
                    <p className="font-label" style={{ fontSize: 9, color: 'rgba(196,199,200,0.5)' }}>False Pos</p>
                    <p style={{ color: '#ff6b6b', fontSize: 16, fontWeight: 700 }}>{m.confusion_matrix.false_positive.toLocaleString()}</p>
                  </div>
                  <div style={{ background: 'rgba(255,107,107,0.1)', border: '1px solid rgba(255,107,107,0.2)', borderRadius: 8, padding: 10, textAlign: 'center' }}>
                    <p className="font-label" style={{ fontSize: 9, color: 'rgba(196,199,200,0.5)' }}>False Neg</p>
                    <p style={{ color: '#ff6b6b', fontSize: 16, fontWeight: 700 }}>{m.confusion_matrix.false_negative.toLocaleString()}</p>
                  </div>
                  <div style={{ background: 'rgba(52,211,153,0.1)', border: '1px solid rgba(52,211,153,0.2)', borderRadius: 8, padding: 10, textAlign: 'center' }}>
                    <p className="font-label" style={{ fontSize: 9, color: 'rgba(196,199,200,0.5)' }}>True Pos</p>
                    <p style={{ color: '#34d399', fontSize: 16, fontWeight: 700 }}>{m.confusion_matrix.true_positive.toLocaleString()}</p>
                  </div>
                </div>
              </div>
            ))}

            <div className="glass-panel anim-fade-up" style={{ padding: '18px 20px' }}>
              <p className="font-label" style={{ color: 'rgba(196,199,200,0.5)', marginBottom: 10 }}>Features Used</p>
              <p className="font-body" style={{ color: 'rgba(196,199,200,0.45)', fontSize: 12, marginBottom: 6 }}>Numeric ({info.numeric_features.length})</p>
              <p className="font-body" style={{ color: 'rgba(227,226,232,0.75)', fontSize: 12, marginBottom: 12 }}>{info.numeric_features.join(', ')}</p>
              <p className="font-body" style={{ color: 'rgba(196,199,200,0.45)', fontSize: 12, marginBottom: 6 }}>Categorical ({info.categorical_features.length})</p>
              <p className="font-body" style={{ color: 'rgba(227,226,232,0.75)', fontSize: 12 }}>{info.categorical_features.join(', ')}</p>
            </div>
          </div>
        )}
      </main>

      <nav className="bottom-nav">
        <div className="bottom-nav-item" onClick={() => navigate('/dashboard')} style={{ cursor: 'pointer' }}>
          <span className="material-symbols-outlined" style={{ fontSize: 22 }}>insights</span>
          DNA
        </div>
        <div className="bottom-nav-item" onClick={() => navigate('/stress-test')} style={{ cursor: 'pointer' }}>
          <span className="material-symbols-outlined" style={{ fontSize: 22 }}>speed</span>
          Stress
        </div>
        <div className="bottom-nav-item" onClick={() => navigate('/assessment')} style={{ cursor: 'pointer' }}>
          <span className="material-symbols-outlined" style={{ fontSize: 22 }}>fact_check</span>
          Why
        </div>
        <div className="bottom-nav-item active">
          <span className="material-symbols-outlined material-fill" style={{ fontSize: 22 }}>query_stats</span>
          Model
        </div>
      </nav>
    </div>
  );
}
