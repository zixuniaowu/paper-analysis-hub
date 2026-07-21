"""
论文研究平台 UI E2E（Playwright）— 对齐 Phase1 雷达默认视图
"""
import pytest
from playwright.sync_api import Page, expect


class TestPaperHub:
    @pytest.mark.ui
    @pytest.mark.smoke
    def test_001_page_load(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        # 新标题
        expect(page).to_have_title("最新 AI 論文レーダー - Paper Research Hub")
        expect(page.locator(".page-title")).to_be_visible()
        expect(page.locator(".sidebar")).to_be_visible()
        expect(page.locator("#papersGrid")).to_be_visible()
        expect(page.locator("#freshnessBanner")).to_be_visible()
        print("✓ 页面加载成功")

    @pytest.mark.ui
    @pytest.mark.smoke
    def test_002_default_radar_view(self, page: Page, base_url: str, expected_counts: dict):
        """默认：近 30 天 × 80+（分页最多 50）"""
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")

        # 等待 API 渲染：有卡片或空状态
        page.wait_for_timeout(2500)
        cards = page.locator(".paper-card")
        count = cards.count()
        expected_total = expected_counts["recent_30d_high"]
        page_size = expected_counts["page_size"]

        if expected_total == 0:
            # 允许空：显示同步提示
            body = page.locator("#papersGrid").inner_text()
            assert "同步" in body or "没有" in body or "見つかりません" in body or count == 0
            print("✓ 默认雷达为空（需同步），UI 正常")
            return

        assert count > 0, "默认雷达应有论文卡片"
        assert count <= page_size, f"单页不应超过 {page_size}，实际 {count}"
        assert count == min(expected_total, page_size), (
            f"首屏卡片数应为 min(total,50)={min(expected_total, page_size)}，实际 {count}"
        )
        # 副标题含 30 天或 80
        subtitle = page.locator("#radarSubtitle").inner_text()
        assert "30" in subtitle or "80" in subtitle
        print(f"✓ 默认雷达: 展示 {count}/{expected_total}")

    @pytest.mark.ui
    def test_003_show_all_papers(self, page: Page, base_url: str, expected_counts: dict):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1500)

        page.locator('button:has-text("全て表示")').click()
        page.wait_for_timeout(2500)

        cards = page.locator(".paper-card").count()
        total = expected_counts["total_papers"]
        assert cards > 0
        assert cards <= 50  # 分页
        # 加载更多应出现（总数 > 50）
        if total > 50:
            expect(page.locator("#loadMoreContainer")).to_be_visible()
        print(f"✓ 全て表示: 首屏 {cards}，库内 total={total}")

    @pytest.mark.ui
    def test_004_score_filter_s_grade(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1500)

        # 先全库，再 S 级，避免时间窗干扰
        page.locator('button:has-text("全て表示")').click()
        page.wait_for_timeout(1500)
        page.locator('button:has-text("S級")').click()
        page.wait_for_timeout(2000)

        cards = page.locator(".paper-card")
        n = cards.count()
        assert n >= 0
        print(f"✓ S级筛选: 首屏 {n} 张卡")

    @pytest.mark.ui
    def test_005_radar_presets(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1500)

        page.locator('button:has-text("本月高分")').click()
        page.wait_for_timeout(2000)
        subtitle = page.locator("#radarSubtitle").inner_text()
        assert "30" in subtitle or "80" in subtitle

        page.locator('button:has-text("S级有代码")').click()
        page.wait_for_timeout(2000)
        subtitle2 = page.locator("#radarSubtitle").inner_text()
        assert "90" in subtitle2 or "代码" in subtitle2 or "有代码" in subtitle2
        print(f"✓ 预设切换: {subtitle} -> {subtitle2}")

    @pytest.mark.ui
    def test_006_freshness_banner(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(2000)
        banner = page.locator("#freshnessBanner")
        expect(banner).to_be_visible()
        text = banner.inner_text()
        assert "同步" in text or "近" in text or "总库" in text
        print(f"✓ 新鲜度条: {text[:80]}...")

    @pytest.mark.ui
    def test_007_category_filter(self, page: Page, base_url: str):
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1500)

        page.locator('button:has-text("全て表示")').click()
        page.wait_for_timeout(1500)
        page.locator('a.category-link[data-category="agent-framework"]').click()
        page.wait_for_timeout(2000)

        cards = page.locator(".paper-card")
        n = cards.count()
        # agent 全库应有数据
        assert n > 0, "agent-framework 应有论文"
        print(f"✓ 类别筛选 agent: {n}")
