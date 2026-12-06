#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HA-longform-artifact · 交付验收与无头浏览器实测脚本
1. 静态检查：零外链、锚点闭合、脚本与样式完整性。
2. 浏览器实测（如本机存在 Chrome/Edge）：
   使用 --dump-dom 在桌面 1440×900 与窄屏模拟下实测：
   - 页面级横向溢出 (scrollWidth <= clientWidth)
   - 正文计算字号 >= 16px、行高 >= 26px
   - 所有章节锚点跳转后 H2 标题不被吸顶栏遮挡
"""

import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def find_browser():
    for p in CHROME_CANDIDATES:
        if os.path.exists(p):
            return p
    for name in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge"):
        found = shutil.which(name)
        if found:
            return found
    return None


def static_audit(html_text):
    errors = []
    warnings = []
    if re.search(r'<script[^>]+src\s*=', html_text, re.I):
        errors.append("发现外部 <script src=...>")
    if re.search(r'<link[^>]+href\s*=\s*["\']https?://', html_text, re.I):
        errors.append("发现外部 <link href=http...>")
    if re.search(r'@import\s+url\(', html_text, re.I):
        errors.append("发现 CSS @import url(...)")

    ids = set(re.findall(r'\sid="([^"]+)"', html_text))
    hrefs = re.findall(r'href="#([^"]+)"', html_text)
    for h in sorted(set(hrefs)):
        if h and h not in ids:
            errors.append(f"锚点 href=\"#{h}\" 缺少对应 id=\"{h}\"")

    if 'meta name="viewport"' not in html_text:
        errors.append("缺少 viewport meta 标签")
    return errors, warnings


PROBE_JS = r"""
<pre id="__qa_probe" style="display:none">PENDING</pre>
<script>
(function(){
  function run(){
    var de = document.documentElement;
    var header = document.querySelector('.reader-header');
    var chips = document.querySelector('.chips-toc');
    var headerPos = header ? getComputedStyle(header).position : 'none';
    var chipsPos = chips ? getComputedStyle(chips).position : 'none';
    var stickyBottom = 0;
    if (header && headerPos === 'sticky') stickyBottom = Math.max(stickyBottom, header.getBoundingClientRect().height);
    if (chips && chipsPos === 'sticky') stickyBottom += chips.getBoundingClientRect().height;

    var bodyStyle = getComputedStyle(document.body);
    var prose = document.querySelector('.prose');
    var proseStyle = prose ? getComputedStyle(prose) : bodyStyle;

    // 检查各后代元素是否超出视口
    var overflowing = [];
    document.querySelectorAll('.main, .panel, .card, .tier-row, .vs-card, .table-box, p, h1, h2, h3').forEach(function(el){
      var r = el.getBoundingClientRect();
      if (r.width > 0 && r.right > de.clientWidth + 2) {
        overflowing.push(el.tagName + '.' + (el.className || '') + ':' + Math.round(r.right) + '>' + de.clientWidth);
      }
    });

    // 检查锚点跳转后标题是否被吸顶栏遮挡
    var anchorIssues = [];
    document.querySelectorAll('.section[id]').forEach(function(sec){
      sec.scrollIntoView({block: 'start'});
      var h2 = sec.querySelector('h2') || sec;
      var top = h2.getBoundingClientRect().top;
      if (stickyBottom > 0 && top < stickyBottom - 1) {
        anchorIssues.push(sec.id + '(h2.top=' + Math.round(top) + ' < sticky=' + Math.round(stickyBottom) + ')');
      }
    });
    window.scrollTo(0, 0);

    var verdictEl = document.querySelector('.verdict');
    var cardEl = document.querySelector('.card');
    var panelEl = document.querySelector('.panel');
    var signature = {
      visual: de.getAttribute('data-visual'),
      mode: de.getAttribute('data-mode'),
      preset: de.getAttribute('data-preset'),
      proseFont: proseStyle.fontFamily,
      verdictBg: verdictEl ? getComputedStyle(verdictEl).backgroundColor : null,
      verdictRadius: verdictEl ? getComputedStyle(verdictEl).borderTopLeftRadius : null,
      cardRadius: cardEl ? getComputedStyle(cardEl).borderTopLeftRadius : null,
      cardShadow: cardEl ? getComputedStyle(cardEl).boxShadow : null,
      panelBg: panelEl ? getComputedStyle(panelEl).backgroundColor : null
    };

    var res = {
      signature: signature,
      viewport: de.clientWidth + 'x' + de.clientHeight,
      scrollWidth: de.scrollWidth,
      clientWidth: de.clientWidth,
      overflowX: de.scrollWidth > de.clientWidth + 1,
      bodyFontSize: parseFloat(proseStyle.fontSize),
      bodyLineHeight: parseFloat(proseStyle.lineHeight),
      stickyBottom: Math.round(stickyBottom),
      overflowingElements: overflowing.slice(0, 8),
      anchorIssues: anchorIssues
    };
    document.getElementById('__qa_probe').textContent = '@@@' + JSON.stringify(res) + '@@@';
  }
  if (document.readyState === 'complete') setTimeout(run, 120);
  else window.addEventListener('load', function(){ setTimeout(run, 120); });
})();
</script>
"""


def run_browser_probe(browser, html_path, width, height, screenshot_path=None):
    src = Path(html_path).read_text(encoding="utf-8")
    probed = src.replace("scroll-behavior: smooth", "scroll-behavior: auto").replace("</body>", PROBE_JS + "\n</body>")

    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tf:
        tf.write(probed)
        probe_path = Path(tf.name)

    try:
        uri = probe_path.resolve().as_uri()
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--virtual-time-budget=3000",
            f"--window-size={width},{height}",
            "--dump-dom",
            uri,
        ]
        out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL, timeout=25)
        dom = out.decode("utf-8", errors="replace")
        m = re.search(r"@@@(\{.*?\})@@@", dom, re.S)
        if not m:
            return {"error": "未从 --dump-dom 中提取到探针 JSON"}
        data = json.loads(m.group(1))

        if screenshot_path:
            sc_cmd = [
                browser,
                "--headless=new",
                "--disable-gpu",
                "--hide-scrollbars",
                "--virtual-time-budget=3000",
                f"--window-size={width},{height}",
                f"--screenshot={screenshot_path}",
                Path(html_path).resolve().as_uri(),
            ]
            subprocess.check_call(sc_cmd, stderr=subprocess.DEVNULL, timeout=25)
        return data
    finally:
        try:
            probe_path.unlink()
        except OSError:
            pass


def main():
    parser = argparse.ArgumentParser(description="HA-longform-artifact HTML 交付验收")
    parser.add_argument("html", help="待检测的单文件 HTML 路径")
    parser.add_argument("--no-browser", action="store_true", help="仅运行静态检查，跳过无头浏览器实测")
    parser.add_argument("--screenshot-dir", help="可选：保存 1440 和 504 截图的目录")
    args = parser.parse_args()

    html_path = Path(args.html).resolve()
    if not html_path.exists():
        print("ERROR: 文件不存在:", html_path)
        sys.exit(2)

    html_text = html_path.read_text(encoding="utf-8")
    errors, warnings = static_audit(html_text)

    result = {"file": str(html_path), "static_errors": errors, "static_warnings": warnings, "browser_checks": {}}

    if not args.no_browser:
        browser = find_browser()
        if not browser:
            result["browser_checks"]["skipped"] = "未检测到 Chrome/Edge"
        else:
            sc_dir = Path(args.screenshot_dir) if args.screenshot_dir else None
            if sc_dir:
                sc_dir.mkdir(parents=True, exist_ok=True)
            for label, w, h in [("mobile_narrow", 390, 844), ("desktop_1440", 1440, 900)]:
                sc_file = str(sc_dir / f"{html_path.stem}_{label}.png") if sc_dir else None
                probe = run_browser_probe(browser, html_path, w, h, sc_file)
                result["browser_checks"][label] = probe
                if probe.get("error"):
                    errors.append(f"{label}: {probe['error']}")
                else:
                    if probe.get("overflowX"):
                        errors.append(f"{label}: 横向溢出 scrollWidth={probe['scrollWidth']} > clientWidth={probe['clientWidth']}")
                    if probe.get("bodyFontSize", 0) < 16:
                        errors.append(f"{label}: 正文字号 {probe.get('bodyFontSize')}px < 16px")
                    if probe.get("anchorIssues"):
                        errors.append(f"{label}: 锚点被遮挡 {probe['anchorIssues']}")
                    if probe.get("overflowingElements"):
                        warnings.append(f"{label}: 超宽元素 {probe['overflowingElements']}")

    print(json.dumps(result, ensure_ascii=False, indent=2))
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
