# -*- coding: utf-8 -*-
"""
paipan.py — 好命审计·离线排盘脚本（v2.3.0）

输入出生时间与性别，输出八字 + 简化紫微盘的 JSON，供六维评估使用。
依赖：lunar-python==1.4.8（纯离线库，无网络调用，出生信息不出本机）

v2.3.0 用户体验升级（向后兼容 v2.1.0 全部参数与字段）：
  1. 原生支持农历输入（--calendar lunar [--leap-month]），消除大模型心算农转公误差。
  2. 支持传统十二时辰（--shichen 辰时 / 早子 / 晚子）及无时辰前三柱模式（--unknown-hour）。
  3. 支持相邻时辰双盘/多盘定盘探针（--probe-shichens "未,申"），供模糊出生时段『定盘三问』使用。
  4. 内置中国主要城市经度表（--city 成都），免查经纬度直接做真太阳时近似校正。
  5. 自动检测交节气（立春/惊蛰等十二节）前后 24 小时边界，生成具名复核预警。

v2.1.0 已修复并保留的回归保证：
  - 地支十神按『藏干』计算；晚子时日柱进次日而年月柱按真实时刻定节气；
  - 天德贵人干支双比；时柱按最终日柱五鼠遁自算；输出庙旺陷、流年与 completeness。

用法示例：
  python paipan.py --birth "2001-06-16 23:40" --gender female
  python paipan.py --birth "2002-05-20 09:30" --gender female --city 成都 --eval-year 2026
  python paipan.py --birth "1968-12-08" --calendar lunar --shichen 辰时 --gender male --city 西安
  python paipan.py --birth "1992-08-15" --gender female --probe-shichens "未,申" --city 杭州
  python paipan.py --birth "1990-06-15" --unknown-hour --gender female
"""
import argparse
import datetime
import json
import sys
from check_env import check_environment

try:
    check_environment()
except (RuntimeError, ImportError) as exc:
    print(json.dumps({"error": "dependency_version", "message": str(exc)}, ensure_ascii=False))
    sys.exit(2)

try:
    from lunar_python import Lunar, Solar
except ImportError:
    print(json.dumps({
        "error": "missing_dependency",
        "message": "缺少 lunar-python 库（要求 1.4.8），请在当前 Python 虚拟环境安装",
        "install": "python -m pip install -r requirements.txt"
    }, ensure_ascii=False, indent=2))
    sys.exit(2)

SCRIPT_VERSION = "paipan-v2.3.0"

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
ELEMENT_STEM = {"甲": "木", "乙": "木", "丙": "火", "丁": "火", "戊": "土",
                "己": "土", "庚": "金", "辛": "金", "壬": "水", "癸": "水"}
ELEMENT_BRANCH = {"子": "水", "丑": "土", "寅": "木", "卯": "木", "辰": "土", "巳": "火",
                  "午": "火", "未": "土", "申": "金", "酉": "金", "戌": "土", "亥": "水"}
YINYANG_STEM = {"甲": "阳", "丙": "阳", "戊": "阳", "庚": "阳", "壬": "阳",
                "乙": "阴", "丁": "阴", "己": "阴", "辛": "阴", "癸": "阴"}
SHENG_KE = {"木生火", "火生土", "土生金", "金生水", "水生木",
            "木克土", "土克水", "水克火", "火克金", "金克木"}
HIDE_GAN = {
    "子": ["癸"], "丑": ["己", "癸", "辛"], "寅": ["甲", "丙", "戊"], "卯": ["乙"],
    "辰": ["戊", "乙", "癸"], "巳": ["丙", "戊", "庚"], "午": ["丁", "己"],
    "未": ["己", "丁", "乙"], "申": ["庚", "壬", "戊"], "酉": ["辛"],
    "戌": ["戊", "辛", "丁"], "亥": ["壬", "甲"]
}
HIDE_TYPE = ["本气", "中气", "余气"]
NAYIN = {
    "甲子": "海中金", "乙丑": "海中金", "丙寅": "炉中火", "丁卯": "炉中火", "戊辰": "大林木", "己巳": "大林木",
    "庚午": "路旁土", "辛未": "路旁土", "壬申": "剑锋金", "癸酉": "剑锋金", "甲戌": "山头火", "乙亥": "山头火",
    "丙子": "涧下水", "丁丑": "涧下水", "戊寅": "城头土", "己卯": "城头土", "庚辰": "白蜡金", "辛巳": "白蜡金",
    "壬午": "杨柳木", "癸未": "杨柳木", "甲申": "泉中水", "乙酉": "泉中水", "丙戌": "屋上土", "丁亥": "屋上土",
    "戊子": "霹雳火", "己丑": "霹雳火", "庚寅": "松柏木", "辛卯": "松柏木", "壬辰": "长流水", "癸巳": "长流水",
    "甲午": "沙中金", "乙未": "沙中金", "丙申": "山下火", "丁酉": "山下火", "戊戌": "平地木", "己亥": "平地木",
    "庚子": "壁上土", "辛丑": "壁上土", "壬寅": "金箔金", "癸卯": "金箔金", "甲辰": "覆灯火", "乙巳": "覆灯火",
    "丙午": "天河水", "丁未": "天河水", "戊申": "大驿土", "己酉": "大驿土", "庚戌": "钗钏金", "辛亥": "钗钏金",
    "壬子": "桑柘木", "癸丑": "桑柘木", "甲寅": "大溪水", "乙卯": "大溪水", "丙辰": "沙中土", "丁巳": "沙中土",
    "戊午": "天上火", "己未": "天上火", "庚申": "石榴木", "辛酉": "石榴木", "壬戌": "大海水", "癸亥": "大海水"
}
NAYIN_ELEMENT = {
    "海中金": "金", "剑锋金": "金", "白蜡金": "金", "沙中金": "金", "金箔金": "金", "钗钏金": "金",
    "炉中火": "火", "山头火": "火", "霹雳火": "火", "山下火": "火", "覆灯火": "火", "天上火": "火",
    "大林木": "木", "杨柳木": "木", "松柏木": "木", "平地木": "木", "桑柘木": "木", "石榴木": "木",
    "路旁土": "土", "城头土": "土", "屋上土": "土", "壁上土": "土", "大驿土": "土", "沙中土": "土",
    "涧下水": "水", "泉中水": "水", "长流水": "水", "天河水": "水", "大溪水": "水", "大海水": "水"
}
CHANGSHENG = {"甲": "亥", "乙": "午", "丙": "寅", "丁": "酉", "戊": "寅",
              "己": "酉", "庚": "巳", "辛": "子", "壬": "申", "癸": "卯"}
