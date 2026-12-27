"use client";

export function QuickHubIcon({ kind }: { kind: "add_drop" | "past_exams" | "clearance" | "registration" }) {
  switch (kind) {
    case "add_drop":
      return (
        <svg width="58" height="58" viewBox="0 0 68 68" aria-hidden="true">
          <rect x="26" y="4" width="38" height="44" rx="7" fill="#FFFFFF" stroke="#111111" strokeWidth="2.4" />
          <line x1="34" y1="18" x2="56" y2="18" stroke="#A63F2E" strokeWidth="2.8" strokeLinecap="round" />
          <line x1="34" y1="28" x2="50" y2="28" stroke="#C7C4BC" strokeWidth="2.5" strokeLinecap="round" />
          <rect x="4" y="14" width="38" height="44" rx="7" fill="#111111" />
          <line x1="12" y1="28" x2="34" y2="28" stroke="#FFFFFF" strokeWidth="2.6" strokeLinecap="round" />
          <line x1="12" y1="38" x2="26" y2="38" stroke="#A1A1AA" strokeWidth="2.4" strokeLinecap="round" />
          <circle cx="48" cy="48" r="12" fill="#A63F2E" />
          <path
            d="M43 45.5 H52 M49.5 43 L52.5 45.5 L49.5 48 M53 50.5 H44 M46.5 48 L43.5 50.5 L46.5 53"
            stroke="#FFFFFF"
            strokeWidth="2"
            fill="none"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      );
    case "past_exams":
      return (
        <svg width="58" height="58" viewBox="0 0 68 68" aria-hidden="true">
          <rect x="16" y="4" width="42" height="50" rx="6" fill="#E4E2DC" stroke="#111111" strokeWidth="2" />
          <rect x="8" y="12" width="42" height="50" rx="6" fill="#FFFFFF" stroke="#111111" strokeWidth="2.4" />
          <text x="16" y="29" fontSize="11" fontWeight="900" fill="#1E4D3B">
            A+
          </text>
          <line x1="16" y1="37" x2="42" y2="37" stroke="#111111" strokeWidth="2.2" strokeLinecap="round" />
          <line x1="16" y1="45" x2="36" y2="45" stroke="#A8A59E" strokeWidth="2.2" strokeLinecap="round" />
          <line x1="16" y1="53" x2="30" y2="53" stroke="#A8A59E" strokeWidth="2.2" strokeLinecap="round" />
        </svg>
      );
    case "clearance":
      return (
        <svg width="58" height="58" viewBox="0 0 68 68" aria-hidden="true">
          <path
            d="M34 4 L43 9 L53 8 L58 17 L64 25 L61 35 L64 45 L58 53 L53 62 L43 61 L34 66 L25 61 L15 62 L10 53 L4 45 L7 35 L4 25 L10 17 L15 8 L25 9 Z"
            fill="#1E4D3B"
          />
          <circle cx="34" cy="35" r="20" fill="none" stroke="#FFFFFF" strokeWidth="2" strokeDasharray="3 2.5" />
          <path
            d="M24 35 L31 42 L45 28"
            stroke="#FFFFFF"
            strokeWidth="4"
            fill="none"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      );
    case "registration":
      return (
        <svg width="58" height="58" viewBox="0 0 68 68" aria-hidden="true">
          <rect x="6" y="10" width="54" height="48" rx="8" fill="#FFFFFF" stroke="#111111" strokeWidth="2.4" />
          <path d="M6 22 H60 V18 C60 13.6 56.4 10 52 10 H14 C9.6 10 6 13.6 6 18 Z" fill="#111111" />
          <line x1="20" y1="4" x2="20" y2="14" stroke="#111111" strokeWidth="3.2" strokeLinecap="round" />
          <line x1="46" y1="4" x2="46" y2="14" stroke="#111111" strokeWidth="3.2" strokeLinecap="round" />
          <rect x="15" y="30" width="10" height="8" rx="2" fill="#E4E2DC" />
          <rect x="29" y="30" width="10" height="8" rx="2" fill="#E4E2DC" />
          <rect x="43" y="30" width="10" height="8" rx="2" fill="#E4E2DC" />
          <rect x="15" y="42" width="10" height="8" rx="2" fill="#E4E2DC" />
          <rect x="29" y="42" width="24" height="8" rx="2" fill="#1E4D3B" />
        </svg>
      );
  }
}
