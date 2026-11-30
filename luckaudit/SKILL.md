---
name: luckaudit
description: 按六维24项固定规则探索八字与紫微命盘，生成可追溯评分及HTML/SVG报告。用于用户明确要求好命审计、命盘文化解读，或提供生辰、命盘截图要求按本体系核对时。离线计算，公开报告默认去除结构化身份信息；不是科学人格测评或人生预测工具。
---

# 好命审计 · Luck Audit 2.3.0

Skill ID 保持 `luckaudit`。保留六维24项与等权规则，不增加指标、不由模型猜分。所有示例人物均为虚构。

本工具用于传统文化探索；分数不是人格、幸福或成功概率测量，不用于医疗、投资、法律、婚恋等重大决策。不要把可复现计算描述成科学预测准确性。

## 收集输入与环境

用户未提供信息时，一次询问公历/农历年月日、时间或传统时辰、性别、可选城市；只收集完成任务必要的资料。说明在聊天中提交的信息适用聊天服务的数据政策。仅脚本运行离线。

虚构格式示例：`公历 2001-06-16 23:40 男 北京`。时辰未知可用 `--unknown-hour`；时段模糊可用 `--probe-shichens "未,申"`。不把定盘问题当作证明真实出生时间的方法。

输入按北京时间 UTC+8 解释，主要支持中国大陆。经度校正只是当地平太阳时近似，未含均时差或历史夏令时；境外当地时间不直接支持。

在本 Skill 目录运行 `scripts/ensure_env.ps1`（Windows）或 `bash scripts/ensure_env.sh`（macOS/Linux），取得解释器 `<PY>`。或者使用已有 Python 3.9+ 安装 `requirements.txt`。`scripts/check_env.py` 要求 `lunar-python==1.4.8`，不默许版本漂移。

## 计算与核验

```bash
<PY> scripts/score.py --birth "2001-06-16 23:40" --gender male --city 北京 --as-of 2026-11-30 --audit-tier L1 --emit-evidence evidence.json --output score-result.json
```

实际使用时传入用户授权的输入及审计日期。文件写到本地 `private/` 或 `output/`，不要进入版本库；先创建输出目录。`subject_id` 默认随机匿名 ID。详情排盘使用 `scripts/paipan.py`。

| 等级 | 条件 |
|---|---|
| L0 | 时辰不足、探针或明确半盘 |
| L1 | 24项已知、无冲突且逐项具备匹配的本地推导记录 |
| L2 | 24项全部可核验，并逐项具备独立外部证据和复核记录 |
| REVIEW | 所请求等级的证据缺失或存在冲突 |
| UNVERIFIED | 尚未建立审计等级 |

有截图不等于完成终审。先读 [evidence-contract.md](references/evidence-contract.md)，逐项对照外部来源，记录复核人、日期、证据摘要、原始字段定位和正负条件；所有未解决冲突置 `data_conflict: true`。再运行：

```bash
<PY> scripts/score.py --input evidence.json --audit-tier L2 --output score-result.json
```

按输出中的 `audit_seal` 报告真实等级。`--audit-tier L2`、`--verify-auto` 都不能替代外部证据。不得虚构复核人、来源或截图摘要。签章是输入记录的完整性检查，不是身份认证或数字签名。

评分规则见 [scoring-rules.md](references/scoring-rules.md)。所有分数、区间、反差和利弊同源标记均取自 `score.py`，不心算修改。未知项保留区间。

庙旺表固定采用 iztro 2.6.2 十四主星数据，详见[排盘口径与数据变更](references/chart-conventions.md)。输入纠错或数据版本升级需要重新排盘，不能只给旧底稿补上新版本号。旧底稿没有表版本时标注 `legacy-unspecified`。

## 渲染与交付

按 [h5-report.md](references/h5-report.md) 编写 `narrative.json`。维度说明可参考 [framework.md](references/framework.md)，语气与危机处理见 [tone-and-safety.md](references/tone-and-safety.md)。描述规则中的符号，不宣称它证明用户的真实能力或命运。

```bash
<PY> scripts/render.py --score score-result.json --narrative narrative.json --svg-out report.svg --html-out report.html
```

默认公开版移除身份标题、结构化元数据、输入摘要与原始证据理由，底稿抽屉只展示判定结果。`--strip-private` 是兼容别名。只有用户确实需要私人版本时传 `--private`；该文件源码可能包含生辰，视觉隐藏按钮不构成脱敏。

任意自由文本可能留下身份线索，分享前检查全文和文件名。不得把原始 JSON 或真实截图当作公开示例。仓库自带 `scripts/demo.py` 与 `examples/` 是虚构的完整运行示例。

对话交付简明说明实际签章、六维图、最有依据的差异以及1—3条可由现实检验的小行动，附报告文件。不要把报告全文复读一遍。

## 安全与边界

- 不预测具体财富数字，不断疾病、灾祸、寿数或婚姻成败，不用凶煞标签恐吓。
- 未成年人避免人格定性与成人议题，以照护支持为主。
- 心理危机信号优先：立即停止排盘与命理解读，回应现实痛苦，支持联系可信任的人或当地专业帮助；具体渠道应按所在地核实。
- 正则扫描只是有限的文案辅助检查，不能保证安全，也不能检测所有危机信号。
- 现实反馈与解读不符时撤回不适用的叙述，不反向改规则凑结论。
- 已完成有限样本的独立实现对照，仍保留立春当日“按日期/按时刻换年”的差异。不要承诺已全面校准；实际报告的交叉核验分歧必须保留到解决为止。

配套资源：[SVG规范](references/card-template.md)、[事实抽取](scripts/derive.py)、[条件推导](scripts/checks.py)、[测试入口](tests/run_tests.py)。
