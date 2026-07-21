#!/usr/bin/env python3
"""
结构化分析（L1 快评 / L2 深析）
- 优先 xAI (XAI_API_KEY → https://api.x.ai/v1)，模型默认 grok-4.5
- 无 Key 时用增强规则引擎（仍产出完整结构化 JSON）
"""
from __future__ import annotations

import json
import logging
import os
import re
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

import requests

logger = logging.getLogger(__name__)

try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:
    pass


def llm_status() -> Dict:
    """供前端/健康检查：是否可用 LLM"""
    xai = bool(os.environ.get("XAI_API_KEY", "").strip())
    oai = bool(os.environ.get("OPENAI_API_KEY", "").strip())
    provider = "none"
    model = None
    base = None
    if xai:
        provider = "xai"
        base = os.environ.get("LLM_API_BASE", "https://api.x.ai/v1")
        model = os.environ.get("LLM_MODEL", "grok-4.5")
    elif oai:
        provider = "openai"
        base = os.environ.get("LLM_API_BASE", "https://api.openai.com/v1")
        model = os.environ.get("LLM_MODEL", "gpt-4o-mini")
    return {
        "llm_available": provider != "none",
        "provider": provider,
        "model": model,
        "base_url": base,
        "fallback": "rule",
        "hint": (
            "已配置 API Key，分析将优先走 LLM"
            if provider != "none"
            else "未配置 XAI_API_KEY / OPENAI_API_KEY，当前使用增强规则分析。在 .env 写入 XAI_API_KEY=... 后重启服务即可。"
        ),
    }


