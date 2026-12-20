import { useEffect, useState, type ReactNode } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { getKYCStatus } from '../lib/api';
import type { KYCStep } from '../lib/types';

/**
 * Route guard (Part 4): the dashboard and everything past it is unreachable
 * until the profile step (Business Info -> Financial Info -> Review ->
 * Submit) is done. Document upload and email verification stay reachable
 * but don't gate — `next_step` from the backend is only ever "profile" or
 * "dashboard". Redirects to whichever step is still incomplete.
 */
const STEP_ROUTES: Record<KYCStep, string> = {
  profile: '/kyc/profile',
  documents: '/kyc/documents',
  email_verification: '/kyc/email',
  dashboard: '/dashboard',
};

export function KYCGate({ children }: { children: ReactNode }) {
  const location = useLocation();
  const [status, setStatus] = useState<'loading' | 'ok' | KYCStep>('loading');

  useEffect(() => {
    let cancelled = false;
    setStatus('loading');
    getKYCStatus()
      .then((s) => { if (!cancelled) setStatus(s.next_step === 'dashboard' ? 'ok' : s.next_step); })
      .catch(() => { if (!cancelled) setStatus('ok'); }); // fail open on a transient status-check error — the destination page's own error handling covers a genuinely down backend
    return () => { cancelled = true; };
  }, [location.pathname]);

  if (status === 'loading') {
    return (
      <div style={{ minHeight: '100dvh', display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#0B0C10' }}>
        <div style={{ width: 36, height: 36, border: '2px solid rgba(255,255,255,0.2)', borderTopColor: '#ffffff', borderRadius: '50%', animation: 'spin 0.8s linear infinite' }} />
      </div>
    );
  }

  if (status !== 'ok' && STEP_ROUTES[status] !== location.pathname) {
    return <Navigate to={STEP_ROUTES[status]} replace />;
  }

  return <>{children}</>;
}