DISHI_ORDER = ["长生", "沐浴", "冠带", "临官", "帝旺", "衰", "病", "死", "墓", "绝", "胎", "养"]

# ---------- 中国常用城市经度速查表（用于真太阳时近似校正）----------
CITY_LONGITUDES = {
    "北京": 116.41, "上海": 121.47, "天津": 117.20, "重庆": 106.55,
    "广州": 113.26, "深圳": 114.06, "佛山": 113.12, "东莞": 113.75, "珠海": 113.58,
    "惠州": 114.42, "中山": 113.39, "汕头": 116.68, "湛江": 110.36, "江门": 113.08,
    "杭州": 120.16, "宁波": 121.55, "温州": 120.70, "嘉兴": 120.76, "绍兴": 120.58,
    "金华": 119.65, "台州": 121.42, "湖州": 120.09,
    "南京": 118.80, "苏州": 120.59, "无锡": 120.31, "常州": 119.97, "徐州": 117.28,
    "南通": 120.89, "扬州": 119.41, "盐城": 120.16, "镇江": 119.43, "连云港": 119.22,
    "成都": 104.07, "绵阳": 104.68, "宜宾": 104.64, "南充": 106.11, "泸州": 105.44, "乐山": 103.77,
    "武汉": 114.31, "襄阳": 112.12, "宜昌": 111.29, "荆州": 112.24,
    "长沙": 112.94, "岳阳": 113.13, "常德": 111.70, "衡阳": 112.57, "株洲": 113.13,
    "郑州": 113.63, "洛阳": 112.45, "南阳": 112.53, "开封": 114.31,
    "济南": 117.12, "青岛": 120.38, "烟台": 121.45, "潍坊": 119.16, "临沂": 118.36,
    "威海": 122.12, "淄博": 118.05, "济宁": 116.59,
    "西安": 108.94, "咸阳": 108.71, "宝鸡": 107.24, "榆林": 109.73,
    "福州": 119.30, "厦门": 118.09, "泉州": 118.68, "漳州": 117.65,
    "合肥": 117.23, "芜湖": 118.43, "蚌埠": 117.39,
    "南昌": 115.86, "赣州": 114.93, "九江": 116.00,
    "石家庄": 114.51, "唐山": 118.18, "保定": 115.46, "邯郸": 114.54, "秦皇岛": 119.60,
    "太原": 112.55, "大同": 113.30,
    "沈阳": 123.43, "大连": 121.61, "鞍山": 122.99,
    "长春": 125.32, "吉林": 126.55,
    "哈尔滨": 126.54, "大庆": 125.10, "齐齐哈尔": 123.92,
    "昆明": 102.83, "大理": 100.27, "曲靖": 103.80,
    "贵阳": 106.63, "遵义": 106.93,
    "南宁": 108.37, "柳州": 109.41, "桂林": 110.29,
    "海口": 110.20, "三亚": 109.51,
    "兰州": 103.83, "西宁": 101.78, "银川": 106.23,
    "呼和浩特": 111.75, "包头": 109.84,
    "乌鲁木齐": 87.62, "喀什": 75.99, "伊宁": 81.32,
    "拉萨": 91.14,
    "香港": 114.17, "澳门": 113.54, "台北": 121.56, "台中": 120.67, "高雄": 120.30, "台南": 120.23,
}

# 传统十二时辰代表时间（含早子/晚子区分）
SHICHEN_REPRESENTATIVE = {
    "早子": (0, 30, "00:00-00:59 早子时"),
    "子": (0, 30, "00:00-00:59 早子时（若为 23:00-23:59 出生请改传『晚子』，日柱不同）"),
    "丑": (2, 0, "01:00-02:59 丑时"),
    "寅": (4, 0, "03:00-04:59 寅时"),
    "卯": (6, 0, "05:00-06:59 卯时"),
    "辰": (8, 0, "07:00-08:59 辰时"),
    "巳": (10, 0, "09:00-10:59 巳时"),
    "午": (12, 0, "11:00-12:59 午时"),
    "未": (14, 0, "13:00-14:59 未时"),
    "申": (16, 0, "15:00-16:59 申时"),
    "酉": (18, 0, "17:00-18:59 酉时"),
    "戌": (20, 0, "19:00-20:59 戌时"),
    "亥": (22, 0, "21:00-22:59 亥时"),
    "晚子": (23, 30, "23:00-23:59 晚子时"),
    "夜子": (23, 30, "23:00-23:59 晚子时"),
}

