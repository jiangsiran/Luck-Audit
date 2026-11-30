# v2.3.0 validation / 发布验证记录

Date: 2026-11-30. Scope: release hardening of the supplied **six-dimension / 24-check** project. No new astrology features or scoring weights were introduced. With the owner's authorization, the brightness data were replaced by a pinned, attributed MIT source; score changes are disclosed below.

## Automated regression

- Original archive baseline: **48/48 passed** after installing `lunar-python==1.4.8`.
- Final suite: **82/82 passed on Windows with Python 3.9.25**, and **82/82 with Python 3.12.14**. Syntax compilation passed.
- Coverage includes legacy scoring invariants, chart boundaries, derivation regressions, all 24 possible one-item omissions for L2, missing/duplicate/conflicting source attestations, local-only attempted upgrades, unknown-hour routing, public-export metadata fallbacks, stale masked titles, raw-reason removal, HTML escaping, version mismatch rejection and CLI privacy-mode conflicts.
- Independent fixtures cover 128 fictional charts, all 168 major-star brightness cells, the corrected Xin-year Tian Kui / Tian Yue positions, and minute-bracketed Qingming / Lichun boundaries from Hong Kong Observatory calendars.
- Rule consistency checks cover the 24 documented IDs, boolean truth table, equal weighting and targeted derivation cases. They do **not** formally prove that every natural-language rule or chart convention is correct.
- Skill frontmatter validator passed; YAML/JSON and SVG XML parsed; PowerShell environment helper returned an exact-version interpreter; Bash helper passed `bash -n` syntax validation.

## New-user install and reports

A separate directory with spaces and a fresh Python 3.12 virtual environment was used to install only `requirements.txt`. `lunar_python==1.4.8` was the sole application dependency; the full suite and demo succeeded. The final suite also passed in a separate Python 3.9 environment. Old pip on that interpreter initially failed with a GBK decoding error in a Chinese path; reinstalling with `python -X utf8 -m pip` succeeded. Both README commands and environment helpers now use UTF-8 mode for dependency installation.

The demo writes score JSON, public HTML and SVG, and works from an unrelated current directory. Included input, narrative and reports are fictional. A copied standalone Skill retains its project and third-party licenses; the one-command demo's default inputs belong to the full repository's `examples/` directory.

HTML/SVG generation and source-level privacy checks passed. **Browser visual acceptance is not complete**: the in-app browser timed out against the local HTTP preview, and its security policy rejected access to `file://`. No browser security settings were changed or bypassed. Actual mobile/WeChat display has not been verified.

GitHub Actions has a 3-OS × 2-Python matrix. At the prepublication audit, macOS/Linux execution remained unverified. Hosted execution has now passed for every combination, as documented below.

## GitHub publication checks — 2026-11-30

