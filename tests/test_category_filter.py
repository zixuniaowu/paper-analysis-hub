"""
类别侧栏：数字 = 全库该类总数；点击后列表 total 必须对齐（不能叠近30天×80+）
"""
import pytest
import requests
from playwright.sync_api import Page, expect


@pytest.mark.api
@pytest.mark.smoke
def test_api_agent_category_full_count(api_url):
    stats = requests.get(f"{api_url}/api/stats", timeout=10).json()
    n_agent = stats.get("categories", {}).get("agent-framework", 0)
    assert n_agent > 100, f"agent-framework 全库应很多，got {n_agent}"

    r_full = requests.get(
        f"{api_url}/api/papers?category=agent-framework&min_score=0&per_page=1",
        timeout=15,
    )
    assert r_full.status_code == 200
    assert r_full.json()["total"] == n_agent

    r_radar = requests.get(
        f"{api_url}/api/papers?category=agent-framework&days=30&min_score=80&per_page=1",
        timeout=15,
    )
    n_radar = r_radar.json()["total"]
    # 文档化：雷达条件会远小于全库
    assert n_radar < n_agent
    print(f"✓ agent full={n_agent} radar30/80={n_radar}")


@pytest.mark.ui
@pytest.mark.smoke
def test_ui_click_agent_shows_full_category_total(page: Page, base_url: str, api_url: str):
    n_agent = requests.get(f"{api_url}/api/stats", timeout=10).json()["categories"][
        "agent-framework"
    ]

    page.goto(f"{base_url}/paper_research_hub.html")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(2500)

    # 默认雷达可能只有几篇
    page.locator('a.category-link[data-category="agent-framework"]').click()
    page.wait_for_timeout(2500)

    sub = page.locator("#radarSubtitle").inner_text()
    # 副标题应显示共 N 篇，接近全库 agent 数
    assert "共" in sub and str(n_agent) in sub or f"共 {n_agent}" in sub or (
        f"共 {n_agent} 篇" in sub
    ), f"副标题应含全库 agent 数 {n_agent}，实际: {sub}"

    cards = page.locator(".paper-card").count()
    # 分页 50，至少应接近 min(50, n_agent)
    assert cards >= min(50, n_agent, 10), (
        f"点エージェント后首屏应有多张卡（全库{n_agent}），实际{cards}。"
        f" 若≈3 说明仍叠了近30天×80+。"
    )
    # 当前显示中
    disp = page.locator("#currentDisplayCount").inner_text().strip()
    assert disp == str(n_agent), (
        f"現在表示中 应为 {n_agent}，实际 {disp}"
    )
    print(f"✓ UI agent category: subtitle={sub[:100]} cards={cards} display={disp}")


@pytest.mark.ui
def test_ui_github_sidebar_matches_api_total(page: Page, base_url: str, api_url: str):
    n_gh = requests.get(f"{api_url}/api/stats", timeout=10).json().get("with_github", 0)
    page.goto(f"{base_url}/paper_research_hub.html")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(2000)
    page.locator('a.category-link[data-special="github"]').click()
    page.wait_for_timeout(2500)
    sub = page.locator("#radarSubtitle").inner_text()
    assert str(n_gh) in sub or page.locator("#currentDisplayCount").inner_text().strip() == str(
        n_gh
    ), f"GitHub 筛选 total 应对齐 {n_gh}, sub={sub}"
    assert page.locator(".paper-card").count() >= 1
    print(f"✓ github filter total~{n_gh}")
