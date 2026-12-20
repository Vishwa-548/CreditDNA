"""
Document storage helper for uploaded KYC documents: validates type/size,
computes a SHA-256 hash, and base64-encodes the file content so it can be
persisted directly on the document's Firestore record
(msme_documents/{doc_id}.content_base64). No Firebase Storage / Cloud
Storage bucket is used anywhere in this flow -- Firestore's ~1MiB
per-document limit (shared with the doc's own extraction/authenticity
fields) is why the size cap here is much smaller than a typical upload
limit.
"""
import base64
import hashlib
from typing import Dict

ALLOWED_CONTENT_TYPES = {
    "application/pdf": ".pdf",
    "image/jpeg": ".jpg",
    "image/png": ".png",
}
MAX_FILE_SIZE_BYTES = 500 * 1024  # 500KB -- see module docstring


class FileValidationError(ValueError):
    pass


def validate_file(content_type: str, size_bytes: int) -> None:
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise FileValidationError(
            f"Unsupported file type '{content_type}'. Allowed: PDF, JPG, PNG."
        )
    if size_bytes == 0:
        raise FileValidationError("Uploaded file is empty.")
    if size_bytes > MAX_FILE_SIZE_BYTES:
        raise FileValidationError(
            f"File too large ({size_bytes / 1024:.0f}KB). Maximum is "
            f"{MAX_FILE_SIZE_BYTES // 1024}KB (documents are stored directly in Firestore, "
            "not Firebase Storage)."
        )


def hash_file(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def store_document(content_type: str, data: bytes) -> Dict[str, object]:
    """Validate an uploaded document and prepare it for storage directly on
    its Firestore record. Returns {content_base64, file_hash, size_bytes}."""
    validate_file(content_type, len(data))
    return {
        "content_base64": base64.b64encode(data).decode("ascii"),
        "file_hash": hash_file(data),
        "size_bytes": len(data),
    }
