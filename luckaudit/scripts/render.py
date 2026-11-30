#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""render.py — 好命审计·确定性 SVG 审计图与零基础 H5 报告渲染器（v2.3 新六维版）

核心特性：
  1. 审计图内嵌六维释义：SVG 审计图与 H5 总览审计图均同步呈现『六维名称 + 核心释义说明 +
     3.0 中性基准线 + 得分标签 + 一句话盘面判语』，方便零基础读者一眼读懂审计结果。
  2. 唯一数据源：所有分数、区间、强项/留意标记、双轨反差/利弊同源标记、审计签章等级与
     24 项核对底稿均直接读取 score-result.json，零算术漂移。
  3. 有限文案辅助检查：拦截部分已知风险措辞，不保证覆盖所有表达。
  4. 默认公开版移除身份元数据；--private 才保留私人信息。自由文本仍需人工复查。

用法：
  python scripts/render.py --score score-result.json --narrative narrative.json \
      --svg-out report.svg --html-out report.html
"""
import argparse
import html
import json
import re
import sys
from datetime import date
from pathlib import Path
from privacy import public_report_data

ROW_ORDER = ("D1", "D2", "D3", "D4", "D5", "D6")
DEFAULT_NAMES = {
    "D1": "人生性价比",
    "D2": "能量不打架",
    "D3": "危机有助力",
    "D4": "好运接得住",
    "D5": "识别好东西",
    "D6": "生活体验感",
}
DEFAULT_DEFINITIONS = {
    "D1": "付出与所得是否匹配",
    "D2": "内在驱动力是否存在冲突",
    "D3": "是否具备化解困境的条件",
    "D4": "能否承载机会、财富与责任",
    "D5": "能否辨别真正有价值的人和事",
    "D6": "人能否感受到生活的幸福与满足",
}

BOUNDARY_EXPLANATIONS = {
    "late_zi_hour": "出生在 23:00–23:59（晚子时），本报告按日柱进次日、年月柱守真实节气排盘；不同流派存在早晚子换日差异",
    "near_solar_term": "出生时刻紧邻交节气前后 24 小时，年月柱对真太阳时精确分钟较为敏感",
    "lunar_leap_month": "出生在农历闰月，紫微排盘按当月处理，不同流派存在上下月分界差异",
    "no_longitude_correction": "本次未提供出生城市或经度，按东经 120° 北京时间排盘，偏离较远地区可能跨时辰",
    "coarse_time_precision": "出生时间按传统两小时时辰或整点估算，交界分钟可能影响时柱",
}

FORBIDDEN_PATTERNS = [
    (re.compile(
        r"(身家|存款|净资产|年薪|年入|总资产|能赚|必赚|资产)"
        r"[将必会能可约大概至少超破达有过上近]{0,3}"
        r"([0-9]+(\.[0-9]+)?\s*[万亿千百]|[一二三四五六七八九十两百千万]+\s*[万亿]|过[万亿]|上[万亿]|破[万亿])"
    ), "违反红线：严禁预测具体财富总量或资产金额数字（结构定形状，水位定总量）"),
    (re.compile(r"(十恶大败|必死|短命|寿数将尽|血光之灾|必离婚|克夫|克妻|注定孤老|绝症)"),
     "违反红线：严禁断灾祸、寿数、疾病、婚姻成败或使用凶煞标签恐吓"),
]


def validate_narrative(narrative, score_data):
    """校验文案完整性与安全红线。"""
    if not isinstance(narrative, dict):
        raise ValueError("narrative.json 顶层必须为 JSON 对象")
    for req_key in ("curve_type", "verdict", "dimensions", "advices"):
        if req_key not in narrative:
            raise ValueError(f"narrative.json 缺少必填字段: {req_key}")
    dims = narrative["dimensions"]
    if not isinstance(dims, dict):
        raise ValueError("narrative.dimensions 必须为对象")
    missing_rows = [r for r in ROW_ORDER if r not in dims]
    if missing_rows:
        raise ValueError(f"narrative.dimensions 缺少六维解读（需为 D1-D6）: {missing_rows}")

    texts_to_scan = [
        str(narrative.get("title_tag", "")),
        str(narrative.get("curve_type", "")),
        str(narrative.get("verdict", "")),
        str(narrative.get("boundary_extra", "")),
    ]
    for r in ROW_ORDER:
        item = dims[r]
        if isinstance(item, str):
            texts_to_scan.append(item)
        elif isinstance(item, dict):
            texts_to_scan.append(str(item.get("short_note", "")))
            texts_to_scan.append(str(item.get("body", "")))
        else:
            raise ValueError(f"narrative.dimensions.{r} 须为字符串或含 body 的对象")

    for adv in narrative.get("advices", []):
        if isinstance(adv, dict):
            texts_to_scan.append(str(adv.get("action", "")))
            texts_to_scan.append(str(adv.get("why", "")))
        else:
            texts_to_scan.append(str(adv))

    for g in narrative.get("glossary", []):
        if isinstance(g, dict):
            texts_to_scan.append(str(g.get("term", "")))
            texts_to_scan.append(str(g.get("meaning", "")))

    joined = "\n".join(texts_to_scan)
    # Scan every string field, including display names and masked titles.
    def all_text(value):
        if isinstance(value, dict):
            return "\n".join(all_text(v) for v in value.values())
        if isinstance(value, list):
            return "\n".join(all_text(v) for v in value)
        return value if isinstance(value, str) else ""
    joined = all_text(narrative)
    for regex, err_msg in FORBIDDEN_PATTERNS:
        m = regex.search(joined)
        if m:
            raise ValueError(f"{err_msg}（命中片段：『{m.group(0)}』）")


def _safe_verdict_html(raw_verdict):
    placeholder_open = "\x00EM_OPEN\x00"
    placeholder_close = "\x00EM_CLOSE\x00"
    s = str(raw_verdict).replace("<em>", placeholder_open).replace("</em>", placeholder_close)
    s = html.escape(s)
    return s.replace(placeholder_open, "<em>").replace(placeholder_close, "</em>")


def _dim_entry(narrative, row):
    raw = narrative["dimensions"][row]
    if isinstance(raw, str):
        return {"short_note": "", "body": raw}
    return {
        "short_note": str(raw.get("short_note", "")).strip(),
        "body": str(raw.get("body", "")).strip(),
    }


def _format_score(val):
    if val is None:
        return None
    return f"{float(val):.1f}"


def _row_rank_tag(score_data, row):
    overall = score_data.get("overall", {})
    dim = score_data["dimensions"][row]
    sc = dim.get("score")
    if sc is None:
        return f"已核 {dim['known_checks']}/4"
    if overall.get("status") != "complete" or overall.get("all_rows_equal"):
        return "需留意" if sc <= 2.5 else ""
    if row in overall.get("strongest", []):
        return "强项"
    if row in overall.get("relative_lowest", []):
        return "提升空间" if sc >= 4.0 else ("需留意" if sc <= 2.5 else "相对短板")
    if sc <= 2.5:
        return "需留意"
    return ""


def render_svg_card(score_data, narrative, use_masked_title=False, *, private=False):
    """生成内嵌六维名称、维度释义、3.0 基准线与盘面短评的 740x496 SVG 审计图。"""
    validate_narrative(narrative, score_data)
    if not private:
        score_data, narrative = public_report_data(score_data, narrative)
    overall = score_data["overall"]
    seal = score_data.get("audit_seal", {"tier": "L1", "badge": "好命审计回执"})
    meta = score_data.get("subject_meta", {})

    if use_masked_title:
        title_main = narrative.get("masked_title_tag") or meta.get("masked_meta_line") or score_data["subject_id"]
    else:
        title_main = narrative.get("title_tag") or meta.get("masked_meta_line") or score_data["subject_id"]

    curve = narrative.get("curve_type", "").strip()
    if overall["status"] == "complete":
        mean_num = overall["mean_display"]
        mean_caption = "六维均分"
    else:
        mean_num = "–".join(overall["range_display"])
        mean_caption = "待补范围"

    sub_parts = ["基于《什么叫命好》六维审计标准"]
    if curve:
        sub_parts.append(f"曲线形态：{curve}")
    sub_parts.append(f"已核 {overall['known_checks']}/{overall.get('total_checks', 24)} 项")
    sub_parts.append(f"v{score_data['rule_version']} ({score_data['as_of']})")
    subtitle_txt = " · ".join(sub_parts)

    # 进度条几何参数：x=248..468（总宽 220px），3.0 基准线在 248 + 0.6*220 = 380
    bar_x = 248
    bar_w_full = 220
    mid_x = round(bar_x + 0.6 * bar_w_full, 1)  # 380.0

    rows_svg = []
    for i, row in enumerate(ROW_ORDER):
        dim = score_data["dimensions"][row]
        row_top = 126 + i * 54
        y_title = row_top + 15
        y_def = row_top + 33
        y_bar = row_top + 14

        dim_name = dim.get("name") or DEFAULT_NAMES[row]
        dim_def = dim.get("definition") or dim.get("subtitle") or DEFAULT_DEFINITIONS[row]
        sc = dim["score"]
        rank_tag = _row_rank_tag(score_data, row)
        short_note = _dim_entry(narrative, row)["short_note"]

        track_svg = f'<rect x="{bar_x}" y="{y_bar}" width="{bar_w_full}" height="10" rx="5" fill="#E8E6E0"/>'
        if sc is not None:
            fill_w = round((sc / 5.0) * bar_w_full, 1)
            is_top = (overall["status"] == "complete" and not overall["all_rows_equal"]
                      and row in overall.get("strongest", []))
            is_low = (sc <= 2.5 or (overall["status"] == "complete"
                                    and not overall["all_rows_equal"]
                                    and row in overall.get("relative_lowest", [])
                                    and sc < 4.0))
            fill_color = "#D85A30" if is_top else ("#B4B2A9" if is_low else "#444441")
            fill_svg = f'<rect x="{bar_x}" y="{y_bar}" width="{fill_w}" height="10" rx="5" fill="{fill_color}"/>'
            score_str = _format_score(sc)
        else:
            r_low, r_high = dim["range"]
            x_start = round(bar_x + (r_low / 5.0) * bar_w_full, 1)
            w_span = max(8.0, round(((r_high - r_low) / 5.0) * bar_w_full, 1))
            fill_svg = (f'<rect x="{x_start}" y="{y_bar}" width="{w_span}" height="10" rx="5" '
                        f'fill="#D5D3CB" stroke="#888780" stroke-width="0.8" stroke-dasharray="3 2"/>')
            score_str = f"{r_low:.1f}–{r_high:.1f}"

        # 右侧第 1 行：分数 + 标签（强项 / 双轨反差 / 利弊同源 / 需留意）
        tags = []
        if rank_tag:
            tags.append(rank_tag)
        if dim.get("opposing_systems"):
            tags.append("双轨反差")
        elif dim.get("balance_type") == "mixed":
            tags.append("利弊同源")
        line1_right = score_str + (" · " + " / ".join(tags) if tags else "")

        # 右侧第 2 行：一句话盘面判语
        line2_right = short_note if short_note else ("八字与紫微双轨合参" if sc is not None else "待补充时辰或核验资料")
        if len(line2_right) > 18:
            line2_right = line2_right[:17] + "…"

        is_highlight = (sc is not None and row in overall.get("strongest", []) and not overall["all_rows_equal"])
        sc_cls = "sc-top" if is_highlight else "sc-std"

        sep_line = (f'    <line x1="36" y1="{row_top + 47}" x2="704" y2="{row_top + 47}" '
                    f'stroke="#F0EEE8" stroke-width="1"/>\n') if i < len(ROW_ORDER) - 1 else ""

        rows_svg.append(
            f'  <g>\n'
            f'    <text x="36" y="{y_title}" class="dim-name">{html.escape(dim_name)}</text>\n'
            f'    <text x="36" y="{y_def}" class="dim-def">{html.escape(dim_def)}</text>\n'
            f'    {track_svg}\n'
            f'    {fill_svg}\n'
            f'    <line x1="{mid_x}" y1="{y_bar - 2}" x2="{mid_x}" y2="{y_bar + 12}" stroke="#FAFAF9" stroke-width="1.2"/>\n'
            f'    <text x="486" y="{y_title}" class="{sc_cls}">{html.escape(line1_right)}</text>\n'
            f'    <text x="486" y="{y_def}" class="dim-note">{html.escape(line2_right)}</text>\n'
            f'{sep_line}'
            f'  </g>'
        )

    badge_esc = html.escape(seal.get("badge", "好命审计"))
    svg = f'''<svg viewBox="0 0 740 496" width="100%" role="img" xmlns="http://www.w3.org/2000/svg">
  <title>{html.escape(title_main)} · 好命审计图</title>
  <desc>{html.escape(subtitle_txt)}</desc>
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#888780"/>
    </marker>
    <style>
      .card-bg {{ fill: #FAFAF9; stroke: #E8E6E0; stroke-width: 1; }}
      .kicker {{ font: 500 11px -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif; fill: #888780; letter-spacing: 1.5px; }}
      .th {{ font: 500 17px -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif; fill: #2C2C2A; }}
      .ts {{ font: 400 12px -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif; fill: #5F5E5A; }}
      .col-hd {{ font: 500 11px -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif; fill: #888780; }}
      .dim-name {{ font: 500 14px -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif; fill: #2C2C2A; }}
      .dim-def {{ font: 400 11.5px -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif; fill: #888780; }}
      .sc-std {{ font: 500 13px -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif; fill: #2C2C2A; }}
      .sc-top {{ font: 500 13px -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif; fill: #D85A30; }}
      .dim-note {{ font: 400 11.5px -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif; fill: #5F5E5A; }}
      .seal {{ font: 500 11px -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif; fill: #D85A30; }}
      .mean-lbl {{ font: 400 11px -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif; fill: #888780; }}
      .mean-val {{ font: 600 20px -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif; fill: #D85A30; }}
      .foot {{ font: 400 11px -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif; fill: #888780; }}
    </style>
  </defs>
  <rect x="4" y="4" width="732" height="488" rx="12" class="card-bg"/>

  <!-- 顶部标题与签章区 -->
  <text x="36" y="30" class="kicker">LUCK AUDIT · 好命审计图</text>
  <text x="36" y="55" class="th">{html.escape(title_main)}</text>
  <text x="36" y="76" class="ts">{html.escape(subtitle_txt)}</text>

  <rect x="556" y="18" width="148" height="22" rx="4" fill="#FFFFFF" stroke="#D85A30" stroke-width="0.8"/>
  <text x="630" y="33" text-anchor="middle" class="seal">{badge_esc}</text>
  <text x="704" y="60" text-anchor="end" class="mean-val">{html.escape(mean_num)}<tspan class="mean-lbl"> / 5.0 {html.escape(mean_caption)}</tspan></text>

  <line x1="36" y1="92" x2="704" y2="92" stroke="#E8E6E0" stroke-width="1"/>

  <!-- 表头说明与刻度标尺 -->
  <text x="36" y="112" class="col-hd">审计维度 · 核心释义</text>
  <text x="{bar_x}" y="112" class="col-hd">0</text>
  <text x="{mid_x}" y="112" text-anchor="middle" class="col-hd">3.0 基准</text>
  <text x="{bar_x + bar_w_full}" y="112" text-anchor="end" class="col-hd">5.0</text>
  <text x="486" y="112" class="col-hd">得分 · 审计结论</text>

  <!-- 贯穿式 3.0 基准参考虚线 -->
  <line x1="{mid_x}" y1="118" x2="{mid_x}" y2="446" stroke="#DFDDD6" stroke-width="1" stroke-dasharray="3 3"/>

{chr(10).join(rows_svg)}

  <line x1="36" y1="454" x2="704" y2="454" stroke="#E8E6E0" stroke-width="1"/>
  <text x="36" y="475" class="foot">传统文化探索 · 24 项规则计分未经科学验证，不预测人生结果，不用于重大决策</text>
</svg>
'''
    return svg


def _check_badge_txt(chk):
    v = chk.get("value")
    if v is None:
        return "待核", "wp-unk"
    if chk.get("mixed"):
        return "±0 利弊并存", "wp-mix"
    if v > 0:
        return "+1 正向", "wp-pos"
    if v < 0:
        return "-1 负向", "wp-neg"
    return "0 中性", "wp-neu"


def render_h5_report(score_data, narrative, default_masked=True, strip_private=True,
                     generated_on=None):
    """生成自包含零门槛移动端 HTML 报告（审计图内嵌六维名称与释义 + 隐私打码 + 底稿抽屉）。"""
    validate_narrative(narrative, score_data)
    if strip_private:
        score_data, narrative = public_report_data(score_data, narrative)
    overall = score_data["overall"]
    seal = score_data.get("audit_seal", {"tier": "L1", "badge": "初审回执 · 离线排盘口径"})
    meta = score_data.get("subject_meta", {})
    gen_date = generated_on or score_data["as_of"]

    display_name = narrative.get("display_name") or meta.get("display_name") or score_data["subject_id"]
    masked_meta = (narrative.get("masked_title_tag")
                   or meta.get("masked_meta_line")
                   or f"{display_name} · 已隐藏生辰细节")
    full_meta = (masked_meta if strip_private
                 else (meta.get("full_meta_line") or score_data["subject_id"]))

    curve_esc = html.escape(narrative.get("curve_type", "").strip())
    verdict_html = _safe_verdict_html(narrative.get("verdict", ""))
    seal_badge_esc = html.escape(seal.get("badge", "好命审计"))
    tot_checks = overall.get("total_checks", 24)

    if overall["status"] == "complete":
        avg_line = (f"六维等权均分 <strong>{html.escape(overall['mean_display'])}</strong> / 5.0 · "
                    f"已核 {overall['known_checks']}/{tot_checks} 项 · "
                    f"规则 v{html.escape(score_data['rule_version'])} · 审计日期 {html.escape(score_data['as_of'])}")
    else:
        r_str = "–".join(overall["range_display"])
        avg_line = (f"总分资料待补（理论范围 {html.escape(r_str)} / 5.0）· "
                    f"已核 {overall['known_checks']}/{tot_checks} 项 · "
                    f"规则 v{html.escape(score_data['rule_version'])} · 审计日期 {html.escape(score_data['as_of'])}")

    overview_rows_html = []
    detail_blocks_html = []
    for row in ROW_ORDER:
        dim = score_data["dimensions"][row]
        sc = dim["score"]
        rank_tag = _row_rank_tag(score_data, row)
        dim_name = dim.get("name") or DEFAULT_NAMES[row]
        dim_def = dim.get("definition") or dim.get("subtitle") or DEFAULT_DEFINITIONS[row]
        d_nar = _dim_entry(narrative, row)

        if sc is not None:
            pct = round((sc / 5.0) * 100, 1)
            is_top = (overall["status"] == "complete" and not overall["all_rows_equal"]
                      and row in overall.get("strongest", []))
            is_low = (sc <= 2.5 or (overall["status"] == "complete"
                                    and not overall["all_rows_equal"]
                                    and row in overall.get("relative_lowest", [])
                                    and sc < 4.0))
            cls = "bar-fill top" if is_top else ("bar-fill low" if is_low else "bar-fill")
            bar_inner = f'<div class="{cls}" style="width:{pct}%"></div><span class="bar-mid-tick" title="3.0 中性基准"></span>'
            sc_txt = _format_score(sc)
        else:
            r_low, r_high = dim["range"]
            left_pct = round((r_low / 5.0) * 100, 1)
            width_pct = max(4.0, round(((r_high - r_low) / 5.0) * 100, 1))
            bar_inner = f'<div class="bar-range" style="left:{left_pct}%;width:{width_pct}%"></div><span class="bar-mid-tick"></span>'
            sc_txt = f"{r_low:.1f}–{r_high:.1f}"

        pills = []
        if rank_tag:
            pill_cls = "pill pill-accent" if rank_tag == "强项" else "pill"
            pills.append(f'<span class="{pill_cls}">{html.escape(rank_tag)}</span>')
        if dim.get("opposing_systems"):
            pills.append('<span class="pill">双轨反差</span>')
        elif dim.get("balance_type") == "mixed":
            pills.append('<span class="pill">利弊同源</span>')
        pills_html = "".join(pills)

        short_note_html = (f'<div class="chart-note">{html.escape(d_nar["short_note"])}</div>'
                           if d_nar["short_note"] else "")

        overview_rows_html.append(
            f'      <div class="audit-row">\n'
            f'        <div class="audit-row-top">\n'
            f'          <div class="audit-label-group">\n'
            f'            <span class="bar-name">{html.escape(dim_name)}</span>\n'
            f'            <span class="bar-def">{html.escape(dim_def)}</span>\n'
            f'          </div>\n'
            f'          <div class="audit-score-group">\n'
            f'            {pills_html}\n'
            f'            <span class="bar-score">{html.escape(sc_txt)}</span>\n'
            f'          </div>\n'
            f'        </div>\n'
            f'        <div class="bar-track">{bar_inner}</div>\n'
            f'        {short_note_html}\n'
            f'      </div>'
        )

        # 审计底稿抽屉（4 项核对明细）
        b_sc = dim["systems"]["bazi"]["score"]
        z_sc = dim["systems"]["ziwei"]["score"]
        sys_txt = (f"八字子分 {b_sc:.1f} · 紫微子分 {z_sc:.1f}"
                   if (b_sc is not None and z_sc is not None)
                   else f"已确认 {dim['known_checks']}/4 项")
        wp_items = []
        for cid in dim["check_ids"]:
            chk = score_data["checks"][cid]
            b_txt, b_cls = _check_badge_txt(chk)
            wp_items.append(
                f'          <div class="wp-item">'
                f'<span class="wp-id">{html.escape(cid)}</span>'
                f'<span class="wp-badge {b_cls}">{html.escape(b_txt)}</span>'
                f'<span class="wp-reason">{html.escape(chk.get("reason", ""))}</span>'
                f'</div>'
            )

        detail_blocks_html.append(
            f'    <div class="dim">\n'
            f'      <div class="dim-title">{html.escape(dim_name)} · '
            f'<span class="dim-sc">{html.escape(sc_txt)}</span> '
            f'<span class="sub">—— {html.escape(dim_def)}</span></div>\n'
            f'      <p class="dim-body">{html.escape(d_nar["body"])}</p>\n'
            f'      <details class="workpaper">\n'
            f'        <summary>查看审计底稿（{html.escape(sys_txt)}）</summary>\n'
            f'        <div class="wp-list">\n'
            f'{chr(10).join(wp_items)}\n'
            f'        </div>\n'
            f'      </details>\n'
            f'    </div>'
        )

    advice_items_html = []
    for adv in narrative.get("advices", []):
        if isinstance(adv, dict):
            act = html.escape(str(adv.get("action", "")).strip("。 "))
            why = html.escape(str(adv.get("why", "")).strip("。 "))
            advice_items_html.append(f'      <p class="advice"><strong>{act}。</strong>{why}。</p>')
        else:
            advice_items_html.append(f'      <p class="advice">{html.escape(str(adv))}</p>')

    glossary_items_html = []
    for g in narrative.get("glossary", []):
        if isinstance(g, dict) and g.get("term"):
            glossary_items_html.append(
                f'        <div><b>{html.escape(str(g["term"]))}</b>：{html.escape(str(g.get("meaning", "")).strip("。 "))}。</div>'
            )
    glossary_section = ""
    if glossary_items_html:
        glossary_section = (
            '  <div class="section">\n'
            '    <details class="glossary-box">\n'
            '      <summary>报告里提到的词，都是什么意思？</summary>\n'
            '      <div class="glossary">\n'
            f'{chr(10).join(glossary_items_html)}\n'
            '      </div>\n'
            '    </details>\n'
            '  </div>\n'
        )

    b_flags = seal.get("boundary_flags") or meta.get("boundary_flags") or []
    b_sentences = [BOUNDARY_EXPLANATIONS[f] for f in b_flags if f in BOUNDARY_EXPLANATIONS]
    if narrative.get("boundary_extra"):
        b_sentences.append(str(narrative["boundary_extra"]).strip("。 "))
    if not b_sentences:
        b_sentences.append("简化紫微盘涵盖十四主星、四化及核心辅煞曜，其余杂曜从简；若需双源交叉复核可对照测测App细盘")
    boundary_joined = "；".join(html.escape(x) for x in b_sentences)
    if score_data.get("data_version") == "iztro-2.6.2-major-brightness":
        boundary_joined += "；十四主星庙旺数据表固定为 iztro 2.6.2，计分权重与阈值沿用本项目规则"
    else:
        boundary_joined += "；输入未标明当前庙旺表版本，旧报告请重新计算后再比较"

    initial_meta = masked_meta if (default_masked or strip_private) else full_meta
    toggle_btn_html = ""
    toggle_script = ""
    if not strip_private and full_meta != masked_meta:
        btn_init_txt = "显示生辰明细" if default_masked else "隐藏生辰（适合晒图）"
        toggle_btn_html = (
            f'<button type="button" id="privacyToggle" class="privacy-btn" '
            f'data-masked="{1 if default_masked else 0}" '
            f'data-mask-text="{html.escape(masked_meta)}" '
            f'data-full-text="{html.escape(full_meta)}">{btn_init_txt}</button>'
        )
        toggle_script = """<script>
