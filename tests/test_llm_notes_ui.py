"""LLM status + enhanced analyze + notes modal structure"""
from pathlib import Path

import pytest
import requests

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.api
def test_llm_status(api_url):
    r = requests.get(f"{api_url}/api/llm/status", timeout=10)
    assert r.status_code == 200
    data = r.json()
    assert "llm_available" in data
    assert "provider" in data
    assert "hint" in data
    print(f"✓ llm status: {data['provider']} available={data['llm_available']}")


@pytest.mark.api
def test_analyze_returns_structured_fields(api_url):
    r = requests.get(f"{api_url}/api/papers?min_score=85&per_page=1", timeout=15)
    pid = r.json()["papers"][0]["id"]
    r2 = requests.post(
        f"{api_url}/api/papers/{pid}/analyze",
        json={"level": "L1", "apply_to_notes": True},
        timeout=60,
    )
    assert r2.status_code == 200
    data = r2.json()
    a = data["analysis"]
    for k in ("claim", "methods", "evidence", "relevance", "action", "summary_zh", "source"):
        assert k in a, f"missing {k}"
    assert a["source"] in ("rule", "llm")
    assert data.get("applied_to_notes") is True
    # notes persisted
    r3 = requests.get(f"{api_url}/api/papers/{pid}/structured-notes", timeout=10)
    assert r3.status_code == 200
    notes = r3.json()["structured_notes"]
    assert notes.get("claim")
    print(f"✓ analyze {pid} source={a['source']} claim={a['claim'][:40]}")


@pytest.mark.api
def test_batch_weekly_mode(api_url):
    r = requests.post(
        f"{api_url}/api/batch/analyze",
        json={"mode": "weekly_picks", "limit": 3, "level": "L1"},
        timeout=120,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["success"]
    assert "results" in data
    print(f"✓ batch weekly count={data['count']}")


def test_notes_modal_in_html():
    html = (ROOT / "paper_research_hub.html").read_text(encoding="utf-8")
    assert 'id="notesModal"' in html
    assert 'id="analysisModal"' in html
    assert "submitNotesForm" in html or "notesForm" in html
    css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
    assert ".hub-modal" in css
    js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    assert "openStructuredNotes" in js
    assert "showAnalysisModal" in js
    assert "batchAnalyzeWeeklyPicks" in js
    print("✓ notes/analysis modal wired in HTML/CSS/JS")
