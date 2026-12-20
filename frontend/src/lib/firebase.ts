import { initializeApp } from 'firebase/app';
import { getAuth } from 'firebase/auth';

// Web app Firebase config — client API keys are not secret (see Firebase docs);
// access is enforced by Firebase Security Rules, not by hiding this value.
// All app data goes through the backend API (app/firebase.py + Firestore Admin
// SDK server-side), so only the Auth client SDK is needed here.
const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN || "creditdna-75000.firebaseapp.com",
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID || "creditdna-75000",
  appId: import.meta.env.VITE_FIREBASE_APP_ID || "1:139286165906:web:1dbad0277c58eb8e6da94b",
};

const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);

export default app;

