# -*- coding: utf-8 -*-
"""test_derive.py — 新六维 24 项自动推导层与偏差修复回归测试（v2.3）"""
import copy
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)

import paipan as P          # noqa: E402
import checks as C          # noqa: E402
import derive as D          # noqa: E402
from score import calculate, build_from_birth, run_shichen_probe_score  # noqa: E402


def chart_of(birth, gender="male", eval_year=2026):
    return P.generate_chart(birth, gender=gender, eval_year=eval_year)


class DeriveDeterminism(unittest.TestCase):
    def test_same_chart_same_derivation(self):
        ch = chart_of("2001-06-16 23:40")
        out_a = C.derive_all(ch)
        out_b = C.derive_all(ch)
        self.assertEqual(out_a, out_b)
        self.assertEqual(len(out_a), 24)

    def test_no_side_effects_on_chart(self):
        ch = chart_of("2001-06-16 23:40")
        before = json.dumps(ch, sort_keys=True, ensure_ascii=False)
        C.derive_all(ch)
        self.assertEqual(json.dumps(ch, sort_keys=True, ensure_ascii=False), before)


class EvidenceGatingAndAuditTiers(unittest.TestCase):
    def test_auto_derivation_not_verified_by_default(self):
        ch, data = build_from_birth("2001-06-16 23:40", "male", "2026-11-30",
                                    eval_year=2026, verify_auto=False)
        result = calculate(data)
        self.assertEqual(result["overall"]["known_checks"], 0)
        self.assertEqual(result["audit_seal"]["tier"], "UNVERIFIED")

    def test_l1_audit_tier_produces_complete_24_scores_in_one_shot(self):
        """L1 初审无需主观冻结喜忌即可一次性算出完整 24 项六维分数。"""
        ch, data = build_from_birth(
            "2001-06-16 23:40", "male", "2026-11-30",
            city="北京", audit_tier="L1", label="测试男盘"
        )
        result = calculate(data)
        self.assertEqual(result["audit_seal"]["tier"], "L1")
        self.assertEqual(result["overall"]["known_checks"], 24)
        self.assertEqual(result["overall"]["total_checks"], 24)
        self.assertEqual(result["overall"]["status"], "complete")
        self.assertIsNotNone(result["overall"]["mean_display"])

    def test_l0_shichen_probe_score(self):
        probe = run_shichen_probe_score(
            "1992-08-15", "female", "2026-11-30",
            shichen_list=["未", "申"], city="杭州"
        )
        self.assertEqual(probe["mode"], "L0_shichen_probe")
        self.assertEqual(probe["audit_seal"]["tier"], "L0")
        self.assertEqual(len(probe["candidates"]), 2)
        self.assertEqual(len(probe["dimension_envelope"]), 6)


class V22RuleCodeAlignmentFixes(unittest.TestCase):
    def test_fix1_palace_branches_exact_not_sanfang_expanded(self):
        ch = chart_of("2001-06-16 23:40")
        brs_msf = D.palace_branches(ch, ("命宫", "身宫", "福德"))
        self.assertLessEqual(len(brs_msf), 3)
        self.assertGreaterEqual(len(brs_msf), 2)
        shen_br, _ = D.find_gong(ch, "身宫")
        self.assertEqual(shen_br, ch["ziwei"]["shengong"])
        self.assertIn(shen_br, brs_msf)

    def test_fix2_duplicate_branch_fuyin_not_treated_as_chong(self):
        ch = chart_of("2001-06-16 23:40")
        fake = copy.deepcopy(ch)
        fake["bazi"]["pillars"] = {"year": "乙丑", "month": "丁丑", "day": "甲辰", "time": "丙寅"}
        fake["bazi"]["shensha"] = {
            "year": ["天乙贵人"], "month": ["天乙贵人"], "day": [], "time": []
        }
        self.assertFalse(D.affected_by_chong(fake, "丑"))
        p, n, _ = C.d3b2(fake)
        self.assertTrue(p)
        self.assertFalse(n)

    def test_fix3_zhengyin_does_not_block_d3b1(self):
        ch = chart_of("1990-06-15 08:20", gender="female")
        fake = copy.deepcopy(ch)
        fake["bazi"]["pillars"] = {"year": "癸亥", "month": "丙寅", "day": "甲辰", "time": "戊辰"}
        fake["bazi"]["shishen_zhi_detail"] = {
            k: P.shishen_zhi_all("甲", v[1]) for k, v in fake["bazi"]["pillars"].items()
        }
        p, n, reason = C.d3b1(fake)
        self.assertTrue(p, f"正印透干不应阻断 D3B1：{reason}")
        self.assertIn("偏印透干=0个", reason)

    def test_fix4_aid_stars_include_non_changqu_huake_and_exclude_huaji(self):
        ch_yi = chart_of("2005-06-16 23:40")
        all_slots = D.aid_star_slots(ch_yi, set(D.palaces(ch_yi)))
        self.assertIn("紫微", {s for _, s in all_slots})

        ch_ji = chart_of("1989-06-15 10:30")
        slots_ji = D.aid_star_slots(ch_ji, set(D.palaces(ch_ji)))
        names_ji = {s for _, s in slots_ji}
        self.assertIn("天梁", names_ji)
        self.assertNotIn("文曲", names_ji)

    def test_d4_good_luck_capacity_mapping(self):
        """验证新 D4（好运接得住）映射到日主根支与命身承载指标。"""
        ch = chart_of("2001-06-16 23:40")
        out = C.derive_all(ch)
        roots = D.gen_zhi_of_day(ch)
        self.assertEqual(out["D4B1"]["positive"], len(roots) >= 2)
        self.assertEqual(out["D4B1"]["negative"], len(roots) == 0)


class BoundaryCharts(unittest.TestCase):
    def test_boundary_cases_do_not_raise(self):
        cases = [("2024-02-03 23:00", "male"), ("2000-01-01 00:00", "female"),
                 ("1999-12-31 23:59", "male"), ("1970-01-01 12:00", "female")]
        for birth, g in cases:
            ch = chart_of(birth, gender=g)
            out = C.derive_all(ch)
            self.assertEqual(len(out), 24)
            for cid, item in out.items():
                self.assertNotIn("推导异常", item["reason"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
