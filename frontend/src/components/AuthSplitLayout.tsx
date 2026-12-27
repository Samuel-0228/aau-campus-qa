"use client";

import type { ReactNode } from "react";

import { SiteHeader } from "@/components/SiteHeader";
import { useAuth } from "@/lib/auth";

interface AuthSplitLayoutProps {
  children: ReactNode;
  wide?: boolean;
}

/**
 * Split-screen auth shell pairing the form panel with the AAU Sidist Kilo campus photograph.
 */
export function AuthSplitLayout({ children, wide = false }: AuthSplitLayoutProps) {
  const { locale } = useAuth();
  const isAm = locale === "am";

  return (
    <>
      <SiteHeader />
      <main className="auth-shell">
        <div className={`auth-split ${wide ? "auth-split-wide" : ""}`}>
          <section className="auth-split-form">
            <div className={`auth-form-inner ${wide ? "auth-form-inner-wide" : ""}`}>
              {children}
            </div>
          </section>

          <aside className="auth-split-media" aria-label={isAm ? "የአዲስ አበባ ዩኒቨርሲቲ ካምፓስ" : "Addis Ababa University Campus"}>
            <img
              src="/aau-campus.jpeg"
              alt={isAm ? "የአዲስ አበባ ዩኒቨርሲቲ ካምፓስ" : "Addis Ababa University Campus"}
              className="auth-split-img"
            />
            <div className="auth-split-scrim" aria-hidden="true" />
            <div className="auth-split-caption">
              <span className="auth-split-eyebrow">
                {isAm ? "ስድስት ኪሎ ካምፓስ · አዲስ አበባ" : "Sidist Kilo Campus · Addis Ababa"}
              </span>
              <p className="auth-split-quote">
                {isAm
                  ? "ለኢንፎርሜሽን ሳይንስ ትምህርት ቤት የአካዳሚክ ጥያቄና መልስ መድረክ"
                  : "Verified academic Q&A for the School of Information Science"}
              </p>
            </div>
          </aside>
        </div>
      </main>
    </>
  );
}
