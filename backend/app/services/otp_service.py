"""
Email OTP verification via Resend (Part 6 — real-time email verification):
generates a random 6-digit code, stores only its SHA-256 hash + expiry +
attempt count in Firestore, and sends the raw code by email through Resend's
REST API. The raw code is never persisted anywhere -- only its hash, so a
Firestore read alone can never reveal it, and it's never returned in any API
response or logged.
"""
import hashlib
import secrets
import time
from typing import Any, Dict

import requests

from app.config import settings

RESEND_API_URL = "https://api.resend.com/emails"
OTP_TTL_SECONDS = 10 * 60  # 10 minutes
MAX_ATTEMPTS = 5
RESEND_COOLDOWN_SECONDS = 30


class OTPError(ValueError):
    """Raised for any user-facing OTP failure (rate limit, expiry, wrong code)."""


def _otp_doc(db, uid: str):
    return db.collection("users").document(uid).collection("kyc").document("email_otp")


def _hash_code(code: str) -> str:
    return hashlib.sha256(code.encode()).hexdigest()


def generate_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def send_otp_email(to_email: str, code: str) -> None:
    if not settings.RESEND_API_KEY:
        raise OTPError("Email delivery is not configured. Contact the administrator.")
    try:
        resp = requests.post(
            RESEND_API_URL,
            headers={"Authorization": f"Bearer {settings.RESEND_API_KEY}"},
            json={
                "from": settings.RESEND_FROM_EMAIL,
                "to": [to_email],
                "subject": "Your CreditDNA verification code",
                "html": (
                    "<p>Your CreditDNA email verification code is:</p>"
                    f"<p style=\"font-size:28px;font-weight:700;letter-spacing:6px\">{code}</p>"
                    "<p>This code expires in 10 minutes. If you didn't request this, "
                    "you can safely ignore this email.</p>"
                ),
            },
            timeout=15,
        )
    except requests.RequestException as exc:
        raise OTPError(f"Could not reach the email delivery service: {exc}")
    if resp.status_code >= 400:
        raise OTPError(f"Could not send verification email: {resp.text}")


def issue_otp(db, uid: str, email: str) -> str:
    """Generate, store (hashed), and email a fresh OTP. Returns the raw code
    only to the in-process caller (e.g. for tests) -- never sent over the API."""
    doc_ref = _otp_doc(db, uid)
    now = time.time()
    existing = doc_ref.get()
    if existing.exists:
        issued_at = existing.to_dict().get("issued_at", 0)
        remaining = RESEND_COOLDOWN_SECONDS - (now - issued_at)
        if remaining > 0:
            raise OTPError(f"Please wait {int(remaining) + 1}s before requesting another code.")

    code = generate_code()
    send_otp_email(email, code)  # send first -- never persist a code we failed to send

    doc_ref.set({
        "code_hash": _hash_code(code),
        "issued_at": now,
        "expires_at": now + OTP_TTL_SECONDS,
        "attempts": 0,
    })
    return code


def verify_otp(db, uid: str, submitted_code: str) -> None:
    doc_ref = _otp_doc(db, uid)
    doc = doc_ref.get()
    if not doc.exists:
        raise OTPError("No verification code was requested. Please request a new one.")

    data: Dict[str, Any] = doc.to_dict()
    now = time.time()
    if now > data.get("expires_at", 0):
        doc_ref.delete()
        raise OTPError("This code has expired. Please request a new one.")
    if data.get("attempts", 0) >= MAX_ATTEMPTS:
        doc_ref.delete()
        raise OTPError("Too many incorrect attempts. Please request a new one.")

    if not secrets.compare_digest(_hash_code(submitted_code), data.get("code_hash", "")):
        doc_ref.update({"attempts": data.get("attempts", 0) + 1})
        raise OTPError("Incorrect code. Please try again.")

    doc_ref.delete()
