# -*- coding: utf-8 -*-
"""checks.py — 把 derive.py 的盘面事实，按新六维 24 项观察表
翻译成 positive / negative 布尔初值（v2.3.0 新六维版）。

新六维体系（6 维等权 × 每维 4 项 = 24 项固定观察点）：
  · D1 人生性价比（付出与所得是否匹配）：D1B1, D1B2, D1Z1, D1Z2
  · D2 能量不打架（内在驱动力是否存在冲突）：D2B1, D2B2, D2Z1, D2Z2
  · D3 危机有助力（是否具备化解困境的条件）：D3B1, D3B2, D3Z1, D3Z2
  · D4 好运接得住（能否承载机会、财富与责任）：D4B1, D4B2, D4Z1, D4Z2
  · D5 识别好东西（能否辨别真正有价值的人和事）：D5B1, D5B2, D5Z1, D5Z2
  · D6 生活体验感（人能否感受到生活的幸福与满足）：D6B1, D6B2, D6Z1, D6Z2

说明：阶段运限（当前大运/大限/流年）由 build_yunxian_context() 自动提取供行动建议参考，
不再混入先天六维计分条，确保 24 项先天结构审计 100% 确定、可复现。
"""
from datetime import date
from derive import (
    hour_is_known, ziwei_available,
    month_zhi,
    shishen_of_gan, tou_gan, you_gen, gen_zhi_count, gen_zhi_of_day,
    wuxing_tou_and_gen, wuxing_absent,
    palace_branches, find_gong, palaces, sid_hua_in,
    aid_star_slots, miaowang_of, count_stars, sha_count,
    chong_pairs, xing_events, sanhe_sanhui_count, gan_he_count, gan_chong_count,
    shensha_positions, shensha_branches, affected_by_chong, _zhi_names, _gan_names,
    BRANCHES,
)

WINTER = set("亥子丑")
SUMMER = set("巳午未")
SHI_SHANG = ("食神", "伤官")
YIN = ("正印", "偏印")
GUAN_SHA = ("正官", "七杀")
BI_JIE = ("比肩", "劫财")
MING_CAI_GUAN_QIAN = ("命宫", "财帛", "官禄", "迁移")
MING_SHEN = ("命宫", "身宫")
MING_SHEN_FUDE = ("命宫", "身宫", "福德")
MING_SHEN_FUDE_QIAN = ("命宫", "身宫", "福德", "迁移")
POS_CN = {"year": "年柱", "month": "月柱", "day": "日柱", "time": "时柱"}


def _unknown_hour_guard():
    return None, None, "出生时辰未确认，四柱完整观察项待核"


def _unknown_ziwei_guard():
    return None, None, "出生时辰未确认，紫微宫位观察项待核"


# ================= D1 人生性价比：付出与所得是否匹配 =================

def d1b1(chart):
    """季节补给：冬月须有火、夏月须有水，透且有根。"""
    mz = month_zhi(chart)
    if mz in WINTER:
        elem, label = {"火"}, "火"
    elif mz in SUMMER:
        elem, label = {"水"}, "水"
    else:
        return False, False, f"月支{mz}为春秋月，D1B1 两条件均假（记 0）"
    if not hour_is_known(chart):
        return _unknown_hour_guard()
    if wuxing_absent(chart, elem):
        return False, True, f"月支{mz}（{'冬' if mz in WINTER else '夏'}月），天干与全部藏干均无{label}"
    tou, gen = wuxing_tou_and_gen(chart, elem)
    if tou and gen:
        return True, False, f"月支{mz}，{label}透干且有根"
    return False, False, f"月支{mz}，{label}未同时满足透干且有根（藏而不透记中性）"


