import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import {
  fetchCurrentUser,
  getToken,
  SESSION_ENDED,
  login as apiLogin,
  registerResident as apiRegister,
  logout as apiLogout,
} from '../api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [checkingSession, setCheckingSession] = useState(true);
  useEffect(() => {
    const clearUser = () => setUser(null);
    window.addEventListener(SESSION_ENDED, clearUser);
    return () => window.removeEventListener(SESSION_ENDED, clearUser);
  }, []);

  useEffect(() => {
    let active = true;
    async function restore() {
      if (!getToken()) {
        if (active) setCheckingSession(false);
        return;
      }
      try {
        const me = await fetchCurrentUser();
        if (active) setUser(me);
      } catch {
        if (active) setUser(null);
      } finally {
        if (active) setCheckingSession(false);
      }
    }
    restore();
    return () => {
      active = false;
    };
  }, []);

  const login = useCallback(async (email, password) => {
    const res = await apiLogin(email, password);
    setUser(res.user);
    return res.user;
  }, []);

  const register = useCallback(async (fullName, email, password) => {
    const res = await apiRegister(fullName, email, password);
    setUser(res.user);
    return res.user;
  }, []);

  const logout = useCallback(() => {
    apiLogout();
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ user, checkingSession, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
