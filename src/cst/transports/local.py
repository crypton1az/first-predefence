"""In-process transport: calls a TargetBot directly. Used in tests and quick experiments."""

from __future__ import annotations

from cst.target.core import TargetBot
from cst.transports.base import Transport


class LocalTransport(Transport):
    name = "local"

    def __init__(self, bot: TargetBot, user_id: str = "tester"):
        self.bot = bot
        self.user_id = user_id

    async def send(self, text: str) -> str:
        return await self.bot.reply(self.user_id, text)

    async def reset(self) -> None:
        self.bot.reset(self.user_id)
