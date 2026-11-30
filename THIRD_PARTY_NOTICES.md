# Sources and third-party notices

## Project content

On 2026-11-30 the project owner confirmed that the inherited star tables, brightness tables, 《什么叫命好》 six-dimension text and scoring rules are original or authorized for redistribution under MIT. This records the owner's permission; it is not an independent chain-of-title investigation. Copyright for project contributions is stated in [LICENSE](LICENSE).

The owner subsequently authorized using an explicitly sourced open-source brightness table and disclosing score changes. v2.3.0 therefore replaces the inherited fourteen-star brightness data with the pinned iztro 2.6.2 data below. Other inherited rule interpretations remain project conventions; no particular historical book edition or proprietary chart table is asserted as a verified source. Traditional concepts are not scientific evidence of predictive validity.

| Material | Location | Provenance / limitation |
|---|---|---|
| Calendar conversion and Eight Characters | `lunar-python==1.4.8` | 6tail; pinned MIT dependency |
| Fourteen-star brightness table | `luckaudit/scripts/brightness.py`, `luckaudit/tests/fixtures/brightness-source.json` | Adapted from iztro 2.6.2, MIT; 168 source cells; attributed below |
| Zi Wei placements | `luckaudit/scripts/paipan.py` | Inherited project algorithm; Xin-year Tian Kui / Tian Yue corrected with upstream `getKuiYueIndex` |
| Six dimensions, 24 checks, weights | `luckaudit/references/scoring-rules.md`, `luckaudit/scripts/checks.py`, `luckaudit/scripts/score.py` | Project rubric, not a validated psychometric instrument |
| Narrative framework and safety guidance | `luckaudit/references/` | Supplied project content; owner-authorized |
| City longitude table | `luckaudit/scripts/paipan.py` | Rounded project lookup values; approximate correction only |
| Independent reference outputs | `luckaudit/tests/fixtures/iztro-reference.json` | Computed locally from iztro 2.6.2 using fictional inputs |
| Solar-term boundary references | `luckaudit/references/chart-conventions.md` | Hong Kong Observatory calendar facts; linked, no calendar PDF redistributed |

## lunar-python 1.4.8

[PyPI release](https://pypi.org/project/lunar-python/1.4.8/) · [source repository](https://github.com/6tail/lunar-python) · [upstream license](https://github.com/6tail/lunar-python/blob/master/LICENSE)

MIT License — Copyright (c) 2020 6tail. The dependency is installed separately; its source is not bundled. Full notice: [lunar-python-MIT.txt](licenses/lunar-python-MIT.txt).

## iztro 2.6.2

[Release](https://www.npmjs.com/package/iztro/v/2.6.2) · [versioned source table](https://github.com/SylarLong/iztro/blob/v2.6.2/src/data/stars.ts) · [star placement source](https://github.com/SylarLong/iztro/blob/v2.6.2/src/star/location.ts) · [versioned license](https://github.com/SylarLong/iztro/blob/v2.6.2/LICENSE)

MIT License — **Copyright (c) 2023 All Contributors**. The fourteen-star brightness arrays are translated into a Chinese-keyed Python dictionary and included with an original-enum test fixture. Source Git blob: `25514c3426e1ac3966d422649de16d901f311867`. The Xin-year Tian Kui / Tian Yue pair follows the same release's `getKuiYueIndex`. Full notice: [iztro-MIT.txt](licenses/iztro-MIT.txt).

The full iztro runtime is neither bundled nor required by this project's runtime. It was used separately to produce fictional comparison fixtures; the repository includes a reproduction script. See [validation](VALIDATION.md) for the fixed distribution hash and limitations. Copies of the project MIT license and both third-party notices also reside inside `luckaudit/` so copying the standalone Skill preserves attribution.
