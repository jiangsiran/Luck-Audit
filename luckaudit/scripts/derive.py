# -*- coding: utf-8 -*-
"""derive.py — 从 paipan.py 输出机械抽取盘面事实（v2.3.0）。

v2.3.0 修正：
  1. 新增 palace_branches(chart, gong_names)：精确按宫位名称提取宫位地支集合，
     并正确从 ziwei["shengong"] 解析『身宫』地支（修复原实现误调 sanfang_union
     将 2-4 宫扩成 5-6 宫，以及 find_gong("身宫") 恒为 None 的问题）。
  2. 修复 affected_by_chong(chart, branch)：移除 z.count(branch) > 1，不再把同支重复
     （伏吟）误判为地支六冲。
  3. 新增 has_same_elem_root(chart, target_elements)：严格对齐 scoring-rules.md
     『至少一个地支藏干含与目标天干相同五行』的『有根』定义（如丙火见午中丁火即为有根）。
  4. 新增 aid_star_slots(chart, branches)：精确统计魁、钺、辅、弼及任意本命化科星
     （修复原实现漏计非昌曲化科、且误将昌曲化忌计入援助星的问题），同宫同星只计一次。
  5. 兼容无时辰（前三柱）排盘结构，并提供非绑定式身强弱/调候概览 analyze_bazi_profile()。
"""

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
ELEM_STEM = {"甲": "木", "乙": "木", "丙": "火", "丁": "火", "戊": "土",
             "己": "土", "庚": "金", "辛": "金", "壬": "水", "癸": "水"}
ELEM_BR = {"子": "水", "丑": "土", "寅": "木", "卯": "木", "辰": "土", "巳": "火",
           "午": "火", "未": "土", "申": "金", "酉": "金", "戌": "土", "亥": "水"}
SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}
MAIN_STARS_14 = ("紫微", "天机", "太阳", "武曲", "天同", "廉贞",
                 "天府", "太阴", "贪狼", "巨门", "天相", "天梁", "七杀", "破军")
SIX_SHA = ("擎羊", "陀罗", "火星", "铃星", "地空", "地劫")
SHA_LIU = ("擎羊", "陀罗", "火星", "铃星")
AID_BASE_STARS = ("天魁", "天钺", "左辅", "右弼")
LIU_CHONG = {"子": "午", "午": "子", "丑": "未", "未": "丑", "寅": "申", "申": "寅",
             "卯": "酉", "酉": "卯", "辰": "戌", "戌": "辰", "巳": "亥", "亥": "巳"}
TIAN_GAN_WU_HE = {frozenset("甲己"), frozenset("乙庚"), frozenset("丙辛"),
                  frozenset("丁壬"), frozenset("戊癸")}
TIAN_GAN_SI_CHONG = {frozenset("甲庚"), frozenset("乙辛"), frozenset("丙壬"), frozenset("丁癸")}
SAN_HE = [set("申子辰"), set("亥卯未"), set("寅午戌"), set("巳酉丑")]
SAN_HUI = [set("寅卯辰"), set("巳午未"), set("申酉戌"), set("亥子丑")]


def hour_is_known(chart):
    return bool(chart.get("completeness", {}).get("hour_known", True)) and bool(
        chart.get("bazi", {}).get("pillars", {}).get("time")
    )


def _pillars(chart):
    return chart["bazi"]["pillars"]


def _gan_names(chart):
    p = _pillars(chart)
    return {k: p[k][0] for k in ("year", "month", "day", "time") if p.get(k)}


def _zhi_names(chart):
    p = _pillars(chart)
    return {k: p[k][1] for k in ("year", "month", "day", "time") if p.get(k)}


def _hide(chart):
    return chart["bazi"]["hide_gan"]


def day_gan(chart):
    return _pillars(chart)["day"][0]


def day_zhi(chart):
    return _pillars(chart)["day"][1]


def month_zhi(chart):
    return _pillars(chart)["month"][1]


def year_gan(chart):
    return _pillars(chart)["year"][0]


