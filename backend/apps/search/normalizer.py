"""Amharic variant normalization and Latin transliteration helpers (FR-15, FRM-05)."""
import re

# Unify Ethiopic homophone families across all 7 vowel orders (including 1st/4th-order laryngals):
# ሀ/ሃ/ሐ/ሓ/ኀ/ኃ -> ሀ, ሠ -> ሰ, አ/ኣ/ዐ/ዓ -> አ, ፀ -> ጸ
_ETHIOPIC_MAP = str.maketrans(
    {
        # 4th-order laryngal neutralization + ሐ/ኀ -> ሀ
        "ሃ": "ሀ",
        "ሐ": "ሀ", "ሑ": "ሁ", "ሒ": "ሂ", "ሓ": "ሀ", "ሔ": "ሄ", "ሕ": "ህ", "ሖ": "ሆ",
        "ኀ": "ሀ", "ኁ": "ሁ", "ኂ": "ሂ", "ኃ": "ሀ", "ኄ": "ሄ", "ኅ": "ህ", "ኆ": "ሆ",
        # ሠ -> ሰ
        "ሠ": "ሰ", "ሡ": "ሱ", "ሢ": "ሲ", "ሣ": "ሳ", "ሤ": "ሴ", "ሥ": "ስ", "ሦ": "ሶ",
        # 4th-order laryngal neutralization + ዐ -> አ
        "ኣ": "አ",
        "ዐ": "አ", "ዑ": "ኡ", "ዒ": "ኢ", "ዓ": "አ", "ዔ": "ኤ", "ዕ": "እ", "ዖ": "ኦ",
        # ፀ -> ጸ
        "ፀ": "ጸ", "ፁ": "ጹ", "ፂ": "ጺ", "ፃ": "ጻ", "ፄ": "ጼ", "ፅ": "ጽ", "ፆ": "ጾ",
    }
)

_WHITESPACE_RE = re.compile(r"\s+")
_PUNCT_RE = re.compile(r"[^\w\s\u1200-\u137F#]")

# Lightweight common Latin-Amharic campus term aliases for cross-script matching
_LATIN_AMHARIC_ALIASES = {
    "mezgeba": "ምዝገባ registration",
    "mizgeba": "ምዝገባ registration",
    "fetena": "ፈተና exam",
    "fetenna": "ፈተና exam",
    "qor": "ኮርስ course",
    "kors": "ኮርስ course",
    "korse": "ኮርስ course",
    "teyake": "ጥያቄ question",
    "mels": "መልስ answer",
    "memher": "መምህር instructor",
    "temari": "ተማሪ student",
    "adrop": "adddrop add drop",
    "addrop": "adddrop add drop",
    "clearance": "clearance ክሊራንስ",
    "klirans": "clearance ክሊራንስ",
}


def normalize_text(text: str, expand_aliases: bool = False) -> str:
    """Normalize English + Amharic script variants and optional Latin aliases."""
    if not text:
        return ""
    s = text.translate(_ETHIOPIC_MAP).lower()
    s = _PUNCT_RE.sub(" ", s)
    s = _WHITESPACE_RE.sub(" ", s).strip()

    if expand_aliases and s:
        extras = []
        for tok in s.split(" "):
            alias = _LATIN_AMHARIC_ALIASES.get(tok)
            if alias:
                extras.append(alias.translate(_ETHIOPIC_MAP).lower())
        if extras:
            s = f"{s} {' '.join(extras)}"
    return s


def build_normalized_search_text(
    title: str,
    body: str,
    course_code: str = "",
    tags: list[str] | None = None,
) -> str:
    """Construct normalized search_text stored in `question.search_text`."""
    parts = [title, body, course_code]
    if tags:
        parts.extend(tags)
    return normalize_text(" ".join(p for p in parts if p), expand_aliases=True)
