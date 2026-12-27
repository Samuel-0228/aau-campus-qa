"use client";

import Link from "next/link";

import { BrandMark } from "@/components/BrandLogo";
import { useAuth } from "@/lib/auth";
import { dictionaries } from "@/lib/i18n";

export function AauGateFooter() {
  const { locale } = useAuth();
  const isAm = locale === "am";
  const t = dictionaries[locale];

  const columns = [
    {
      title: isAm ? "መድረክ" : "Forum",
      items: [
        { label: isAm ? "ጥያቄዎች" : "Questions", href: "/questions" },
        { label: isAm ? "ጥያቄ ጠይቅ" : "Ask a question", href: "/questions/ask" },
        { label: isAm ? "ይፋዊ ማስታወቂያዎች" : "Official Notices", href: "/notices" },
        { label: isAm ? "የልምድ ማከማቻ" : "Experience Bank", href: "/experiences" },
      ],
    },
    {
      title: isAm ? "ትምህርት" : "Academics",
      items: [
        { label: isAm ? "የኮርስ መርጃዎች" : "Course Resources", href: "/resources" },
        { label: isAm ? "መመሪያ ቅጾች" : "Guided Forms", href: "/forms" },
        { label: isAm ? "ቀነ-ገደቦች" : "Deadlines", href: "/deadlines" },
        { label: isAm ? "ቅድመ-ሁኔታዎች" : "Prerequisites", href: "/planner" },
      ],
    },
    {
      title: isAm ? "መለያ" : "Account",
      items: [
        { label: isAm ? "በAAU ኢሜይል ይመዝገቡ" : "Sign up with AAU email", href: "/register" },
        { label: isAm ? "ግባ" : "Sign in", href: "/login" },
        { label: isAm ? "መገለጫ" : "Profile", href: "/profile" },
        { label: isAm ? "ቅንብሮች እና ቴሌግራም" : "Settings & Telegram", href: "/settings" },
      ],
    },
  ];

  return (
    <footer className="aau-gate-footer" aria-label="Site footer">
      {/* Unified AAU Sidist Kilo Main Gate Silhouette & Footer Surface */}
      <div className="aau-gate-silhouette" aria-hidden="true">
        <svg
          viewBox="0 0 1440 360"
          xmlns="http://www.w3.org/2000/svg"
          preserveAspectRatio="xMidYMax slice"
          className="aau-gate-svg"
        >
          <g fill="currentColor" fillRule="evenodd">
            {/* Center flagpole spire */}
            <rect x="718" y="6" width="4" height="92" />
            <circle cx="720" cy="96" r="5" />

            {/* Left Lion of Judah (facing right toward the center crest) */}
            <path d="M 556,142 L 556,136 Q 548,128 548,116 Q 548,104 558,100 Q 562,102 558,108 Q 555,114 559,122 L 566,132 Q 572,118 584,114 L 598,110 Q 604,96 614,88 Q 624,80 636,84 Q 644,88 646,96 L 652,100 Q 654,106 648,108 L 642,108 Q 644,116 638,124 L 650,122 Q 658,120 662,126 L 656,130 L 644,132 L 634,142 L 626,142 L 630,130 Q 624,132 616,130 Q 602,130 594,132 L 584,142 L 574,142 L 578,132 Q 570,134 566,142 Z" />

            {/* Right Lion of Judah (mirrored, facing left toward the center crest) */}
            <path d="M 884,142 L 884,136 Q 892,128 892,116 Q 892,104 882,100 Q 878,102 882,108 Q 885,114 881,122 L 874,132 Q 868,118 856,114 L 842,110 Q 836,96 826,88 Q 816,80 804,84 Q 796,88 794,96 L 788,100 Q 786,106 792,108 L 798,108 Q 796,116 802,124 L 790,122 Q 782,120 778,126 L 784,130 L 796,132 L 806,142 L 814,142 L 810,130 Q 816,132 824,130 Q 838,130 846,132 L 856,142 L 866,142 L 862,132 Q 870,134 874,142 Z" />

            {/* Left & Right Tower Lanterns with domed caps */}
            <g>
              <rect x="336" y="114" width="8" height="22" />
              <polygon points="326,114 354,114 350,94 330,94" />
              <path d="M 328,94 Q 340,80 352,94 Z" />
            </g>
            <g>
              <rect x="1096" y="114" width="8" height="22" />
              <polygon points="1086,114 1114,114 1110,94 1090,94" />
              <path d="M 1088,94 Q 1100,80 1112,94 Z" />
            </g>

            {/* Main Gate Mass + Arch & Doorway Cutouts */}
            <path d="M 0,360 L 0,255 Q 62,250 112,225 Q 152,202 185,190 L 185,178 Q 235,156 285,134 Q 315,120 336,134 L 344,134 Q 365,120 395,134 Q 435,152 472,172 L 472,184 L 548,184 L 548,142 L 668,142 L 668,124 L 688,124 L 688,108 L 708,108 L 708,96 L 732,96 L 732,108 L 752,108 L 752,124 L 772,124 L 772,142 L 892,142 L 892,184 L 968,184 L 968,172 Q 1005,152 1045,134 Q 1075,120 1096,134 L 1104,134 Q 1125,120 1155,134 Q 1205,156 1255,178 L 1255,190 Q 1288,202 1328,225 Q 1378,250 1440,255 L 1440,360 Z M 24,360 L 24,296 Q 54,274 84,296 L 84,360 Z M 304,360 L 304,264 L 376,264 L 376,360 Z M 564,360 L 564,265 Q 564,226 608,210 Q 664,190 720,190 Q 776,190 832,210 Q 876,226 876,265 L 876,360 Z M 1064,360 L 1064,264 L 1136,264 L 1136,360 Z M 1356,360 L 1356,296 Q 1386,274 1416,296 L 1416,360 Z" />
          </g>
        </svg>
      </div>

      {/* Unified Obsidian Footer Body (exact same color as gate silhouette) */}
      <div className="aau-gate-body">
        <div className="aau-gate-inner">
          <div className="aau-gate-grid">
            <div className="aau-gate-brand">
              <div className="aau-gate-brand-row">
                <span className="aau-gate-badge">
                  <BrandMark size={18} />
                </span>
                <h2 className="aau-gate-title">{t.brand}</h2>
              </div>
              <p className="aau-gate-desc">{t.footer.description}</p>
            </div>

            {columns.map((col) => (
              <div key={col.title} className="aau-gate-col">
                <h3 className="aau-gate-col-title">{col.title}</h3>
                <ul className="aau-gate-list">
                  {col.items.map((item) => (
                    <li key={item.href}>
                      <Link href={item.href}>{item.label}</Link>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>

          <div className="aau-gate-bottom">
            <span>
              {isAm
                ? "አዲስ አበባ ዩኒቨርሲቲ · የኢንፎርሜሽን ሳይንስ ትምህርት ቤት"
                : "Addis Ababa University · School of Information Science"}
            </span>
            <span className="aau-gate-campus">
              {isAm ? "4 ኪሎ ካምፓስ" : "4 Kilo Campus"}
            </span>
          </div>
        </div>
      </div>
    </footer>
  );
}
