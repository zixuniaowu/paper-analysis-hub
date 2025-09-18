"""
论文研究平台端到端测试用例
使用Playwright自动化测试框架
"""
import pytest
from playwright.sync_api import Page, expect
import json
import time

class TestPaperHub:
    """论文研究平台测试套件"""
    
    def test_001_page_load(self, page: Page, base_url: str):
        """测试用例001: 页面加载测试"""
        print("\n执行测试用例001: 页面加载")
        
        # 访问页面
        page.goto(f"{base_url}/paper_research_hub.html")
        
        # 等待页面加载完成
        page.wait_for_load_state("networkidle")
        
        # 验证页面标题
        expect(page).to_have_title("AI論文研究ハブ")
        
        # 验证主要元素存在
        expect(page.locator(".page-title")).to_be_visible()
        expect(page.locator(".sidebar")).to_be_visible()
        expect(page.locator("#papersGrid")).to_be_visible()
        
        print("✓ 页面加载成功")
    
    def test_002_default_filter(self, page: Page, base_url: str, expected_counts: dict):
        """测试用例002: 默认80分过滤"""
        print("\n执行测试用例002: 默认80分过滤")
        
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        
        # 等待论文卡片加载
        page.wait_for_selector(".paper-card", timeout=10000)
        
        # 计数论文卡片
        paper_cards = page.locator(".paper-card").all()
        actual_count = len(paper_cards)
        
        print(f"期望论文数: {expected_counts['high_score_papers']}")
        print(f"实际论文数: {actual_count}")
        
        # 验证数量
        assert actual_count == expected_counts['high_score_papers'], \
            f"论文数量不匹配: 期望{expected_counts['high_score_papers']}，实际{actual_count}"
        
        # 验证侧边栏显示
        total_count_elem = page.locator('[data-category="all"] .category-count')
        expect(total_count_elem).to_have_text(str(expected_counts['high_score_papers']))
        
        print("✓ 默认过滤正确")
    
    def test_003_score_filter_switch(self, page: Page, base_url: str, expected_counts: dict):
        """测试用例003: 分数过滤切换"""
        print("\n执行测试用例003: 分数过滤切换")
        
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_selector(".paper-card", timeout=10000)
        
        # 测试切换到0分（显示全部）
        print("切换到显示全部(0分)...")
        all_button = page.locator('button:has-text("全て表示")')
        all_button.click()
        
        # 等待数据更新
        page.wait_for_timeout(2000)
        
        # 验证全部论文数量
        all_cards = page.locator(".paper-card").all()
        assert len(all_cards) == expected_counts['total_papers'], \
            f"全部论文数量不匹配: 期望{expected_counts['total_papers']}，实际{len(all_cards)}"
        
        # 验证侧边栏更新
        total_count = page.locator('[data-category="all"] .category-count')
        expect(total_count).to_have_text(str(expected_counts['total_papers']))
        
        # 切换回80分
        print("切换回80分过滤...")
        high_button = page.locator('button:has-text("高品質")')
        high_button.click()
        
        page.wait_for_timeout(2000)
        
        # 验证返回80分过滤
        high_cards = page.locator(".paper-card").all()
        assert len(high_cards) == expected_counts['high_score_papers'], \
            f"80分论文数量不匹配: 期望{expected_counts['high_score_papers']}，实际{len(high_cards)}"
        
        print("✓ 分数过滤切换正常")
    
    def test_004_category_filter(self, page: Page, base_url: str, expected_counts: dict):
        """测试用例004: 类别筛选功能"""
        print("\n执行测试用例004: 类别筛选")
        
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_selector(".paper-card", timeout=10000)
        
        # 测试computer-vision类别
        print("点击计算机视觉类别...")
        cv_link = page.locator('[data-category="computer-vision"]')
        cv_link.click()
        
        page.wait_for_timeout(1500)
        
        # 计数可见的论文
        visible_cards = page.locator('.paper-card:visible').all()
        cv_count = len(visible_cards)
        
        print(f"计算机视觉论文数: {cv_count}")
        assert cv_count == expected_counts['categories']['computer-vision'], \
            f"计算机视觉论文数不匹配: 期望{expected_counts['categories']['computer-vision']}，实际{cv_count}"
        
        # 测试agent-framework类别
        print("点击智能体框架类别...")
        agent_link = page.locator('[data-category="agent-framework"]')
        agent_link.click()
        
        page.wait_for_timeout(1500)
        
        visible_cards = page.locator('.paper-card:visible').all()
        agent_count = len(visible_cards)
        
        print(f"智能体框架论文数: {agent_count}")
        assert agent_count == expected_counts['categories']['agent-framework'], \
            f"智能体论文数不匹配: 期望{expected_counts['categories']['agent-framework']}，实际{agent_count}"
        
        # 返回全部
        print("返回显示全部...")
        all_link = page.locator('[data-category="all"]')
        all_link.click()
        
        page.wait_for_timeout(1500)
        
        all_visible = page.locator('.paper-card:visible').all()
        assert len(all_visible) == expected_counts['high_score_papers'], \
            f"返回全部失败: 期望{expected_counts['high_score_papers']}，实际{len(all_visible)}"
        
        print("✓ 类别筛选功能正常")
    
    def test_005_sidebar_stats(self, page: Page, base_url: str):
        """测试用例005: 侧边栏统计更新"""
        print("\n执行测试用例005: 侧边栏统计")
        
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_selector(".paper-card", timeout=10000)
        
        # 检查初始状态（80分）
        print("检查80分过滤时的统计...")
        todo_count = page.locator('[data-status="todo"] .category-count')
        expect(todo_count).to_have_text("61")
        
        # 切换到0分
        all_button = page.locator('button:has-text("全て表示")')
        all_button.click()
        page.wait_for_timeout(2000)
        
        # 检查0分时的统计
        print("检查显示全部时的统计...")
        todo_count_all = page.locator('[data-status="todo"] .category-count')
        todo_text = todo_count_all.text_content()
        assert int(todo_text) == 886, f"未读统计不正确: {todo_text}"
        
        print("✓ 侧边栏统计正确")
    
    def test_006_paper_card_content(self, page: Page, base_url: str):
        """测试用例006: 论文卡片内容验证"""
        print("\n执行测试用例006: 论文卡片内容")
        
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_selector(".paper-card", timeout=10000)
        
        # 获取第一个论文卡片
        first_card = page.locator(".paper-card").first
        
        # 验证必要元素
        expect(first_card.locator(".paper-title")).to_be_visible()
        expect(first_card.locator(".paper-score")).to_be_visible()
        expect(first_card.locator(".paper-date")).to_be_visible()
        
        # 验证分数显示
        score_text = first_card.locator(".paper-score").text_content()
        score_value = int(score_text.replace("分", ""))
        assert score_value >= 80, f"论文分数应该>=80，实际: {score_value}"
        
        print("✓ 论文卡片内容正确")
    
    def test_007_search_functionality(self, page: Page, base_url: str):
        """测试用例007: 搜索功能（如果有）"""
        print("\n执行测试用例007: 搜索功能")
        
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        
        # 查找搜索框
        search_input = page.locator('input[type="search"], input[placeholder*="検索"], input[placeholder*="Search"]')
        
        if search_input.count() > 0:
            print("找到搜索框，测试搜索...")
            search_input.fill("agent")
            page.wait_for_timeout(1000)
            
            # 验证搜索结果
            visible_cards = page.locator('.paper-card:visible').all()
            print(f"搜索'agent'后显示: {len(visible_cards)}篇")
            
            # 清空搜索
            search_input.clear()
            page.wait_for_timeout(1000)
        else:
            print("⚠ 未找到搜索框，跳过搜索测试")
        
        print("✓ 搜索功能测试完成")
    
    def test_008_responsive_layout(self, page: Page, base_url: str):
        """测试用例008: 响应式布局"""
        print("\n执行测试用例008: 响应式布局")
        
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        
        # 测试不同视口尺寸
        viewports = [
            {"width": 1920, "height": 1080, "name": "Desktop"},
            {"width": 768, "height": 1024, "name": "Tablet"},
            {"width": 375, "height": 667, "name": "Mobile"}
        ]
        
        for viewport in viewports:
            print(f"测试 {viewport['name']} 视口...")
            page.set_viewport_size({"width": viewport["width"], "height": viewport["height"]})
            page.wait_for_timeout(500)
            
            # 验证主要元素仍然可见
            expect(page.locator(".page-title")).to_be_visible()
            expect(page.locator("#papersGrid")).to_be_visible()
        
        print("✓ 响应式布局正常")
    
    def test_009_api_integration(self, page: Page, api_url: str):
        """测试用例009: API集成测试"""
        print("\n执行测试用例009: API集成")
        
        # 直接测试API
        response = page.request.get(f"{api_url}/api/papers?min_score=80")
        assert response.ok, f"API请求失败: {response.status}"
        
        data = response.json()
        assert "papers" in data, "API响应缺少papers字段"
        assert len(data["papers"]) == 61, f"API返回数据不正确: {len(data['papers'])}"
        
        # 验证数据结构
        if data["papers"]:
            paper = data["papers"][0]
            required_fields = ["id", "title", "score", "primary_category", "published"]
            for field in required_fields:
                assert field in paper, f"论文数据缺少字段: {field}"
        
        print("✓ API集成正常")
    
    def test_010_performance(self, page: Page, base_url: str):
        """测试用例010: 性能测试"""
        print("\n执行测试用例010: 性能测试")
        
        start_time = time.time()
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_selector(".paper-card", timeout=10000)
        load_time = time.time() - start_time
        
        print(f"页面加载时间: {load_time:.2f}秒")
        assert load_time < 10, f"页面加载太慢: {load_time:.2f}秒"
        
        # 测试切换性能
        start_time = time.time()
        all_button = page.locator('button:has-text("全て表示")')
        all_button.click()
        page.wait_for_timeout(500)
        switch_time = time.time() - start_time
        
        print(f"切换过滤时间: {switch_time:.2f}秒")
        assert switch_time < 3, f"切换过滤太慢: {switch_time:.2f}秒"
        
        print("✓ 性能测试通过")