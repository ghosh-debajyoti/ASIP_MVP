import React, { createContext, useContext, useState, useEffect, useCallback, useRef } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import {
  User as FirebaseUser,
  onAuthStateChanged,
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  signInWithPopup,
  sendPasswordResetEmail,
  sendEmailVerification,
  updateProfile as updateFirebaseProfile,
  signOut,
} from 'firebase/auth'
import {
  auth,
  googleAuthProvider,
  isFirebaseConfigured,
  firebaseConfigError,
  markFirebaseAuthReady,
} from '../lib/firebase'
import { User, UserPermissions } from '../types/user'
import { authService } from '../services/auth.service'

const EMPTY_PERMISSIONS: UserPermissions = {
  canEditMetadata: false,
  canReviewTags: false,
  canVerifyRights: false,
  canApproveExternalUse: false,
  canAddFacts: false,
  canApproveFacts: false,
  canSyncDrive: false,
  canManageSettings: false,
  canManageUsers: false,
}

function mapFirebaseError(err: any): string {
  const code = err?.code || ''
  switch (code) {
    case 'auth/invalid-credential':
    case 'auth/wrong-password':
    case 'auth/user-not-found':
      return 'Invalid email address or password.'
    case 'auth/email-already-in-use':
      return 'An account with this email address already exists.'
    case 'auth/weak-password':
      return 'Password is too weak. Please choose at least 6 characters.'
    case 'auth/invalid-email':
      return 'Please enter a valid email address.'
    case 'auth/too-many-requests':
      return 'Too many attempts. Please wait a moment before trying again.'
    case 'auth/popup-closed-by-user':
      return 'Google Sign-In popup was closed before completion.'
    case 'auth/popup-blocked':
      return 'Browser blocked the sign-in popup. Allow popups for this site and try again.'
    case 'auth/network-request-failed':
      return 'Network error while contacting Firebase Authentication.'
    default:
      return err?.message || 'Authentication error occurred.'
  }
}

interface AuthContextType {
  firebaseUser: FirebaseUser | null
  user: User | null
  permissions: UserPermissions
  isAuthenticated: boolean
  isEmailVerified: boolean
  isAuthLoading: boolean
  authError: string | null
  syncError: string | null
  loginWithEmail: (email: string, password: string) => Promise<void>
  registerWithEmail: (fullName: string, email: string, password: string) => Promise<void>
  loginWithGoogle: () => Promise<void>
  sendPasswordReset: (email: string) => Promise<void>
  resendVerificationEmail: () => Promise<void>
  refreshVerificationAndSync: () => Promise<boolean>
  logout: () => Promise<void>
  setAuthenticatedUser: (user: User, permissions?: UserPermissions) => void
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const queryClient = useQueryClient()

  const [firebaseUser, setFirebaseUser] = useState<FirebaseUser | null>(null)
  const [user, setUser] = useState<User | null>(null)
  const [permissions, setPermissions] = useState<UserPermissions>(EMPTY_PERMISSIONS)
  const [isAuthLoading, setIsAuthLoading] = useState<boolean>(isFirebaseConfigured)
  const [authError, setAuthError] = useState<string | null>(firebaseConfigError)
  const [syncError, setSyncError] = useState<string | null>(null)
  const inFlightSyncRef = useRef<{ uid: string; promise: Promise<boolean> } | null>(null)

  const syncWithBackend = useCallback(async (fbUser: FirebaseUser): Promise<boolean> => {
    if (!fbUser.emailVerified) {
      setUser(null)
      setPermissions(EMPTY_PERMISSIONS)
      setSyncError(null)
      return false
    }

    if (inFlightSyncRef.current && inFlightSyncRef.current.uid === fbUser.uid) {
      return inFlightSyncRef.current.promise
    }

    const runSync = (async () => {
      try {
        const freshIdToken = await fbUser.getIdToken()
        const session = await authService.syncFirebaseSession(freshIdToken)
        setUser(session.user)
        setPermissions(session.permissions || EMPTY_PERMISSIONS)
        setSyncError(null)
        setAuthError(null)
        return true
      } catch (err: any) {
        setUser(null)
        setPermissions(EMPTY_PERMISSIONS)
        setSyncError(err?.message || 'Unable to synchronize account with CWS SMART ARCHIVE backend.')
        return false
      } finally {
        if (inFlightSyncRef.current?.uid === fbUser.uid) {
          inFlightSyncRef.current = null
        }
      }
    })()

    inFlightSyncRef.current = { uid: fbUser.uid, promise: runSync }
    return runSync
  }, [])

  useEffect(() => {
    if (!isFirebaseConfigured || !auth) {
      markFirebaseAuthReady()
      setIsAuthLoading(false)
      return
    }

    const unsubscribe = onAuthStateChanged(auth, async nextFirebaseUser => {
      markFirebaseAuthReady()
      setFirebaseUser(nextFirebaseUser)

      if (!nextFirebaseUser) {
        setUser(null)
        setPermissions(EMPTY_PERMISSIONS)
        setSyncError(null)
        setIsAuthLoading(false)
        queryClient.clear()
        return
      }

      setIsAuthLoading(true)
      await syncWithBackend(nextFirebaseUser)
      setIsAuthLoading(false)
    })

    return () => unsubscribe()
  }, [syncWithBackend, queryClient])

