"""Masking helpers for sensitive identifiers shown in API responses (Part 19)."""


def mask_pan(pan: str) -> str:
    """ABCDE1234F -> ABCDE****F"""
    if not pan or len(pan) < 4:
        return "****"
    return pan[:5] + "*" * (len(pan) - 6) + pan[-1] if len(pan) >= 6 else pan[0] + "*" * (len(pan) - 1)


def mask_account_number(value: str) -> str:
    """123456789012 -> ********9012"""
    if not value:
        return ""
    digits_only = "".join(c for c in str(value) if c.isalnum())
    if len(digits_only) <= 4:
        return "*" * len(digits_only)
    return "*" * (len(digits_only) - 4) + digits_only[-4:]


def mask_email(email: str) -> str:
    """asha@wizardtraders.com -> a***a@wizardtraders.com"""
    if not email or "@" not in email:
        return "****"
    local, domain = email.split("@", 1)
    if len(local) <= 2:
        masked_local = local[0] + "*" * max(len(local) - 1, 1)
    else:
        masked_local = local[0] + "*" * (len(local) - 2) + local[-1]
    return f"{masked_local}@{domain}"
