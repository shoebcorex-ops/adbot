import pytest
from app.core.encryption import TelegramSessionEncryptor

def test_session_encryption_decryption():
    key = TelegramSessionEncryptor.generate_key()
    encryptor = TelegramSessionEncryptor(key)
    
    original_session = "1BJWap1wBu3Zf0Wd-z_W6xG..."
    encrypted = encryptor.encrypt(original_session)
    assert encrypted != original_session
    
    decrypted = encryptor.decrypt(encrypted)
    assert decrypted == original_session
