#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HA-longform-artifact · 单文件长文/构件编译器
把一份结构化 JSON 内容稿编译为移动端优先、零外部依赖的单文件 HTML。
支持三种模式：report（TODAY 报告风）、artifact（Muse 构件风）、hybrid（融合模式）。

用法：
    python build_artifact.py input.json
    python build_artifact.py input.json -o out/article.html --check
"""

import argparse
import hashlib
import html
import json
import re
import sys
from datetime import date
from pathlib import Path
from string import Template
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
SKILL_ROOT = HERE.parent
DEFAULT_CSS = SKILL_ROOT / "templates" / "base.css"
DEFAULT_JS = SKILL_ROOT / "templates" / "base.js"

PAGE = Template("""<!DOCTYPE html>
<html lang="$lang" data-doc-id="$doc_id" data-mode="$mode" data-preset="$preset" data-visual="$visual">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="color-scheme" content="light dark">
<script>(function(){try{var k=localStorage.getItem("longform.theme.v1");if(k==="dark"||k==="light"){document.documentElement.setAttribute("data-theme",k)}else if(window.matchMedia&&window.matchMedia("(prefers-color-scheme:dark)").matches){document.documentElement.setAttribute("data-theme","dark")}}catch(e){}})();</script>
<meta name="description" content="$description">
<title>$title</title>
<style>
$css
</style>
</head>
<body>
<header class="reader-header">
  <div class="bar">
    <a class="brand" href="#">$site<span class="brand-dot" aria-hidden="true"></span></a>
    <span class="grow"></span>
    <span class="progress" aria-live="polite"></span>
    <button class="theme-btn" type="button" aria-label="切换深色模式"></button>
  </div>
</header>
<main class="frame">
  <div class="body-grid$grid_class">
$sidebar
    <div class="main">
      <header class="cover">
        $kicker_html
        <h1>$headline</h1>
        $deck_html
        <p class="meta"><span>$date</span><span>$reading</span>$extra_meta</p>
      </header>
$verdict_html
$chips_toc
$sections
    </div>
  </div>
</main>
<footer class="foot">
  <span>$footer_left</span>
  <span>$footer_right</span>