# Pinned MIT-licensed source table; see references/chart-conventions.md.
from brightness import MIAOWANG, TABLE_VERSION
MIAOWANG_POSITIVE = ("庙", "旺")
MIAOWANG_NEGATIVE = ("陷",)


def resolve_city_longitude(city_str):
    """解析城市名称对应的东经度数；未命中返回 (None, None)。"""
    if not city_str:
        return None, None
    cleaned = city_str.strip()
    for suffix in ("特别行政区", "维吾尔自治区", "壮族自治区", "回族自治区", "自治区", "自治州", "省", "市", "区", "县"):
        if cleaned.endswith(suffix) and len(cleaned) > len(suffix) + 1:
            cleaned = cleaned[:-len(suffix)]
    if cleaned in CITY_LONGITUDES:
        return cleaned, CITY_LONGITUDES[cleaned]
    for name, lng in sorted(CITY_LONGITUDES.items(), key=lambda x: -len(x[0])):
        if name in city_str:
            return name, lng
    return None, None


def normalize_shichen(sc):
    """标准化时辰输入，如 '辰时' -> '辰'，'晚子时' -> '晚子'。"""
    s = sc.strip().replace("時", "时")
    if s.endswith("时") and len(s) >= 2:
        s = s[:-1]
    if s not in SHICHEN_REPRESENTATIVE:
        valid = "、".join(SHICHEN_REPRESENTATIVE.keys())
        raise ValueError(f"不支持的时辰名称 '{sc}'，可选值：{valid}")
    return s


def miaowang(star, branch):
    """返回该主星在该支的庙旺陷档位；未收录返回 None（未知，不得补零）。"""
    return MIAOWANG.get(star, {}).get(branch)


def shishen(day_gan, other_gan=None, other_branch=None):
    """十神：以日干为我。地支十神按『藏干本气』计算。"""
    de, dy = ELEMENT_STEM[day_gan], YINYANG_STEM[day_gan]
    if other_branch is not None and other_gan is None:
        other_gan = HIDE_GAN[other_branch][0]
    if other_gan:
        oe, oy = ELEMENT_STEM[other_gan], YINYANG_STEM[other_gan]
    else:
        oe = ELEMENT_BRANCH[other_branch]
        oy = "阳" if other_branch in "子寅辰午申戌" else "阴"
    same = (dy == oy)
    if oe == de:
        return "比肩" if same else "劫财"
    if oe + "生" + de in SHENG_KE:
        return "偏印" if same else "正印"
    if de + "生" + oe in SHENG_KE:
        return "食神" if same else "伤官"
    if oe + "克" + de in SHENG_KE:
        return "七杀" if same else "正官"
    if de + "克" + oe in SHENG_KE:
        return "偏财" if same else "正财"
    return "?"


def shishen_zhi_all(day_gan, branch):
    """地支藏干的十神明细：[{gan, shishen, type}]，第一位为本气。"""
    out = []
    for i, g in enumerate(HIDE_GAN[branch]):
        out.append({"gan": g, "shishen": shishen(day_gan, other_gan=g),
                    "type": HIDE_TYPE[i] if i < len(HIDE_TYPE) else "余气"})
    return out


def dishi(day_gan, branch):
    start = BRANCHES.index(CHANGSHENG[day_gan])
    idx = BRANCHES.index(branch)
    if day_gan in "甲丙戊庚壬":
        return DISHI_ORDER[(idx - start) % 12]
    return DISHI_ORDER[(start - idx) % 12]


