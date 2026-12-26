"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { SiteHeader } from "@/components/SiteHeader";
import { ApiError, apiRequest } from "@/lib/api";
import { type AppUser, useAuth } from "@/lib/auth";

export default function AdminUsersPage() {
  const { user, loading, locale } = useAuth();
  const isAm = locale === "am";

  const [tab, setTab] = useState<"PENDING" | "ALL">("PENDING");
  const [rows, setRows] = useState<AppUser[]>([]);
  const [selectedRoles, setSelectedRoles] = useState<Record<number, string>>({});
  const [busyId, setBusyId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadUsers = useCallback(async () => {
    if (!user || user.role !== "SYSTEM_ADMIN") return;
    setError(null);
    try {
      const data = await apiRequest<AppUser[]>(`/auth/admin/users/?status=${tab}`);
      setRows(data);
      const map: Record<number, string> = {};
      data.forEach((u) => {
        map[u.user_id] = u.role;
      });
      setSelectedRoles(map);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load accounts.");
    }
  }, [user, tab]);

  useEffect(() => {
    void loadUsers();
  }, [loadUsers]);

  const handleReview = async (targetId: number, action: "APPROVE" | "REJECT" | "SUSPEND" | "ACTIVATE") => {
    setBusyId(targetId);
    setError(null);
    setNotice(null);
    try {
      const res = await apiRequest<{ message: string }>(`/auth/admin/users/${targetId}/review/`, {
        method: "POST",
        body: JSON.stringify({
          action,
          role: selectedRoles[targetId],
        }),
      });
      setNotice(res.message);
      await loadUsers();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Action failed.");
    } finally {
      setBusyId(null);
    }
  };

  return (
    <>
      <SiteHeader />
      <main className="page-shell">
        <div className="container">
          <div className="wide-card">
            <span className="badge-pill badge-pill-accent">{isAm ? "ማጽደቂያዎች" : "USER APPROVALS"}</span>
            <h1 className="page-title" style={{ marginBlockStart: 12 }}>
              {isAm ? "የመለያ ማጽደቂያዎችና የሚና ምደባ" : "Account Approvals & Roles"}
            </h1>
            <p className="page-subtitle">
              {isAm
                ? "የመምህራን እና የክፍል አስተዳዳሪዎች ምዝገባን ያጽድቁ ወይም ይከልክሉ።"
                : "Approve or reject Instructor and Department Admin registrations and manage roles."}
            </p>

            {loading ? (
              <p>{isAm ? "በመጫን ላይ…" : "Loading…"}</p>
            ) : !user || user.role !== "SYSTEM_ADMIN" ? (
              <div>
                <div className="alert alert-error">
                  {isAm
                    ? "ይህ ገጽ ለስርዓት አስተዳዳሪዎች (SYSTEM_ADMIN) ብቻ ነው።"
                    : "This screen is restricted to System Administrators."}
                </div>
                <Link href="/login" className="btn btn-primary">
                  {isAm ? "ግባ" : "Sign in"}
                </Link>
              </div>
            ) : (
              <>
                <div className="tabs-row" role="tablist">
                  <button
                    type="button"
                    role="tab"
                    aria-selected={tab === "PENDING"}
                    className={`tab-btn ${tab === "PENDING" ? "is-active" : ""}`}
                    onClick={() => setTab("PENDING")}
                  >
                    {isAm ? "በመጠባበቅ ላይ" : "Pending approvals"}
                  </button>
                  <button
                    type="button"
                    role="tab"
                    aria-selected={tab === "ALL"}
                    className={`tab-btn ${tab === "ALL" ? "is-active" : ""}`}
                    onClick={() => setTab("ALL")}
                  >
                    {isAm ? "ሁሉም መለያዎች" : "All users"}
                  </button>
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

                <div className="data-table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>{isAm ? "ስም" : "Name"}</th>
                        <th>{isAm ? "ኢሜይል" : "Email"}</th>
                        <th>{isAm ? "ሁኔታ" : "Status"}</th>
                        <th>{isAm ? "ሚና" : "Role"}</th>
                        <th>{isAm ? "እርምጃ" : "Actions"}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {rows.length === 0 ? (
                        <tr>
                          <td colSpan={5} style={{ textAlign: "center", color: "var(--color-muted)" }}>
                            {isAm ? "ምንም መለያ አልተገኘም።" : "No accounts found in this view."}
                          </td>
                        </tr>
                      ) : (
                        rows.map((u) => (
                          <tr key={u.user_id}>
                            <td>
                              <strong>{u.full_name}</strong>
                              <div className="field-hint">{u.department_code}</div>
                            </td>
                            <td>
                              {u.email}
                              <div className="field-hint">
                                {u.is_email_verified ? "Email verified" : "Unverified"}
                              </div>
                            </td>
                            <td>
                              <span className="badge-pill">{u.account_status}</span>
                            </td>
                            <td>
                              <select
                                className="select-input"
                                style={{ minBlockSize: 36, minInlineSize: 150 }}
                                value={selectedRoles[u.user_id] ?? u.role}
                                onChange={(e) =>
                                  setSelectedRoles((prev) => ({
                                    ...prev,
                                    [u.user_id]: e.target.value,
                                  }))
                                }
                              >
                                <option value="STUDENT">STUDENT</option>
                                <option value="INSTRUCTOR">INSTRUCTOR</option>
                                <option value="DEPT_ADMIN">DEPT_ADMIN</option>
                                <option value="SYSTEM_ADMIN">SYSTEM_ADMIN</option>
                              </select>
                            </td>
                            <td>
                              <div className="table-actions">
                                {u.account_status === "PENDING" ? (
                                  <>
                                    <button
                                      type="button"
                                      className="btn btn-primary btn-sm"
                                      disabled={busyId === u.user_id}
                                      onClick={() => handleReview(u.user_id, "APPROVE")}
                                    >
                                      {isAm ? "አጽድቅ" : "Approve"}
                                    </button>
                                    <button
                                      type="button"
                                      className="btn btn-danger btn-sm"
                                      disabled={busyId === u.user_id}
                                      onClick={() => handleReview(u.user_id, "REJECT")}
                                    >
                                      {isAm ? "ከልክል" : "Reject"}
                                    </button>
                                  </>
                                ) : u.account_status === "ACTIVE" ? (
                                  <button
                                    type="button"
                                    className="btn btn-secondary btn-sm"
                                    disabled={busyId === u.user_id}
                                    onClick={() => handleReview(u.user_id, "SUSPEND")}
                                  >
                                    {isAm ? "አግድ" : "Suspend"}
                                  </button>
                                ) : (
                                  <button
                                    type="button"
                                    className="btn btn-primary btn-sm"
                                    disabled={busyId === u.user_id}
                                    onClick={() => handleReview(u.user_id, "ACTIVATE")}
                                  >
                                    {isAm ? "አንቃ" : "Activate"}
                                  </button>
                                )}
                              </div>
                            </td>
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
