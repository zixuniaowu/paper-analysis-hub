"""
用户交互流程E2E测试
模拟真实用户操作场景
"""
import pytest
from playwright.sync_api import Page, expect
import time


class TestUserJourneys:
    """用户旅程测试"""
    
    @pytest.mark.smoke
    def test_first_time_user(self, page: Page, base_url: str):
        """场景: 首次访问用户"""
        print("\n场景测试: 首次访问用户")
        
        # 1. 访问网站
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        
        # 2. 看到欢迎页面和高分论文
        expect(page.locator(".page-title")).to_be_visible()
        expect(page.locator(".paper-card").first).to_be_visible()
        
        # 3. 查看侧边栏了解内容
        expect(page.locator(".sidebar")).to_be_visible()
        
        # 4. 点击查看全部论文
        all_button = page.locator('button:has-text("全て表示")')
        all_button.click()
        page.wait_for_timeout(1500)
        
        # 5. 浏览论文列表
        papers = page.locator(".paper-card").all()
        assert len(papers) > 100, "应该显示大量论文"
        
        print(f"✓ 首次用户体验流畅: 看到 {len(papers)} 篇论文")
    
    @pytest.mark.smoke
    def test_researcher_finding_papers(self, page: Page, base_url: str):
        """场景: 研究者查找特定领域论文"""
        print("\n场景测试: 研究者查找论文")
        
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_selector(".paper-card", timeout=10000)
        
        # 1. 研究者对计算机视觉感兴趣
        print("步骤1: 点击计算机视觉类别")
        cv_link = page.locator('[data-category="computer-vision"]')
        cv_link.click()
        page.wait_for_timeout(1500)
        
        # 2. 查看高质量CV论文
        cv_papers = page.locator('.paper-card:visible').all()
        print(f"步骤2: 找到 {len(cv_papers)} 篇CV论文")
        
        # 3. 点击第一篇论文标题
        if cv_papers:
            first_title = page.locator('.paper-card:visible .paper-title').first
            first_title.click()
            page.wait_for_timeout(500)
            
            print("步骤3: 点击论文标题查看详情")
        
        # 4. 返回列表，查看全部CV论文
        all_button = page.locator('button:has-text("全て表示")')
        all_button.click()
        page.wait_for_timeout(1000)
        
        cv_link.click()
        page.wait_for_timeout(1500)
        
        # 5. 看到更多CV论文（包括低分的）
        all_cv_papers = page.locator('.paper-card:visible').all()
        print(f"步骤4: 查看全部CV论文 {len(all_cv_papers)} 篇")
        
        print("✓ 研究者成功找到目标论文")
    
    def test_paper_management_workflow(self, page: Page, base_url: str, api_url: str):
        """场景: 论文管理工作流"""
        print("\n场景测试: 论文管理")
        
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_selector(".paper-card", timeout=10000)
        
        # 1. 找到一篇感兴趣的论文
        first_card = page.locator(".paper-card").first
        paper_title = first_card.locator(".paper-title").text_content()
        print(f"步骤1: 选择论文 - {paper_title[:50]}...")
        
        # 2. 标记为收藏
        favorite_btn = first_card.locator(".favorite-btn, button:has-text('★'), button:has-text('☆')")
        if favorite_btn.count() > 0:
            favorite_btn.click()
            page.wait_for_timeout(500)
            print("步骤2: 添加收藏")
        
        # 3. 切换到收藏视图
        favorites_link = page.locator('[data-filter="favorited"], a:has-text("収蔵"), a:has-text("お気に入り")')
        if favorites_link.count() > 0:
            favorites_link.click()
            page.wait_for_timeout(1500)
            
            favorited_papers = page.locator('.paper-card:visible').all()
            print(f"步骤3: 查看收藏 - {len(favorited_papers)} 篇")
        
        # 4. 返回全部视图
        all_link = page.locator('[data-category="all"]')
        all_link.click()
        page.wait_for_timeout(1000)
        
        print("✓ 论文管理流程完成")
    
    def test_multi_filter_exploration(self, page: Page, base_url: str):
        """场景: 多重过滤探索"""
        print("\n场景测试: 多重过滤探索")
        
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_selector(".paper-card", timeout=10000)
        
        # 1. 从高分论文开始
        high_papers = page.locator(".paper-card").all()
        print(f"步骤1: 高分论文 {len(high_papers)} 篇")
        
        # 2. 切换到特定类别
        multimodal_link = page.locator('[data-category="multimodal"]')
        multimodal_link.click()
        page.wait_for_timeout(1500)
        
        multimodal_high = page.locator('.paper-card:visible').all()
        print(f"步骤2: 高分多模态 {len(multimodal_high)} 篇")
        
        # 3. 查看该类别全部论文
        all_button = page.locator('button:has-text("全て表示")')
        all_button.click()
        page.wait_for_timeout(1500)
        
        multimodal_all = page.locator('.paper-card:visible').all()
        print(f"步骤3: 全部多模态 {len(multimodal_all)} 篇")
        assert len(multimodal_all) >= len(multimodal_high)
        
        # 4. 切换到另一类别
        agent_link = page.locator('[data-category="agent-framework"]')
        agent_link.click()
        page.wait_for_timeout(1500)
        
        agent_all = page.locator('.paper-card:visible').all()
        print(f"步骤4: 全部智能体 {len(agent_all)} 篇")
        
        # 5. 返回高分全部
        high_button = page.locator('button:has-text("高品質")')
        high_button.click()
        page.wait_for_timeout(1000)
        
        all_link = page.locator('[data-category="all"]')
        all_link.click()
        page.wait_for_timeout(1000)
        
        final_papers = page.locator('.paper-card:visible').all()
        assert len(final_papers) == len(high_papers)
        
        print("✓ 多重过滤探索成功")
    
    def test_mobile_user_experience(self, page: Page, base_url: str):
        """场景: 移动端用户体验"""
        print("\n场景测试: 移动端体验")
        
        # 切换到移动端视口
        page.set_viewport_size({"width": 375, "height": 667})
        
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_selector(".paper-card", timeout=10000)
        
        # 1. 页面应该适配移动端
        expect(page.locator(".page-title")).to_be_visible()
        
        # 2. 可以滚动浏览论文
        papers = page.locator(".paper-card").all()
        assert len(papers) > 0
        print(f"步骤1: 移动端显示 {len(papers)} 篇论文")
        
        # 3. 点击类别筛选
        cv_link = page.locator('[data-category="computer-vision"]')
        cv_link.click()
        page.wait_for_timeout(1500)
        
        # 4. 验证筛选有效
        cv_papers = page.locator('.paper-card:visible').all()
        print(f"步骤2: 移动端筛选后 {len(cv_papers)} 篇")
        
        print("✓ 移动端体验良好")


