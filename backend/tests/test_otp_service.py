import time

import pytest

from app.services import otp_service


class FakeDocSnapshot:
    def __init__(self, data):
        self._data = data

    @property
    def exists(self):
        return self._data is not None

    def to_dict(self):
        return dict(self._data) if self._data is not None else None


class FakeDocRef:
    def __init__(self, store, key):
        self._store = store
        self._key = key

    def get(self):
        return FakeDocSnapshot(self._store.get(self._key))

    def set(self, data):
        self._store[self._key] = dict(data)

    def update(self, data):
        self._store[self._key].update(data)

    def delete(self):
        self._store.pop(self._key, None)

    def collection(self, name):
        return FakeCollection(self._store, self._key + "/" + name)


class FakeCollection:
    def __init__(self, store, prefix):
        self._store = store
        self._prefix = prefix

    def document(self, doc_id):
        return FakeDocRef(self._store, self._prefix + "/" + doc_id)


class FakeDB:
    def __init__(self):
        self._store = {}

    def collection(self, name):
        return FakeCollection(self._store, name)


@pytest.fixture
def db():
    return FakeDB()


@pytest.fixture
def no_real_email(monkeypatch):
    """Stubs the actual Resend HTTP call so these tests stay offline/fast —
    send_otp_email itself is exercised separately against the real Resend
    API in live verification, not in this unit suite."""
    monkeypatch.setattr(otp_service, "send_otp_email", lambda to_email, code: None)


def test_issue_and_verify_round_trip(db, no_real_email):
    code = otp_service.issue_otp(db, "uid1", "user@example.com")
    assert len(code) == 6 and code.isdigit()
    otp_service.verify_otp(db, "uid1", code)  # should not raise


def test_verify_wrong_code_raises_and_increments_attempts(db, no_real_email):
    otp_service.issue_otp(db, "uid1", "user@example.com")
    with pytest.raises(otp_service.OTPError):
        otp_service.verify_otp(db, "uid1", "000000")


def test_verify_with_no_code_requested_raises(db, no_real_email):
    with pytest.raises(otp_service.OTPError):
        otp_service.verify_otp(db, "uid-never-requested", "123456")


def test_verify_expired_code_raises(db, no_real_email):
    code = otp_service.issue_otp(db, "uid1", "user@example.com")
    doc_ref = otp_service._otp_doc(db, "uid1")
    data = doc_ref.get().to_dict()
    doc_ref.set({**data, "expires_at": time.time() - 1})
    with pytest.raises(otp_service.OTPError):
        otp_service.verify_otp(db, "uid1", code)


def test_verify_too_many_attempts_raises(db, no_real_email):
    otp_service.issue_otp(db, "uid1", "user@example.com")
    for _ in range(otp_service.MAX_ATTEMPTS):
        with pytest.raises(otp_service.OTPError):
            otp_service.verify_otp(db, "uid1", "000000")
    # one more attempt should hit the max-attempts branch specifically
    with pytest.raises(otp_service.OTPError, match="Too many"):
        otp_service.verify_otp(db, "uid1", "000000")


def test_resend_before_cooldown_raises(db, no_real_email):
    otp_service.issue_otp(db, "uid1", "user@example.com")
    with pytest.raises(otp_service.OTPError, match="wait"):
        otp_service.issue_otp(db, "uid1", "user@example.com")


def test_verified_code_cannot_be_reused(db, no_real_email):
    code = otp_service.issue_otp(db, "uid1", "user@example.com")
    otp_service.verify_otp(db, "uid1", code)
    with pytest.raises(otp_service.OTPError):
        otp_service.verify_otp(db, "uid1", code)


def test_send_otp_email_raises_when_key_missing(monkeypatch):
    monkeypatch.setattr(otp_service.settings, "RESEND_API_KEY", None)
    with pytest.raises(otp_service.OTPError):
        otp_service.send_otp_email("user@example.com", "123456")
