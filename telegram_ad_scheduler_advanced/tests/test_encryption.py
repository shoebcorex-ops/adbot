import pytest
from app.core.encryption import SessionEncryptor

def test_fernet_session_encryption():
    key = SessionEncryptor.generate_key()
    encryptor = SessionEncryptor(key=key)
    
    original = "StringSession_12345abcdef"
    encrypted = encryptor.encrypt(original)
    
    assert encrypted != original
    assert encryptor.decrypt(encrypted) == original