def _sentences(text: str) -> List[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [p.strip() for p in parts if len(p.strip()) > 20]


def _rule_extract(paper: Dict, level: str = "L1") -> Dict:
    """增强规则：从摘要拆句抽问题/方法/结果信号，产出可用笔记骨架"""
    title = (paper.get("title") or "").strip()
    summary = (paper.get("summary") or "").strip()
    cat = paper.get("primary_category") or "other"
    text_l = f"{title}. {summary}".lower()
    sents = _sentences(summary)

    # 问题句
    problem_kw = ("however", "challenge", "problem", "lack", "limited", "difficult", "existing")
    problem_sents = [s for s in sents if any(k in s.lower() for k in problem_kw)]
    problem = problem_sents[0] if problem_sents else (
        f"在 {cat} 方向上，现有方法仍存在可扩展性、鲁棒性或评测完整性的缺口（由摘要推断）。"
    )

    # 方法
    method_patterns = [
        (r"\bwe propose\b|\bwe present\b|\bwe introduce\b", "提出新方法/框架"),
        (r"\btransformer\b|\battention\b", "Transformer / Attention"),
        (r"\breinforcement learning\b|\b\brl\b|\bppo\b|\bgrpo\b", "强化学习"),
        (r"\bagents?\b|\bmulti-agent\b", "Agent / 多智能体"),
        (r"\bretrieval\b|\brag\b", "检索增强 (RAG)"),
        (r"\bdiffusion\b", "扩散模型"),
        (r"\bbenchmark\b|\bevaluation\b", "评测基准"),
        (r"\bmultimodal\b|\bvision-language\b|\bvlm\b", "多模态 / VLM"),
        (r"\bfine-tun|\bloRA\b|\badapter\b", "微调 / 适配"),
        (r"\bself-play\b|\bpreference\b|\brlhf\b", "偏好优化 / RLHF 类"),
    ]
    methods = []
    for pat, label in method_patterns:
        if re.search(pat, text_l, re.I):
            methods.append(label)
    # 摘要中含 propose 的句子
    for s in sents[:6]:
        if re.search(r"\b(propose|present|introduce|develop)\b", s, re.I) and s not in methods:
            methods.append(s[:180] + ("…" if len(s) > 180 else ""))
            if len(methods) >= 5:
                break
    if not methods:
        methods = [f"面向 {cat} 的技术路线（摘要未给出明确关键词，需读全文）"]

    # 证据
    evidence = []
    for s in sents:
        if re.search(r"\b(outperform|improve|achieve|state-of-the-art|sota|accuracy|bleu|score)\b", s, re.I):
            evidence.append(s[:200] + ("…" if len(s) > 200 else ""))
        if len(evidence) >= 4:
            break
    if paper.get("github_url") or paper.get("has_github"):
        evidence.append(f"开源链接: {paper.get('github_url') or '有 GitHub 标记'}")
    if not evidence:
        evidence.append("摘要未给出清晰量化结果句，证据强度弱，建议对照论文实验表")

    limitations = [
        "本分析仅基于标题与摘要，未审阅全文、附录与复现实验",
    ]
    if not (paper.get("github_url") or paper.get("has_github")):
        limitations.append("未见公开代码，可复现性未知")
    if re.search(r"\bpreliminary\b|\blimited\b|\bfuture work\b", text_l):
        limitations.append("摘要暗示结果可能仍不完整或 preliminary")

    # 相关性
    hot = ("agent", "reasoning", "multimodal", "llm", "rag", "tool use", "planning")
    hits = sum(1 for h in hot if h in text_l)
    if hits >= 2 or paper.get("score", 0) >= 90:
        relevance = "high"
        action = "follow"
    elif hits >= 1 or paper.get("score", 0) >= 80:
        relevance = "medium"
        action = "skim"
    else:
        relevance = "low"
        action = "skip"

    claim = title
    # 尝试用第一句贡献句
    for s in sents[:3]:
        if re.search(r"\b(we |this paper |our )\b", s, re.I):
            claim = s[:220] + ("…" if len(s) > 220 else "")
            break

    # 中文短摘
    summary_zh = (
        f"【{cat}】{title}。"
        f"问题侧重：{problem[:120]}。"
        f"方法线索：{methods[0] if methods else '—'}。"
        f"建议：{'跟进精读' if action == 'follow' else ('扫读' if action == 'skim' else '可跳过')}。"
    )

    out = {
        "level": level,
        "claim": claim,
        "problem": problem[:400],
        "methods": methods[:6],
        "evidence": evidence[:5],
        "limitations": limitations[:5],
        "relevance": relevance,
        "action": action,
        "summary_zh": summary_zh,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": "rule",
        "quality_note": "规则增强分析（未调用 LLM）。配置 XAI_API_KEY 后可获得更高质量解读。",
    }
    if level == "L2":
        out["deep_notes"] = [
            "对照同主题近 3 个月工作，明确相对 SOTA 的差分",
            "核对实验是否只在自建集上好看、是否有消融",
            "若有代码：跑通最小 demo，记录依赖与硬件成本",
            f"与业务相关性（{relevance}）：写下可迁移的具体模块",
        ]
        out["implementation_hints"] = [
            f"GitHub: {paper.get('github_url') or '无'}",
            "优先：README → 核心训练/推理入口 → 评测脚本",
            "记录：环境、数据、能否 1 卡复现主表数字",
        ]
    return out


def _llm_extract(paper: Dict, level: str) -> Tuple[Optional[Dict], Optional[str]]:
    """返回 (data, error_message)"""
    status = llm_status()
    if not status["llm_available"]:
        return None, "no_api_key"

    api_key = (os.environ.get("XAI_API_KEY") or os.environ.get("OPENAI_API_KEY") or "").strip()
    base = status["base_url"]
    model = status["model"]

    schema_hint = """Return ONLY a JSON object (no markdown) with keys:
claim (string, one-sentence contribution),
problem (string),
methods (array of strings, 3-6 bullets),
evidence (array of strings, concrete claims from abstract),
limitations (array of strings),
relevance (high|medium|low for an engineer tracking agents/reasoning/multimodal/RL),
action (follow|skim|skip),
summary_zh (string, 80-150 Chinese characters brief)."""
    if level == "L2":
        schema_hint += """
Also include:
deep_notes (array, critical reading questions),
implementation_hints (array, how to try the code if any)."""

    prompt = f"""You are an expert ML research analyst writing structured notes for a weekly paper radar.
{schema_hint}

Paper:
- Title: {paper.get("title")}
- Category: {paper.get("primary_category")}
- Heuristic score: {paper.get("score")}
- GitHub: {paper.get("github_url") or "none"}
- Abstract:
{paper.get("summary") or ""}
"""
    try:
        r = requests.post(
            f"{base.rstrip('/')}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": [
                    {
                        "role": "system",
                        "content": "You output strict JSON only. Be specific; avoid marketing fluff.",
                    },
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.2,
            },
            timeout=90,
        )
        if r.status_code != 200:
            err = f"http_{r.status_code}: {r.text[:300]}"
            logger.warning("LLM analyze failed: %s", err)
            return None, err
        content = r.json()["choices"][0]["message"]["content"]
        content = re.sub(r"^```(?:json)?\s*", "", content.strip(), flags=re.I)
        content = re.sub(r"\s*```$", "", content.strip())
        # 容错：截取第一个 { ... }
        if not content.startswith("{"):
            m = re.search(r"\{.*\}", content, re.S)
            if m:
                content = m.group(0)
        data = json.loads(content)
        # 规范化
        for k in ("methods", "evidence", "limitations", "deep_notes", "implementation_hints"):
            if k in data and isinstance(data[k], str):
                data[k] = [data[k]]
        data["level"] = level
        data["source"] = "llm"
        data["model"] = model
        data["provider"] = status["provider"]
        data["generated_at"] = datetime.now(timezone.utc).isoformat()
        return data, None
    except Exception as e:
        logger.exception("LLM extract error")
        return None, str(e)


def analyze_paper(paper: Dict, level: str = "L1", force_rule: bool = False) -> Dict:
    level = (level or "L1").upper()
    if level not in ("L1", "L2"):
        level = "L1"

    if not force_rule:
        llm, err = _llm_extract(paper, level)
        if llm:
            return llm
        rule = _rule_extract(paper, level)
        if err and err != "no_api_key":
            rule["llm_error"] = err
            rule["quality_note"] = f"LLM 调用失败（{err}），已回退规则分析。"
        return rule

    return _rule_extract(paper, level)