The 53 reviewed files were uploaded to [jiangsiran/Luck-Audit](https://github.com/jiangsiran/Luck-Audit), with the remote Git blob hashes checked against local file bytes. The original private archive, local environments and validation scratch files were excluded. GitHub recognizes the MIT license; English/Chinese READMEs, fictional examples and the workflow are present.

The initial hosted run exposed an environment issue: `ubuntu-latest` resolved to Ubuntu 26.04, for which `setup-python` could not find Python 3.9. Tests did not start in that job. The workflow was corrected to `ubuntu-22.04`; application code was unchanged. The following completed jobs cover all six combinations; macOS/Python 3.9 is cited from the initial run, and the other five from the corrected run.

| Hosted environment | Completed evidence |
|---|---|
| Ubuntu 22.04 / Python 3.9 | [Passed: 82 tests, compilation and demo](https://github.com/jiangsiran/Luck-Audit/actions/runs/46433409672/job/141898864749) |
| Ubuntu 22.04 / Python 3.12 | [Passed: 82 tests, compilation and demo](https://github.com/jiangsiran/Luck-Audit/actions/runs/46433409672/job/141898864759) |
| Windows / Python 3.9 | [Passed: 82 tests, compilation and demo](https://github.com/jiangsiran/Luck-Audit/actions/runs/46433409672/job/141898864757) |
| Windows / Python 3.12 | [Passed: 82 tests, compilation and demo](https://github.com/jiangsiran/Luck-Audit/actions/runs/46433409672/job/141898864923) |
| macOS / Python 3.9 | [Passed: 82 tests, compilation and demo](https://github.com/jiangsiran/Luck-Audit/actions/runs/46433129449/job/141897887160) |
| macOS / Python 3.12 | [Passed: 82 tests, compilation and demo](https://github.com/jiangsiran/Luck-Audit/actions/runs/46433409672/job/141898864947) |

The application files in the initial and corrected runs are identical; the intervening change only pins the Linux runner. These are completed execution records, separate from browser/mobile visual acceptance. The [workflow page](https://github.com/jiangsiran/Luck-Audit/actions/workflows/tests.yml) shows live status for subsequent runs.

## Independent chart comparison

Reference: **iztro 2.6.2**, computed locally. Explicit configuration is `yearDivide: 'exact'`, `horoscopeDivide: 'exact'`, `dayDivide: 'forward'`; `astro.bySolar(date, timeIndex, gender, false, 'zh-CN')` disables leap-month half-month adjustment to align with this project's convention. No real birth data were sent to an external service.

The fixed UMD file came from [the versioned distribution](https://cdn.jsdelivr.net/npm/iztro@2.6.2/dist/iztro.min.js).
SHA-256: `85d58ec8059d03cc82a1db628ff24a4c1c3a666ac8e0bcc8976d3b25f44a5b0f`.

Reference outputs and exact differences are in `luckaudit/tests/fixtures/`. To reproduce, download the UMD file separately, verify its hash, then run `node tools/collect-iztro-reference.cjs /path/to/iztro.cjs /path/to/reference.json`. The runtime library is not bundled or needed by Luck Audit; the attributed brightness data and its MIT notice are bundled.

Across **128 fictional samples** (8 targeted cases plus 10 years × 12 time branches):

- **127 cases agree** on four pillars, Ming/Shen palaces, five-element bureau, fourteen major-star positions and brightness, thirteen core auxiliary-star positions and their four transformations.
- **1 explained boundary difference remains**: `2024-02-04 10:00`. Luck Audit uses `癸卯 乙丑 戊戌 丁巳`; iztro uses `甲辰 乙丑 戊戌 丁巳`. The reference switches years on the Lichun calendar date, while this project switches at the actual solar-term instant. The year-stem difference also affects the bureau and major stars. This case is explicitly excluded from the 127-case agreement claim.
- [Hong Kong Observatory's 2024 almanac](https://www.hko.gov.hk/en/gts/astron2024/files/HKO_almanac_2024.pdf) places Lichun at February 4, 16:27 UTC+8. Tests bracket this minute with 16:25 and 16:29. The local 10:00 pre-boundary result is retained intentionally.
- The earlier Qingming month discrepancy disappeared after aligning the reference settings. The [HKO April 2023 calendar](https://www.hko.gov.hk/en/gts/astron2023/files/2023cal04.pdf) independently places Qingming on April 5 at 09:13; tests bracket it with 09:12 and 09:14.
- Brightness now follows the pinned upstream table: **168 source cells checked, 15 values changed** from the supplied v2.2.0. This is a transfer-consistency check after adopting the same source, not independent proof that the source table is authoritative. In the original 8 cases, one fictional sample changes D4 1.5 → 2.5 and D5 3.0 → 4.0; the demo's scores do not change. Full cell list and compatibility details are in [chart-conventions.md](luckaudit/references/chart-conventions.md).

The comparison is not comprehensive calibration. It does not certify every date, all auxiliary stars, all luck cycles, historical DST, all leap-month branches or every narrative claim. The grid concentrates on one day per year and is not a representative accuracy sample. Any personal L2 review must check its actual cited evidence and resolve disagreements; synthetic fixtures do not grant L2 to a user's chart.

## Release checklist

| Item | Result |
|---|---|
| Remove identified personal fixture and aliases | Done in source and archive; fictional pillar expectations recalculated |
| Fix H5/SVG private-data fallback | Done; public defaults and regression coverage |
| Fix incomplete/single-source L2 | Done; record-based gate and REVIEW state |
| Science statement and source notices | Done; owner permission recorded; attributed upstream MIT table |
| Full automated regression | Done locally; 82 tests on each of Python 3.9 and 3.12 |
| MIT License | Included, with both upstream notices in repository and standalone Skill |
| English/Chinese README | Included |
| GitHub Actions | All six platform/Python combinations have completed passing jobs; links above |
| Fictional public demo | Complete JSON/HTML/SVG and runnable input; visual acceptance pending |
| Fresh install and successful report | Verified on Windows; UTF-8 install commands documented |

**Publication disposition:** v2.3.0 source is public with MIT licensing, complete examples and documented hosted execution. Broad independent chart accuracy and browser/mobile visual acceptance are not claimed complete. No GitHub Release object or hosted report site was created.
