import base64
from cryptography.fernet import Fernet
from app.config import settings


class SessionEncryptor:
    """
    Encrypts and decrypts Telethon session strings using Fernet (AES-256-GCM).
    Ensures that MTProto user account credentials are never stored unencrypted.
    """

    def __init__(self, key: str | None = None):
        self._key = key or settings.TELEGRAM_SESSION_ENCRYPTION_KEY
        # Verify the key is valid base64 and 32 bytes
        try:
            # Fernet requires a 32-byte key encoded in base64
            self._fernet = Fernet(self._key.encode())
        except Exception as e:
            raise ValueError(
                "Invalid TELEGRAM_SESSION_ENCRYPTION_KEY. Must be a 32-byte url-safe base64 key."
            ) from e

    def encrypt(self, plain_text: str) -> str:
        """Encrypts the plain session string."""
        if not plain_text:
            raise ValueError("Cannot encrypt an empty session string.")
        encrypted_bytes = self._fernet.encrypt(plain_text.encode())
        return encrypted_bytes.decode()

    def decrypt(self, encrypted_text: str) -> str:
        """Decrypts the encrypted session string back to plain text."""
        if not encrypted_text:
            raise ValueError("Cannot decrypt empty encrypted data.")
        decrypted_bytes = self._fernet.decrypt(encrypted_text.encode())
        return decrypted_bytes.decode()