def hour_branch(hour):
    return BRANCHES[((hour + 1) // 2) % 12]


def jiazi_index(gz):
    return (STEMS.index(gz[0]), BRANCHES.index(gz[1]))


def liunian_zhisui(target_year):
    """流年地支（以立春换年口径近似，调用方须声明换年口径）。"""
    return BRANCHES[(target_year - 4) % 12]


# ---------------- 八字神煞 ----------------
def shensha_bazi(year_gan, year_zhi, day_gan, day_branch, month_branch, pillars_dict):
    out = {k: [] for k in ["year", "month", "day", "time"] if pillars_dict.get(k)}
    TIANYI = {"甲": "丑未", "乙": "子申", "丙": "亥酉", "丁": "亥酉", "戊": "丑未",
              "己": "子申", "庚": "丑未", "辛": "寅午", "壬": "卯巳", "癸": "卯巳"}
    tianyi = TIANYI[day_gan] + TIANYI[year_gan]
    wenchang = {"甲": "巳", "乙": "午", "丙": "申", "丁": "酉", "戊": "申",
                "己": "酉", "庚": "亥", "辛": "子", "壬": "寅", "癸": "卯"}[day_gan]
    ren = {"甲": "卯", "乙": "寅", "丙": "午", "丁": "巳", "戊": "午",
           "己": "巳", "庚": "酉", "辛": "申", "壬": "子", "癸": "亥"}[day_gan]
    hongyan = {"甲": "午", "乙": "申", "丙": "寅", "丁": "未", "戊": "辰",
               "己": "辰", "庚": "戌", "辛": "酉", "壬": "子", "癸": "申"}[day_gan]
    sanhe = day_branch
    if sanhe in "寅午戌":
        yima, taohua, jiang = "申", "卯", "午"
    elif sanhe in "申子辰":
        yima, taohua, jiang = "寅", "酉", "子"
    elif sanhe in "巳酉丑":
        yima, taohua, jiang = "亥", "午", "酉"
    else:
        yima, taohua, jiang = "巳", "子", "卯"
    if year_zhi in "申子辰":
        liue, jiesha = "卯", "巳"
    elif year_zhi in "寅午戌":
        liue, jiesha = "酉", "亥"
    elif year_zhi in "巳酉丑":
        liue, jiesha = "子", "寅"
    else:
        liue, jiesha = "午", "申"
    if year_zhi in "亥子丑":
        guchen, guasu = "寅", "戌"
    elif year_zhi in "寅卯辰":
        guchen, guasu = "巳", "丑"
    elif year_zhi in "巳午未":
        guchen, guasu = "申", "辰"
    else:
        guchen, guasu = "亥", "未"
    hongluan = BRANCHES[(3 - BRANCHES.index(year_zhi)) % 12]
    tiande = {"寅": "丁", "卯": "申", "辰": "壬", "巳": "辛", "午": "亥", "未": "甲",
              "申": "癸", "酉": "寅", "戌": "丙", "亥": "乙", "子": "巳", "丑": "庚"}[month_branch]
    if month_branch in "寅午戌":
        yuede = "丙"
    elif month_branch in "申子辰":
        yuede = "壬"
    elif month_branch in "亥卯未":
        yuede = "甲"
    else:
        yuede = "庚"
    TAIJI = {"甲": "子午", "乙": "子午", "丙": "卯酉", "丁": "卯酉", "戊": "辰戌丑未",
             "己": "辰戌丑未", "庚": "寅亥", "辛": "寅亥", "壬": "巳申", "癸": "巳申"}
    taiji = TAIJI[day_gan] + TAIJI[year_gan]
    jinyu = {"甲": "辰", "乙": "巳", "丙": "未", "丁": "申", "戊": "未",
             "己": "申", "庚": "戌", "辛": "亥", "壬": "丑", "癸": "寅"}[day_gan]
    FUXING = {"甲": "寅子", "乙": "丑亥", "丙": "寅子", "丁": "亥", "戊": "申",
              "己": "未酉", "庚": "午", "辛": "巳", "壬": "辰", "癸": "丑卯"}
    fuxing = FUXING[day_gan] + FUXING[year_gan]
    shiling = {"甲辰", "乙亥", "丙辰", "丁酉", "戊午", "庚戌", "庚寅", "辛亥", "壬寅", "癸未"}
    for key in ("year", "month", "day", "time"):
        p = pillars_dict.get(key)
        if not p:
            continue
        z, g = p[1], p[0]
        if z in tianyi: out[key].append("天乙贵人")
        if z == wenchang: out[key].append("文昌贵人")
        if z == ren: out[key].append("羊刃")
        if z == yima: out[key].append("驿马")
        if z == taohua: out[key].append("桃花")
        if z == jiang: out[key].append("将星")
        if z == hongyan: out[key].append("红艳")
        if z == liue: out[key].append("六厄")
        if z == jiesha: out[key].append("劫煞")
        if z == guchen: out[key].append("孤辰")
        if z == guasu: out[key].append("寡宿")
        if z == hongluan: out[key].append("红鸾")
        if g == tiande or z == tiande: out[key].append("天德贵人")
        if g == yuede: out[key].append("月德贵人")
        if z in taiji: out[key].append("太极贵人")
        if z == jinyu: out[key].append("金舆")
        if z in fuxing: out[key].append("福星贵人")
    if pillars_dict.get("day") in shiling:
        out["day"].append("十灵日")
    return out


# ---------------- 紫微 ----------------
SIHUA = {
    "甲": ("廉贞", "破军", "武曲", "太阳"), "乙": ("天机", "天梁", "紫微", "太阴"),
    "丙": ("天同", "天机", "文昌", "廉贞"), "丁": ("太阴", "天同", "天机", "巨门"),
    "戊": ("贪狼", "太阴", "右弼", "天机"), "己": ("武曲", "贪狼", "天梁", "文曲"),
    "庚": ("太阳", "武曲", "太阴", "天同"), "辛": ("巨门", "太阳", "文曲", "文昌"),
    "壬": ("天梁", "紫微", "左辅", "武曲"), "癸": ("破军", "巨门", "太阴", "贪狼")
}
MINGZHU = {"子": "贪狼", "丑": "巨门", "寅": "禄存", "卯": "文曲", "辰": "廉贞", "巳": "武曲",
           "午": "破军", "未": "武曲", "申": "廉贞", "酉": "文曲", "戌": "禄存", "亥": "巨门"}
SHENZHU = {"子": "火星", "午": "火星", "丑": "天相", "未": "天相", "寅": "天梁", "申": "天梁",
           "卯": "天同", "酉": "天同", "辰": "文昌", "戌": "文昌", "巳": "天机", "亥": "天机"}
KUIYUE = {"甲": ("丑", "未"), "戊": ("丑", "未"), "庚": ("丑", "未"), "乙": ("子", "申"), "己": ("子", "申"),
          # iztro v2.6.2 src/star/location.ts getKuiYueIndex: Xin -> Wu / Yin.
          "丙": ("亥", "酉"), "丁": ("亥", "酉"), "辛": ("午", "寅"), "壬": ("卯", "巳"), "癸": ("卯", "巳")}
LUCUN = {"甲": "寅", "乙": "卯", "丙": "巳", "戊": "巳", "丁": "午",
         "己": "午", "庚": "申", "辛": "酉", "壬": "亥", "癸": "子"}
GONG_NAMES = ["命宫", "兄弟", "夫妻", "子女", "财帛", "疾厄", "迁移", "交友", "官禄", "田宅", "福德", "父母"]
MAIN_STARS_14 = ("紫微", "天机", "太阳", "武曲", "天同", "廉贞",
                 "天府", "太阴", "贪狼", "巨门", "天相", "天梁", "七杀", "破军")


def ziwei_chart(year_gan, year_zhi, lunar_month, lunar_day, hour_idx, gender,
                birth_year=None, eval_year=None):
    mb = (2 + lunar_month - 1) % 12
    ming = (mb - hour_idx) % 12
    shen = (mb + hour_idx) % 12
    s0 = {"甲": 2, "己": 2, "乙": 4, "庚": 4, "丙": 6,
          "辛": 6, "丁": 8, "壬": 8, "戊": 0, "癸": 0}[year_gan]
    ming_gan_idx = (s0 + (ming - 2) % 12) % 10
    ming_gz = STEMS[ming_gan_idx] + BRANCHES[ming]
    ny = NAYIN[ming_gz]
    ju = {"水": 2, "木": 3, "金": 4, "土": 5, "火": 6}[NAYIN_ELEMENT[ny]]
    if lunar_day % ju == 0:
        pos = lunar_day // ju
    else:
        x = ju - (lunar_day % ju)
        y = (lunar_day + x) // ju
        pos = y + x if x % 2 == 0 else y - x
    pos = ((pos - 1) % 12) + 1
    zw = (pos + 1) % 12
    stars = [[] for _ in range(12)]
    for star, off in [("紫微", 0), ("天机", -1), ("太阳", -3), ("武曲", -4), ("天同", -5), ("廉贞", -8)]:
        stars[(zw + off) % 12].append(star)
    tf = (12 - ((zw - 2) % 12)) % 12
    tf = (tf + 2) % 12
    for star, off in [("天府", 0), ("太阴", 1), ("贪狼", 2), ("巨门", 3), ("天相", 4), ("天梁", 5), ("七杀", 6), ("破军", 10)]:
        stars[(tf + off) % 12].append(star)
    stars[(10 - hour_idx) % 12].append("文昌")
    stars[(4 + hour_idx) % 12].append("文曲")
    stars[(4 + lunar_month - 1) % 12].append("左辅")
    stars[(10 - (lunar_month - 1)) % 12].append("右弼")
    kui, yue = KUIYUE[year_gan]
    stars[BRANCHES.index(kui)].append("天魁")
    stars[BRANCHES.index(yue)].append("天钺")
    lu = BRANCHES.index(LUCUN[year_gan])
    stars[lu].append("禄存")
    stars[(lu + 1) % 12].append("擎羊")
    stars[(lu - 1) % 12].append("陀罗")
    if year_zhi in "寅午戌":
        huo0, ling0 = 1, 3
    elif year_zhi in "申子辰":
        huo0, ling0 = 2, 10
    elif year_zhi in "巳酉丑":
        huo0, ling0 = 3, 10
    else:
        huo0, ling0 = 9, 10
    stars[(huo0 + hour_idx) % 12].append("火星")
    stars[(ling0 + hour_idx) % 12].append("铃星")
    stars[(11 - hour_idx) % 12].append("地空")
    stars[(11 + hour_idx) % 12].append("地劫")
    hong = (3 - BRANCHES.index(year_zhi)) % 12
    stars[hong].append("红鸾")
    stars[(hong + 6) % 12].append("天喜")
    tianma = {"寅": "申", "午": "申", "戌": "申", "申": "寅", "子": "寅", "辰": "寅",
              "巳": "亥", "酉": "亥", "丑": "亥", "亥": "巳", "卯": "巳", "未": "巳"}[year_zhi]
    stars[BRANCHES.index(tianma)].append("天马")
    stars[(1 + lunar_month - 1) % 12].append("天姚")
    stars[(9 + lunar_month - 1) % 12].append("天刑")
    lu_s, quan_s, ke_s, ji_s = SIHUA[year_gan]
    for tag, s in [("禄", lu_s), ("权", quan_s), ("科", ke_s), ("忌", ji_s)]:
        for b in BRANCHES:
            idx = BRANCHES.index(b)
            if s in stars[idx]:
                stars[idx][stars[idx].index(s)] = s + "化" + tag
                break
    palaces = {}
    for i, name in enumerate(GONG_NAMES):
        b = BRANCHES[(ming - i) % 12]
        sl = stars[BRANCHES.index(b)]
        # 主星按剥离四化后缀识别，确保紫微化科、太阳化禄等仍归入 main_stars 与 miaowang
        main_raw = []
        for s in sl:
            base = s.split("化")[0]
            if base in MAIN_STARS_14 and base not in main_raw:
                main_raw.append(base)
        palaces[b] = {
            "gong": name, "stars": sl, "branch": b,
            "main_stars": main_raw,
            "miaowang": {s: miaowang(s, b) for s in main_raw},
        }
    yang_year = year_gan in "甲丙戊庚壬"
    forward = (yang_year and gender == "male") or (not yang_year and gender == "female")
    daxian = []
    for i in range(8):
        b = BRANCHES[(ming + i) % 12] if forward else BRANCHES[(ming - i) % 12]
        pm = palaces[b]["main_stars"]
        daxian.append({
            "ages": f"{ju + i*10}-{ju + i*10 + 9}",
            "start_age": ju + i * 10,
            "end_age": ju + i * 10 + 9,
            "branch": b,
            "gong": palaces[b]["gong"],
            "main_stars": pm,
            "miaowang": {s: miaowang(s, b) for s in pm},
            "stars": [s for s in palaces[b]["stars"]
                      if s.split("化")[0] in MAIN_STARS_14 or "化" in s]
        })
    liunian = []
    if birth_year:
        base = eval_year or birth_year
        for yr in range(birth_year, birth_year + 100):
            b = liunian_zhisui(yr)
            liunian.append({
                "year": yr, "age": yr - birth_year, "zhisui": b,
                "branch": b, "gong": palaces[b]["gong"],
                "palace_stars": palaces[b]["stars"],
                "is_current": yr == base,
            })
    return {
        "mingong": BRANCHES[ming], "mingong_ganzhi": ming_gz, "shengong": BRANCHES[shen],
        "shengong_gong": palaces[BRANCHES[shen]]["gong"],
        "wuxingju": (f"{NAYIN_ELEMENT[ny]}{ju}局"
                     .replace("2局", "二局").replace("3局", "三局")
                     .replace("4局", "四局").replace("5局", "五局").replace("6局", "六局")),
        "mingzhu": MINGZHU[BRANCHES[ming]], "shenzhu": SHENZHU[year_zhi],
        "sihua": {"禄": lu_s, "权": quan_s, "科": ke_s, "忌": ji_s},
        "palaces": palaces, "daxian": daxian, "liunian": liunian,
        "brightness_table": TABLE_VERSION,
        "miaowang_note": "十四主星采用 iztro 2.6.2 庙旺表；仅庙/旺计正向、陷计负向，其余保持原计分口径",
        "note": "简化紫微盘：含十四主星、四化、左右昌曲、魁钺、禄存羊陀、火铃空劫、红鸾天喜、天马天姚天刑；其余杂曜从简，完整细盘以测测App截图为准"
    }


def _check_solar_term_boundary(lunar_obj, birth_dt):
    """检查出生时刻是否在交节气（十二节）前后 24 小时之内。"""
    warnings = []
    try:
        for getter in (lunar_obj.getPrevJie, lunar_obj.getNextJie):
            jie = getter()
            if not jie:
                continue
            s = jie.getSolar()
            jdt = datetime.datetime(s.getYear(), s.getMonth(), s.getDay(),
                                    s.getHour(), s.getMinute(), s.getSecond())
            diff_hours = (birth_dt - jdt).total_seconds() / 3600.0
            if abs(diff_hours) <= 24.0:
                direction = "后" if diff_hours >= 0 else "前"
                warnings.append({
                    "term": jie.getName(),
                    "term_time": jdt.strftime("%Y-%m-%d %H:%M"),
                    "offset_hours": round(diff_hours, 2),
                    "message": (f"出生时刻位于节气『{jie.getName()}』（{jdt.strftime('%Y-%m-%d %H:%M')}）"
                                f"{direction}约 {abs(diff_hours):.1f} 小时，年月柱受真太阳时与节气精确时刻影响，建议截图复核")
                })
    except Exception:
        pass
    return warnings


def parse_date_time(birth_str, calendar="solar", leap_month=False,
                    shichen=None, unknown_hour=False):
    """统一解析公历/农历、具体时分/时辰/未知时辰，返回公历 (y, m, d, hh, mm, time_precision, extra_notes)。"""
    notes = []
    raw = birth_str.strip().replace("/", "-")
    parts = raw.split()
    date_part = parts[0]
    time_part = parts[1] if len(parts) > 1 else None
    y, m, dd = map(int, date_part.split("-"))

    if unknown_hour:
        hh, mm = 12, 0
        precision = "unknown"
        notes.append("出生时辰未知：仅排定年月日三柱，不伪造时柱与紫微十二宫完整分数")
    elif shichen:
        sc = normalize_shichen(shichen)
        hh, mm, sc_desc = SHICHEN_REPRESENTATIVE[sc]
        precision = "shichen"
        notes.append(f"按传统时辰排盘：{sc_desc}（取代表时刻 {hh:02d}:{mm:02d}）")
    elif time_part:
        if ":" in time_part:
            tparts = time_part.split(":")
            hh, mm = int(tparts[0]), int(tparts[1])
            precision = "minute"
        else:
            hh, mm = int(time_part), 0
            precision = "hour"
            notes.append(f"输入仅精确到小时（{hh:02d}时），按 {hh:02d}:00 排盘")
    else:
        raise ValueError("缺少出生时间：请提供 'YYYY-MM-DD HH:MM'，或搭配 --shichen / --unknown-hour")

    if calendar == "lunar":
        lunar_month_arg = -abs(m) if leap_month else abs(m)
        lunar_in = Lunar.fromYmdHms(y, lunar_month_arg, dd, hh, mm, 0)
        solar_converted = lunar_in.getSolar()
        sy, sm, sdd = solar_converted.getYear(), solar_converted.getMonth(), solar_converted.getDay()
        leap_txt = "闰" if leap_month else ""
        notes.append(f"已将农历 {y}年{leap_txt}{m}月{dd}日 换算为公历 {sy:04d}-{sm:02d}-{sdd:02d}")
        y, m, dd = sy, sm, sdd

    return y, m, dd, hh, mm, precision, notes


def generate_chart(birth, gender, longitude=None, city=None, eval_year=None,
                   calendar="solar", leap_month=False, shichen=None, unknown_hour=False):
    """核心排盘函数，返回完整排盘字典（可供其他脚本直接调用）。"""
    y, m, dd, hh, mm, precision, notes = parse_date_time(
        birth, calendar=calendar, leap_month=leap_month,
        shichen=shichen, unknown_hour=unknown_hour
    )
    resolved_city = None
    effective_lng = longitude
    if effective_lng is None and city:
        resolved_city, effective_lng = resolve_city_longitude(city)
        if effective_lng is not None:
            notes.append(f"出生地『{city}』匹配『{resolved_city}』（东经 {effective_lng}°）")
        else:
            notes.append(f"未在内置城市表匹配到『{city}』，本次未做经度校正（可改传 --longitude）")

    if effective_lng is not None and not unknown_hour:
        shift = int(round((effective_lng - 120) * 4))
        base = datetime.datetime(y, m, dd, hh, mm) + datetime.timedelta(minutes=shift)
        y, m, dd, hh, mm = base.year, base.month, base.day, base.hour, base.minute
        notes.append(f"已按经度{effective_lng}做真太阳时近似校正（{shift:+d}分钟，未含均时差）")

    birth_year = y
    birth_dt = datetime.datetime(y, m, dd, hh, mm, 0)
    solar_real = Solar.fromYmdHms(y, m, dd, hh, mm, 0)
    lunar_real = solar_real.getLunar()
    ec_real = lunar_real.getEightChar()
    try:
        ec_real.setSect(2)
    except Exception:
        pass

    late_zi = (not unknown_hour) and (hh == 23)
    ec_for_yun = ec_real
    if late_zi:
        nxt = birth_dt + datetime.timedelta(days=1)
        solar_next = Solar.fromYmdHms(nxt.year, nxt.month, nxt.day, hh, mm, 0)
        lunar = solar_next.getLunar()
        ec_next = lunar.getEightChar()
        try:
            ec_next.setSect(2)
        except Exception:
            pass
        pillars_map = {"year": ec_real.getYear(), "month": ec_real.getMonth(),
                       "day": ec_next.getDay(), "time": None}
        ec_for_yun = ec_next
        notes.append("23:00-23:59 为晚子时：日柱与农历日按次日，年柱/月柱仍按真实出生时刻定节气")
    else:
        pillars_map = {"year": ec_real.getYear(), "month": ec_real.getMonth(),
                       "day": ec_real.getDay(), "time": None}
        lunar = lunar_real

    if not unknown_hour:
        hb = hour_branch(hh)
        ds_idx = STEMS.index(pillars_map["day"][0])
        pillars_map["time"] = STEMS[(ds_idx % 5 * 2 + BRANCHES.index(hb)) % 10] + hb

    day_gan, day_zhi = pillars_map["day"][0], pillars_map["day"][1]
    month_zhi = pillars_map["month"][1]
    gs, zs = jiazi_index(pillars_map["day"])
    xun_start = (zs - gs) % 12
    xunkong = BRANCHES[(xun_start - 2) % 12] + BRANCHES[(xun_start - 1) % 12]

    active_keys = [k for k in ("year", "month", "day", "time") if pillars_map[k] is not None]
    bazi = {
        "pillars": pillars_map,
        "shishen_gan": {k: ("日主" if k == "day" else shishen(day_gan, other_gan=pillars_map[k][0]))
                        for k in active_keys},
        "shishen_zhi": {k: shishen(day_gan, other_branch=pillars_map[k][1])
                        for k in active_keys},
        "shishen_zhi_detail": {k: shishen_zhi_all(day_gan, pillars_map[k][1])
                               for k in active_keys},
        "hide_gan": {k: HIDE_GAN[pillars_map[k][1]] for k in active_keys},
        "nayin": {k: NAYIN[pillars_map[k]] for k in active_keys},
        "dishi": {k: dishi(day_gan, pillars_map[k][1]) for k in active_keys},
        "xunkong": xunkong,
        "shensha": shensha_bazi(pillars_map["year"][0], pillars_map["year"][1],
                                day_gan, day_zhi, month_zhi, pillars_map),
    }
    tally = {"木": 0, "火": 0, "土": 0, "金": 0, "水": 0}
    for k in active_keys:
        p = pillars_map[k]
        tally[ELEMENT_STEM[p[0]]] += 1
        tally[ELEMENT_BRANCH[p[1]]] += 1
    bazi["wuxing_tally"] = tally

    try:
        yun = ec_for_yun.getYun(1 if gender == "male" else 0)
        dys = []
        for dy in yun.getDaYun(9):
            if dy.getGanZhi():
                dys.append({"ganzhi": dy.getGanZhi(), "start_age": dy.getStartAge(),
                            "start_year": dy.getStartYear()})
        bazi["dayun"] = dys
    except Exception as e:
        bazi["dayun_error"] = str(e)

    lunar_month = abs(lunar.getMonth())
    is_leap_lunar = lunar.getMonth() < 0
    if is_leap_lunar:
        notes.append("农历闰月出生，排盘按当月处理，流派间有差异")

    term_warnings = _check_solar_term_boundary(lunar_real, birth_dt)
    for tw in term_warnings:
        notes.append(tw["message"])

    if not unknown_hour:
        ziwei = ziwei_chart(pillars_map["year"][0], pillars_map["year"][1],
                            lunar_month, lunar.getDay(),
                            BRANCHES.index(hour_branch(hh)), gender,
                            birth_year=birth_year, eval_year=eval_year)
    else:
        ziwei = {
            "available": False,
            "note": "出生时辰未知，紫微命宫与十二宫排布依赖时辰，不生成假盘"
        }

    boundary_flags = []
    if late_zi:
        boundary_flags.append("late_zi_hour")
    if is_leap_lunar:
        boundary_flags.append("lunar_leap_month")
    if term_warnings:
        boundary_flags.append("near_solar_term")
    if effective_lng is None:
        boundary_flags.append("no_longitude_correction")
    if precision in ("shichen", "hour"):
        boundary_flags.append("coarse_time_precision")

    input_meta = {"birth": birth, "gender": gender, "longitude": effective_lng}
    if city:
        input_meta["city"] = city
        input_meta["resolved_city"] = resolved_city
    if calendar != "solar":
        input_meta["calendar"] = calendar
        input_meta["leap_month"] = bool(leap_month)
    if shichen:
        input_meta["shichen"] = shichen

    return {
        "script_version": SCRIPT_VERSION,
        "input": input_meta,
        "resolved_solar": f"{y:04d}-{m:02d}-{dd:02d}" + ("" if unknown_hour else f" {hh:02d}:{mm:02d}"),
        "lunar_date": {"year": lunar.getYearInChinese(), "month": lunar_month,
                       "day": lunar.getDay(), "is_leap_month": is_leap_lunar},
        "bazi": bazi,
        "ziwei": ziwei,
        "notes": notes,
        "completeness": {
            "hour_known": not unknown_hour,
            "time_precision": precision,
            "late_zi_hour": late_zi,
            "near_solar_term": bool(term_warnings),
            "solar_term_warnings": term_warnings,
            "boundary_flags": boundary_flags,
            "has_shishen_zhi_detail": True,
            "has_miaowang": not unknown_hour,
            "has_liunian": bool(ziwei.get("liunian")) if not unknown_hour else False,
            "has_longitude_correction": effective_lng is not None,
            "note": "本脚本按传入参数排盘，不校验出生信息的真实性；时辰未知时调用方不得用本输出生成完整分数",
        },
    }


def probe_shichens(birth, gender, shichen_list, longitude=None, city=None,
                   eval_year=None, calendar="solar", leap_month=False):
    """对模糊出生时段（如『未,申』）并排排盘，提取关键差异供『定盘三问』使用。"""
    date_only = birth.strip().split()[0]
    candidates = []
    for raw_sc in shichen_list:
        sc = normalize_shichen(raw_sc)
        ch = generate_chart(
            date_only, gender=gender, longitude=longitude, city=city,
            eval_year=eval_year, calendar=calendar, leap_month=leap_month, shichen=sc
        )
        zw = ch["ziwei"]
        ming_br = zw["mingong"]
        ming_pal = zw["palaces"][ming_br]
        shen_br = zw["shengong"]
        fude_pal = next((p for p in zw["palaces"].values() if p["gong"] == "福德"), {})
        candidates.append({
            "shichen": sc,
            "resolved_solar": ch["resolved_solar"],
            "pillars": ch["bazi"]["pillars"],
            "time_shishen_gan": ch["bazi"]["shishen_gan"]["time"],
            "time_shishen_zhi": ch["bazi"]["shishen_zhi"]["time"],
            "mingong_branch": ming_br,
            "mingong_stars": ming_pal.get("stars", []),
            "shengong_gong": zw["shengong_gong"],
            "shengong_stars": zw["palaces"][shen_br].get("stars", []),
            "fude_stars": fude_pal.get("stars", []),
            "wuxingju": zw["wuxingju"],
            "chart": ch,
        })
    return {
        "script_version": SCRIPT_VERSION,
        "mode": "shichen_probe",
        "candidate_count": len(candidates),
        "candidates": candidates,
        "usage_note": "请结合候选盘的命宫主星、身宫落点与时柱十神，向用户提出 2-3 个具体行为/性格体感问题辅助定盘；未定盘前展示双盘交集区间。",
    }


def main():
    ap = argparse.ArgumentParser(description="好命审计·离线排盘脚本 v2.3")
    ap.add_argument("--birth", required=True,
                    help='格式 "YYYY-MM-DD HH:MM"；若搭配 --shichen 或 --unknown-hour 可只传 "YYYY-MM-DD"')
    ap.add_argument("--gender", required=True, choices=["male", "female"])
    ap.add_argument("--calendar", choices=["solar", "lunar"], default="solar",
                    help="日历类型：solar（公历，默认）或 lunar（农历）")
    ap.add_argument("--leap-month", action="store_true",
                    help="农历闰月标记（仅在 --calendar lunar 时生效）")
    ap.add_argument("--shichen", default=None,
                    help="传统十二时辰（如：辰时、未、早子、晚子），适合不知精确分钟时使用")
    ap.add_argument("--unknown-hour", action="store_true",
                    help="出生时辰未知模式：仅排年月日三柱，不排假时柱与紫微盘")
    ap.add_argument("--probe-shichens", default=None,
                    help='模糊时段定盘探针，逗号分隔多个候选时辰，如 "未,申"')
    ap.add_argument("--city", default=None, help="出生城市名（如：成都、杭州），自动匹配经度校正真太阳时")
    ap.add_argument("--longitude", type=float, default=None, help="出生地东经度数（优先级高于 --city）")
    ap.add_argument("--eval-year", type=int, default=None, help="评估年份，用于标记流年 is_current（可选）")
    args = ap.parse_args()

    try:
        if args.probe_shichens:
            sc_list = [x.strip() for x in args.probe_shichens.split(",") if x.strip()]
            out = probe_shichens(
                args.birth, args.gender, sc_list,
                longitude=args.longitude, city=args.city,
                eval_year=args.eval_year, calendar=args.calendar,
                leap_month=args.leap_month
            )
        else:
            out = generate_chart(
                args.birth, args.gender,
                longitude=args.longitude, city=args.city,
                eval_year=args.eval_year, calendar=args.calendar,
                leap_month=args.leap_month, shichen=args.shichen,
                unknown_hour=args.unknown_hour
            )
        print(json.dumps(out, ensure_ascii=False, indent=2))
    except Exception as exc:
        print(json.dumps({
            "error": "invalid_paipan_input",
            "message": str(exc)
        }, ensure_ascii=False, indent=2), file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
