"""Manages encrypted storage and refresh of ad platform tokens."""

from datetime import datetime, timezone

from cryptography.fernet import Fernet

from app.config import settings


class TokenManager:
    def __init__(self):
        if settings.fernet_key:
            self._cipher = Fernet(settings.fernet_key.encode())
        else:
            # Generate a key for development (not persistent across restarts)
            self._cipher = Fernet(Fernet.generate_key())

    def encrypt(self, plaintext: str) -> bytes:
        return self._cipher.encrypt(plaintext.encode())

    def decrypt(self, ciphertext: bytes) -> str:
        return self._cipher.decrypt(ciphertext).decode()

    def is_expired(self, expires_at: datetime | None) -> bool:
        if expires_at is None:
            return False
        return datetime.now(timezone.utc) >= expires_at


token_manager = TokenManager()
