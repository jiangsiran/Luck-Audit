# Privacy / 隐私说明

The Python runtime makes no network requests while charting, scoring or rendering. Dependency installation contacts a package index. Your agent/chat host has its own data policy.

## Public and private files

- New scores use a random `anon-…` ID, not a birth timestamp or an unsalted birth hash. IDs are intentionally not stable across runs; scores remain deterministic for the same inputs and rule version. For reproducible fixtures only, provide an explicit fictional `--subject-id`.
- `render.py` defaults to public HTML/SVG. Identity metadata, names in title fields, chart/evidence JSON, raw check reasons, birth-dependent boundary flags and input digests are not exported. Known identity strings and common date/time formats in narrative are scrubbed.
- Public output still contains score patterns and narrative. Arbitrary prose may include names, contact details, locations or indirect identifying facts that the renderer cannot recognize. This is data minimization, not a guarantee of anonymity. Review prose and filenames before sharing.
- `--private` explicitly permits personal metadata in the HTML source. Its display toggle is only visual masking. `--show-birth-default` requires `--private`. `--strip-private` remains a public-mode compatibility alias and conflicts with `--private`.
- Chart, evidence, score and probe JSON remain private, even when `subject_id` is anonymous. Do not publish them or real screenshots. `input_digest` is an integrity aid, not encryption or anonymization.

## Git and local storage

Use `output/` or `private/` for personal files. `.gitignore` excludes report formats, JSON, archives and images, with exact exceptions for fictional examples and test fixtures. Git ignore rules do not remove already tracked files or prevent `git add -f`. Inspect staged changes before each publication.

Public examples are fictional. No original archive, original personal fixture or historical repository is included. Local shell history and agent transcripts may contain input values; consider the data policy of the application you use. The tool has no remote deletion, telemetry, account or retention service. Delete local files when no longer needed.

中文要点：公开报告默认去除结构化身份信息，私人报告必须显式选择。任意手写正文仍需人工复查；全部原始 JSON 与命盘截图都应保留在本地。随机 ID、视觉隐藏、哈希摘要都不能替代完整的隐私管理。