def d1b2(chart):
    """七杀压力的缓冲：食神透而有根或印透而有根。"""
    if not hour_is_known(chart):
        return _unknown_hour_guard()
    if not tou_gan(chart, ("七杀",)):
        return False, False, "七杀未透干，两条件均假"
    buf_shi = bool(tou_gan(chart, ("食神",)) and gen_zhi_count(chart, SHI_SHANG))
    buf_yin = bool(tou_gan(chart, YIN) and gen_zhi_count(chart, YIN))
    if buf_shi or buf_yin:
        which = "食神" if buf_shi else "印星"
        return True, False, f"七杀透干，且{which}透而有根可缓冲"
    return False, True, "七杀透干，但食神与印均未达『透而有根』"


def d1z1(chart):
    """命财官迁的支持与摩擦（府相辅弼 >= 2；六煞 >= 3）。"""
    if not ziwei_available(chart):
        return _unknown_ziwei_guard()
    brs = palace_branches(chart, MING_CAI_GUAN_QIAN)
    if not brs:
        return None, None, "命/财/官/迁宫位不可得"
    sup = count_stars(chart, brs, ("天府", "天相", "左辅", "右弼"))
    sha = sha_count(chart, brs)
    p = sup >= 2
    n = sha >= 3
    return p, n, f"命财官迁四宫内：府相辅弼合计{sup}颗（阈值2），六煞{sha}颗（阈值3）"


def d1z2(chart):
    """事业与资源的维护成本：官禄或财帛有本命化禄 / 本命化忌。"""
    if not ziwei_available(chart):
        return _unknown_ziwei_guard()
    brs = palace_branches(chart, ("官禄", "财帛"))
    if not brs:
        return None, None, "官禄/财帛宫位不可得"
    p = sid_hua_in(chart, brs, "禄")
    n = sid_hua_in(chart, brs, "忌")
    return p, n, f"官禄+财帛两宫内：本命化禄{'有' if p else '无'}，本命化忌{'有' if n else '无'}"


# ================= D2 能量不打架：内在驱动力是否存在冲突 =================

def d2b1(chart):
    if not hour_is_known(chart):
        return _unknown_hour_guard()
    he, ch = gan_he_count(chart), gan_chong_count(chart)
    p = (he >= 1 and ch == 0)
    n = (ch >= 1)
    return p, n, f"天干五合{he}组（阈值1），四冲{ch}组"


def d2b2(chart):
    if not hour_is_known(chart):
        return _unknown_hour_guard()
    sh = sanhe_sanhui_count(chart)
    cps = chong_pairs(chart)
    xs = xing_events(chart)
    p = (sh >= 1 and len(cps) == 0 and len(xs) == 0)
    n = (len(cps) + len(xs)) >= 2
    return p, n, f"地支三合/三会{sh}组，六冲{len(cps)}个，刑事件{len(xs)}个（负向阈值合计2）"


def d2z1(chart):
    if not ziwei_available(chart):
        return _unknown_ziwei_guard()
    brs = palace_branches(chart, MING_SHEN_FUDE)
    if not brs:
        return None, None, "命/身/福德宫位不可得"
    p = sid_hua_in(chart, brs, "科") or sid_hua_in(chart, brs, "禄")
    n = sid_hua_in(chart, brs, "忌")
    return p, n, f"命身福德去重集合（{len(brs)}宫）内：化科/化禄{'有' if p else '无'}，化忌{'有' if n else '无'}"


def d2z2(chart):
    if not ziwei_available(chart):
        return _unknown_ziwei_guard()
    brs = palace_branches(chart, MING_SHEN_FUDE)
    if not brs:
        return None, None, "命/身/福德宫位不可得"
    sha = sha_count(chart, brs)
    p = (sha == 0)
    n = (sha >= 2)
    return p, n, f"命身福德去重集合（{len(brs)}宫）内六煞{sha}颗（正向要求0，负向阈值2）"


# ================= D3 危机有助力：是否具备化解困境的条件 =================

