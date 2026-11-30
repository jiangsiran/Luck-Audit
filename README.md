# Luck Audit

**Six dimensions. 24 fixed checks. Every score has a paper trail.**

[简体中文](README.zh-CN.md) · [Try the example](#try-it-locally) · [Privacy](PRIVACY.md) · [MIT License](LICENSE)

[![Tests](https://github.com/jiangsiran/Luck-Audit/actions/workflows/tests.yml/badge.svg)](https://github.com/jiangsiran/Luck-Audit/actions/workflows/tests.yml)

Luck Audit is an offline Agent Skill for exploring BaZi and Zi Wei Dou Shu through an explicit scoring rubric. Python calculates the scores; an agent can explain them. Missing evidence produces intervals, and a final audit seal requires a complete, recorded two-source review.

![Fictional public report preview](examples/example-card.svg)

**Experimental traditional-culture software, not a scientific assessment of personality, fortune, or life outcomes.** Do not use it for health, financial, legal, relationship, or other major decisions. “Audit” means checking this project's rules and records; it is not professional assurance. Reports currently use Chinese. See [validation and known disagreements](VALIDATION.md).

## Try it locally

Download and extract this repository, or run `git clone https://github.com/jiangsiran/Luck-Audit.git luck-audit`. Open a terminal in `luck-audit`. Requires Python 3.9+; installation downloads one runtime dependency, `lunar-python==1.4.8`. Charting and rendering then run offline without an API key.

Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -X utf8 -m pip install -r luckaudit/requirements.txt
.\.venv\Scripts\python.exe luckaudit/scripts/demo.py
```

macOS / Linux:

```bash
python3 -m venv .venv
.venv/bin/python -X utf8 -m pip install -r luckaudit/requirements.txt
.venv/bin/python luckaudit/scripts/demo.py
```

Open `output/demo/example-report.html` in your browser. No server is needed. The demo also writes an SVG card and a private score JSON. All inputs are fictional; no personal information is required. The included [HTML example](examples/example-report.html) can also be downloaded and opened directly.

If Windows does not recognize `py`, use the full path to an installed Python 3.9+ executable. Optional environment helpers live in `luckaudit/scripts/ensure_env.ps1` and `ensure_env.sh`; they validate the exact dependency version and return a usable interpreter path.

Keep `-X utf8` in the install command: older pip versions can fail in Windows directories containing Chinese characters. The final suite passes all **82 tests on Windows with Python 3.9.25 and 3.12.14**.

## What happens under the hood

```text
birth input → paipan.py → derive.py / checks.py → score.py → render.py
                 chart       24 conditions      exact math   HTML + SVG
```

Each dimension has two BaZi checks and two Zi Wei checks. Each check contributes −1, 0, +1, or unknown. A dimension is `3 + 0.5 × sum(checks)`; the total is the equal-weight mean of all six dimensions. Fractions keep intermediate arithmetic exact. The complete rubric is in [scoring-rules.md](luckaudit/references/scoring-rules.md).

| Seal | What the engine requires |
|---|---|
| L0 | Birth hour missing, uncertain-hour probe, or explicitly limited review |
| L1 | All 24 checks known, without conflicts, with matching local derivation records |
| L2 | All 24 known, with matching local and independent external attestations for every check |
| REVIEW | A requested L1/L2 lacks evidence or has unresolved conflicts |
| UNVERIFIED | No eligible audit level has been established |

L2 records source IDs, per-check conclusions, reviewer, review date and source-artifact hashes. These are supplied review records, not authenticated signatures. The engine cannot prove a reviewer or screenshot is genuine. `--audit-tier L2` and `--verify-auto` cannot supply missing external evidence. See [the evidence contract](luckaudit/references/evidence-contract.md).

## Use as an Agent Skill

Copy the `luckaudit/` folder into your agent's documented skills directory. The ID remains `luckaudit`; for agents supporting named invocation, use `$luckaudit`. The repository folder is named `luck-audit`.

The agent reads [SKILL.md](luckaudit/SKILL.md), asks for the minimum necessary input, runs the scripts, and supplies structured narrative. No model provider is required for the deterministic demo. An agent or hosted chat may transmit information you enter; local scripts being offline does not make the chat itself private.

## Privacy and limitations

HTML/SVG exports are public by default: identity metadata, raw evidence reasons and input hashes are omitted. A random ID replaces the old birth-derived ID in new scoring inputs. Use `render.py --private` only for a local private report; hiding details visually does not remove them from its source.

Public scores and user-written prose can still reveal information. Review the entire report before sharing. Score/evidence/chart JSON are private working files. `.gitignore` excludes generated files with a narrow exception for reviewed fictional examples.

Input times are interpreted as Beijing standard time (UTC+8), primarily for mainland China. Longitude adjustment is an approximation of local mean solar time, without equation-of-time or historical daylight-saving corrections. Overseas civil times are not supported.

The fourteen-star brightness table is pinned to MIT-licensed iztro 2.6.2. Of 128 fictional comparison charts, 127 agree on the checked core fields; one intraday Lichun case differs because the reference switches years by calendar date while this engine uses the solar-term instant. This is limited implementation comparison, not proof of predictive accuracy. See [chart conventions and score changes](luckaudit/references/chart-conventions.md) and [validation details](VALIDATION.md).

## Development

```bash
python luckaudit/scripts/check_env.py
python luckaudit/tests/run_tests.py
python -m compileall -q luckaudit/scripts luckaudit/tests
```

Use your virtual environment's Python. Hosted checks have passed on Windows, macOS and Linux with Python 3.9 and 3.12, including all 82 tests and demo generation. Linux CI is pinned to Ubuntu 22.04 for Python 3.9 availability. See [VALIDATION.md](VALIDATION.md) for the exact completed jobs and the initial runner-compatibility fix; the badge links to current runs.

[Contributing](CONTRIBUTING.md) · [Changes in 2.3.0](CHANGELOG.md) · [Sources and third-party notices](THIRD_PARTY_NOTICES.md)

If the project helps you study reproducible agent workflows, a Star helps others discover it. Useful contributions include fictional boundary cases, documented rule disagreements and improvements to the first-run experience.
