#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compute Luck Audit v2.3 scores (新六维 24 项等权架构).

新六维定义（6 维等权 × 每维 4 项 = 24 项固定观察点）：
  · D1 人生性价比 —— 付出与所得是否匹配
  · D2 能量不打架 —— 内在驱动力是否存在冲突
  · D3 危机有助力 —— 是否具备化解困境的条件
  · D4 好运接得住 —— 能否承载机会、财富与责任
  · D5 识别好东西 —— 能否辨别真正有价值的人和事
  · D6 生活体验感 —— 人能否感受到生活的幸福与满足

三种审计签章模式：
  · L1 初审版（--birth ... --audit-tier L1）：离线排盘直出完整 24 项六维分数，无需主观凑分。
  · L2 终审版（--input evidence.json [--audit-tier L2]）：对照外部命盘截图双源复核后计算。
  · L0 半盘/探针版（--unknown-hour 或 --probe-shichens "未,申"）：时辰未知或模糊时段定盘。
"""
import argparse
import hashlib
import json
import sys
import re
from uuid import uuid4
from datetime import date
from decimal import Decimal, ROUND_HALF_UP, ROUND_FLOOR, ROUND_CEILING
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

VERSION = "2.3.0"
SUPPORTED_VERSIONS = {"2.2.0", VERSION}

ROWS = (
    ("D1", "人生性价比", "付出与所得是否匹配"),
    ("D2", "能量不打架", "内在驱动力是否存在冲突"),
    ("D3", "危机有助力", "是否具备化解困境的条件"),
    ("D4", "好运接得住", "能否承载机会、财富与责任"),
    ("D5", "识别好东西", "能否辨别真正有价值的人和事"),
    ("D6", "生活体验感", "人能否感受到生活的幸福与满足"),
)
ROW_NAMES = {row: name for row, name, _ in ROWS}
ROW_SUBTITLES = {row: desc for row, _, desc in ROWS}
SUFFIXES = ("B1", "B2", "Z1", "Z2")
CHECK_IDS = {row + suffix for row, _, _ in ROWS for suffix in SUFFIXES}
TOTAL_CHECKS = len(CHECK_IDS)  # 24

AUDIT_BADGES = {
    "REVIEW": {
        "tier": "REVIEW",
        "badge": "待复核 · 证据缺失或冲突",
        "description": "尚未满足所请求等级的证据条件；分数仅反映当前可核验项目。",
    },
    "L0": {
        "tier": "L0",
        "badge": "半盘审阅 · 待定盘补全",
        "description": "出生时辰未定，仅展示已锁定区间与定盘线索，不排定完整总分与名次。",
    },
    "L1": {
        "tier": "L1",
        "badge": "初审回执 · 离线排盘口径",
        "description": "基于本地排盘引擎直出完整六维初审；若遇晚子时、交节气或需核对细盘杂曜，可补发测测截图升至终审。",
    },
    "L2": {
        "tier": "L2",
        "badge": "终审签章 · 双源核验一致",
        "description": "已完成离线脚本与外部命盘来源交叉复核。",
    },
    "UNVERIFIED": {
        "tier": "UNVERIFIED",
        "badge": "底稿待核 · 仅展示理论区间",
        "description": "自动推导初值尚未确认审计等级或人工复核，暂不输出点分。",
    },
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"重复 JSON 键: {key}")
        result[key] = value
    return result


def summary(values, multiplier=Fraction(1, 2)):
    known = [x for x in values if x is not None]
    missing = len(values) - len(known)
    low = Fraction(3) + multiplier * (sum(known) - missing)
    high = Fraction(3) + multiplier * (sum(known) + missing)
    return {
        "score": float(low) if not missing else None,
        "range": [float(low), float(high)],
        "known_checks": len(known),
        "total_checks": len(values),
        "status": "complete" if not missing else "unscored" if not known else "partial",
    }


def six_mean(values):
    """六维等权算术平均：(D1 + D2 + D3 + D4 + D5 + D6) / 6。"""
    return sum(values[row] for row, _, _ in ROWS) / 6


def displayed(value, rounding=ROUND_HALF_UP):
    number = Decimal(value.numerator) / Decimal(value.denominator)
    return format(number.quantize(Decimal("0.1"), rounding=rounding), ".1f")


def _evidence_matches(item, cid, check, origin):
    """A source label alone cannot attest to a per-check review."""
    return (item.get("verified") is True and item.get("origin") == origin
            and item.get("check_id") == cid and nonblank(item.get("source_id"))
            and type(item.get("positive")) is bool
            and type(item.get("negative")) is bool
            and item["positive"] == check.get("positive")
            and item["negative"] == check.get("negative"))


def _valid_review_date(value):
    try:
        return isinstance(value, str) and date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def _infer_audit_seal(conventions, coded, evidence, boundary_flags=None):
    requested = conventions.get("audit_tier")
    missing = [cid for cid, chk in coded.items() if chk["value"] is None]
    no_local, no_dual = [], []
    for cid, chk in coded.items():
        refs = [evidence[eid] for eid in chk["evidence_ids"]]
        local = [e for e in refs if _evidence_matches(e, cid, chk, "local")]
        external = [e for e in refs if _evidence_matches(e, cid, chk, "external")
                    and nonblank(e.get("reviewer"))
                    and _valid_review_date(e.get("reviewed_at"))
                    and re.fullmatch(r"[0-9a-fA-F]{64}", str(e.get("artifact_sha256", "")))]
        # Whitespace/case differences do not turn one provider into two sources.
        independent = any(
            a["source_id"].strip().casefold() != b["source_id"].strip().casefold()
            and a["source"].strip().casefold() != b["source"].strip().casefold()
            for a in local for b in external
        )
        if not local:
            no_local.append(cid)
        # Do not cherry-pick an agreeing pair while another cited source disagrees
        # or has an incomplete attestation.
        if not independent or len(local) + len(external) != len(refs):
            no_dual.append(cid)
    if not conventions["birth_time_known"] or requested == "L0":
        tier = "L0"
    elif requested == "L2":
        tier = "L2" if not missing and not no_dual else "REVIEW"
    elif requested == "L1":
        tier = "L1" if not missing and not no_local else "REVIEW"
    elif missing and any(chk.get("data_conflict") for chk in coded.values()):
        tier = "REVIEW"
    else:
        tier = "UNVERIFIED"
    seal = dict(AUDIT_BADGES[tier])
    seal.update(requested_tier=requested, missing_check_ids=missing,
                missing_local_check_ids=no_local, missing_dual_check_ids=no_dual)
    if boundary_flags:
        seal["boundary_flags"] = list(boundary_flags)
    return seal


def calculate(data):
    require(isinstance(data, dict), "输入必须是 JSON 对象")
    allowed = {"rule_version", "subject_id", "as_of", "conventions",
               "evidence", "checks", "subject_meta"}
    require(not (set(data) - allowed), f"未知顶层字段: {sorted(set(data) - allowed)}")
    rv = data.get("rule_version")
    require(rv in SUPPORTED_VERSIONS, f"rule_version 必须为 {VERSION}")
    require(nonblank(data.get("subject_id")), "缺少 subject_id")
    require(nonblank(data.get("as_of")), "缺少 as_of")
    try:
        parsed_date = date.fromisoformat(data["as_of"])
    except (TypeError, ValueError):
        raise ValueError("as_of 必须为有效的 YYYY-MM-DD 日期") from None
    require(parsed_date.isoformat() == data["as_of"], "as_of 必须使用 YYYY-MM-DD")

    conventions = data.get("conventions")
    require(isinstance(conventions, dict), "缺少 conventions 对象")
    for key in ("chart_source", "calendar", "timezone", "day_boundary", "ziwei_year_boundary"):
        require(nonblank(conventions.get(key)), f"conventions 缺少 {key}")
    require(type(conventions.get("birth_time_known")) is bool, "birth_time_known 必须为布尔值")

    evidence = data.get("evidence", {})
    checks = data.get("checks", {})
    require(isinstance(evidence, dict), "evidence 必须为对象")
    require(isinstance(checks, dict), "checks 必须为对象")
    require(not (set(checks) - CHECK_IDS), f"未知观察项: {sorted(set(checks) - CHECK_IDS)}")
    for eid, item in evidence.items():
        require(nonblank(eid) and isinstance(item, dict), f"无效证据: {eid}")
        for key in ("source", "locator", "value"):
            require(nonblank(item.get(key)), f"证据 {eid} 缺少 {key}")
        require(type(item.get("verified")) is bool, f"证据 {eid} 的 verified 必须为布尔值")

    coded = {}
    for row, _, _ in ROWS:
        for suffix in SUFFIXES:
            cid = row + suffix
            if cid not in checks:
                coded[cid] = {"value": None, "status": "unknown", "mixed": False,
                              "evidence_ids": [], "reason": "未提供该观察项", "blocked_by": ["未提供该观察项"]}
                continue
            check = checks[cid]
            require(isinstance(check, dict), f"{cid} 必须为对象")
            permitted = {"positive", "negative", "data_conflict", "evidence_ids", "reason"}
            require(not (set(check) - permitted), f"{cid} 含未知字段")
            require("positive" in check and "negative" in check, f"{cid} 必须填写 positive/negative")
            for key in ("positive", "negative"):
                require(check[key] is None or type(check[key]) is bool,
                        f"{cid}.{key} 只接受 true、false、null")
            conflict = check.get("data_conflict", False)
            require(type(conflict) is bool, f"{cid}.data_conflict 必须为布尔值")
            require(nonblank(check.get("reason")), f"{cid} 缺少条件判定说明 reason")
            ids = check.get("evidence_ids", [])
            require(isinstance(ids, list) and all(nonblank(eid) for eid in ids),
                    f"{cid}.evidence_ids 必须为字符串数组")
            require(len(ids) == len(set(ids)), f"{cid} 存在重复证据引用")
            require(all(eid in evidence for eid in ids), f"{cid} 引用了不存在的证据")
            positive, negative = check["positive"], check["negative"]
            if any(evidence[eid].get("check_id") == cid
                   and type(evidence[eid].get("positive")) is bool
                   and type(evidence[eid].get("negative")) is bool
                   and (evidence[eid]["positive"] != positive
                        or evidence[eid]["negative"] != negative)
                   for eid in ids):
                conflict = True
            known = positive is not None and negative is not None
            if known and not conflict:
                require(ids, f"{cid} 的已知判断必须引用证据，不能无证据填零")
            blocked = []
            if not conventions["birth_time_known"]:
                blocked.append("时辰未确认；四柱/紫微依赖项待核")
            if conflict:
                blocked.append("同一字段存在未解决的数据冲突")
            if not known:
                blocked.append("正负条件尚未全部核实")
            if ids and not all(evidence[eid]["verified"] for eid in ids):
                blocked.append("引用了未核验证据")
            value = int(positive) - int(negative) if known and not blocked else None
            coded[cid] = {
                "positive": positive, "negative": negative, "data_conflict": conflict,
                "value": value, "status": "known" if value is not None else "unknown",
                "mixed": bool(positive and negative) if value is not None else False,
                "evidence_ids": ids, "reason": check["reason"], "blocked_by": blocked,
            }

    dimensions = {}
    evidence_uses = {eid: [] for eid in evidence}
    for cid, check in coded.items():
        for eid in check["evidence_ids"]:
            evidence_uses[eid].append(cid)

    for row, name, desc in ROWS:
        ids = [row + suffix for suffix in SUFFIXES]
        values = [coded[cid]["value"] for cid in ids]
        result = summary(values)
        bscore = summary(values[:2], Fraction(1))
        zscore = summary(values[2:], Fraction(1))
        signs = {value for value in values if value is not None and value != 0}
        balance_type = (
            "unknown" if result["score"] is None else
            "mixed" if len(signs) == 2 or any(coded[cid]["mixed"] for cid in ids) else
            "neutral" if not signs else "positive" if 1 in signs else "negative"
        )
        opposing = (bscore["score"] is not None and zscore["score"] is not None
                    and (bscore["score"] - 3) * (zscore["score"] - 3) < 0)
        insight_tags = []
        if opposing:
            insight_tags.append("双轨反差")
        if balance_type == "mixed":
            insight_tags.append("利弊同源")
        result.update({
            "name": name,
            "subtitle": desc,
            "definition": desc,
            "check_ids": ids,
            "mixed_checks": [cid for cid in ids if coded[cid]["mixed"]],
            "systems": {"bazi": bscore, "ziwei": zscore},
            "balance_type": balance_type,
            "opposing_systems": opposing,
            "insight_tags": insight_tags,
        })
        dimensions[row] = result

    complete = all(dim["score"] is not None for dim in dimensions.values())
    lower = six_mean({key: Fraction(str(dim["range"][0])) for key, dim in dimensions.items()})
    upper = six_mean({key: Fraction(str(dim["range"][1])) for key, dim in dimensions.items()})
    strongest, lowest = [], []
    tied = False
    if complete:
        scores = {key: dim["score"] for key, dim in dimensions.items()}
        high_score, low_score = max(scores.values()), min(scores.values())
        tied = high_score == low_score
        if not tied:
            strongest = [key for key, value in scores.items() if value == high_score]
            lowest = [key for key, value in scores.items() if value == low_score]

    digest = hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False,
                                       separators=(",", ":")).encode()).hexdigest()
    overall_known = sum(check["value"] is not None for check in coded.values())
    subject_meta = data.get("subject_meta") or {}
    require(isinstance(subject_meta, dict), "subject_meta 必须为对象")
    boundary_flags = subject_meta.get("boundary_flags")

    out = {
        "rule_version": rv,
        "subject_id": data["subject_id"],
        "as_of": data["as_of"],
        "input_digest": digest,
        "engine_version": VERSION,
        "data_version": conventions.get("brightness_table", "legacy-unspecified"),
        "audit_seal": _infer_audit_seal(conventions, coded, evidence, boundary_flags),
        "conventions": conventions,
        "evidence": evidence,
        "checks": coded,
        "dimensions": dimensions,
        "overall": {
            "status": "complete" if complete else "incomplete",
            "mean_exact": str(lower) if complete else None,
            "mean_display": displayed(lower) if complete else None,
            "range_exact": [str(lower), str(upper)],
            "range_display": ([displayed(lower), displayed(upper)] if complete else
                              [displayed(lower, ROUND_FLOOR), displayed(upper, ROUND_CEILING)]),
            "known_checks": overall_known,
            "total_checks": TOTAL_CHECKS,
            "complete_rows": sum(dim["score"] is not None for dim in dimensions.values()),
            "total_rows": len(ROWS),
            "all_rows_equal": tied,
            "strongest": strongest,
            "relative_lowest": lowest,
            "attention_rows": [key for key, dim in dimensions.items()
                               if dim["score"] is not None and dim["score"] <= 2.5],
            "opposing_rows": [key for key, dim in dimensions.items() if dim["opposing_systems"]],
            "mixed_rows": [key for key, dim in dimensions.items() if dim["balance_type"] == "mixed"],
        },
        "reused_evidence": {eid: ids for eid, ids in evidence_uses.items() if len(ids) > 1},
        "note": "自定义命理解读计分；资料范围不是统计置信区间，覆盖率不是预测准确率。",
    }
    if subject_meta:
        out["subject_meta"] = subject_meta
    return out


def _extract_subject_meta(chart, yunxian_ctx=None, label=None):
    inp = chart.get("input", {})
    gender_cn = "男" if inp.get("gender") == "male" else "女"
    pillars = chart.get("bazi", {}).get("pillars", {})
    day_pillar = pillars.get("day") or ""
    zw = chart.get("ziwei") or {}
    ming_stars = []
    if zw.get("palaces") and zw.get("mingong"):
        ming_stars = zw["palaces"][zw["mingong"]].get("main_stars", [])
    star_label = "".join(ming_stars) + "坐命" if ming_stars else ("命宫借星" if zw.get("palaces") else "前三柱简盘")
    masked_line = f"{label or ('某' + gender_cn + '盘')} · {day_pillar}日主 · {star_label}"
    city_txt = inp.get("resolved_city") or inp.get("city") or ("已校经度" if inp.get("longitude") else "北京时间")
    full_line = f"{chart.get('resolved_solar', inp.get('birth', ''))} · {gender_cn} · {city_txt}"

    meta = {
        "display_name": label or f"{day_pillar}日主",
        "gender_cn": gender_cn,
        "masked_meta_line": masked_line,
        "full_meta_line": full_line,
        "pillars": pillars,
        "mingong_main_stars": ming_stars,
        "shengong_gong": zw.get("shengong_gong"),
        "wuxingju": zw.get("wuxingju"),
        "boundary_flags": chart.get("completeness", {}).get("boundary_flags", []),
        "chart_notes": chart.get("notes", []),
    }
    if yunxian_ctx:
        if yunxian_ctx.get("current_dayun"):
            meta["current_dayun"] = yunxian_ctx["current_dayun"]
        if yunxian_ctx.get("current_daxian"):
            meta["current_daxian"] = {
                "ages": yunxian_ctx["current_daxian"].get("ages"),
                "gong": yunxian_ctx["current_daxian"].get("gong"),
                "branch": yunxian_ctx["current_daxian"].get("branch"),
            }
        if yunxian_ctx.get("liunian_ganzhi"):
            meta["liunian_ganzhi"] = yunxian_ctx["liunian_ganzhi"]
    return meta


def build_from_birth(birth, gender, as_of, longitude=None,
                     eval_year=None, verify_auto=False,
                     calendar="solar", leap_month=False, shichen=None,
                     unknown_hour=False, city=None,
                     audit_tier=None, subject_id=None, label=None):
    """自动推导层：排盘 → 机械推导 24 项先天观察点 → 组装规范化 evidence.json 结构。"""
    import paipan as paipan_mod
    import derive as derive_mod
    import checks as checks_mod

    parsed_as_of = date.fromisoformat(as_of)
    eff_eval_year = eval_year if eval_year is not None else parsed_as_of.year

    chart = paipan_mod.generate_chart(
        birth, gender=gender, longitude=longitude, city=city,
        eval_year=eff_eval_year, calendar=calendar, leap_month=leap_month,
        shichen=shichen, unknown_hour=unknown_hour
    )

    yunxian_ctx = checks_mod.build_yunxian_context(chart, as_of) if not unknown_hour else {}
    is_verified = bool(verify_auto) or (audit_tier == "L1" and not unknown_hour)
    derived = checks_mod.derive_all(chart)
    source_desc = (
        f"paipan.py ({chart.get('script_version', '?')}) L1 离线排盘初审"
        if audit_tier == "L1" else
        f"paipan.py 自动排盘（{chart.get('script_version', '?')}）"
    )

    evidence = {}
    check_entries = {}
    for cid, item in derived.items():
        eid = "AUTO-" + cid
        evidence[eid] = {
            "source": source_desc,
            "locator": cid,
            "value": item["reason"],
            "verified": is_verified,
            "origin": "local",
            "source_id": "luckaudit-offline",
            "check_id": cid,
            "positive": item["positive"],
            "negative": item["negative"],
        }
        check_entries[cid] = {
            "positive": item["positive"],
            "negative": item["negative"],
            "data_conflict": False,
            "evidence_ids": [eid],
            "reason": item["reason"],
        }

    eff_tier = "L0" if unknown_hour else (audit_tier or ("L1" if verify_auto else "UNVERIFIED"))
    conventions = {
        "chart_source": source_desc,
        "calendar": "农历转公历" if calendar == "lunar" else "公历",
        "timezone": "Asia/Shanghai",
        "birth_time_known": not unknown_hour,
        "day_boundary": "晚子时：日柱按次日，年月柱按真实时刻定节气",
        "ziwei_year_boundary": "立春换年（流年地支按 (year-4)%12）",
        "audit_tier": eff_tier,
        "brightness_table": paipan_mod.TABLE_VERSION,
    }

    subj_meta = _extract_subject_meta(chart, yunxian_ctx=yunxian_ctx, label=label)
    if not unknown_hour:
        subj_meta["bazi_profile_hint"] = derive_mod.analyze_bazi_profile(chart)

    data = {
        "rule_version": VERSION,
        "subject_id": subject_id or "anon-" + uuid4().hex,
        "as_of": as_of,
        "conventions": conventions,
        "evidence": evidence,
        "checks": check_entries,
        "subject_meta": subj_meta,
    }
    return chart, data


def run_shichen_probe_score(birth, gender, as_of, shichen_list, longitude=None,
                            city=None, calendar="solar", leap_month=False, label=None):
    """模糊出生时段（如『未,申』）双盘/多盘联合探针：输出各候选盘初审分、交集区间与差异观察项。"""
    import paipan as paipan_mod

    probe = paipan_mod.probe_shichens(
        birth, gender=gender, shichen_list=shichen_list,
        longitude=longitude, city=city,
        eval_year=date.fromisoformat(as_of).year,
        calendar=calendar, leap_month=leap_month
    )
    date_only = birth.strip().split()[0]
    candidate_results = []
    for cand in probe["candidates"]:
        sc = cand["shichen"]
        _, cdata = build_from_birth(
            date_only, gender=gender, as_of=as_of,
            longitude=longitude, city=city,
            calendar=calendar, leap_month=leap_month, shichen=sc,
            audit_tier="L1", label=label
        )
        cres = calculate(cdata)
        candidate_results.append({
            "shichen": sc,
            "resolved_solar": cand["resolved_solar"],
            "pillars": cand["pillars"],
            "mingong_stars": cand["mingong_stars"],
            "shengong_gong": cand["shengong_gong"],
            "fude_stars": cand["fude_stars"],
            "overall_mean": cres["overall"]["mean_display"],
            "overall_range": cres["overall"]["range_display"],
            "dimensions": {
                k: {"score": v["score"], "range": v["range"]}
                for k, v in cres["dimensions"].items()
            },
            "checks": cres["checks"],
        })

    envelope = {}
    for row, name, desc in ROWS:
        lows = [c["dimensions"][row]["range"][0] for c in candidate_results]
        highs = [c["dimensions"][row]["range"][1] for c in candidate_results]
        exact_set = {c["dimensions"][row]["score"] for c in candidate_results}
        locked_score = next(iter(exact_set)) if (len(exact_set) == 1 and None not in exact_set) else None
        envelope[row] = {
            "name": name,
            "subtitle": desc,
            "locked_score": locked_score,
            "envelope_range": [min(lows), max(highs)],
        }

    differing_checks = []
    for cid in sorted(CHECK_IDS):
        vals = {c["checks"][cid]["value"] for c in candidate_results}
        if len(vals) > 1:
            differing_checks.append({
                "check_id": cid,
                "by_shichen": {c["shichen"]: {
                    "value": c["checks"][cid]["value"],
                    "reason": c["checks"][cid]["reason"]
                } for c in candidate_results}
            })

    return {
        "rule_version": VERSION,
        "mode": "L0_shichen_probe",
        "as_of": as_of,
        "audit_seal": AUDIT_BADGES["L0"],
        "candidate_shichens": [c["shichen"] for c in candidate_results],
        "dimension_envelope": envelope,
        "differing_checks": differing_checks,
        "candidates": [
            {k: v for k, v in c.items() if k != "checks"}
            for c in candidate_results
        ],
        "guidance": "先向用户展示六维交集区间，再用候选时辰在命宫主星/福德宫/关键差异项上的体感区别提出 2-3 个定盘问题；用户确认后重跑对应时辰出 L1 完整报告。",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--input", type=Path, help="已核验的证据 JSON（L2 双源核验或自定义证据）")
    src.add_argument("--birth", help='出生日期时间 "YYYY-MM-DD HH:MM"（搭配 --shichen/--unknown-hour 可只传日期）')
    parser.add_argument("--gender", choices=["male", "female"])
    parser.add_argument("--calendar", choices=["solar", "lunar"], default="solar",
                        help="solar（公历，默认）或 lunar（农历）")
    parser.add_argument("--leap-month", action="store_true", help="农历闰月标记")
    parser.add_argument("--shichen", default=None, help="传统时辰（如：辰时、早子、晚子）")
    parser.add_argument("--unknown-hour", action="store_true", help="时辰未知（L0 前三柱审阅模式）")
    parser.add_argument("--probe-shichens", default=None,
                        help='模糊时段定盘探针，逗号分隔候选时辰，如 "未,申"')
    parser.add_argument("--city", default=None, help="出生城市名（自动查表做真太阳时校正）")
    parser.add_argument("--longitude", type=float, default=None, help="出生地东经度数")
    parser.add_argument("--as-of", dest="as_of", default=None,
                        help="审计记录日期 YYYY-MM-DD（必填，用于冻结运限参考与报告时间戳）")
    parser.add_argument("--audit-tier", choices=["L0", "L1", "L2"], default=None,
                        help="审计签章等级：生日直评传 L1 直接出完整 24 项初审分；截图复核传 L2")
    parser.add_argument("--subject-id", default=None, help="受审人标识（默认随机匿名 ID；请勿使用生辰或姓名）")
    parser.add_argument("--label", default=None, help="私人报告显示称呼/代号（如：虚构示例）")
    parser.add_argument("--verify-auto", action="store_true",
                        help="自检开关：把自动推导视为已核验")
    parser.add_argument("--emit-evidence", type=Path,
                        help="将组装好的 evidence JSON 落盘存档")
    parser.add_argument("--output", type=Path, help="输出 score-result.json 路径")
    args = parser.parse_args()

    try:
        if args.birth:
            require(bool(args.gender), "--birth 模式必须提供 --gender")
            require(bool(args.as_of), "--as-of 必填（YYYY-MM-DD）。")
            try:
                parsed = date.fromisoformat(args.as_of)
            except (TypeError, ValueError):
                raise ValueError("--as-of 必须为有效的 YYYY-MM-DD") from None
            require(parsed.isoformat() == args.as_of, "--as-of 必须使用 YYYY-MM-DD")

            if args.probe_shichens:
                sc_list = [x.strip() for x in args.probe_shichens.split(",") if x.strip()]
                require(len(sc_list) >= 2, "--probe-shichens 至少需要 2 个候选时辰")
                result = run_shichen_probe_score(
                    args.birth, gender=args.gender, as_of=args.as_of,
                    shichen_list=sc_list, longitude=args.longitude, city=args.city,
                    calendar=args.calendar, leap_month=args.leap_month, label=args.label
                )
            else:
                chart, data = build_from_birth(
                    args.birth, args.gender, args.as_of,
                    longitude=args.longitude, city=args.city,
                    eval_year=parsed.year, verify_auto=args.verify_auto,
                    calendar=args.calendar, leap_month=args.leap_month,
                    shichen=args.shichen, unknown_hour=args.unknown_hour,
                    audit_tier=args.audit_tier, subject_id=args.subject_id,
                    label=args.label
                )
                if args.emit_evidence:
                    args.emit_evidence.write_text(
                        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                        encoding="utf-8"
                    )
                result = calculate(data)
                result["chart_digest"] = hashlib.sha256(
                    json.dumps(chart, sort_keys=True, ensure_ascii=False,
                               separators=(",", ":")).encode()
                ).hexdigest()
                result["auto_derivation"] = {
                    "used": True,
                    "audit_tier": result["audit_seal"]["tier"],
                    "verified_auto": bool(args.verify_auto),
                    "script_version": chart.get("script_version"),
                    "note": result["audit_seal"]["description"],
                }
        else:
            data = json.loads(args.input.read_text(encoding="utf-8"),
                              object_pairs_hook=unique_object)
            if args.audit_tier:
                data.setdefault("conventions", {})["audit_tier"] = args.audit_tier
            result = calculate(data)

        output = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        if args.output:
            args.output.write_text(output, encoding="utf-8")
        else:
            print(output, end="")
    except (ValueError, OSError) as exc:
        print(json.dumps({"error": "invalid_scoring_input", "message": str(exc)},
                         ensure_ascii=False), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
