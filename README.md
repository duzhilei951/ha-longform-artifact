# HA-Longform-Artifact · 移动端优先长文与构件网页编译器

<div align="center">

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![Version](https://img.shields.io/badge/Version-1.1.0-emerald.svg)]()
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-orange.svg)]()
[![Pure HTML5](https://img.shields.io/badge/Artifact-Single_HTML-purple.svg)]()
[![Mobile First](https://img.shields.io/badge/Mobile-16%2F28px-cyan.svg)]()

<p align="center">
  <b>融合报告式长文骨架（Report）与可探索静态构件（Artifact）</b><br>
  用结构化 JSON 契约 + 确定性 Python 编译器，把长篇分析、研究报告与对比评测，<br>
  一键编译为<b>手机点开即读、首屏给结论、零外部依赖</b>的单文件交互式 HTML 网页。
</p>

[✨ 核心特性](#-核心特性) • [🎯 模式 × 视觉](#-两个轴模式--视觉方向) • [🚀 快速上手](#-快速上手) • [🧱 15 种内容块](#-15-种标准内容块) • [🖼️ 示例演示](#-效果演示-demo) • [English](#english-summary)

</div>

---

## 💡 为什么做这个工具？

普通 AI 生成的长文网页，在手机上打开往往有三个通病：
1. **第一屏没有结论**：上来先写“背景/定义/本文分为五部分”，读半天不知道重点；
2. **字小行密读着累**：正文 14px、一行 50 个字，手机上几段就视觉疲劳；
3. **偏电脑端硬缩小**：桌面多栏直接缩放、表格撑破屏幕、小按钮点不到。

**HA-Longform-Artifact** 不让大模型每次从零手写脆弱的 HTML/CSS，而是把 **内容结构（JSON）** 与 **移动端阅读工程（CSS/JS 模板）** 彻底分离：
- AI 只专注按《五层信息架构》提炼结论、梳理证据与填写 JSON；
- 编译器将内容确定性地编译为**零外链单文件 HTML**，锁死 `16px / 28px` 移动端黄金阅读尺度与响应式断点。

---

## ✨ 核心特性

| 特性 | 说明 | 带来的价值 |
|---|---|---|
| 🔀 **3 模式 × 3 视觉方向** | 信息架构支持 `report` / `artifact` / `hybrid`；视觉方向支持 `muse` / `briefing` / `editorial`，两者正交 | 同一份内容既能是卡片对比页，也能是单列作战简报或衬线长文，不再一个模子套所有稿 |
| 🧭 **自动视觉路由** | `visual: "auto"` 按内容信号选方向：清单多走 `briefing`、来源多走 `editorial`、对比多走 `muse`；平分选更素的 | 默认就选合适的长相，不默认最花的 |
| 📱 **移动端 `16/28px` 基准** | 手机正文 `16px / 28px`（1.75× 行高）、桌面 `17px / 30px`、句末孤字防护 | 在微信、手机浏览器里点开即读，不挤不累 |
| 🎯 **第一屏 Payoff 契约** | 首屏强制展示结论式标题 + 导语 + 深色 Verdict 结论卡 + 3 个统计数字 | 读者 10 秒带走核心判断 |
| 🛡️ **零外链单文件资产** | 零 CDN、零外部字体、零前端构建工具；内联 CSS/JS/SVG | 断网双击秒开，可直接丢进任何静态站点或对象存储 |
| 🔍 **内置 QA 实测门禁** | `build_artifact.py --check` + `qa_check.py`（Chrome Headless DOM 探针） | 自动拦截外链、引用断链、窄屏横向溢出与吸顶遮挡 |
| 🧱 **组件预算** | 卡片网格 ≤2 处、组件家族 ≤4 种，`--check` 超出即警告 | 防止页面退化成“每节都是一排卡片” |
| 🌓 **深浅色切换与记忆** | 自适应 `prefers-color-scheme` + 顶栏手动切换 + `localStorage` 持久化 | 无闪烁加载，白天夜晚均高对比度可读 |

---

## 🎯 两个轴：模式 × 视觉方向

**第一轴 `mode` 管信息架构**：

| 模式 | `mode` 值 | 默认配色 | 导航形态 | 适用场景 |
|---|---|---|---|---|
| **报告模式** | `"report"` | `slate` 冷白面板 | 桌面左侧目录 + 手机右下角胶囊抽屉 | 深度研究、复盘报告、白皮书、长篇论证 |
| **构件模式** | `"artifact"` | `warm` 暖纸衬线 | 吸顶单行横向 Chips 导航 | 产品对比、能力分级、方案库、多维评测 |
| **融合模式**（默认） | `"hybrid"` | `hybrid` 暖灰平衡 | 侧栏/胶囊（支持 `both` 叠加 Chips） | 前半段深度论证 + 后半段分级/筛选/对位/清单 |

**第二轴 `visual` 管页面长相**：

| 视觉方向 | `visual` 值 | 骨架特征 | 适用场景 |
|---|---|---|---|
| **构件风** | `"muse"` | 圆角卡片、阴影、色带徽标、筛选卡、VS 卡 | 对比、排名、方案库 |
| **作战简报** | `"briefing"` | 单列、细分隔线、方形编号、几乎无卡片、清单/表格优先 | 行动指南、SOP、复盘清单、考前速查 |
| **编辑长文** | `"editorial"` | 衬线正文、大留白、引文、弱卡片、无面板底色 | 深度研究、长评、白皮书、叙事 |

- 默认 `visual: "auto"`，按内容信号自动路由；平分时优先选择更素的方向。
- 显式指定示例：`{"mode": "hybrid", "visual": "briefing"}`。
- 组件预算：卡片网格（`cards` / `vs_cards`）≤2 处，组件家族 ≤4 种，超出 `--check` 会警告。

---

## 🖼️ 效果演示 (Demo)

仓库 `demo/` 目录内置了同一份内容、三种视觉方向的编译成品，可直接打开对比：

| 视觉方向 | 输入 JSON | 编译成品 | 说明 |
|---|---|---|---|
| `muse` 构件风 | [`demo/sample-hybrid.json`](./demo/sample-hybrid.json) | [`demo/index.html`](./demo/index.html) | 圆角卡片、色带分级、筛选卡库、VS 对位条 |
| `briefing` 作战简报 | [`demo/sample-briefing.json`](./demo/sample-briefing.json) | [`demo/briefing.html`](./demo/briefing.html) | 单列、细分隔线、方形编号、几乎无卡片 |
| `editorial` 编辑长文 | [`demo/sample-editorial.json`](./demo/sample-editorial.json) | [`demo/editorial.html`](./demo/editorial.html) | 衬线正文、大留白、引文、无面板底 |

三份成品均包含 Hero Verdict、总分对比条、色带分级、可分类筛选卡片库、VS 对位条、纯 CSS 横向条形图、不确定度 KV 与可持久化勾选清单——区别只在骨架与视觉语言。

---

## 🧱 15 种标准内容块

- **叙述与论证块**（自动归入白色阅读面板 `.panel`）：
  `prose`（正文段落）、`note`（info/warn/risk/ok/neutral 提示块）、`table`（自适应横滑表格 + 来源行）、`bars`（纯 CSS 对比条形图）、`findings`（编号发现）、`kv`（键值边界/置信度）、`quote`（引文）、`sources`（编号来源）。
- **结论与交互构件块**：
  `takeaway`（深色结论卡）、`kpis`（2×2 / 1×N 指标卡）、`tier_rows`（分级色带行）、`cards`（支持 `filterable: true` 分类筛选卡片）、`vs_cards`（双边对位力量条）、`steps`（步骤卡）、`checklist`（可勾选并本地持久化状态的清单）。

---

## 🚀 快速上手

### 1. 作为智能体技能安装（Cherry Studio / Claude Code / Cursor / WorkBuddy）

```bash
git clone https://github.com/duzhilei951/ha-longform-artifact.git .agents/skills/ha-longform-artifact
```

然后在对话中直接把长文、笔记或调研数据发给智能体，说明：
> “请使用 `ha-longform-artifact` 技能，把这份内容做成手机友好的单文件网页（融合模式 / 报告模式 / 构件模式；视觉方向用自动或作战简报 / 编辑长文 / 构件风）。”

### 2. 本地 CLI 手动编译与验收

```bash
# 编译 JSON 为单文件 HTML 并运行静态检查
python scripts/build_artifact.py demo/sample-hybrid.json -o dist/output.html --check

# 可选：调用本机 Chrome/Edge Headless 实测 390px/1440px 溢出与锚点遮挡
python scripts/qa_check.py dist/output.html
```

---

<a name="english-summary"></a>
## 🌐 English Summary

**HA-Longform-Artifact** is a mobile-first, zero-dependency single-file HTML compiler and Agent Skill designed for longform reports, deep research, and interactive comparisons.

Instead of letting LLMs improvise fragile inline HTML/CSS from scratch, it enforces a clean **JSON schema + Writing Spec** (`references/schema.json`, `references/writing-spec.md`) and deterministically compiles content into a single offline-ready `.html` file via `scripts/build_artifact.py` — supporting **`report`**, **`artifact`**, and **`hybrid`** information architectures plus **`muse`**, **`briefing`**, and **`editorial`** visual directions, `16px / 28px` mobile typography, dark/light theme persistence, filterable card grids, responsive scrollable tables, component budgets, and headless Chrome DOM verification (`scripts/qa_check.py`).

## 📄 License

[MIT License](./LICENSE) © 2026 duzhilei951