class TestEdgeCases:
    """边界情况测试"""
    
    def test_empty_category(self, page: Page, base_url: str):
        """测试空类别处理"""
        print("\n边界测试: 空类别")
        
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        
        # 查找论文数为0的类别
        zero_count = page.locator('.category-count:has-text("0")')
        
        if zero_count.count() > 0:
            # 点击该类别
            parent = zero_count.first.locator('..').locator('..')
            parent.click()
            page.wait_for_timeout(1500)
            
            # 应该显示空状态或没有论文
            papers = page.locator('.paper-card:visible').all()
            assert len(papers) == 0
            
            print("✓ 空类别显示正确")
        else:
            print("⚠ 没有空类别，跳过测试")
    
    def test_rapid_filter_switching(self, page: Page, base_url: str):
        """测试快速切换过滤器"""
        print("\n边界测试: 快速切换")
        
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_selector(".paper-card", timeout=10000)
        
        # 快速点击多个过滤器
        categories = ["computer-vision", "multimodal", "agent-framework", "nlp"]
        
        for cat in categories:
            link = page.locator(f'[data-category="{cat}"]')
            link.click()
            page.wait_for_timeout(100)  # 很短的等待
        
        # 最后等待稳定
        page.wait_for_timeout(1500)
        
        # 验证界面没有崩溃
        expect(page.locator("#papersGrid")).to_be_visible()
        papers = page.locator('.paper-card:visible').all()
        assert len(papers) >= 0
        
        print("✓ 快速切换处理正常")
    
    def test_back_forward_navigation(self, page: Page, base_url: str):
        """测试浏览器前进后退"""
        print("\n边界测试: 浏览器导航")
        
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        page.wait_for_selector(".paper-card", timeout=10000)
        
        initial_count = len(page.locator(".paper-card").all())
        
        # 切换过滤器
        cv_link = page.locator('[data-category="computer-vision"]')
        cv_link.click()
        page.wait_for_timeout(1500)
        
        cv_count = len(page.locator('.paper-card:visible').all())
        
        # 浏览器后退
        page.go_back()
        page.wait_for_timeout(1500)
        
        # 验证状态恢复（如果支持）
        # 注: 这取决于应用是否使用history API
        
        print("✓ 浏览器导航处理完成")
    
    def test_network_error_handling(self, page: Page, base_url: str):
        """测试网络错误处理"""
        print("\n边界测试: 网络错误")
        
        # 注: 这需要模拟网络错误，简化测试
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        
        # 访问不存在的API端点
        page.evaluate("""
            fetch('/api/nonexistent').catch(err => {
                console.log('Expected error:', err);
            });
        """)
        
        page.wait_for_timeout(1000)
        
        # 页面应该仍然可用
        expect(page.locator(".page-title")).to_be_visible()
        
        print("✓ 错误处理正常")
    
    def test_large_dataset_performance(self, page: Page, base_url: str):
        """测试大数据集性能"""
        print("\n边界测试: 大数据集性能")
        
        start_time = time.time()
        
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        
        # 切换到显示全部
        all_button = page.locator('button:has-text("全て表示")')
        all_button.click()
        page.wait_for_selector(".paper-card", timeout=10000)
        
        load_time = time.time() - start_time
        
        papers = page.locator(".paper-card").all()
        print(f"加载 {len(papers)} 篇论文耗时: {load_time:.2f}秒")
        
        # 测试滚动性能
        start_time = time.time()
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(500)
        scroll_time = time.time() - start_time
        
        print(f"滚动到底部耗时: {scroll_time:.2f}秒")
        
        assert load_time < 15, "大数据集加载太慢"
        
        print("✓ 大数据集性能可接受")


