import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { apiClient, setAccessToken } from '../api/client';

const AuthContext = createContext(null);

function sessionFromResponse(response) {
  const data = response.data?.data;
  if (!data?.accessToken || !data?.user) {
    throw new Error('The server returned an invalid sign-in response.');
  }
  return { accessToken: data.accessToken, user: data.user };
}

export function AuthProvider({ children }) {
  const [session, setSession] = useState({ accessToken: null, user: null });
  const [ready, setReady] = useState(false);

  const applySession = useCallback((nextSession) => {
    setAccessToken(nextSession.accessToken);
    setSession(nextSession);
  }, []);

  const clearSession = useCallback(() => {
    setAccessToken(null);
    setSession({ accessToken: null, user: null });
  }, []);

  useEffect(() => {
    let active = true;
    apiClient.post('/api/v1/auth/refresh')
      .then((response) => {
        if (active) applySession(sessionFromResponse(response));
      })
      .catch((error) => {
        if (error.response?.status !== 401 && error.response?.status !== 503) {
          console.error('Unable to restore the account session.', error);
        }
      })
      .finally(() => {
        if (active) setReady(true);
      });
    return () => {
      active = false;
    };
  }, [applySession]);

  const signIn = useCallback(async (credentials) => {
    const response = await apiClient.post('/api/v1/auth/login', credentials);
    const nextSession = sessionFromResponse(response);
    applySession(nextSession);
    return nextSession.user;
  }, [applySession]);

  const register = useCallback(async (details) => {
    const response = await apiClient.post('/api/v1/auth/register', details);
    const nextSession = sessionFromResponse(response);
    applySession(nextSession);
    return nextSession.user;
  }, [applySession]);

  const signOut = useCallback(async () => {
    try {
      await apiClient.post('/api/v1/auth/logout');
    } finally {
      clearSession();
    }
  }, [clearSession]);

  const value = useMemo(() => ({
    user: session.user,
    accessToken: session.accessToken,
    ready,
    signIn,
    register,
    signOut
  }), [session, ready, signIn, register, signOut]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) {
    throw new Error('useAuth must be used within AuthProvider.');
  }
  return value;
}
