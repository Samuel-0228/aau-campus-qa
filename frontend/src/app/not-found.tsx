import Link from "next/link";

import { SiteHeader } from "@/components/SiteHeader";

export default function NotFound() {
  return (
    <>
      <SiteHeader />
      <main className="page-shell">
        <div className="content-card" style={{ maxWidth: 640, margin: "4rem auto", textAlign: "center" }}>
          <h1 style={{ fontSize: "2.25rem", marginBottom: "0.75rem" }}>Page not found</h1>
          <p className="field-hint" style={{ marginBottom: "1.5rem" }}>
            The page you requested does not exist or has moved. (ገጹ አልተገኘም።)
          </p>
          <div style={{ display: "flex", gap: "0.75rem", justifyContent: "center", flexWrap: "wrap" }}>
            <Link href="/questions" className="btn btn-primary">
              Browse questions
            </Link>
            <Link href="/" className="btn btn-secondary">
              Go home
            </Link>
          </div>
        </div>
      </main>
    </>
  );
}
