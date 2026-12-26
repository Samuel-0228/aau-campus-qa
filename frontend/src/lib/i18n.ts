export type Locale = "en" | "am";

export const dictionaries = {
  en: {
    brand: "AAU Campus Q&A",
    pilotBadge: "PILOT · IS",
    nav: {
      menu: "Menu",
      questions: "Questions",
      notices: "Notices",
      resources: "Resources",
      deadlines: "Deadlines",
      signIn: "Sign in",
      askQuestion: "Ask a question",
      langToggleLabel: "አማርኛ",
    },
    hero: {
      eyebrow: "SCHOOL OF INFORMATION SCIENCE · ADDIS ABABA UNIVERSITY",
      title: "Trusted answers for every semester.",
      subtitle:
        "One searchable campus hub for course questions, staff-verified procedures, add/drop dates, past exams, and shared student experience—in English and Amharic.",
      primaryCta: "Explore questions",
      secondaryCta: "View pilot status",
    },
    systemCard: {
      title: "Phase 1 · Live Platform Status",
      subtitle: "Django REST Framework + PostgreSQL 16 (pgvector) + Next.js PWA",
      checking: "Checking backend API…",
      connected: "Connected",
      unavailable: "Backend offline",
      hint: "Run the Django server on port 8000 and apply sql/001_schema.sql in pgAdmin 4.",
      timezoneLabel: "Timezone",
      extensionsLabel: "Extensions",
      schemaLabel: "Schema",
      schemaValue: "27 tables · 3NF",
    },
    features: {
      heading: "Built for real campus workflows",
      items: [
        {
          tag: "VERIFIED",
          title: "Staff-Checked Guidance",
          body: "Authorized instructors and department staff verify procedural answers independently from community acceptance, with review due dates.",
        },
        {
          tag: "BILINGUAL",
          title: "English & Amharic Search",
          body: "Handles Ethiopic script variants, Latin transliterations, and typos—backed by PostgreSQL full-text search, pg_trgm, and pgvector.",
        },
        {
          tag: "REPUTATION",
          title: "Fair Voting & Anti-Abuse",
          body: "Atomic votes, 48-hour account-age checks, time-decayed answer ranking, and a transparent +200 daily reputation cap.",
        },
      ],
    },
    cta: {
      title: "Ready for Phase 2?",
      body: "Next we'll wire up @aau.edu.et account registration, 6-digit email OTP verification, role-based access, and user preferences.",
      action: "Continue build",
    },
    footer: {
      description:
        "Pilot academic Q&A and procedure verification platform for the School of Information Science, Addis Ababa University.",
      phase: "Phase 1 Foundation · Open Source & Free-Tier Pilot",
      cols: [
        { title: "Forum", links: ["Questions", "Verified Answers", "Official Notices", "Experience Bank"] },
        { title: "Academics", links: ["Course Resources", "Guided Forms", "Deadlines", "Prerequisites"] },
        { title: "Pilot", links: ["System Status", "Moderation Policy", "English / አማርኛ", "AAU Email Access"] },
      ],
    },
  },
  am: {
    brand: "AAU የካምፓስ ጥያቄና መልስ",
    pilotBadge: "ሙከራ · IS",
    nav: {
      menu: "ምናሌ",
      questions: "ጥያቄዎች",
      notices: "ማስታወቂያዎች",
      resources: "መርጃዎች",
      deadlines: "ቀነ-ገደቦች",
      signIn: "ግባ",
      askQuestion: "ጥያቄ ጠይቅ",
      langToggleLabel: "English",
    },
    hero: {
      eyebrow: "የኢንፎርሜሽን ሳይንስ ትምህርት ቤት · አዲስ አበባ ዩኒቨርሲቲ",
      title: "ለእያንዳንዱ ሴሚስተር የታመኑ መልሶች።",
      subtitle:
        "ለኮርስ ጥያቄዎች፣ በሰራተኞች ለተረጋገጡ አሰራሮች፣ ለአድ/ድሮፕ ቀናት፣ ላለፉ ፈተናዎች እና ለተማሪዎች ልምድ አንድ የጋራ መድረክ—በአማርኛ እና በእንግሊዝኛ።",
      primaryCta: "ጥያቄዎችን ይመልከቱ",
      secondaryCta: "የሙከራ ሁኔታ",
    },
    systemCard: {
      title: "ምዕራፍ 1 · የስርዓቱ ወቅታዊ ሁኔታ",
      subtitle: "Django REST Framework + PostgreSQL 16 (pgvector) + Next.js PWA",
      checking: "ከሰርቨር ጋር በመገናኘት ላይ…",
      connected: "ተገናኝቷል",
      unavailable: "ሰርቨር አልተገኘም",
      hint: "Django ሰርቨርን በፖርት 8000 ያስጀምሩ እና sql/001_schema.sql በ pgAdmin 4 ላይ ያሂዱ።",
      timezoneLabel: "የሰዓት ሰቅ",
      extensionsLabel: "ኤክስቴንሽኖች",
      schemaLabel: "የዳታቤዝ መዋቅር",
      schemaValue: "27 ሰንጠረዦች · 3NF",
    },
    features: {
      heading: "ለእውነተኛ የካምፓስ ስራዎች የተገነባ",
      items: [
        {
          tag: "የተረጋገጠ",
          title: "በሰራተኞች የተረጋገጠ መመሪያ",
          body: "የተፈቀደላቸው መምህራንና የክፍል ሰራተኞች የአሰራር መልሶችን ያረጋግጣሉ፤ የግምገማ ቀነ-ገደብም ይታያል።",
        },
        {
          tag: "ሁለት ቋንቋ",
          title: "የአማርኛ እና እንግሊዝኛ ፍለጋ",
          body: "የግዕዝ ፊደል ልዩነቶችን፣ በላቲን የተጻፈ አማርኛን እና የፊደል ግድፈቶችን በፍጥነት ይፈልጋል።",
        },
        {
          tag: "ዝና",
          title: "ፍትሃዊ ድምጽና ፀረ-ማጭበርበር",
          body: "የ48 ሰዓት የመለያ ዕድሜ ህግ፣ የጊዜ ቅናሽ ደረጃ አሰጣጥ እና የቀን +200 የዝና ገደብ።",
        },
      ],
    },
    cta: {
      title: "ለምዕራፍ 2 ዝግጁ ነዎት?",
      body: "በመቀጠል @aau.edu.et ምዝገባ፣ ባለ 6 አሃዝ የኢሜይል OTP ማረጋገጫ፣ የሚና ፈቃድ እና የተጠቃሚ ምርጫዎችን እንገነባለን።",
      action: "ግንባታውን ቀጥል",
    },
    footer: {
      description:
        "ለአዲስ አበባ ዩኒቨርሲቲ የኢንፎርሜሽን ሳይንስ ትምህርት ቤት የተዘጋጀ የሙከራ የጥያቄና መልስ መድረክ።",
      phase: "ምዕራፍ 1 መሰረት · ክፍት ምንጭ ሙከራ",
      cols: [
        { title: "መድረክ", links: ["ጥያቄዎች", "የተረጋገጡ መልሶች", "ማስታወቂያዎች", "የልምድ ማከማቻ"] },
        { title: "ትምህርት", links: ["የኮርስ መርጃዎች", "መመሪያ ቅጾች", "ቀነ-ገደቦች", "ቅድመ-ሁኔታዎች"] },
        { title: "ሙከራ", links: ["የስርዓት ሁኔታ", "የማሻሻያ ህግ", "አማርኛ / English", "የAAU ኢሜይል"] },
      ],
    },
  },
} as const;
