#!/usr/bin/env python3
"""
手動添加AgentScope 1.0論文到數據庫
"""

import json
from datetime import datetime
from paper_collector import PaperCollector

def add_agentscope_paper():
    """添加AgentScope 1.0論文"""
    collector = PaperCollector()
    
    # AgentScope 1.0論文資料
    agentscope_paper = {
        "id": "2508.16279v1",
        "title": "AgentScope 1.0: A Developer-Centric Framework for Building Agentic Applications",
        "authors": [
            "Dawei Gao", "Zitao Li", "Yuexiang Xie", "Weirui Kuang", "Liuyi Yao",
            "Bingchen Qian", "Zhijian Ma", "Yue Cui", "Haohao Luo", "Shen Li",
            "Lu Yi", "Yi Yu", "Shiqi He", "Zhiling Luo", "Wenmeng Zhou",
            "Zhicheng Zhang", "Xuguang He", "Ziqian Chen", "Weikai Liao",
            "Farruh Isakulovich Kushnazarov", "Yaliang Li", "Bolin Ding", "Jingren Zhou"
        ],
        "summary": "Driven by rapid advancements of Large Language Models (LLMs), agents are empowered to combine intrinsic knowledge with dynamic tool use, greatly enhancing their capacity to address real-world tasks. In line with such an evolution, AgentScope introduces major improvements in a new version (1.0), towards comprehensively supporting flexible and efficient tool-based agent-environment interactions for building agentic applications. Specifically, we abstract foundational components essential for agentic applications and provide unified interfaces and extensible modules, enabling developers to easily leverage the latest progress, such as new models and MCPs. Furthermore, we ground agent behaviors in the ReAct paradigm and offer advanced agent-level infrastructure based on a systematic asynchronous design, which enriches both human-agent and agent-agent interaction patterns while improving execution efficiency. Building on this foundation, we integrate several built-in agents tailored to specific practical scenarios. AgentScope also includes robust engineering support for developer-friendly experiences. We provide a scalable evaluation module with a visual studio interface, making the development of long-trajectory agentic applications more manageable and easier to trace. In addition, AgentScope offers a runtime sandbox to ensure safe agent execution and facilitates rapid deployment in production environments. With these enhancements, AgentScope provides a practical foundation for building scalable, adaptive, and effective agentic applications.",
        "published": "2025-08-22",
        "updated": "2025-08-22T10:35:56Z",
        "arxiv_url": "http://arxiv.org/abs/2508.16279v1",
        "pdf_url": "http://arxiv.org/pdf/2508.16279v1.pdf",
        "categories": ["cs.AI"],
        "status": "todo",
        "github_url": "https://github.com/modelscope/agentscope",
        "notes": "",
        "collected_at": datetime.now().isoformat(),
        "favorited": False,
        "primary_category": "agent-framework",
        "score": 95,  # High score for AgentScope 1.0
        "has_github": True
    }
    
    # 檢查是否已存在
    existing_ids = [p['id'] for p in collector.papers['papers']]
    if agentscope_paper['id'] not in existing_ids:
        collector.papers['papers'].append(agentscope_paper)
        collector.update_statistics()
        collector.save_papers()
        print(f"✅ 成功添加AgentScope 1.0論文: {agentscope_paper['id']}")
        return True
    else:
        print(f"⚠️  AgentScope 1.0論文已存在: {agentscope_paper['id']}")
        return False

if __name__ == "__main__":
    add_agentscope_paper()