</footer>
$fab_html
<script>
$js
</script>
</body>
</html>
""")

NOTE_ICONS = {
    "info": '<svg class="note-icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="8" cy="8" r="6.25"/><path d="M8 7.3v3.6M8 5v.1"/></svg>',
    "warn": '<svg class="note-icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7.1 2.7a1 1 0 0 1 1.8 0l5.1 9a1 1 0 0 1-.9 1.5H2.9a1 1 0 0 1-.9-1.5z"/><path d="M8 6.3v3M8 11.1v.1"/></svg>',
    "risk": '<svg class="note-icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="8" cy="8" r="6.25"/><path d="M8 4.9v3.7M8 10.9v.1"/></svg>',
    "ok": '<svg class="note-icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="8" cy="8" r="6.25"/><path d="m5.2 8.2 1.9 1.9 3.7-4"/></svg>',
    "neutral": '<svg class="note-icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="8" cy="8" r="6.25"/><path d="M5.5 8h5"/></svg>',
}

PANEL_BLOCKS = {"prose", "note", "table", "bars", "findings", "kv", "quote", "sources"}

VISUALS = ("muse", "briefing", "editorial")
VISUAL_LABELS = {"muse": "构件风", "briefing": "作战简报", "editorial": "编辑长文"}
# 平手时的优先级：越素越靠前（briefing > editorial > muse）
VISUAL_TIEBREAK = {"briefing": 2, "editorial": 1, "muse": 0}
CARD_GRID_TYPES = {"cards", "vs_cards"}
FAMILY_TYPES = {"cards", "vs_cards", "tier_rows", "steps", "checklist", "kpis"}


def esc(value):
    return html.escape(str(value if value is not None else ""), quote=True)


def orphan_guard(markup):
    """把每个 <p> 末尾的两个汉字（含句末标点）包进 .nb，避免句末孤字。"""
    def fix(m):
        inner = m.group(1)
        tail = re.search(r"([㐀-鿿]{2})([。！？；：、，,.!?;:]*)$", inner)
        if not tail:
            return m.group(0)
        fixed = inner[:tail.start()] + '<span class="nb">' + tail.group(1) + tail.group(2) + "</span>"
        return "<p>" + fixed + "</p>"
    return re.sub(r"<p>(.*?)</p>", fix, str(markup), flags=re.S)


def slugify(text, fallback):
    s = re.sub(r"[^\w\u4e00-\u9fff-]+", "-", str(text)).strip("-").lower()
    return s[:40] or fallback


def strip_tags(text):
    text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", str(text), flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    return html.unescape(re.sub(r"\s+", " ", text)).strip()


def all_text(value):
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return " ".join(all_text(v) for v in value.values())
    if isinstance(value, list):
        return " ".join(all_text(v) for v in value)
    return ""


def reading_minutes(data):
    text = strip_tags(all_text([data.get("verdict"), data.get("sections", [])]))
    cjk = len(re.findall(r"[㐀-鿿぀-ヿ가-힯]", text))
    latin = len(re.findall(r"[A-Za-z0-9]+", re.sub(r"[㐀-鿿぀-ヿ가-힯]", " ", text)))
    return max(1, round(cjk / 400 + latin / 200))


def color_value(name):
    name = str(name or "c1")
    if name.startswith("c") and name[1:].isdigit():
        return "var(--%s)" % name
    return esc(name)


def format_inline_text(raw):
    """将纯文本段落中的 **加粗** 和 `代码` 转为安全 HTML。"""
    s = esc(raw)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return s


def render_prose_html(block):
    if block.get("html"):
        return orphan_guard(block["html"])
    paras = block.get("paragraphs")
    if isinstance(paras, list):
        return orphan_guard("".join("<p>%s</p>" % format_inline_text(p) for p in paras if str(p).strip()))
    if block.get("text"):
        parts = [p.strip() for p in str(block["text"]).split("\n\n") if p.strip()]
        return orphan_guard("".join("<p>%s</p>" % format_inline_text(p) for p in parts))
    return ""


def render_kpis(block):
    items = block.get("items", [])
    n = max(1, min(4, len(items)))
    cards = []
    for item in items:
        note = '<div class="kpi-note">%s</div>' % esc(item["note"]) if item.get("note") else ""
        cards.append(
            '<div class="kpi"><div class="kpi-label">%s</div>'
            '<div class="kpi-value">%s</div>%s</div>'
            % (esc(item.get("label")), esc(item.get("value")), note)
        )
    return '<div class="kpis" style="--n:%d">\n%s\n</div>' % (n, "\n".join(cards))


def render_source_note(raw):
    text = str(raw).strip()
    if not text:
        return ""
    if not text.startswith("来源"):
        text = "来源：" + text
    return '\n<p class="src-note">%s</p>' % text


def render_table(block):
    head = block.get("head", [])
    rows = block.get("rows", [])
    num_cols = set(block.get("num", []))
    caption = "<caption>%s</caption>" % esc(block["caption"]) if block.get("caption") else ""
    thead = "<tr>%s</tr>" % "".join("<th>%s</th>" % esc(h) for h in head)
    body_rows = []
    for row in rows:
        cells = []
        for i, cell in enumerate(row):
            cls = ' class="num"' if i in num_cols else ""
            cells.append("<td%s>%s</td>" % (cls, esc(cell)))
        body_rows.append("<tr>%s</tr>" % "".join(cells))
    table = (
        '<div class="table-box"><div class="table-scroll"><table>%s<thead>%s</thead><tbody>%s</tbody></table></div>'
        '<div class="table-hint">左右滑动查看</div></div>'
        % (caption, thead, "\n".join(body_rows))
    )
    if block.get("source"):
        table += render_source_note(block["source"])
    return table


def render_bars(block):
    rows = block.get("rows", [])
    values = [float(v.get("value", 0)) for r in rows for v in r.get("values", [])]
    top = float(block.get("max") or max(values or [1]) or 1)
    body = []
    for row in rows:
        tracks = []
        for v in row.get("values", []):
            val = float(v.get("value", 0))
            pct = max(0.0, min(100.0, val / top * 100.0))
            tracks.append(
                '<span class="bar-track" title="%s：%s"><i style="width:%.3f%%;background:%s"></i></span>'
                % (esc(v.get("name", "")), esc(v.get("value", 0)), pct, color_value(v.get("color")))
            )
        value_text = row.get("value_text")
        if value_text is None:
            value_text = " · ".join(str(v.get("value", 0)) for v in row.get("values", []))
        body.append(
            '<div class="bar-row"><span class="bar-label">%s</span>'
            '<span class="bar-tracks">%s</span>'
            '<span class="bar-value">%s</span></div>'
            % (esc(row.get("label")), "".join(tracks), esc(value_text))
        )
    out = ['<figure class="chart">']
    if block.get("caption"):
        out.append('<p class="bars-caption">%s</p>' % esc(block["caption"]))
    out.append('<div class="bars">%s</div>' % "\n".join(body))
    if block.get("legend"):
        items = "".join(
            '<li><i style="background:%s"></i>%s</li>' % (color_value(x.get("color")), esc(x.get("name")))
            for x in block["legend"]
        )
        out.append('<ul class="legend">%s</ul>' % items)
    if block.get("source"):
        out.append(render_source_note(block["source"]).lstrip("\n"))
    out.append("</figure>")
    return "\n".join(out)


def render_findings(block):
    items = []
    for i, item in enumerate(block.get("items", []), 1):
        items.append(
            '<li><span class="find-n">%02d</span><div class="find-body">%s</div></li>' % (i, orphan_guard(item))
        )
    return '<ol class="findings">\n%s\n</ol>' % "\n".join(items)


def render_kv(block):
    items = "".join(
        "<dt>%s</dt><dd>%s</dd>" % (esc(x.get("k")), esc(x.get("v", "")) if not x.get("html") else x["html"])
        for x in block.get("items", [])
    )
    return '<dl class="kv">%s</dl>' % items


def render_sources(block):
    items = []
    for i, item in enumerate(block.get("items", []), 1):
        url = item.get("url", "")
        host = item.get("host") or (urlparse(url).netloc if url else "")
        date_txt = "（%s）" % esc(item["date"]) if item.get("date") else ""
        title = esc(item.get("title", url or ("来源 %d" % i)))
        link = '<a href="%s" target="_blank" rel="noopener noreferrer">%s</a>' % (esc(url), title) if url else title
        host_html = '<span class="src-host">%s</span>' % esc(host) if host else ""
        items.append(
            '<li id="src-%d"><span class="src-n">%d</span><div class="src-body">%s%s%s</div></li>'
            % (i, i, link, date_txt, host_html)
        )
    return '<ol class="sources">\n%s\n</ol>' % "\n".join(items)


def render_tier_rows(block):
    out = ['<div class="tier-rows">']
    for r in block.get("rows", []):
        tone = esc(r.get("tone", "b"))
        badge = esc(r.get("badge", ""))
        sub = '<span>%s</span>' % esc(r["badge_sub"]) if r.get("badge_sub") else ""
        bench = '<div class="tier-bench">%s</div>' % esc(r["bench"]) if r.get("bench") else ""
        chips = ""
        if r.get("chips"):
            chip_els = []
            for ch in r["chips"]:
                if isinstance(ch, str):
                    chip_els.append('<span class="chip">%s</span>' % esc(ch))
                else:
                    ctone = (" " + esc(ch["tone"])) if ch.get("tone") else ""
                    chip_els.append('<span class="chip%s">%s</span>' % (ctone, esc(ch.get("text"))))
            chips = '<div class="tier-chips">%s</div>' % "".join(chip_els)
        out.append(
            '<div class="tier-row">'
            '<div class="tier-badge tone-%s"><b>%s</b>%s</div>'
            '<div class="tier-body"><h3>%s</h3><p>%s</p>%s%s</div>'
            '</div>'
            % (tone, badge, sub, esc(r.get("title")), esc(r.get("desc", "")), bench, chips)
        )
    out.append("</div>")
    return "\n".join(out)


def render_cards(block):
    items = block.get("items", [])
    filterable = bool(block.get("filterable"))
    categories = []
    for item in items:
        cat = item.get("category") or item.get("tag")
        if cat and cat not in categories:
            categories.append(cat)

    filter_html = ""
    if filterable and len(categories) >= 2:
        btns = ['<button class="filter-btn on" type="button" data-filter="__all__" aria-pressed="true">全部</button>']
        for cat in categories:
            btns.append('<button class="filter-btn" type="button" data-filter="%s" aria-pressed="false">%s</button>' % (esc(cat), esc(cat)))
        btns.append('<span class="filter-count" aria-live="polite"></span>')
        filter_html = '<div class="cards-filter">%s</div>' % "".join(btns)

    cards_html = []
    for item in items:
        cat = item.get("category") or item.get("tag") or "默认"
        tone = (" tone-" + esc(item["tone"])) if item.get("tone") else ""
        tag = '<span class="card-tag">%s</span>' % esc(item["tag"]) if item.get("tag") else ""
        meta = '<span class="card-meta">%s</span>' % esc(item["meta"]) if item.get("meta") else ""
        top = '<div class="card-top">%s%s</div>' % (tag, meta) if (tag or meta) else ""
        risk = '<p class="card-risk">%s</p>' % esc(item["risk"]) if item.get("risk") else ""
        cards_html.append(
            '<article class="card%s" data-cat="%s">%s<h3>%s</h3><p class="card-body">%s</p>%s</article>'
            % (tone, esc(cat), top, esc(item.get("title")), esc(item.get("body", "")), risk)
        )

    return '<div data-card-group>%s<div class="cards-grid">%s</div></div>' % (filter_html, "\n".join(cards_html))


def render_vs_cards(block):
    out = ['<div class="vs-grid">']
    for item in block.get("items", []):
        pct = max(0, min(100, int(item.get("bar_pct", 50))))
        wtone = esc(item.get("winner_tone", "hero"))
        winner = '<span class="chip %s">%s</span>' % (wtone, esc(item["winner"])) if item.get("winner") else ""
        out.append(
            '<article class="vs-card">'
            '<div class="vs-head">'
            '<div class="vs-side left"><b>%s</b><span>%s</span></div>'
            '<div class="vs-sep">VS</div>'
            '<div class="vs-side right"><b>%s</b><span>%s</span></div>'
            '</div>'
            '<div class="vs-meter" aria-hidden="true"><i style="width:%d%%"></i></div>'
            '<div class="vs-foot">%s</div>'
            '<p class="vs-summary">%s</p>'
            '</article>'
            % (
                esc(item.get("left_name")), esc(item.get("left_tag", "")),
                esc(item.get("right_name")), esc(item.get("right_tag", "")),
                pct, winner, esc(item.get("summary", ""))
            )
        )
    out.append("</div>")
    return "\n".join(out)


def render_steps(block):
    out = ['<div class="steps-grid">']
    for i, item in enumerate(block.get("items", []), 1):
        badge = item.get("badge") or ("步骤 %02d" % i)
        out.append(
            '<article class="step-card"><span class="step-no">%s</span><h3>%s</h3><p>%s</p></article>'
            % (esc(badge), esc(item.get("title")), esc(item.get("body", "")))
        )
    out.append("</div>")
    return "\n".join(out)


def render_checklist(block):
    cid = block.get("id")
    persist = (' data-persist="%s"' % esc(cid)) if cid else ""
    items = block.get("items", [])
    rows = "".join('<label><input type="checkbox"><span>%s</span></label>' % esc(x) for x in items)
    return '<div class="checklist" data-checklist%s><p class="check-summary">已完成 0 / %d</p>%s</div>' % (
        persist, len(items), rows
    )


def render_block(block):
    t = block.get("type")
    if t == "takeaway":
        return '<aside class="takeaway"><div class="prose">%s</div></aside>' % render_prose_html(block)
    if t == "prose":
        return '<div class="prose">%s</div>' % render_prose_html(block)
    if t == "note":
        tone = block.get("tone", "info")
        icon = NOTE_ICONS.get(tone, NOTE_ICONS["info"])
        return '<aside class="note %s">%s<div class="prose">%s</div></aside>' % (
            esc(tone), icon, render_prose_html(block)
        )
    if t == "kpis":
        return render_kpis(block)
    if t == "table":
        return render_table(block)
    if t == "bars":
        return render_bars(block)
    if t == "findings":
        return render_findings(block)
    if t == "kv":
        return render_kv(block)
    if t == "sources":
        return render_sources(block)
    if t == "quote":
        cite = "<figcaption>%s</figcaption>" % esc(block["cite"]) if block.get("cite") else ""
        return '<figure class="quote"><div class="prose">%s</div>%s</figure>' % (render_prose_html(block), cite)
    if t == "tier_rows":
        return render_tier_rows(block)
    if t == "cards":
        return render_cards(block)
    if t == "vs_cards":
        return render_vs_cards(block)
    if t == "steps":
        return render_steps(block)
    if t == "checklist":
        return render_checklist(block)
    raise ValueError("未知 block 类型: %r" % t)


def render_section(section, index, mode):
    sec_id = section.get("id") or slugify(section.get("title", ""), "section-%d" % index)
    title = str(section.get("title", ""))
    show_no = mode in ("artifact", "hybrid") and section.get("no") != "" and not re.match(r"^\d{2}\s", title)
    no_val = section.get("no") if section.get("no") is not None else ("%02d" % index)
    no_html = '<span class="sec-no">%s</span>' % esc(no_val) if show_no else ""
    sub_html = '<p class="sec-sub">%s</p>' % esc(section["subtitle"]) if section.get("subtitle") else ""

    out = [
        '<section class="section" id="%s">' % esc(sec_id),
        '<div class="sec-head">%s<h2>%s</h2></div>' % (no_html, esc(title)),
    ]
    if sub_html:
        out.append(sub_html)

    direct = []
    panel = []

    def flush():
        if panel:
            direct.append('<div class="panel">\n%s\n</div>' % "\n".join(panel))
            panel.clear()

    for block in section.get("blocks", []):
        if block.get("type") in PANEL_BLOCKS:
            panel.append(render_block(block))
        else:
            flush()
            direct.append(render_block(block))
    flush()

    out.append('<div class="section-stack">\n%s\n</div>' % "\n".join(direct))
    out.append("</section>")
    return "\n".join(out)


def render_verdict(verdict):
    if not verdict:
        return ""
    parts = []
    v_title = verdict.get("title") or verdict.get("one_line") or ""
    v_summary = verdict.get("summary") or ""
    stats = verdict.get("stats", [])
    if v_title or v_summary or stats:
        inner = []
        if v_title:
            inner.append('<p class="verdict-title">%s</p>' % esc(v_title))
        if v_summary:
            inner.append('<p class="verdict-summary">%s</p>' % esc(v_summary))
        if stats:
            grid = "".join(
                '<div class="verdict-stat"><b>%s</b><span>%s</span></div>'
                % (esc(st.get("value")), esc((st.get("label", "") + (" · " + st["note"] if st.get("note") else "")).strip(" ·")))
                for st in stats
            )
            inner.append('<div class="verdict-grid">%s</div>' % grid)
        parts.append('<section class="verdict" aria-label="核心结论">\n%s\n</section>' % "\n".join(inner))

    sb = verdict.get("scorebar")
    if sb:
        left = sb.get("left", {})
        right = sb.get("right", {})
        lp = max(0, min(100, int(left.get("pct", 50))))
        rp = max(0, min(100, int(right.get("pct", 50))))
        mid = esc(sb.get("mid", "VS"))
        parts.append(
            '<div class="scorebar">'
            '<div class="score-side left"><b>%s</b><span>%s</span><div class="score-bar"><i style="width:%d%%"></i></div></div>'
            '<div class="score-mid">%s</div>'
            '<div class="score-side right"><b>%s</b><span>%s</span><div class="score-bar"><i style="width:%d%%"></i></div></div>'
            '</div>'
            % (
                esc(left.get("title")), esc(left.get("note", "")), lp,
                mid,
                esc(right.get("title")), esc(right.get("note", "")), rp,
            )
        )

    if verdict.get("note_strip"):
        parts.append('<div class="note-strip">%s</div>' % esc(verdict["note_strip"]))

    return "\n".join(parts)


def choose_visual(data, mode):
    """按内容信号选视觉方向：默认选最素的那套，不默认最花的。"""
    counts = {}
    for section in data.get("sections", []):
        for block in section.get("blocks", []):
            t = block.get("type")
            counts[t] = counts.get(t, 0) + 1
            if t == "cards" and block.get("filterable"):
                counts["filterable_cards"] = counts.get("filterable_cards", 0) + 1
    scores = {
        "muse": (counts.get("filterable_cards", 0) * 3
                 + counts.get("vs_cards", 0) * 2
                 + counts.get("tier_rows", 0)
                 + (2 if mode == "artifact" else 0)),
        "briefing": (counts.get("checklist", 0) * 2
                     + counts.get("steps", 0) * 2
                     + counts.get("cards", 0)
                     + (1 if mode == "hybrid" else 0)),
        "editorial": (counts.get("sources", 0) * 2
                      + counts.get("quote", 0) * 2
                      + counts.get("kv", 0)
                      + counts.get("table", 0)
                      + (2 if mode == "report" else 0)),
    }
    return max(VISUALS, key=lambda v: (scores[v], VISUAL_TIEBREAK[v]))


def resolve_mode_and_preset(data):
    mode = data.get("mode", "hybrid")
    if mode not in ("report", "artifact", "hybrid"):
        raise ValueError("不支持的 mode: %r（仅支持 report / artifact / hybrid）" % mode)
    preset = data.get("theme_preset", "auto")
    if preset == "auto":
        preset = {"report": "slate", "artifact": "warm", "hybrid": "hybrid"}[mode]
    if preset not in ("slate", "warm", "hybrid"):
        raise ValueError("不支持的 theme_preset: %r" % preset)
    toc_style = data.get("toc_style", "auto")
    if toc_style == "auto":
        toc_style = "chips" if mode == "artifact" else "sidebar"
    visual = data.get("visual", "auto")
    if visual == "auto":
        visual = choose_visual(data, mode)
    if visual not in VISUALS:
        raise ValueError("不支持的 visual: %r（仅支持 auto / muse / briefing / editorial）" % visual)
    return mode, preset, toc_style, visual


def build(data, css, js):
    mode, preset, toc_style, visual = resolve_mode_and_preset(data)
    sections = data.get("sections", [])
    lang = data.get("lang", "zh-CN")
    site = data.get("site", "长文构件")
    headline = data.get("headline") or data.get("title") or "未命名文档"
    title = data.get("title") or headline
    description = data.get("description") or data.get("deck") or ""
    kicker = data.get("kicker", "")
    deck = data.get("deck", "")
    date_txt = data.get("date") or date.today().isoformat()
    minutes = data.get("reading_time", "auto")
    if not minutes or minutes == "auto":
        minutes = reading_minutes(data)
    reading = "约 %d 分钟阅读" % minutes if isinstance(minutes, int) else str(minutes)
    mode_label = {"report": "报告模式", "artifact": "构件模式", "hybrid": "融合模式"}[mode]

    toc_items = []
    for i, s in enumerate(sections, 1):
        sid = s.get("id") or slugify(s.get("title", ""), "section-%d" % i)
        full_t = s.get("title", "")
        short_t = s.get("short_title") or re.split(r"[：:]", full_t, maxsplit=1)[0].strip()
        if len(short_t) > 14:
            short_t = short_t[:13] + "…"
        toc_items.append((sid, full_t, short_t, i))

    use_sidebar = toc_style in ("sidebar", "both") and len(toc_items) >= 2
    use_chips = toc_style in ("chips", "both") and len(toc_items) >= 2

    grid_class = " has-sidebar" if use_sidebar else ""
    sidebar = ""
    fab_html = ""
    if use_sidebar:
        sidebar = '    <nav class="sidebar" aria-label="目录">\n%s\n    </nav>' % "\n".join(
            '      <a href="#%s">%s</a>' % (esc(sid), esc(t)) for sid, t, _, _ in toc_items
        )
        sheet_links = "\n".join(
            '    <a href="#%s"><i>%02d</i><span>%s</span></a>' % (esc(sid), i, esc(t))
            for sid, t, _, i in toc_items
        )
        fab_html = (
            '<button class="fab" type="button" aria-label="打开目录" aria-expanded="false">'
            '目录 <span class="pct">0%%</span></button>\n'
            '<div class="scrim"></div>\n'
            '<div class="sheet" role="dialog" aria-modal="true" aria-hidden="true" aria-label="目录">\n'
            '  <div class="grab"></div>\n'
            '  <div class="sheet-head"><b>目录</b><button class="sheet-close" type="button" aria-label="关闭">×</button></div>\n'
            '  <div class="sheet-meta">%s</div>\n'
            '  <nav class="sheet-list">\n%s\n  </nav>\n'
            '</div>'
            % (esc(reading), sheet_links)
        )

    chips_toc = ""
    if use_chips:
        chip_links = "".join('<a href="#%s">%02d %s</a>' % (esc(sid), i, esc(st)) for sid, _, st, i in toc_items)
        chips_toc = '<div class="chips-toc below-header"><nav aria-label="章节导航">%s</nav></div>' % chip_links

    verdict_html = render_verdict(data.get("verdict"))
    sections_html = "\n".join(render_section(s, i, mode) for i, s in enumerate(sections, 1))
    doc_id = "lfa-" + hashlib.sha1(headline.encode("utf-8")).hexdigest()[:16]

    kicker_html = '<p class="kicker">%s</p>' % esc(kicker) if kicker else ""
    deck_html = '<p class="deck">%s</p>' % esc(deck) if deck else ""
    extra_meta = "<span>%s · %s</span>" % (esc(mode_label), esc(VISUAL_LABELS[visual]))
    footer_left = data.get("footer_note") or ("%s · %s · %s" % (site, mode_label, date_txt))
    footer_right = "单文件自包含 · 零外部依赖 · 移动端优先"

    return PAGE.safe_substitute(
        lang=esc(lang),
        doc_id=esc(doc_id),
        mode=esc(mode),
        preset=esc(preset),
        visual=esc(visual),
        description=esc(description),
        title=esc(title),
        css=css,
        site=esc(site),
        grid_class=grid_class,
        sidebar=sidebar,
        kicker_html=kicker_html,
        headline=esc(headline),
        deck_html=deck_html,
        date=esc(date_txt),
        reading=esc(reading),
        extra_meta=extra_meta,
        verdict_html=verdict_html,
        chips_toc=chips_toc,
        sections=sections_html,
        footer_left=esc(footer_left),
        footer_right=esc(footer_right),
        fab_html=fab_html,
        js=js,
    )


def static_check(data, out_html):
    """快速结构与写作契约自检，返回 (warnings, errors)。"""
    warnings = []
    errors = []

    sections = data.get("sections", [])
    if not sections:
        errors.append("sections 不能为空")

    # 检查第一屏 payoff
    has_verdict = bool(data.get("verdict"))
    first_blocks = sections[0].get("blocks", []) if sections else []
    has_first_payoff = has_verdict or any(b.get("type") in ("takeaway", "kpis") for b in first_blocks)
    if not has_first_payoff:
        warnings.append("第一屏缺少 verdict / takeaway / kpis（建议在首屏先给结论与 3 个数字）")

    # 检查引用与来源是否对齐
    source_count = 0
    for s in sections:
        for b in s.get("blocks", []):
            if b.get("type") == "sources":
                source_count += len(b.get("items", []))
            if b.get("type") == "table" and not b.get("source"):
                warnings.append("表格「%s」缺少 source 来源说明" % (b.get("caption") or "未命名"))

    # 页面级组件预算：防止所有清单都退化成卡片网格
    card_blocks = 0
    families = set()
    for s in sections:
        for b in s.get("blocks", []):
            t = b.get("type")
            if t in CARD_GRID_TYPES:
                card_blocks += 1
            if t in FAMILY_TYPES:
                families.add(t)
    if card_blocks > 2:
        warnings.append("卡片网格区块 %d 处（建议 ≤2）：超过后请改用 prose / table / steps" % card_blocks)
    if len(families) > 4:
        warnings.append("组件家族 %d 种（建议 ≤4）：%s" % (len(families), "、".join(sorted(families))))

    cited_nums = [int(n) for n in re.findall(r'href="#src-(\d+)"', out_html)]
    for n in sorted(set(cited_nums)):
        if n < 1 or n > source_count:
            errors.append("正文引用 #src-%d 超出来源总数 %d" % (n, source_count))

    # 检查零外部依赖（排除 a[href] 正文链接，只检查 script/link/img/@import）
    if re.search(r'<script[^>]+src\s*=', out_html, re.I):
        errors.append("检测到外部 <script src=...>，违反零外部依赖铁律")
    if re.search(r'<link[^>]+href\s*=\s*["\']https?://', out_html, re.I):
        errors.append("检测到外部 <link href=http...>，违反零外部依赖铁律")
    if re.search(r'@import\s+url\(', out_html, re.I):
        errors.append("检测到 CSS @import url(...)，违反零外部依赖铁律")

    return warnings, errors


def main():
    parser = argparse.ArgumentParser(description="HA-longform-artifact: JSON -> 单文件 HTML 编译器")
    parser.add_argument("input", help="输入 JSON 文件路径")
    parser.add_argument("-o", "--output", help="输出 HTML 路径（默认同目录 dist/<文件名>.html）")
    parser.add_argument("--css", default=str(DEFAULT_CSS))
    parser.add_argument("--js", default=str(DEFAULT_JS))
    parser.add_argument("--check", action="store_true", help="构建后运行结构与引用自检")
    args = parser.parse_args()

    in_path = Path(args.input)
    data = json.loads(in_path.read_text(encoding="utf-8"))
    css = Path(args.css).read_text(encoding="utf-8")
    js = Path(args.js).read_text(encoding="utf-8")

    out_html = build(data, css, js)
    out = Path(args.output) if args.output else (in_path.parent / "dist" / (in_path.stem + ".html"))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(out_html, encoding="utf-8")
    print("OK: 已生成 %s (%.1f KB)" % (out, out.stat().st_size / 1024))

    if args.check:
        warnings, errors = static_check(data, out_html)
        for w in warnings:
            print("WARN:", w)
        for e in errors:
            print("ERROR:", e)
        if errors:
            sys.exit(1)
        print("CHECK: 静态检查通过（warnings=%d, errors=0）" % len(warnings))


if __name__ == "__main__":
    main()