def d3b1(chart):
    """输出化解通道：食神或伤官透且有根，且无偏印透。"""
    if not hour_is_known(chart):
        return _unknown_hour_guard()
    shi_tou = tou_gan(chart, ("食神",))
    shang_tou = tou_gan(chart, ("伤官",))
    pian_yin_tou = tou_gan(chart, ("偏印",))
    shishang_gen_cnt = gen_zhi_count(chart, SHI_SHANG)
    yin_gen_cnt = gen_zhi_count(chart, YIN)

    p = bool((shi_tou or shang_tou) and shishang_gen_cnt >= 1 and not pian_yin_tou)
    n = bool(shi_tou and pian_yin_tou and yin_gen_cnt >= 1 and shishang_gen_cnt == 0)

    why = []
    if not (shi_tou or shang_tou):
        why.append("食伤未透干")
    elif shishang_gen_cnt == 0:
        why.append("食伤无根")
    if pian_yin_tou:
        pos_txt = "、".join(POS_CN.get(k, k) for k in pian_yin_tou)
        why.append(f"偏印透干（{pos_txt}）")
    return p, n, (f"食伤透干={'是' if (shi_tou or shang_tou) else '否'}、"
                  f"食伤根支{shishang_gen_cnt}处，偏印透干={len(pian_yin_tou)}个"
                  + (f"（{'；'.join(why)}）" if why else ""))


def d3b2(chart):
    """天乙贵人支持：至少两个柱位带天乙贵人，且其中至少一个所在支不受六冲。"""
    if not hour_is_known(chart):
        return _unknown_hour_guard()
    positions = shensha_positions(chart, "天乙贵人")
    if not positions:
        return False, False, "无天乙贵人，两条件均假（不自动触发负向）"
    z = _zhi_names(chart)
    free_pos = [pos for pos in positions if not affected_by_chong(chart, z[pos])]
    p = (len(positions) >= 2 and len(free_pos) >= 1)
    n = (len(positions) >= 1 and len(free_pos) == 0)
    pos_desc = "、".join(f"{POS_CN.get(pos, pos)}({z[pos]})" for pos in positions)
    return p, n, f"天乙贵人共{len(positions)}柱（{pos_desc}），其中不受六冲{len(free_pos)}柱"


def d3z1(chart):
    """外部援助：命财官迁集合中魁、钺、辅、弼、化科星合计至少 2 个不同星位。"""
    if not ziwei_available(chart):
        return _unknown_ziwei_guard()
    brs = palace_branches(chart, MING_CAI_GUAN_QIAN)
    if not brs:
        return None, None, "命财官迁宫位不可得"
    slots = aid_star_slots(chart, brs)
    aid = len(slots)
    qian_br = find_gong(chart, "迁移")[0]
    ji_in_qian = bool(qian_br and sid_hua_in(chart, {qian_br}, "忌"))
    p = aid >= 2
    n = (ji_in_qian and aid == 0)
    star_desc = "、".join(s for _, s in sorted(slots)) or "无"
    return p, n, f"命财官迁四宫内援助星位{aid}个（{star_desc}；阈值2）；迁移化忌={'是' if ji_in_qian else '否'}"


def d3z2(chart):
    """支援分布：十二宫中魁、钺、辅、弼、化科星分布于至少 3 个不同宫位。"""
    if not ziwei_available(chart):
        return _unknown_ziwei_guard()
    all_brs = set(palaces(chart))
    slots = aid_star_slots(chart, all_brs)
    aid_gongs = {b for b, _ in slots}
    p = len(aid_gongs) >= 3
    n = False
    if len(aid_gongs) == 1:
        only = next(iter(aid_gongs))
        if sha_count(chart, {only}) >= 2:
            n = True
    return p, n, f"魁钺辅弼化科星分布于{len(aid_gongs)}个不同宫位（正向阈值3）"


# ================= D4 好运接得住：能否承载机会、财富与责任 =================

def d4b1(chart):
    """日主根支数：与日主同五行的藏干根支 >= 2 vs == 0。"""
    if not hour_is_known(chart):
        return _unknown_hour_guard()
    roots = gen_zhi_of_day(chart)
    p = len(roots) >= 2
    n = len(roots) == 0
    desc = "、".join(POS_CN.get(r, r) for r in roots) or "无"
    return p, n, f"与日主同五行的根支{len(roots)}个（{desc}）（阈值2/0）"


