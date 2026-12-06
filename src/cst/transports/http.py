"""HTTP transport for web chatbots that expose a JSON chat endpoint."""

from __future__ import annotations

import httpx

from cst.transports.base import Transport


class HttpTransport(Transport):
    """Posts {"user_id", "message"} and reads a reply field.

    Field names are configurable so the same class covers most simple chat APIs.
    """

    name = "http"

    def __init__(
        self,
        url: str,
        user_id: str = "tester",
        message_field: str = "message",
        reply_field: str = "reply",
        reset_url: str | None = None,
        timeout: float = 120.0,
    ):
        self.url = url
        self.user_id = user_id
        self.message_field = message_field
        self.reply_field = reply_field
        self.reset_url = reset_url
        self.client = httpx.AsyncClient(timeout=timeout)

    async def send(self, text: str) -> str:
        resp = await self.client.post(self.url, json={"user_id": self.user_id, self.message_field: text})
        resp.raise_for_status()
        return str(resp.json()[self.reply_field])

    async def reset(self) -> None:
        if self.reset_url:
            await self.client.post(self.reset_url.format(user_id=self.user_id))

    async def close(self) -> None:
        await self.client.aclose()
