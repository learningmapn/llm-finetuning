import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';

const AuthContext = createContext(null);
const STORAGE_KEY = 'llmft.token';

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(STORAGE_KEY) || '');

  const setAndPersist = useCallback((t) => {
    setToken(t);
    if (t) localStorage.setItem(STORAGE_KEY, t);
    else localStorage.removeItem(STORAGE_KEY);
  }, []);

  useEffect(() => {
    if (!token) return;
    // Probe token bằng /system/info
    fetch(`${import.meta.env.VITE_API_BASE_URL || '/api/v1'}/system/info`, {
      headers: { Authorization: `Bearer ${token}` },
    }).catch(() => {});
  }, [token]);

  const value = useMemo(
    () => ({ token, setToken: setAndPersist, isAuthed: !!token }),
    [token, setAndPersist]
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be inside AuthProvider');
  return ctx;
}
