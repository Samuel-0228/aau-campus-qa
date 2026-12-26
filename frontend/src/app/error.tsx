"use client";

import Link from "next/link";

export default function ErrorPage({
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <main className="page-shell">
      <div className="content-card" style={{ maxWidth: 640, margin: "4rem auto", textAlign: "center" }}>
        <h1 style={{ fontSize: "2rem", marginBottom: "0.75rem" }}>Something went wrong</h1>
        <p className="field-hint" style={{ marginBottom: "1.5rem" }}>
          We could not load this page right now. Please try again in a moment. (ችግር አጋጥሟል፤ እባክዎ እንደገና ይሞክሩ።)
        </p>
        <div style={{ display: "flex", gap: "0.75rem", justifyContent: "center", flexWrap: "wrap" }}>
          <button type="button" className="btn btn-primary" onClick={() => reset()}>
            Try again
          </button>
          <Link href="/" className="btn btn-secondary">
            Go home
          </Link>
        </div>
      </div>
    </main>
  );
}
