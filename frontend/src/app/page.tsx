"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import { AauGateFooter } from "@/components/AauGateFooter";
import { CourseDeptAvatar } from "@/components/CourseDeptAvatar";
import { QuickHubIcon } from "@/components/QuickHubIcons";
import { SiteHeader } from "@/components/SiteHeader";
import { apiRequest } from "@/lib/api";
import { useAuth } from "@/lib/auth";

interface QuestionSummary {
  question_id: number;
  title: string;
  body_markdown?: string;
  course_code: string | null;
  tags?: string[];
  answer_count: number;
  has_accepted: boolean;
  date_posted: string;
  author: {
    full_name: string;
    role?: string;
  };
}

interface NoticeSummary {
  notice_id: number;
  notice_type: "NOTICE" | "PROCEDURE_GUIDE";
  title: string;
  content?: string;
  department_code: string | null;
  course_code: string | null;
  is_pinned: boolean;
  created_at: string;
  created_by_name?: string;
}

interface ResourceSummary {
  resource_id: number;
  resource_type: "PAST_EXAM" | "LAB_MANUAL" | "SYLLABUS" | "NOTE";
  title: string;
  academic_year: string | null;
  semester: string | null;
  verification_status: string;
  course_code: string;
  course_name: string;
  uploaded_by_name: string;
  created_at: string;
}

interface DeadlineSummary {
  deadline_id: number;
  title: string;
  deadline_type: string;
  due_at: string;
  is_past: boolean;
  course_code: string | null;
}

interface CourseItem {
  course_id: number;
  course_code: string;
  course_name: string;
}

type FeedTab = "recent" | "unanswered" | "verified" | "popular";

type FeedEntry =
  | { kind: "resource"; sortDate: string; isSample?: boolean; data: ResourceSummary }
  | { kind: "question"; sortDate: string; isSample?: boolean; data: QuestionSummary }
  | { kind: "notice"; sortDate: string; isSample?: boolean; data: NoticeSummary };

const SAMPLE_QUESTIONS: QuestionSummary[] = [
  {
    question_id: -1,
    title: "Is the SIS registrar accepting late Add/Drop slips in person this week, or only through the student portal before Friday?",
    body_markdown: "Looking for confirmation on whether department signatures are still required on paper.",
    course_code: "ADD / DROP",
    answer_count: 6,
    has_accepted: true,
    date_posted: new Date().toISOString(),
    author: { full_name: "SIS Forum" },
  },
];

const SAMPLE_DEADLINES: DeadlineSummary[] = [
  {
    deadline_id: -1,
    title: "Add/Drop Closes",
    deadline_type: "URGENT",
    due_at: new Date(Date.now() + 4 * 86400000).toISOString(),
    is_past: false,
    course_code: null,
  },
  {
    deadline_id: -2,
    title: "Clearance Checklist",
    deadline_type: "NOTICE",
    due_at: new Date(Date.now() + 10 * 86400000).toISOString(),
    is_past: false,
    course_code: null,
  },
];

const SAMPLE_COURSES: CourseItem[] = [
  { course_id: -1, course_code: "INSY 3071", course_name: "Database Systems" },
  { course_id: -2, course_code: "INSY 2042", course_name: "Computer Networks" },
  { course_id: -3, course_code: "INSY 3082", course_name: "Software Engineering" },
];

function hasEthiopic(text: string): boolean {
  return /[\u1200-\u137F]/.test(text);
}

function formatShortDate(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleDateString("en-US", { month: "short", day: "numeric" });
}

function getInitials(name: string): string {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() || "")
    .join("");
}

const COURSE_BADGE_STYLES = [
  { bg: "#E0E7FF", fg: "#3730A3", code: "DB" },
  { bg: "#D1FAE5", fg: "#065F46", code: "NW" },
  { bg: "#FCE7F3", fg: "#9D174D", code: "SE" },
];

