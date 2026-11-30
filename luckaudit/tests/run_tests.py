# -*- coding: utf-8 -*-
"""run_tests.py — 一次性跑完全部回归测试（v2.3）。

用法：<python> tests/run_tests.py
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, HERE)

if __name__ == "__main__":
    loader = unittest.TestLoader()
    suite = loader.discover(HERE, pattern="test_*.py")
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    print()
    print("=" * 60)
    print("总计：%d 通过, %d 失败, %d 错误"
          % (result.testsRun - len(result.failures) - len(result.errors),
             len(result.failures), len(result.errors)))
    print("=" * 60)
    sys.exit(0 if result.wasSuccessful() else 1)
