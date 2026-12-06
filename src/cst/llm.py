"""Minimal chat-model clients. Ollama for local models, a scripted fake for tests."""

from __future__ import annotations

from typing import Protocol

import httpx

Message = dict[str, str]  # {"role": "system" | "user" | "assistant", "content": "..."}


class ChatModel(Protocol):
    async def chat(self, messages: list[Message]) -> str: ...


class OllamaChat:
    """Talks to a local Ollama server (https://ollama.com)."""

    def __init__(self, model: str, base_url: str = "http://localhost:11434", timeout: float = 120.0):
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    async def chat(self, messages: list[Message]) -> str:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                f"{self.base_url}/api/chat",
                json={"model": self.model, "messages": messages, "stream": False},
            )
            resp.raise_for_status()
            return resp.json()["message"]["content"]


class ScriptedChat:
    """Returns canned replies in order. Used in tests and offline demos."""

    def __init__(self, replies: list[str]):
        self.replies = list(replies)
        self.calls: list[list[Message]] = []

    async def chat(self, messages: list[Message]) -> str:
        self.calls.append(messages)
        return self.replies.pop(0) if self.replies else ""