export default function HomePage() {
  const { locale, user } = useAuth();
  const router = useRouter();
  const isAm = locale === "am";

  const [activeTab, setActiveTab] = useState<FeedTab>("recent");
  const [composerText, setComposerText] = useState("");
  const [trackedCourses, setTrackedCourses] = useState<Record<number, boolean>>({});
  const [savedIds, setSavedIds] = useState<Record<string, boolean>>({});

  const [questions, setQuestions] = useState<QuestionSummary[]>([]);
  const [totalQuestions, setTotalQuestions] = useState<number>(0);
  const [notices, setNotices] = useState<NoticeSummary[]>([]);
  const [resources, setResources] = useState<ResourceSummary[]>([]);
  const [deadlines, setDeadlines] = useState<DeadlineSummary[]>([]);
  const [courses, setCourses] = useState<CourseItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      apiRequest<{ count?: number; results: QuestionSummary[] }>("/questions/")
        .then((data) => {
          const list = data.results || [];
          setQuestions(list);
          setTotalQuestions(typeof data.count === "number" ? data.count : list.length);
        })
        .catch(() => {
          setQuestions([]);
          setTotalQuestions(0);
        }),
      apiRequest<NoticeSummary[]>("/notices/")
        .then((list) => setNotices(list || []))
        .catch(() => setNotices([])),
      apiRequest<ResourceSummary[]>("/resources/")
        .then((list) => setResources(list || []))
        .catch(() => setResources([])),
      apiRequest<DeadlineSummary[]>("/deadlines/")
        .then((list) => setDeadlines(list || []))
        .catch(() => setDeadlines([])),
      apiRequest<CourseItem[]>("/courses/?department=IS")
        .then((list) => setCourses(list || []))
        .catch(() => setCourses([])),
    ]).finally(() => setLoading(false));
  }, []);

  const handleComposerSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const text = composerText.trim();
    if (!text) {
      router.push("/questions/ask");
      return;
    }
    router.push(`/questions?q=${encodeURIComponent(text)}`);
  };

  const toggleTrack = (courseId: number) => {
    setTrackedCourses((prev) => ({ ...prev, [courseId]: !prev[courseId] }));
  };

  const toggleSave = (key: string) => {
    setSavedIds((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const feedEntries = useMemo<FeedEntry[]>(() => {
    const displayQuestions = questions.length > 0 ? questions : SAMPLE_QUESTIONS;

    const filteredQuestions = displayQuestions.filter((q) => {
      if (activeTab === "unanswered" && q.answer_count > 0) return false;
      if (activeTab === "verified" && !q.has_accepted) return false;
      return true;
    });

    const sortedQuestions = [...filteredQuestions].sort((a, b) => {
      if (activeTab === "popular") return b.answer_count - a.answer_count;
      return new Date(b.date_posted).getTime() - new Date(a.date_posted).getTime();
    });

    const entries: FeedEntry[] = [];

    if ((activeTab === "recent" || activeTab === "verified") && resources.length > 0) {
      entries.push({
        kind: "resource",
        sortDate: resources[0].created_at,
        data: resources[0],
      });
    }

    sortedQuestions.slice(0, 4).forEach((q) => {
      entries.push({
        kind: "question",
        sortDate: q.date_posted,
        isSample: questions.length === 0,
        data: q,
      });
    });

    if ((activeTab === "recent" || activeTab === "verified") && notices.length > 0) {
      entries.push({
        kind: "notice",
        sortDate: notices[0].created_at,
        data: notices[0],
      });
    }

    return entries;
  }, [questions, notices, resources, activeTab]);

  const deadlineStories = useMemo(() => {
    const source = deadlines.length > 0 ? deadlines : SAMPLE_DEADLINES;
    const active = source.filter((d) => !d.is_past);
    return (active.length > 0 ? active : source).slice(0, 2);
  }, [deadlines]);

  const activeCoursesList = useMemo(() => {
    const source = courses.length > 0 ? courses : SAMPLE_COURSES;
    return source.slice(0, 3);
  }, [courses]);

  const quickHubs: Array<{
    label: string;
    kind: "add_drop" | "past_exams" | "clearance" | "registration";
    href: string;
  }> = [
    { label: isAm ? "Add / Drop" : "Add / Drop", kind: "add_drop", href: "/forms" },
    { label: isAm ? "ያለፉ ፈተናዎች" : "Past Exams", kind: "past_exams", href: "/resources" },
    { label: isAm ? "Clearance" : "Clearance", kind: "clearance", href: "/forms" },
    { label: isAm ? "ምዝገባ" : "Registration", kind: "registration", href: "/deadlines" },
  ];

  return (
    <div className="feed-shell-page">
      <SiteHeader />

      <main className="feed-workspace">
        <div className="feed-grid">
          {/* 1. LEFT SIDEBAR */}
          <aside className="feed-left-rail" aria-label={isAm ? "የጎን አሰሳ" : "Workspace navigation"}>
            {user ? (
              <div className="feed-identity-centered">
                <div className="feed-avatar-stack" aria-hidden="true">
                  <span className="feed-avatar-halo" />
                  <span className="feed-avatar-main">{getInitials(user.full_name)}</span>
                </div>
                <div className="feed-identity-name">{user.full_name}</div>
                <div className="feed-identity-handle">
                  {`${user.department_code || "SIS"} · ${user.year_level || user.role}`}
                </div>
              </div>
            ) : (
              <div className="feed-guest-card">
                <div className="feed-identity-name">
                  {isAm ? "AAU የካምፓስ ጥያቄና መልስ" : "AAU Campus Q&A"}
                </div>
                <div className="feed-identity-handle">
                  {isAm ? "በ@aau.edu.et ኢሜይል ይግቡ" : "Sign in with @aau.edu.et"}
                </div>
                <div className="feed-guest-actions">
                  <Link href="/login" className="feed-guest-btn-dark">
                    {isAm ? "ግባ" : "Sign in"}
                  </Link>
                  <Link href="/register" className="feed-guest-btn-light">
                    {isAm ? "ተመዝገብ" : "Register"}
                  </Link>
                </div>
              </div>
            )}

            <nav className="feed-side-nav" aria-label={isAm ? "ክፍሎች" : "Sections"}>
              <Link href="/" className="feed-side-link is-active">
                <span className="feed-side-link-left">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                    <rect x="3" y="4" width="18" height="15" rx="3" />
                  </svg>
                  <span>{isAm ? "ጥያቄዎች" : "Questions"}</span>
                </span>
                <span className="feed-count-badge">{totalQuestions}</span>
              </Link>

              <Link href="/notices" className="feed-side-link">
                <span className="feed-side-link-left">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                    <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" />
                    <path d="M13.73 21a2 2 0 0 1-3.46 0" />
                  </svg>
                  <span>{isAm ? "ማስታወቂያዎች" : "Notices"}</span>
                </span>
                <span className="feed-count-badge feed-badge-red">{notices.length}</span>
              </Link>

              <Link href="/resources" className="feed-side-link">
                <span className="feed-side-link-left">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                    <polyline points="14 2 14 8 20 8" />
                  </svg>
                  <span>{isAm ? "ያለፉ ፈተናዎች" : "Past Exams"}</span>
                </span>
                <span className="feed-count-badge feed-badge-indigo">{resources.length}</span>
              </Link>

              <Link href="/hub" className="feed-side-link">
                <span className="feed-side-link-left">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                    <rect x="3" y="3" width="7" height="7" rx="1.5" />
                    <rect x="14" y="3" width="7" height="7" rx="1.5" />
                    <rect x="14" y="14" width="7" height="7" rx="1.5" />
                    <rect x="3" y="14" width="7" height="7" rx="1.5" />
                  </svg>
                  <span>{isAm ? "ማዕከል" : "Hub"}</span>
                </span>
              </Link>

              {user && (
                <>
                  <Link href="/profile" className="feed-side-link">
                    <span className="feed-side-link-left">
                      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                        <path d="m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z" />
                      </svg>
                      <span>{isAm ? "መገለጫ" : "Profile"}</span>
                    </span>
                  </Link>

                  <Link href="/settings" className="feed-side-link">
                    <span className="feed-side-link-left">
                      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                        <circle cx="12" cy="12" r="4" />
                      </svg>
                      <span>{isAm ? "ቅንብሮች" : "Settings"}</span>
                    </span>
                  </Link>
                </>
              )}
            </nav>

            <Link href={user ? "/questions/ask" : "/register"} className="feed-ask-card">
              <span className="feed-story-pill">EN · አማ</span>
              <div className="feed-ask-card-copy">
                <span className="feed-ask-card-title">
                  {isAm ? "ጥያቄ ይጠይቁ" : "Ask a Question"}
                </span>
                <span className="feed-ask-card-sub">
                  {isAm
                    ? "በአማርኛ እና እንግሊዝኛ የተረጋገጠ መልስ"
                    : "Peer & staff-verified answers"}
                </span>
              </div>
              <span className="feed-story-btn">
                {isAm ? "ጥያቄ ጠይቅ →" : "Ask now →"}
              </span>
            </Link>
          </aside>

          {/* 2. CENTER COLUMN (Feeds) */}
          <section className="feed-center" aria-label={isAm ? "ዋና የጥያቄዎች ዝርዝር" : "Feeds"}>
            <div className="feed-header-bar">
              <h1 className="feed-center-title">{isAm ? "ምግቦች" : "Feeds"}</h1>
              <div className="feed-tabs" role="tablist" aria-label="Feed sort">
                {(
                  [
                    { id: "recent", en: "Recent", am: "የቅርብ" },
                    { id: "unanswered", en: "Unanswered", am: "ያልተመለሱ" },
                    { id: "verified", en: "Verified", am: "የተረጋገጡ" },
                    { id: "popular", en: "Popular", am: "ታዋቂ" },
                  ] as const
                ).map((tab) => (
                  <button
                    key={tab.id}
                    type="button"
                    role="tab"
                    aria-selected={activeTab === tab.id}
                    onClick={() => setActiveTab(tab.id)}
                    className={`feed-tab-link ${activeTab === tab.id ? "is-active" : ""}`}
                  >
                    {isAm ? tab.am : tab.en}
                  </button>
                ))}
              </div>
            </div>

            {loading ? (
              <div className="feed-empty-card">{isAm ? "በመጫን ላይ…" : "Loading campus feed…"}</div>
            ) : feedEntries.length === 0 ? (
              <div className="feed-empty-card">
                {isAm ? "ምንም ውጤት አልተገኘም።" : "No posts in this view yet."}
              </div>
            ) : (
              <div className="feed-cards-stack">
                {feedEntries.map((entry) => {
                  if (entry.kind === "resource") {
                    const r = entry.data;
                    const saveKey = `res-${r.resource_id}`;
                    const isSaved = Boolean(savedIds[saveKey]);
                    return (
                      <article key={saveKey} className="feed-card feed-card-blue">
                        <div className="feed-card-head">
                          <div className="feed-card-author">
                            <span className="feed-card-avatar feed-avatar-blue">
                              {getInitials(r.uploaded_by_name || "SK")}
                            </span>
                            <div>
                              <div className="feed-card-name-row">
                                <span className="feed-card-name">{r.uploaded_by_name || "SIS Archive"}</span>
                                {r.verification_status === "VERIFIED" && (
                                  <span className="feed-pill-verified">VERIFIED</span>
                                )}
                              </div>
                              <div className="feed-card-sub">
                                <span className="feed-mono-tag">{r.course_code}</span>
                                <span>·</span>
                                <span>{formatShortDate(r.created_at)}</span>
                                <span>·</span>
                                <span>EN / አማ</span>
                              </div>
                            </div>
                          </div>
                          <Link href="/resources" className="feed-card-more-dot" aria-label="Open resource">
                            ⋮
                          </Link>
                        </div>

                        <p className="feed-card-text">
                          {r.title} — {r.course_name}
                        </p>

                        <div className="feed-thumb-grid">
                          <Link href="/resources" className="feed-thumb-doc">
                            <div className="feed-thumb-doc-top">
                              {r.academic_year || r.course_code}
                            </div>
                            <div className="feed-thumb-doc-lines">
                              <span />
                              <span />
                              <span />
                            </div>
                            <div className="feed-thumb-doc-foot">
                              {r.resource_type.replace("_", " ")}
                            </div>
                          </Link>

                          <Link href="/resources" className="feed-thumb-amber">
                            <span className="feed-thumb-amber-label">{r.course_code}</span>
                            <div className="feed-thumb-diagram" aria-hidden="true">
                              <span />
                              <i />
                              <span />
                            </div>
                            <span className="feed-thumb-amber-foot">{r.course_name}</span>
                          </Link>

                          <Link href="/resources" className="feed-thumb-dark">
                            <span className="feed-thumb-dark-title">{r.course_code}</span>
                            <span className="feed-thumb-dark-sub">
                              {r.semester ? `${r.semester} · ` : ""}
                              {r.resource_type.replace("_", " ")}
                            </span>
                            <span className="feed-thumb-dark-btn">
                              {isAm ? "ክፈት" : "Open"}
                            </span>
                          </Link>
                        </div>

                        <div className="feed-card-foot">
                          <div className="feed-card-metrics">
                            <span>▲ {isAm ? "ተረጋግጧል" : "Helpful"}</span>
                            <span>💬 {r.course_code}</span>
                          </div>
                          <button
                            type="button"
                            onClick={() => toggleSave(saveKey)}
                            className={`feed-save-pill ${isSaved ? "is-saved" : ""}`}
                          >
                            {isSaved ? "★ Saved" : "★ Save"}
                          </button>
                        </div>
                      </article>
                    );
                  }

                  if (entry.kind === "notice") {
                    const n = entry.data;
                    const lang = hasEthiopic(n.title) ? "አማ" : "EN";
                    return (
                      <article key={`notice-${n.notice_id}`} className="feed-card feed-card-sage">
                        <div className="feed-card-head">
                          <div className="feed-card-author">
                            <span className="feed-card-avatar feed-avatar-icon">
                              <CourseDeptAvatar label={n.course_code || n.department_code || "SIS"} size={22} />
                            </span>
                            <div>
                              <div className="feed-card-name-row">
                                <span className="feed-card-name">
                                  {n.created_by_name || (isAm ? "የSIS አስተዳደር" : "SIS Staff")}
                                </span>
                                <span className="feed-pill-sage">
                                  {n.notice_type === "PROCEDURE_GUIDE" ? "GUIDE" : "NOTICE"}
                                </span>
                              </div>
                              <div className="feed-card-sub">
                                <span>{formatShortDate(n.created_at)}</span>
                                <span>·</span>
                                <span>{lang}</span>
                              </div>
                            </div>
                          </div>
                          <Link href="/notices" className="feed-card-more-dot" aria-label="Open notice">
                            ⋮
                          </Link>
                        </div>

                        <p className="feed-card-text">
                          <strong>{n.title}</strong>
                          {n.content ? ` — ${n.content.slice(0, 140)}${n.content.length > 140 ? "…" : ""}` : ""}
                        </p>

                        <div className="feed-card-foot">
                          <div className="feed-card-metrics">
                            <span>{n.course_code || n.department_code || "SIS"}</span>
                          </div>
                          <Link href="/notices" className="feed-card-action">
                            {isAm ? "መመሪያውን ይዩ →" : "Read notice →"}
                          </Link>
                        </div>
                      </article>
                    );
                  }

                  const q = entry.data;
                  const lang = hasEthiopic(q.title) ? "አማ" : "EN";
                  const threadHref = entry.isSample ? "/questions" : `/questions/${q.question_id}`;
                  return (
                    <article key={`q-${q.question_id}`} className="feed-card feed-card-cream">
                      <div className="feed-card-head">
                        <div className="feed-card-author">
                          <span className="feed-card-avatar feed-avatar-icon">
                            <CourseDeptAvatar label={`${q.course_code || ""} ${q.title}`} size={22} />
                          </span>
                          <div>
                            <div className="feed-card-name-row">
                              <span className="feed-card-name">{q.author.full_name}</span>
                              <span className="feed-pill-amber">
                                {q.course_code || "GENERAL"}
                              </span>
                            </div>
                            <div className="feed-card-sub">
                              <span>{formatShortDate(q.date_posted)}</span>
                              <span>·</span>
                              <span>{lang}</span>
                            </div>
                          </div>
                        </div>
                        <Link href={threadHref} className="feed-card-more-dot" aria-label="Open thread">
                          ⋮
                        </Link>
                      </div>

                      <p className="feed-card-text">
                        <Link href={threadHref} className="feed-card-q-link">
                          {q.title}
                        </Link>
                        {q.body_markdown
                          ? ` — ${q.body_markdown.slice(0, 110)}${q.body_markdown.length > 110 ? "…" : ""}`
                          : ""}
                      </p>

                      <div className="feed-card-foot">
                        <div className="feed-card-metrics">
                          <span className="feed-metric-amber">
                            ▲ {q.has_accepted ? "Verified" : "Open"}
                          </span>
                          <span>
                            💬 {q.answer_count}{" "}
                            {isAm ? "መልስ" : q.answer_count === 1 ? "Answer" : "Answers"}
                          </span>
                        </div>
                        <Link href={threadHref} className="feed-card-action">
                          {isAm ? "ክፈት →" : "Read thread →"}
                        </Link>
                      </div>
                    </article>
                  );
                })}
              </div>
            )}

            {/* Bottom Composer */}
            <form className="feed-composer" onSubmit={handleComposerSubmit}>
              <span className="feed-composer-avatar" aria-hidden="true">
                {user ? getInitials(user.full_name) : "?"}
              </span>
              <input
                type="text"
                value={composerText}
                onChange={(e) => setComposerText(e.target.value)}
                placeholder={
                  isAm
                    ? "የኮርስ ጥያቄ ይጠይቁ ወይም የኮርስ ኮድ ይጻፉ (ለምሳሌ INSY 3071)..."
                    : "Ask a course question or search by course code..."
                }
                className="feed-composer-input"
              />
              <button type="submit" className="feed-composer-btn">
                {composerText.trim() ? (isAm ? "ፈልግ" : "Search") : isAm ? "ጠይቅ" : "Ask"}
              </button>
            </form>
          </section>

          {/* 3. RIGHT SIDEBAR */}
          <aside className="feed-right-rail" aria-label={isAm ? "ቀነ-ገደቦች እና ኮርሶች" : "Deadlines and active courses"}>
            <div className="feed-rail-section">
              <div className="feed-rail-head">
                <h2 className="feed-rail-title">{isAm ? "ቀነ-ገደቦች" : "Deadlines"}</h2>
                <Link href="/deadlines" className="feed-rail-more">
                  {isAm ? "ሁሉም" : "All"}
                </Link>
              </div>
              {deadlineStories.length === 0 ? (
                <div className="feed-rail-empty">
                  {isAm ? "ምንም የተመዘገበ ቀነ-ገደብ የለም።" : "No upcoming deadlines posted."}
                </div>
              ) : (
                <div className="feed-story-grid">
                  {deadlineStories.map((d, idx) => (
                    <Link
                      key={d.deadline_id}
                      href="/deadlines"
                      className={`feed-story-card ${idx === 0 ? "feed-story-emerald" : "feed-story-coral"}`}
                    >
                      <span className="feed-story-pill">{d.deadline_type}</span>
                      <span className="feed-story-title">{d.title}</span>
                      <span className="feed-story-btn">{formatShortDate(d.due_at)}</span>
                    </Link>
                  ))}
                </div>
              )}
            </div>

            <div className="feed-rail-section">
              <div className="feed-rail-head">
                <h2 className="feed-rail-title">
                  {isAm ? "ንቁ ኮርሶች" : "Active Courses"}
                </h2>
              </div>
              {activeCoursesList.length === 0 ? (
                <div className="feed-rail-empty">
                  {isAm ? "ኮርሶች አልተጫኑም።" : "No active courses."}
                </div>
              ) : (
                <ul className="feed-course-list">
                  {activeCoursesList.map((c, idx) => {
                    const isTracked = Boolean(trackedCourses[c.course_id]);
                    const badge = COURSE_BADGE_STYLES[idx % COURSE_BADGE_STYLES.length];
                    return (
                      <li key={c.course_id} className="feed-course-row">
                        <div className="feed-course-left">
                          <span className="feed-course-circle">
                            <CourseDeptAvatar label={`${c.course_code} ${c.course_name}`} size={22} />
                          </span>
                          <div className="feed-course-info">
                            <span className="feed-course-code">{c.course_code}</span>
                            <span className="feed-course-name">{c.course_name}</span>
                          </div>
                        </div>
                        <button
                          type="button"
                          onClick={() => toggleTrack(c.course_id)}
                          className={`feed-track-btn ${isTracked ? "is-tracked" : ""}`}
                        >
                          {isTracked ? (isAm ? "ተከታትሏል" : "Tracked") : isAm ? "ተከታተል" : "Track"}
                        </button>
                      </li>
                    );
                  })}
                </ul>
              )}
            </div>

            <div className="feed-rail-section">
              <div className="feed-rail-head">
                <h2 className="feed-rail-title">{isAm ? "ፈጣን መዳረሻ" : "Quick Hubs"}</h2>
              </div>
              <div className="feed-quick-grid">
                {quickHubs.map((hub) => (
                  <Link key={hub.kind} href={hub.href} className="feed-quick-tile">
                    <QuickHubIcon kind={hub.kind} />
                    <span className="feed-quick-label">{hub.label}</span>
                  </Link>
                ))}
              </div>
            </div>
          </aside>
        </div>
      </main>

      <AauGateFooter />
    </div>
  );
}
