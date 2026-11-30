# -*- coding: utf-8 -*-
"""test_render.py — 验证新六维名称与释义在 SVG 审计图和 H5 报告中的完整呈现（v2.3）"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from score import build_from_birth, calculate  # noqa: E402
from render import render_svg_card, render_h5_report, validate_narrative  # noqa: E402

EXPECTED_SIX_DIMS = [
    ("人生性价比", "付出与所得是否匹配"),
    ("能量不打架", "内在驱动力是否存在冲突"),
    ("危机有助力", "是否具备化解困境的条件"),
    ("好运接得住", "能否承载机会、财富与责任"),
    ("识别好东西", "能否辨别真正有价值的人和事"),
    ("生活体验感", "人能否感受到生活的幸福与满足"),
]


def sample_narrative():
    dims = {}
    for r in ("D1", "D2", "D3", "D4", "D5", "D6"):
        dims[r] = {
            "short_note": "结构稳健有缓冲",
            "body": "这是一段面向零基础读者的现代白话解释：你的底盘配置偏向稳扎稳打，遇到外部压力时有专业能力做缓冲垫。"
        }
    return {
        "display_name": "测试用户",
        "title_tag": "测试用户 · 壬寅日水木相生 · 天同坐命",
        "masked_title_tag": "某男盘 · 壬寅日主 · 天同坐命",
        "curve_type": "台阶型",
        "verdict": "底盘稳健、越往后越吃香的<em>台阶型</em>配置。",
        "dimensions": dims,
        "advices": [
            {"action": "今年聚焦打磨一件代表作", "why": "当前运限利专业口碑沉淀"}
        ],
        "glossary": [
            {"term": "日主", "meaning": "八字中代表你本人的核心属性"}
        ],
    }


class RenderDeterminismAndPrivacy(unittest.TestCase):
    def setUp(self):
        _, data = build_from_birth(
            "2001-06-16 23:40", "male", "2026-11-30",
            city="北京", audit_tier="L1", label="测试用户"
        )
        self.score_data = calculate(data)
        self.narrative = sample_narrative()

    def test_svg_and_h5_embed_all_six_dimension_names_and_definitions(self):
        validate_narrative(self.narrative, self.score_data)
        svg = render_svg_card(self.score_data, self.narrative, use_masked_title=True)
        h5 = render_h5_report(self.score_data, self.narrative, default_masked=True)

        self.assertIn("<svg", svg)
        self.assertIn("好命审计图", svg)
        self.assertIn("3.0 基准", svg)
        self.assertIn("初审回执", svg)
        self.assertIn("<!DOCTYPE html>", h5)
        self.assertIn("六维审计图", h5)
        self.assertIn("查看审计底稿", h5)

        for name, definition in EXPECTED_SIX_DIMS:
            self.assertIn(name, svg, f"SVG 审计图缺少维度名：{name}")
            self.assertIn(definition, svg, f"SVG 审计图缺少维度释义：{definition}")
            self.assertIn(name, h5, f"H5 报告缺少维度名：{name}")
            self.assertIn(definition, h5, f"H5 报告缺少维度释义：{definition}")

    def test_strip_private_removes_raw_birth_timestamp(self):
        h5_stripped = render_h5_report(
            self.score_data, self.narrative, default_masked=True, strip_private=True
        )
        self.assertNotIn("2001-06-16", h5_stripped)
        self.assertNotIn("privacyToggle", h5_stripped)
        self.assertIn("匿名报告", h5_stripped)

    def test_incomplete_row_renders_interval_not_zero(self):
        _, data_unknown = build_from_birth(
            "2001-06-16", "male", "2026-11-30",
            unknown_hour=True, audit_tier="L0"
        )
        sc_partial = calculate(data_unknown)
        self.assertIsNone(sc_partial["dimensions"]["D1"]["score"])
        svg = render_svg_card(sc_partial, self.narrative)
        h5 = render_h5_report(sc_partial, self.narrative)
        self.assertIn("stroke-dasharray", svg)
        self.assertIn('class="bar-range"', h5)
        self.assertIn("总分资料待补", h5)

    def test_redline_wealth_and_curse_blocked(self):
        bad1 = sample_narrative()
        bad1["verdict"] = "这盘以后身家过亿没问题。"
        with self.assertRaises(ValueError):
            validate_narrative(bad1, self.score_data)

        bad2 = sample_narrative()
        bad2["dimensions"]["D2"]["body"] = "这属于十恶大败，注定孤老。"
        with self.assertRaises(ValueError):
            validate_narrative(bad2, self.score_data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