(function(){
  var btn = document.getElementById('privacyToggle');
  var meta = document.getElementById('subjectMeta');
  if (!btn || !meta) return;
  btn.addEventListener('click', function(){
    var masked = btn.getAttribute('data-masked') === '1';
    if (masked) {
      meta.textContent = btn.getAttribute('data-full-text');
      btn.textContent = '隐藏生辰（适合晒图）';
      btn.setAttribute('data-masked', '0');
    } else {
      meta.textContent = btn.getAttribute('data-mask-text');
      btn.textContent = '显示生辰明细';
      btn.setAttribute('data-masked', '1');
    }
  });
})();
</script>"""

    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>好命审计报告 · {html.escape(display_name)}</title>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{
    background: #FAFAF9; color: #2C2C2A;
    font-family: -apple-system, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
    font-size: 14px; line-height: 1.8; -webkit-font-smoothing: antialiased;
  }}
  .page {{ max-width: 640px; margin: 0 auto; padding: 44px 20px 64px; }}
  .top-row {{ display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }}
  .kicker {{ font-size: 12px; color: #888780; letter-spacing: 2px; font-weight: 500; }}
  .seal-badge {{
    font-size: 11px; color: #D85A30; border: 1px solid #D85A30;
    padding: 2px 8px; border-radius: 4px; background: #FFFFFF; font-weight: 500;
  }}
  h1 {{ font-size: 24px; font-weight: 500; margin: 10px 0 6px; letter-spacing: 0.5px; }}
  .meta-bar {{ display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }}
  .meta {{ font-size: 12px; color: #888780; }}
  .privacy-btn {{
    font-size: 11px; color: #5F5E5A; background: #FFFFFF; border: 1px solid #E8E6E0;
    border-radius: 6px; padding: 3px 9px; cursor: pointer; font-family: inherit;
  }}
  .privacy-btn:hover {{ border-color: #B4B2A9; color: #2C2C2A; }}
  .section {{ margin-top: 44px; }}
  .section + .section {{ border-top: 1px solid #E8E6E0; padding-top: 44px; }}
  .sec-head {{ display: flex; align-items: baseline; justify-content: space-between; gap: 8px; margin-bottom: 16px; flex-wrap: wrap; }}
  h2 {{ font-size: 15px; font-weight: 500; color: #2C2C2A; }}
  .scale-hint {{ font-size: 11.5px; color: #888780; }}
  .hero-card {{
    background: #FFFFFF; border: 1px solid #E8E6E0; border-radius: 12px;
    padding: 24px 22px 20px; margin-top: 26px;
  }}
  .curve-label {{
    display: inline-block; font-size: 12px; color: #D85A30; font-weight: 500;
    margin-bottom: 8px; letter-spacing: 0.5px;
  }}
  .verdict {{ font-size: 16px; line-height: 1.9; color: #2C2C2A; }}
  .verdict em {{ color: #D85A30; font-style: normal; font-weight: 500; }}
  .avg {{ font-size: 12px; color: #888780; margin-top: 12px; padding-top: 12px; border-top: 1px solid #F2F0EB; }}
  .avg strong {{ color: #D85A30; font-weight: 500; font-size: 14px; }}
  /* 六维审计图卡片（内嵌各维名称、核心释义、基准线与判语） */
  .audit-chart-card {{
    background: #FFFFFF; border: 1px solid #E8E6E0; border-radius: 12px;
    padding: 8px 20px;
  }}
  .audit-row {{ padding: 14px 0; }}
  .audit-row + .audit-row {{ border-top: 1px solid #F2F0EB; }}
  .audit-row-top {{
    display: flex; align-items: baseline; justify-content: space-between;
    gap: 8px; margin-bottom: 8px; flex-wrap: wrap;
  }}
  .audit-label-group {{ display: flex; align-items: baseline; gap: 8px; flex-wrap: wrap; }}
  .bar-name {{ font-size: 14px; font-weight: 500; color: #2C2C2A; }}
  .bar-def {{ font-size: 12px; color: #888780; }}
  .audit-score-group {{ display: flex; align-items: center; gap: 6px; margin-left: auto; }}
  .bar-track {{
    width: 100%; height: 9px; background: #EAE8E1;
    border-radius: 4.5px; overflow: hidden; position: relative;
  }}
  .bar-fill {{ height: 100%; border-radius: 4.5px; background: #444441; }}
  .bar-fill.top {{ background: #D85A30; }}
  .bar-fill.low {{ background: #B4B2A9; }}
  .bar-range {{
    position: absolute; top: 0; height: 100%; border-radius: 4.5px;
    background: #D5D3CB; border: 1px dashed #888780;
  }}
  .bar-mid-tick {{
    position: absolute; left: 60%; top: 0; bottom: 0; width: 1.5px;
    background: rgba(250, 250, 249, 0.92); pointer-events: none;
  }}
  .bar-score {{ font-weight: 600; font-size: 14px; color: #2C2C2A; min-width: 2.2em; text-align: right; }}
  .chart-note {{ font-size: 12px; color: #5F5E5A; margin-top: 6px; }}
  .pill {{
    font-size: 11px; color: #5F5E5A; background: #F2F0EB;
    padding: 1px 6px; border-radius: 4px; line-height: 1.5;
  }}
  .pill-accent {{ color: #D85A30; background: #FDF3EF; font-weight: 500; }}
  .dim {{ margin: 30px 0; }}
  .dim:first-of-type {{ margin-top: 6px; }}
  .dim-title {{ font-size: 15px; font-weight: 500; color: #2C2C2A; }}
  .dim-sc {{ color: #D85A30; font-weight: 500; }}
  .dim-title .sub {{ color: #888780; font-weight: 400; font-size: 13px; }}
  .dim-body {{ margin-top: 8px; color: #5F5E5A; text-align: justify; }}
  .workpaper {{
    margin-top: 10px; border: 1px solid #ECEAE4; border-radius: 8px;
    padding: 8px 12px; background: #FFFFFF; font-size: 12px;
  }}
  .workpaper summary {{ cursor: pointer; color: #888780; font-size: 12px; user-select: none; }}
  .wp-list {{ margin-top: 8px; border-top: 1px solid #F2F0EB; padding-top: 6px; }}
  .wp-item {{ display: flex; gap: 8px; align-items: baseline; margin: 5px 0; color: #5F5E5A; line-height: 1.6; }}
  .wp-id {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 11px; color: #888780; width: 3.4em; flex-shrink: 0; }}
  .wp-badge {{ font-size: 11px; padding: 0 5px; border-radius: 3px; flex-shrink: 0; background: #F2F0EB; color: #5F5E5A; }}
  .wp-pos {{ color: #2C2C2A; font-weight: 500; }}
  .wp-neg {{ color: #888780; }}
  .wp-mix {{ color: #D85A30; }}
  .wp-unk {{ color: #888780; border: 1px dashed #C8C6BE; background: transparent; }}
  .advice-list {{ counter-reset: n; margin-top: 12px; }}
  .advice {{ margin: 14px 0; padding-left: 1.8em; position: relative; color: #5F5E5A; }}
  .advice strong {{ color: #2C2C2A; font-weight: 500; }}
  .advice::before {{
    content: counter(n); counter-increment: n;
    position: absolute; left: 0; top: 0; color: #D85A30; font-weight: 500;
  }}
  .glossary-box {{ border: 1px solid #E8E6E0; border-radius: 8px; padding: 12px 16px; background: #FFFFFF; }}
  .glossary-box summary {{ cursor: pointer; font-weight: 500; color: #2C2C2A; }}
  .glossary {{ margin-top: 10px; border-top: 1px solid #F2F0EB; padding-top: 8px; }}
  .glossary div {{ margin: 8px 0; color: #5F5E5A; font-size: 13px; }}
  .glossary b {{ color: #2C2C2A; font-weight: 500; }}
  .foot {{ font-size: 12px; color: #888780; line-height: 1.75; }}
  @media print {{ .privacy-btn {{ display: none; }} }}
</style>
</head>
<body>
<div class="page">
  <div class="top-row">
    <span class="kicker">LUCK AUDIT · 好命审计</span>
    <span class="seal-badge">{seal_badge_esc}</span>
  </div>
  <h1>好命审计报告</h1>
  <div class="meta-bar">
    <div class="meta">基于《什么叫命好》六维评估体系 · <span id="subjectMeta">{html.escape(initial_meta)}</span> · 生成于 {html.escape(gen_date)}</div>
    {toggle_btn_html}
  </div>

  <div class="hero-card">
    {f'<div class="curve-label">曲线形态 · {curve_esc}</div>' if curve_esc else ''}
    <p class="verdict">{verdict_html}</p>
    <p class="avg">{avg_line}</p>
  </div>

  <div class="section">
    <div class="sec-head">
      <h2>六维审计图</h2>
      <span class="scale-hint">5 分制 · 刻度线为 3.0 中性基准</span>
    </div>
    <div class="audit-chart-card">
{chr(10).join(overview_rows_html)}
    </div>
  </div>

  <div class="section">
    <div class="sec-head">
      <h2>逐维深度解读</h2>
    </div>
{chr(10).join(detail_blocks_html)}
  </div>

  <div class="section">
    <h2>当下可以做点什么</h2>
    <div class="advice-list">
{chr(10).join(advice_items_html)}
    </div>
  </div>

{glossary_section}  <div class="section foot">
    <p>传统文化探索声明：本项目的规则计分未经科学验证，不是人格测评，也不预测任何人生结果。排盘与核验说明：{boundary_joined}。报告使用离线计分与输入文案生成，不用于医疗、投资、法律、婚恋等重大决策。</p>
  </div>
</div>
{toggle_script}
</body>
</html>
'''


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--score", type=Path, required=True, help="score.py 输出的 score-result.json")
    ap.add_argument("--narrative", type=Path, required=True, help="白话解读文案 narrative.json")
    ap.add_argument("--svg-out", type=Path, default=None, help="输出 SVG 审计图路径")
    ap.add_argument("--html-out", type=Path, default=None, help="输出 H5 报告 HTML 路径")
    ap.add_argument("--show-birth-default", action="store_true",
                    help="仅与 --private 联用，打开时展示完整生辰")
    ap.add_argument("--strip-private", action="store_true",
                    help="公开模式兼容别名；自由文本仍需人工复查")
    ap.add_argument("--private", action="store_true",
                    help="明确生成私人报告：HTML 源码包含身份与生辰，勿分享此文件")
    args = ap.parse_args()
    if args.private and args.strip_private:
        ap.error("--private 与 --strip-private 不可同时使用")
    if args.show_birth_default and not args.private:
        ap.error("--show-birth-default 需要显式 --private")

    try:
        score_data = json.loads(args.score.read_text(encoding="utf-8"))
        narrative = json.loads(args.narrative.read_text(encoding="utf-8"))
        validate_narrative(narrative, score_data)

        svg_content = render_svg_card(
            score_data, narrative,
            use_masked_title=(not args.private or not args.show_birth_default),
            private=args.private
        )
        html_content = render_h5_report(
            score_data, narrative,
            default_masked=(not args.show_birth_default),
            strip_private=not args.private
        )

        if args.svg_out:
            args.svg_out.parent.mkdir(parents=True, exist_ok=True)
            args.svg_out.write_text(svg_content, encoding="utf-8")
        if args.html_out:
            args.html_out.parent.mkdir(parents=True, exist_ok=True)
            args.html_out.write_text(html_content, encoding="utf-8")
        if not args.svg_out and not args.html_out:
            print(json.dumps({
                "status": "ok",
                "svg_bytes": len(svg_content.encode("utf-8")),
                "html_bytes": len(html_content.encode("utf-8")),
            }, ensure_ascii=False))
    except (ValueError, OSError, KeyError) as exc:
        print(json.dumps({"error": "render_failed", "message": str(exc)},
                         ensure_ascii=False), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
