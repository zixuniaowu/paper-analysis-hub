"""
全屏布局断言：主壳不再被 max-width:1400px + margin:auto 居中收窄
"""
import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect


ROOT = Path(__file__).resolve().parents[1]
CSS_PATH = ROOT / "static" / "styles.css"


@pytest.mark.ui
class TestFullscreenLayout:
    def test_css_primary_shells_full_width(self):
        css = CSS_PATH.read_text(encoding="utf-8")
        # main-container 必须是全宽
        m = re.search(
            r"\.main-container\s*\{([^}]+)\}",
            css,
            re.DOTALL,
        )
        assert m, "找不到 .main-container 规则"
        block = m.group(1)
        assert "max-width: none" in block or "max-width:none" in block, (
            f".main-container 仍限制 max-width:\n{block}"
        )
        assert "margin: 0" in block or "margin:0" in block, (
            f".main-container 仍居中 margin:\n{block}"
        )
        assert "1400px" not in block

        n = re.search(r"\.nav-container\s*\{([^}]+)\}", css, re.DOTALL)
        assert n, "找不到 .nav-container"
        nblock = n.group(1)
        assert "1400px" not in nblock
        assert "max-width: none" in nblock or "max-width:none" in nblock or "width: 100%" in nblock
        print("✓ CSS 主壳全宽")

    def test_viewport_main_container_width(self, page: Page, base_url: str):
        page.set_viewport_size({"width": 1600, "height": 900})
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1500)

        metrics = page.evaluate(
            """() => {
                const main = document.querySelector('.main-container');
                const nav = document.querySelector('.nav-container');
                const content = document.querySelector('.content-area');
                const body = document.body;
                const r = (el) => {
                    if (!el) return null;
                    const b = el.getBoundingClientRect();
                    return { width: b.width, left: b.left, right: b.right };
                };
                return {
                    viewport: window.innerWidth,
                    main: r(main),
                    nav: r(nav),
                    content: r(content),
                    bodyScroll: body.scrollWidth,
                };
            }"""
        )
        assert metrics["main"], "main-container 未渲染"
        vw = metrics["viewport"]
        main_w = metrics["main"]["width"]
        # 主容器应接近视口全宽（允许侧边滚动条 ~20px）
        assert main_w >= vw * 0.95, (
            f"main-container 宽度 {main_w} 远小于视口 {vw}（仍像居中窄栏）"
        )
        # 不应被夹在中间留下大片左右空白（left 不应约 (vw-1400)/2）
        assert metrics["main"]["left"] <= 30, (
            f"main-container left={metrics['main']['left']} 仍像水平居中"
        )
        # content-area 应有可观宽度
        if metrics["content"]:
            assert metrics["content"]["width"] >= 800, metrics["content"]
        print(f"✓ 运行时宽度 main={main_w:.0f} / viewport={vw}")
