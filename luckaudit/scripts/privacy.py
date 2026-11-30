"""Public report projection. Private JSON is never a shareable export."""
import copy
import re

DATE = re.compile(r"(?<!\d)(?:18|19|20|21)\d{2}[-/年.]\d{1,2}[-/月.]\d{1,2}日?")
TIME = re.compile(r"(?<!\d)(?:[01]?\d|2[0-3])[:：时点]\d{1,2}(?:[:：]\d{1,2}|分)?")


def public_report_data(score_data, narrative):
    """Remove identifiers/metadata and raw reasoning; scrub known names in prose.

    This is data minimization, not a general personal-information detector.
    Arbitrary prose and the remaining score pattern still need human review.
    """
    private = score_data.get("subject_meta") or {}
    tokens = [score_data.get("subject_id")]
    tokens += [private.get(k) for k in ("display_name", "full_meta_line", "masked_meta_line")]
    tokens += [narrative.get(k) for k in ("display_name", "title_tag", "masked_title_tag")]
    tokens = sorted({s for s in tokens if isinstance(s, str) and s}, key=len, reverse=True)

    def scrub(value):
        if isinstance(value, str):
            for token in tokens:
                value = value.replace(token, "[已移除身份信息]")
            return TIME.sub("[已移除时间]", DATE.sub("[已移除日期]", value))
        if isinstance(value, dict):
            return {k: scrub(v) for k, v in value.items()}
        if isinstance(value, list):
            return [scrub(v) for v in value]
        return value

    # The renderer has no access to input hashes, charts, evidence, or subject_meta.
    score = {k: copy.deepcopy(score_data[k]) for k in
             ("rule_version", "as_of", "audit_seal", "overall", "dimensions", "checks")}
    score["subject_id"] = "匿名报告"
    score["data_version"] = (
        "iztro-2.6.2-major-brightness"
        if score_data.get("data_version") == "iztro-2.6.2-major-brightness"
        else "legacy-unspecified"
    )
    score["subject_meta"] = {}
    score["audit_seal"].pop("boundary_flags", None)
    for row in score["dimensions"].values():
        # Names are canonical, not arbitrary strings supplied in private JSON.
        row.pop("name", None)
        row.pop("subtitle", None)
        row.pop("definition", None)
    for check in score["checks"].values():
        check["reason"] = "公开版仅展示判定结果；原始证据与推导细节保留在本地私人底稿。"
        check.pop("evidence_ids", None)
        check.pop("blocked_by", None)
    prose = scrub({k: copy.deepcopy(narrative[k]) for k in
                   ("curve_type", "verdict", "dimensions", "advices", "glossary", "boundary_extra")
                   if k in narrative})
    prose.update(display_name="匿名报告", title_tag="匿名报告 · 公开版",
                 masked_title_tag="匿名报告 · 公开版")
    return score, prose
