# 好命审计 · Luck Audit

**六个维度，24 项固定观察点，每一分都有底稿。**

[English](README.md) · [隐私说明](PRIVACY.md) · [MIT 许可证](LICENSE)

[![自动测试](https://github.com/jiangsiran/Luck-Audit/actions/workflows/tests.yml/badge.svg)](https://github.com/jiangsiran/Luck-Audit/actions/workflows/tests.yml)

好命审计是一套离线 Agent Skill：用八字与紫微的传统符号做文化探索，由 Python 计算分数，再由 Agent 组织白话说明。未知项展示区间，双源核验记录不齐时不能签发终审。

![虚构人物公开演示卡](examples/example-card.svg)

**这是实验性的传统文化工具，不是经过科学验证的人格量表或命运预测方法。** 分数不代表人的价值、幸福程度或现实成功概率，不用于医疗、投资、法律、婚恋等重大决策。“审计”仅指检查本项目的规则与记录，不是专业鉴证服务。

## 三步得到第一份报告

下载并解压仓库，或运行 `git clone https://github.com/jiangsiran/Luck-Audit.git luck-audit`，在 `luck-audit` 目录打开终端。需要 Python 3.9+。首次安装会下载固定版本依赖，之后排盘与渲染离线运行，无需 API Key。

Windows PowerShell：

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -X utf8 -m pip install -r luckaudit/requirements.txt
.\.venv\Scripts\python.exe luckaudit/scripts/demo.py
```

macOS / Linux：

```bash
python3 -m venv .venv
.venv/bin/python -X utf8 -m pip install -r luckaudit/requirements.txt
.venv/bin/python luckaudit/scripts/demo.py
```

双击 `output/demo/example-report.html`。同目录还会生成 SVG 卡片和私人评分 JSON。示例人物与生日全部虚构，不需要输入你的个人资料。也可直接下载并打开仓库中的[演示 HTML](examples/example-report.html)。

Windows 如果找不到 `py`，请使用已安装 Python 的完整路径。可选自检脚本 `luckaudit/scripts/ensure_env.ps1`、`ensure_env.sh` 会检查依赖版本并返回可用解释器路径。

请保留安装命令中的 `-X utf8`：旧版 pip 在含中文的 Windows 路径中可能发生编码错误。当前版本已在 Windows 的 Python 3.9.25 与 3.12.14 下分别通过 **82 项测试**。

## 这套工具做什么

保留排盘 → 事实抽取 → 条件推导 → 确定性评分 → 渲染的分层结构。每维八字两项、紫微两项，共 24 项；单维 `3 + 0.5 × 四项之和`，六维等权平均，使用精确分数运算。文案不参与打分。

| 等级 | 实际签发条件 |
|---|---|
| L0 半盘 | 缺时辰、时辰探针，或明确限定为半盘 |
| L1 初审 | 24 项全部已知、无冲突，且有匹配的本地推导记录 |
| L2 终审 | 24 项全部已知，每项均有一致的本地及独立外部核验记录 |
| REVIEW 待复核 | 所请求等级存在缺项、冲突或证据不足 |
| UNVERIFIED 底稿待核 | 尚未建立可签发的审计等级 |

单传 `--audit-tier L2` 不会升级证据。外部记录需要来源 ID、逐项结论、复核人、日期及证据文件摘要；脚本检查记录完整性，无法认证截图或复核人的真实性。[完整证据格式](luckaudit/references/evidence-contract.md)。

## 作为 Skill 使用

把 `luckaudit/` 文件夹复制到你的 Agent 所规定的技能目录，支持命名调用时使用 `$luckaudit`。仓库名是 `luck-audit`，Skill ID 保持 `luckaudit`。Agent 依据 [SKILL.md](luckaudit/SKILL.md) 收集输入、运行脚本并生成解读。独立演示不依赖大模型。

若在云端对话中提交出生信息，信息可能进入相应服务。离线脚本不联网，不等于承载它的聊天工具不联网。

## 分享与适用范围

HTML/SVG 默认生成公开版，去掉身份元数据、原始证据理由和输入摘要。生成私人报告必须显式传 `--private`；其中的隐藏按钮只改变显示，不删除源码中的生辰。评分、证据和排盘 JSON 都属于私人底稿。

公开版仍保留分数和用户写入的叙述；分享前请检查正文中的身份线索。`.gitignore` 默认排除生成文件，仅对白名单中的虚构演示放行。

当前主要支持中国大陆出生输入，按北京时间 UTC+8 解释。经度校正仅近似当地平太阳时，未计入均时差和历史夏令时，不支持直接输入境外当地民用时间。

十四主星庙旺表固定采用 MIT 开源的 iztro 2.6.2 数据。128 个虚构对照样本中，127 个已核对的核心字段一致；另 1 个立春当天样本存在“按日期换年”和“按交节时刻换年”的口径差别。本项目采用后者，并保留差异记录。这是有限的实现对照，不代表预测准确性。详见[排盘口径与评分变化](luckaudit/references/chart-conventions.md)和[验证记录](VALIDATION.md)。

## 开发与反馈

使用虚拟环境中的 Python 运行：

```bash
python luckaudit/scripts/check_env.py
python luckaudit/tests/run_tests.py
python -m compileall -q luckaudit/scripts luckaudit/tests
```

Windows、macOS、Linux 的 Python 3.9 与 3.12 组合均已有 GitHub Actions 实跑通过记录，包括每次82项测试及演示生成。Linux CI 固定为 Ubuntu 22.04，以兼容 Python 3.9。具体任务链接和首次环境修复见[验证记录](VALIDATION.md)，徽章显示当前运行状态。

[贡献指南](CONTRIBUTING.md) · [版本记录](CHANGELOG.md) · [资料来源与依赖许可](THIRD_PARTY_NOTICES.md)

如果这个项目对你理解可复现的 Agent 工作流有帮助，欢迎点一个 Star。也欢迎提交虚构边界样本、明确的口径差异和首次安装体验反馈。
