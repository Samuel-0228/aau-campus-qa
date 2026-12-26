"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { SiteHeader } from "@/components/SiteHeader";
import { ApiError, apiRequest, downloadAuthenticatedFile } from "@/lib/api";
import { useAuth } from "@/lib/auth";

interface FlagRevision {
  revision_id: number;
  edit_summary: string | null;
  edited_by_name: string;
  created_at: string;
  preview: string;
}

interface FlagItem {
  flag_id: number;
  target_type: "question" | "answer";
  question_id: number | null;
  answer_id: number | null;
  excerpt: string;
  reason: string;
  notes: string | null;
  status: "PENDING" | "RESOLVED" | "DISMISSED" | "ROLLED_BACK";
  resolution: string | null;
  flagged_by_name: string;
  flagged_by_email: string;
  reviewed_by_name: string | null;
  created_at: string;
  resolved_at: string | null;
  revisions: FlagRevision[];
}

interface AntiAbuseData {
  uncounted_48h_votes: {
    vote_id: number;
    voter_id: number;
    voter_name: string;
    voter_email: string;
    answer_id: number;
    question_id: number;
    vote_type: string;
    created_at: string;
  }[];
  suspicious_voting_pairs: {
    voter_id: number;
    voter_name: string;
    target_author_id: number;
    target_author_name: string;
    vote_count: number;
  }[];
}

