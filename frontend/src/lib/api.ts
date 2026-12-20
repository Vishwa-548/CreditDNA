import axios from 'axios';
import { auth } from './firebase';
import type {
  AuthSyncResponse,
  MSMEProfileForm,
  AssessmentResponse,
  KYCStatus,
  DocumentChecklistItem,
  DocumentUploadResult,
  DigitalTwin,
  ScenarioInfo,
  StressTestResult,
  ScenarioId,
  ModelInfo,
  ModelMetrics,
} from './types';

const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  // Without a timeout, a hung backend call (e.g. the backend process can't
  // reach Firestore over the network) leaves the UI spinning forever with no
  // error. Fail loudly instead so the user sees a message, not an infinite spinner.
  timeout: 15000,
});

// Attach Firebase ID token to every request
api.interceptors.request.use(async (config) => {
  const user = auth.currentUser;
  if (user) {
    const token = await user.getIdToken();
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (axios.isAxiosError(error) && error.code === 'ECONNABORTED') {
      error.message =
        'The server took too long to respond. Check that the backend is running and can reach Firestore, then try again.';
    }
    return Promise.reject(error);
  }
);

// ── Auth ──────────────────────────────────────────────────────────────────────

export async function syncUser(
  firebase_uid: string,
  name: string,
  email: string
): Promise<AuthSyncResponse> {
  const { data } = await api.post<AuthSyncResponse>('/api/auth/sync', {
    firebase_uid,
    name,
    email,
  });
  return data;
}

// ── MSME KYC profile ─────────────────────────────────────────────────────────

export async function submitMSMEProfile(profile: MSMEProfileForm): Promise<AssessmentResponse> {
  const payload = { ...profile, gstin: profile.gstin || null };
  const { data } = await api.post<AssessmentResponse>('/api/msme/profile', payload);
  return data;
}

// ── Dashboard / assessment ──────────────────────────────────────────────────

export async function getDashboard(): Promise<AssessmentResponse> {
  const { data } = await api.get<AssessmentResponse>('/api/msme/dashboard');
  return data;
}

export async function getMSME(msmeId: string): Promise<AssessmentResponse> {
  const { data } = await api.get<AssessmentResponse>(`/api/msme/${msmeId}`);
  return data;
}

export async function getExplanation(msmeId: string) {
  const { data } = await api.get(`/api/creditdna/explanation/${msmeId}`);
  return data;
}

// ── KYC: status + documents ─────────────────────────────────────────────────

export async function getKYCStatus(): Promise<KYCStatus> {
  const { data } = await api.get<KYCStatus>('/api/kyc/status');
  return data;
}

export async function getDocumentChecklist(): Promise<DocumentChecklistItem[]> {
  const { data } = await api.get<DocumentChecklistItem[]>('/api/kyc/documents');
  return data;
}

export async function uploadDocument(documentType: string, file: File): Promise<DocumentUploadResult> {
  const form = new FormData();
  form.append('document_type', documentType);
  form.append('file', file);
  // OCR extraction + authenticity assessment run two sequential Gemini calls
  // synchronously in this request — allow much more time than the default.
  const { data } = await api.post<DocumentUploadResult>('/api/kyc/documents/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 120000,
  });
  return data;
}

export async function deleteDocument(docId: string): Promise<void> {
  await api.delete(`/api/kyc/documents/${docId}`);
}

export async function sendEmailOtp(): Promise<{ message: string }> {
  const { data } = await api.post<{ message: string }>('/api/kyc/email-otp/send');
  return data;
}

export async function verifyEmailOtp(code: string): Promise<KYCStatus> {
  const { data } = await api.post<KYCStatus>('/api/kyc/email-otp/verify', { code });
  return data;
}

// ── Digital Twin ─────────────────────────────────────────────────────────────

export async function getDigitalTwin(): Promise<DigitalTwin> {
  const { data } = await api.get<DigitalTwin>('/api/digital-twin');
  return data;
}

// ── Stress Test (internal — not linked from primary nav) ───────────────────

export async function getScenarios(): Promise<ScenarioInfo[]> {
  const { data } = await api.get<ScenarioInfo[]>('/api/stress-test/scenarios');
  return data;
}

export async function runStressTest(scenario: ScenarioId): Promise<StressTestResult> {
  const { data } = await api.post<StressTestResult>('/api/stress-test', { scenario });
  return data;
}

// ── ML model info / metrics (internal — not linked from primary nav) ───────

export async function getModelInfo(): Promise<ModelInfo> {
  const { data } = await api.get<ModelInfo>('/api/ml/model-info');
  return data;
}

export async function getModelMetrics(): Promise<Record<string, ModelMetrics>> {
  const { data } = await api.get<Record<string, ModelMetrics>>('/api/ml/metrics');
  return data;
}

export default api;
