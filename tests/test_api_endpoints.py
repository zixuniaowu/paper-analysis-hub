"""
API端点完整测试套件
测试所有API接口的功能和边界条件
"""
import pytest
import requests
import json


class TestAPIEndpoints:
    """API端点测试"""
    
    def test_get_all_papers(self, api_url: str):
        """测试获取所有论文"""
        print("\n测试: GET /api/papers")
        
        response = requests.get(f"{api_url}/api/papers")
        assert response.status_code == 200
        
        data = response.json()
        assert "papers" in data
        assert "count" in data
        assert data["count"] == len(data["papers"])
        
        print(f"✓ 成功获取 {data['count']} 篇论文")
    
    def test_filter_by_score(self, api_url: str):
        """测试按分数过滤"""
        print("\n测试: 分数过滤")
        
        # 测试min_score=80
        response = requests.get(f"{api_url}/api/papers?min_score=80")
        assert response.status_code == 200
        
        data = response.json()
        for paper in data["papers"]:
            assert paper.get("score", 0) >= 80
        
        print(f"✓ 80分以上: {data['count']} 篇")
        
        # 测试min_score=85
        response = requests.get(f"{api_url}/api/papers?min_score=85")
        data = response.json()
        for paper in data["papers"]:
            assert paper.get("score", 0) >= 85
        
        print(f"✓ 85分以上: {data['count']} 篇")
    
    def test_filter_by_category(self, api_url: str):
        """测试按类别过滤"""
        print("\n测试: 类别过滤")
        
        categories = ["agent-framework", "computer-vision", "multimodal"]
        
        for cat in categories:
            response = requests.get(f"{api_url}/api/papers?category={cat}")
            assert response.status_code == 200
            
            data = response.json()
            for paper in data["papers"]:
                assert paper.get("primary_category") == cat
            
            print(f"✓ {cat}: {data['count']} 篇")
    
    def test_filter_by_status(self, api_url: str):
        """测试按状态过滤"""
        print("\n测试: 状态过滤")
        
        statuses = ["todo", "reading", "completed"]
        
        for status in statuses:
            response = requests.get(f"{api_url}/api/papers?status={status}")
            assert response.status_code == 200
            
            data = response.json()
            for paper in data["papers"]:
                assert paper.get("status") == status
            
            print(f"✓ {status}: {data['count']} 篇")
    
    def test_filter_favorited(self, api_url: str):
        """测试收藏过滤"""
        print("\n测试: 收藏过滤")
        
        response = requests.get(f"{api_url}/api/papers?favorited=true")
        assert response.status_code == 200
        
        data = response.json()
        for paper in data["papers"]:
            assert paper.get("is_favorite") or paper.get("favorited")
        
        print(f"✓ 收藏论文: {data['count']} 篇")
    
    def test_combined_filters(self, api_url: str):
        """测试组合过滤"""
        print("\n测试: 组合过滤")
        
        # 高分+特定类别
        response = requests.get(
            f"{api_url}/api/papers?min_score=80&category=agent-framework"
        )
        assert response.status_code == 200
        
        data = response.json()
        for paper in data["papers"]:
            assert paper.get("score", 0) >= 80
            assert paper.get("primary_category") == "agent-framework"
        
        print(f"✓ 高分智能体论文: {data['count']} 篇")
    
    def test_get_single_paper(self, api_url: str):
        """测试获取单篇论文"""
        print("\n测试: GET /api/papers/<id>")
        
        # 先获取一篇论文ID
        response = requests.get(f"{api_url}/api/papers?min_score=80")
        papers = response.json()["papers"]
        
        if papers:
            paper_id = papers[0]["id"]
            
            # 获取单篇论文
            response = requests.get(f"{api_url}/api/papers/{paper_id}")
            assert response.status_code == 200
            
            paper = response.json()
            assert paper["id"] == paper_id
            
            print(f"✓ 成功获取论文: {paper['title'][:50]}...")
    
    def test_update_paper_status(self, api_url: str):
        """测试更新论文状态"""
        print("\n测试: PUT /api/papers/<id>/status")
        
        # 获取一篇论文
        response = requests.get(f"{api_url}/api/papers?min_score=80")
        papers = response.json()["papers"]
        
        if papers:
            paper_id = papers[0]["id"]
            original_status = papers[0].get("status", "todo")
            
            # 更新状态
            new_status = "reading" if original_status != "reading" else "todo"
            response = requests.put(
                f"{api_url}/api/papers/{paper_id}/status",
                json={"status": new_status}
            )
            assert response.status_code == 200
            
            # 验证更新
            response = requests.get(f"{api_url}/api/papers/{paper_id}")
            paper = response.json()
            assert paper["status"] == new_status
            
            # 恢复原状态
            requests.put(
                f"{api_url}/api/papers/{paper_id}/status",
                json={"status": original_status}
            )
            
            print(f"✓ 状态更新成功: {original_status} -> {new_status}")
    
    def test_toggle_favorite(self, api_url: str):
        """测试收藏功能"""
        print("\n测试: PUT /api/papers/<id>/favorite")
        
        # 获取一篇论文
        response = requests.get(f"{api_url}/api/papers?min_score=80")
        papers = response.json()["papers"]
        
        if papers:
            paper_id = papers[0]["id"]
            original_fav = papers[0].get("is_favorite", False) or papers[0].get("favorited", False)
            
            # 切换收藏
            response = requests.put(f"{api_url}/api/papers/{paper_id}/favorite")
            assert response.status_code == 200
            
            # 验证更新
            response = requests.get(f"{api_url}/api/papers/{paper_id}")
            paper = response.json()
            new_fav = paper.get("is_favorite", False) or paper.get("favorited", False)
            assert new_fav != original_fav
            
            # 恢复原状态
            requests.put(f"{api_url}/api/papers/{paper_id}/favorite")
            
            print(f"✓ 收藏切换成功: {original_fav} -> {new_fav}")
    
    def test_get_categories(self, api_url: str):
        """测试获取类别统计"""
        print("\n测试: GET /api/categories")
        
        response = requests.get(f"{api_url}/api/categories")
        assert response.status_code == 200
        
        data = response.json()
        assert "categories" in data
        assert len(data["categories"]) > 0
        
        # 验证类别结构
        for cat in data["categories"]:
            assert "name" in cat
            assert "count" in cat
            assert cat["count"] >= 0
        
        print(f"✓ 获取到 {len(data['categories'])} 个类别")
    
    def test_get_statistics(self, api_url: str):
        """测试获取统计信息"""
        print("\n测试: GET /api/statistics")
        
        response = requests.get(f"{api_url}/api/statistics")
        assert response.status_code == 200
        
        data = response.json()
        assert "total" in data
        assert "by_status" in data
        assert "by_category" in data
        assert "by_score" in data
        
        print(f"✓ 统计信息完整: 总计 {data['total']} 篇")
    
    def test_invalid_paper_id(self, api_url: str):
        """测试无效论文ID"""
        print("\n测试: 无效论文ID")
        
        response = requests.get(f"{api_url}/api/papers/nonexistent-id-12345")
        assert response.status_code == 404
        
        print("✓ 正确返回404")
    
    def test_invalid_status_value(self, api_url: str):
        """测试无效状态值"""
        print("\n测试: 无效状态值")
        
        # 获取一篇论文
        response = requests.get(f"{api_url}/api/papers?min_score=80")
        papers = response.json()["papers"]
        
        if papers:
            paper_id = papers[0]["id"]
            
            # 尝试设置无效状态
            response = requests.put(
                f"{api_url}/api/papers/{paper_id}/status",
                json={"status": "invalid_status"}
            )
            assert response.status_code == 400
            
            print("✓ 正确拒绝无效状态")
    
    def test_pagination(self, api_url: str):
        """测试分页功能（如果支持）"""
        print("\n测试: 分页")
        
        # 测试limit参数
        response = requests.get(f"{api_url}/api/papers?limit=10")
        
        if response.status_code == 200:
            data = response.json()
            assert len(data["papers"]) <= 10
            print(f"✓ 分页功能正常: 返回 {len(data['papers'])} 篇")
        else:
            print("⚠ 暂不支持分页")
    
    def test_api_response_time(self, api_url: str):
        """测试API响应时间"""
        print("\n测试: API响应时间")
        
        import time
        
        start = time.time()
        response = requests.get(f"{api_url}/api/papers?min_score=80")
        elapsed = time.time() - start
        
        assert response.status_code == 200
        assert elapsed < 2.0, f"API响应太慢: {elapsed:.2f}秒"
        
        print(f"✓ API响应时间: {elapsed:.3f}秒")


