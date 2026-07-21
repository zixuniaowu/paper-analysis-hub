"""
Pytest 配置 — Playwright + API 动态基线
"""
import pytest
import requests
import time

API_URL = "http://localhost:5002"
BASE_URL = "http://localhost:8080"


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    return {
        **browser_context_args,
        "viewport": {"width": 1920, "height": 1080},
        "locale": "zh-CN",
    }


@pytest.fixture(scope="function")
def page(page):
    page.set_default_timeout(30000)
    page.set_default_navigation_timeout(30000)
    page.on("console", lambda msg: print(f"[Console {msg.type}]: {msg.text}"))
    page.on("pageerror", lambda err: print(f"[Page Error]: {err}"))
    yield page


@pytest.fixture(scope="session")
def base_url():
    return BASE_URL


@pytest.fixture(scope="session")
def api_url():
    return API_URL


@pytest.fixture(autouse=True)
def setup_teardown():
    print("\n[Test Setup] 开始测试...")
    yield
    print("[Test Teardown] 测试结束")
    time.sleep(0.2)


@pytest.fixture(scope="session")
def expected_counts(api_url):
    """从 live API 拉取基线，避免硬编码过期数字"""
    try:
        stats = requests.get(f"{api_url}/api/stats", timeout=10).json()
        high = requests.get(
            f"{api_url}/api/papers?min_score=80&per_page=1", timeout=10
        ).json()
        s_grade = requests.get(
            f"{api_url}/api/papers?min_score=85&per_page=1", timeout=10
        ).json()
        recent30 = requests.get(
            f"{api_url}/api/papers?days=30&min_score=80&per_page=1", timeout=10
        ).json()
        recent30_all = requests.get(
            f"{api_url}/api/papers?days=30&min_score=0&per_page=1", timeout=10
        ).json()
        return {
            "total_papers": stats.get("total", 0),
            "high_score_papers": high.get("total", 0),
            "s_grade_papers": s_grade.get("total", 0),
            "recent_30d": stats.get("freshness", {}).get("recent_30d", 0),
            "recent_30d_high": recent30.get("total", 0),
            "recent_30d_all": recent30_all.get("total", 0),
            "score_80_plus": stats.get("score_80_plus", high.get("total", 0)),
            "with_github": stats.get("with_github", 0),
            "categories": stats.get("categories", {}),
            "freshness": stats.get("freshness", {}),
            "page_size": 50,
        }
    except Exception as e:
        pytest.skip(f"API 不可用 ({api_url}): {e}")
