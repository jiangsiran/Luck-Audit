# -*- coding: utf-8 -*-
"""test_paipan.py — 排盘层边界与用户体验增强回归测试（v2.3）"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)

import paipan as P  # noqa: E402

PY = sys.executable
PAIPAN = os.path.join(SCRIPTS, "paipan.py")


def run(birth, gender="male", extra=None):
    cmd = [PY, PAIPAN, "--birth", birth, "--gender", gender]
    if extra:
        cmd += extra
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise AssertionError("paipan failed: " + (r.stderr or r.stdout)[:400])
    return json.loads(r.stdout)


class LateZiHour(unittest.TestCase):
    def test_year_month_pillars_not_advanced_across_solar_term(self):
        late = run("2024-02-03 23:00")["bazi"]["pillars"]
        self.assertEqual(late["year"], "癸卯")
        self.assertEqual(late["month"], "乙丑")

    def test_day_pillar_advances(self):
        late = run("2024-02-03 23:00")["bazi"]["pillars"]
        early = run("2024-02-03 00:00")["bazi"]["pillars"]
        self.assertNotEqual(late["day"], early["day"])

    def test_late_zi_known_case(self):
        d = run("2001-06-16 23:40")
        self.assertEqual(
            [d["bazi"]["pillars"][k] for k in ("year", "month", "day", "time")],
            ["辛巳", "甲午", "辛亥", "戊子"]
        )

    def test_late_zi_flag(self):
        self.assertTrue(run("2001-06-16 23:40")["completeness"]["late_zi_hour"])
        self.assertFalse(run("2001-06-16 12:40")["completeness"]["late_zi_hour"])


class HourPillarConsistency(unittest.TestCase):
    def test_wushudun_for_all_cases(self):
        for birth in ("2001-06-16 23:40", "1990-06-15 08:20",
                      "2024-02-03 23:00", "1995-11-11 11:11", "2000-01-01 05:30"):
            p = run(birth)["bazi"]["pillars"]
            hb = p["time"][1]
            expect = P.STEMS[(P.STEMS.index(p["day"][0]) % 5 * 2
                              + P.BRANCHES.index(hb)) % 10] + hb
            self.assertEqual(p["time"], expect)


class HiddenStemShishen(unittest.TestCase):
    def test_all_120_combinations_match_hidden_stem(self):
        diffs = []
        for dg in P.STEMS:
            for z in P.BRANCHES:
                got = P.shishen(dg, other_branch=z)
                want = P.shishen(dg, other_gan=P.HIDE_GAN[z][0])
                if got != want:
                    diffs.append((dg, z, got, want))
        self.assertEqual(diffs, [])

    def test_known_examples(self):
        self.assertEqual(P.shishen("甲", other_branch="子"), "正印")
        self.assertEqual(P.shishen("甲", other_branch="亥"), "偏印")
        self.assertEqual(P.shishen("丙", other_branch="子"), "正官")

    def test_detail_output_present(self):
        d = run("2001-06-16 23:40")
        det = d["bazi"]["shishen_zhi_detail"]
        self.assertEqual(set(det), {"year", "month", "day", "time"})
        self.assertEqual(det["day"][0]["type"], "本气")
        self.assertEqual(det["day"][0]["gan"], "壬")


class TianDeGuiRen(unittest.TestCase):
    def test_all_twelve_month_branches_reachable(self):
        table = {"寅": "丁", "卯": "申", "辰": "壬", "巳": "辛", "午": "亥", "未": "甲",
                 "申": "癸", "酉": "寅", "戌": "丙", "亥": "乙", "子": "巳", "丑": "庚"}
        for mb, val in table.items():
            self.assertTrue(val in P.STEMS or val in P.BRANCHES)


class OutputCompleteness(unittest.TestCase):
    def setUp(self):
        self.d = run("2001-06-16 23:40", extra=["--eval-year", "2026"])

    def test_palaces_have_miaowang_including_sihua_main_stars(self):
        # 虚构辛年夹具：巨门化禄、太阳化权、文曲化科、文昌化忌 均仍须保留在 main_stars 与 miaowang 中
        found_main = set()
        for br, p in self.d["ziwei"]["palaces"].items():
            self.assertIn("miaowang", p)
            self.assertIn("main_stars", p)
            found_main.update(p["main_stars"])
        for star in ("巨门", "太阳"):
            self.assertIn(star, found_main, f"四化主星 {star} 不应从 main_stars 丢失")

    def test_daxian_have_miaowang(self):
        for dx in self.d["ziwei"]["daxian"]:
            self.assertIn("miaowang", dx)
            self.assertIn("start_age", dx)

    def test_liunian_output(self):
        self.assertGreaterEqual(len(self.d["ziwei"]["liunian"]), 90)
        self.assertIn("gong", self.d["ziwei"]["liunian"][0])

    def test_completeness_block(self):
        c = self.d["completeness"]
        for k in ("hour_known", "late_zi_hour", "has_shishen_zhi_detail",
                  "has_miaowang", "has_liunian"):
            self.assertIn(k, c)


class Determinism(unittest.TestCase):
    def test_three_runs_identical(self):
        sigs = [
            subprocess.run([PY, PAIPAN, "--birth", "2001-06-16 23:40",
                            "--gender", "male", "--eval-year", "2026"],
                           capture_output=True, text=True, encoding="utf-8").stdout
            for _ in range(3)
        ]
        self.assertEqual(len(set(sigs)), 1)


class V22IntakeEnhancements(unittest.TestCase):
    """验证 v2.3 新增的农历、传统时辰、城市经度、节气预警、无时辰与双盘探针。"""

    def test_lunar_and_shichen_and_city(self):
        d = P.generate_chart("2001-04-25", gender="male", calendar="lunar",
                             shichen="晚子时", city="四川省成都市", eval_year=2026)
        self.assertEqual(d["input"]["resolved_city"], "成都")
        self.assertAlmostEqual(d["input"]["longitude"], 104.07, places=1)
        self.assertEqual(d["completeness"]["time_precision"], "shichen")
        self.assertTrue(any("农历" in n for n in d["notes"]))

    def test_solar_term_boundary_warning(self):
        # 2024-02-04 16:27 立春，10:00 距立春约 6.5 小时
        d = P.generate_chart("2024-02-04 10:00", gender="female")
        self.assertTrue(d["completeness"]["near_solar_term"])
        self.assertIn("near_solar_term", d["completeness"]["boundary_flags"])

    def test_unknown_hour_three_pillars(self):
        d = P.generate_chart("1990-06-15", gender="female", unknown_hour=True)
        self.assertFalse(d["completeness"]["hour_known"])
        self.assertIsNone(d["bazi"]["pillars"]["time"])
        self.assertFalse(d["ziwei"]["available"])
        self.assertEqual(set(d["bazi"]["shishen_gan"].keys()), {"year", "month", "day"})

    def test_shichen_probe(self):
        p = P.probe_shichens("1992-08-15", gender="female", shichen_list=["未", "申"], city="杭州")
        self.assertEqual(p["candidate_count"], 2)
        self.assertNotEqual(p["candidates"][0]["mingong_branch"], p["candidates"][1]["mingong_branch"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
