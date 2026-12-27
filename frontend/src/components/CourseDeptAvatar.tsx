"use client";

interface CourseDeptAvatarProps {
  label: string;
  size?: number;
}

/**
 * Renders a topic-expressive SVG icon for a department, course, or campus office.
 */
export function CourseDeptAvatar({ label, size = 18 }: CourseDeptAvatarProps) {
  const key = label.toLowerCase();
  const common = {
    width: size,
    height: size,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 2,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
    "aria-hidden": true,
  };

  if (key.includes("database") || key.includes("data") || key.includes("3071")) {
    return (
      <svg {...common}>
        <ellipse cx="12" cy="5" rx="8" ry="3" />
        <path d="M4 5v14c0 1.66 3.58 3 8 3s8-1.34 8-3V5" />
        <path d="M4 12c0 1.66 3.58 3 8 3s8-1.34 8-3" />
      </svg>
    );
  }

  if (key.includes("network") || key.includes("2042") || key.includes("security")) {
    return (
      <svg {...common}>
        <circle cx="12" cy="5" r="2.5" />
        <circle cx="5" cy="18" r="2.5" />
        <circle cx="19" cy="18" r="2.5" />
        <path d="M10.5 7.2 6.5 15.8" />
        <path d="M13.5 7.2 17.5 15.8" />
        <path d="M7.5 18h9" />
      </svg>
    );
  }

  if (key.includes("software") || key.includes("3082") || key.includes("web") || key.includes("prog")) {
    return (
      <svg {...common}>
        <polyline points="16 18 22 12 16 6" />
        <polyline points="8 6 2 12 8 18" />
      </svg>
    );
  }

  if (key.includes("add") || key.includes("drop") || key.includes("clearance") || key.includes("registrar")) {
    return (
      <svg {...common}>
        <path d="M9 5H7a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-2" />
        <rect x="9" y="3" width="6" height="4" rx="1" />
        <path d="m9 14 2 2 4-4" />
      </svg>
    );
  }

  return (
    <svg {...common}>
      <path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z" />
      <path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z" />
    </svg>
  );
}
