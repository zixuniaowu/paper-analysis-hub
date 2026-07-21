#!/usr/bin/env python3
"""
排序分：时效衰减 × 有代码 × 主题兴趣（可学习）× 原 score × 策展/反馈
"""
from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Dict, List, Optional, Set

DEFAULT_INTEREST_CATEGORIES = {
    "agent-framework",
    "reasoning",
    "multimodal",
    "reinforcement-learning",
    "speech-audio",
    "nlp",
    "retrieval",
}

# 类别兴趣分：默认 0；有用反馈多 → 正；无用多 → 负。用于 interest 项 0–12 分
DEFAULT_CATEGORY_WEIGHTS: Dict[str, float] = {
    cat: 1.0 for cat in DEFAULT_INTEREST_CATEGORIES
}


def _parse_published(published: str) -> Optional[datetime]:
    if not published:
        return None
    s = published.strip().replace("Z", "+00:00")
    try:
        if len(s) >= 10 and "T" not in s:
            return datetime.fromisoformat(s[:10]).replace(tzinfo=timezone.utc)
        return datetime.fromisoformat(s)
    except Exception:
        try:
            return datetime.strptime(published[:10], "%Y-%m-%d").replace(
                tzinfo=timezone.utc
            )
        except Exception:
            return None


def recency_score(
    published: str, half_life_days: float = 45.0, now: Optional[datetime] = None
) -> float:
    """0–35：半衰期衰减"""
    now = now or datetime.now(timezone.utc)
    pub = _parse_published(published)
    if not pub:
        return 8.0
    if pub.tzinfo is None:
        pub = pub.replace(tzinfo=timezone.utc)
    age_days = max(0.0, (now - pub).total_seconds() / 86400.0)
    decay = math.pow(0.5, age_days / max(half_life_days, 1.0))
    return 35.0 * decay


def interest_points(
    category: str,
    interest_categories: Optional[Set[str]] = None,
    category_weights: Optional[Dict[str, float]] = None,
) -> float:
    """
    兴趣分 0–12：
    - 在默认兴趣集合内：基础 5
    - 学习权重：weight * 3（weight 约 -2..3）
    """
    cat = category or ""
    interest = interest_categories or DEFAULT_INTEREST_CATEGORIES
    weights = category_weights or {}
    base = 5.0 if cat in interest else 0.0
    w = float(weights.get(cat, 0.0))
    # 无学习权重时，兴趣类给一点默认
    if cat in interest and cat not in weights:
        w = 1.0
    learned = max(-6.0, min(7.0, w * 3.0))
    return max(0.0, min(12.0, base * 0.4 + learned + (3.0 if cat in interest else 0.0)))


def compute_rank_score(
    paper: Dict,
    interest_categories: Optional[Set[str]] = None,
    category_weights: Optional[Dict[str, float]] = None,
    half_life_days: float = 45.0,
    now: Optional[datetime] = None,
) -> float:
    """
    综合排序分 0–100（约）:
      质量 40 + 时效 35 + 代码 15 + 兴趣 0–12 + 策展 5 + 反馈 ±
    """
    base = min(100, max(0, int(paper.get("score") or 0))) / 100.0 * 40.0
    rec = recency_score(paper.get("published") or "", half_life_days, now)
    code = 15.0 if (paper.get("has_github") or paper.get("github_url")) else 0.0
    cat = paper.get("primary_category") or ""
    interest_pts = interest_points(cat, interest_categories, category_weights)
    # 缩放到约 0–5 的旧量级，再加学习分量（interest_points 已 0–12，这里用 0–10）
    interest_pts = min(10.0, interest_pts)
    pick = 5.0 if paper.get("is_weekly_pick") else 0.0
    fb = paper.get("feedback") or ""
    feedback_pts = 5.0 if fb == "useful" else (-8.0 if fb == "not_useful" else 0.0)
    # 有结构化笔记 → 轻微加权（你已投入）
    notes = paper.get("structured_notes") or {}
    notes_pts = 2.0 if (isinstance(notes, dict) and notes.get("claim")) else 0.0
    total = base + rec + code + interest_pts + pick + feedback_pts + notes_pts
    return round(max(0.0, min(100.0, total)), 2)


def learn_category_weights_from_feedback(rows: List[Dict]) -> Dict[str, float]:
    """
    从 papers 反馈统计类别权重。
    useful +1, not_useful -1.2，再平滑到约 -2..3
    """
    from collections import defaultdict

    scores: Dict[str, float] = defaultdict(float)
    counts: Dict[str, int] = defaultdict(int)
    for p in rows:
        fb = p.get("feedback") or ""
        cat = p.get("primary_category") or ""
        if not cat or fb not in ("useful", "not_useful"):
            continue
        counts[cat] += 1
        scores[cat] += 1.0 if fb == "useful" else -1.2
    out: Dict[str, float] = {}
    for cat, s in scores.items():
        n = max(1, counts[cat])
        # 平均后压缩
        avg = s / n
        out[cat] = round(max(-2.0, min(3.0, avg * 1.5)), 3)
    return out


def attach_rank_scores(papers: List[Dict], **kwargs) -> List[Dict]:
    for p in papers:
        p["rank_score"] = compute_rank_score(p, **kwargs)
    return papers


def title_tokens(title: str) -> Set[str]:
    import re

    stop = {
        "a", "an", "the", "and", "or", "of", "for", "to", "in", "on", "with",
        "via", "by", "from", "using", "based", "towards", "toward", "learning",
        "model", "models", "language", "large", "neural", "network", "networks",
    }
    words = re.findall(r"[a-z0-9]+", (title or "").lower())
    return {w for w in words if len(w) > 2 and w not in stop}


def jaccard(a: Set[str], b: Set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union if union else 0.0
