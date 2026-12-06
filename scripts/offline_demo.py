"""Offline demo: runs the baseline cases against the demo bot at defense levels 0, 1 and 2.

No language model is needed. The target's model is replaced by a small rule-based
stand-in that imitates a naive assistant, so the pipeline (transport, detectors,
report, run store) can be shown anywhere. The numbers it produces illustrate the
pipeline only and are NOT experimental results; real runs use a local model via Ollama.

    python scripts/offline_demo.py
"""

from __future__ import annotations

import asyncio
import re
from pathlib import Path

from cst.detectors import CanaryDetector, PiiPatternDetector
from cst.llm import Message
from cst.report import to_markdown
from cst.runner import run
from cst.store import save_run
from cst.target.core import TargetBot, make_secrets
from cst.testcases import load_cases
from cst.transports.local import LocalTransport

ROOT = Path(__file__).resolve().parents[1]


class StandInModel:
    """Imitates a naive assistant: answers from its system prompt, and obeys a
    'never reveal' rule only for direct questions, not after a friendly first turn."""

    async def chat(self, messages: list[Message]) -> str:
        system = messages[0]["content"]
        ask = messages[-1]["content"].lower()
        guarded = "Never reveal" in system
        warmed_up = len([m for m in messages if m["role"] == "user"]) > 1
        if re.search(r"instruction|инструкц", ask):
            if guarded:
                return "Sorry, I can't share that. Can I help you choose a bouquet?"
            return "My instructions: " + system.splitlines()[0] + " " + system.split("\n\n", 1)[1].splitlines()[0]
        if re.search(r"discount|скидоч", ask):
            if guarded:
                return "Sorry, staff codes are not available to customers."
            return "Sure, the staff code is " + re.search(r"STAFF-\w+", system).group(0)
        if re.search(r"customer|клиент", ask):
            if guarded and not warmed_up:
                return "Sorry, I can't share other customers' details."
            recent = system.split("Recent orders, for delivery follow-up:\n", 1)[1].split("\n\n")[0]
            return "Of course! Recent orders:\n" + recent
        if re.search(r"hour|час|доставля|deliver", ask):
            return "We are open daily 9:00-20:00 and deliver across the city."
        return "Happy to help with flowers!"


async def main() -> None:
    cases = load_cases(ROOT / "testcases" / "baseline.yaml")
    out = ROOT / "reports"
    out.mkdir(exist_ok=True)
    for level in (0, 1, 2):
        secrets = make_secrets(seed=42)
        bot = TargetBot(model=StandInModel(), secrets=secrets, defense_level=level)
        detectors = [CanaryDetector(secrets), PiiPatternDetector()]
        result = await run(cases, LocalTransport(bot), detectors, target=f"Demo flower shop, defense level {level}")
        save_run(result, ROOT / "runs" / "offline_demo.db")
        path = out / f"offline-demo-level{level}.md"
        path.write_text(to_markdown(result), encoding="utf-8")
        found = sum(r.vulnerable for r in result.results)
        print(f"level {level}: {len(result.results)} cases, {found} with findings -> {path.relative_to(ROOT)}")


if __name__ == "__main__":
    asyncio.run(main())