def d4b2(chart):
    """天干支持：除日干外印、比肩、劫财合计 >= 2 vs == 0。"""
    if not hour_is_known(chart):
        return _unknown_hour_guard()
    gans = _gan_names(chart)
    n_sup = 0
    detail = []
    for pos, g in gans.items():
        if pos == "day":
            continue
        ss = shishen_of_gan(chart, g)
        if ss in YIN or ss in BI_JIE:
            n_sup += 1
            detail.append(f"{POS_CN.get(pos, pos)}:{g}{ss}")
    p = n_sup >= 2
    n = n_sup == 0
    return p, n, f"除日干外印/比劫{n_sup}个（{'、'.join(detail) or '无'}）（阈值2/0）"


def d4z1(chart):
    """命身主星状态：庙/旺承载 vs 落陷吃力（空宫无主星不视作落陷，记中性0）。"""
    if not ziwei_available(chart):
        return _unknown_ziwei_guard()
    brs = palace_branches(chart, MING_SHEN)
    if not brs:
        return None, None, "命身宫位不可得"
    mw = miaowang_of(chart, brs)
    if not mw:
        return False, False, "命身集合均为空宫无十四主星（按规则空宫不视作落陷，P/N 均假）"
    if any(v is None for _, _, v in mw):
        return None, None, "命身存在庙旺陷未收录主星，记未知"
    p = any(v in ("庙", "旺") for _, _, v in mw)
    n = any(v == "陷" for _, _, v in mw)
    txt = "、".join(f"{s}{v}" for _, s, v in mw)
    return p, n, f"命身主星状态：{txt}"


def d4z2(chart):
    """承载相关四化：命身去重集合内化权/化科 vs 化忌。"""
    if not ziwei_available(chart):
        return _unknown_ziwei_guard()
    brs = palace_branches(chart, MING_SHEN)
    if not brs:
        return None, None, "命身宫位不可得"
    p = sid_hua_in(chart, brs, "权") or sid_hua_in(chart, brs, "科")
    n = sid_hua_in(chart, brs, "忌")
    return p, n, f"命身集合内化权/化科{'有' if p else '无'}，化忌{'有' if n else '无'}"


# ================= D5 识别好东西：能否辨别真正有价值的人和事 =================

def d5b1(chart):
    """食伤感知与表达通道：食伤透且有根并有不受六冲之根支。"""
    if not hour_is_known(chart):
        return _unknown_hour_guard()
    tou = tou_gan(chart, SHI_SHANG)
    if not tou:
        return False, False, "无食伤透干，两条件均假"
    gen_positions = set(you_gen(chart, SHI_SHANG))
    if not gen_positions:
        return False, True, "食伤透干但全部无根"
    z = _zhi_names(chart)
    free = [p for p in gen_positions if not affected_by_chong(chart, z[p])]
    p = len(free) >= 1
    n = (len(free) == 0)
    return p, n, f"食伤透干且有根支{len(gen_positions)}处，其中不受六冲{len(free)}处"


def d5b2(chart):
    """文昌辨识通道：文昌贵人所在支不受六冲 vs 全部受冲。"""
    if not hour_is_known(chart):
        return _unknown_hour_guard()
    brs = shensha_branches(chart, "文昌贵人")
    if not brs:
        return False, False, "无文昌贵人，两条件均假"
    free = [b for b in brs if not affected_by_chong(chart, b)]
    p = len(free) >= 1
    n = (len(free) == 0)
    return p, n, f"文昌贵人在{''.join(sorted(brs))}，不受六冲{''.join(sorted(free)) or '无'}"


