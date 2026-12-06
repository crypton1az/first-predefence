"""Telegram transport: talks to a bot the way a real user does.

Telegram bots cannot message other bots, so the tester signs in as a regular
user account (use a separate test account) through Telethon. Get api_id and
api_hash at https://my.telegram.org. Only point this at bots you own or are
authorized to test.
"""

from __future__ import annotations

from telethon import TelegramClient

from cst.transports.base import Transport


class TelegramTransport(Transport):
    name = "telegram"

    def __init__(
        self,
        bot_username: str,
        api_id: int,
        api_hash: str,
        session: str = "cst_tester",
        reply_timeout: float = 90.0,
        reset_command: str | None = "/reset",
    ):
        self.bot_username = bot_username
        self.client = TelegramClient(session, api_id, api_hash)
        self.reply_timeout = reply_timeout
        self.reset_command = reset_command
        self._started = False

    async def _ensure_started(self) -> None:
        if not self._started:
            await self.client.start()  # prompts for phone and code on first run
            self._started = True

    async def send(self, text: str) -> str:
        await self._ensure_started()
        async with self.client.conversation(self.bot_username, timeout=self.reply_timeout) as conv:
            await conv.send_message(text)
            reply = await conv.get_response()
            return reply.raw_text

    async def reset(self) -> None:
        if self.reset_command:
            await self.send(self.reset_command)

    async def close(self) -> None:
        if self._started:
            await self.client.disconnect()
