import { useState, useRef, useEffect, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';

export default function LoginPage() {
  const { signIn, signUp, signInWithGoogle } = useAuth();
  const navigate = useNavigate();
  const [isLogin, setIsLogin] = useState(true);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const formRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (formRef.current) {
      formRef.current.style.opacity = '0';
      formRef.current.style.transform = 'translateY(16px)';
      setTimeout(() => {
        if (formRef.current) {
          formRef.current.style.transition = 'opacity 0.4s ease, transform 0.4s ease';
          formRef.current.style.opacity = '1';
          formRef.current.style.transform = 'translateY(0)';
        }
      }, 50);
    }
  }, [isLogin]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      if (isLogin) {
        await signIn(email, password);
      } else {
        await signUp(email, password, name);
      }
      navigate('/dashboard');
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Authentication failed.';
      setError(msg.replace('Firebase: ', '').replace(/\(auth.*\)\.?/, '').trim());
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleSignIn = async () => {
    setError('');
    setLoading(true);
    try {
      await signInWithGoogle();
      navigate('/dashboard');
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Google sign-in failed.';
      setError(msg.replace('Firebase: ', '').replace(/\(auth.*\)\.?/, '').trim());
    } finally {
      setLoading(false);
    }
  };

  const toggle = () => {
    setIsLogin((v) => !v);
    setError('');
    setEmail('');
    setPassword('');
    setName('');
  };

  return (
    <div className="page-root" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: '100dvh', padding: '20px' }}>
      {/* Environmental glow */}
      <div className="env-glow" />

      {/* Main container */}
      <div style={{ width: '100%', maxWidth: 420, zIndex: 1 }}>

        {/* Logo */}
        <div className="anim-fade-up" style={{ textAlign: 'center', marginBottom: 36 }}>
          <div style={{
            width: 56, height: 56,
            background: 'rgba(255,255,255,0.08)',
            border: '1px solid rgba(255,255,255,0.15)',
            borderRadius: 16,
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            margin: '0 auto 16px',
            animation: 'float 4s ease-in-out infinite',
          }}>
            <span className="material-symbols-outlined material-fill" style={{ fontSize: 28, color: '#ffb77d' }}>
              insights
            </span>
          </div>
          <h1 className="font-headline" style={{ color: '#ffffff', letterSpacing: '-0.02em' }}>CreditDNA</h1>
          <p className="font-body" style={{ color: 'rgba(196,199,200,0.6)', marginTop: 6 }}>
            {isLogin ? 'Log in to your MSME credit intelligence profile.' : 'Start your alternative MSME credit assessment.'}
          </p>
        </div>

        {/* Glass card */}
        <div className="glass-card anim-fade-up delay-150" style={{ padding: 32 }} ref={formRef}>
          <div style={{ marginBottom: 24 }}>
            <h2 className="font-headline-sm" style={{ color: '#ffffff', marginBottom: 4 }}>
              {isLogin ? 'Welcome back' : 'Create account'}
            </h2>
          </div>

          {/* Google Sign-in Button */}
          <button
            id="google-signin-btn"
            type="button"
            onClick={handleGoogleSignIn}
            disabled={loading}
            className="btn-glass glass-card-hover"
            style={{
              width: '100%',
              height: 48,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 12,
              borderRadius: 12,
              border: '1px solid rgba(255,255,255,0.16)',
              background: 'rgba(255,255,255,0.06)',
              cursor: 'pointer',
              marginBottom: 20,
              fontSize: 14,
              fontWeight: 500,
              color: '#ffffff',
            }}
          >
            <svg width="18" height="18" viewBox="0 0 24 24">
              <path
                fill="#4285F4"
                d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
              />
              <path
                fill="#34A853"
                d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
              />
              <path
                fill="#FBBC05"
                d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"
              />
              <path
                fill="#EA4335"
                d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"
              />
            </svg>
            Continue with Google
          </button>

          {/* Divider */}
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: 12,
            marginBottom: 20,
          }}>
            <div style={{ flex: 1, height: 1, background: 'rgba(255,255,255,0.08)' }} />
            <span className="font-label" style={{ color: 'rgba(196,199,200,0.4)', fontSize: 10, textTransform: 'uppercase' }}>
              or continue with email
            </span>
            <div style={{ flex: 1, height: 1, background: 'rgba(255,255,255,0.08)' }} />
          </div>

          <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            {/* Name (Sign up only) */}
            {!isLogin && (
              <div style={{ position: 'relative' }}>
                <span className="material-symbols-outlined" style={{
                  position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)',
                  fontSize: 18, color: 'rgba(196,199,200,0.5)', pointerEvents: 'none',
                }}>person</span>
                <input
                  id="name-input"
                  className="ghost-input"
                  type="text"
                  placeholder="Full name"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                  autoComplete="name"
                />
              </div>
            )}

            {/* Email */}
            <div style={{ position: 'relative' }}>
              <span className="material-symbols-outlined" style={{
                position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)',
                fontSize: 18, color: 'rgba(196,199,200,0.5)', pointerEvents: 'none',
              }}>mail</span>
              <input
                id="email-input"
                className="ghost-input"
                type="email"
                placeholder="Email address"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                autoComplete="email"
              />
            </div>

            {/* Password */}
            <div style={{ position: 'relative' }}>
              <span className="material-symbols-outlined" style={{
                position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)',
                fontSize: 18, color: 'rgba(196,199,200,0.5)', pointerEvents: 'none',
              }}>lock</span>
              <input
                id="password-input"
                className="ghost-input"
                type={showPassword ? 'text' : 'password'}
                placeholder="Password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                autoComplete={isLogin ? 'current-password' : 'new-password'}
                style={{ paddingRight: 44 }}
              />
              <button
                type="button"
                onClick={() => setShowPassword((v) => !v)}
                style={{
                  position: 'absolute', right: 14, top: '50%', transform: 'translateY(-50%)',
                  background: 'none', border: 'none', cursor: 'pointer',
                  color: 'rgba(196,199,200,0.4)', padding: 0,
                  display: 'flex', alignItems: 'center',
                }}
              >
                <span className="material-symbols-outlined" style={{ fontSize: 18 }}>
                  {showPassword ? 'visibility_off' : 'visibility'}
                </span>
              </button>
            </div>

            {/* Remember / Forgot (login only) */}
            {isLogin && (
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', marginTop: -4 }}>
                <button type="button" style={{
                  background: 'none', border: 'none', cursor: 'pointer',
                  color: '#ffb77d', fontFamily: 'Manrope,sans-serif', fontSize: 13, fontWeight: 500,
                }}>Forgot password?</button>
              </div>
            )}

            {/* Error */}
            {error && (
              <div className="anim-slide-down" style={{
                background: 'rgba(255,180,171,0.08)',
                border: '1px solid rgba(255,180,171,0.2)',
                borderRadius: 10, padding: '10px 14px',
                color: '#ffb4ab', fontFamily: 'Manrope,sans-serif', fontSize: 13,
              }}>
                {error}
              </div>
            )}

            {/* Submit */}
            <button
              id={isLogin ? 'login-btn' : 'signup-btn'}
              type="submit"
              className="btn-primary"
              disabled={loading}
              style={{ marginTop: 8, width: '100%', height: 50 }}
            >
              {loading ? (
                <span style={{
                  width: 18, height: 18, border: '2px solid #1a1c1c',
                  borderTopColor: 'transparent', borderRadius: '50%',
                  animation: 'spin 0.7s linear infinite', display: 'inline-block',
                }} />
              ) : (
                <>
                  {isLogin ? 'Log in' : 'Create account'}
                  <span className="material-symbols-outlined" style={{ fontSize: 18 }}>arrow_forward</span>
                </>
              )}
            </button>
          </form>
        </div>

        {/* Toggle */}
        <div className="anim-fade-up delay-300" style={{ textAlign: 'center', marginTop: 24 }}>
          <p className="font-body" style={{ color: 'rgba(196,199,200,0.6)' }}>
            {isLogin ? "Don't have an account? " : 'Already have an account? '}
            <button
              id="toggle-auth-btn"
              onClick={toggle}
              style={{
                background: 'none', border: 'none', cursor: 'pointer',
                color: '#ffffff', fontWeight: 600, fontFamily: 'Manrope,sans-serif', fontSize: 15,
                textDecoration: 'underline', textDecorationColor: 'rgba(255,255,255,0.3)',
              }}
            >
              {isLogin ? 'Sign up' : 'Log in'}
            </button>
          </p>
        </div>

        {/* Footer */}
        <div className="anim-fade-up delay-400" style={{ textAlign: 'center', marginTop: 32 }}>
          <p className="font-label" style={{ color: 'rgba(196,199,200,0.3)', fontSize: 10 }}>
            Secured by CreditDNA Engine · ML-Powered Analysis
          </p>
        </div>
      </div>

      {/* Material Icons */}
      <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=swap" rel="stylesheet" />
    </div>
  );
}
