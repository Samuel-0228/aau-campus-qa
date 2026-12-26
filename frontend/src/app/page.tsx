"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { SiteHeader } from "@/components/SiteHeader";
import { useAuth } from "@/lib/auth";
import { dictionaries } from "@/lib/i18n";

interface HealthPayload {
  status: string;
  timezone?: string;
  server_time?: string;
  database?: {
    status: string;
    extensions?: string[];
  };
}

export default function HomePage() {
  const { locale, user } = useAuth();
  const isAm = locale === "am";
  const [health, setHealth] = useState<HealthPayload | null>(null);
  const [healthState, setHealthState] = useState<"loading" | "ok" | "error">("loading");

  const t = dictionaries[locale];

  useEffect(() => {
    const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000/api/v1";
    let cancelled = false;

    fetch(`${apiBase}/health/`)
      .then(async (res) => {
        const data = (await res.json()) as HealthPayload;
        if (!cancelled) {
          setHealth(data);
          setHealthState(res.ok && data.status === "ok" ? "ok" : "error");
        }
      })
      .catch(() => {
        if (!cancelled) {
          setHealth(null);
          setHealthState("error");
        }
      });

    return () => {
      cancelled = true;
    };
  }, []);

  const hubCards = [
    {
      href: "/experiences",
      title: isAm ? "የልምድ ማከማቻ" : "Experience Bank",
      body: isAm
        ? "ከቀድሞ ተማሪዎች የጥናት እና የፈተና ምክሮች።"
        : "Senior tips on exams, labs, and capstone projects organized by course.",
      cta: isAm ? "ክፈት →" : "Explore →",
    },
    {
      href: "/resources",
      title: isAm ? "የኮርስ መርጃዎች" : "Course Resources",
      body: isAm
        ? "በሰራተኞች የተረጋገጡ ፈተናዎች እና ማኑዋሎች።"
        : "Verified past exams, lab manuals, syllabi, and versioned study notes.",
      cta: isAm ? "ክፈት →" : "Browse →",
    },
    {
      href: "/forms",
      title: isAm ? "መመሪያ ቅጾች" : "Guided Forms & QR",
      body: isAm
        ? "በUUID እና QR ኮድ የሚረጋገጡ ቅጾች።"
        : "Standardized Add/Drop and Clearance slips with opaque QR verification.",
      cta: isAm ? "ክፈት →" : "Prepare →",
    },
    {
      href: "/deadlines",
      title: isAm ? "ቀነ-ገደቦች" : "Academic Deadlines",
      body: isAm
        ? "የውስጥ እና የቴሌግራም ማስታወሻዎች።"
        : "Registration, Add/Drop, and exam dates with automatic reminder shifting.",
      cta: isAm ? "ክፈት →" : "View dates →",
    },
    {
      href: "/planner",
      title: isAm ? "ቅድመ-ሁኔታ እቅድ" : "Prerequisite Planner",
      body: isAm
        ? "የኮርስ ትስስር እና የመጣል ማስጠንቀቂያ።"
        : "Tiered prerequisite map with missing-course checks and drop impact alerts.",
      cta: isAm ? "ክፈት →" : "Plan semester →",
    },
    {
      href: "/notices",
      title: isAm ? "ይፋዊ ማስታወቂያዎች" : "Official Notices",
      body: isAm
        ? "በክፍሉ የተሰኩ ወቅታዊ መመሪያዎች።"
        : "Pinned procedural announcements and guides maintained by AAU staff.",
      cta: isAm ? "ክፈት →" : "Read notices →",
    },
  ];

  return (
    <>
      <SiteHeader />

      <main>
        {/* Tile 1: Light Pure White Hero */}
        <section className="tile tile-light">
          <div className="container">
            <p className="tile-eyebrow">{t.hero.eyebrow}</p>
            <h1 className="tile-hero-title">{t.hero.title}</h1>
            <p className="tile-lead">{t.hero.subtitle}</p>
            <div className="tile-cta-row">
              <Link href="/questions" className="btn btn-primary">
                {t.hero.primaryCta}
              </Link>
              <Link href={user ? "/questions/ask" : "/register"} className="btn btn-secondary">
                {user
                  ? isAm
                    ? "ጥያቄ ጠይቅ"
                    : "Ask a question"
                  : isAm
                  ? "መለያ ይፍጠሩ"
                  : "Create @aau.edu.et account"}
              </Link>
            </div>

            {/* Single-shadow pedestal showcase */}
            <aside id="status" className="showcase-frame" aria-label={t.systemCard.title}>
              <div className="showcase-header">
                <div>
                  <h2 className="showcase-title">
                    {isAm ? "የስርዓቱ ወቅታዊ ሁኔታ" : "Live Platform Status"}
                  </h2>
                  <p className="showcase-sub">
                    Django REST Framework · PostgreSQL 19 (pgvector) · Next.js 15 PWA
                  </p>
                </div>
                <span
                  className={`status-dot ${
                    healthState === "ok" ? "is-ok" : healthState === "error" ? "is-error" : ""
                  }`}
                >
                  {healthState === "loading"
                    ? t.systemCard.checking
                    : healthState === "ok"
                    ? t.systemCard.connected
                    : t.systemCard.unavailable}
                </span>
              </div>

              <pre className="code-panel">
                <code>
                  <span className="code-key">GET</span> /api/v1/health/{"\n"}
                  {"{\n"}
                  {"  "}
                  <span className="code-key">&quot;status&quot;</span>:{" "}
                  <span className="code-val">&quot;{health?.status ?? "offline"}&quot;</span>,{"\n"}
                  {"  "}
                  <span className="code-key">&quot;database&quot;</span>:{" "}
                  <span className="code-val">
                    &quot;{health?.database?.status ?? "disconnected"}&quot;
                  </span>
                  ,{"\n"}
                  {"  "}
                  <span className="code-key">&quot;extensions&quot;</span>:{" "}
                  {JSON.stringify(
                    health?.database?.extensions ?? ["vector", "pg_trgm", "pgcrypto"]
                  )}
                  {"\n}"}
                </code>
              </pre>

              <div className="dark-meta-grid">
                <div className="dark-meta-item">
                  <span className="dark-meta-label">{t.systemCard.timezoneLabel}</span>
                  <span className="dark-meta-value">
                    {health?.timezone ?? "Africa/Addis_Ababa"}
                  </span>
                </div>
                <div className="dark-meta-item">
                  <span className="dark-meta-label">{t.systemCard.extensionsLabel}</span>
                  <span className="dark-meta-value">
                    {health?.database?.extensions?.length
                      ? `${health.database.extensions.length} / 3`
                      : "pgvector"}
                  </span>
                </div>
                <div className="dark-meta-item">
                  <span className="dark-meta-label">{t.systemCard.schemaLabel}</span>
                  <span className="dark-meta-value">{t.systemCard.schemaValue}</span>
                </div>
              </div>

              {healthState === "error" && <p className="dark-hint">{t.systemCard.hint}</p>}
            </aside>
          </div>
        </section>

        {/* Tile 2: Dark Tile 1 (#272729) — Verified Guidance */}
        <section className="tile tile-dark-1">
          <div className="container">
            <p className="tile-eyebrow">{t.features.items[0].tag}</p>
            <h2 className="tile-title">{t.features.items[0].title}</h2>
            <p className="tile-lead-airy">{t.features.items[0].body}</p>
            <div className="tile-cta-row" style={{ marginBlockEnd: 0 }}>
              <Link href="/questions" className="btn btn-primary">
                {isAm ? "መልሶችን ይመልከቱ" : "Browse answers"}
              </Link>
              <Link href="/notices" className="text-link-on-dark">
                {isAm ? "ይፋዊ ማስታወቂያዎች ›" : "Official notices ›"}
              </Link>
            </div>
          </div>
        </section>

        {/* Tile 3: Parchment (#f5f5f7) — Bilingual Search */}
        <section className="tile tile-parchment">
          <div className="container">
            <p className="tile-eyebrow">{t.features.items[1].tag}</p>
            <h2 className="tile-title">{t.features.items[1].title}</h2>
            <p className="tile-lead-airy">{t.features.items[1].body}</p>
            <div className="tile-cta-row" style={{ marginBlockEnd: 0 }}>
              <Link href="/questions" className="btn btn-primary">
                {isAm ? "በአማርኛ እና እንግሊዝኛ ፈልግ" : "Search bilingual FAQs"}
              </Link>
              <Link href="/questions/ask" className="btn btn-secondary">
                {isAm ? "ጥያቄ ጠይቅ" : "Check duplicates"}
              </Link>
            </div>
          </div>
        </section>

        {/* Tile 4: Dark Tile 2 (#2a2a2c) — Fair Reputation */}
        <section className="tile tile-dark-2">
          <div className="container">
            <p className="tile-eyebrow">{t.features.items[2].tag}</p>
            <h2 className="tile-title">{t.features.items[2].title}</h2>
            <p className="tile-lead-airy">{t.features.items[2].body}</p>
            <div className="tile-cta-row" style={{ marginBlockEnd: 0 }}>
              <Link href="/profile" className="btn btn-primary">
                {isAm ? "የዝና መገለጫ" : "View reputation"}
              </Link>
              <Link href="/hub" className="text-link-on-dark">
                {isAm ? "የካምፓስ ማዕከል ›" : "Open Academic Hub ›"}
              </Link>
            </div>
          </div>
        </section>

        {/* Tile 5: Pure White Utility Card Grid */}
        <section className="tile tile-light">
          <div className="container-wide">
            <p className="tile-eyebrow">ACADEMIC HUB</p>
            <h2 className="tile-title" style={{ marginBlockEnd: 32 }}>
              {isAm ? "ሁሉም የካምፓስ መሳሪያዎች" : "Everything for the semester."}
            </h2>
            <div className="utility-grid">
              {hubCards.map((card) => (
                <article key={card.href} className="store-utility-card">
                  <div>
                    <h3>{card.title}</h3>
                    <p style={{ marginBlockStart: 8 }}>{card.body}</p>
                  </div>
                  <div>
                    <Link href={card.href} className="text-link-coral">
                      {card.cta}
                    </Link>
                  </div>
                </article>
              ))}
            </div>
          </div>
        </section>
      </main>

      {/* Footer — Parchment #f5f5f7, dense 2.41 link leading */}
      <footer className="site-footer">
        <div className="container">
          <div className="footer-grid">
            <div>
              <div className="footer-brand">{t.brand}</div>
              <p className="footer-desc">{t.footer.description}</p>
            </div>
            {t.footer.cols.map((col) => (
              <div key={col.title}>
                <h3 className="footer-col-title">{col.title}</h3>
                <ul className="footer-list">
                  {col.links.map((label) => (
                    <li key={label}>{label}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
          <div className="footer-bottom">
            {isAm
              ? "አዲስ አበባ ዩኒቨርሲቲ · የኢንፎርሜሽን ሳይንስ ትምህርት ቤት · Apple Design Trial"
              : "Addis Ababa University · School of Information Science · All 9 phases implemented"}
          </div>
        </div>
      </footer>
    </>
  );
}
