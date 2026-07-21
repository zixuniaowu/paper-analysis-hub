"""
状态筛选：API + UI E2E（完了列表不能为空当 completed>=1）
"""
import pytest
import requests
from playwright.sync_api import Page, expect


@pytest.mark.api
@pytest.mark.smoke
def test_api_status_completed_returns_papers(api_url):
    stats = requests.get(f"{api_url}/api/stats", timeout=10).json()
    n = stats.get("completed", 0)
    r = requests.get(
        f"{api_url}/api/papers?status=completed&min_score=0&per_page=50",
        timeout=15,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == n
    if n > 0:
        assert data["count"] >= 1
        for p in data["papers"]:
            assert p.get("status") == "completed"
    # 关键：默认雷达条件不应挡住 status 查询（客户端曾用 days+score 再本地过滤）
    r2 = requests.get(
        f"{api_url}/api/papers?status=completed&days=30&min_score=80&per_page=50",
        timeout=15,
    )
    # 可能为 0（完了文较旧），但 total 字段必须一致于交叉筛选
    assert r2.status_code == 200
    print(f"✓ completed total={n}, with radar filters={r2.json()['total']}")


@pytest.mark.api
def test_api_status_todo_count_matches(api_url):
    stats = requests.get(f"{api_url}/api/stats", timeout=10).json()
    r = requests.get(
        f"{api_url}/api/papers?status=todo&min_score=0&per_page=1",
        timeout=15,
    )
    assert r.json()["total"] == stats.get("todo", 0)
    print(f"✓ todo total={stats.get('todo')}")


@pytest.mark.ui
@pytest.mark.smoke
def test_ui_click_completed_shows_cards(page: Page, base_url: str, api_url: str):
    stats = requests.get(f"{api_url}/api/stats", timeout=10).json()
    n_completed = stats.get("completed", 0)

    page.goto(f"{base_url}/paper_research_hub.html")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(2000)

    # 侧栏「完了」
    completed_link = page.locator('a.category-link[data-status="completed"]')
    expect(completed_link).to_be_visible()
    # 侧栏数字应与 API 一致（或加载后）
    page.wait_for_timeout(1500)
    count_text = completed_link.locator(".category-count").inner_text().strip()
    # 允许初始硬编码再被 stats 更新；最终应变为 n_completed
    # 若仍是旧硬编码，点击后列表仍须正确
    completed_link.click()
    page.wait_for_timeout(2500)

    cards = page.locator(".paper-card")
    n_cards = cards.count()
    if n_completed == 0:
        assert n_cards == 0
        print("✓ completed=0, empty list ok")
        return

    assert n_cards >= 1, (
        f"点击完了后应至少 1 张卡片（API completed={n_completed}），实际 {n_cards}。"
        f" 若为 0 说明仍在 client 过滤当前页。"
    )
    # 每张卡状态应为 completed
    for i in range(min(n_cards, 10)):
        st = cards.nth(i).get_attribute("data-status")
        assert st == "completed", f"card {i} status={st}"

    # 副标题应提到状态
    sub = page.locator("#radarSubtitle").inner_text()
    assert "完了" in sub or "completed" in sub or "状态" in sub
    print(f"✓ UI completed filter: {n_cards} cards, subtitle={sub[:80]}")


@pytest.mark.ui
def test_ui_status_count_not_from_dom_only(page: Page, base_url: str, api_url: str):
    """侧栏完了数字应来自 API，不是当前页 DOM 里 data-status=completed 的个数"""
    stats = requests.get(f"{api_url}/api/stats", timeout=10).json()
    page.goto(f"{base_url}/paper_research_hub.html")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(3000)
    text = page.locator('a.category-link[data-status="completed"] .category-count').inner_text().strip()
    assert text == str(stats.get("completed", 0)), (
        f"侧栏完了={text} API={stats.get('completed')}（可能被 updateStatusCounts 用 DOM 覆盖）"
    )
    print(f"✓ sidebar completed count={text}")
