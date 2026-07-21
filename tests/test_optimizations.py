"""无 Key 优化项：GitHub 清洗、rank 批量、arXiv id 规范化"""
import time

import pytest
import requests

from database import DatabaseManager


def test_sanitize_github_url():
    assert DatabaseManager.sanitize_github_url(
        "https://github.com/foo/bar."
    ) == "https://github.com/foo/bar"
    assert DatabaseManager.sanitize_github_url(
        "https://github.com/foo/bar),"
    ) == "https://github.com/foo/bar"
    assert DatabaseManager.normalize_arxiv_id("2501.01234v2") == "2501.01234"
    print("✓ sanitize helpers")


@pytest.mark.api
def test_cleanup_github_endpoint(api_url):
    r = requests.post(f"{api_url}/api/maintenance/cleanup-github", timeout=60)
    assert r.status_code == 200
    data = r.json()
    assert data["success"]
    print(f"✓ cleanup github updated={data.get('updated')}")


@pytest.mark.api
def test_rank_recompute_is_reasonably_fast(api_url):
    t0 = time.time()
    r = requests.post(f"{api_url}/api/rank/recompute", timeout=180)
    elapsed = time.time() - t0
    assert r.status_code == 200
    assert r.json()["updated"] > 1000
    # 批量实现应明显快于逐条（经验：全库 < 90s；宽松断言）
    assert elapsed < 120, f"recompute too slow: {elapsed:.1f}s"
    print(f"✓ rank recompute {r.json()['updated']} in {elapsed:.1f}s")


@pytest.mark.api
def test_timeline_has_default_limit(api_url):
    r = requests.get(f"{api_url}/api/timeline", timeout=30)
    assert r.status_code == 200
    data = r.json()
    total_papers = sum(m.get("count", 0) for m in data)
    assert total_papers <= 2000
    print(f"✓ timeline papers capped ~{total_papers}")
