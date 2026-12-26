"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { SiteHeader } from "@/components/SiteHeader";
import { ApiError, apiRequest } from "@/lib/api";
import { useAuth } from "@/lib/auth";

interface Department {
  department_id: number;
  department_code: string;
  department_name: string;
}

interface Course {
  course_id: number;
  course_code: string;
  course_name: string;
}

interface DeadlineItem {
  deadline_id: number;
  title: string;
  deadline_type: string;
  due_at: string;
  is_past: boolean;
  year_level: string | null;
  department_code: string;
  course_code: string | null;
  created_by_name: string;
}

interface ReminderItem {
  reminder_id: number;
  deadline_id: number;
  deadline_title: string;
  due_at: string;
  channel: string;
  scheduled_for: string;
  status: string;
}

export default function DeadlinesPage() {
  const { user, locale } = useAuth();
  const isAm = locale === "am";
  const isStaff = Boolean(
    user && (user.role === "INSTRUCTOR" || user.role === "DEPT_ADMIN" || user.role === "SYSTEM_ADMIN")
  );
  const isAdmin = Boolean(user && (user.role === "DEPT_ADMIN" || user.role === "SYSTEM_ADMIN"));

  const [deadlines, setDeadlines] = useState<DeadlineItem[]>([]);
  const [myReminders, setMyReminders] = useState<ReminderItem[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [courses, setCourses] = useState<Course[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [showForm, setShowForm] = useState(false);
  const [title, setTitle] = useState("");
  const [dtype, setDtype] = useState("REGISTRATION");
  const [dueAt, setDueAt] = useState("");
  const [deptId, setDeptId] = useState("");
  const [courseId, setCourseId] = useState("");
  const [yearLevel, setYearLevel] = useState("");
  const [busy, setBusy] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const dls = await apiRequest<DeadlineItem[]>("/deadlines/");
      setDeadlines(dls);
      if (user) {
        const rems = await apiRequest<ReminderItem[]>("/reminders/mine/");
        setMyReminders(rems);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load deadlines.");
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  useEffect(() => {
    if (!isStaff) return;
    apiRequest<Department[]>("/departments/").then((d) => {
      setDepartments(d);
      if (d.length > 0 && !deptId) setDeptId(String(d[0].department_id));
    }).catch(() => {});
    apiRequest<Course[]>("/courses/").then(setCourses).catch(() => {});
  }, [isStaff, deptId]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await apiRequest("/deadlines/", {
        method: "POST",
        body: JSON.stringify({
          title,
          deadline_type: dtype,
          due_at: new Date(dueAt).toISOString(),
          department_id: Number(deptId),
          course_id: courseId ? Number(courseId) : null,
          year_level: yearLevel || null,
        }),
      });
      setTitle("");
      setDueAt("");
      setShowForm(false);
      setNotice("Academic deadline published.");
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create deadline.");
    } finally {
      setBusy(false);
    }
  };

  const subscribe = async (deadlineId: number, channel: "IN_APP" | "TELEGRAM") => {
    setError(null);
    setNotice(null);
    try {
      await apiRequest(`/deadlines/${deadlineId}/remind/`, {
        method: "POST",
        body: JSON.stringify({ channel, lead_hours: 24 }),
      });
      setNotice(`Scheduled ${channel} reminder (24h before due date).`);
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not schedule reminder.");
    }
  };

  const dispatchNow = async () => {
    setError(null);
    try {
      const res = await apiRequest<{ processed: number; sent: number; failed: number }>(
        "/admin/reminders/dispatch/",
        { method: "POST" }
      );
      setNotice(`Dispatched due reminders: ${res.sent} sent, ${res.failed} failed (${res.processed} processed).`);
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Dispatch failed.");
    }
  };

  return (
    <>
      <SiteHeader />
      <main className="page-shell">
        <div className="container" style={{ maxInlineSize: 920 }}>
          <div className="meta-row" style={{ justifyContent: "space-between", marginBlockEnd: "1rem" }}>
            <div>
              <Link href="/hub" className="text-link-coral" style={{ fontSize: "0.875rem" }}>
                ← {isAm ? "ወደ ማዕከል" : "Back to Academic Hub"}
              </Link>
              <h1 className="page-title" style={{ marginBlockStart: 8 }}>
                {isAm ? "የትምህርት ቀነ-ገደቦች" : "Academic Deadlines & Reminders"}
              </h1>
              <p className="field-hint">FR-36 · FR-37 — Upcoming dates &amp; automated reminder scheduling.</p>
            </div>
            <div className="table-actions">
              {isAdmin && (
                <button type="button" className="btn btn-secondary btn-sm" onClick={dispatchNow}>
                  Dispatch due reminders
                </button>
              )}
              {isStaff && (
                <button type="button" className="btn btn-primary btn-sm" onClick={() => setShowForm((v) => !v)}>
                  {showForm ? "Close" : "Add deadline"}
                </button>
              )}
            </div>
          </div>

          {error && <div className="alert alert-error">{error}</div>}
          {notice && <div className="alert alert-success">{notice}</div>}

          {isStaff && showForm && (
            <form className="thread-section" onSubmit={handleCreate}>
              <h2 className="feature-card-title" style={{ marginBlockStart: 0 }}>Create Deadline</h2>
              <div className="field-group">
                <label className="field-label" htmlFor="dl-title">Title *</label>
                <input id="dl-title" type="text" className="text-input" required minLength={4} value={title} onChange={(e) => setTitle(e.target.value)} />
              </div>
              <div className="inline-grid-2">
                <div className="field-group">
                  <label className="field-label" htmlFor="dl-type">Type *</label>
                  <select id="dl-type" className="select-input" value={dtype} onChange={(e) => setDtype(e.target.value)}>
                    <option value="REGISTRATION">Registration</option>
                    <option value="ADD_DROP">Add / Drop</option>
                    <option value="LAB">Lab Submission</option>
                    <option value="PROJECT">Project Milestone</option>
                    <option value="EXAM">Exam</option>
                  </select>
                </div>
                <div className="field-group">
                  <label className="field-label" htmlFor="dl-due">Due Date &amp; Time *</label>
                  <input id="dl-due" type="datetime-local" className="text-input" required value={dueAt} onChange={(e) => setDueAt(e.target.value)} />
                </div>
              </div>
              <div className="inline-grid-2">
                <div className="field-group">
                  <label className="field-label" htmlFor="dl-dept">Department *</label>
                  <select id="dl-dept" className="select-input" value={deptId} onChange={(e) => setDeptId(e.target.value)}>
                    {departments.map((d) => (
                      <option key={d.department_id} value={d.department_id}>{d.department_code}</option>
                    ))}
                  </select>
                </div>
                <div className="field-group">
                  <label className="field-label" htmlFor="dl-course">Course (optional)</label>
                  <select id="dl-course" className="select-input" value={courseId} onChange={(e) => setCourseId(e.target.value)}>
                    <option value="">All courses</option>
                    {courses.map((c) => (
                      <option key={c.course_id} value={c.course_id}>{c.course_code}</option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="dl-yl">Year Level (optional)</label>
                <select id="dl-yl" className="select-input" value={yearLevel} onChange={(e) => setYearLevel(e.target.value)}>
                  <option value="">All years</option>
                  <option value="1ST">1st Year</option>
                  <option value="2ND">2nd Year</option>
                  <option value="3RD">3rd Year</option>
                  <option value="4TH">4th Year</option>
                  <option value="PG">Postgraduate</option>
                </select>
              </div>
              <button type="submit" className="btn btn-primary" disabled={busy}>
                {busy ? "Saving…" : "Publish deadline"}
              </button>
            </form>
          )}

          {loading ? (
            <div className="alert alert-info">Loading deadlines…</div>
          ) : deadlines.length === 0 ? (
            <div className="alert alert-info">No upcoming deadlines scheduled.</div>
          ) : (
            deadlines.map((dl) => {
              const daysLeft = Math.ceil((new Date(dl.due_at).getTime() - Date.now()) / 86400000);
              return (
                <article key={dl.deadline_id} className="thread-section" style={{ marginBlockEnd: "0.75rem" }}>
                  <div className="meta-row" style={{ justifyContent: "space-between", marginBlockEnd: 8 }}>
                    <div className="meta-row">
                      <span className={daysLeft <= 3 ? "badge-expired" : "badge-coral"}>
                        {daysLeft <= 0 ? "Due today" : `${daysLeft}d left`}
                      </span>
                      <span className="badge-pill">{dl.deadline_type.replace("_", " ")}</span>
                      {dl.course_code && <span className="badge-pill">{dl.course_code}</span>}
                      {dl.year_level && <span className="badge-pill">{dl.year_level}</span>}
                    </div>
                    {user && (
                      <div className="table-actions">
                        <button type="button" className="btn btn-secondary btn-sm" onClick={() => subscribe(dl.deadline_id, "IN_APP")}>
                          Remind (In-App)
                        </button>
                        <button type="button" className="btn btn-secondary btn-sm" onClick={() => subscribe(dl.deadline_id, "TELEGRAM")}>
                          Remind (Telegram)
                        </button>
                      </div>
                    )}
                  </div>
                  <h2 className="feature-card-title" style={{ marginBlock: "0 4px" }}>{dl.title}</h2>
                  <p className="field-hint">
                    Due: {new Date(dl.due_at).toLocaleString()} · {dl.department_code} · Posted by {dl.created_by_name}
                  </p>
                </article>
              );
            })
          )}

          {user && myReminders.length > 0 && (
            <section style={{ marginBlockStart: "2rem" }}>
              <h2 className="feature-card-title">My Scheduled Reminders</h2>
              <div className="data-table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Deadline</th>
                      <th>Channel</th>
                      <th>Scheduled for</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {myReminders.map((r) => (
                      <tr key={r.reminder_id}>
                        <td>{r.deadline_title}</td>
                        <td>{r.channel}</td>
                        <td>{new Date(r.scheduled_for).toLocaleString()}</td>
                        <td><span className="badge-pill">{r.status}</span></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}
        </div>
      </main>
    </>
  );
}
