---
name: ha-longform-artifact
description: |
  【长文构件发布器（TODAY×Muse融合版）】将任意长篇文档、深度分析、对比评测或 Markdown 稿件，转化为移动端优先、首屏给结论、正文 16/28px、零外部依赖、支持深浅色与静态部署的单文件交互式 HTML 网页。
  深度融合 TODAY（报告模式：证据链、指标卡、横滑表格、编号发现、来源与不确定度边界）与 Muse（构件模式：Hero 结论卡、总分对比条、吸顶 Chips、色带分级、可筛选卡片库、VS 对位卡、互动清单）两套范式，内置 `report` / `artifact` / `hybrid` 三种信息架构，以及 `muse` / `briefing` / `editorial` 三种视觉方向。结构与皮肤正交，不再用同一套卡片网格套所有长文。
  当用户说「把这篇长文做成手机上清晰好看的网页」「用长文构件模式输出」「做成 TODAY / Muse 风格的分享网页」「把长文档转成单文件分享页」或要求输出手机友好型长篇分析/评测网页时触发。
  不触发：做 16:9 幻灯片或视频口播网页（用 `html-deck` / `web-video-presentation`）；整理口语录音/会议杂记成录音笔网页（用 `ha-recording-recap`）；做学生刷题/考试页或讲义转换（用 `quiz-app-generator` / `course-study-guide-webpage`）；做 Cherry Studio 桌面端小程序（用 `HA-miniapp-creator`）。
compatibility: Python 3.10+ / Zero external CDN or font dependencies / Optional Chrome or Edge headless for QA
metadata:
  version: "1.1.0"
  display_name: 长文构件发布器（TODAY×Muse融合版）
  display_name_en: Longform Artifact Publisher
---

# 长文构件发布器（TODAY×Muse融合版）

> 一句话：**不要让模型每次手写一套脆弱 HTML；先按“信息五层 + 模式路由”把内容编译成结构化 JSON，再用统一编译器产出移动端 16/28、首屏给结论、零外链的单文件 HTML。**

本技能沉淀自对 TODAY 长文报告管线与 Muse 静态构件的联合逆向成果，专门解决长篇内容在手机上“字小密、首屏没结论、桌面多栏硬缩、表格撑破页面”的顽疾。

---

## 0. 两个轴怎么选：mode 管结构，visual 管长相

**第一轴 `mode`（信息架构）**：

| 模式 | `mode` 值 | 默认配色 | 导航形态 | 适用内容 | 核心特征 |
|---|---|---|---|---|---|
| **报告模式**（TODAY 风） | `"report"` | `slate` 冷白面板 | 桌面左侧栏 + 手机右下胶囊 | 研究分析、复盘、白皮书、深度论证 | 8–12 节、每节一面板、强引用编号、表下来源、不确定度 KV |
| **构件模式**（Muse 风） | `"artifact"` | `warm` 暖纸衬线 | 吸顶 Chips 导航条 | 对比排名、方案库、等级标尺、交互清单 | 3–6 节、Hero+Verdict+Scorebar、色带行、可筛选卡片、VS 卡 |
| **融合模式**（默认推荐） | `"hybrid"` | `hybrid` 暖灰平衡 | 桌面左侧栏 + 手机胶囊（可选 `both` 加 Chips） | **前半段深度论证 + 后半段对比/清单/方案库** | 报告壳（目录/进度/来源/边界）+ 构件节（结论卡/色带/筛选卡/VS/清单） |

**第二轴 `visual`（视觉方向）**：

| 视觉方向 | `visual` 值 | 长什么样 | 适用内容 |
|---|---|---|---|
| **构件风** | `"muse"` | 圆角卡片、阴影、色带徽标、吸顶 Chips、可筛选卡库（原有样式） | 对比、排名、方案库、产品清单 |
| **作战简报** | `"briefing"` | 单列、细分隔线、方形编号、几乎无卡片阴影，清单与表格优先 | 面试作战、行动指南、SOP、复盘清单、考前速查 |
| **编辑长文** | `"editorial"` | 衬线正文、大留白、引文、弱卡片、无面板底色 | 深度研究、长评、白皮书、人物/案例叙事 |

- **`visual: "auto"`（默认）**：按内容信号打分选择——筛选卡/VS 卡/色带多 → `muse`；清单/步骤/普通卡片多 → `briefing`；来源/引文/表格/KV 多 → `editorial`。平分时选更素的方向（briefing > editorial > muse）。
- **显式指定优先**：用户明确要“Muse 风/构件风”时才用 `muse`；行动指南类内容默认就该是 `briefing`，不要套卡片网格。
- **混合铁律**：同一小节（`section`）内只保留一种主导视觉语言——叙述/表格/条形图/发现/来源会自动归入 `.panel`；`tier_rows`、`cards`、`vs_cards`、`steps`、`checklist` 等构件块直接独立成格，避免“卡片套卡片”。
- **组件预算（`--check` 会警告）**：卡片网格（`cards` / `vs_cards`）≤ **2 处**；组件家族（cards / vs_cards / tier_rows / steps / checklist / kpis）≤ **4 种**。超出就说明页面正在变成“卡片沙拉”，改用 prose / table / steps。

