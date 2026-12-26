"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { SiteHeader } from "@/components/SiteHeader";
import { API_BASE_URL, ApiError, apiRequest } from "@/lib/api";
import { useAuth } from "@/lib/auth";

interface VerifiedForm {
  reference_id: string;
  status: string;
  form_name: string;
  version_no: number;
  department_code: string;
  student_name: string;
  student_email?: string;
  form_data: Record<string, string>;
  checked_by_name: string | null;
  checked_at: string | null;
  created_at: string;
}

export default function FormVerifyPage() {
  const params = useParams();
  const refId = String(params.ref || "");
  const { user, loading: authLoading } = useAuth();
  const isStaff = Boolean(
    user && (user.role === "INSTRUCTOR" || user.role === "DEPT_ADMIN" || user.role === "SYSTEM_ADMIN")
  );

  const [item, setItem] = useState<VerifiedForm | null>(null);
  const [qrObjectUrl, setQrObjectUrl] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!refId || authLoading) return;
    if (!user) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const data = await apiRequest<VerifiedForm>(`/forms/verify/${refId}/`);
      setItem(data);

      // Load genuine ISO 18004 SVG QR code via authenticated HttpOnly cookie fetch (zero PII in QR per NFR-12)
      const qrRes = await fetch(`${API_BASE_URL}/forms/verify/${refId}/qr/`, {
        credentials: "include",
      });
      if (qrRes.ok) {
        const blob = await qrRes.blob();
        setQrObjectUrl(URL.createObjectURL(blob));
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Reference ID not found or access denied.");
    } finally {
      setLoading(false);
    }
  }, [refId, user, authLoading]);

  useEffect(() => {
    void load();
    return () => {
      if (qrObjectUrl) URL.revokeObjectURL(qrObjectUrl);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [load]);

  const handleCheck = async (status: "VERIFIED" | "REJECTED") => {
    setError(null);
    setNotice(null);
    try {
      const updated = await apiRequest<VerifiedForm>(`/forms/submissions/${refId}/check/`, {
        method: "POST",
        body: JSON.stringify({ status }),
      });
      setItem(updated);
      setNotice(`Submission marked ${status}.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Verification action failed.");
    }
  };

  return (
    <>
      <SiteHeader />
      <main className="page-shell">
        <div className="container" style={{ maxInlineSize: 740 }}>
          <Link href="/forms" className="text-link-coral" style={{ fontSize: "0.875rem" }}>
            ← Back to Guided Forms
          </Link>

          {!authLoading && !user ? (
            <div className="alert alert-info" style={{ marginBlockStart: 16 }}>
              <strong>Sign in required (NFR-12):</strong> Knowing a reference UUID alone does not grant access to student form data. Please{" "}
              <Link href="/login" className="text-link-coral">sign in</Link> as the submission owner or authorized department staff.
            </div>
          ) : loading || authLoading ? (
            <div className="alert alert-info" style={{ marginBlockStart: 16 }}>Checking reference UUID…</div>
          ) : error && !item ? (
            <div className="alert alert-error" style={{ marginBlockStart: 16 }}>{error}</div>
          ) : item ? (
            <article className="thread-section" style={{ marginBlockStart: 16 }}>
              <div className="meta-row" style={{ justifyContent: "space-between", marginBlockEnd: 12 }}>
                <span
                  className={
                    item.status === "VERIFIED"
                      ? "badge-verified"
                      : item.status === "REJECTED"
                      ? "badge-expired"
                      : "badge-warning"
                  }
                >
                  {item.status}
                </span>
                <span className="badge-pill">{item.department_code} · v{item.version_no}</span>
              </div>

              <div className="inline-grid-2" style={{ alignItems: "center", gap: "1rem" }}>
                <div>
                  <h1 className="page-title">{item.form_name}</h1>
                  <p style={{ fontFamily: "var(--font-mono)", fontSize: "0.85rem", wordBreak: "break-all" }}>
                    UUID: {item.reference_id}
                  </p>
                  <p className="field-hint">
                    QR encodes only the opaque UUID (no personal information stored in QR).
                  </p>
                </div>
                {qrObjectUrl && (
                  <div style={{ textAlign: "end" }}>
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img
                      src={qrObjectUrl}
                      alt={`QR code for reference ${item.reference_id}`}
                      style={{
                        inlineSize: 156,
                        blockSize: 156,
                        border: "1px solid #e0e0e0",
                        borderRadius: 12,
                        padding: 6,
                        backgroundColor: "#ffffff",
                      }}
                    />
                  </div>
                )}
              </div>

              {error && <div className="alert alert-error">{error}</div>}
              {notice && <div className="alert alert-success">{notice}</div>}

              <div className="verify-box" style={{ marginBlock: "1rem" }}>
                <p><strong>Student:</strong> {item.student_name}</p>
                {item.student_email && <p><strong>Email:</strong> {item.student_email}</p>}
                <p><strong>Prepared:</strong> {new Date(item.created_at).toLocaleString()}</p>
                {item.checked_by_name && (
                  <p>
                    <strong>Checked by:</strong> {item.checked_by_name}{" "}
                    {item.checked_at ? `on ${new Date(item.checked_at).toLocaleString()}` : ""}
                  </p>
                )}
                <hr className="divider-line" />
                {Object.entries(item.form_data).map(([k, v]) => (
                  <p key={k} style={{ marginBlock: 4 }}>
                    <strong>{k.replace(/_/g, " ")}:</strong> {v}
                  </p>
                ))}
              </div>

              <div className="table-actions">
                <button type="button" className="btn btn-secondary btn-sm" onClick={() => window.print()}>
                  Print verification card
                </button>
                {isStaff && (
                  <>
                    <button type="button" className="btn btn-primary btn-sm" onClick={() => handleCheck("VERIFIED")}>
                      Mark VERIFIED
                    </button>
                    <button type="button" className="btn btn-danger btn-sm" onClick={() => handleCheck("REJECTED")}>
                      Mark REJECTED
                    </button>
                  </>
                )}
              </div>
            </article>
          ) : null}
        </div>
      </main>
    </>
  );
}
