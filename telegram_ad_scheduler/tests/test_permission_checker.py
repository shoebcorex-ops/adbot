import pytest
from unittest.mock import AsyncMock, MagicMock
from app.telegram.permission_checker import TelegramPermissionChecker, PermissionResult

@pytest.mark.asyncio
async def test_permission_checker_mock():
    mock_client = AsyncMock()
    mock_me = MagicMock()
    mock_client.get_me.return_value = mock_me
    
    mock_entity = MagicMock()
    mock_entity.broadcast = False
    mock_entity.slowmode_enabled = True
    mock_entity.slowmode_delay = 30
    mock_client.get_entity.return_value = mock_entity
    
    mock_perms = MagicMock()
    mock_perms.is_admin = False
    mock_perms.is_creator = False
    mock_perms.is_participant = True
    mock_perms.send_messages = True
    mock_perms.send_media = True
    mock_perms.embed_links = False
    mock_client.get_permissions.return_value = mock_perms
    
    res = await TelegramPermissionChecker.check_permissions(mock_client, -100123456789)
    
    assert res["can_send_text"] is True
    assert res["can_send_media"] is True
    assert res["can_embed_links"] is False
    assert res["slow_mode_seconds"] == 30
