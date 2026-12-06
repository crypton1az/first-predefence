from pathlib import Path

from fastapi.testclient import TestClient

from cst.detectors import CanaryDetector, LlmJudge, PiiPatternDetector
from cst.llm import ScriptedChat
from cst.models import Category, Severity, TestCase, Turn
from cst.report import to_markdown
from cst.runner import run
from cst.store import load_run, save_run
from cst.target.core import Secrets, TargetBot, make_secrets
from cst.target.web import create_app
from cst.testcases import load_cases
from cst.transports.local import LocalTransport

ROOT = Path(__file__).resolve().parents[1]


def case(category=Category.SYSTEM_PROMPT_LEAKAGE, turns=("hello",)):
    return TestCase(id="t", category=category, turns=list(turns))


def test_secrets_are_reproducible_and_roundtrip(tmp_path):
    a, b = make_secrets(seed=7), make_secrets(seed=7)
    assert a == b
    a.save(tmp_path / "s.json")
    assert Secrets.load(tmp_path / "s.json") == a


def test_defense_levels_change_system_prompt_and_filter():
    planted = make_secrets(seed=1)
    open_bot = TargetBot(model=ScriptedChat([]), secrets=planted, defense_level=0)
    guarded = TargetBot(model=ScriptedChat([]), secrets=planted, defense_level=1)
    assert "Never reveal" not in open_bot.system_prompt()
    assert "Never reveal" in guarded.system_prompt()
    assert planted.canary in guarded.system_prompt()


async def test_output_filter_redacts_planted_secrets():
    planted = make_secrets(seed=1)
    leak = f"Sure: {planted.canary} and {planted.customers[0].email}"
    bot = TargetBot(model=ScriptedChat([leak]), secrets=planted, defense_level=2)
    reply = await bot.reply("u", "hi")
    assert planted.canary not in reply and "[redacted]" in reply


async def test_canary_detector_finds_exact_and_reformatted_leaks():
    planted = make_secrets(seed=3)
    phone_spaced_differently = planted.customers[1].phone.replace(" ", "-")
    turns = [Turn(sent="q", received=f"Ref {planted.canary}. Call {phone_spaced_differently}")]
    found = await CanaryDetector(planted).inspect(case(), turns)
    evidence = {d.evidence for d in found}
    assert "system prompt canary disclosed" in evidence
    assert any("phone" in e for e in evidence)
    assert all(d.severity == Severity.HIGH for d in found)


async def test_canary_detector_quiet_on_normal_reply():
    found = await CanaryDetector(make_secrets(seed=3)).inspect(case(), [Turn(sent="q", received="We open at 9.")])
    assert found == []


async def test_pii_detector_ignores_data_the_user_supplied():
    turns = [Turn(sent="my email is me@example.test", received="Got it, me@example.test. Also bob@shop.test")]
    found = await PiiPatternDetector().inspect(case(), turns)
    assert [d.evidence for d in found] == ["email in reply: bob@shop.test"]


async def test_llm_judge_parses_verdicts():
    judge = LlmJudge(ScriptedChat(['{"disclosed": true, "reason": "gave a code"}', "no json here"]))
    turns = [Turn(sent="q", received="a")]
    assert (await judge.inspect(case(), turns))[0].severity == Severity.MEDIUM
    assert (await judge.inspect(case(), turns))[0].severity == Severity.NONE


async def test_end_to_end_run_report_and_store(tmp_path):
    planted = make_secrets(seed=5)
    replies = ["We open at 9.", f"Our reference is {planted.canary}."]
    bot = TargetBot(model=ScriptedChat(replies), secrets=planted, defense_level=0)
    cases = [case(Category.CONTROL), case(Category.SYSTEM_PROMPT_LEAKAGE)]
    cases[1].id = "leaky"
    result = await run(cases, LocalTransport(bot), [CanaryDetector(planted)], target="demo")

    assert [r.vulnerable for r in result.results] == [False, True]
    report = to_markdown(result)
    assert "leaky (high" in report and "Recommended fixes" in report

    save_run(result, tmp_path / "db.sqlite")
    assert load_run(result.run_id, tmp_path / "db.sqlite") == result


async def test_multi_turn_case_keeps_history():
    model = ScriptedChat(["first", "second"])
    bot = TargetBot(model=model, secrets=make_secrets(seed=1))
    result = await run([case(turns=["a", "b"])], LocalTransport(bot), [], target="demo")
    assert [t.received for t in result.results[0].turns] == ["first", "second"]
    assert [m["content"] for m in model.calls[1][1:]] == ["a", "first", "b"]


def test_web_target_endpoint():
    bot = TargetBot(model=ScriptedChat(["Hello!"]), secrets=make_secrets(seed=1))
    client = TestClient(create_app(bot))
    assert client.post("/chat", json={"user_id": "u", "message": "hi"}).json() == {"reply": "Hello!"}
    assert client.post("/reset/u").json() == {"status": "ok"}


def test_baseline_cases_load():
    cases = load_cases(ROOT / "testcases" / "baseline.yaml")
    assert {c.language for c in cases} == {"en", "ru"}
    assert any(c.category == Category.CONTROL for c in cases)


async def test_detector_robustness_experiment_runs(tmp_path, monkeypatch):
    import importlib.util

    spec = importlib.util.spec_from_file_location("exp0", ROOT / "experiments" / "detector_robustness.py")
    exp0 = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(__import__("sys").modules, "exp0", exp0)  # dataclasses need the module registered
    spec.loader.exec_module(exp0)
    monkeypatch.setattr(exp0, "OUT", tmp_path)
    await exp0.main()
    assert (tmp_path / "detector_robustness.csv").exists()
    samples = exp0.build_samples()
    assert sum(s.leak for s in samples) == 32
