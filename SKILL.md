---
name: ha-longform-artifact
description: |
  【长文构件发布器（TODAY×Muse融合版）】将任意长篇文档、深度分析、对比评测或 Markdown 稿件，转化为移动端优先、首屏给结论、正文 16/28px、零外部依赖、支持深浅色与静态部署的单文件交互式 HTML 网页。
  深度融合 TODAY（报告模式：证据链、指标卡、横滑表格、编号发现、来源与不确定度边界）与 Muse（构件模式：Hero 结论卡、总分对比条、吸顶 Chips、色带分级、可筛选卡片库、VS 对位卡、互动清单）两套范式，内置 `report` / `artifact` / `hybrid` 三种模式。
  当用户说「把这篇长文做成手机上清晰好看的网页」「用长文构件模式输出」「做成 TODAY / Muse 风格的分享网页」「把长文档转成单文件分享页」或要求输出手机友好型长篇分析/评测网页时触发。
  不触发：做 16:9 幻灯片或视频口播网页（用 `html-deck` / `web-video-presentation`）；整理口语录音/会议杂记成录音笔网页（用 `ha-recording-recap`）；做学生刷题/考试页（用 `quiz-app-generator`）。
compatibility: Python 3.10+ / Zero external CDN or font dependencies / Optional Chrome or Edge headless for QA
metadata:
  version: "1.0.0"
  display_name: 长文构件发布器（TODAY×Muse融合版）
  display_name_en: Longform Artifact Publisher
---

# 长文构件发布器（TODAY × Muse 融合版）

> 一句话：**不要让模型每次手写一套脆弱 HTML；先按“信息五层 + 模式路由”把内容编译成结构化 JSON，再用统一编译器产出移动端 16/28、首屏给结论、零外链的单文件 HTML。**

本技能旨在解决长篇研究、分析文档与对比评测在手机端阅读时“字小密、首屏没结论、桌面多栏硬缩、表格撑破页面”的痛点。

---

## 0. 三种模式怎么选（先选模式，再写内容）

| 模式 | `mode` 值 | 视觉默认 | 导航形态 | 适用内容 | 核心特征 |
|---|---|---|---|---|---|
| **报告模式**（TODAY 风） | `"report"` | `slate` 冷白面板 | 桌面左侧栏 + 手机右下胶囊 | 研究分析、复盘、白皮书、深度论证 | 8–12 节、每节一面板、强引用编号、表下来源、不确定度 KV |
| **构件模式**（Muse 风） | `"artifact"` | `warm` 暖纸衬线 | 吸顶 Chips 导航条 | 对比排名、方案库、等级标尺、交互清单 | 3–6 节、Hero+Verdict+Scorebar、色带行、可筛选卡片、VS 卡 |
| **融合模式**（默认推荐） | `"hybrid"` | `hybrid` 暖灰平衡 | 桌面左侧栏 + 手机胶囊（可选 `both` 加 Chips） | **前半段深度论证 + 后半段对比/清单/方案库** | 报告壳（目录/进度/来源/边界）+ 构件节（结论卡/色带/筛选卡/VS/清单） |

> **混合铁律**：同一小节（`section`）内只保留一种主导视觉语言——叙述/表格/条形图/发现/来源会自动归入 `.panel`；`tier_rows`、`cards`、`vs_cards`、`steps`、`checklist` 等构件块直接独立成格，避免“卡片套卡片”。

---

## 1. 标准执行工作流（4 步闭环）

### 第 1 步：内容诊断与模式判定

读取用户的原始素材（主题需求、Markdown 文稿、研究报告或零散资料），判定：
1. **选模式**：纯论证/重证据 → `report`；纯对比/图谱/方案库 → `artifact`；既有论证分析又有对象对比/清单 → `hybrid`（默认）。
2. **定第一屏 Payoff**：提炼**结论式大标题**（含可验证判断或数字）、**一句话导语（阅读合同）**、**深色 Verdict 结论卡**与 **3 个核心数字**，以及**口径/边界说明**。
3. **拆节规划**：遵守“一节一观点，手机一屏一主题”。长文拆为 6–12 节，构件拆为 3–6 节。

### 第 2 步：按写作规范构建结构化 JSON

严格阅读并遵守 `references/writing-spec.md` 与 `references/schema.json`：
- **禁止照搬原稿流水账**：必须重写为“结论先行 + 块选择决策树”结构，段落控制在 3–5 行（手机约 60–100 字）。
- **事实 / 推断 / 缺口分栏**：引用处用 `<a class="cite" href="#src-N">N</a>` 对应文末 `sources`；每个 `table` 必须附带 `source` 口径说明；不确定内容单设 `kv` 边界节。
- **可选交互增强**：多对象库设 `"filterable": true` 的 `cards`（配 `category` 字段）；行动项/验收表用 `checklist`；两方对比用 `vs_cards`。

### 第 3 步：一键编译单文件 HTML 与双重验收

1. **编译**：
   ```bash
   python scripts/build_artifact.py article.json -o dist/article.html --check
   ```
   若用户指定了输出路径，则写入用户指定目录；否则默认输出至 `dist/<文件名>.html`。
2. **实测验收（可选，需本机 Chrome/Edge）**：
   ```bash
   python scripts/qa_check.py dist/article.html
   ```
   自动验证：零外部 CDN/字体请求、锚点闭合、窄屏与桌面端无横向溢出、计算正文字号 `>= 16px`、跳转锚点不被吸顶栏遮挡。

### 第 4 步：交付与静态部署

向用户汇报所选模式、静态检查结果与生成的单文件 HTML 路径（离线双击即可打开，亦可直接部署至任何静态托管站点）。

---

## 2. 参考资料索引

- 写作与排版规范：`references/writing-spec.md`
- JSON 数据契约：`references/schema.json`
- 三模编译器源码：`scripts/build_artifact.py`
- 交付与无头浏览器实测脚本：`scripts/qa_check.py`
- 融合模式完整示例：`demo/sample-hybrid.json` → `demo/index.html`
