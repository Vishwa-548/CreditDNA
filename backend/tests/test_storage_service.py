import base64

import pytest

from app.services.storage_service import (
    validate_file, hash_file, store_document, FileValidationError, MAX_FILE_SIZE_BYTES,
)


def test_validate_file_rejects_unsupported_type():
    with pytest.raises(FileValidationError):
        validate_file("application/zip", 1000)


def test_validate_file_rejects_empty():
    with pytest.raises(FileValidationError):
        validate_file("application/pdf", 0)


def test_validate_file_rejects_too_large():
    with pytest.raises(FileValidationError):
        validate_file("image/png", MAX_FILE_SIZE_BYTES + 1)


def test_validate_file_accepts_valid_pdf():
    validate_file("application/pdf", 200_000)  # should not raise


def test_hash_file_deterministic():
    data = b"same content"
    assert hash_file(data) == hash_file(data)
    assert hash_file(data) != hash_file(b"different content")


def test_store_document_returns_base64_content_and_hash():
    data = b"%PDF-1.4 fake pdf content"
    result = store_document("application/pdf", data)
    assert result["size_bytes"] == len(data)
    assert result["file_hash"] == hash_file(data)
    assert base64.b64decode(result["content_base64"]) == data


def test_store_document_rejects_invalid_file():
    with pytest.raises(FileValidationError):
        store_document("application/zip", b"not allowed")
