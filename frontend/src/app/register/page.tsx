"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { SiteHeader } from "@/components/SiteHeader";
import { ApiError, apiRequest } from "@/lib/api";
import { useAuth } from "@/lib/auth";

interface Department {
  department_id: number;
  department_code: string;
  department_name: string;
}

export default function RegisterPage() {
  const { locale } = useAuth();
  const isAm = locale === "am";

  const [step, setStep] = useState<"register" | "otp" | "done">("register");
  const [departments, setDepartments] = useState<Department[]>([]);

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<"STUDENT" | "INSTRUCTOR" | "DEPT_ADMIN">("STUDENT");
  const [departmentId, setDepartmentId] = useState("");
  const [yearLevel, setYearLevel] = useState("2ND");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  const [otpCode, setOtpCode] = useState("");
  const [requiresApproval, setRequiresApproval] = useState(false);

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<Department[]>("/departments/")
      .then((list) => {
        setDepartments(list);
        if (list.length > 0) setDepartmentId(String(list[0].department_id));
      })
      .catch(() => setDepartments([]));
  }, []);

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    const cleanEmail = email.trim().toLowerCase();
    if (!/^[a-z0-9._%+\-]+@aau\.edu\.et$/.test(cleanEmail)) {
      setError(
        isAm
          ? "እባክዎ ዩኒቨርሲቲው የሰጠዎትን ትክክለኛ @aau.edu.et ኢሜይል ያስገቡ።"
          : "Please enter a valid university email address ending in @aau.edu.et."
      );
      return;
    }
    setEmail(cleanEmail);
    setBusy(true);
    try {
      const res = await apiRequest<{ message: string; requires_admin_approval: boolean }>(
        "/auth/register/",
        {
          method: "POST",
          body: JSON.stringify({
            full_name: fullName.trim(),
            email: cleanEmail,
            role,
            department_id: Number(departmentId),
            year_level: role === "STUDENT" ? yearLevel : null,
            password,
            confirm_password: confirmPassword,
          }),
        }
      );
      setRequiresApproval(res.requires_admin_approval);
      setNotice(res.message);
      setStep("otp");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not complete registration.");
    } finally {
      setBusy(false);
    }
  };

  const handleVerifyOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      const res = await apiRequest<{ message: string }>("/auth/verify-otp/", {
        method: "POST",
        body: JSON.stringify({ email, otp_code: otpCode }),
      });
      setNotice(res.message);
      setStep("done");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Verification failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleResend = async () => {
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      const res = await apiRequest<{ message: string }>("/auth/resend-otp/", {
        method: "POST",
        body: JSON.stringify({ email, purpose: "REGISTRATION" }),
      });
      setNotice(res.message);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not resend code.");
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
            <h1 className="page-title">
              {step === "register"
                ? isAm
                  ? "በ@aau.edu.et ኢሜይልዎ ይመዝገቡ"
                  : "Register with your AAU email"
                : step === "otp"
                ? isAm
                  ? "ኢሜይልዎን ያረጋግጡ"
                  : "Verify your email"
                : isAm
                ? "ማረጋገጫ ተጠናቅቋል"
                : "Email verified"}
            </h1>
            <p className="page-subtitle">
              {step === "register"
                ? isAm
                  ? "አዲስ አበባ ዩኒቨርሲቲ የሰጠዎትን @aau.edu.et ኢሜይል ያስገቡ። ባለ 6 አሃዝ የማረጋገጫ ኮድ ወደዚያ ኢሜይል ብቻ ይላካል።"
                  : "Use the official @aau.edu.et email already issued to you by Addis Ababa University. We'll send a 6-digit verification code only to that inbox."
                : step === "otp"
                ? isAm
                  ? `ወደ ${email} የተላከውን ባለ 6 አሃዝ ኮድ ያስገቡ (በ10 ደቂቃ ውስጥ ያበቃል)።`
                  : `Enter the 6-digit code sent to ${email} (expires in 10 minutes).`
                : isAm
                ? "መለያዎ ተረጋግጧል።"
                : "Your @aau.edu.et address has been confirmed."}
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

            {step === "register" && (
              <form onSubmit={handleRegister} noValidate={false}>
                <div className="field-group">
                  <label className="field-label" htmlFor="full_name">
                    {isAm ? "ሙሉ ስም *" : "Full name *"}
                  </label>
                  <input
                    id="full_name"
                    name="full_name"
                    type="text"
                    autoComplete="name"
                    required
                    minLength={3}
                    maxLength={100}
                    className="text-input"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                  />
                </div>

                <div className="field-group">
                  <label className="field-label" htmlFor="email">
                    {isAm ? "የAAU ኢሜይል *" : "AAU Email *"}
                  </label>
                  <input
                    id="email"
                    name="email"
                    type="email"
                    autoComplete="email"
                    autoCorrect="off"
                    autoCapitalize="none"
                    spellCheck={false}
                    required
                    placeholder="name@aau.edu.et"
                    className="text-input"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    aria-describedby="email-hint"
                  />
                  <span id="email-hint" className="field-hint">
                    {isAm
                      ? "ዩኒቨርሲቲው የሰጠዎት @aau.edu.et ኢሜይል ብቻ ይፈቀዳል።"
                      : "Only your existing @aau.edu.et university email is accepted. OTP codes are sent exclusively there."}
                  </span>
                </div>

                <fieldset className="fieldset-clean">
                  <legend>{isAm ? "ሚና ይምረጡ *" : "Account role *"}</legend>
                  <label className="radio-row">
                    <input
                      type="radio"
                      name="role"
                      value="STUDENT"
                      checked={role === "STUDENT"}
                      onChange={() => setRole("STUDENT")}
                    />
                    <span>{isAm ? "ተማሪ (Student)" : "Student"}</span>
                  </label>
                  <label className="radio-row">
                    <input
                      type="radio"
                      name="role"
                      value="INSTRUCTOR"
                      checked={role === "INSTRUCTOR"}
                      onChange={() => setRole("INSTRUCTOR")}
                    />
                    <span>
                      {isAm
                        ? "መምህር (የአስተዳዳሪ ማጽደቂያ ያስፈልጋል)"
                        : "Instructor (requires admin approval)"}
                    </span>
                  </label>
                  <label className="radio-row">
                    <input
                      type="radio"
                      name="role"
                      value="DEPT_ADMIN"
                      checked={role === "DEPT_ADMIN"}
                      onChange={() => setRole("DEPT_ADMIN")}
                    />
                    <span>
                      {isAm
                        ? "የክፍል አስተዳዳሪ (የአስተዳዳሪ ማጽደቂያ ያስፈልጋል)"
                        : "Department Admin (requires admin approval)"}
                    </span>
                  </label>
                </fieldset>

                <div className="inline-grid-2">
                  <div className="field-group">
                    <label className="field-label" htmlFor="department_id">
                      {isAm ? "ክፍል *" : "Department *"}
                    </label>
                    <select
                      id="department_id"
                      name="department_id"
                      required
                      className="select-input"
                      value={departmentId}
                      onChange={(e) => setDepartmentId(e.target.value)}
                    >
                      {departments.length === 0 ? (
                        <option value="1">School of Information Science</option>
                      ) : (
                        departments.map((d) => (
                          <option key={d.department_id} value={d.department_id}>
                            {d.department_name}
                          </option>
                        ))
                      )}
                    </select>
                  </div>

                  {role === "STUDENT" && (
                    <div className="field-group">
                      <label className="field-label" htmlFor="year_level">
                        {isAm ? "የዓመት ደረጃ *" : "Year level *"}
                      </label>
                      <select
                        id="year_level"
                        name="year_level"
                        required
                        className="select-input"
                        value={yearLevel}
                        onChange={(e) => setYearLevel(e.target.value)}
                      >
                        <option value="1ST">1st Year</option>
                        <option value="2ND">2nd Year</option>
                        <option value="3RD">3rd Year</option>
                        <option value="4TH">4th Year</option>
                        <option value="PG">Postgraduate</option>
                      </select>
                    </div>
                  )}
                </div>

                <div className="field-group">
                  <label className="field-label" htmlFor="password">
                    {isAm ? "የይለፍ ቃል *" : "Password *"}
                  </label>
                  <div className="password-row">
                    <input
                      id="password"
                      name="password"
                      type={showPassword ? "text" : "password"}
                      autoComplete="new-password"
                      required
                      minLength={8}
                      className="text-input"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      aria-describedby="pw-hint"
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
                  <span id="pw-hint" className="field-hint">
                    {isAm
                      ? "ቢያንስ 8 ፊደላት፣ 1 ትልቅ ፊደል እና 1 ቁጥር።"
                      : "Min 8 characters, at least 1 uppercase letter and 1 number."}
                  </span>
                </div>

                <div className="field-group">
                  <label className="field-label" htmlFor="confirm_password">
                    {isAm ? "የይለፍ ቃል ያረጋግጡ *" : "Confirm password *"}
                  </label>
                  <input
                    id="confirm_password"
                    name="confirm_password"
                    type={showPassword ? "text" : "password"}
                    autoComplete="new-password"
                    required
                    minLength={8}
                    className="text-input"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                  />
                </div>

                <div className="form-actions">
                  <button type="submit" className="btn btn-primary" disabled={busy}>
                    {busy
                      ? isAm
                        ? "በመላክ ላይ…"
                        : "Sending code…"
                      : isAm
                      ? "የማረጋገጫ ኮድ ላክ"
                      : "Send verification code"}
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => {
                      setError(null);
                      setNotice(null);
                      setStep("otp");
                    }}
                  >
                    {isAm ? "ኮድ አለኝ / አረጋግጥ" : "Already have a code?"}
                  </button>
                  <Link href="/login" className="text-link-coral">
                    {isAm ? "ቀድሞውኑ መለያ አለዎት? ይግቡ" : "Already verified? Sign in"}
                  </Link>
                </div>
              </form>
            )}

            {step === "otp" && (
              <form onSubmit={handleVerifyOtp}>
                <div className="alert alert-info">
                  {isAm
                    ? "ባለ 6 አሃዝ የማረጋገጫ ኮዱን ለማግኘት የ@aau.edu.et ኢሜይልዎን (እና Spam/Junk ማህደሩን) ይፈትሹ።"
                    : "Check your @aau.edu.et inbox (and Spam/Junk folder) for the 6-digit verification code. Codes expire after 10 minutes."}
                </div>

                {!email.trim() && (
                  <div className="field-group">
                    <label className="field-label" htmlFor="otp_email">
                      {isAm ? "የAAU ኢሜይል *" : "AAU Email *"}
                    </label>
                    <input
                      id="otp_email"
                      type="email"
                      required
                      placeholder="name@aau.edu.et"
                      className="text-input"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                    />
                  </div>
                )}

                <div className="field-group">
                  <label className="field-label" htmlFor="otp_code">
                    {isAm ? "ባለ 6 አሃዝ የማረጋገጫ ኮድ *" : "6-digit verification code *"}
                  </label>
                  <input
                    id="otp_code"
                    name="otp_code"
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

                <div className="form-actions">
                  <button type="submit" className="btn btn-primary" disabled={busy}>
                    {busy ? (isAm ? "በማረጋገጥ ላይ…" : "Verifying…") : isAm ? "ኮድ አረጋግጥ" : "Verify code"}
                  </button>
                  <button type="button" className="btn btn-secondary" disabled={busy} onClick={handleResend}>
                    {isAm ? "ኮድ እንደገና ላክ" : "Resend code"}
                  </button>
                </div>
              </form>
            )}

            {step === "done" && (
              <div>
                {requiresApproval && (
                  <div className="alert alert-info">
                    {isAm
                      ? "የሰራተኛ መለያዎች በስርዓት አስተዳዳሪ እስኪጸድቁ ድረስ በመጠባበቅ ላይ ይቆያሉ።"
                      : "Staff accounts stay pending until a System Administrator approves them."}
                  </div>
                )}
                <div className="form-actions">
                  <Link href="/login" className="btn btn-primary">
                    {isAm ? "ወደ መግቢያ ገጽ ሂድ" : "Go to sign in"}
                  </Link>
                </div>
              </div>
            )}
          </div>
        </div>
      </main>
    </>
  );
}
