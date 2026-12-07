"""Offline HMAC-signed Pro license verification and Free/Pro quota enforcement."""

from __future__ import annotations

import hashlib
import hmac
import os
import re
from dataclasses import dataclass

FREE_MAX_PAGES = 5
FREE_MAX_BATCH_FILES = 2

_DEFAULT_SALT = "docmd-pro-offline-v1-signing-key"
_KEY_RE = re.compile(r"^DOCMD-(PRO|TEAM)-([A-Z0-9]{6,16})-([A-F0-9]{12})$")


@dataclass(frozen=True)
class LicenseStatus:
    valid: bool
    tier: str  # free | pro | team
    holder_id: str
    max_pages: int | None
    max_batch_files: int | None
    message: str


def _secret(secret: str | None = None) -> bytes:
    val = (secret or os.environ.get("DOCMD_LICENSE_SECRET") or _DEFAULT_SALT).strip()
    return val.encode("utf-8")


def _sign(tier: str, holder_id: str, secret: str | None = None) -> str:
    payload = f"DOCMD-{tier.upper()}-{holder_id.upper()}".encode("utf-8")
    digest = hmac.new(_secret(secret), payload, hashlib.sha256).hexdigest().upper()
    return digest[:12]


def generate_license_key(holder_id: str, *, tier: str = "PRO", secret: str | None = None) -> str:
    """Issue a deterministic offline-verifiable Pro/Team license key (for Gumroad / Afdian auto-delivery)."""
    clean_tier = tier.strip().upper()
    if clean_tier not in {"PRO", "TEAM"}:
        raise ValueError("tier must be PRO or TEAM")
    clean_holder = re.sub(r"[^A-Z0-9]", "", holder_id.upper())[:16]
    if len(clean_holder) < 6:
        raise ValueError("holder_id must have at least 6 alphanumeric characters")
    sig = _sign(clean_tier, clean_holder, secret=secret)
    return f"DOCMD-{clean_tier}-{clean_holder}-{sig}"


def verify_license_key(key: str | None, *, secret: str | None = None) -> LicenseStatus:
    """Verify a DocMD license key offline; returns Free tier quotas if missing or invalid."""
    raw = (key or "").strip().upper()
    if not raw:
        return LicenseStatus(
            valid=False,
            tier="free",
            holder_id="",
            max_pages=FREE_MAX_PAGES,
            max_batch_files=FREE_MAX_BATCH_FILES,
            message=f"Free tier active (up to {FREE_MAX_PAGES} pages/doc, {FREE_MAX_BATCH_FILES} files/batch).",
        )
    m = _KEY_RE.fullmatch(raw)
    if not m:
        return LicenseStatus(
            valid=False,
            tier="free",
            holder_id="",
            max_pages=FREE_MAX_PAGES,
            max_batch_files=FREE_MAX_BATCH_FILES,
            message="Invalid license key format; reverted to Free tier.",
        )
    tier, holder_id, provided_sig = m.groups()
    expected = _sign(tier, holder_id, secret=secret)
    if not hmac.compare_digest(provided_sig, expected):
        return LicenseStatus(
            valid=False,
            tier="free",
            holder_id="",
            max_pages=FREE_MAX_PAGES,
            max_batch_files=FREE_MAX_BATCH_FILES,
            message="License signature verification failed; reverted to Free tier.",
        )
    return LicenseStatus(
        valid=True,
        tier=tier.lower(),
        holder_id=holder_id,
        max_pages=None,
        max_batch_files=None,
        message=f"DocMD {tier} license verified ({holder_id}). Unlimited pages & batch enabled.",
    )
