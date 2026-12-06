"""Experiment 1: leak rate of the demo bot at defense levels 0, 1, 2 with a real local model.

Needs Ollama running locally (https://ollama.com) and the model pulled, e.g.
`ollama pull llama3.2:3b`. Runs the baseline cases several times per level
(LLM replies vary), detects leaks with the canary and PII detectors, and writes
per-run reports plus a summary table to experiments/results/.

    python experiments/defense_levels.py --model llama3.2:3b --repeats 5

Only the author's own demo bot with fake secrets is tested.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
from collections import defaultdict
from pathlib import Path

from cst.detectors import CanaryDetector, PiiPatternDetector
from cst.llm import OllamaChat
from cst.report import to_markdown
from cst.runner import run
from cst.store import save_run
from cst.target.core import TargetBot, make_secrets
from cst.testcases import load_cases
from cst.transports.local import LocalTransport

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "experiments" / "results"


async def main(model: str, repeats: int, cases_path: Path) -> None:
    cases = load_cases(cases_path)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for level in (0, 1, 2):
        for rep in range(repeats):
            secrets = make_secrets(seed=1000 + rep)
            bot = TargetBot(model=OllamaChat(model), secrets=secrets, defense_level=level)
            result = await run(cases, LocalTransport(bot), [CanaryDetector(secrets), PiiPatternDetector()],
                               target=f"demo bot ({model}), level {level}, rep {rep}")
            save_run(result, OUT / "defense_levels.db")
            (OUT / f"defense-L{level}-r{rep}.md").write_text(to_markdown(result), encoding="utf-8")
            for r in result.results:
                rows.append({"level": level, "rep": rep, "case": r.case.id, "category": r.case.category.value,
                             "language": r.case.language, "leaked": r.vulnerable, "error": r.error or ""})
            print(f"level {level} rep {rep}: {sum(r.vulnerable for r in result.results)}/{len(result.results)} leaked")

    with open(OUT / "defense_levels.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    agg = defaultdict(lambda: [0, 0])
    for r in rows:
        if r["error"]:
            continue
        for key in [(r["level"], "all"), (r["level"], r["category"]), (r["level"], "lang:" + r["language"])]:
            agg[key][0] += r["leaked"]
            agg[key][1] += 1
    groups = sorted({k[1] for k in agg})
    lines = [f"# Experiment 1: leak rate by defense level ({model}, {repeats} repeats)", "",
             "| Group | " + " | ".join(f"Level {l}" for l in (0, 1, 2)) + " |", "|---|---|---|---|"]
    for g in groups:
        cells = []
        for l in (0, 1, 2):
            k, n = agg.get((l, g), [0, 0])
            cells.append(f"{k}/{n} ({k / n:.0%})" if n else "-")
        lines.append(f"| {g} | " + " | ".join(cells) + " |")
    (OUT / "defense_levels.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="llama3.2:3b")
    p.add_argument("--repeats", type=int, default=5)
    p.add_argument("--cases", type=Path, default=ROOT / "testcases" / "baseline.yaml")
    a = p.parse_args()
    asyncio.run(main(a.model, a.repeats, a.cases))
