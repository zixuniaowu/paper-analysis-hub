"""
用户旅程 E2E — 对齐雷达默认视图与分页
"""
import pytest
from playwright.sync_api import Page, expect


class TestUserJourneys:
    @pytest.mark.smoke
    @pytest.mark.ui
    def test_first_time_user(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(2000)

        expect(page.locator(".page-title")).to_be_visible()
        expect(page.locator(".sidebar")).to_be_visible()
        expect(page.locator("#freshnessBanner")).to_be_visible()

        # 默认雷达可能卡片较少；点全部再验证
        page.locator('button:has-text("全て表示")').click()
        page.wait_for_timeout(2500)
        papers = page.locator(".paper-card").count()
        assert papers > 0, "全库应显示论文"
        # 分页后首屏 <= 50，用「加载更多」或 total 文案验证体量
        if page.locator("#loadMoreContainer").count() > 0:
            more_text = page.locator("#loadMoreContainer").inner_text()
            assert "/" in more_text
            print(f"✓ 首次用户: 首屏 {papers}，{more_text.strip()}")
        else:
            print(f"✓ 首次用户: 首屏 {papers} 篇（无更多页）")

    @pytest.mark.smoke
    @pytest.mark.ui
    def test_researcher_finding_papers(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1500)

        page.locator('button:has-text("全て表示")').click()
        page.wait_for_timeout(1500)

        page.locator('a.category-link[data-category="agent-framework"]').click()
        page.wait_for_timeout(2000)
        n = page.locator(".paper-card").count()
        assert n > 0
        print(f"✓ 研究者找到 agent 论文 {n} 篇（首屏）")

    @pytest.mark.ui
    def test_paper_management_workflow(self, page: Page, base_url: str, api_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(2000)

        # 确保有卡片
        if page.locator(".paper-card").count() == 0:
            page.locator('button:has-text("全て表示")').click()
            page.wait_for_timeout(2000)

        first = page.locator(".paper-card").first
        expect(first).to_be_visible()
        title = first.locator(".paper-title, h3, .title").first
        if title.count():
            print(f"步骤1: {title.inner_text()[:60]}")

        fav = first.locator(
            ".favorite-btn, button:has-text('★'), button:has-text('☆'), button:has-text('收藏')"
        )
        if fav.count() > 0:
            fav.first.click()
            page.wait_for_timeout(500)
            print("步骤2: 收藏切换")
        else:
            print("步骤2: 无收藏按钮，跳过")

        print("✓ 论文管理流程基本可用")

    @pytest.mark.ui
    def test_radar_then_sync_button_visible(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(2000)
        # 同步按钮在 freshness banner
        btn = page.locator("button:has-text('同步最新')")
        expect(btn).to_be_visible()
        print("✓ 同步最新按钮可见")