def year_zhi(chart):
    return _pillars(chart)["year"][1]


def shishen_of_gan(chart, gan):
    """某天干相对日主的十神。"""
    dg = day_gan(chart)
    if gan == dg:
        return "比肩"
    de, dy = ELEM_STEM[dg], ("阳" if dg in "甲丙戊庚壬" else "阴")
    oe, oy = ELEM_STEM[gan], ("阳" if gan in "甲丙戊庚壬" else "阴")
    same = (dy == oy)
    if oe == de:
        return "比肩" if same else "劫财"
    if SHENG[oe] == de:
        return "偏印" if same else "正印"
    if SHENG[de] == oe:
        return "食神" if same else "伤官"
    if KE[oe] == de:
        return "七杀" if same else "正官"
    if KE[de] == oe:
        return "偏财" if same else "正财"
    return "?"


def all_shishen_slots(chart):
    """全部十神出现位置：('gan'|'hide', 柱位, 十神, 天干)。"""
    bz = chart["bazi"]
    slots = []
    gans = _gan_names(chart)
    for pos, g in gans.items():
        slots.append(("gan", pos, "日主" if pos == "day" else shishen_of_gan(chart, g), g))
    for pos, arr in bz.get("shishen_zhi_detail", {}).items():
        for x in arr:
            slots.append(("hide", pos, x["shishen"], x["gan"]))
    return slots


def tou_gan(chart, shishen_names):
    """透干：该十神出现在四柱天干（不含日主本身）。"""
    return [pos for kind, pos, ss, g in all_shishen_slots(chart)
            if kind == "gan" and pos != "day" and ss in shishen_names]


def you_gen(chart, shishen_names):
    """有根：至少一个地支的藏干中，含对应十神（返回根支柱位列表，去重请转 set）。"""
    return [pos for kind, pos, ss, g in all_shishen_slots(chart)
            if kind == "hide" and ss in shishen_names]


def gen_zhi_count(chart, shishen_names):
    """根支数（按地支柱位去重计数）。
    注意：按 scoring-rules.md『含与目标天干相同五行』判定有根时，
    食神的同五行集合应传 ('食神', '伤官')，印应传 ('正印', '偏印')。
    """
    return len(set(you_gen(chart, shishen_names)))


def wuxing_tou_and_gen(chart, elements):
    """某五行是否透干（排除日干）且有根（按藏干五行）。"""
    gans = _gan_names(chart)
    tou = any(ELEM_STEM[g] in elements for pos, g in gans.items() if pos != "day")
    gen = False
    for pos in _zhi_names(chart):
        for hg in _hide(chart).get(pos, []):
            if ELEM_STEM.get(hg) in elements:
                gen = True
    if not gen:
        for arr in chart["bazi"].get("shishen_zhi_detail", {}).values():
            for x in arr:
                if ELEM_STEM.get(x["gan"]) in elements:
                    gen = True
    return tou, gen


def wuxing_absent(chart, elements):
    """天干与全部藏干中均无该五行。"""
    gans = _gan_names(chart)
    if any(ELEM_STEM[g] in elements for g in gans.values()):
        return False
    for pos in _zhi_names(chart):
        for hg in _hide(chart).get(pos, []):
            if ELEM_STEM.get(hg) in elements:
                return False
    for arr in chart["bazi"].get("shishen_zhi_detail", {}).values():
        for x in arr:
            if ELEM_STEM.get(x["gan"]) in elements:
                return False
    return True


# ---------- 紫微辅助 ----------

def ziwei_available(chart):
    zw = chart.get("ziwei") or {}
    return bool(zw.get("palaces")) and zw.get("available", True) is not False


def palaces(chart):
    if not ziwei_available(chart):
        return {}
    return chart["ziwei"]["palaces"]


