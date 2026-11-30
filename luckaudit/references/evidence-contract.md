# v2.3 evidence contract / 核验记录

`--audit-tier` requests a level; the engine decides whether the input qualifies. Counts and truth-table scoring remain separate from the seal. Changing the requested tier cannot create external evidence.

All evidence records require nonblank `source`, `locator`, `value`, and boolean `verified`. A known check must reference existing evidence IDs. Unknown, conflicting or unverified checks do not receive a point score.

For L1, every one of the 24 checks needs a matching verified local record:

```json
{
  "source": "paipan.py 2.3.0",
  "source_id": "luckaudit-offline",
  "origin": "local",
  "locator": "D1B1",
  "value": "Observed fields and rule reasoning",
  "check_id": "D1B1",
  "positive": false,
  "negative": false,
  "verified": true
}
```

`score.py --birth ... --audit-tier L1 --emit-evidence private/evidence.json` produces those records. Create the `private/` directory first. For L2, each check must also reference a verified external record with the same boolean conclusions:

```json
{
  "source": "Independent chart provider and version",
  "source_id": "independent-provider",
  "origin": "external",
  "locator": "Private chart image page and exact field",
  "value": "Observed fields and how both conditions were reviewed",
  "check_id": "D1B1",
  "positive": false,
  "negative": false,
  "verified": true,
  "reviewer": "Reviewer alias",
  "reviewed_at": "2026-11-30",
  "artifact_sha256": "REPLACE_WITH_ACTUAL_64_HEX_SHA256"
}
```

The placeholder hash intentionally fails validation. Hash the actual source file locally, for example `python -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('private/chart.png').read_bytes()).hexdigest())"`. Do not upload that file or its metadata to the repository.

Add both evidence IDs to the corresponding check. `source` and `source_id` must distinguish the local and external providers; copying the same provider under different evidence IDs is not independent review. Record all unresolved disagreements as `data_conflict: true`. Check the actual source's table and time conventions, especially the known differences in `VALIDATION.md`. Resolve a conflict only with an explicit documented interpretation; do not change booleans just to obtain L2.

The engine checks all 24 records, matching conclusions, review metadata and hash shape. It cannot authenticate providers, verify possession of a file from a hash alone, or guarantee that a human actually reviewed a screenshot. L2 is a statement about the submitted review record, not a digital signature or independent certification.

Old v2.2 evidence remains readable but usually lacks these attestation fields. Recreate local evidence and perform the external review before requesting a new seal. The one-check example in `scoring-rules.md` is a partial schema illustration, not a complete L1 or L2 input.
