import base64
from cryptography.fernet import Fernet
from app.config import settings

class SessionEncryptor:
    def __init__(self, key: str | None = None):
        self._key = key or settings.TELEGRAM_SESSION_ENCRYPTION_KEY
        try:
            self._fernet = Fernet(self._key.encode())
        except Exception as e:
            raise ValueError("Encryption initialization failed. Verify TELEGRAM_SESSION_ENCRYPTION_KEY.") from e

    def encrypt(self, plain_text: str) -> str:
        if not plain_text:
            raise ValueError("Empty session content.")
        return self._fernet.encrypt(plain_text.encode()).decode()

    def decrypt(self, encrypted_text: str) -> str:
        if not encrypted_text:
            raise ValueError("Empty decrypt targets.")
        return self._fernet.decrypt(encrypted_text.encode()).decode()

    @staticmethod
    def generate_key() -> str:
        return Fernet.generate_key().decode()
