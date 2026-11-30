# -*- coding: utf-8 -*-
"""Regression tests for scoring invariants (新六维 24 项等权架构 v2.3)."""
import copy
import json
import os
import sys
import unittest
from fractions import Fraction

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from score import calculate, CHECK_IDS, ROWS, unique_object  # noqa: E402


def fixture(value=0):
    return {
        "rule_version": "2.3.0",
        "subject_id": "synthetic-case",
        "as_of": "2026-11-30",
        "conventions": {
            "chart_source": "人工测试数据",
            "calendar": "公历",
            "timezone": "Asia/Shanghai",
            "birth_time_known": True,
            "day_boundary": "测试口径",
            "ziwei_year_boundary": "测试口径",
        },
        "evidence": {
            "E1": {
                "source": "测试夹具",
                "locator": "规范化条件",
                "value": "合成布尔条件，不代表真实命盘",
                "verified": True,
            }
        },
        "checks": {
            cid: {
                "positive": value > 0,
                "negative": value < 0,
                "evidence_ids": ["E1"],
                "reason": "合成条件",
            }
            for cid in sorted(CHECK_IDS)
        },
    }


class ScoringInvariants(unittest.TestCase):
    def test_six_dimensions_and_24_checks_structure(self):
        self.assertEqual(len(ROWS), 6)
        self.assertEqual(len(CHECK_IDS), 24)
        res = calculate(fixture(0))
        expected_defs = {
            "D1": ("人生性价比", "付出与所得是否匹配"),
            "D2": ("能量不打架", "内在驱动力是否存在冲突"),
            "D3": ("危机有助力", "是否具备化解困境的条件"),
            "D4": ("好运接得住", "能否承载机会、财富与责任"),
            "D5": ("识别好东西", "能否辨别真正有价值的人和事"),
            "D6": ("生活体验感", "人能否感受到生活的幸福与满足"),
        }
        for k, (want_name, want_def) in expected_defs.items():
            self.assertEqual(res["dimensions"][k]["name"], want_name)
            self.assertEqual(res["dimensions"][k]["definition"], want_def)

    def test_full_high_low_neutral_allowed(self):
        for value, expected in ((-1, 1), (0, 3), (1, 5)):
            result = calculate(fixture(value))
            self.assertEqual({dim["score"] for dim in result["dimensions"].values()}, {expected})
            self.assertTrue(result["overall"]["all_rows_equal"])
            self.assertEqual(result["overall"]["relative_lowest"], [])

    def test_neutral_is_different_from_mixed(self):
        neutral = calculate(fixture())
        data = fixture()
        data["checks"]["D1B1"].update(positive=True, negative=True)
        mixed = calculate(data)
        self.assertEqual(mixed["dimensions"]["D1"]["score"], 3)
        self.assertEqual(neutral["dimensions"]["D1"]["balance_type"], "neutral")
        self.assertEqual(mixed["dimensions"]["D1"]["balance_type"], "mixed")

    def test_opposite_systems_keep_both(self):
        data = fixture()
        for suffix in ("B1", "B2"):
            data["checks"]["D1" + suffix].update(positive=True, negative=False)
        for suffix in ("Z1", "Z2"):
            data["checks"]["D1" + suffix].update(positive=False, negative=True)
        row = calculate(data)["dimensions"]["D1"]
        self.assertEqual(row["score"], 3)
        self.assertTrue(row["opposing_systems"])
        self.assertEqual(row["systems"]["bazi"]["score"], 5)
        self.assertEqual(row["systems"]["ziwei"]["score"], 1)

    def test_missing_is_interval_not_three(self):
        data = fixture()
        del data["checks"]["D1B1"]
        result = calculate(data)
        self.assertIsNone(result["dimensions"]["D1"]["score"])
        self.assertEqual(result["dimensions"]["D1"]["range"], [2.5, 3.5])
        self.assertIsNone(result["overall"]["mean_display"])
        self.assertEqual(result["overall"]["strongest"], [])
        self.assertEqual(result["overall"]["range_display"], ["2.9", "3.1"])

    def test_no_information_no_point_score(self):
        data = fixture()
        data["checks"] = {}
        result = calculate(data)
        self.assertEqual(result["overall"]["known_checks"], 0)
        self.assertEqual(result["dimensions"]["D1"]["status"], "unscored")
        self.assertEqual(result["overall"]["range_display"], ["1.0", "5.0"])

    def test_unknown_birth_time_blocks_placeholder_chart(self):
        data = fixture(1)
        data["conventions"]["birth_time_known"] = False
        self.assertEqual(calculate(data)["overall"]["known_checks"], 0)

    def test_unverified_evidence_blocks_scores(self):
        data = fixture(1)
        data["evidence"]["E1"]["verified"] = False
        self.assertEqual(calculate(data)["overall"]["known_checks"], 0)

    def test_data_conflict_is_not_mixed_zero(self):
        data = fixture()
        data["checks"]["D1B1"]["data_conflict"] = True
        result = calculate(data)
        self.assertIsNone(result["checks"]["D1B1"]["value"])
        self.assertIsNone(result["dimensions"]["D1"]["score"])

    def test_six_dimension_equal_weighting(self):
        # D1..D5 各为 4.0，D6 为 2.0 -> 均分 = (20 + 2) / 6 = 22/6 = 11/3 -> 3.7
        data = fixture()
        for row in ("D1", "D2", "D3", "D4", "D5"):
            for suffix in ("B1", "B2"):
                data["checks"][row + suffix]["positive"] = True
        for suffix in ("B1", "B2"):
            data["checks"]["D6" + suffix]["negative"] = True
        result = calculate(data)
        self.assertEqual(result["overall"]["mean_exact"], "11/3")
        self.assertEqual(result["overall"]["mean_display"], "3.7")
        self.assertEqual(result["overall"]["relative_lowest"], ["D6"])

    def test_half_up_no_intermediate_rounding(self):
        # 5 维为 3.0，1 维为 3.5 -> 均分 = 18.5 / 6 = 37/12 ≈ 3.0833 -> 3.1
        data = fixture()
        data["checks"]["D4B1"]["positive"] = True
        result = calculate(data)
        self.assertEqual(Fraction(result["overall"]["mean_exact"]), Fraction(37, 12))
        self.assertEqual(result["overall"]["mean_display"], "3.1")

    def test_known_neutral_requires_evidence(self):
        data = fixture()
        data["checks"]["D1B1"]["evidence_ids"] = []
        with self.assertRaises(ValueError):
            calculate(data)

    def test_invalid_inputs_fail_clearly(self):
        variants = []
        data = fixture(); data["checks"]["typo"] = {}; variants.append(data)
        data = fixture(); data["checks"]["D5aB1"] = data["checks"]["D4B1"]; variants.append(data)
        data = fixture(); data["checks"]["D1B1"]["positive"] = 1; variants.append(data)
        data = fixture(); data["as_of"] = "2026-02-30"; variants.append(data)
        data = fixture(); data["checks"]["D1B1"]["evidence_ids"] = ["missing"]; variants.append(data)
        data = fixture(); data["rule_version"] = "unknown"; variants.append(data)
        for data in variants:
            with self.assertRaises(ValueError):
                calculate(data)
        with self.assertRaises(ValueError):
            json.loads('{"a":1,"a":2}', object_pairs_hook=unique_object)

    def test_repeatability_and_key_order(self):
        data = fixture(1)
        before = copy.deepcopy(data)
        first = calculate(data)
        self.assertEqual(first, calculate(data))
        self.assertEqual(data, before)
        reversed_data = {key: data[key] for key in reversed(data)}
        self.assertEqual(first, calculate(reversed_data))

    def test_positive_condition_increases_only_its_row(self):
        data = fixture()
        first = calculate(data)
        data["checks"]["D5Z2"]["positive"] = True
        second = calculate(data)
        self.assertEqual(second["dimensions"]["D5"]["score"], 3.5)
        for row in ("D1", "D2", "D3", "D4", "D6"):
            self.assertEqual(first["dimensions"][row], second["dimensions"][row])


if __name__ == "__main__":
    unittest.main()