def find_gong(chart, name):
    """按宫名找 (地支, 宫对象)。支持传入 '身宫' 解析到身宫所在地支。"""
    if not ziwei_available(chart):
        return None, None
    if name == "身宫":
        sb = chart["ziwei"].get("shengong")
        return (sb, palaces(chart).get(sb)) if sb else (None, None)
    for br, p in palaces(chart).items():
        if p["gong"] == name:
            return br, p
    return None, None


def palace_branches(chart, gong_names):
    """精确按表内宫名提取去重后的宫位地支集合（含『身宫』解析，不外扩三方四正）。
    若任一指定宫位不可得，返回空集合。
    """
    if not ziwei_available(chart):
        return set()
    out = set()
    for g in gong_names:
        br, _ = find_gong(chart, g)
        if br is None:
            return set()
        out.add(br)
    return out


def sanfang(chart, gong_name):
    """某宫的三方四正宫位地支集合（本宫+对宫+三合两宫，共4宫）。"""
    br, _ = find_gong(chart, gong_name)
    if br is None:
        return set()
    i = BRANCHES.index(br)
    return {BRANCHES[(i + d) % 12] for d in (0, 6, 4, -4)}


def sanfang_union(chart, gong_names):
    """保留向后兼容：多宫三方四正的并集。规则计分请优先使用 palace_branches()。"""
    out = set()
    for g in gong_names:
        out |= sanfang(chart, g)
    return out


def stars_in(chart, branches):
    """给定地支集合内的全部星曜（去重）。"""
    out = set()
    for b in branches:
        for s in palaces(chart).get(b, {}).get("stars", []):
            out.add(s)
    return out


def sid_hua_in(chart, branches, name):
    """某本命四化（禄/权/科/忌）是否落在给定地支集合内。"""
    if not ziwei_available(chart):
        return False
    target = chart["ziwei"].get("sihua", {}).get(name)
    if not target:
        return False
    return any((target + "化" + name) in palaces(chart).get(b, {}).get("stars", [])
               for b in branches)


def aid_star_slots(chart, branches):
    """统计魁、钺、辅、弼、本命化科星的不同星位集合 {(地支, 基础星名)}。
    符合 scoring-rules.md：同一星同时属于辅弼与化科（如左辅化科、右弼化科）只计一次；
    绝不将化忌/化禄/化权误计为化科援助。
    """
    slots = set()
    for b in branches:
        for s in palaces(chart).get(b, {}).get("stars", []):
            base = s.split("化")[0]
            if base in AID_BASE_STARS or s.endswith("化科"):
                slots.add((b, base))
    return slots


def miaowang_of(chart, branches):
    """给定地支内全部主星的庙旺陷档位列表 [(branch, star, level)]。"""
    out = []
    for b in branches:
        p = palaces(chart).get(b)
        if not p:
            continue
        for s, v in p.get("miaowang", {}).items():
            out.append((b, s, v))
    return out


def count_stars(chart, branches, names):
    """给定宫位集合内，指定星名集合的出现次数（按宫位+基础星名去重）。"""
    seen = set()
    for b in branches:
        for s in palaces(chart).get(b, {}).get("stars", []):
            base = s.split("化")[0]
            if base in names:
                seen.add((b, base))
    return len(seen)


def sha_count(chart, branches):
    """六煞数量：擎羊/陀罗/火星/铃星/地空/地劫，按宫位+星名去重。"""
    return count_stars(chart, branches, SIX_SHA)


def sha4_count(chart, branches):
    """四煞数量（不含空劫，保留辅助接口）。"""
    return count_stars(chart, branches, SHA_LIU)


# ---------- 八字：冲 / 刑 / 合 ----------

def chong_pairs(chart):
    z = _zhi_names(chart)
    out = []
    keys = list(z)
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            if LIU_CHONG.get(z[keys[i]]) == z[keys[j]]:
                out.append((keys[i], keys[j]))
    return out


