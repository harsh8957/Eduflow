import pytest
from cryptography.fernet import Fernet

from app.core import security
from app.core.config import settings


def test_invalid_fernet_key_raises_actionable_error(monkeypatch):
    monkeypatch.setattr(settings, "FERNET_KEY", "not-a-valid-key")
    monkeypatch.setattr(security, "_fernet", None)

    with pytest.raises(RuntimeError, match="FERNET_KEY"):
        security.encrypt_token("secret")


def test_encrypt_decrypt_round_trip(monkeypatch):
    monkeypatch.setattr(settings, "FERNET_KEY", Fernet.generate_key().decode())
    monkeypatch.setattr(security, "_fernet", None)

    encrypted = security.encrypt_token("secret")
    assert encrypted != "secret"
    assert security.decrypt_token(encrypted) == "secret"


def test_verify_token_rejects_wrong_token_type():
    token = security.create_access_token({"sub": "user-1"})

    assert security.verify_token(token, "access") == "user-1"
    assert security.verify_token(token, "refresh") is None
