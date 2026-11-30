# Changelog

## 2.3.0 — 2026-11-30

Release preparation based on the six-dimension, **24-check** v2.2.0 archive.

- Replaced the personal test fixture with fictional inputs and recalculated pillar expectations, hidden stems and four-transformation-related assertions.
- Random anonymous input IDs; public HTML/SVG by default; explicit private mode; removed public raw reasoning and metadata fallbacks.
- L1/L2 seals now require complete, matching per-check evidence. L2 additionally requires an independent external attestation for every check. Missing/conflicting records receive REVIEW. No automatic inference of L2 from nonzero coverage.
- Retained all six dimensions, thresholds, weights, Fraction arithmetic, unknown intervals and the existing chart architecture.
- Replaced the inherited fourteen-star brightness table with the pinned MIT iztro 2.6.2 table (168 cells, 15 changes). Data version is recorded in new charts and score JSON; public HTML identifies the table. This can change scores: the fictional `2005-06-16 08:00` female sample moves from D4=1.5/D5=3.0 to D4=2.5/D5=4.0, with displayed mean 3.1 → 3.4. The six-dimensional formula is unchanged. See [the complete data-change record](luckaudit/references/chart-conventions.md).
- Corrected the swapped Tian Kui / Tian Yue positions for Xin years to 午 / 寅, following the same upstream implementation. Their combined counting in this rubric means this correction does not change scores.
- Expanded reference comparison to 128 fictional cases under aligned calendar settings. Added independent Hong Kong Observatory solar-term boundary checks and recorded the reference's date-level Lichun difference.
- Verified all 82 tests on Windows / Python 3.9.25 and 3.12.14. Installation helpers use UTF-8 mode to avoid older pip encoding failures in Chinese paths.
- Published to `jiangsiran/Luck-Audit`; hosted checks also passed across Windows, macOS and Linux with Python 3.9/3.12. Pinned Linux CI to Ubuntu 22.04 after the initial `ubuntu-latest` image (26.04) could not install Python 3.9. Completed job links are in [VALIDATION.md](VALIDATION.md).
- Exact dependency-version checks, public-export and seal regressions, documented independent reference comparisons.
- MIT license, English/Chinese README, privacy and contribution documents, fictional runnable demo and a CI matrix.

Compatibility: v2.2.0 evidence JSON can still be scored, but legacy evidence may no longer qualify for a seal. Old records without a table identifier are marked `legacy-unspecified`; loading them does not recalculate their chart conditions. Regenerate from the original input to adopt the new data table, then rebuild review records. Public rendering intentionally removes identity titles and raw reasons. Use `--private` for local private reports.

## 2.2.0

Historical input: offline charting, six dimensions / 24 checks, approximate longitude correction, hour probes, scoring and HTML/SVG rendering. This repository does not include the original private archive or its history.