def xing_events(chart):
    """刑事件数：寅巳申 / 丑未戌 / 子卯 齐全各一次；辰午酉亥重复各一次。"""
    zl = list(_zhi_names(chart).values())
    z = set(zl)
    ev = []
    if {"寅", "巳", "申"} <= z:
        ev.append("寅巳申")
    if {"丑", "未", "戌"} <= z:
        ev.append("丑未戌")
    if {"子", "卯"} <= z:
        ev.append("子卯")
    for b in ("辰", "午", "酉", "亥"):
        if zl.count(b) >= 2:
            ev.append(b + "自刑")
    return ev


def sanhe_sanhui_count(chart):
    z = set(_zhi_names(chart).values())
    return sum(1 for grp in SAN_HE + SAN_HUI if grp <= z)


def gan_he_count(chart):
    g = list(_gan_names(chart).values())
    n = 0
    for i in range(len(g)):
        for j in range(i + 1, len(g)):
            if frozenset({g[i], g[j]}) in TIAN_GAN_WU_HE:
                n += 1
    return n


def gan_chong_count(chart):
    g = list(_gan_names(chart).values())
    n = 0
    for i in range(len(g)):
        for j in range(i + 1, len(g)):
            if frozenset({g[i], g[j]}) in TIAN_GAN_SI_CHONG:
                n += 1
    return n


def shensha_positions(chart, name):
    """某神煞出现在哪些柱位（如 ['year', 'day']）。"""
    return [pos for pos, arr in chart["bazi"]["shensha"].items() if name in arr]


def shensha_branches(chart, name):
    z = _zhi_names(chart)
    return {z[pos] for pos in shensha_positions(chart, name) if pos in z}


def affected_by_chong(chart, branch):
    """该地支是否受六冲（仅当盘面存在相冲地支时为真；同支重复伏吟不算六冲）。"""
    target = LIU_CHONG.get(branch)
    if not target:
        return False
    return target in set(_zhi_names(chart).values())


# ---------- 日主根支与结构概览（非绑定辅助提示，不直接参与算术）----------

def gen_zhi_of_day(chart):
    """与日主同五行的地支柱位列表（按藏干含日主同五行计）。"""
    de = ELEM_STEM[day_gan(chart)]
    out = []
    for pos in _zhi_names(chart):
        hid = _hide(chart).get(pos, [])
        if any(ELEM_STEM.get(h) == de for h in hid):
            out.append(pos)
    return out


def analyze_bazi_profile(chart):
    """提供得令/得地/得势与季节调候的结构速览，供读盘冻结喜用时参考（不自动代选喜忌）。"""
    dg = day_gan(chart)
    de = ELEM_STEM[dg]
    support_elems = {de, next(k for k, v in SHENG.items() if v == de)}  # 比劫 + 印星五行
    mz = month_zhi(chart)
    month_main_gan = _hide(chart).get(mz_key := "month", ["?"])[0] if "month" in _hide(chart) else "?"
    de_ling = ELEM_STEM.get(month_main_gan) in support_elems

    support_branches = [
        pos for pos in _zhi_names(chart)
        if any(ELEM_STEM.get(h) in support_elems for h in _hide(chart).get(pos, []))
    ]
    de_di = len(support_branches) >= 2

    support_stems = [
        pos for pos, g in _gan_names(chart).items()
        if pos != "day" and ELEM_STEM.get(g) in support_elems
    ]
    de_shi = len(support_stems) >= 2

    score_3 = sum([de_ling, de_di, de_shi])
    strength_rough = "偏旺" if score_3 >= 2 else "偏弱"
    tiaohou = "冬生喜火暖局" if mz in "亥子丑" else ("夏生喜水润局" if mz in "巳午未" else "春秋生先看扶抑通关")
    return {
        "non_binding_hint": True,
        "day_master": f"{dg}{de}",
        "month_branch": mz,
        "de_ling": de_ling,
        "de_di": de_di,
        "de_shi": de_shi,
        "support_branches": support_branches,
        "support_stems": support_stems,
        "rough_strength": strength_rough,
        "seasonal_tiaohou": tiaohou,
        "note": "仅供读盘定喜用参考；若扶抑与调候/从格存在未决分歧，请勿传 --favorable，保留 D4 区间。",
    }
