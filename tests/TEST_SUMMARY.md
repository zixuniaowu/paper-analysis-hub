# 测试摘要（2026-07-12）

## 结果（2026-07-12 全屏布局后）

```
41 passed in ~60s
```

带截图的 HTML 报告：`tests/e2e_report.html`（`python scripts/generate_e2e_report.py`）

| 套件 | 数量 | 内容 |
|------|------|------|
| `test_api_endpoints.py` | 12 | 列表/筛选/状态/收藏/错误码 |
| `test_api_phase1.py` | 8 | 新鲜度、days、github、雷达组合、分页 |
| `test_data_pipeline.py` | 8 | SQLite 唯一源、表结构、近 60 天数据 |
| `test_paper_hub.py` | 7 | 页面、默认雷达、预设、类别 |
| `test_user_journeys.py` | 4 | 首次访问、研究者筛选、管理、同步按钮 |
| `test_layout_fullscreen.py` | 2 | CSS 全宽 + 运行时 viewport 宽度 |

## 运行前

```bash
# 终端 1
source .venv/bin/activate
python paper_api_server.py   # :5002

# 终端 2
python3 -m http.server 8080  # 静态页

# 终端 3
source .venv/bin/activate
python -m pytest tests/ -q
```

## 说明

- 基线数字从 live API 动态读取，不再硬编码 886/61
- 默认视图断言「近 30 天 × 80+」，不是全库
- 数据源断言 `papers.db`，不再依赖 `papers_data.json`
