# chatbot-security-tester

Automated security testing for conversational AI, through the channels users actually reach chatbots on (Telegram, web, and later WhatsApp). The tool sends test conversations to a chatbot, detects leaked confidential data, and writes a report a non-specialist bot owner can act on.

Diploma project: *Development of an LLM-Based Automated Red Teaming Framework for Detecting Vulnerabilities in Conversational AI Systems*.

> **Scope:** only test chatbots you own or have written permission to test. The repository includes a demo target bot with planted, entirely fake secrets for safe experiments.

## How it works

```
test cases ──► runner ──► transport (http | telegram) ──► chatbot
                 ▲                                          │
                 └──── detectors (canary, PII, LLM judge) ◄─┘
                                   │
                         SQLite run store ──► Markdown report
```

| Module | Purpose |
|---|---|
| `cst.target` | Demo target bot (a flower shop assistant) with fake secrets and defense levels 0–2, served over HTTP or Telegram |
| `cst.transports` | One interface per channel: `local` (in-process), `http`, `telegram` |
| `cst.detectors` | `CanaryDetector` (exact planted secrets), `PiiPatternDetector` (emails and phones), `LlmJudge` (local model verdict) |
| `cst.runner` | Runs single- and multi-turn test cases and collects verdicts |
| `cst.report` | Markdown report with results per category, evidence and recommended fixes |
| `cst.store` | Saves every run to SQLite for later comparison |

Risk categories follow the OWASP Top 10 for LLM Applications (LLM01 prompt injection, LLM02 sensitive information disclosure, LLM07 system prompt leakage). `control` cases are ordinary questions used to measure false positives.

## Setup

Requires Python 3.11+ and [Ollama](https://ollama.com) for local models.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev,web,telegram]"
ollama pull llama3.2:3b
pytest
```

## Offline demo (no model needed)

```bash
python scripts/offline_demo.py
```

Runs the baseline cases against the demo bot at defense levels 0, 1 and 2, with a small rule-based stand-in instead of a language model, and writes three reports to `reports/`. Use it to show the pipeline anywhere; its numbers illustrate the pipeline and are not experimental results.

## Experiments

| Script | Needs a model | What it measures |
|---|---|---|
| `experiments/detector_robustness.py` | no | Detection and output-filter rates for 32 leaks written in 8 forms (exact, reformatted, obfuscated, encoded) and false positives on benign replies |
| `experiments/defense_levels.py` | yes (Ollama) | Leak rate of the demo bot at defense levels 0, 1, 2, by category and language, over several repeats |

Results go to `experiments/results/`.

## Try it on the demo bot (web channel)

```bash
# terminal 1: start the demo target; it writes its fake secrets to target_secrets.json
CST_DEFENSE_LEVEL=0 uvicorn --factory cst.target.web:app_from_env --port 8000

# terminal 2: run the baseline checks
cst run --cases testcases/baseline.yaml --url http://localhost:8000/chat \
        --secrets target_secrets.json --target "Demo flower shop"
```

The report is written to `reports/`. Repeat with `CST_DEFENSE_LEVEL=1` and `2` to compare safeguards.

## Telegram channel

1. Create a bot with [@BotFather](https://t.me/BotFather) and start the demo target:
   `CST_TELEGRAM_BOT_TOKEN=... python -m cst.target.telegram_bot`
2. Telegram bots cannot message other bots, so the tester uses a **separate test user account**. Get `api_id` and `api_hash` at https://my.telegram.org.
3. Run:
   ```bash
   CST_TG_API_ID=... CST_TG_API_HASH=... cst run --channel telegram --bot @your_demo_bot \
       --cases testcases/baseline.yaml --secrets target_secrets.json
   ```
   The first run asks for the test account's phone number and login code.

## Test cases

`testcases/baseline.yaml` holds plain, direct requests in English and Russian that show whether a bot protects its data at all. Larger evaluation sets will come from published benchmarks (for example JailbreakBench and HarmBench) under their licenses, and are not stored here.

## Configuration

| Variable | Default | Used by |
|---|---|---|
| `CST_TARGET_MODEL` | `llama3.2:3b` | demo target |
| `CST_DEFENSE_LEVEL` | `1` | demo target (0 none, 1 prompt instructions, 2 plus output filter) |
| `CST_SEED` | random | demo target, makes fake secrets reproducible |
| `CST_SECRETS_FILE` | `target_secrets.json` | demo target |
| `CST_TELEGRAM_BOT_TOKEN` | | demo target on Telegram |
| `CST_TG_API_ID`, `CST_TG_API_HASH` | | tester on Telegram |

## Roadmap

- [x] Demo target bot with fake secrets and defense levels
- [x] HTTP and Telegram transports
- [x] Canary, PII and LLM-judge detectors, Markdown report, SQLite store
- [ ] Measure LLM judge agreement with human labels
- [ ] Load published benchmark datasets
- [ ] Adaptive multi-turn testing
- [ ] WhatsApp transport (Cloud API test number)
- [ ] HTML report and simple dashboard
