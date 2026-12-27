"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";

import { BrandMark } from "@/components/BrandLogo";
import { apiRequest } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { dictionaries } from "@/lib/i18n";

type IconName =
  | "questions"
  | "ask"
  | "notices"
  | "hub"
  | "alerts"
  | "profile";

function NavIcon({ name, size = 19 }: { name: IconName; size?: number }) {
  const common = {
    width: size,
    height: size,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.9,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
    "aria-hidden": true,
  };

  switch (name) {
    case "questions":
      return (
        <svg {...common}>
          <path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5Z" />
        </svg>
      );
    case "ask":
      return (
        <svg {...common}>
          <circle cx="12" cy="12" r="9" />
          <path d="M12 8v8M8 12h8" />
        </svg>
      );
    case "notices":
      return (
        <svg {...common}>
          <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" />
          <path d="M13.73 21a2 2 0 0 1-3.46 0" />
        </svg>
      );
    case "hub":
      return (
        <svg {...common}>
          <path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20" />
        </svg>
      );
    case "alerts":
      return (
        <svg {...common}>
          <path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z" />
        </svg>
      );
    case "profile":
      return (
        <svg {...common}>
          <circle cx="12" cy="8" r="4" />
          <path d="M4 20a8 8 0 0 1 16 0" />
        </svg>
      );
  }
}

interface DockItem {
  id: string;
  href: string;
  label: string;
  icon: IconName;
  badge?: number;
  matches: (p: string) => boolean;
}

const HUB_PATHS = ["/hub", "/experiences", "/resources", "/forms", "/deadlines", "/planner"];
let lastDockTabId: string | null = null;

