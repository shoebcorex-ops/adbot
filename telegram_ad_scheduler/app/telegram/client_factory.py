import asyncio
import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Dict
from telethon import TelegramClient
from telethon.sessions import StringSession
from app.core.encryption import SessionEncryptor
from app.enums import AccountStatus

logger = logging.getLogger(__name__)


class TelegramClientFactory:
    """
    Centralized factory for Telethon clients.
    Handles StringSession decryption, initialization, connection safety,
    and concurrent client pooling.
    """

    def __init__(self):
        self.encryptor = SessionEncryptor()
        # In-memory client cache to reuse safe connection handlers where practical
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
    ) -> AsyncGenerator[TelegramClient, None]:
        """
        Retrieves or initializes a TelegramClient for the specified account.
        Decrypts the session exclusively in application memory and guarantees safe cleanup.
        """
        async with self._get_lock(account_id):
            client = self._clients.get(account_id)

            if client:
                if not client.is_connected():
                    try:
                        await client.connect()
                    except Exception as e:
                        logger.error(f"Failed to reconnect cached client {account_id}: {e}")
                        client = None

            if not client:
                try:
                    # Decrypt session string in-memory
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
                    logger.info(f"Initialized new Telethon client connection for account {account_id}")
                except Exception as e:
                    logger.error(f"Failed to initialize TelegramClient for account {account_id}: {e}")
                    raise

            try:
                yield client
            finally:
                # We yield the client for use. We don't disconnect immediately to allow pooling,
                # but we clean up dead connections or provide a separate close mechanism during shutdown.
                pass

    async def close_account_client(self, account_id: int) -> None:
        """Disconnects and removes client from memory pool."""
        async with self._get_lock(account_id):
            client = self._clients.pop(account_id, None)
            if client:
                try:
                    if client.is_connected():
                        await client.disconnect()
                        logger.info(f"Successfully disconnected client for account {account_id}")
                except Exception as e:
                    logger.error(f"Error disconnecting client {account_id}: {e}")

    async def shutdown_all(self) -> None:
        """Closes all clients cleanly on application shutdown."""
        logger.info("Shutting down all active Telethon clients...")
        account_ids = list(self._clients.keys())
        for aid in account_ids:
            await self.close_account_client(aid)


client_factory = TelegramClientFactory()
