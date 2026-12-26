"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { SiteHeader } from "@/components/SiteHeader";
import { ApiError, apiRequest } from "@/lib/api";
import { useAuth } from "@/lib/auth";

interface PlannerCourse {
  course_id: number;
  course_code: string;
  course_name: string;
  department_code: string;
  tier: number;
  prerequisites: string[];
  missing_prerequisites: string[];
  dependents?: string[];
  affected_if_dropped?: string[];
  plan_status: "COMPLETED" | "PLANNED" | null;
  eligibility: "COMPLETED" | "ELIGIBLE" | "BLOCKED";
}

interface PlannerData {
  curriculum_version: string;
  available_versions: string[];
  courses: PlannerCourse[];
  summary: {
    total_courses: number;
    completed_count: number;
    planned_count: number;
    eligible_count: number;
    blocked_count: number;
  };
}

export default function PlannerPage() {
  const { user, locale } = useAuth();
  const isAm = locale === "am";
  const isAdmin = Boolean(user && (user.role === "DEPT_ADMIN" || user.role === "SYSTEM_ADMIN"));

  const [data, setData] = useState<PlannerData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [newCourseId, setNewCourseId] = useState("");
  const [newPrereqId, setNewPrereqId] = useState("");

  const loadPlanner = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest<PlannerData>("/planner/?curriculum_version=2026");
      setData(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load planner.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadPlanner();
  }, [loadPlanner]);

  const setCourseStatus = async (courseId: number, planStatus: "COMPLETED" | "PLANNED" | "CLEAR") => {
    setError(null);
    setNotice(null);
    try {
      const res = await apiRequest<{ warning: string | null }>(`/planner/courses/${courseId}/`, {
        method: "POST",
        body: JSON.stringify({ plan_status: planStatus }),
      });
      if (res.warning) setNotice(res.warning);
      await loadPlanner();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update course plan.");
    }
  };

  const addPrerequisite = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      await apiRequest("/planner/prerequisites/", {
        method: "POST",
        body: JSON.stringify({
          course_id: Number(newCourseId),
          prerequisite_id: Number(newPrereqId),
          curriculum_version: "2026",
        }),
      });
      setNotice("Prerequisite edge added.");
      await loadPlanner();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not add prerequisite.");
    }
  };

  const tiers = new Map<number, PlannerCourse[]>();
  data?.courses.forEach((c) => {
    const list = tiers.get(c.tier) ?? [];
    list.push(c);
    tiers.set(c.tier, list);
  });

  return (
    <>
      <SiteHeader />
      <main className="page-shell">
        <div className="container">
          <div className="wide-card" style={{ inlineSize: "min(100%, 1040px)" }}>
            <Link href="/hub" className="text-link-coral" style={{ fontSize: "0.875rem" }}>
              ← {isAm ? "ወደ ማዕከል" : "Back to Academic Hub"}
            </Link>
            <h1 className="page-title" style={{ marginBlockStart: 8 }}>
              {isAm ? "የቅድመ-ሁኔታ መመልከቻ እና ሴሚስተር እቅድ" : "Prerequisite Visualizer & Semester Planner"}
            </h1>
            <p className="page-subtitle">
              FR-38 — Mark completed and planned courses to verify prerequisite eligibility across curriculum tiers.
            </p>

            {error && <div className="alert alert-error">{error}</div>}
            {notice && <div className="alert alert-info">{notice}</div>}

            {!user && (
              <div className="alert alert-info">
                <Link href="/login" className="text-link-coral">Sign in</Link> to save your personal completed and planned courses.
              </div>
            )}

            {loading || !data ? (
              <div className="alert alert-info">Loading prerequisite graph…</div>
            ) : (
              <>
                <div className="stat-grid">
                  <div className="stat-card">
                    <div className="stat-value">{data.summary.total_courses}</div>
                    <div className="stat-label">Courses</div>
                  </div>
                  <div className="stat-card">
                    <div className="stat-value">{data.summary.completed_count}</div>
                    <div className="stat-label">Completed</div>
                  </div>
                  <div className="stat-card">
                    <div className="stat-value">{data.summary.planned_count}</div>
                    <div className="stat-label">Planned</div>
                  </div>
                  <div className="stat-card">
                    <div className="stat-value">{data.summary.eligible_count}</div>
                    <div className="stat-label">Eligible now</div>
                  </div>
                  <div className="stat-card">
                    <div className="stat-value">{data.summary.blocked_count}</div>
                    <div className="stat-label">Blocked</div>
                  </div>
                </div>

                {Array.from(tiers.entries())
                  .sort((a, b) => a[0] - b[0])
                  .map(([tier, courses]) => (
                    <section key={tier} style={{ marginBlockEnd: "1.5rem" }}>
                      <h2 className="feature-card-title" style={{ marginBlockStart: 0 }}>
                        Level {tier + 1} {tier === 0 ? "· Foundation courses" : "· Dependent courses"}
                      </h2>
                      <div className="inline-grid-2" style={{ gap: "0.75rem" }}>
                        {courses.map((c) => (
                          <article
                            key={c.course_id}
                            className="verify-box"
                            style={{ marginBlockStart: 0 }}
                          >
                            <div className="meta-row" style={{ justifyContent: "space-between", marginBlockEnd: 6 }}>
                              <strong>{c.course_code}</strong>
                              <span
                                className={
                                  c.eligibility === "COMPLETED"
                                    ? "badge-accepted"
                                    : c.eligibility === "ELIGIBLE"
                                    ? "badge-verified"
                                    : "badge-warning"
                                }
                              >
                                {c.plan_status === "PLANNED" ? `PLANNED (${c.eligibility})` : c.eligibility}
                              </span>
                            </div>
                            <p style={{ margin: "0 0 6px", fontSize: "0.9375rem" }}>{c.course_name}</p>
                            <p className="field-hint" style={{ marginBlockEnd: 10 }}>
                              Requires: {c.prerequisites.length > 0 ? c.prerequisites.join(", ") : "None"}
                              {c.missing_prerequisites.length > 0
                                ? ` · Missing: ${c.missing_prerequisites.join(", ")}`
                                : ""}
                              {c.dependents && c.dependents.length > 0
                                ? ` · Unlocks: ${c.dependents.join(", ")}`
                                : ""}
                              {c.affected_if_dropped && c.affected_if_dropped.length > 0
                                ? ` · Drop warning (affects): ${c.affected_if_dropped.join(", ")}`
                                : ""}
                            </p>
                            {user && (
                              <div className="table-actions">
                                <button
                                  type="button"
                                  className={`btn btn-sm ${c.plan_status === "COMPLETED" ? "btn-primary" : "btn-secondary"}`}
                                  onClick={() => setCourseStatus(c.course_id, "COMPLETED")}
                                >
                                  Completed
                                </button>
                                <button
                                  type="button"
                                  className={`btn btn-sm ${c.plan_status === "PLANNED" ? "btn-primary" : "btn-secondary"}`}
                                  onClick={() => setCourseStatus(c.course_id, "PLANNED")}
                                >
                                  Plan next
                                </button>
                                {c.plan_status && (
                                  <button
                                    type="button"
                                    className="btn btn-secondary btn-sm"
                                    onClick={() => setCourseStatus(c.course_id, "CLEAR")}
                                  >
                                    Clear
                                  </button>
                                )}
                              </div>
                            )}
                          </article>
                        ))}
                      </div>
                    </section>
                  ))}

                {isAdmin && (
                  <form className="verify-box" onSubmit={addPrerequisite}>
                    <h2 className="feature-card-title" style={{ marginBlockStart: 0 }}>
                      Admin: Add Prerequisite Rule (Cycle-checked)
                    </h2>
                    <div className="inline-grid-2">
                      <select className="select-input" required value={newCourseId} onChange={(e) => setNewCourseId(e.target.value)}>
                        <option value="">Select course…</option>
                        {data.courses.map((c) => (
                          <option key={c.course_id} value={c.course_id}>{c.course_code}</option>
                        ))}
                      </select>
                      <select className="select-input" required value={newPrereqId} onChange={(e) => setNewPrereqId(e.target.value)}>
                        <option value="">Requires prerequisite…</option>
                        {data.courses.map((c) => (
                          <option key={c.course_id} value={c.course_id}>{c.course_code}</option>
                        ))}
                      </select>
                    </div>
                    <button type="submit" className="btn btn-primary btn-sm" style={{ marginBlockStart: 10 }}>
                      Add prerequisite edge
                    </button>
                  </form>
                )}
              </>
            )}
          </div>
        </div>
      </main>
    </>
  );
}
