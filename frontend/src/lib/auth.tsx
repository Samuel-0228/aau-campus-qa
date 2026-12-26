"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";

import { apiRequest } from "./api";
import type { Locale } from "./i18n";

export interface AppUser {
  user_id: number;
  full_name: string;
  email: string;
  role: "STUDENT" | "INSTRUCTOR" | "DEPT_ADMIN" | "SYSTEM_ADMIN";
  account_status: "PENDING" | "ACTIVE" | "SUSPENDED" | "REJECTED";
  year_level: "1ST" | "2ND" | "3RD" | "4TH" | "PG" | null;
  is_email_verified: boolean;
  reputation_points: number;
  department_id: number;
  department_code: string;
  department_name: string;
  created_at: string;
}

interface AuthContextValue {
  user: AppUser | null;
  loading: boolean;
  locale: Locale;
  setLocale: (next: Locale) => void;
  toggleLocale: () => void;
  setSession: (user: AppUser) => void;
  refreshUser: () => Promise<void>;
  signOut: () => Promise<void>;
}

const LOCALE_STORAGE_KEY = "campus_qa_locale";

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AppUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [locale, setLocaleState] = useState<Locale>("en");

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem(LOCALE_STORAGE_KEY);
      if (saved === "en" || saved === "am") {
        setLocaleState(saved);
      }
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);

  const setLocale = useCallback((next: Locale) => {
    setLocaleState(next);
    try {
      window.localStorage.setItem(LOCALE_STORAGE_KEY, next);
    } catch {
      // ignore
    }
  }, []);

  const toggleLocale = useCallback(() => {
    setLocale(locale === "en" ? "am" : "en");
  }, [locale, setLocale]);

  const refreshUser = useCallback(async () => {
    try {
      const me = await apiRequest<AppUser>("/auth/me/");
      setUser(me);
    } catch {
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshUser();
  }, [refreshUser]);

  const setSession = useCallback((nextUser: AppUser) => {
    setUser(nextUser);
  }, []);

  const signOut = useCallback(async () => {
    try {
      await apiRequest("/auth/logout/", { method: "POST" });
    } catch {
      // ignore network error on logout
    } finally {
      setUser(null);
    }
  }, []);

  return (
    <AuthContext.Provider
      value={{ user, loading, locale, setLocale, toggleLocale, setSession, refreshUser, signOut }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside <AuthProvider>");
  return ctx;
}
