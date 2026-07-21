# 最新 AI 論文レーダー（Paper Research Hub）

面向个人/小团队的 **最新 AI 论文情报台**：从 arXiv 按主题增量同步 → 质量打分 → 近 30 天高分雷达视图 → 收藏/阅读状态 →（可选）分析报告。

> 主业是 **跟踪与筛选最新 AI paper**（Agent / Reasoning / Multimodal / RL / Speech / NLP / RAG）。  
> 仓库中的 EV 充电器相关文件为历史实验，**不作为当前产品主线**。

## 快速启动

```bash
# 1. 环境
python3 -m venv .venv
source .venv/bin/activate
pip install flask flask-cors requests feedparser python-dotenv jinja2

# 2. 启动 API（默认端口 5002，同时托管前端）
python paper_api_server.py

# 3. 浏览器打开
# http://localhost:5002/
```

可选：另开静态服务时，前端会自动请求 `http://localhost:5002`：

```bash
python3 -m http.server 8080
# http://localhost:8080/paper_research_hub.html
```

## 同步最新论文（重要）

数据写入 **SQLite `papers.db` only**，不再依赖 `papers_data.json`。

```bash
# CLI：核心主题，近 30 天
python sync_latest.py

# 近 60 天 / 每类最多 40 篇
python sync_latest.py --days 60 --max 40

# 全部 11 个类别
python sync_latest.py --all-categories
```

或在 Web 页点击 **「同步最新」**，或：

```bash
curl -X POST http://localhost:5002/api/collect/latest \
  -H 'Content-Type: application/json' \
  -d '{"days_back": 30, "max_results_per_category": 60}'
```

## 默认视图（雷达）

打开主页默认：

| 条件 | 值 |
|------|-----|
| 时间 | 近 **30** 天 |
| 分数 | **≥ 80** |
| 排序 | 按发布时间（新→旧） |
| 可选 | 仅有 GitHub 代码 |

侧边栏预设：

- 本周扫描（7 天 · 70+）
- 本月高分（30 天 · 80+）
- 本月有代码（30 天 · 80+ · GitHub）
- S 级有代码（全库 · 90+ · GitHub）

## 核心架构

```
arXiv API
   → PaperCollector（主题 query + 100 分启发式评分）
   → papers.db（SQLite 唯一数据源）
   → Flask API :5002
   → paper_research_hub.html + static/app.js
```

| 文件 | 作用 |
|------|------|
| `paper_api_server.py` | REST API + 静态托管 |
| `database.py` | SQLite 访问、筛选、新鲜度统计 |
| `paper_collector.py` | arXiv 采集与评分 |
| `paper_analyzer.py` | 可选：生成分析页 |
| `sync_latest.py` | CLI 增量同步 |
| `papers.db` | 数据文件 |

## 常用 API

```
GET  /api/papers?days=30&min_score=80&order_by=rank
GET  /api/stats | /api/freshness | /api/curation/stats
POST /api/collect/latest
POST /api/papers/<id>/weekly-pick | structured-notes | analyze | feedback
GET  /api/weekly-picks | /api/curation/suggest | /api/digest/weekly
POST /api/rank/recompute
GET/POST /api/watchlist
```

## 数据与评分

- 评分体系见 `docs/analysis/paper_selection_criteria.md`（启发式 100 分）
- 等级：S≥85 / A≥70 / B≥55
- 入库策略：**已存在 id 则跳过**，不覆盖阅读状态与笔记

## 使用说明与测试报告

- **使用说明（中文）**：[docs/guides/SYSTEM_USAGE_GUIDE.html](./docs/guides/SYSTEM_USAGE_GUIDE.html)（[Markdown](./docs/guides/SYSTEM_USAGE_GUIDE.md)）
- **带截图的 E2E 报告**：[tests/e2e_report.html](./tests/e2e_report.html)  
  重新生成：`python scripts/generate_e2e_report.py`（需 API :5002 + 静态 :8080）

## 产品路线图

见 [ROADMAP.md](./ROADMAP.md)（Phase 0–1 已完成；2–5 未开始）。

## 端口说明

| 服务 | 端口 |
|------|------|
| Flask API + 主站 | **5002** |
| 可选静态 http.server | 8080 |

---

专注于把「最新 AI paper」变成可执行的每周情报，而不是堆全库展示。
