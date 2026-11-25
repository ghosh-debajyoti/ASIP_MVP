import { initializeApp, getApps, getApp, FirebaseApp } from 'firebase/app'
import {
  getAuth,
  Auth,
  GoogleAuthProvider,
  setPersistence,
  browserLocalPersistence,
} from 'firebase/auth'

const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY || '',
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN || '',
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID || '',
  appId: import.meta.env.VITE_FIREBASE_APP_ID || '',
}

export const isFirebaseConfigured = Boolean(
  firebaseConfig.apiKey &&
    firebaseConfig.authDomain &&
    firebaseConfig.projectId &&
    firebaseConfig.appId
)

export const firebaseConfigError = isFirebaseConfigured
  ? null
  : 'Firebase authentication environment variables (VITE_FIREBASE_API_KEY, VITE_FIREBASE_AUTH_DOMAIN, VITE_FIREBASE_PROJECT_ID, VITE_FIREBASE_APP_ID) are not configured.'

let firebaseApp: FirebaseApp | null = null
let firebaseAuth: Auth | null = null
let googleAuthProvider: GoogleAuthProvider | null = null

if (isFirebaseConfigured) {
  firebaseApp = getApps().length > 0 ? getApp() : initializeApp(firebaseConfig)
  firebaseAuth = getAuth(firebaseApp)
  // Explicit native Firebase persistence (no custom localStorage token storage)
  setPersistence(firebaseAuth, browserLocalPersistence).catch(() => {
    // Persistence fallback handled natively by Firebase SDK
  })

  // Plain Firebase Google Sign-In only — never request Google Drive scopes here
  googleAuthProvider = new GoogleAuthProvider()
  googleAuthProvider.setCustomParameters({ prompt: 'select_account' })
}

export { firebaseApp, firebaseAuth as auth, googleAuthProvider }

// Gate ensuring authenticated API calls wait until Firebase finishes restoring initial session
let authReadyResolved = false
let resolveAuthReady: (() => void) | null = null
let authReadyPromise: Promise<void> = isFirebaseConfigured
  ? new Promise<void>(resolve => {
      resolveAuthReady = resolve
    })
  : Promise.resolve()

export function markFirebaseAuthReady(): void {
  if (!authReadyResolved) {
    authReadyResolved = true
    resolveAuthReady?.()
  }
}

export async function waitForFirebaseAuthReady(): Promise<void> {
  if (!isFirebaseConfigured || authReadyResolved) return
  await authReadyPromise
}
