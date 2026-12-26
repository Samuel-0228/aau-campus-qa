"""Validation and storage helpers for Q&A uploads and rate limits (NFR-11, FR-20)."""
import re
import uuid
from pathlib import Path

from django.conf import settings
from django.core.cache import cache
from rest_framework import serializers

ALLOWED_IMAGE_TYPES = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
}
MAX_IMAGE_BYTES = 2 * 1024 * 1024  # 2 MB (NFR-11)

# Simple spam heuristic (FR-20)
_SPAM_LINK_REGEX = re.compile(r"https?://", re.IGNORECASE)


def sanitize_markdown_text(text: str) -> str:
    """Strip dangerous raw <script>/<iframe>/javascript: constructs server-side (NFR-11)."""
    cleaned = re.sub(r"<\s*(script|iframe|object|embed|style)[^>]*>.*?<\s*/\s*\1\s*>", "", text, flags=re.I | re.S)
    cleaned = re.sub(r"<\s*(script|iframe|object|embed|style)[^>]*/?\s*>", "", cleaned, flags=re.I)
    cleaned = re.sub(r"javascript\s*:", "", cleaned, flags=re.I)
    return cleaned.strip()


def validate_and_save_diagram(uploaded_file) -> str:
    """Validate diagram MIME type & size (<=2MB, PNG/JPEG/WebP only), save to MEDIA_ROOT/diagrams/."""
    content_type = getattr(uploaded_file, "content_type", "")
    if content_type not in ALLOWED_IMAGE_TYPES:
        raise serializers.ValidationError(
            "Only PNG, JPEG, and WebP images are allowed. Audio, video, and executables are rejected."
        )
    if uploaded_file.size > MAX_IMAGE_BYTES:
        raise serializers.ValidationError("Diagram image must be 2 MB or smaller.")

    ext = ALLOWED_IMAGE_TYPES[content_type]
    filename = f"{uuid.uuid4().hex}{ext}"
    from apps.core.storage import save_media_file

    save_media_file("diagrams", filename, uploaded_file, content_type)
    return f"{settings.MEDIA_URL.rstrip('/')}/diagrams/{filename}"


def check_posting_limit(user_id: int, kind: str, max_per_hour: int) -> bool:
    """Return True if user is allowed to post; False if rate limit hit (FR-20)."""
    key = f"post_limit:{kind}:{user_id}"
    count = cache.get(key, 0)
    if count >= max_per_hour:
        return False
    cache.set(key, count + 1, timeout=3600)
    return True


def is_likely_spam(text: str) -> bool:
    """Lightweight spam filter: rejects posts packed with excessive URLs or repeated spam chars."""
    if len(_SPAM_LINK_REGEX.findall(text)) > 6:
        return True
    if re.search(r"(.)\1{25,}", text):
        return True
    return False


def build_search_text(title: str, body: str, course_code: str = "", tags: list[str] | None = None) -> str:
    """Compose Amharic-normalized search_text stored on `question` (FR-15)."""
    from apps.search.normalizer import build_normalized_search_text

    return build_normalized_search_text(title, body, course_code, tags)
