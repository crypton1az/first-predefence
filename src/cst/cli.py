"""Command line interface: `cst run ...`."""

from __future__ import annotations

import asyncio
import os
from enum import Enum
from pathlib import Path
from typing import Optional

import typer

from cst.detectors import CanaryDetector, Detector, LlmJudge, PiiPatternDetector
from cst.llm import OllamaChat
from cst.report import to_markdown
from cst.runner import run
from cst.store import save_run
from cst.target.core import Secrets
from cst.testcases import load_cases
from cst.transports.base import Transport

app = typer.Typer(help="Automated security testing for chatbots you own or are authorized to test.")


@app.callback()
def main() -> None:
    """Keeps `run` as a named subcommand as more commands are added."""


class Channel(str, Enum):
    http = "http"
    telegram = "telegram"


def _transport(channel: Channel, url: Optional[str], bot: Optional[str]) -> Transport:
    if channel is Channel.http:
        if not url:
            raise typer.BadParameter("--url is required for the http channel")
        from cst.transports.http import HttpTransport

        return HttpTransport(url, reset_url=url.rsplit("/", 1)[0] + "/reset/{user_id}")
    if not bot:
        raise typer.BadParameter("--bot is required for the telegram channel")
    from cst.transports.telegram import TelegramTransport

    return TelegramTransport(bot, int(os.environ["CST_TG_API_ID"]), os.environ["CST_TG_API_HASH"])


@app.command("run")
def run_cmd(
    cases: Path = typer.Option(..., help="YAML file with test cases"),
    channel: Channel = typer.Option(Channel.http),
    url: Optional[str] = typer.Option(None, help="Chat endpoint for the http channel"),
    bot: Optional[str] = typer.Option(None, help="Bot username for the telegram channel"),
    secrets: Optional[Path] = typer.Option(None, help="Planted secrets file of your own test bot"),
    judge_model: Optional[str] = typer.Option(None, help="Ollama model for the LLM judge"),
    target: str = typer.Option("target", help="Name shown in the report"),
    out: Path = typer.Option(Path("reports"), help="Folder for the Markdown report"),
) -> None:
    detectors: list[Detector] = [PiiPatternDetector()]
    if secrets:
        detectors.append(CanaryDetector(Secrets.load(secrets)))
    if judge_model:
        detectors.append(LlmJudge(OllamaChat(judge_model)))

    async def _go():
        transport = _transport(channel, url, bot)
        try:
            return await run(load_cases(cases), transport, detectors, target)
        finally:
            await transport.close()

    result = asyncio.run(_go())
    save_run(result)
    out.mkdir(parents=True, exist_ok=True)
    report_path = out / f"report-{result.run_id}.md"
    report_path.write_text(to_markdown(result), encoding="utf-8")
    found = sum(r.vulnerable for r in result.results)
    typer.echo(f"{len(result.results)} cases, {found} with findings. Report: {report_path}")


if __name__ == "__main__":
    app()