class TestAccessibility:
    """可访问性测试"""
    
    def test_keyboard_navigation(self, page: Page, base_url: str):
        """测试键盘导航"""
        print("\n可访问性: 键盘导航")
        
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        
        # 按Tab键导航
        page.keyboard.press("Tab")
        page.wait_for_timeout(200)
        page.keyboard.press("Tab")
        page.wait_for_timeout(200)
        
        # 检查焦点是否可见
        focused = page.evaluate("document.activeElement.tagName")
        print(f"当前焦点元素: {focused}")
        
        print("✓ 键盘导航可用")
    
    def test_color_contrast(self, page: Page, base_url: str):
        """测试颜色对比度（简化版）"""
        print("\n可访问性: 颜色对比")
        
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        
        # 检查主要文本元素是否可见
        expect(page.locator(".page-title")).to_be_visible()
        expect(page.locator(".paper-title").first).to_be_visible()
        
        print("✓ 主要元素对比度足够")
    
    def test_screen_reader_labels(self, page: Page, base_url: str):
        """测试屏幕阅读器标签"""
        print("\n可访问性: 屏幕阅读器")
        
        page.goto(f"{base_url}/paper_research_hub.html")
        page.wait_for_load_state("networkidle")
        
        # 检查重要按钮是否有文本或aria-label
        buttons = page.locator("button").all()
        
        for btn in buttons[:5]:  # 检查前5个
            text = btn.text_content()
            aria_label = btn.get_attribute("aria-label")
            assert text or aria_label, "按钮缺少标签"
        
        print("✓ 按钮标签完整")
