"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { SiteHeader } from "@/components/SiteHeader";
import { ApiError, apiRequest } from "@/lib/api";
import { useAuth } from "@/lib/auth";

interface Department {
  department_id: number;
  department_name: string;
}

interface PrefsPayload {
  preferred_language: "en" | "am";
  telegram_chat_id: string | null;
  telegram_linked_at: string | null;
  telegram_bot_username: string | null;
  alert_answer: boolean;
  alert_accepted_verified: boolean;
  alert_official_notice: boolean;
  department_id: number;
  year_level: "1ST" | "2ND" | "3RD" | "4TH" | "PG" | null;
}

export default function SettingsPage() {
  const { user, loading, locale, setLocale, refreshUser } = useAuth();
  const isAm = locale === "am";

  const [departments, setDepartments] = useState<Department[]>([]);
  const [departmentId, setDepartmentId] = useState("");
  const [yearLevel, setYearLevel] = useState("");
  const [preferredLanguage, setPreferredLanguage] = useState<"en" | "am">("en");
  const [alertAnswer, setAlertAnswer] = useState(true);
  const [alertAccepted, setAlertAccepted] = useState(true);
  const [alertNotice, setAlertNotice] = useState(true);
  const [telegramChatId, setTelegramChatId] = useState<string | null>(null);
  const [telegramBotUsername, setTelegramBotUsername] = useState<string | null>(null);
  const [telegramInput, setTelegramInput] = useState("");
  const [connectUrl, setConnectUrl] = useState<string | null>(null);
  const [waitingTelegram, setWaitingTelegram] = useState(false);
  const pollTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const stopPolling = () => {
    if (pollTimerRef.current) {
      clearInterval(pollTimerRef.current);
      pollTimerRef.current = null;
    }
    setWaitingTelegram(false);
  };

  useEffect(() => () => stopPolling(), []);

  useEffect(() => {
    apiRequest<Department[]>("/departments/").then(setDepartments).catch(() => {});
  }, []);

  useEffect(() => {
    if (!user) return;
    apiRequest<PrefsPayload>("/auth/preferences/")
      .then((p) => {
        setDepartmentId(String(p.department_id));
        setYearLevel(p.year_level ?? "");
        setPreferredLanguage(p.preferred_language);
        setAlertAnswer(p.alert_answer);
        setAlertAccepted(p.alert_accepted_verified);
        setAlertNotice(p.alert_official_notice);
        setTelegramChatId(p.telegram_chat_id);
        setTelegramBotUsername(p.telegram_bot_username ?? null);
      })
      .catch(() => {});
  }, [user]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      await apiRequest("/auth/preferences/", {
        method: "PATCH",
        body: JSON.stringify({
          department_id: Number(departmentId),
          year_level: yearLevel || null,
          preferred_language: preferredLanguage,
          alert_answer: alertAnswer,
          alert_accepted_verified: alertAccepted,
          alert_official_notice: alertNotice,
        }),
      });
      setLocale(preferredLanguage);
      await refreshUser();
      setNotice(isAm ? "ምርጫዎችዎ ተቀምጠዋል።" : "Preferences saved.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save preferences.");
    } finally {
      setBusy(false);
    }
  };

  const handleLinkTelegram = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      const res = await apiRequest<{ message: string; telegram_chat_id: string }>(
        "/auth/preferences/telegram/",
        {
          method: "POST",
          body: JSON.stringify({ telegram_chat_id: telegramInput }),
        }
      );
      setTelegramChatId(res.telegram_chat_id);
      setTelegramInput("");
      setNotice(res.message);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not link Telegram.");
    } finally {
      setBusy(false);
    }
  };

  const handleConnectTelegram = async () => {
    setError(null);
    setNotice(null);
    setBusy(true);
    stopPolling();
    try {
      const res = await apiRequest<{ url: string }>("/auth/preferences/telegram/connect/", {
        method: "POST",
      });
      setConnectUrl(res.url);
      setWaitingTelegram(true);
      window.open(res.url, "_blank", "noopener,noreferrer");

      let attempts = 0;
      pollTimerRef.current = setInterval(async () => {
        attempts += 1;
        if (attempts > 40) {
          stopPolling();
          return;
        }
        try {
          const prefs = await apiRequest<PrefsPayload>("/auth/preferences/");
          if (prefs.telegram_chat_id) {
            setTelegramChatId(prefs.telegram_chat_id);
            setConnectUrl(null);
            stopPolling();
            setNotice(
              isAm
                ? "ቴሌግራም በተሳካ ሁኔታ ተገናኝቷል።"
                : "Telegram connected! You'll now receive alerts when your questions are answered."
            );
          }
        } catch {
          // Ignore transient polling errors
        }
      }, 3000);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not start Telegram connection.");
    } finally {
      setBusy(false);
    }
  };

  const handleUnlinkTelegram = async () => {
    setError(null);
    setNotice(null);
    setBusy(true);
    stopPolling();
    try {
      await apiRequest("/auth/preferences/telegram/", { method: "DELETE" });
      setTelegramChatId(null);
      setConnectUrl(null);
      setNotice(isAm ? "የቴሌግራም መለያ ተለያይቷል።" : "Telegram account unlinked.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not unlink Telegram.");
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
            <span className="badge-pill badge-pill-accent">{isAm ? "ቅንብሮች" : "PREFERENCES"}</span>
            <h1 className="page-title" style={{ marginBlockStart: 12 }}>
              {isAm ? "መለያ እና የማሳወቂያ ምርጫዎች" : "Preferences & Alerts"}
            </h1>

            {loading ? (
              <p className="page-subtitle">{isAm ? "በመጫን ላይ…" : "Loading…"}</p>
            ) : !user ? (
              <div>
                <p className="page-subtitle">
                  {isAm
                    ? "ምርጫዎችዎን ለማስተካከል እባክዎ ይግቡ።"
                    : "Please sign in to manage your preferences."}
                </p>
                <Link href="/login" className="btn btn-primary">
                  {isAm ? "ግባ" : "Sign in"}
                </Link>
              </div>
            ) : (
              <>
                <p className="page-subtitle">
                  {user.full_name} · {user.email} ({user.role.replace("_", " ")})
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

                <form onSubmit={handleSave}>
                  <div className="inline-grid-2">
                    <div className="field-group">
                      <label className="field-label" htmlFor="pref-dept">
                        {isAm ? "ክፍል" : "Department"}
                      </label>
                      <select
                        id="pref-dept"
                        className="select-input"
                        value={departmentId}
                        onChange={(e) => setDepartmentId(e.target.value)}
                      >
                        {departments.map((d) => (
                          <option key={d.department_id} value={d.department_id}>
                            {d.department_name}
                          </option>
                        ))}
                      </select>
                    </div>

                    {user.role === "STUDENT" && (
                      <div className="field-group">
                        <label className="field-label" htmlFor="pref-year">
                          {isAm ? "የዓመት ደረጃ" : "Year level"}
                        </label>
                        <select
                          id="pref-year"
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
                    <label className="field-label" htmlFor="pref-lang">
                      {isAm ? "ተመራጭ ቋንቋ" : "Preferred language"}
                    </label>
                    <select
                      id="pref-lang"
                      className="select-input"
                      value={preferredLanguage}
                      onChange={(e) => setPreferredLanguage(e.target.value as "en" | "am")}
                    >
                      <option value="en">English</option>
                      <option value="am">አማርኛ (Amharic)</option>
                    </select>
                  </div>

                  <fieldset className="fieldset-clean">
                    <legend>{isAm ? "የማሳወቂያ ምርጫዎች" : "Notification alerts"}</legend>
                    <label className="checkbox-row">
                      <input
                        type="checkbox"
                        checked={alertAnswer}
                        onChange={(e) => setAlertAnswer(e.target.checked)}
                      />
                      <span>{isAm ? "ጥያቄዬ መልስ ሲያገኝ" : "When my followed question gets an answer"}</span>
                    </label>
                    <label className="checkbox-row">
                      <input
                        type="checkbox"
                        checked={alertAccepted}
                        onChange={(e) => setAlertAccepted(e.target.checked)}
                      />
                      <span>{isAm ? "መልሴ ሲቀበል ወይም ሲረጋገጥ" : "When my answer is accepted or verified"}</span>
                    </label>
                    <label className="checkbox-row">
                      <input
                        type="checkbox"
                        checked={alertNotice}
                        onChange={(e) => setAlertNotice(e.target.checked)}
                      />
                      <span>{isAm ? "ይፋዊ ማስታወቂያ ሲታተም" : "When official department notices are published"}</span>
                    </label>
                  </fieldset>

                  <button type="submit" className="btn btn-primary" disabled={busy}>
                    {busy ? (isAm ? "በማስቀመጥ ላይ…" : "Saving…") : isAm ? "ምርጫዎችን አስቀምጥ" : "Save preferences"}
                  </button>
                </form>

                <hr className="divider-line" />

                <h2 className="feature-card-title" style={{ marginBlockStart: 0 }}>
                  {isAm ? "የቴሌግራም ማገናኛ" : "Telegram Alerts"}
                </h2>
                {telegramChatId ? (
                  <div>
                    <div className="alert alert-success" role="status">
                      {telegramBotUsername
                        ? isAm
                          ? `ከ @${telegramBotUsername} ጋር ተገናኝቷል።`
                          : `Connected to @${telegramBotUsername}`
                        : isAm
                        ? "ቴሌግራም ተገናኝቷል።"
                        : "Telegram connected"}
                    </div>
                    <button
                      type="button"
                      className="btn btn-secondary"
                      disabled={busy}
                      onClick={handleUnlinkTelegram}
                    >
                      {isAm ? "ቴሌግራም አላቅቅ" : "Unlink Telegram"}
                    </button>
                  </div>
                ) : (
                  <div>
                    <p className="field-hint" style={{ marginBlockStart: 0, marginBlockEnd: 12 }}>
                      {isAm
                        ? "ጥያቄዎ ሲመለስ ወይም ማስታወቂያ ሲወጣ በቴሌግራም ማሳወቂያ ለማግኘት አንድ ጊዜ ያገናኙ።"
                        : "Get notified directly on Telegram when someone answers your question, accepts or verifies your answer, or posts an official notice."}
                    </p>

                    {telegramBotUsername && (
                      <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap", alignItems: "center", marginBlockEnd: 12 }}>
                        <button
                          type="button"
                          className="btn btn-primary"
                          disabled={busy}
                          onClick={handleConnectTelegram}
                        >
                          {isAm ? "ቴሌግራም አገናኝ" : "Connect Telegram"}
                        </button>
                        {waitingTelegram && (
                          <span className="field-hint" role="status">
                            {isAm
                              ? "በቴሌግራም Start እስኪጫኑ በመጠበቅ ላይ…"
                              : "Waiting for you to tap Start in Telegram…"}
                          </span>
                        )}
                      </div>
                    )}

                    {connectUrl && (
                      <p className="field-hint" style={{ marginBlockEnd: 14 }}>
                        <a
                          href={connectUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-link-coral"
                        >
                          {isAm
                            ? "ቴሌግራም ካልተከፈተ እዚህ ይጫኑ →"
                            : "Tap here if Telegram didn't open →"}
                        </a>
                      </p>
                    )}

                    <details style={{ marginBlockStart: 8 }}>
                      <summary className="field-hint" style={{ cursor: "pointer" }}>
                        {isAm ? "ወይም Chat ID በእጅ ያስገቡ" : "Or link with Chat ID manually"}
                      </summary>
                      <form onSubmit={handleLinkTelegram} style={{ marginBlockStart: 12 }}>
                        <div className="field-group">
                          <label className="field-label" htmlFor="tg-chat-id">
                            {isAm ? "የቴሌግራም Chat ID" : "Telegram Chat ID"}
                          </label>
                          <input
                            id="tg-chat-id"
                            type="text"
                            required
                            minLength={4}
                            maxLength={50}
                            className="text-input"
                            placeholder="e.g. 123456789"
                            value={telegramInput}
                            onChange={(e) => setTelegramInput(e.target.value)}
                          />
                        </div>
                        <button type="submit" className="btn btn-secondary" disabled={busy}>
                          {isAm ? "Chat ID አስቀምጥ" : "Save Chat ID"}
                        </button>
                      </form>
                    </details>
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      </main>
    </>
  );
}
