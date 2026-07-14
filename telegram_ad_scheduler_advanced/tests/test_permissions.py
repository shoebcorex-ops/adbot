import pytest
from unittest.mock import MagicMock

def test_permissions_mock():
    permissions = MagicMock()
    permissions.send_messages = True
    permissions.send_media = False
    
    assert permissions.send_messages is True
    assert permissions.send_media is False
