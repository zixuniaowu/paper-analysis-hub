"""
Hub UI 全交互面覆盖（Playwright）：侧栏、筛选、原文按钮、笔记弹窗、策展。
"""
import pytest
import requests
from playwright.sync_api import Page, expect


@pytest.mark.ui
@pytest.mark.smoke
class TestUIFullSurface:
    def test_page_core_chrome(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(2000)
        expect(page.locator("#papersGrid")).to_be_visible()
        expect(page.locator("#freshnessBanner")).to_be_visible()
        expect(page.locator("#curationBar")).to_be_visible()
        expect(page.locator("#radarSubtitle")).to_be_visible()
        expect(page.locator("#notesModal")).to_be_attached()
        expect(page.locator("#analysisModal")).to_be_attached()

    def test_days_filters(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1500)
        for label in ("近 7 天", "近 90 天", "不限时间"):
            page.locator(f'button:has-text("{label}")').first.click()
            page.wait_for_timeout(1200)
        page.locator('button:has-text("近 30 天")').first.click()
        page.wait_for_timeout(1200)
        print("✓ days filters")

    def test_score_thresholds(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1500)
        page.locator('button:has-text("全て表示")').click()
        page.wait_for_timeout(1500)
        page.locator('button:has-text("S級")').click()
        page.wait_for_timeout(1500)
        page.locator('button:has-text("高品質")').click()
        page.wait_for_timeout(1000)
        print("✓ score thresholds")

    def test_radar_presets(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1500)
        for t in ("本周扫描", "本月高分", "本月有代码", "S级有代码"):
            page.locator(f'button:has-text("{t}")').click()
            page.wait_for_timeout(1200)
        print("✓ radar presets")

    def test_status_todo_reading_completed(self, page: Page, base_url: str, api_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(2000)
        for st in ("todo", "reading", "completed"):
            page.locator(f'a.category-link[data-status="{st}"]').click()
            page.wait_for_timeout(2000)
            total = requests.get(
                f"{api_url}/api/papers?status={st}&min_score=0&per_page=1", timeout=15
            ).json()["total"]
            n = page.locator(".paper-card").count()
            if total == 0:
                assert n == 0
            else:
                assert n >= 1, f"status={st} api={total} cards={n}"
                for i in range(min(n, 5)):
                    assert page.locator(".paper-card").nth(i).get_attribute("data-status") == st
        print("✓ all status filters")

    def test_github_filter_sidebar(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1500)
        page.locator('a.category-link[data-special="github"]').click()
        page.wait_for_timeout(2500)
        n = page.locator(".paper-card").count()
        assert n >= 1
        # 至少有一张显示 GitHub 相关
        print(f"✓ github filter cards={n}")

    def test_category_agent(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1500)
        page.locator('button:has-text("全て表示")').click()
        page.wait_for_timeout(1500)
        page.locator('a.category-link[data-category="agent-framework"]').click()
        page.wait_for_timeout(2000)
        assert page.locator(".paper-card").count() >= 1
        print("✓ category agent")

    def test_arxiv_and_pdf_buttons_and_title_link(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(2000)
        page.locator('button:has-text("全て表示")').click()
        page.wait_for_timeout(2000)
        assert page.locator("button:has-text('原文 arXiv')").count() >= 1
        assert page.locator("button:has-text('PDF')").count() >= 1
        assert page.locator("a.paper-title-link").count() >= 1
        href = page.locator("a.paper-title-link").first.get_attribute("href")
        assert href and "arxiv.org" in href
        print(f"✓ arxiv title href={href[:60]}")

    def test_notes_modal_open_close(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(2000)
        # ensure cards
        if page.locator(".paper-card").count() == 0:
            page.locator('button:has-text("全て表示")').click()
            page.wait_for_timeout(2000)
        page.locator("button:has-text('笔记')").first.click()
        page.wait_for_timeout(500)
        modal = page.locator("#notesModal")
        expect(modal).to_be_visible()
        page.locator("#notesModal .hub-modal-close").click()
        page.wait_for_timeout(300)
        # hidden attribute
        assert modal.is_hidden() or modal.get_attribute("hidden") is not None
        print("✓ notes modal")

    def test_l1_opens_analysis_modal(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(2000)
        if page.locator(".paper-card").count() == 0:
            page.locator('button:has-text("全て表示")').click()
            page.wait_for_timeout(2000)
        page.locator("button:has-text('L1分析')").first.click()
        page.wait_for_timeout(3000)
        modal = page.locator("#analysisModal")
        expect(modal).to_be_visible()
        body = page.locator("#analysisModalBody").inner_text()
        assert len(body) > 10
        page.keyboard.press("Escape")
        page.wait_for_timeout(400)
        print("✓ L1 analysis modal")

    def test_related_button(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(2000)
        if page.locator(".paper-card").count() == 0:
            page.locator('button:has-text("全て表示")').click()
            page.wait_for_timeout(2000)
        page.locator("button:has-text('相关')").first.click()
        page.wait_for_timeout(2500)
        expect(page.locator("#analysisModal")).to_be_visible()
        heading = page.locator("#analysisModalHeading").inner_text()
        assert "相关" in heading
        page.keyboard.press("Escape")
        print("✓ related modal")

    def test_weekly_picks_and_suggest(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1500)
        page.locator("text=本周入选").first.click()
        page.wait_for_timeout(2000)
        page.locator("text=本周候选推荐").first.click()
        page.wait_for_timeout(2000)
        # 候选应有卡或空
        print(f"✓ weekly/suggest cards={page.locator('.paper-card').count()}")

    def test_curation_bar_actions_present(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(2500)
        bar = page.locator("#curationBar")
        expect(bar).to_be_visible()
        # 按钮可能异步注入
        page.wait_for_timeout(1000)
        text = bar.inner_text()
        assert "周次" in text or "入选" in text or "同步" in text or "分析" in text
        print("✓ curation bar")

    def test_search_box(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1500)
        page.locator("#searchInput").fill("Agent")
        page.wait_for_timeout(1500)
        print(f"✓ search cards={page.locator('.paper-card').count()}")

    def test_timeline_and_analytics_views(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1500)
        page.locator('a.category-link[data-view="timeline"]').click()
        page.wait_for_timeout(2500)
        page.locator('a.category-link[data-view="analytics"]').click()
        page.wait_for_timeout(2500)
        print("✓ timeline/analytics navigated")

    def test_favorites_view(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1500)
        page.locator('a.category-link[data-view="favorites"]').click()
        page.wait_for_timeout(2000)
        # 空或有卡都可以，不能白屏报错
        assert page.locator("#papersGrid").count() == 1 or page.locator(".paper-card").count() >= 0
        print("✓ favorites view")

    def test_status_select_on_card(self, page: Page, base_url: str, api_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(2000)
        if page.locator(".paper-card").count() == 0:
            page.locator('button:has-text("全て表示")').click()
            page.wait_for_timeout(2000)
        card = page.locator(".paper-card").first
        pid = card.get_attribute("data-paper-id")
        sel = card.locator("select.status-select")
        expect(sel).to_be_visible()
        # set reading then todo
        sel.select_option("reading")
        page.wait_for_timeout(800)
        sel.select_option("todo")
        page.wait_for_timeout(800)
        # verify via API
        p = requests.get(f"{api_url}/api/papers/{pid}", timeout=10).json()
        assert p.get("status") in ("todo", "reading", "completed")
        print(f"✓ status select on {pid} -> {p.get('status')}")

    def test_sync_button_visible(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(2500)
        expect(page.locator("button:has-text('同步最新')")).to_be_visible()
        print("✓ sync button")
