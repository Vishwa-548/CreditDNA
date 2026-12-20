import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { ProtectedRoute } from './components/ProtectedRoute';
import { KYCGate } from './components/KYCGate';
import LoginPage from './pages/LoginPage';
import MSMEProfilePage from './pages/MSMEProfilePage';
import DocumentUploadPage from './pages/DocumentUploadPage';
import EmailVerificationPage from './pages/EmailVerificationPage';
import DashboardPage from './pages/DashboardPage';
import DigitalTwinPage from './pages/DigitalTwinPage';
import AssessmentPage from './pages/AssessmentPage';
import StressTestPage from './pages/StressTestPage';
import ModelInfoPage from './pages/ModelInfoPage';

function RootRedirect() {
  const { user, loading } = useAuth();
  if (loading) return null;
  if (!user) return <Navigate to="/login" replace />;
  // KYCGate (mounted inside /dashboard) resolves the real next step —
  // profile, documents, email verification, or the dashboard itself.
  return <Navigate to="/dashboard" replace />;
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<RootRedirect />} />
      <Route path="/login" element={<LoginPage />} />

      {/* KYC steps: authenticated, but not gated behind KYC completion
          (that would be a paradox — you can't require step 2 done to reach step 1). */}
      <Route path="/kyc/profile" element={<ProtectedRoute><MSMEProfilePage /></ProtectedRoute>} />
      <Route path="/kyc/documents" element={<ProtectedRoute><DocumentUploadPage /></ProtectedRoute>} />
      <Route path="/kyc/email" element={<ProtectedRoute><EmailVerificationPage /></ProtectedRoute>} />

      {/* Main app: unreachable until KYC is fully complete (Part 4). */}
      <Route path="/dashboard" element={<ProtectedRoute><KYCGate><DashboardPage /></KYCGate></ProtectedRoute>} />
      <Route path="/digital-twin" element={<ProtectedRoute><KYCGate><DigitalTwinPage /></KYCGate></ProtectedRoute>} />
      <Route path="/assessment" element={<ProtectedRoute><KYCGate><AssessmentPage /></KYCGate></ProtectedRoute>} />

      {/* Internal/dev only — not linked from the primary nav (Part 10/11). */}
      <Route path="/stress-test" element={<ProtectedRoute><KYCGate><StressTestPage /></KYCGate></ProtectedRoute>} />
      <Route path="/model-info" element={<ProtectedRoute><KYCGate><ModelInfoPage /></KYCGate></ProtectedRoute>} />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}
