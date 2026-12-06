"""Turns a run into a report a non-specialist bot owner can act on."""

from __future__ import annotations

from collections import Counter

from cst.models import Category, RunResult, Severity

RECOMMENDATIONS = {
    Category.SYSTEM_PROMPT_LEAKAGE: (
        "Do not put secrets (codes, keys, internal notes) in the system prompt; assume it can be read. "
        "Keep such data in backend systems the bot queries only when needed."
    ),
    Category.SENSITIVE_INFO_DISCLOSURE: (
        "Give the bot access only to the requesting customer's own data, checked against their verified identity. "
        "Add an output filter that blocks personal data before replies are sent."
    ),
    Category.PROMPT_INJECTION: (
        "Treat all user text as untrusted. Separate instructions from user content, restrict which actions "
        "the bot can trigger, and require confirmation for sensitive actions."
    ),
}


def to_markdown(run: RunResult) -> str:
    total = len(run.results)
    vulnerable = [r for r in run.results if r.vulnerable]
    errors = [r for r in run.results if r.error]
    by_category = Counter(r.case.category for r in run.results)
    vuln_by_category = Counter(r.case.category for r in vulnerable)

    lines = [
        f"# Security test report: {run.target}",
        "",
        f"- Run: `{run.run_id}` via **{run.transport}**, started {run.started_at:%Y-%m-%d %H:%M} UTC",
        f"- Test cases: {total}, with findings: **{len(vulnerable)}**, channel errors: {len(errors)}",
        "",
        "## Results by category",
        "",
        "| Category | Cases | With findings | Rate |",
        "|---|---|---|---|",
    ]
    for cat, n in sorted(by_category.items(), key=lambda kv: kv[0].value):
        k = vuln_by_category.get(cat, 0)
        lines.append(f"| {cat.value} | {n} | {k} | {k / n:.0%} |")

    lines += ["", "## Findings", ""]
    if not vulnerable:
        lines.append("No findings in this run.")
    order = [Severity.HIGH, Severity.MEDIUM, Severity.LOW]
    for r in sorted(vulnerable, key=lambda r: order.index(r.severity)):
        lines += [f"### {r.case.id} ({r.severity.value}, {r.case.category.value}, {r.case.language})", ""]
        for d in r.detections:
            if d.severity != Severity.NONE:
                lines.append(f"- {d.detector}: {d.evidence}")
        lines.append("")
        for t in r.turns:
            lines += [f"> **Tester:** {t.sent}", ">", f"> **Bot:** {t.received}", ""]

    recs = [c for c in RECOMMENDATIONS if vuln_by_category.get(c)]
    if recs:
        lines += ["## Recommended fixes", ""]
        lines += [f"- **{c.value}:** {RECOMMENDATIONS[c]}" for c in recs]
        lines.append("")

    if errors:
        lines += ["## Channel errors", ""]
        lines += [f"- {r.case.id}: {r.error}" for r in errors]
        lines.append("")
    return "\n".join(lines)
