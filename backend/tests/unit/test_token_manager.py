"""Tests for token encryption/decryption."""

from app.channels.token_manager import token_manager


def test_encrypt_decrypt():
    original = "sk-test-token-12345"
    encrypted = token_manager.encrypt(original)

    assert encrypted != original.encode()
    decrypted = token_manager.decrypt(encrypted)
    assert decrypted == original


def test_encrypt_produces_different_output():
    """Fernet uses random IVs, so same input should produce different ciphertext."""
    token = "same-token"
    enc1 = token_manager.encrypt(token)
    enc2 = token_manager.encrypt(token)

    assert enc1 != enc2
    assert token_manager.decrypt(enc1) == token
    assert token_manager.decrypt(enc2) == token


def test_is_expired_none():
    assert not token_manager.is_expired(None)


def test_is_expired_future():
    from datetime import datetime, timedelta, timezone

    future = datetime.now(timezone.utc) + timedelta(hours=1)
    assert not token_manager.is_expired(future)


def test_is_expired_past():
    from datetime import datetime, timedelta, timezone

    past = datetime.now(timezone.utc) - timedelta(hours=1)
    assert token_manager.is_expired(past)