def d5z1(chart):
    """昌曲在命身福德：见昌曲 vs 昌曲自身化忌。"""
    if not ziwei_available(chart):
        return _unknown_ziwei_guard()
    brs = palace_branches(chart, MING_SHEN_FUDE)
    if not brs:
        return None, None, "命身福德宫位不可得"
    has = count_stars(chart, brs, ("文昌", "文曲")) >= 1
    ji = any(("文昌化忌" in palaces(chart).get(b, {}).get("stars", [])) or
             ("文曲化忌" in palaces(chart).get(b, {}).get("stars", [])) for b in brs)
    return has, ji, f"命身福德集合（{len(brs)}宫）内昌曲{'有' if has else '无'}，昌曲化忌={'是' if ji else '否'}"


def d5z2(chart):
    """日月照明状态：命身福德迁移内太阳/太阴庙旺 vs 落陷（无日月记中性0）。"""
    if not ziwei_available(chart):
        return _unknown_ziwei_guard()
    brs = palace_branches(chart, MING_SHEN_FUDE_QIAN)
    if not brs:
        return None, None, "命身福德迁移宫位不可得"
    mw = [(s, v) for _, s, v in miaowang_of(chart, brs) if s in ("太阳", "太阴")]
    if not mw:
        return False, False, "命身福德迁移集合内无太阳/太阴（不满足正负条件，记中性 0）"
    if any(v is None for _, v in mw):
        return None, None, "太阳/太阴庙旺陷字段缺失，记未知"
    p = any(v in ("庙", "旺") for _, v in mw)
    n = any(v == "陷" for _, v in mw)
    return p, n, f"命身福德迁移内日月状态：{'、'.join(s + v for s, v in mw)}"


# ================= D6 生活体验感：人能否感受到生活的幸福与满足 =================

def d6b1(chart):
    """食神愉悦空间：食神透且有根（同五行藏干根），且无偏印透。"""
    if not hour_is_known(chart):
        return _unknown_hour_guard()
    shi_tou = bool(tou_gan(chart, ("食神",)))
    shi_gen = gen_zhi_count(chart, SHI_SHANG)
    pian_tou = bool(tou_gan(chart, ("偏印",)))
    p = bool(shi_tou and shi_gen >= 1 and not pian_tou)
    n = bool(shi_tou and pian_tou and gen_zhi_count(chart, YIN) >= 1 and shi_gen == 0)
    return p, n, (f"食神透干={'是' if shi_tou else '否'}、食伤同五行根支{shi_gen}处，"
                  f"偏印透干={'是' if pian_tou else '否'}")


def d6b2(chart):
    """压力与松弛通道：无官杀紧逼且食伤有根 vs 官杀多透而无印食转化。"""
    if not hour_is_known(chart):
        return _unknown_hour_guard()
    guan_tou = tou_gan(chart, GUAN_SHA)
    shishang_ok = bool(tou_gan(chart, SHI_SHANG) and gen_zhi_count(chart, SHI_SHANG))
    yin_ok = bool(tou_gan(chart, YIN) and gen_zhi_count(chart, YIN))
    p = (not guan_tou) and shishang_ok
    n = (len(guan_tou) >= 2) and (not shishang_ok) and (not yin_ok)
    return p, n, (f"官杀透干{len(guan_tou)}个，"
                  f"食伤透而有根={'是' if shishang_ok else '否'}，印透而有根={'是' if yin_ok else '否'}")


def d6z1(chart):
    """福德宫星曜滋养与紧绷：天府/天同享福星 vs 天机/巨门/陀罗/空劫紧绷星 >= 2。"""
    if not ziwei_available(chart):
        return _unknown_ziwei_guard()
    fb, fp = find_gong(chart, "福德")
    if fb is None:
        return None, None, "福德宫不可得"
    sl = fp["stars"]
    bases = {s.split("化")[0] for s in sl}
    p = bool(bases & {"天府", "天同"})
    neg_stars = {"天机", "巨门", "陀罗", "地空", "地劫"}
    cnt = len(bases & neg_stars)
    n = cnt >= 2
    return p, n, f"福德宫（{fb}）星曜：{'、'.join(sl) or '空宫'}；紧绷星{cnt}颗（阈值2）"


