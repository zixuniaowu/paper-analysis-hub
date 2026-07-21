#!/usr/bin/env python3
"""
运行 pytest，截取雷达/筛选全屏视图，生成带截图的 HTML E2E 报告。

用法（需 API :5002 与静态 :8080）:
  python scripts/generate_e2e_report.py
"""
from __future__ import annotations

import base64
import html
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path("/tmp/grok-goal-5ace209acb2f/implementer")
SHOT_DIR = ROOT / "tests" / "e2e_screenshots"
REPORT_PATH = ROOT / "tests" / "e2e_report.html"
PYTEST_LOG = SCRATCH / "pytest_e2e.log"
BASE_URL = "http://localhost:8080"
API_URL = "http://localhost:5002"


def run_pytest() -> tuple[int, str]:
    SCRATCH.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        "tests/",
        "-q",
        "--tb=line",
    ]
    proc = subprocess.run(
        cmd,
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    PYTEST_LOG.write_text(out, encoding="utf-8")
    return proc.returncode, out


def parse_summary(log: str) -> dict:
    # e.g. "39 passed, 1 warning in 56.29s"
    m = re.search(
        r"(\d+)\s+passed(?:.*?(\d+)\s+failed)?(?:.*?(\d+)\s+error)?.*?in\s+([\d.]+)s",
        log,
        re.DOTALL | re.IGNORECASE,
    )
    passed = failed = errors = 0
    duration = "?"
    if m:
        passed = int(m.group(1))
        failed = int(m.group(2) or 0)
        errors = int(m.group(3) or 0)
        duration = m.group(4)
    else:
        # fallback counts
        passed = len(re.findall(r"\bPASSED\b", log))
        failed = len(re.findall(r"\bFAILED\b", log))
    return {
        "passed": passed,
        "failed": failed,
        "errors": errors,
        "duration_s": duration,
        "ok": failed == 0 and errors == 0 and passed > 0,
    }


def capture_screenshots() -> list[dict]:
    from playwright.sync_api import sync_playwright

    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    shots = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1600, "height": 900})

        # 1) default radar
        page.goto(f"{BASE_URL}/paper_research_hub.html", wait_until="networkidle")
        page.wait_for_timeout(2500)
        path1 = SHOT_DIR / "01_default_radar_fullscreen.png"
        page.screenshot(path=str(path1), full_page=False)
        metrics = page.evaluate(
            """() => {
                const main = document.querySelector('.main-container');
                const b = main.getBoundingClientRect();
                return { vw: window.innerWidth, mainW: b.width, left: b.left };
            }"""
        )
        shots.append(
            {
                "file": path1,
                "title": "默认雷达视图（近 30 天 · 80+ · 全屏）",
                "caption": f"viewport={metrics['vw']} mainW={metrics['mainW']:.0f} left={metrics['left']:.0f}",
            }
        )

        # 2) filter preset S+code / show all
        page.locator('button:has-text("全て表示")').click()
        page.wait_for_timeout(2000)
        path2 = SHOT_DIR / "02_all_papers_fullscreen.png"
        page.screenshot(path=str(path2), full_page=False)
        shots.append(
            {
                "file": path2,
                "title": "全库浏览（全て表示 · 全屏宽）",
                "caption": "取消时间窗 + 分数 0+，验证主壳仍铺满视口",
            }
        )

        # 3) month-code or S-code preset
        page.locator('button:has-text("S级有代码")').click()
        page.wait_for_timeout(2000)
        path3 = SHOT_DIR / "03_s_grade_with_code.png"
        page.screenshot(path=str(path3), full_page=False)
        shots.append(
            {
                "file": path3,
                "title": "筛选：S 级有代码（90+ · GitHub）",
                "caption": "雷达预设切换后的结果视图",
            }
        )

        browser.close()

    return shots


def img_to_data_uri(path: Path) -> str:
    data = path.read_bytes()
    b64 = base64.b64encode(data).decode("ascii")
    return f"data:image/png;base64,{b64}"