---

## 1. 标准执行工作流（4 步闭环）

### 第 1 步：内容诊断，选结构与视觉方向

读取用户的原始素材（主题需求、Markdown 文稿、研究报告或零散资料），判定：
1. **选模式 `mode`**：纯论证/重证据 → `report`；纯对比/图谱/方案库 → `artifact`；既有论证分析又有对象对比/清单 → `hybrid`（默认）。
2. **选视觉 `visual`**：默认 `"auto"`，让编译器按内容信号选；明确是行动指南/面试作战/SOP 时直接写 `"briefing"`；明确要 Muse 卡片风才写 `"muse"`；深度叙事/白皮书可写 `"editorial"`。**不要默认 muse**。
3. **定第一屏 Payoff**：提炼**结论式大标题**（含可验证判断或数字）、**一句话导语（阅读合同）**、**结论卡**与 **3 个核心数字**，以及**口径/边界说明**。
4. **拆节规划**：遵守“一节一观点，手机一屏一主题”。长文拆为 6–12 节，构件拆为 3–6 节。

### 第 2 步：按写作规范构建结构化 JSON

严格阅读并遵守 `references/writing-spec.md` 与 `references/schema.json`：
- **禁止照搬原稿流水账**：必须重写为“结论先行 + 块选择决策树”结构，段落控制在 3–5 行（手机约 60–100 字）。
- **事实 / 推断 / 缺口分栏**：引用处用 `<a class="cite" href="#src-N">N</a>` 对应文末 `sources`；每个 `table` 必须附带 `source` 口径说明；高敏/不确定内容单设 `kv` 边界节。
- **可选交互增强**：多对象库设 `"filterable": true` 的 `cards`（配 `category` 字段）；行动项/验收表用 `checklist`；两方对比用 `vs_cards`。
- **视觉与预算**：顶层写 `"visual"`（默认 `"auto"`）；同一页卡片网格 ≤2 处、组件家族 ≤4 种，避免“每节都是一排卡片”。

将结果保存为临时或归档 JSON（如 `article.json`）。

### 第 3 步：一键编译单文件 HTML 与双重验收

1. **编译**：
   ```bash
   python .agents/skills/HA-longform-artifact/scripts/build_artifact.py article.json -o <输出路径.html> --check
   ```
   - 若用户未指定路径，单文件 HTML 默认落盘至 `智能体台账/网页项目/<YYYY-MM-DD>_<简短主题>.html`（遵守工作区路径规范，不散落根目录）。
2. **实测验收（强烈建议）**：
   ```bash
   python .agents/skills/HA-longform-artifact/scripts/qa_check.py <输出路径.html>
   ```
   自动验证：零外部 CDN/字体请求、锚点闭合、390px 窄屏与 1440px 桌面端无横向溢出（`scrollWidth <= clientWidth`）、计算正文字号 `>= 16px`、跳转锚点不被吸顶栏遮挡；并输出 `signature`（visual / 字体 / 卡片圆角与阴影），便于确认三种视觉方向确实不同。
   - `--check` 同时检查组件预算：卡片网格 >2 处、组件家族 >4 种会给出 warning。

### 第 4 步：交付与可选静态部署

向用户汇报：
1. 所选模式（`report` / `artifact` / `hybrid`）与视觉方向（`muse` / `briefing` / `editorial`）及结构摘要；
2. 静态体检与浏览器实测结果（字号、零溢出、锚点检查）；
3. 生成的单文件 HTML 绝对路径（双击即可离线阅读）；
4. 如用户需要手机端直接点链接分享，提示可直接联动 `cos-deploy` 或 `netlify-deploy` 发布上线。

---

## 2. 边界与异常处理

- **素材太薄 / 缺乏关键数据时**：不要编造数字或来源！用 `note`（`warn`）或 `kv` 明确标出“待补充/未确认”，宁可留白也不瞎编。
- **代码 / 表格太宽时**：所有表格自动包裹在 `.table-box > .table-scroll` 内并自动检测横向滚动，无需手写额外 CSS。
- **外部字体与图标**：严禁引入 Google Fonts、CDN JS/CSS 或外链图片图标，所有样式、脚本和提示图标均内联于单文件中。

---

## 3. 参考资料与目录索引

- 写作与排版规范：`references/writing-spec.md`
- JSON 数据契约：`references/schema.json`
- 编译器源码（3 模式 × 3 视觉方向）：`scripts/build_artifact.py`
- 交付与无头浏览器实测脚本：`scripts/qa_check.py`
- 融合模式完整示例：`assets/sample-hybrid.json`
- 评测用例集：`evals/evals.json`
