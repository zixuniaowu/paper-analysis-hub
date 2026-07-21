"""
Phase 2–6 API / 数据层测试
"""
import pytest
import requests


@pytest.mark.api
@pytest.mark.smoke
class TestPhase2to6:
    def test_rank_recompute(self, api_url):
        r = requests.post(f"{api_url}/api/rank/recompute", timeout=120)
        assert r.status_code == 200
        data = r.json()
        assert data.get("success")
        assert data.get("updated", 0) > 0
        print(f"✓ rank recompute: {data['updated']}")

    def test_order_by_rank(self, api_url):
        r = requests.get(
            f"{api_url}/api/papers?min_score=70&order_by=rank&per_page=5",
            timeout=15,
        )
        assert r.status_code == 200
        papers = r.json()["papers"]
        assert papers
        scores = [p.get("rank_score") or 0 for p in papers]
        assert scores == sorted(scores, reverse=True)
        print(f"✓ rank order: {scores[:3]}")

    def test_weekly_pick_and_notes(self, api_url):
        r = requests.get(
            f"{api_url}/api/papers?min_score=90&per_page=1&order_by=rank",
            timeout=15,
        )
        papers = r.json()["papers"]
        assert papers
        pid = papers[0]["id"]

        r1 = requests.post(f"{api_url}/api/papers/{pid}/weekly-pick", json={}, timeout=10)
        assert r1.status_code == 200
        assert r1.json()["is_weekly_pick"] is True

        notes = {
            "claim": "E2E test claim",
            "methods": ["test"],
            "evidence": "unit test",
            "relevance": "high",
            "action": "follow",
        }
        r2 = requests.put(
            f"{api_url}/api/papers/{pid}/structured-notes",
            json=notes,
            timeout=10,
        )
        assert r2.status_code == 200

        r3 = requests.post(
            f"{api_url}/api/papers/{pid}/feedback",
            json={"feedback": "useful"},
            timeout=10,
        )
        assert r3.status_code == 200

        picks = requests.get(f"{api_url}/api/weekly-picks", timeout=10).json()
        assert picks["count"] >= 1
        ids = {p["id"] for p in picks["papers"]}
        assert pid in ids

        # cleanup pick toggle
        requests.post(f"{api_url}/api/papers/{pid}/weekly-pick", json={}, timeout=10)
        requests.post(
            f"{api_url}/api/papers/{pid}/feedback",
            json={"feedback": None},
            timeout=10,
        )
        print(f"✓ weekly pick + notes on {pid}")

    def test_l1_analyze(self, api_url):
        r = requests.get(
            f"{api_url}/api/papers?min_score=90&per_page=1", timeout=15
        )
        pid = r.json()["papers"][0]["id"]
        r2 = requests.post(
            f"{api_url}/api/papers/{pid}/analyze",
            json={"level": "L1"},
            timeout=30,
        )
        assert r2.status_code == 200
        data = r2.json()
        assert data["success"]
        assert data["analysis"].get("claim")
        assert data["analysis"].get("source") in ("rule", "llm")
        r3 = requests.get(
            f"{api_url}/api/papers/{pid}/analysis?level=L1", timeout=10
        )
        assert r3.status_code == 200
        print(f"✓ L1 analysis source={data['analysis']['source']}")

    def test_curation_suggest(self, api_url):
        r = requests.get(f"{api_url}/api/curation/suggest?limit=5", timeout=15)
        assert r.status_code == 200
        c = r.json()["candidates"]
        assert len(c) >= 1
        print(f"✓ suggest {len(c)}")

    def test_weekly_digest_md(self, api_url):
        r = requests.get(f"{api_url}/api/digest/weekly", timeout=15)
        assert r.status_code == 200
        assert "本周" in r.text or "AI" in r.text
        print("✓ digest markdown")

    def test_watchlist(self, api_url):
        r = requests.post(
            f"{api_url}/api/watchlist",
            json={"kind": "keyword", "value": "agentic-rag-e2e-test"},
            timeout=10,
        )
        assert r.status_code == 200
        items = r.json()["items"]
        found = [i for i in items if i["value"] == "agentic-rag-e2e-test"]
        assert found
        rid = found[0]["id"]
        d = requests.delete(f"{api_url}/api/watchlist/{rid}", timeout=10)
        assert d.status_code == 200
        print("✓ watchlist CRUD")

    def test_curation_stats(self, api_url):
        r = requests.get(f"{api_url}/api/curation/stats", timeout=10)
        assert r.status_code == 200
        assert "iso_week" in r.json()
        print(f"✓ curation stats {r.json()}")
