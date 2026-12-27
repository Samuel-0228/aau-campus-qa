# AAU Campus Q&A — Frontend UI Redesign (`ui-redesign`)

This document summarizes the UI/UX redesign implemented on the `ui-redesign` branch for **AAU Campus Q&A** (Next.js 15 App Router PWA, bilingual English / አማርኛ).

---

## Summary of Changes

### 1. Brand Identity & Typography
- **Custom AAU Logo (`src/components/BrandLogo.tsx`, `public/icon.svg`):** Added the custom geometric AAU Campus Q&A mark (`BrandMark`) and full wordmark (`BrandLogoFull`) across the navbar, footer, and PWA app icon.
- **Default Font (`src/app/layout.tsx`, `src/app/globals.css`):** Configured Google Font **Outfit** (`300`, `400`, `500`, `600`, `700`) via `next/font/google` as the primary display and body typeface, preserving `Noto Sans Ethiopic` fallback for Amharic (`አማርኛ`).

### 2. Responsive Navigation (`src/components/SiteHeader.tsx`, `src/app/globals.css`)
- **Desktop (`>= 768px`):** Clean `#000000` top navigation bar matching the logo background with `AAU Q&A` branding, `Questions`, `Notices`, `Hub`, authenticated links (`Alerts`, `Profile`, `Settings`, `Admin`), subtle `አማ / EN` language toggle, `Sign in / Sign out`, and primary `Ask a question / Register` CTA.
- **Mobile / PWA App View (`< 768px`):**
  - Removed the top navbar on mobile for a distraction-free native app feel.
  - Added a floating **Expanding Active Pill Bottom Dock** (`Questions`, `Hub`, `Ask`, `Alerts / Notices`, `Profile / Sign in`) with smooth `requestAnimationFrame` pill transitions across route mounts.

### 3. AAU Sidist Kilo Main Gate Footer (`src/components/AauGateFooter.tsx`)
- Replaced the plain footer with an inline SVG silhouette of the **AAU Main Gate** (flagpole spire, facing Lions of Judah, tower lanterns, and arched portals) seamlessly coupled (`-mb-px`, `currentColor`) to a textured `#121214` bilingual footer body.
- On Mobile (`< 768px`), the heavy footer links block is hidden so only the AAU Gate silhouette sits flush at the bottom of the home view.

### 4. Mobile App Home, Native Surfaces & Auth Split Layout
- **Mobile Home (`src/app/page.tsx`):** On `< 768px`, `/` serves an app-style quick-start card + live **Recent Questions** feed from `/api/v1/questions/`, while `/hub` remains the dedicated directory for the 5 Campus Tools. Desktop (`>= 768px`) keeps the full overview landing layout.
- **Native App Design Layer (`src/app/globals.css`):** Updated cards, containers, segmented tabs, inputs, vote rails, badges, and buttons with crisp `#ffffff` surfaces, `18px` (`16px` mobile) radii, subtle hairlines, `scale(0.985)` / `scale(0.96)` tactile tap feedback, and `220ms` page transitions.
- **Auth & Feed Components (`src/components/AuthSplitLayout.tsx`, `CourseDeptAvatar.tsx`, `QuickHubIcons.tsx`, `public/aau-campus.jpeg`):** Updated `/login`, `/register`, and `/questions` with split campus imagery and visual course/hub icons.
- **PWA Service Worker (`public/sw.js`):** Bumped cache to `aau-campus-qa-shell-v3` and disabled caching on local dev (`localhost`, `127.0.0.1`, port `3000`).

---

## Visual Comparison (Before & After)

### Logo
![New AAU Campus Q&A Logo](../screenshots/logo.png)

### Desktop Home & Feed
| Before | After |
| --- | --- |
| ![Before Desktop Home](../screenshots/before-desktop-home-hero.png) | ![After Desktop Feed](../screenshots/desktop-view-feed.png) |

### Desktop Footer
| Before | After |
| --- | --- |
| ![Before Desktop Footer](../screenshots/before-desktop-footer.png) | ![After AAU Gate Footer](../screenshots/footer-design.png) |

### Auth (Sign In / Register)
| Before (Desktop) | After |
| --- | --- |
| ![Before Desktop Auth](../screenshots/before-desktop-auth.png) | ![After Auth Split Layout](../screenshots/auth-page-design.png) |

### Mobile / PWA App View
| Before | After (Feed & Dock) | After (App Home) |
| --- | --- | --- |
| ![Before Mobile Home](../screenshots/before-mobile-home.png) | ![After Mobile 1](../screenshots/mobile1.jpg) | ![After Mobile 2](../screenshots/mobile2.jpg) |

---

## Local Verification

```bash
cd frontend
npm install
npx tsc --noEmit
npm run dev
```

Open `http://localhost:3000` (with the Django backend running on `http://127.0.0.1:8000`).