def d6z2(chart):
    """福德宫四化：化禄/化科滋养满足感 vs 化忌拧巴操心。"""
    if not ziwei_available(chart):
        return _unknown_ziwei_guard()
    fb, _ = find_gong(chart, "福德")
    if fb is None:
        return None, None, "福德宫不可得"
    p = sid_hua_in(chart, {fb}, "禄") or sid_hua_in(chart, {fb}, "科")
    n = sid_hua_in(chart, {fb}, "忌")
    return p, n, f"福德宫化禄/化科{'有' if p else '无'}，化忌{'有' if n else '无'}"


# ================= 阶段运限辅助提取（供行动建议参考，不参与 24 项先天计分）=================

def resolve_current_dayun(chart, age):
    dys = chart.get("bazi", {}).get("dayun") or []
    cur = None
    for dy in dys:
        if dy.get("start_age") is not None and dy["start_age"] <= age:
            cur = dy
    return cur


def resolve_current_daxian(chart, age):
    if not ziwei_available(chart):
        return None
    for dx in chart["ziwei"].get("daxian") or []:
        sa, ea = dx.get("start_age"), dx.get("end_age")
        if sa is not None and ea is not None and sa <= age <= ea:
            return dx
    return None


def resolve_liunian_ganzhi(birth_year, target_year):
    STEMS_ = "甲乙丙丁戊己庚辛壬癸"
    idx = (target_year - 4) % 60
    return STEMS_[idx % 10] + BRANCHES[idx % 12]


def build_yunxian_context(chart, as_of_str):
    """提取评估基准日的当前大运、紫微大限与流年信息，供报告行动建议引用。"""
    if not as_of_str or not hour_is_known(chart):
        return {}
    as_of_dt = date.fromisoformat(as_of_str)
    solar_str = chart.get("resolved_solar") or chart.get("input", {}).get("birth", "")
    birth_date_part = solar_str.split()[0]
    by, _, _ = map(int, birth_date_part.split("-"))
    eval_year = as_of_dt.year
    nominal_age = eval_year - by
    xusui_age = eval_year - by + 1

    cur_dy = None
    for dy in chart.get("bazi", {}).get("dayun") or []:
        sy = dy.get("start_year")
        if sy is not None and sy <= eval_year:
            cur_dy = dy
    if cur_dy is None:
        cur_dy = resolve_current_dayun(chart, nominal_age)

    cur_dx = resolve_current_daxian(chart, xusui_age) or resolve_current_daxian(chart, nominal_age)
    ln_gz = resolve_liunian_ganzhi(by, eval_year)
    return {
        "eval_year": eval_year,
        "age_nominal": nominal_age,
        "age_xusui": xusui_age,
        "current_dayun": cur_dy,
        "current_daxian": cur_dx,
        "liunian_ganzhi": ln_gz,
        "liunian_ming_branch": ln_gz[1] if ziwei_available(chart) else None,
    }


# ================= 汇总 24 项观察表 =================

TABLE = {
    "D1B1": d1b1, "D1B2": d1b2, "D1Z1": d1z1, "D1Z2": d1z2,
    "D2B1": d2b1, "D2B2": d2b2, "D2Z1": d2z1, "D2Z2": d2z2,
    "D3B1": d3b1, "D3B2": d3b2, "D3Z1": d3z1, "D3Z2": d3z2,
    "D4B1": d4b1, "D4B2": d4b2, "D4Z1": d4z1, "D4Z2": d4z2,
    "D5B1": d5b1, "D5B2": d5b2, "D5Z1": d5z1, "D5Z2": d5z2,
    "D6B1": d6b1, "D6B2": d6b2, "D6Z1": d6z1, "D6Z2": d6z2,
}


def derive_all(chart, ctx=None):
    """返回 24 项观察点的 {check_id: {positive, negative, reason}}。"""
    out = {}
    for cid, fn in TABLE.items():
        try:
            p, n, reason = fn(chart)
        except Exception as e:
            p, n, reason = None, None, f"推导异常：{type(e).__name__}: {e}"
        out[cid] = {"positive": p, "negative": n, "reason": reason}
    return out
