"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { SiteHeader } from "@/components/SiteHeader";
import { ApiError, apiRequest } from "@/lib/api";
import { useAuth } from "@/lib/auth";

interface RepLog {
  log_id: number;
  points_change: number;
  reason: string;
  answer_id: number | null;
  created_at: string;
}

interface ProfileSummary {
  user_id: number;
  full_name: string;
  email: string;
  role: string;
  department_name: string;
  reputation_points: number;
  earned_today: number;
  daily_cap: number;
  questions_posted: number;
  answers_submitted: number;
  accepted_answers: number;
  verified_answers: number;
  uncounted_votes_cast: number;
  recent_logs: RepLog[];
}

export default function ProfilePage() {
  const { user, loading, locale } = useAuth();
  const isAm = locale === "am";

  const [summary, setSummary] = useState<ProfileSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    apiRequest<ProfileSummary>("/profile/summary/")
      .then(setSummary)
      .catch((err) =>
        setError(err instanceof ApiError ? err.message : "Could not load reputation summary.")
      );
  }, [user]);

  const capPct = summary
    ? Math.min(100, Math.round((summary.earned_today / Math.max(1, summary.daily_cap)) * 100))
    : 0;

  return (
    <>
      <SiteHeader />
      <main className="page-shell">
        <div className="container">
          <div className="wide-card">
            <span className="badge-pill badge-pill-accent">{isAm ? "ዝና" : "REPUTATION"}</span>
            <h1 className="page-title" style={{ marginBlockStart: 12 }}>
              {isAm ? "ዝና እና የአስተዋጽኦ ማጠቃለያ" : "Reputation & Contributions"}
            </h1>

            {loading ? (
              <p className="page-subtitle">{isAm ? "በመጫን ላይ…" : "Loading…"}</p>
            ) : !user ? (
              <div>
                <p className="page-subtitle">
                  {isAm
                    ? "የዝና ነጥብዎን ለማየት እባክዎ ይግቡ።"
                    : "Sign in to view your reputation points and contribution summary."}
                </p>
                <Link href="/login" className="btn btn-primary">
                  {isAm ? "ግባ" : "Sign in"}
                </Link>
              </div>
            ) : error ? (
              <div className="alert alert-error">{error}</div>
            ) : !summary ? (
              <p className="page-subtitle">{isAm ? "በመጫን ላይ…" : "Loading summary…"}</p>
            ) : (
              <>
                <p className="page-subtitle">
                  {summary.full_name} · {summary.department_name} ({summary.role.replace("_", " ")})
                </p>

                <div className="cap-bar-wrap">
                  <div className="meta-row" style={{ justifyContent: "space-between" }}>
                    <strong>
                      {isAm ? "የዛሬው የዝና ገደብ" : "Daily positive reputation cap"}
                    </strong>
                    <span>
                      <strong>{summary.earned_today}</strong> / {summary.daily_cap} pts ({capPct}%)
                    </span>
                  </div>
                  <div className="cap-bar-track" role="progressbar" aria-valuenow={summary.earned_today} aria-valuemin={0} aria-valuemax={summary.daily_cap}>
                    <div className="cap-bar-fill" style={{ inlineSize: `${capPct}%` }} />
                  </div>
                </div>

                <div className="stat-grid">
                  <div className="stat-card">
                    <div className="stat-value">{summary.reputation_points}</div>
                    <div className="stat-label">{isAm ? "ጠቅላላ ዝና" : "Total reputation"}</div>
                  </div>
                  <div className="stat-card">
                    <div className="stat-value">{summary.questions_posted}</div>
                    <div className="stat-label">{isAm ? "ጥያቄዎች" : "Questions posted"}</div>
                  </div>
                  <div className="stat-card">
                    <div className="stat-value">{summary.answers_submitted}</div>
                    <div className="stat-label">{isAm ? "መልሶች" : "Answers submitted"}</div>
                  </div>
                  <div className="stat-card">
                    <div className="stat-value">{summary.accepted_answers}</div>
                    <div className="stat-label">{isAm ? "ተቀባይነት ያላቸው" : "Accepted answers"}</div>
                  </div>
                  <div className="stat-card">
                    <div className="stat-value">{summary.verified_answers}</div>
                    <div className="stat-label">{isAm ? "የተረጋገጡ" : "Staff-verified"}</div>
                  </div>
                </div>

                {summary.uncounted_votes_cast > 0 && (
                  <div className="alert alert-info">
                    {summary.uncounted_votes_cast} vote(s) you cast were saved while your account was under 48 hours old and do not affect ranking or reputation.
                  </div>
                )}

                <h2 className="feature-card-title" style={{ marginBlockStart: "1rem" }}>
                  {isAm ? "የቅርብ ጊዜ የዝና ታሪክ" : "Recent reputation history"}
                </h2>
                <div className="data-table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>{isAm ? "ነጥብ" : "Change"}</th>
                        <th>{isAm ? "ምክንያት" : "Reason"}</th>
                        <th>{isAm ? "ቀን" : "Date"}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {summary.recent_logs.length === 0 ? (
                        <tr>
                          <td colSpan={3} style={{ textAlign: "center", color: "var(--color-muted)" }}>
                            {isAm ? "እስካሁን የዝና እንቅስቃሴ የለም።" : "No reputation events recorded yet."}
                          </td>
                        </tr>
                      ) : (
                        summary.recent_logs.map((log) => (
                          <tr key={log.log_id}>
                            <td>
                              <strong
                                style={{
                                  color:
                                    log.points_change >= 0 ? "var(--color-success)" : "var(--color-error)",
                                }}
                              >
                                {log.points_change >= 0 ? `+${log.points_change}` : log.points_change}
                              </strong>
                            </td>
                            <td>{log.reason}</td>
                            <td>{new Date(log.created_at).toLocaleString()}</td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </>
            )}
          </div>
        </div>
      </main>
    </>
  );
}
