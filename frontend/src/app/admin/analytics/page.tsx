"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { SiteHeader } from "@/components/SiteHeader";
import { ApiError, apiRequest, downloadAuthenticatedFile } from "@/lib/api";
import { useAuth } from "@/lib/auth";

interface AnalyticsPayload {
  scope: string;
  generated_at: string;
  timezone: string;
  date_from: string | null;
  date_to: string | null;
  overview: {
    total_questions: number;
    open_questions: number;
    closed_questions: number;
    hidden_questions: number;
    total_answers: number;
    unanswered_questions: number;
    accepted_questions: number;
    accepted_rate_pct: number;
    verified_answers: number;
    needs_review_answers: number;
    expired_answers: number;
    revoked_answers: number;
    active_users: number;
    pending_users: number;
    users_by_role: Record<string, number>;
    active_notices: number;
    pending_flags: number;
  };
  top_tags: { tag_name: string; question_count: number }[];
  unanswered_tags?: { tag_name: string; unanswered_count: number }[];
  top_courses: {
    course_code: string;
    course_name: string;
    department_code: string;
    question_count: number;
  }[];
  departments: {
    department_code: string;
    department_name: string;
    question_count: number;
    active_users: number;
  }[];
  activity_trend: { date: string; questions: number; answers: number }[];
  system_health: {
    database_status: string;
    pg_version: string;
    database_size: string;
    table_count: number;
    extensions: string[];
    search_mode: string;
    semantic_enabled: boolean;
    search_latency_probe_ms?: number;
    embedded_questions: number;
    total_questions_global: number;
    embedding_coverage_pct: number;
    telegram_configured: boolean;
    telegram_deliveries: Record<string, number>;
    audit_log_total: number;
  };
  recent_audit: {
    audit_id: number;
    action: string;
    target_table: string;
    target_id: number;
    result: string;
    actor_name: string;
    created_at: string;
  }[];
}

