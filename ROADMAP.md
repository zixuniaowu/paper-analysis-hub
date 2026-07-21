# 最新 AI 論文レーダー — 推进路线图

## 定位

个人/小团队的 **每周 AI 前沿情报台**  
主题：Agent · Reasoning · Multimodal · RL · Speech · NLP · RAG  

## 进度一览

| Phase | 内容 | 状态 |
|-------|------|------|
| 0 聚焦 | README/主业叙事 | ✅ |
| 1 最新 | 同步+雷达默认视图+全屏 | ✅ |
| 2 策展 | 本周入选/结构化笔记/工作流 | ✅ |
| 3 分析 | L1/L2 结构化分析存 DB | ✅ |
| 4 排序 | rank_score 综合排序 | ✅ |
| 5 规模化 | 周报/定时同步/watchlist | ✅ |
| 6 运营 | 候选推荐 + 策展看板 | ✅ |

---

## Phase 0–1 — ✅

见历史交付：SQLite 唯一源、`sync_latest`、近 30 天雷达、全屏布局、E2E 报告。

## Phase 2 — 策展 ✅

- [x] `is_weekly_pick` / `weekly_pick_week`
- [x] `structured_notes` JSON（claim / methods / evidence / relevance）
- [x] API：`POST .../weekly-pick`、`PUT .../structured-notes`、`GET /api/weekly-picks`
- [x] UI：本周入选、笔记、策展统计条、侧栏入口

## Phase 3 — 分析 ✅

- [x] `llm_analyzer.py`：规则 L1/L2；可选 `OPENAI_API_KEY` / `XAI_API_KEY`
- [x] 表 `paper_analyses`；`POST /api/papers/<id>/analyze`、`GET .../analysis`
- [x] `POST /api/batch/analyze` 批量 L1
- [x] GitHub 分析写入 `github_info`（真实 API）

## Phase 4 — 排序 ✅

- [x] `ranking.py`：质量 40 + 时效 35 + 代码 15 + 兴趣 5 + 入选 5 + 反馈
- [x] `rank_score` 列；`POST /api/rank/recompute`；`order_by=rank`
- [x] 反馈 `useful` / `not_useful` 影响排序

## Phase 5 — 规模化 ✅

- [x] `GET /api/digest/weekly` Markdown 周报
- [x] `scripts/weekly_digest.py`、`scripts/scheduled_sync.sh`（cron 示例）
- [x] `watchlist` 表 + API

## Phase 6 — 运营闭环 ✅

- [x] `GET /api/curation/suggest` 本周候选
- [x] `GET /api/curation/stats` 策展看板数据
- [x] 主页策展条 +「本周候选推荐」

---

## 日常用法（短）

1. 同步最新 → 默认雷达（近 30 天 · 综合 rank）  
2. 候选推荐 / 高分扫读 → **本周入选**  
3. **L1分析** + **笔记** → 标 reading / completed  
4. 导出周报：`/api/digest/weekly` 或 `python scripts/weekly_digest.py`  
5. 可选：配置 `XAI_API_KEY` 启用 LLM 分析  

## 测试

```bash
python -m pytest tests/test_phase2_to_6.py -q
# 全量
python -m pytest tests/ -q
```