export function SiteHeader() {
  const { user, locale, toggleLocale, signOut } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const t = dictionaries[locale];
  const isAm = locale === "am";
  const [unreadCount, setUnreadCount] = useState(0);
  const [capsuleQuery, setCapsuleQuery] = useState("");
  const searchInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (!user) {
      setUnreadCount(0);
      return;
    }
    apiRequest<{ unread_count: number }>("/notifications/")
      .then((res) => setUnreadCount(res.unread_count || 0))
      .catch(() => {});
  }, [user, pathname]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        searchInputRef.current?.focus();
        searchInputRef.current?.select();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const handleCapsuleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const q = capsuleQuery.trim();
    router.push(q ? `/questions?q=${encodeURIComponent(q)}` : "/questions");
  };

  const handleSignOut = async () => {
    await signOut();
    router.push("/");
  };

  const isAdmin = user?.role === "DEPT_ADMIN" || user?.role === "SYSTEM_ADMIN";
  const isTopLevelTab =
    pathname === "/" ||
    pathname === "/questions" ||
    pathname === "/hub" ||
    pathname === "/notices" ||
    pathname === "/notifications" ||
    pathname === "/profile";

  const mobileTitle = pathname.startsWith("/questions/ask")
    ? isAm
      ? "ጥያቄ ጠይቅ"
      : "Ask Question"
    : pathname.startsWith("/questions/")
    ? isAm
      ? "የጥያቄ ዝርዝር"
      : "Question"
    : pathname.startsWith("/questions")
    ? isAm
      ? "ጥያቄዎች"
      : "Questions"
    : pathname.startsWith("/notices")
    ? isAm
      ? "ማስታወቂያዎች"
      : "Notices"
    : pathname.startsWith("/experiences")
    ? isAm
      ? "ልምዶች"
      : "Experiences"
    : pathname.startsWith("/resources")
    ? isAm
      ? "መርጃዎች"
      : "Resources"
    : pathname.startsWith("/forms")
    ? isAm
      ? "ቅጾች"
      : "Guided Forms"
    : pathname.startsWith("/deadlines")
    ? isAm
      ? "ቀነ-ገደቦች"
      : "Deadlines"
    : pathname.startsWith("/planner")
    ? isAm
      ? "ቅድመ-ሁኔታ እቅድ"
      : "Planner"
    : pathname.startsWith("/hub")
    ? isAm
      ? "ማዕከል"
      : "Academic Hub"
    : pathname.startsWith("/notifications")
    ? isAm
      ? "ማሳወቂያዎች"
      : "Alerts"
    : pathname.startsWith("/profile")
    ? isAm
      ? "መገለጫ"
      : "Profile"
    : pathname.startsWith("/settings")
    ? isAm
      ? "ቅንብሮች"
      : "Settings"
    : pathname.startsWith("/admin")
    ? isAm
      ? "አስተዳደር"
      : "Admin"
    : isAm
    ? "AAU ጥያቄና መልስ"
    : "AAU Q&A";

  const mobileDockItems = useMemo<DockItem[]>(() => {
    return [
      {
        id: "questions",
        href: "/questions",
        label: isAm ? "ጥያቄ" : "Questions",
        icon: "questions",
        matches: (p) => p === "/" || (p.startsWith("/questions") && p !== "/questions/ask"),
      },
      {
        id: "hub",
        href: "/hub",
        label: isAm ? "ማዕከል" : "Hub",
        icon: "hub",
        matches: (p) => HUB_PATHS.some((h) => p.startsWith(h)),
      },
      {
        id: "ask",
        href: "/questions/ask",
        label: isAm ? "ጠይቅ" : "Ask",
        icon: "ask",
        matches: (p) => p === "/questions/ask",
      },
      {
        id: "alerts",
        href: user ? "/notifications" : "/notices",
        label: user ? (isAm ? "ማሳወቂያ" : "Alerts") : (isAm ? "ማስታወቂያ" : "Notices"),
        icon: user ? "alerts" : "notices",
        badge: user ? unreadCount : undefined,
        matches: (p) => (user ? p.startsWith("/notifications") : p.startsWith("/notices")),
      },
      {
        id: "profile",
        href: user ? "/profile" : "/login",
        label: user ? (isAm ? "መገለጫ" : "Profile") : (isAm ? "ግባ" : "Sign in"),
        icon: "profile",
        matches: (p) =>
          p.startsWith("/profile") ||
          p.startsWith("/login") ||
          p.startsWith("/register") ||
          p.startsWith("/settings"),
      },
    ];
  }, [isAm, user, unreadCount]);

  const currentDockId = useMemo(() => {
    const found = mobileDockItems.find((item) => item.matches(pathname));
    return found?.id ?? null;
  }, [mobileDockItems, pathname]);

  const [renderedDockId, setRenderedDockId] = useState<string | null>(
    () => lastDockTabId ?? currentDockId
  );

  useEffect(() => {
    if (renderedDockId !== currentDockId) {
      const raf = requestAnimationFrame(() => {
        setRenderedDockId(currentDockId);
        lastDockTabId = currentDockId;
      });
      return () => cancelAnimationFrame(raf);
    }
    lastDockTabId = currentDockId;
  }, [currentDockId, renderedDockId]);

  return (
    <>
      {/* ================================================================
          FLOATING CAPSULE NAVBAR (Command-Dock Style)
          ================================================================ */}
      <header className="capsule-nav-wrap">
        <div className="capsule-nav-bar">
          {/* Centered floating capsule */}
          <div className="capsule-dock">
            <Link
              href="/"
              className="capsule-brand"
              aria-label={isAm ? "AAU ጥያቄና መልስ" : "AAU Q&A"}
            >
              <span className="capsule-brand-mark">
                <BrandMark size={17} />
              </span>
              <span className="capsule-wordmark">
                {isAm ? "AAU ጥያቄ" : "AAU Q&A"}
              </span>
            </Link>

            <span className="capsule-divider" aria-hidden="true" />

            {isAdmin && (
              <nav className="capsule-links" aria-label="Primary">
                <Link
                  href={user?.role === "SYSTEM_ADMIN" ? "/admin/users" : "/admin/moderation"}
                  className={`capsule-link ${pathname.startsWith("/admin") ? "is-active" : ""}`}
                >
                  {isAm ? "አስተዳደር" : "Admin"}
                </Link>
              </nav>
            )}

            <form
              className="capsule-search-trigger"
              onSubmit={handleCapsuleSearch}
              role="search"
              aria-label={isAm ? "ጥያቄዎችን ፈልግ" : "Search questions"}
            >
              <button
                type="submit"
                className="capsule-search-icon-btn"
                aria-label={isAm ? "ፈልግ" : "Search"}
              >
                <svg
                  width="14"
                  height="14"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <circle cx="11" cy="11" r="8" />
                  <path d="m21 21-4.3-4.3" />
                </svg>
              </button>
              <input
                ref={searchInputRef}
                type="search"
                value={capsuleQuery}
                onChange={(e) => setCapsuleQuery(e.target.value)}
                placeholder={isAm ? "INSY, Add/Drop ፈልግ..." : "Search INSY, Add/Drop..."}
                className="capsule-search-input"
              />
              <kbd className="capsule-kbd">⌘K</kbd>
            </form>

            <div className="capsule-lang-seg" role="group" aria-label={t.nav.langToggleLabel}>
              <button
                type="button"
                onClick={() => {
                  if (isAm) toggleLocale();
                }}
                className={`capsule-lang-opt ${!isAm ? "is-active" : ""}`}
              >
                EN
              </button>
              <button
                type="button"
                onClick={() => {
                  if (!isAm) toggleLocale();
                }}
                className={`capsule-lang-opt ${isAm ? "is-active" : ""}`}
              >
                አማ
              </button>
            </div>

            <Link href="/questions/ask" className="capsule-ask-btn">
              {isAm ? "ጠይቅ" : "Ask"}
            </Link>

            <span className="capsule-divider" aria-hidden="true" />

            <div className="capsule-auth-inline">
              {user ? (
                <>
                  <Link
                    href="/notifications"
                    className="capsule-notif-link"
                    aria-label={isAm ? "ማሳወቂያዎች" : "Notifications"}
                  >
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                      <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" />
                      <path d="M13.73 21a2 2 0 0 1-3.46 0" />
                    </svg>
                    {unreadCount > 0 && <span className="capsule-notif-dot" />}
                  </Link>
                  <Link href="/profile" className="capsule-avatar-btn" title={user.full_name}>
                    {user.full_name
                      .split(/\s+/)
                      .slice(0, 2)
                      .map((p) => p[0]?.toUpperCase() || "")
                      .join("")}
                  </Link>
                  <button type="button" onClick={handleSignOut} className="capsule-signin-link">
                    {isAm ? "ውጣ" : "Sign out"}
                  </button>
                </>
              ) : (
                <>
                  <Link href="/login" className="capsule-signin-link">
                    {t.nav.signIn}
                  </Link>
                  <Link href="/register" className="capsule-register-btn">
                    {isAm ? "ተመዝገብ" : "Register"}
                  </Link>
                </>
              )}
            </div>
          </div>
        </div>
      </header>

      {/* ================================================================
          MOBILE / PWA: Floating Expanding Active Pill Bottom Dock
          ================================================================ */}
      <nav className="mobile-pill-dock" aria-label="Mobile navigation">
        <div className="mobile-pill-dock-inner">
          {mobileDockItems.map((item) => {
            const active = item.id === renderedDockId;
            return (
              <Link
                key={item.id}
                href={item.href}
                className={`mobile-dock-tab ${active ? "is-active" : ""}`}
                aria-current={active ? "page" : undefined}
              >
                <span className="mobile-dock-icon">
                  <NavIcon name={item.icon} size={19} />
                  {item.badge && item.badge > 0 ? (
                    <span className="mobile-dock-dot" />
                  ) : null}
                </span>
                <span className="mobile-dock-label">{item.label}</span>
              </Link>
            );
          })}
        </div>
      </nav>
    </>
  );
}
