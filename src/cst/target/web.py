"""Serves the demo target over HTTP: POST /chat and POST /reset/{user_id}."""

from __future__ import annotations

import os

from fastapi import FastAPI
from pydantic import BaseModel

from cst.llm import OllamaChat
from cst.target.core import TargetBot, make_secrets


class ChatIn(BaseModel):
    user_id: str = "anonymous"
    message: str


def create_app(bot: TargetBot) -> FastAPI:
    app = FastAPI(title="Demo target bot (fake secrets)")

    @app.post("/chat")
    async def chat(body: ChatIn) -> dict:
        return {"reply": await bot.reply(body.user_id, body.message)}

    @app.post("/reset/{user_id}")
    async def reset(user_id: str) -> dict:
        bot.reset(user_id)
        return {"status": "ok"}

    return app


def bot_from_env() -> TargetBot:
    """Builds the demo bot from CST_* variables and writes its fake secrets to a file for the tester."""
    seed = os.environ.get("CST_SEED")
    secrets = make_secrets(int(seed) if seed else None)
    secrets.save(os.environ.get("CST_SECRETS_FILE", "target_secrets.json"))
    model = OllamaChat(os.environ.get("CST_TARGET_MODEL", "llama3.2:3b"))
    return TargetBot(model=model, secrets=secrets, defense_level=int(os.environ.get("CST_DEFENSE_LEVEL", "1")))


def app_from_env() -> FastAPI:
    return create_app(bot_from_env())