export default function ModerationPage() {
  const { user, locale } = useAuth();
  const isAm = locale === "am";
  const isMod = Boolean(user && (user.role === "DEPT_ADMIN" || user.role === "SYSTEM_ADMIN"));

  const [tab, setTab] = useState<"flags" | "abuse">("flags");
  const [statusFilter, setStatusFilter] = useState("PENDING");
  const [flags, setFlags] = useState<FlagItem[]>([]);
  const [abuse, setAbuse] = useState<AntiAbuseData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [selectedRevision, setSelectedRevision] = useState<Record<number, string>>({});
  const [resolutions, setResolutions] = useState<Record<number, string>>({});

  const loadFlags = useCallback(async () => {
    if (!isMod) {
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      const qs = statusFilter ? `?status=${statusFilter}` : "";
      const data = await apiRequest<FlagItem[]>(`/moderation/flags/${qs}`);
      setFlags(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load flags.");
    } finally {
      setLoading(false);
    }
  }, [isMod, statusFilter]);

  const loadAbuse = useCallback(async () => {
    if (!isMod) return;
    setLoading(true);
    try {
      const data = await apiRequest<AntiAbuseData>("/moderation/anti-abuse/");
      setAbuse(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load anti-abuse summary.");
    } finally {
      setLoading(false);
    }
  }, [isMod]);

  useEffect(() => {
    if (tab === "flags") void loadFlags();
    else void loadAbuse();
  }, [tab, loadFlags, loadAbuse]);

  const reviewFlag = async (
    flagId: number,
    newStatus: "RESOLVED" | "DISMISSED" | "ROLLED_BACK",
    hideQuestion = false
  ) => {
    setError(null);
    setNotice(null);
    try {
      const body: Record<string, unknown> = {
        status: newStatus,
        resolution: resolutions[flagId] || "",
        hide_question: hideQuestion,
      };
      if (newStatus === "ROLLED_BACK" && selectedRevision[flagId]) {
        body.revision_id = Number(selectedRevision[flagId]);
      }
      await apiRequest(`/moderation/flags/${flagId}/review/`, {
        method: "POST",
        body: JSON.stringify(body),
      });
      setNotice(`Flag #${flagId} updated to ${newStatus}.`);
      await loadFlags();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not review flag.");
    }
  };

  const recalcReputation = async (userId: number) => {
    setError(null);
    setNotice(null);
    try {
      const res = await apiRequest<{ previous_reputation: number; recalculated_reputation: number }>(
        `/moderation/users/${userId}/recalculate-reputation/`,
        { method: "POST" }
      );
      setNotice(
        `User #${userId} reputation recalculated: ${res.previous_reputation} → ${res.recalculated_reputation}.`
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not recalculate reputation.");
    }
  };

  const handleExportCsv = async () => {
    setError(null);
    try {
      const qs = statusFilter ? `?status=${statusFilter}` : "";
      await downloadAuthenticatedFile(`/moderation/flags/export/${qs}`, "moderation-report.csv");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not export moderation CSV.");
    }
  };

  return (
    <>
      <SiteHeader />
      <main className="page-shell">
        <div className="container" style={{ maxInlineSize: 1020 }}>
          <div className="meta-row" style={{ justifyContent: "space-between", marginBlockEnd: "1rem" }}>
            <div>
              <h1 className="page-title" style={{ marginBlockEnd: 6 }}>
                {isAm ? "ቁጥጥር እና ጸረ-አላግባብ አጠቃቀም" : "Moderation & Anti-Abuse"}
              </h1>
              <p className="field-hint">
                {isAm
                  ? "ጥቆማዎችን ይገምግሙ፣ እትሞችን ይመልሱ እና አጠራጣሪ ድምፆችን ይከታተሉ።"
                  : "Review flagged content, roll back revisions, export CSV reports, and monitor voting integrity."}
              </p>
            </div>
            {isMod && (
              <button type="button" className="btn btn-secondary btn-sm" onClick={handleExportCsv}>
                {isAm ? "CSV አውርድ" : "Export CSV (RPT-04)"}
              </button>
            )}
          </div>

          {!isMod ? (
            <div className="alert alert-error">
              Access restricted to Department Admins and System Admins.
            </div>
          ) : (
            <>
              <div className="meta-row" style={{ marginBlockEnd: "1rem", gap: 8 }}>
                <button
                  type="button"
                  className={`btn btn-sm ${tab === "flags" ? "btn-primary" : "btn-secondary"}`}
                  onClick={() => setTab("flags")}
                >
                  Flag Queue
                </button>
                <button
                  type="button"
                  className={`btn btn-sm ${tab === "abuse" ? "btn-primary" : "btn-secondary"}`}
                  onClick={() => setTab("abuse")}
                >
                  Anti-Abuse Alerts
                </button>
                {tab === "flags" && (
                  <select
                    className="select-input"
                    style={{ maxInlineSize: 180, marginInlineStart: "auto" }}
                    value={statusFilter}
                    onChange={(e) => setStatusFilter(e.target.value)}
                    aria-label="Filter flag status"
                  >
                    <option value="PENDING">PENDING</option>
                    <option value="RESOLVED">RESOLVED</option>
                    <option value="DISMISSED">DISMISSED</option>
                    <option value="ROLLED_BACK">ROLLED_BACK</option>
                    <option value="">All statuses</option>
                  </select>
                )}
              </div>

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

              {loading ? (
                <div className="alert alert-info">Loading…</div>
              ) : tab === "flags" ? (
                flags.length === 0 ? (
                  <div className="alert alert-info">No flags matching this filter.</div>
                ) : (
                  flags.map((f) => (
                    <article key={f.flag_id} className="thread-section" style={{ marginBlockEnd: "1rem" }}>
                      <div className="meta-row" style={{ justifyContent: "space-between", marginBlockEnd: 8 }}>
                        <div className="meta-row">
                          <span className="badge-coral">{f.reason}</span>
                          <span className="badge-pill">{f.target_type}</span>
                          <span className={f.status === "PENDING" ? "badge-warning" : "badge-pill"}>
                            {f.status}
                          </span>
                        </div>
                        {f.question_id && (
                          <Link href={`/questions/${f.question_id}`} className="text-link-coral">
                            View thread #{f.question_id} →
                          </Link>
                        )}
                      </div>

                      <p style={{ margin: "0 0 6px", fontWeight: 500 }}>{f.excerpt}</p>
                      {f.notes && <p className="field-hint">Reporter notes: {f.notes}</p>}
                      <p className="field-hint" style={{ marginBlockEnd: 10 }}>
                        Flagged by {f.flagged_by_name} ({f.flagged_by_email}) on{" "}
                        {new Date(f.created_at).toLocaleString()}
                        {f.reviewed_by_name ? ` · Reviewed by ${f.reviewed_by_name}` : ""}
                        {f.resolution ? ` · ${f.resolution}` : ""}
                      </p>

                      {f.status === "PENDING" && (
                        <div className="verify-box">
                          <div className="field-group">
                            <label className="field-label" htmlFor={`res-${f.flag_id}`}>
                              Resolution note
                            </label>
                            <input
                              id={`res-${f.flag_id}`}
                              type="text"
                              className="text-input"
                              placeholder="Optional reason for action"
                              value={resolutions[f.flag_id] || ""}
                              onChange={(e) =>
                                setResolutions((prev) => ({ ...prev, [f.flag_id]: e.target.value }))
                              }
                            />
                          </div>

                          {f.revisions.length > 0 && (
                            <div className="field-group">
                              <label className="field-label" htmlFor={`rev-${f.flag_id}`}>
                                Rollback target revision
                              </label>
                              <select
                                id={`rev-${f.flag_id}`}
                                className="select-input"
                                value={selectedRevision[f.flag_id] || String(f.revisions[0].revision_id)}
                                onChange={(e) =>
                                  setSelectedRevision((prev) => ({ ...prev, [f.flag_id]: e.target.value }))
                                }
                              >
                                {f.revisions.map((r) => (
                                  <option key={r.revision_id} value={r.revision_id}>
                                    #{r.revision_id} · {r.edited_by_name} ·{" "}
                                    {r.edit_summary || r.preview.slice(0, 60)}
                                  </option>
                                ))}
                              </select>
                            </div>
                          )}

                          <div className="table-actions">
                            <button
                              type="button"
                              className="btn btn-primary btn-sm"
                              onClick={() => reviewFlag(f.flag_id, "RESOLVED")}
                            >
                              Resolve
                            </button>
                            <button
                              type="button"
                              className="btn btn-secondary btn-sm"
                              onClick={() => reviewFlag(f.flag_id, "DISMISSED")}
                            >
                              Dismiss
                            </button>
                            {f.revisions.length > 0 && (
                              <button
                                type="button"
                                className="btn btn-secondary btn-sm"
                                onClick={() => reviewFlag(f.flag_id, "ROLLED_BACK")}
                              >
                                Roll back revision
                              </button>
                            )}
                            {f.target_type === "question" && (
                              <button
                                type="button"
                                className="btn btn-secondary btn-sm"
                                onClick={() => reviewFlag(f.flag_id, "RESOLVED", true)}
                              >
                                Resolve &amp; hide
                              </button>
                            )}
                          </div>
                        </div>
                      )}
                    </article>
                  ))
                )
              ) : (
                <>
                  <section className="thread-section" style={{ marginBlockEnd: "1.25rem" }}>
                    <h2 className="feature-card-title" style={{ marginBlockStart: 0 }}>
                      Suspicious Mutual / Repeated Voting Pairs (≥ 3 votes)
                    </h2>
                    {!abuse || abuse.suspicious_voting_pairs.length === 0 ? (
                      <p className="field-hint">No suspicious voting pairs detected.</p>
                    ) : (
                      abuse.suspicious_voting_pairs.map((p, idx) => (
                        <div
                          key={`${p.voter_id}-${p.target_author_id}-${idx}`}
                          className="meta-row border-b-hairline"
                          style={{ justifyContent: "space-between", paddingBlock: 8 }}
                        >
                          <span>
                            <strong>{p.voter_name}</strong> → <strong>{p.target_author_name}</strong> (
                            {p.vote_count} votes)
                          </span>
                          <div className="table-actions">
                            <button
                              type="button"
                              className="btn btn-secondary btn-sm"
                              onClick={() => recalcReputation(p.target_author_id)}
                            >
                              Recalc rep
                            </button>
                            <Link href="/admin/users" className="btn btn-secondary btn-sm">
                              Restrict account →
                            </Link>
                          </div>
                        </div>
                      ))
                    )}
                  </section>

                  <section className="thread-section">
                    <h2 className="feature-card-title" style={{ marginBlockStart: 0 }}>
                      Uncounted Votes (48-Hour New Account Rule)
                    </h2>
                    {!abuse || abuse.uncounted_48h_votes.length === 0 ? (
                      <p className="field-hint">No uncounted 48h votes recorded.</p>
                    ) : (
                      abuse.uncounted_48h_votes.map((v) => (
                        <div
                          key={v.vote_id}
                          className="meta-row border-b-hairline"
                          style={{ justifyContent: "space-between", paddingBlock: 8 }}
                        >
                          <span>
                            <strong>{v.voter_name}</strong> ({v.voter_email}) cast {v.vote_type} on Answer #
                            {v.answer_id}
                          </span>
                          <Link href={`/questions/${v.question_id}`} className="text-link-coral">
                            Thread #{v.question_id} →
                          </Link>
                        </div>
                      ))
                    )}
                  </section>
                </>
              )}
            </>
          )}
        </div>
      </main>
    </>
  );
}
