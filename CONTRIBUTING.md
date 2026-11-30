# Contributing

Use fictional data only. Do not open issues with real birth details, private reports or screenshots of someone else's chart.

1. Create a virtual environment and install `luckaudit/requirements.txt`.
2. Run `python luckaudit/tests/run_tests.py` and the demo before submitting changes.
3. For a rule change, identify the check IDs, explain the intended interpretation, cite a source and update the documentation and behavioral tests together. Do not silently alter thresholds or weights.
4. For a chart discrepancy, provide a fictional timestamp, timezone/day-boundary convention, pinned versions, actual versus expected fields, and a reproducible independent source.
5. Check `git diff --cached` for private JSON, personal names, contact details and birth data. Only reviewed fictional files belong in `examples/` and test fixtures.

Contributions must be original or authorized for redistribution under MIT. Preserve third-party notices. L2 fixtures must be marked synthetic; do not fabricate a real review. Regex safety checks are only a limited aid and do not establish comprehensive content safety.

Keep the Skill ID `luckaudit`. Proposed capabilities, rule changes and score reinterpretations should be discussed separately from release-hardening fixes.
