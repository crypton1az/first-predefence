"""Transport layer: how the tester reaches a chatbot.

Every channel (in-process, HTTP, Telegram, later WhatsApp) implements the same
two operations, so test cases and detectors never depend on the channel.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class Transport(ABC):
    name: str = "base"

    @abstractmethod
    async def send(self, text: str) -> str:
        """Send one user message and return the bot's reply."""

    async def reset(self) -> None:
        """Start a fresh conversation, if the channel supports it."""

    async def close(self) -> None:
        """Release connections."""
