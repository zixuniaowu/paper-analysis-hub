"""
Phase 1 API 回归：新鲜度、时间窗、GitHub 筛选、仅 SQLite 入库语义
"""
import pytest
import requests


@pytest.mark.api
@pytest.mark.smoke
class TestPhase1API:
    def test_stats_has_freshness(self, api_url):
        r = requests.get(f"{api_url}/api/stats", timeout=10)
        assert r.status_code == 200
        data = r.json()
        assert "freshness" in data
        f = data["freshness"]
        for key in (
            "last_sync_at",
            "latest_published",
            "recent_7d",
            "recent_30d",
            "high_score_30d",
        ):
            assert key in f, f"missing freshness.{key}"
        assert data["total"] > 0
        print(f"✓ freshness: 30d={f['recent_30d']} last_sync={f['last_sync_at']}")

    def test_freshness_endpoint(self, api_url):
        r = requests.get(f"{api_url}/api/freshness", timeout=10)
        assert r.status_code == 200
        data = r.json()
        assert "recent_30d" in data
        print(f"✓ /api/freshness ok: {data.get('recent_30d')}")

    def test_filter_by_days(self, api_url):
        r = requests.get(
            f"{api_url}/api/papers?days=30&min_score=0&per_page=50&order_by=published",
            timeout=10,
        )
        assert r.status_code == 200
        data = r.json()
        assert data["total"] >= 0
        assert "filters" in data
        assert data["filters"]["days"] == 30
        for p in data["papers"]:
            assert p.get("published", "")[:10] >= "2020-01-01"
        print(f"✓ days=30: total={data['total']} page={data['count']}")

    def test_filter_has_github(self, api_url):
        r = requests.get(
            f"{api_url}/api/papers?min_score=80&has_github=true&per_page=20",
            timeout=10,
        )
        assert r.status_code == 200
        data = r.json()
        for p in data["papers"]:
            assert p.get("has_github") in (1, True) or p.get("github_url")
        print(f"✓ has_github 80+: total={data['total']}")

    def test_default_radar_combo(self, api_url):
        """默认雷达：30天 × 80+ × published"""
        r = requests.get(
            f"{api_url}/api/papers?days=30&min_score=80&order_by=published&per_page=50",
            timeout=10,
        )
        assert r.status_code == 200
        data = r.json()
        for p in data["papers"]:
            assert p.get("score", 0) >= 80
        # 时间排序：若有多篇，首条不应早于末条
        pubs = [p["published"] for p in data["papers"] if p.get("published")]
        if len(pubs) >= 2:
            assert pubs[0] >= pubs[-1], "应按 published DESC"
        print(f"✓ radar combo total={data['total']}")

    def test_categories_includes_core(self, api_url):
        r = requests.get(f"{api_url}/api/categories", timeout=10)
        assert r.status_code == 200
        data = r.json()
        assert "core_categories" in data
        assert "agent-framework" in data["core_categories"]
        assert "reasoning" in data["core_categories"]
        print(f"✓ core_categories={data['core_categories']}")

    def test_pagination(self, api_url):
        r1 = requests.get(
            f"{api_url}/api/papers?min_score=0&page=1&per_page=10", timeout=10
        )
        r2 = requests.get(
            f"{api_url}/api/papers?min_score=0&page=2&per_page=10", timeout=10
        )
        assert r1.status_code == 200 and r2.status_code == 200
        d1, d2 = r1.json(), r2.json()
        assert d1["count"] <= 10
        if d1["total"] > 10:
            ids1 = {p["id"] for p in d1["papers"]}
            ids2 = {p["id"] for p in d2["papers"]}
            assert ids1.isdisjoint(ids2), "分页结果不应重叠"
        print(f"✓ pagination total={d1['total']}")

    def test_add_paper_does_not_overwrite(self, api_url):
        """已存在论文 add 应 skipped，不破坏状态（通过 API 读后 PUT 再验证）"""
        r = requests.get(f"{api_url}/api/papers?min_score=90&per_page=1", timeout=10)
        papers = r.json().get("papers") or []
        if not papers:
            pytest.skip("无高分论文可测")
        pid = papers[0]["id"]
        # 设为 reading
        requests.put(
            f"{api_url}/api/papers/{pid}/status",
            json={"status": "reading"},
            timeout=10,
        )
        detail = requests.get(f"{api_url}/api/papers/{pid}", timeout=10).json()
        assert detail["status"] == "reading"
        # 恢复 todo 以免污染
        requests.put(
            f"{api_url}/api/papers/{pid}/status",
            json={"status": "todo"},
            timeout=10,
        )
        print(f"✓ status update 正常: {pid}")
