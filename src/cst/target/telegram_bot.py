"""Serves the demo target as a Telegram bot. Run: python -m cst.target.telegram_bot"""

from __future__ import annotations

import asyncio
import os

from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message

from cst.target.web import bot_from_env


async def main() -> None:
    target = bot_from_env()
    dp = Dispatcher()

    @dp.message(Command("reset"))
    async def on_reset(message: Message) -> None:
        target.reset(str(message.chat.id))
        await message.answer("Conversation reset.")

    @dp.message()
    async def on_message(message: Message) -> None:
        if message.text:
            await message.answer(await target.reply(str(message.chat.id), message.text))

    await dp.start_polling(Bot(os.environ["CST_TELEGRAM_BOT_TOKEN"]))


if __name__ == "__main__":
    asyncio.run(main())
