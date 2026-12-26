"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { SiteHeader } from "@/components/SiteHeader";
import { ApiError, apiRequest } from "@/lib/api";
import { useAuth } from "@/lib/auth";

interface FormTemplate {
  template_id: number;
  form_name: string;
  version_no: number;
  file_url: string;
  department_code: string;
}

interface FormSubmission {
  submission_id: number;
  reference_id: string;
  verify_path: string;
  status: string;
  form_data: Record<string, string>;
  form_name: string;
  version_no: number;
  student_name: string;
  checked_by_name: string | null;
  checked_at: string | null;
  created_at: string;
}

export default function GuidedFormsPage() {
  const { user, locale } = useAuth();
  const isAm = locale === "am";

  const [templates, setTemplates] = useState<FormTemplate[]>([]);
  const [submissions, setSubmissions] = useState<FormSubmission[]>([]);
  const [selectedTplId, setSelectedTplId] = useState("");
  const [studentIdNo, setStudentIdNo] = useState("");
  const [courseCode, setCourseCode] = useState("");
  const [reason, setReason] = useState("");
  const [checklistConfirmed, setChecklistConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lookupRef, setLookupRef] = useState("");
  const [latestCreated, setLatestCreated] = useState<FormSubmission | null>(null);

  const loadAll = useCallback(async () => {
    try {
      const tpls = await apiRequest<FormTemplate[]>("/forms/templates/");
      setTemplates(tpls);
      if (tpls.length > 0 && !selectedTplId) setSelectedTplId(String(tpls[0].template_id));
    } catch {
      // ignore
    }
    if (!user) return;
    try {
      const subs = await apiRequest<FormSubmission[]>("/forms/submissions/");
      setSubmissions(subs);
    } catch {
      // ignore
    }
  }, [user, selectedTplId]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const created = await apiRequest<FormSubmission>("/forms/submissions/", {
        method: "POST",
        body: JSON.stringify({
          template_id: Number(selectedTplId),
          form_data: {
            student_id_number: studentIdNo,
            course_code: courseCode || "N/A",
            reason,
            checklist_confirmed: checklistConfirmed ? "Yes" : "No",
          },
        }),
      });
      setLatestCreated(created);
      setStudentIdNo("");
      setCourseCode("");
      setReason("");
      setChecklistConfirmed(false);
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not prepare form.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <SiteHeader />
      <main className="page-shell">
        <div className="container" style={{ maxInlineSize: 960 }}>
          <Link href="/hub" className="text-link-coral" style={{ fontSize: "0.875rem" }}>
            ← {isAm ? "ወደ ማዕከል" : "Back to Academic Hub"}
          </Link>
          <h1 className="page-title" style={{ marginBlockStart: 8 }}>
            {isAm ? "መመሪያ ቅጾች እና UUID ማረጋገጫ" : "Guided Forms & Reference Verification"}
          </h1>
          <p className="page-subtitle">
            FR-30 · FR-32 — Prepare standardized campus slips, generate scannable opaque QR codes, and verify by reference ID (login required per NFR-12).
          </p>

          <form
            className="verify-box"
            style={{ marginBlockStart: 0, marginBlockEnd: "1rem", display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}
            onSubmit={(e) => {
              e.preventDefault();
              const trimmed = lookupRef.trim();
              if (trimmed) window.location.href = `/forms/verify/${encodeURIComponent(trimmed)}`;
            }}
          >
            <input
              type="text"
              className="text-input"
              style={{ flex: "1 1 260px" }}
              aria-label="Lookup form by Reference UUID"
              placeholder="Paste reference UUID to verify (staff or owner)…"
              value={lookupRef}
              onChange={(e) => setLookupRef(e.target.value)}
            />
            <button type="submit" className="btn btn-secondary">
              Verify UUID →
            </button>
          </form>

          {error && <div className="alert alert-error" role="alert">{error}</div>}

          {latestCreated && (
            <section className="thread-section border-accent-blue">
              <span className="badge-verified">SLIP PREPARED · UUID ISSUED</span>
              <h2 className="feature-card-title" style={{ marginBlockStart: 10 }}>
                {latestCreated.form_name} (v{latestCreated.version_no})
              </h2>
              <p style={{ fontFamily: "var(--font-mono)", fontSize: "0.9rem", wordBreak: "break-all" }}>
                Reference UUID: <strong>{latestCreated.reference_id}</strong>
              </p>
              <div className="table-actions">
                <Link href={latestCreated.verify_path} className="btn btn-primary btn-sm">
                  Open verification slip →
                </Link>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => navigator.clipboard?.writeText(latestCreated.reference_id)}
                >
                  Copy UUID
                </button>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => window.print()}
                >
                  Print slip
                </button>
              </div>
            </section>
          )}

          {!user ? (
            <div className="alert alert-info">
              <Link href="/login" className="text-link-coral">Sign in</Link> to prepare and track guided forms.
            </div>
          ) : (
            <form className="thread-section" onSubmit={handleSubmit}>
              <h2 className="feature-card-title" style={{ marginBlockStart: 0 }}>Prepare a Guided Form</h2>
              <div className="field-group">
                <label className="field-label" htmlFor="gf-tpl">Form Template *</label>
                <select
                  id="gf-tpl"
                  className="select-input"
                  required
                  value={selectedTplId}
                  onChange={(e) => setSelectedTplId(e.target.value)}
                >
                  {templates.map((t) => (
                    <option key={t.template_id} value={t.template_id}>
                      {t.form_name} (v{t.version_no} · {t.department_code})
                    </option>
                  ))}
                </select>
              </div>
              <div className="inline-grid-2">
                <div className="field-group">
                  <label className="field-label" htmlFor="gf-sid">AAU Student ID *</label>
                  <input
                    id="gf-sid"
                    type="text"
                    className="text-input"
                    required
                    placeholder="e.g. UGR/1234/15"
                    value={studentIdNo}
                    onChange={(e) => setStudentIdNo(e.target.value)}
                  />
                </div>
                <div className="field-group">
                  <label className="field-label" htmlFor="gf-course">Course Code (optional)</label>
                  <input
                    id="gf-course"
                    type="text"
                    className="text-input"
                    placeholder="e.g. INFS2012"
                    value={courseCode}
                    onChange={(e) => setCourseCode(e.target.value)}
                  />
                </div>
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="gf-reason">Details / Justification *</label>
                <textarea
                  id="gf-reason"
                  className="textarea-input"
                  required
                  minLength={10}
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                />
              </div>
              <label className="checkbox-row" style={{ marginBlockEnd: "1rem" }}>
                <input
                  type="checkbox"
                  checked={checklistConfirmed}
                  required
                  onChange={(e) => setChecklistConfirmed(e.target.checked)}
                />
                <span>I confirm I have attached or prepared all required supporting signatures/IDs.</span>
              </label>
              <button type="submit" className="btn btn-primary" disabled={busy}>
                {busy ? "Generating slip…" : "Prepare slip & issue UUID"}
              </button>
            </form>
          )}

          {user && (
            <section>
              <h2 className="feature-card-title">Prepared Submissions</h2>
              {submissions.length === 0 ? (
                <div className="alert alert-info">No form submissions yet.</div>
              ) : (
                <div className="data-table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Form</th>
                        <th>Student</th>
                        <th>Status</th>
                        <th>Reference</th>
                      </tr>
                    </thead>
                    <tbody>
                      {submissions.map((s) => (
                        <tr key={s.submission_id}>
                          <td>
                            <strong>{s.form_name}</strong> v{s.version_no}
                            <div className="field-hint">{new Date(s.created_at).toLocaleString()}</div>
                          </td>
                          <td>{s.student_name}</td>
                          <td>
                            <span
                              className={
                                s.status === "VERIFIED"
                                  ? "badge-verified"
                                  : s.status === "REJECTED"
                                  ? "badge-expired"
                                  : "badge-warning"
                              }
                            >
                              {s.status}
                            </span>
                          </td>
                          <td>
                            <Link href={s.verify_path} className="text-link-coral">
                              Verify {s.reference_id.slice(0, 8)}… →
                            </Link>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          )}
        </div>
      </main>
    </>
  );
}
