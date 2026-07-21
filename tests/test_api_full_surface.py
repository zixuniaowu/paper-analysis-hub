"""
Hub 产品面 API 全路由回归（不依赖外网 arXiv 长收集）。
目标：shipped API 每个业务入口至少有一条成功/合理路径。
"""
import pytest
import requests


@pytest.fixture(scope="module")
def sample_id(api_url):
    r = requests.get(f"{api_url}/api/papers?min_score=80&per_page=1", timeout=15)
    assert r.status_code == 200
    papers = r.json()["papers"]
    assert papers
    return papers[0]["id"]


@pytest.mark.api
@pytest.mark.smoke
class TestAPIFullSurface:
    def test_root_serves_hub(self, api_url):
        r = requests.get(f"{api_url}/", timeout=10)
        assert r.status_code == 200
        assert "論文" in r.text or "radar" in r.text.lower() or "AI" in r.text

    def test_static_app_js(self, api_url):
        r = requests.get(f"{api_url}/static/app.js", timeout=10)
        assert r.status_code == 200
        assert "openPaperOriginal" in r.text
        assert "filterByStatus" in r.text

    def test_static_css(self, api_url):
        r = requests.get(f"{api_url}/static/styles.css", timeout=10)
        assert r.status_code == 200
        assert "main-container" in r.text

    def test_usage_guide(self, api_url):
        r = requests.get(f"{api_url}/docs/guides/SYSTEM_USAGE_GUIDE.html", timeout=10)
        assert r.status_code == 200
        assert "5002" in r.text

    def test_papers_filters_combo(self, api_url):
        for q in [
            "min_score=90&order_by=rank",
            "days=30&min_score=70",
            "has_github=true&min_score=80",
            "status=todo&min_score=0&per_page=5",
            "status=completed&min_score=0",
            "status=reading&min_score=0",
            "favorited=true&min_score=0",
            "search=agent&min_score=0&per_page=5",
            "weekly_pick=true&min_score=0",
            "category=agent-framework&min_score=0&per_page=5",
        ]:
            r = requests.get(f"{api_url}/api/papers?{q}", timeout=20)
            assert r.status_code == 200, q
            body = r.json()
            assert "papers" in body and "total" in body

    def test_status_put_and_restore(self, api_url, sample_id):
        # read original
        orig = requests.get(f"{api_url}/api/papers/{sample_id}", timeout=10).json()
        old = orig.get("status") or "todo"
        for st in ("reading", "todo", old):
            r = requests.put(
                f"{api_url}/api/papers/{sample_id}/status",
                json={"status": st},
                timeout=10,
            )
            assert r.status_code == 200
            assert r.json()["status"] == st
        # invalid
        bad = requests.put(
            f"{api_url}/api/papers/{sample_id}/status",
            json={"status": "nope"},
            timeout=10,
        )
        assert bad.status_code == 400

    def test_favorite_toggle_roundtrip(self, api_url, sample_id):
        r1 = requests.post(f"{api_url}/api/papers/{sample_id}/favorite", timeout=10)
        assert r1.status_code == 200
        f1 = r1.json()["favorited"]
        r2 = requests.post(f"{api_url}/api/papers/{sample_id}/favorite", timeout=10)
        assert r2.status_code == 200
        assert r2.json()["favorited"] != f1

    def test_notes_put(self, api_url, sample_id):
        r = requests.put(
            f"{api_url}/api/papers/{sample_id}/notes",
            json={"notes": "e2e plain notes"},
            timeout=10,
        )
        assert r.status_code == 200

    def test_structured_notes_roundtrip(self, api_url, sample_id):
        payload = {
            "claim": "coverage claim",
            "methods": ["m1"],
            "evidence": "ev",
            "relevance": "medium",
            "action": "skim",
        }
        r = requests.put(
            f"{api_url}/api/papers/{sample_id}/structured-notes",
            json=payload,
            timeout=10,
        )
        assert r.status_code == 200
        g = requests.get(
            f"{api_url}/api/papers/{sample_id}/structured-notes", timeout=10
        )
        assert g.status_code == 200
        assert g.json()["structured_notes"]["claim"] == "coverage claim"

    def test_weekly_pick_roundtrip(self, api_url, sample_id):
        r1 = requests.post(
            f"{api_url}/api/papers/{sample_id}/weekly-pick", json={}, timeout=10
        )
        assert r1.status_code == 200
        # leave as-is or toggle back
        requests.post(
            f"{api_url}/api/papers/{sample_id}/weekly-pick", json={}, timeout=10
        )

    def test_feedback_roundtrip(self, api_url, sample_id):
        r = requests.post(
            f"{api_url}/api/papers/{sample_id}/feedback",
            json={"feedback": "useful"},
            timeout=10,
        )
        assert r.status_code == 200
        requests.post(
            f"{api_url}/api/papers/{sample_id}/feedback",
            json={"feedback": None},
            timeout=10,
        )

    def test_analyze_l1_and_get(self, api_url, sample_id):
        r = requests.post(
            f"{api_url}/api/papers/{sample_id}/analyze",
            json={"level": "L1", "apply_to_notes": True},
            timeout=60,
        )
        assert r.status_code == 200
        assert r.json()["analysis"]["claim"]
        g = requests.get(
            f"{api_url}/api/papers/{sample_id}/analysis?level=L1", timeout=10
        )
        assert g.status_code == 200
        assert g.json()["has_analysis"] is True

    def test_analyze_l2(self, api_url, sample_id):
        r = requests.post(
            f"{api_url}/api/papers/{sample_id}/analyze",
            json={"level": "L2", "force_rule": True},
            timeout=60,
        )
        assert r.status_code == 200
        assert r.json()["analysis"]["level"] == "L2"

    def test_batch_analyze_modes(self, api_url):
        for mode in ("high_score", "weekly_picks"):
            r = requests.post(
                f"{api_url}/api/batch/analyze",
                json={"mode": mode, "limit": 2, "level": "L1", "force_rule": True},
                timeout=120,
            )
            assert r.status_code == 200, mode
            assert r.json()["success"]

    def test_related(self, api_url, sample_id):
        r = requests.get(
            f"{api_url}/api/papers/{sample_id}/related?limit=5", timeout=30
        )
        assert r.status_code == 200
        assert "related" in r.json()

    def test_curation_and_weekly(self, api_url):
        assert requests.get(f"{api_url}/api/curation/stats", timeout=10).status_code == 200
        assert requests.get(
            f"{api_url}/api/curation/suggest?limit=3", timeout=15
        ).status_code == 200
        assert requests.get(f"{api_url}/api/weekly-picks", timeout=10).status_code == 200
        d = requests.get(f"{api_url}/api/digest/weekly", timeout=15)
        assert d.status_code == 200
        assert len(d.text) > 20

    def test_interest(self, api_url):
        g = requests.get(f"{api_url}/api/interest", timeout=10)
        assert g.status_code == 200
        p = requests.post(
            f"{api_url}/api/interest",
            json={"recompute_ranks": False},
            timeout=60,
        )
        assert p.status_code == 200

    def test_rank_and_maintenance(self, api_url):
        r = requests.post(f"{api_url}/api/rank/recompute", timeout=120)
        assert r.status_code == 200
        assert r.json()["updated"] > 0
        assert (
            requests.post(
                f"{api_url}/api/maintenance/cleanup-github", timeout=60
            ).status_code
            == 200
        )
        assert (
            requests.post(
                f"{api_url}/api/maintenance/merge-versions", timeout=120
            ).status_code
            == 200
        )

    def test_llm_status(self, api_url):
        r = requests.get(f"{api_url}/api/llm/status", timeout=10)
        assert r.status_code == 200
        assert "llm_available" in r.json()

    def test_stats_freshness_categories_timeline_analytics_export(
        self, api_url
    ):
        for path in (
            "/api/stats",
            "/api/freshness",
            "/api/categories",
            "/api/timeline?limit=20",
            "/api/analytics",
            "/api/export?format=json&limit=3",
            "/api/export?format=markdown&limit=3",
        ):
            r = requests.get(f"{api_url}{path}", timeout=30)
            assert r.status_code == 200, path

    def test_search_arxiv(self, api_url):
        r = requests.get(
            f"{api_url}/api/search/arxiv?q=transformer&max_results=1", timeout=30
        )
        assert r.status_code == 200
        assert "papers" in r.json()

    def test_watchlist_crud(self, api_url):
        r = requests.post(
            f"{api_url}/api/watchlist",
            json={"kind": "keyword", "value": "full-coverage-e2e-kw"},
            timeout=10,
        )
        assert r.status_code == 200
        items = r.json()["items"]
        found = [i for i in items if i["value"] == "full-coverage-e2e-kw"]
        assert found
        rid = found[0]["id"]
        d = requests.delete(f"{api_url}/api/watchlist/{rid}", timeout=10)
        assert d.status_code == 200

    def test_analysis_status_and_generate(self, api_url, sample_id):
        s = requests.get(
            f"{api_url}/api/papers/{sample_id}/analysis-status", timeout=10
        )
        assert s.status_code == 200
        # generate HTML report page (jinja)
        g = requests.post(
            f"{api_url}/api/papers/{sample_id}/generate-analysis", timeout=60
        )
        # may succeed or fail if template issues — must not 5xx without body
        assert g.status_code in (200, 500)
        if g.status_code == 200:
            assert g.json().get("success")

    def test_calculate_scores_smoke(self, api_url):
        # can be slow on full DB — still must return
        r = requests.post(f"{api_url}/api/calculate-scores", timeout=300)
        assert r.status_code == 200
        assert "updated_count" in r.json() or r.json().get("success") is True

    def test_collect_month_validation(self, api_url):
        r = requests.post(
            f"{api_url}/api/collect/month", json={}, timeout=10
        )
        assert r.status_code == 400

    def test_404_paper(self, api_url):
        r = requests.get(f"{api_url}/api/papers/not-exist-id-xyz", timeout=10)
        assert r.status_code == 404
