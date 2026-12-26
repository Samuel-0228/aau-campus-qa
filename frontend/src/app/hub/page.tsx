"use client";

import Link from "next/link";

import { SiteHeader } from "@/components/SiteHeader";
import { useAuth } from "@/lib/auth";

export default function CampusHubPage() {
  const { locale } = useAuth();
  const isAm = locale === "am";

  const modules = [
    {
      href: "/experiences",
      badge: "FR-25 · FR-26",
      title: isAm ? "የተማሪዎች ልምድ ማከማቻ" : "Experience Memory Bank",
      body: isAm
        ? "ከቀድሞ ተማሪዎች የፈተና፣ የላብ እና የፕሮጀክት ምክሮችን በኮርስ ይፈልጉና ያጋሩ።"
        : "Browse and upvote course study tips, lab lessons, exam prep strategies, and project advice from senior IS students.",
      cta: isAm ? "ልምዶችን ይመልከቱ" : "Open experiences →",
    },
    {
      href: "/resources",
      badge: "FR-33 · FR-35",
      title: isAm ? "የኮርስ መርጃዎች እና ፈተናዎች" : "Course Resource Repository",
      body: isAm
        ? "ያለፉ ፈተናዎችን፣ የላብ ማኑዋሎችንና ሲላበሶችን በሰራተኞች ማረጋገጫ ያውርዱ ወይም ይስቀሉ።"
        : "Upload and download staff-verified past exams, lab manuals, syllabi, and versioned study notes (PDF/DOCX/image ≤5 MB).",
      cta: isAm ? "መርጃዎችን ይክፈቱ" : "Open resources →",
    },
    {
      href: "/forms",
      badge: "FR-30 · FR-32",
      title: isAm ? "መመሪያ ቅጾች እና ማረጋገጫ" : "Guided Forms & Verification",
      body: isAm
        ? "የአድ/ድሮፕ፣ ክሊራንስና ሜካፕ ቅጾችን አዘጋጅተው ልዩ የማረጋገጫ UUID ኮድ ያግኙ።"
        : "Prepare guided Add/Drop, Clearance, Makeup Exam, and Waiver slips with printable UUID verification links for staff.",
      cta: isAm ? "ቅጾችን ይክፈቱ" : "Open guided forms →",
    },
    {
      href: "/deadlines",
      badge: "FR-36 · FR-37",
      title: isAm ? "የትምህርት ቀነ-ገደቦች እና ማስታወሻ" : "Academic Deadlines & Reminders",
      body: isAm
        ? "የሚመጡ ቀነ-ገደቦችን ይመልከቱ እና የውስጥ መልዕክት ወይም ቴሌግራም ማስታወሻ ይምረጡ።"
        : "Track department and course deadlines with countdown badges and schedule in-app or Telegram reminders.",
      cta: isAm ? "ቀነ-ገደቦችን ይመልከቱ" : "Open deadlines →",
    },
    {
      href: "/planner",
      badge: "FR-38",
      title: isAm ? "ቅድመ-ሁኔታ እና ሴሚስተር እቅድ" : "Prerequisite Visualizer & Planner",
      body: isAm
        ? "የኮርስ ቅድመ-ሁኔታ ትስስሮችን በደረጃ ይመልከቱ፣ ያጠናቀቁትን ምልክት ያድርጉና ብቁነትዎን ያረጋግጡ።"
        : "Explore tiered IS prerequisite chains, track completed and planned courses, and detect missing prerequisites automatically.",
      cta: isAm ? "እቅድ አውጪውን ይክፈቱ" : "Open planner →",
    },
  ];

  return (
    <>
      <SiteHeader />
      <main className="page-shell">
        <div className="container">
          <div style={{ maxInlineSize: 960, marginInline: "auto" }}>
            <span className="badge-pill badge-pill-accent">PHASE 8 · CAMPUS MODULES</span>
            <h1 className="page-title" style={{ marginBlockStart: 12 }}>
              {isAm ? "የካምፓስ መሳሪያዎች ማዕከል" : "Academic Hub"}
            </h1>
            <p className="page-subtitle">
              {isAm
                ? "ለአዲስ አበባ ዩኒቨርሲቲ የኢንፎርሜሽን ሳይንስ ተማሪዎች እና ሰራተኞች የተዘጋጁ 5 ተጨማሪ ሞጁሎች።"
                : "Five integrated academic workflow modules supporting the AAU School of Information Science pilot."}
            </p>

            <div className="inline-grid-2" style={{ gap: "1rem" }}>
              {modules.map((m) => (
                <article
                  key={m.href}
                  className="thread-section"
                  style={{ marginBlockEnd: 0, display: "flex", flexDirection: "column", justifyContent: "space-between" }}
                >
                  <div>
                    <span className="badge-pill">{m.badge}</span>
                    <h2 className="feature-card-title" style={{ marginBlockStart: 12, marginBlockEnd: 8 }}>
                      {m.title}
                    </h2>
                    <p className="field-hint" style={{ fontSize: "0.9375rem", lineHeight: 1.55, marginBlockEnd: "1rem" }}>
                      {m.body}
                    </p>
                  </div>
                  <div>
                    <Link href={m.href} className="btn btn-primary btn-sm">
                      {m.cta}
                    </Link>
                  </div>
                </article>
              ))}
            </div>
          </div>
        </div>
      </main>
    </>
  );
}
