"""
API 端点测试（对齐当前 SQLite API）
"""
import pytest
import requests


class TestAPIEndpoints:
    def test_get_all_papers(self, api_url: str):
        response = requests.get(f"{api_url}/api/papers?per_page=50", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "papers" in data
        assert "count" in data
        assert "total" in data
        assert data["count"] == len(data["papers"])
        assert data["count"] <= 50
        print(f"✓ 获取 {data['count']}/{data['total']} 篇")

    def test_filter_by_score(self, api_url: str):
        for score in (80, 85):
            response = requests.get(
                f"{api_url}/api/papers?min_score={score}&per_page=50", timeout=10
            )
            assert response.status_code == 200
            data = response.json()
            for paper in data["papers"]:
                assert paper.get("score", 0) >= score
            print(f"✓ {score}+ : total={data['total']}")

    def test_filter_by_category(self, api_url: str):
        for cat in ("agent-framework", "computer-vision", "multimodal"):
            response = requests.get(
                f"{api_url}/api/papers?category={cat}&per_page=20", timeout=10
            )
            assert response.status_code == 200
            data = response.json()
            for paper in data["papers"]:
                assert paper.get("primary_category") == cat
            print(f"✓ {cat}: total={data['total']}")

    def test_filter_by_status(self, api_url: str):
        for status in ("todo", "reading", "completed"):
            response = requests.get(
                f"{api_url}/api/papers?status={status}&per_page=20", timeout=10
            )
            assert response.status_code == 200
            data = response.json()
            for paper in data["papers"]:
                assert paper.get("status") == status
            print(f"✓ {status}: total={data['total']}")

    def test_filter_favorited(self, api_url: str):
        response = requests.get(
            f"{api_url}/api/papers?favorited=true&per_page=50", timeout=10
        )
        assert response.status_code == 200
        data = response.json()
        for paper in data["papers"]:
            assert paper.get("is_favorite") in (1, True) or paper.get("favorited")
        print(f"✓ 收藏: total={data['total']}")

    def test_combined_filters(self, api_url: str):
        response = requests.get(
            f"{api_url}/api/papers?min_score=80&category=agent-framework&per_page=20",
            timeout=10,
        )
        assert response.status_code == 200
        data = response.json()
        for paper in data["papers"]:
            assert paper.get("score", 0) >= 80
            assert paper.get("primary_category") == "agent-framework"
        print(f"✓ 高分 agent: total={data['total']}")

    def test_get_single_paper(self, api_url: str):
        response = requests.get(
            f"{api_url}/api/papers?min_score=80&per_page=1", timeout=10
        )
        papers = response.json()["papers"]
        assert papers, "应至少有一篇高分论文"
        paper_id = papers[0]["id"]
        response = requests.get(f"{api_url}/api/papers/{paper_id}", timeout=10)
        assert response.status_code == 200
        assert response.json()["id"] == paper_id
        print(f"✓ 单篇: {paper_id}")

    def test_update_paper_status(self, api_url: str):
        response = requests.get(
            f"{api_url}/api/papers?min_score=80&per_page=1", timeout=10
        )
        papers = response.json()["papers"]
        assert papers
        paper_id = papers[0]["id"]
        original = papers[0].get("status", "todo")
        new_status = "reading" if original != "reading" else "todo"
        response = requests.put(
            f"{api_url}/api/papers/{paper_id}/status",
            json={"status": new_status},
            timeout=10,
        )
        assert response.status_code == 200
        # restore
        requests.put(
            f"{api_url}/api/papers/{paper_id}/status",
            json={"status": original},
            timeout=10,
        )
        print(f"✓ 状态切换 {original} -> {new_status} -> {original}")

    def test_toggle_favorite(self, api_url: str):
        response = requests.get(
            f"{api_url}/api/papers?min_score=80&per_page=1", timeout=10
        )
        papers = response.json()["papers"]
        assert papers
        paper_id = papers[0]["id"]
        r1 = requests.post(f"{api_url}/api/papers/{paper_id}/favorite", timeout=10)
        assert r1.status_code == 200
        fav1 = r1.json().get("favorited")
        r2 = requests.post(f"{api_url}/api/papers/{paper_id}/favorite", timeout=10)
        assert r2.status_code == 200
        fav2 = r2.json().get("favorited")
        assert fav1 != fav2
        print(f"✓ 收藏切换 {fav1} -> {fav2}")

    def test_stats_endpoint(self, api_url: str):
        response = requests.get(f"{api_url}/api/stats", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "total" in data
        assert "categories" in data
        assert data["total"] > 0
        print(f"✓ stats total={data['total']}")

    def test_invalid_paper_id(self, api_url: str):
        response = requests.get(f"{api_url}/api/papers/not-a-real-id-xyz", timeout=10)
        assert response.status_code == 404

    def test_invalid_status(self, api_url: str):
        response = requests.get(
            f"{api_url}/api/papers?min_score=80&per_page=1", timeout=10
        )
        papers = response.json()["papers"]
        if not papers:
            pytest.skip("no papers")
        pid = papers[0]["id"]
        response = requests.put(
            f"{api_url}/api/papers/{pid}/status",
            json={"status": "invalid_status"},
            timeout=10,
        )
        assert response.status_code == 400