class TestDataIntegrity:
    """数据完整性测试"""
    
    def test_paper_required_fields(self, api_url: str):
        """测试论文必需字段"""
        print("\n测试: 论文数据结构")
        
        response = requests.get(f"{api_url}/api/papers?min_score=80")
        papers = response.json()["papers"]
        
        required_fields = ["id", "title", "published", "primary_category"]
        
        for paper in papers[:5]:  # 检查前5篇
            for field in required_fields:
                assert field in paper, f"缺少必需字段: {field}"
        
        print(f"✓ 数据结构完整，检查了 {min(5, len(papers))} 篇论文")
    
    def test_score_validity(self, api_url: str):
        """测试分数有效性"""
        print("\n测试: 分数有效性")
        
        response = requests.get(f"{api_url}/api/papers")
        papers = response.json()["papers"]
        
        for paper in papers:
            if "score" in paper:
                score = paper["score"]
                assert 0 <= score <= 100, f"分数超出范围: {score}"
        
        print("✓ 所有分数在有效范围内")
    
    def test_date_format(self, api_url: str):
        """测试日期格式"""
        print("\n测试: 日期格式")
        
        response = requests.get(f"{api_url}/api/papers?min_score=80")
        papers = response.json()["papers"]
        
        from datetime import datetime
        
        for paper in papers[:5]:
            if "published" in paper:
                try:
                    # 尝试解析日期
                    datetime.fromisoformat(paper["published"].replace("Z", "+00:00"))
                except ValueError:
                    pytest.fail(f"日期格式无效: {paper['published']}")
        
        print("✓ 日期格式正确")
    
    def test_category_consistency(self, api_url: str):
        """测试类别一致性"""
        print("\n测试: 类别一致性")
        
        # 获取类别列表
        response = requests.get(f"{api_url}/api/categories")
        valid_categories = {cat["name"] for cat in response.json()["categories"]}
        
        # 检查论文类别
        response = requests.get(f"{api_url}/api/papers")
        papers = response.json()["papers"]
        
        for paper in papers:
            if "primary_category" in paper:
                category = paper["primary_category"]
                assert category in valid_categories, f"无效类别: {category}"
        
        print("✓ 所有类别有效")