def write_report(summary: dict, shots: list[dict], exit_code: int) -> None:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    status = "PASS" if summary["ok"] and exit_code == 0 else "FAIL"
    color = "#28a745" if status == "PASS" else "#dc3545"

    shot_html = []
    for s in shots:
        rel = s["file"].relative_to(ROOT)
        size = s["file"].stat().st_size
        uri = img_to_data_uri(s["file"])
        shot_html.append(
            f"""
            <section class="shot">
              <h3>{html.escape(s['title'])}</h3>
              <p class="cap">{html.escape(s['caption'])} · {rel} · {size // 1024} KB</p>
              <img src="{uri}" alt="{html.escape(s['title'])}" />
            </section>
            """
        )

    body = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>E2E 测试报告 — 最新 AI 論文レーダー</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; margin: 0; padding: 1.5rem 2rem;
           background: #f4f6f8; color: #222; }}
    h1 {{ margin-top: 0; }}
    .badge {{ display: inline-block; padding: 0.35rem 0.9rem; border-radius: 999px;
              color: #fff; background: {color}; font-weight: 700; }}
    .meta {{ background: #fff; border-radius: 12px; padding: 1.25rem 1.5rem;
             box-shadow: 0 2px 12px rgba(0,0,0,.06); margin: 1rem 0 2rem; }}
    .meta dl {{ display: grid; grid-template-columns: 160px 1fr; gap: 0.4rem 1rem; margin: 0; }}
    .meta dt {{ color: #666; }}
    .shot {{ background: #fff; border-radius: 12px; padding: 1rem 1.25rem 1.5rem;
             margin-bottom: 1.5rem; box-shadow: 0 2px 12px rgba(0,0,0,.06); }}
    .shot img {{ width: 100%; max-width: 100%; border: 1px solid #e0e0e0; border-radius: 8px; }}
    .cap {{ color: #666; font-size: 0.9rem; }}
    pre {{ background: #1e1e1e; color: #d4d4d4; padding: 1rem; border-radius: 8px;
           overflow: auto; max-height: 320px; font-size: 0.8rem; }}
    footer {{ color: #888; font-size: 0.85rem; margin-top: 2rem; }}
  </style>
</head>
<body>
  <h1>E2E 测试报告 — 最新 AI 論文レーダー</h1>
  <p><span class="badge">{status}</span> 生成时间 {html.escape(now)}</p>

  <div class="meta">
    <h2>套件摘要</h2>
    <dl>
      <dt>结果</dt><dd><strong style="color:{color}">{status}</strong></dd>
      <dt>通过</dt><dd>{summary['passed']}</dd>
      <dt>失败</dt><dd>{summary['failed']}</dd>
      <dt>错误</dt><dd>{summary['errors']}</dd>
      <dt>耗时</dt><dd>{html.escape(str(summary['duration_s']))} s</dd>
      <dt>pytest 退出码</dt><dd>{exit_code}</dd>
      <dt>日志</dt><dd><code>{html.escape(str(PYTEST_LOG))}</code></dd>
      <dt>截图目录</dt><dd><code>tests/e2e_screenshots/</code></dd>
    </dl>
  </div>

  <h2>界面截图（全屏布局验证）</h2>
  {''.join(shot_html)}

  <h2>pytest 输出摘要</h2>
  <pre>{html.escape(open(PYTEST_LOG, encoding='utf-8').read()[-8000:])}</pre>

  <footer>
    报告由 <code>scripts/generate_e2e_report.py</code> 生成。
    使用说明见 <code>docs/guides/SYSTEM_USAGE_GUIDE.html</code>。
  </footer>
</body>
</html>
"""
    REPORT_PATH.write_text(body, encoding="utf-8")
    print(f"Report written: {REPORT_PATH}")


def main() -> int:
    SCRATCH.mkdir(parents=True, exist_ok=True)
    print("=== Running pytest ===")
    code, log = run_pytest()
    summary = parse_summary(log)
    print(f"pytest exit={code} summary={summary}")

    print("=== Capturing screenshots ===")
    try:
        shots = capture_screenshots()
        for s in shots:
            print(f"  shot: {s['file']} ({s['file'].stat().st_size} bytes)")
    except Exception as e:
        (SCRATCH / "browser_unavailable.log").write_text(str(e), encoding="utf-8")
        print(f"Screenshot failed: {e}")
        shots = []

    write_report(summary, shots, code)

    assets = SCRATCH / "report_assets.txt"
    lines = [f"report={REPORT_PATH}", f"exists={REPORT_PATH.exists()}"]
    for s in shots:
        lines.append(f"{s['file']}: {s['file'].stat().st_size} bytes")
    assets.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # layout source check evidence
    css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
    layout_ev = SCRATCH / "layout_check.txt"
    layout_ev.write_text(
        "\n".join(
            [
                f"main_max_none={'max-width: none' in css and '.main-container' in css}",
                f"nav_no_1400={'.nav-container' in css and '1400px' not in re.search(r'.nav-container\\s*\\{[^}]+\\}', css, re.S).group(0) if re.search(r'.nav-container\\s*\\{[^}]+\\}', css, re.S) else False}",
                f"has_1400_in_main_block={'1400px' in (re.search(r'.main-container\\s*\\{[^}]+\\}', css, re.S).group(0) if re.search(r'.main-container\\s*\\{[^}]+\\}', css, re.S) else '')}",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    meta = {
        "exit_code": code,
        "summary": summary,
        "shots": [str(s["file"]) for s in shots],
        "report": str(REPORT_PATH),
    }
    (SCRATCH / "report_meta.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    return 0 if code == 0 and summary["ok"] and len(shots) >= 2 else 1


if __name__ == "__main__":
    sys.exit(main())
