"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { SiteHeader } from "@/components/SiteHeader";
import { ApiError, apiRequest } from "@/lib/api";
import { type AppUser, useAuth } from "@/lib/auth";

export default function LoginPage() {
  const { locale, setSession } = useAuth();
  const router = useRouter();
  const isAm = locale === "am";

  const [mode, setMode] = useState<"login" | "forgot" | "reset">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  const [otpCode, setOtpCode] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      const res = await apiRequest<{ user: AppUser }>("/auth/login/", {
        method: "POST",
        body: JSON.stringify({ email, password, remember_me: rememberMe }),
      });
      setSession(res.user);
      router.push(res.user.role === "SYSTEM_ADMIN" ? "/admin/users" : "/");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to sign in.");
    } finally {
      setBusy(false);
    }
  };

  const handleForgot = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      const res = await apiRequest<{ message: string }>("/auth/forgot-password/", {
        method: "POST",
        body: JSON.stringify({ email }),
      });
      setNotice(res.message);
      setMode("reset");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not send reset code.");
    } finally {
      setBusy(false);
    }
  };

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      const res = await apiRequest<{ message: string }>("/auth/reset-password/", {
        method: "POST",
        body: JSON.stringify({
          email,
          otp_code: otpCode,
          new_password: newPassword,
          confirm_password: confirmPassword,
        }),
      });
      setNotice(res.message);
      setPassword("");
      setOtpCode("");
      setNewPassword("");
      setConfirmPassword("");
      setMode("login");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Password reset failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <SiteHeader />
      <main className="page-shell">
        <div className="container">
          <div className="form-card">
            <span className="badge-pill badge-pill-accent">FRM-02</span>
            <h1 className="page-title" style={{ marginBlockStart: 12 }}>
              {mode === "login"
                ? isAm
                  ? "ወደ መለያዎ ይግቡ"
                  : "Sign in"
                : mode === "forgot"
                ? isAm
                  ? "የይለፍ ቃል ዳግም ያስጀምሩ"
                  : "Reset your password"
                : isAm
                ? "አዲስ የይለፍ ቃል ያስገቡ"
                : "Enter reset code"}
            </h1>
            <p className="page-subtitle">
              {mode === "login"
                ? isAm
                  ? "የAAU ኢሜይልዎን እና የይለፍ ቃልዎን ይጠቀሙ።"
                  : "Use your verified @aau.edu.et email address."
                : isAm
                ? "ባለ 6 አሃዝ የዳግም ማስጀመሪያ ኮድ ወደ ኢሜይልዎ እንልካለን።"
                : "We'll send a 6-digit reset code to your @aau.edu.et inbox."}
            </p>

            {error && (
              <div className="alert alert-error" role="alert">
                {error}
              </div>
            )}
            {notice && (
              <div className="alert alert-success" role="status">
                {notice}
              </div>
            )}

            {mode === "login" && (
              <form onSubmit={handleLogin}>
                <div className="field-group">
                  <label className="field-label" htmlFor="login-email">
                    {isAm ? "የAAU ኢሜይል" : "AAU Email"}
                  </label>
                  <input
                    id="login-email"
                    name="email"
                    type="email"
                    autoComplete="username"
                    autoCorrect="off"
                    autoCapitalize="none"
                    spellCheck={false}
                    required
                    className="text-input"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                  />
                </div>

                <div className="field-group">
                  <label className="field-label" htmlFor="login-password">
                    {isAm ? "የይለፍ ቃል" : "Password"}
                  </label>
                  <div className="password-row">
                    <input
                      id="login-password"
                      name="password"
                      type={showPassword ? "text" : "password"}
                      autoComplete="current-password"
                      required
                      className="text-input"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                    />
                    <button
                      type="button"
                      className="toggle-password-btn"
                      aria-pressed={showPassword}
                      onClick={() => setShowPassword((v) => !v)}
                    >
                      {showPassword ? (isAm ? "ደብቅ" : "Hide") : isAm ? "አሳይ" : "Show"}
                    </button>
                  </div>
                </div>

                <label className="checkbox-row">
                  <input
                    type="checkbox"
                    checked={rememberMe}
                    onChange={(e) => setRememberMe(e.target.checked)}
                  />
                  <span>{isAm ? "አስታውሰኝ (14 ቀናት)" : "Remember me (14 days)"}</span>
                </label>

                <div className="form-actions">
                  <button type="submit" className="btn btn-primary" disabled={busy}>
                    {busy ? (isAm ? "በመግባት ላይ…" : "Signing in…") : isAm ? "ግባ" : "Sign in"}
                  </button>
                  <button
                    type="button"
                    className="btn btn-link"
                    onClick={() => {
                      setError(null);
                      setNotice(null);
                      setMode("forgot");
                    }}
                  >
                    {isAm ? "የይለፍ ቃል ረሱ?" : "Forgot password?"}
                  </button>
                </div>

                <hr className="divider-line" />
                <p className="field-hint">
                  {isAm ? "መለያ የለዎትም? " : "New here? "}
                  <Link href="/register" className="text-link-coral">
                    {isAm ? "አዲስ መለያ ይፍጠሩ" : "Create an @aau.edu.et account"}
                  </Link>
                </p>
              </form>
            )}

            {mode === "forgot" && (
              <form onSubmit={handleForgot}>
                <div className="field-group">
                  <label className="field-label" htmlFor="forgot-email">
                    {isAm ? "የAAU ኢሜይል" : "AAU Email"}
                  </label>
                  <input
                    id="forgot-email"
                    type="email"
                    required
                    className="text-input"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                  />
                </div>
                <div className="form-actions">
                  <button type="submit" className="btn btn-primary" disabled={busy}>
                    {busy ? (isAm ? "በመላክ ላይ…" : "Sending…") : isAm ? "ኮድ ላክ" : "Send reset code"}
                  </button>
                  <button type="button" className="btn btn-secondary" onClick={() => setMode("login")}>
                    {isAm ? "ተመለስ" : "Back to sign in"}
                  </button>
                </div>
              </form>
            )}

            {mode === "reset" && (
              <form onSubmit={handleReset}>
                <div className="field-group">
                  <label className="field-label" htmlFor="reset-otp">
                    {isAm ? "ባለ 6 አሃዝ ኮድ" : "6-digit reset code"}
                  </label>
                  <input
                    id="reset-otp"
                    type="text"
                    inputMode="numeric"
                    autoComplete="one-time-code"
                    pattern="\d{6}"
                    maxLength={6}
                    required
                    className="text-input otp-input"
                    value={otpCode}
                    onChange={(e) => setOtpCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
                  />
                </div>
                <div className="field-group">
                  <label className="field-label" htmlFor="new-password">
                    {isAm ? "አዲስ የይለፍ ቃል" : "New password"}
                  </label>
                  <input
                    id="new-password"
                    type="password"
                    autoComplete="new-password"
                    minLength={8}
                    required
                    className="text-input"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                  />
                </div>
                <div className="field-group">
                  <label className="field-label" htmlFor="confirm-new-password">
                    {isAm ? "አዲስ የይለፍ ቃል ያረጋግጡ" : "Confirm new password"}
                  </label>
                  <input
                    id="confirm-new-password"
                    type="password"
                    autoComplete="new-password"
                    minLength={8}
                    required
                    className="text-input"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                  />
                </div>
                <div className="form-actions">
                  <button type="submit" className="btn btn-primary" disabled={busy}>
                    {busy ? (isAm ? "በማስቀመጥ ላይ…" : "Updating…") : isAm ? "የይለፍ ቃል ቀይር" : "Update password"}
                  </button>
                  <button type="button" className="btn btn-secondary" onClick={() => setMode("login")}>
                    {isAm ? "ሰርዝ" : "Cancel"}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      </main>
    </>
  );
}
