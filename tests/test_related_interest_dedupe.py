"""相关推荐、兴趣权重、版本去重"""
import pytest
import requests

from database import DatabaseManager
from ranking import learn_category_weights_from_feedback, title_tokens, jaccard


def test_learn_weights_and_jaccard():
    rows = [
        {"primary_category": "agent-framework", "feedback": "useful"},
        {"primary_category": "agent-framework", "feedback": "useful"},
        {"primary_category": "nlp", "feedback": "not_useful"},
    ]
    w = learn_category_weights_from_feedback(rows)
    assert w.get("agent-framework", 0) > 0
    assert w.get("nlp", 0) < 0
    a = title_tokens("A Graph Neural Network for Agent Planning")
    b = title_tokens("Agent Planning with Graph Networks")
    assert jaccard(a, b) > 0.1
    print("✓ learn + jaccard", w)


@pytest.mark.api
def test_related_endpoint(api_url):
    r = requests.get(f"{api_url}/api/papers?min_score=80&per_page=1", timeout=15)
    pid = r.json()["papers"][0]["id"]
    r2 = requests.get(f"{api_url}/api/papers/{pid}/related?limit=5", timeout=30)
    assert r2.status_code == 200
    data = r2.json()
    assert "related" in data
    assert data["count"] == len(data["related"])
    print(f"✓ related for {pid}: {data['count']}")


@pytest.mark.api
def test_interest_and_feedback_flow(api_url):
    r = requests.get(
        f"{api_url}/api/papers?min_score=85&category=agent-framework&per_page=1",
        timeout=15,
    )
    papers = r.json().get("papers") or []
    if not papers:
        r = requests.get(f"{api_url}/api/papers?min_score=80&per_page=1", timeout=15)
        papers = r.json()["papers"]
    pid = papers[0]["id"]
    r2 = requests.post(
        f"{api_url}/api/papers/{pid}/feedback",
        json={"feedback": "useful"},
        timeout=15,
    )
    assert r2.status_code == 200
    r3 = requests.get(f"{api_url}/api/interest", timeout=10)
    assert r3.status_code == 200
    # rebuild ranks lightly via interest POST without full recompute if huge — still OK
    r4 = requests.post(
        f"{api_url}/api/interest",
        json={"recompute_ranks": False},
        timeout=30,
    )
    assert r4.status_code == 200
    # clear feedback
    requests.post(
        f"{api_url}/api/papers/{pid}/feedback",
        json={"feedback": None},
        timeout=15,
    )
    print("✓ interest flow")


@pytest.mark.api
def test_merge_versions_endpoint(api_url):
    r = requests.post(f"{api_url}/api/maintenance/merge-versions", timeout=120)
    assert r.status_code == 200
    data = r.json()
    assert data["success"]
    print(f"✓ merge versions {data}")