  useEffect(() => {
    const handleUnauthorized = () => {
      setSyncError('Your session expired or was revoked. Please sign in again.')
    }
    window.addEventListener('cws:unauthorized', handleUnauthorized)
    return () => window.removeEventListener('cws:unauthorized', handleUnauthorized)
  }, [])

  const loginWithEmail = async (email: string, password: string) => {
    if (!auth) throw new Error(firebaseConfigError || 'Firebase is not configured.')
    setAuthError(null)
    setSyncError(null)
    setIsAuthLoading(true)
    try {
      const cred = await signInWithEmailAndPassword(auth, email.trim(), password)
      setFirebaseUser(cred.user)
      if (cred.user.emailVerified) {
        await syncWithBackend(cred.user)
      }
    } catch (err: any) {
      const msg = mapFirebaseError(err)
      setAuthError(msg)
      throw new Error(msg)
    } finally {
      setIsAuthLoading(false)
    }
  }

  const registerWithEmail = async (fullName: string, email: string, password: string) => {
    if (!auth) throw new Error(firebaseConfigError || 'Firebase is not configured.')
    setAuthError(null)
    setSyncError(null)
    try {
      const cred = await createUserWithEmailAndPassword(auth, email.trim(), password)
      if (fullName.trim()) {
        await updateFirebaseProfile(cred.user, { displayName: fullName.trim() })
      }
      await sendEmailVerification(cred.user)
    } catch (err: any) {
      const msg = mapFirebaseError(err)
      setAuthError(msg)
      throw new Error(msg)
    }
  }

  const loginWithGoogle = async () => {
    if (!auth || !googleAuthProvider) {
      throw new Error(firebaseConfigError || 'Firebase Google Sign-In is not configured.')
    }
    setAuthError(null)
    setSyncError(null)
    setIsAuthLoading(true)
    try {
      const cred = await signInWithPopup(auth, googleAuthProvider)
      setFirebaseUser(cred.user)
      if (cred.user.emailVerified) {
        await syncWithBackend(cred.user)
      }
    } catch (err: any) {
      const msg = mapFirebaseError(err)
      setAuthError(msg)
      throw new Error(msg)
    } finally {
      setIsAuthLoading(false)
    }
  }

  const sendPasswordReset = async (email: string) => {
    if (!auth) throw new Error(firebaseConfigError || 'Firebase is not configured.')
    setAuthError(null)
    try {
      await sendPasswordResetEmail(auth, email.trim())
    } catch (err: any) {
      const msg = mapFirebaseError(err)
      setAuthError(msg)
      throw new Error(msg)
    }
  }

  const resendVerificationEmail = async () => {
    if (!auth?.currentUser) {
      throw new Error('No signed-in user found.')
    }
    try {
      await sendEmailVerification(auth.currentUser)
    } catch (err: any) {
      throw new Error(mapFirebaseError(err))
    }
  }

  const refreshVerificationAndSync = async (): Promise<boolean> => {
    if (!auth?.currentUser) return false
    setIsAuthLoading(true)
    try {
      await auth.currentUser.reload()
      const refreshedUser = auth.currentUser
      setFirebaseUser(refreshedUser)
      if (refreshedUser && refreshedUser.emailVerified) {
        await refreshedUser.getIdToken(true)
        await syncWithBackend(refreshedUser)
        queryClient.invalidateQueries()
        return true
      }
      return false
    } catch (err: any) {
      setSyncError(mapFirebaseError(err))
      return false
    } finally {
      setIsAuthLoading(false)
    }
  }

  const logout = async () => {
    // Clear any legacy localStorage items cleanly too
    localStorage.removeItem('cws_access_token')
    localStorage.removeItem('cws_auth_token')
    if (auth) {
      await signOut(auth)
    }
    setFirebaseUser(null)
    setUser(null)
    setPermissions(EMPTY_PERMISSIONS)
    setAuthError(null)
    setSyncError(null)
    queryClient.clear()
  }

  const setAuthenticatedUser = (updatedUser: User, updatedPerms?: UserPermissions) => {
    setUser(updatedUser)
    if (updatedPerms) {
      setPermissions(updatedPerms)
    }
  }

  return (
    <AuthContext.Provider
      value={{
        firebaseUser,
        user,
        permissions,
        isAuthenticated: Boolean(firebaseUser && firebaseUser.emailVerified && user),
        isEmailVerified: Boolean(firebaseUser?.emailVerified),
        isAuthLoading,
        authError,
        syncError,
        loginWithEmail,
        registerWithEmail,
        loginWithGoogle,
        sendPasswordReset,
        resendVerificationEmail,
        refreshVerificationAndSync,
        logout,
        setAuthenticatedUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}
