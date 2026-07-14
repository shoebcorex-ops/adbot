import asyncio
import logging
from typing import Dict
from contextlib import asynccontextmanager
from telethon import TelegramClient
from telethon.sessions import StringSession
from app.core.encryption import SessionEncryptor

logger = logging.getLogger(__name__)

class TelegramClientFactory:
    def __init__(self):
        self.encryptor = SessionEncryptor()
        self._clients: Dict[int, TelegramClient] = {}
        self._locks: Dict[int, asyncio.Lock] = {}

    def _get_lock(self, account_id: int) -> asyncio.Lock:
        if account_id not in self._locks:
            self._locks[account_id] = asyncio.Lock()
        return self._locks[account_id]

    @asynccontextmanager
    async def get_client(
        self,
        account_id: int,
        api_id: int,
        api_hash: str,
        encrypted_session: str
    ):
        async with self._get_lock(account_id):
            client = self._clients.get(account_id)
            if client:
                if not client.is_connected():
                    try:
                        await client.connect()
                    except Exception as e:
                        logger.warning(f"Failed to reconnect pooled client: {e}")
                        client = None

            if not client:
                session_str = self.encryptor.decrypt(encrypted_session)
                session = StringSession(session_str)
                client = TelegramClient(
                    session=session,
                    api_id=api_id,
                    api_hash=api_hash,
                    connection_retries=3,
                    timeout=10,
                    auto_reconnect=True
                )
                await client.connect()
                self._clients[account_id] = client

            try:
                yield client
            finally:
                pass

    @staticmethod
    def get_temp_client(api_id: int, api_hash: str) -> TelegramClient:
        return TelegramClient(StringSession(), api_id, api_hash, connection_retries=1, timeout=5)

    @staticmethod
    def create_from_string(session_str: str, api_id: int, api_hash: str) -> TelegramClient:
        return TelegramClient(StringSession(session_str), api_id, api_hash, connection_retries=2, timeout=5)

    async def close_client(self, account_id: int) -> None:
        async with self._get_lock(account_id):
            client = self._clients.pop(account_id, None)
            if client and client.is_connected():
                await client.disconnect()

    async def shutdown_all(self) -> None:
        for aid in list(self._clients.keys()):
            await self.close_client(aid)

client_factory = TelegramClientFactory()
