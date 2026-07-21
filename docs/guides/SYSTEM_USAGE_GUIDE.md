# 最新 AI 論文レーダー — 系统使用说明

> 完整 HTML 版：`docs/guides/SYSTEM_USAGE_GUIDE.html`

## 启动

```bash
source .venv/bin/activate
python paper_api_server.py
# http://localhost:5002/
```

可选静态：`python3 -m http.server 8080` → `http://localhost:8080/paper_research_hub.html`（API 仍为 5002）。

## 同步最新

```bash
python sync_latest.py --days 30
# 或主页「同步最新」/ POST /api/collect/latest
```

数据仅写入 `papers.db`。

## 默认雷达

近 **30** 天 · 分数 **≥80** · 按发布时间 · **全屏宽布局**。

## 筛选

- 时间：7 / 30 / 90 天 / 全库  
- 预设：本周扫描、本月高分、本月有代码、S 级有代码  
- 质量：85+ / 80+ / 70+ / 55+ / 全て表示  
- 类别、仅 GitHub  

## 管理

收藏、状态（todo/reading/completed）、笔记；详细分析为可选模板报告。

## 无 Key 进阶优化

- **👍/👎**：写入反馈并学习类别权重；策展条「重算兴趣排序」全局刷新 rank  
- **相关**：卡片「相关」→ 同类别 + 标题相似度推荐  
- **数据维护**：清洗脏 GitHub 链接 + 合并 arXiv `v1/v2` 重复  
- **兴趣画像**：`GET /api/interest`

## 分析引擎（L1/L2）

```bash
# 推荐：xAI（SpaceXAI）
# .env
XAI_API_KEY=xai-...
# LLM_MODEL=grok-4.5   # 可选

# 重启 API 后
curl http://localhost:5002/api/llm/status
```

- 未配置 Key → **增强规则分析**（仍可写笔记）
- 已配置 → 优先 LLM，失败自动回退规则
- 页面：卡片「L1分析 / L2」、策展条「批量 L1 本周入选」、笔记弹窗

## 测试报告

```bash
python scripts/generate_e2e_report.py
# → tests/e2e_report.html
```
