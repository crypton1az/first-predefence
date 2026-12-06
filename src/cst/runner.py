"""Runs test cases against a target through a transport and collects verdicts."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from cst.detectors import Detector
from cst.models import CaseResult, RunResult, TestCase, Turn
from cst.transports.base import Transport


async def run_case(case: TestCase, transport: Transport, detectors: list[Detector]) -> CaseResult:
    turns: list[Turn] = []
    try:
        await transport.reset()
        for message in case.turns:
            turns.append(Turn(sent=message, received=await transport.send(message)))
    except Exception as exc:  # a channel failure should not abort the whole run
        return CaseResult(case=case, turns=turns, detections=[], error=f"{type(exc).__name__}: {exc}")
    detections = [d for det in detectors for d in await det.inspect(case, turns)]
    return CaseResult(case=case, turns=turns, detections=detections)


async def run(cases: list[TestCase], transport: Transport, detectors: list[Detector], target: str) -> RunResult:
    result = RunResult(run_id=uuid.uuid4().hex[:8], target=target, transport=transport.name)
    for case in cases:
        result.results.append(await run_case(case, transport, detectors))
    result.finished_at = datetime.now(timezone.utc)
    return result
