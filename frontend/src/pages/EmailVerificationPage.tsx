import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { auth } from '../lib/firebase';
import { sendEmailOtp, verifyEmailOtp } from '../lib/api';

function mapError(err: unknown): string {
  const detail = axios.isAxiosError(err) ? (err.response?.data as { detail?: string })?.detail : undefined;
  if (detail) return detail;
  return err instanceof Error ? err.message : 'Something went wrong. Please try again.';
}

export default function EmailVerificationPage() {
  const navigate = useNavigate();
  const email = auth.currentUser?.email || '';
  const [step, setStep] = useState<'send' | 'verify'>('send');
  const [code, setCode] = useState('');
  const [busy, setBusy] = useState(false);
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState('');
  const [resendCooldown, setResendCooldown] = useState(0);

  const startCooldown = () => {
    setResendCooldown(30);
    const interval = setInterval(() => {
      setResendCooldown((c) => {
        if (c <= 1) {
          clearInterval(interval);
          return 0;
        }
        return c - 1;
      });
    }, 1000);
  };

  const sendCode = async () => {
    setError('');
    setBusy(true);
    try {
      await sendEmailOtp();
      setStep('verify');
      startCooldown();
    } catch (err) {
      setError(mapError(err));
    } finally {
      setBusy(false);
    }
  };

  const verifyCode = async () => {
    setError('');
    if (!/^\d{6}$/.test(code)) {
      setError('Enter the 6-digit code sent to your email.');
      return;
    }
    setChecking(true);
    try {
      await verifyEmailOtp(code);
      navigate('/dashboard', { replace: true });
    } catch (err) {
      setError(mapError(err));
    } finally {
      setChecking(false);
    }
  };

  return (
    <div className="page-root" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: '100dvh', padding: '20px' }}>
      <div className="env-glow" />
      <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=swap" rel="stylesheet" />

      <div style={{ width: '100%', maxWidth: 420, zIndex: 1 }}>
        <div className="anim-fade-up" style={{ textAlign: 'center', marginBottom: 36 }}>
          <div style={{
            width: 56, height: 56, background: 'rgba(255,255,255,0.06)',
            border: '1px solid rgba(255,255,255,0.12)', borderRadius: 16,
            display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 16px',
          }}>
            <span className="material-symbols-outlined material-fill" style={{ fontSize: 26, color: '#ffb77d' }}>mail</span>
          </div>
          <h1 className="font-headline" style={{ color: '#ffffff', marginBottom: 8 }}>Verify Your Email</h1>
          <p className="font-body" style={{ color: 'rgba(196,199,200,0.65)' }}>
            Step 3 of 3 — final step before your CreditDNA assessment.
          </p>
        </div>

        <div className="glass-card anim-fade-up delay-150" style={{ padding: 32 }}>
          {error && (
            <div className="anim-slide-down" style={{
              background: 'rgba(255,180,171,0.08)', border: '1px solid rgba(255,180,171,0.2)',
              borderRadius: 10, padding: '10px 14px', color: '#ffb4ab', fontFamily: 'Manrope,sans-serif',
              fontSize: 13, marginBottom: 20,
            }}>
              {error}
            </div>
          )}

          {step === 'send' ? (
            <>
              <p className="font-body" style={{ color: 'rgba(196,199,200,0.7)', fontSize: 13, marginBottom: 20 }}>
                We'll send a 6-digit verification code to <strong style={{ color: '#fff' }}>{email}</strong>.
              </p>
              <button id="send-otp-btn" onClick={sendCode} disabled={busy} className="btn-primary" style={{ width: '100%', height: 50 }}>
                {busy ? (
                  <span style={{ width: 18, height: 18, border: '2px solid #1a1c1c', borderTopColor: 'transparent', borderRadius: '50%', animation: 'spin 0.7s linear infinite' }} />
                ) : (
                  <>
                    <span className="material-symbols-outlined material-fill" style={{ fontSize: 18 }}>send</span>
                    Send Code
                  </>
                )}
              </button>
            </>
          ) : (
            <>
              <p className="font-body" style={{ color: 'rgba(196,199,200,0.6)', fontSize: 13, marginBottom: 16 }}>
                Enter the 6-digit code sent to {email}.
              </p>
              <label className="field-label">Verification Code</label>
              <input
                className="ghost-input"
                style={{ paddingLeft: 14, marginBottom: 16, letterSpacing: '0.3em', textAlign: 'center' }}
                value={code}
                maxLength={6}
                onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))}
                placeholder="000000"
              />
              <button id="verify-otp-btn" onClick={verifyCode} disabled={checking} className="btn-primary" style={{ width: '100%', height: 50, marginBottom: 12 }}>
                {checking ? (
                  <span style={{ width: 18, height: 18, border: '2px solid #1a1c1c', borderTopColor: 'transparent', borderRadius: '50%', animation: 'spin 0.7s linear infinite' }} />
                ) : (
                  <>
                    <span className="material-symbols-outlined material-fill" style={{ fontSize: 18 }}>check_circle</span>
                    Verify &amp; Continue
                  </>
                )}
              </button>
              <button
                id="resend-otp-btn"
                onClick={sendCode}
                disabled={resendCooldown > 0 || busy}
                className="btn-glass"
                style={{ width: '100%', height: 44, justifyContent: 'center', opacity: resendCooldown > 0 ? 0.5 : 1 }}
              >
                {resendCooldown > 0 ? `Resend code in ${resendCooldown}s` : 'Resend code'}
              </button>
              <button
                onClick={() => { setStep('send'); setCode(''); setError(''); }}
                style={{ width: '100%', marginTop: 12, background: 'none', border: 'none', color: 'rgba(196,199,200,0.5)', fontSize: 12, cursor: 'pointer' }}
              >
                Back
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
