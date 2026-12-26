"""Media storage abstraction: local MEDIA_ROOT in dev, private Supabase Storage in cloud prod."""
import io
import urllib.error
import urllib.request
from pathlib import Path

from django.conf import settings


def is_supabase_storage_enabled() -> bool:
    return bool(
        getattr(settings, "SUPABASE_URL", "")
        and getattr(settings, "SUPABASE_SERVICE_ROLE_KEY", "")
        and getattr(settings, "SUPABASE_STORAGE_BUCKET", "")
    )


def save_media_file(folder: str, filename: str, uploaded_file, content_type: str) -> None:
    """Persist uploaded file to private Supabase Storage (if configured) or MEDIA_ROOT/folder/."""
    if is_supabase_storage_enabled():
        raw = uploaded_file.read()
        url = (
            f"{settings.SUPABASE_URL}/storage/v1/object/"
            f"{settings.SUPABASE_STORAGE_BUCKET}/{folder}/{filename}"
        )
        req = urllib.request.Request(
            url,
            data=raw,
            headers={
                "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
                "apikey": settings.SUPABASE_SERVICE_ROLE_KEY,
                "Content-Type": content_type or "application/octet-stream",
                "x-upsert": "true",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            if not (200 <= resp.status < 300):
                raise RuntimeError(f"Supabase Storage upload failed with HTTP {resp.status}.")
        return

    dest_dir = Path(settings.MEDIA_ROOT) / folder
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / filename
    with dest.open("wb") as fh:
        for chunk in uploaded_file.chunks():
            fh.write(chunk)


def open_media_stream(folder: str, filename: str):
    """Return a binary file-like object from Supabase Storage or local disk, or None if missing."""
    if is_supabase_storage_enabled():
        url = (
            f"{settings.SUPABASE_URL}/storage/v1/object/authenticated/"
            f"{settings.SUPABASE_STORAGE_BUCKET}/{folder}/{filename}"
        )
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
                "apikey": settings.SUPABASE_SERVICE_ROLE_KEY,
            },
            method="GET",
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return io.BytesIO(resp.read())
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return None
            raise

    base_dir = (Path(settings.MEDIA_ROOT) / folder).resolve()
    target = (base_dir / filename).resolve()
    if target.parent != base_dir or not target.is_file():
        return None
    return target.open("rb")