export default function AdminAnalyticsPage() {
  const { user, loading, locale } = useAuth();
  const isAm = locale === "am";
  const isAdmin = Boolean(user && (user.role === "DEPT_ADMIN" || user.role === "SYSTEM_ADMIN"));

  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [data, setData] = useState<AnalyticsPayload | null>(null);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAnalytics = useCallback(async () => {
    if (!isAdmin) {
      setFetching(false);
      return;
    }
    setFetching(true);
    setError(null);
    try {
      const qs = new URLSearchParams();
      if (dateFrom) qs.set("date_from", dateFrom);
      if (dateTo) qs.set("date_to", dateTo);
      const query = qs.toString() ? `?${qs.toString()}` : "";
      const res = await apiRequest<AnalyticsPayload>(`/admin/analytics/${query}`);
      setData(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load analytics.");
    } finally {
      setFetching(false);
    }
  }, [isAdmin, dateFrom, dateTo]);

  useEffect(() => {
    void loadAnalytics();
  }, [loadAnalytics]);

  const handleExport = async () => {
    setError(null);
    try {
      const qs = new URLSearchParams();
      if (dateFrom) qs.set("date_from", dateFrom);
      if (dateTo) qs.set("date_to", dateTo);
      const query = qs.toString() ? `?${qs.toString()}` : "";
      await downloadAuthenticatedFile(`/admin/analytics/export/${query}`, "campus-qa-analytics.csv");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not export analytics CSV.");
    }
  };

  const maxCourse = Math.max(1, ...(data?.top_courses.map((c) => c.question_count) ?? [1]));
  const maxTag = Math.max(1, ...(data?.top_tags.map((t) => t.question_count) ?? [1]));
  const maxTrend = Math.max(
    1,
    ...(data?.activity_trend.map((d) => Math.max(d.questions, d.answers)) ?? [1])
  );

  return (
    <>
      <SiteHeader />
      <main className="page-shell">
        <div className="container">
          <div className="wide-card" style={{ inlineSize: "min(100%, 1080px)" }}>
            <div className="meta-row" style={{ justifyContent: "space-between", marginBlockEnd: 12 }}>
              <span className="badge-pill">{isAm ? "ትንታኔና ጤና" : "ANALYTICS & HEALTH"}</span>
              <div className="table-actions">
                <Link href="/admin/import" className="btn btn-secondary btn-sm">
                  {isAm ? "FAQ አስገባ" : "Bulk Import"}
                </Link>
                <Link href="/admin/moderation" className="btn btn-secondary btn-sm">
                  {isAm ? "ቁጥጥር" : "Moderation"}
                </Link>
                {isAdmin && (
                  <button type="button" className="btn btn-primary btn-sm" onClick={handleExport}>
                    {isAm ? "CSV አውርድ" : "Export CSV"}
                  </button>
                )}
              </div>
            </div>

            <h1 className="page-title">
              {isAm ? "የስርዓት ትንታኔ እና ጤንነት" : "Platform Analytics & System Health"}
            </h1>
            <p className="page-subtitle">
              {isAm
                ? "የጥያቄና መልስ እንቅስቃሴ፣ የማረጋገጫ ሽፋን፣ የዳታቤዝ ሁኔታ እና የኦዲት መዝገብ።"
                : "Monitor Q&A activity, verification coverage, database readiness, search mode, and audit logs."}
            </p>

            {loading ? (
              <div className="alert alert-info">{isAm ? "በመጫን ላይ…" : "Loading…"}</div>
            ) : !isAdmin ? (
              <div className="alert alert-error">
                Access restricted to Department Admins and System Admins.
              </div>
            ) : (
              <>
                <div className="meta-row" style={{ gap: 10, marginBlockEnd: "1.25rem", alignItems: "flex-end" }}>
                  <div className="field-group" style={{ marginBlockEnd: 0 }}>
                    <label className="field-label" htmlFor="an-from">
                      {isAm ? "ከቀን" : "From"}
                    </label>
                    <input
                      id="an-from"
                      type="date"
                      className="text-input"
                      value={dateFrom}
                      onChange={(e) => setDateFrom(e.target.value)}
                    />
                  </div>
                  <div className="field-group" style={{ marginBlockEnd: 0 }}>
                    <label className="field-label" htmlFor="an-to">
                      {isAm ? "እስከ ቀን" : "To"}
                    </label>
                    <input
                      id="an-to"
                      type="date"
                      className="text-input"
                      value={dateTo}
                      onChange={(e) => setDateTo(e.target.value)}
                    />
                  </div>
                  <button type="button" className="btn btn-secondary" onClick={loadAnalytics}>
                    {isAm ? "አድስ" : "Refresh"}
                  </button>
                  {(dateFrom || dateTo) && (
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => {
                        setDateFrom("");
                        setDateTo("");
                      }}
                    >
                      {isAm ? "አጽዳ" : "Clear dates"}
                    </button>
                  )}
                  {data && (
                    <span className="field-hint" style={{ marginInlineStart: "auto" }}>
                      Scope: {data.scope} · {data.timezone}
                    </span>
                  )}
                </div>

                {error && (
                  <div className="alert alert-error" role="alert">
                    {error}
                  </div>
                )}

                {fetching || !data ? (
                  <div className="alert alert-info">{isAm ? "በመጫን ላይ…" : "Loading analytics…"}</div>
                ) : (
                  <>
                    <div className="stat-grid">
                      <div className="stat-card">
                        <div className="stat-value">{data.overview.total_questions}</div>
                        <div className="stat-label">{isAm ? "ጥያቄዎች" : "Questions"}</div>
                      </div>
                      <div className="stat-card">
                        <div className="stat-value">{data.overview.total_answers}</div>
                        <div className="stat-label">{isAm ? "መልሶች" : "Answers"}</div>
                      </div>
                      <div className="stat-card">
                        <div className="stat-value">{data.overview.accepted_rate_pct}%</div>
                        <div className="stat-label">{isAm ? "ተቀባይነት ምጣኔ" : "Accepted rate"}</div>
                      </div>
                      <div className="stat-card">
                        <div className="stat-value">{data.overview.verified_answers}</div>
                        <div className="stat-label">{isAm ? "የተረጋገጡ መልሶች" : "Verified answers"}</div>
                      </div>
                      <div className="stat-card">
                        <div className="stat-value">{data.overview.unanswered_questions}</div>
                        <div className="stat-label">{isAm ? "ያልተመለሱ" : "Unanswered"}</div>
                      </div>
                      <div className="stat-card">
                        <div className="stat-value">{data.overview.expired_answers + data.overview.needs_review_answers}</div>
                        <div className="stat-label">{isAm ? "ግምገማ የሚፈልጉ" : "Needs review / Expired"}</div>
                      </div>
                      <div className="stat-card">
                        <div className="stat-value">{data.overview.active_users}</div>
                        <div className="stat-label">{isAm ? "ንቁ ተጠቃሚዎች" : "Active users"}</div>
                      </div>
                      <div className="stat-card">
                        <div className="stat-value">{data.overview.pending_flags}</div>
                        <div className="stat-label">{isAm ? "በመጠባበቅ ላይ ያሉ ጥቆማዎች" : "Pending flags"}</div>
                      </div>
                    </div>

                    <div className="inline-grid-2" style={{ marginBlockEnd: "1.5rem" }}>
                      {data.unanswered_tags && data.unanswered_tags.length > 0 && (
                      <section className="verify-box" style={{ marginBlockStart: 0, marginBlockEnd: "1.5rem" }}>
                        <h2 className="feature-card-title" style={{ marginBlockStart: 0 }}>
                          {isAm ? "ያልተመለሱ መለያዎች" : "Unanswered tags"}
                        </h2>
                        <div className="meta-row" style={{ gap: 8 }}>
                          {data.unanswered_tags.map((ut) => (
                            <span key={ut.tag_name} className="badge-warning">
                              #{ut.tag_name} ({ut.unanswered_count})
                            </span>
                          ))}
                        </div>
                      </section>
                    )}

                    <section className="verify-box" style={{ marginBlockStart: 0 }}>
                        <h2 className="feature-card-title" style={{ marginBlockStart: 0 }}>
                          {isAm ? "ከፍተኛ ኮርሶች" : "Top courses by questions"}
                        </h2>
                        {data.top_courses.length === 0 ? (
                          <p className="field-hint">No course-tagged questions in this range.</p>
                        ) : (
                          <div style={{ display: "grid", gap: 10 }}>
                            {data.top_courses.map((c) => (
                              <div key={c.course_code}>
                                <div className="meta-row" style={{ justifyContent: "space-between", fontSize: "0.8125rem" }}>
                                  <span>
                                    <strong>{c.course_code}</strong> · {c.course_name}
                                  </span>
                                  <span>{c.question_count}</span>
                                </div>
                                <div className="cap-bar-track" style={{ blockSize: 8, marginBlockStart: 4 }}>
                                  <div
                                    className="cap-bar-fill"
                                    style={{ inlineSize: `${Math.round((c.question_count / maxCourse) * 100)}%` }}
                                  />
                                </div>
                              </div>
                            ))}
                          </div>
                        )}
                      </section>

                      {data.unanswered_tags && data.unanswered_tags.length > 0 && (
                      <section className="verify-box" style={{ marginBlockStart: 0, marginBlockEnd: "1.5rem" }}>
                        <h2 className="feature-card-title" style={{ marginBlockStart: 0 }}>
                          {isAm ? "ያልተመለሱ መለያዎች" : "Unanswered tags"}
                        </h2>
                        <div className="meta-row" style={{ gap: 8 }}>
                          {data.unanswered_tags.map((ut) => (
                            <span key={ut.tag_name} className="badge-warning">
                              #{ut.tag_name} ({ut.unanswered_count})
                            </span>
                          ))}
                        </div>
                      </section>
                    )}

                    <section className="verify-box" style={{ marginBlockStart: 0 }}>
                        <h2 className="feature-card-title" style={{ marginBlockStart: 0 }}>
                          {isAm ? "ከፍተኛ መለያዎች" : "Top procedure tags"}
                        </h2>
                        {data.top_tags.length === 0 ? (
                          <p className="field-hint">No tagged questions in this range.</p>
                        ) : (
                          <div style={{ display: "grid", gap: 10 }}>
                            {data.top_tags.map((t) => (
                              <div key={t.tag_name}>
                                <div className="meta-row" style={{ justifyContent: "space-between", fontSize: "0.8125rem" }}>
                                  <span>#{t.tag_name}</span>
                                  <span>{t.question_count}</span>
                                </div>
                                <div className="cap-bar-track" style={{ blockSize: 8, marginBlockStart: 4 }}>
                                  <div
                                    className="cap-bar-fill bar-fill-secondary"
                                    style={{
                                      inlineSize: `${Math.round((t.question_count / maxTag) * 100)}%`,
                                    }}
                                  />
                                </div>
                              </div>
                            ))}
                          </div>
                        )}
                      </section>
                    </div>

                    <section className="verify-box" style={{ marginBlockEnd: "1.5rem" }}>
                      <h2 className="feature-card-title" style={{ marginBlockStart: 0 }}>
                        {isAm ? "የዕለት እንቅስቃሴ (ጥያቄዎች እና መልሶች)" : "Daily activity trend"}
                      </h2>
                      <div className="data-table-wrap">
                        <table className="data-table">
                          <thead>
                            <tr>
                              <th>Date</th>
                              <th>Questions</th>
                              <th>Answers</th>
                              <th style={{ inlineSize: "45%" }}>Distribution</th>
                            </tr>
                          </thead>
                          <tbody>
                            {data.activity_trend.slice(-14).map((d) => (
                              <tr key={d.date}>
                                <td>{d.date}</td>
                                <td>{d.questions}</td>
                                <td>{d.answers}</td>
                                <td>
                                  <div style={{ display: "grid", gap: 4 }}>
                                    <div className="cap-bar-track" style={{ blockSize: 6, marginBlockStart: 0 }}>
                                      <div
                                        className="cap-bar-fill"
                                        style={{ inlineSize: `${Math.round((d.questions / maxTrend) * 100)}%` }}
                                      />
                                    </div>
                                    <div className="cap-bar-track" style={{ blockSize: 6, marginBlockStart: 0 }}>
                                      <div
                                        className="cap-bar-fill bar-fill-secondary"
                                        style={{
                                          inlineSize: `${Math.round((d.answers / maxTrend) * 100)}%`,
                                        }}
                                      />
                                    </div>
                                  </div>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </section>

                    <section className="verify-box" style={{ marginBlockEnd: "1.5rem" }}>
                      <h2 className="feature-card-title" style={{ marginBlockStart: 0 }}>
                        {isAm ? "የስርዓት ጤንነት" : "System health"}
                      </h2>
                      <div className="meta-row" style={{ gap: 10, marginBlockEnd: 12 }}>
                        <span
                          className={
                            data.system_health.database_status === "connected"
                              ? "badge-accepted"
                              : "badge-expired"
                          }
                        >
                          DB: {data.system_health.database_status}
                        </span>
                        <span className="badge-pill">
                          {data.system_health.pg_version || "PostgreSQL"}
                        </span>
                        <span className="badge-pill">
                          Size: {data.system_health.database_size}
                        </span>
                        <span className="badge-pill">
                          Tables: {data.system_health.table_count}
                        </span>
                        <span className="badge-verified">
                          Search: {data.system_health.search_mode}
                          {typeof data.system_health.search_latency_probe_ms === "number"
                            ? ` (${data.system_health.search_latency_probe_ms} ms)`
                            : ""}
                        </span>
                        <span
                          className={
                            data.system_health.telegram_configured ? "badge-accepted" : "badge-warning"
                          }
                        >
                          Telegram:{" "}
                          {data.system_health.telegram_configured
                            ? "configured"
                            : "in-app fallback"}
                        </span>
                      </div>

                      <p className="field-hint" style={{ marginBlockEnd: 8 }}>
                        Extensions: {data.system_health.extensions.join(", ") || "none"} · Telegram deliveries: SENT{" "}
                        {data.system_health.telegram_deliveries.SENT ?? 0}, FAILED{" "}
                        {data.system_health.telegram_deliveries.FAILED ?? 0}, PENDING{" "}
                        {data.system_health.telegram_deliveries.PENDING ?? 0}
                      </p>

                      <div>
                        <div className="meta-row" style={{ justifyContent: "space-between", fontSize: "0.8125rem" }}>
                          <span>Semantic embedding coverage</span>
                          <span>
                            {data.system_health.embedded_questions} /{" "}
                            {data.system_health.total_questions_global} (
                            {data.system_health.embedding_coverage_pct}%)
                          </span>
                        </div>
                        <div className="cap-bar-track">
                          <div
                            className="cap-bar-fill"
                            style={{ inlineSize: `${data.system_health.embedding_coverage_pct}%` }}
                          />
                        </div>
                      </div>
                    </section>

                    {data.unanswered_tags && data.unanswered_tags.length > 0 && (
                      <section className="verify-box" style={{ marginBlockStart: 0, marginBlockEnd: "1.5rem" }}>
                        <h2 className="feature-card-title" style={{ marginBlockStart: 0 }}>
                          {isAm ? "ያልተመለሱ መለያዎች" : "Unanswered tags"}
                        </h2>
                        <div className="meta-row" style={{ gap: 8 }}>
                          {data.unanswered_tags.map((ut) => (
                            <span key={ut.tag_name} className="badge-warning">
                              #{ut.tag_name} ({ut.unanswered_count})
                            </span>
                          ))}
                        </div>
                      </section>
                    )}

                    <section className="verify-box" style={{ marginBlockStart: 0 }}>
                      <h2 className="feature-card-title" style={{ marginBlockStart: 0 }}>
                        {isAm ? "የቅርብ ጊዜ የኦዲት መዝገብ" : `Recent audit log (${data.system_health.audit_log_total} total)`}
                      </h2>
                      <div className="data-table-wrap">
                        <table className="data-table">
                          <thead>
                            <tr>
                              <th>Time</th>
                              <th>Action</th>
                              <th>Target</th>
                              <th>Result</th>
                              <th>Actor</th>
                            </tr>
                          </thead>
                          <tbody>
                            {data.recent_audit.length === 0 ? (
                              <tr>
                                <td colSpan={5} style={{ textAlign: "center" }}>
                                  No audit entries yet.
                                </td>
                              </tr>
                            ) : (
                              data.recent_audit.map((a) => (
                                <tr key={a.audit_id}>
                                  <td>{new Date(a.created_at).toLocaleString()}</td>
                                  <td>
                                    <code>{a.action}</code>
                                  </td>
                                  <td>
                                    {a.target_table} #{a.target_id}
                                  </td>
                                  <td>
                                    <span className="badge-pill">{a.result}</span>
                                  </td>
                                  <td>{a.actor_name}</td>
                                </tr>
                              ))
                            )}
                          </tbody>
                        </table>
                      </div>
                    </section>
                  </>
                )}
              </>
            )}
          </div>
        </div>
      </main>
    </>
  );
}
