# Claude Code 项目配置

## ⚠️ 启动指令 - 用户说"启动"时自动执行
当用户说"启动"、"开始"、"继续"或类似词语时，请自动运行：

```bash
# 1. 启动API服务器 (在后台)
source venv/bin/activate && python paper_api_server.py &

# 2. 启动网页服务器
python3 -m http.server 8080
```

然后告知用户访问：http://localhost:8080/paper_research_hub.html

## 项目主页
http://localhost:8080/paper_research_hub.html

## 项目结构
- `paper_research_hub.html` - 论文研究管理平台主页
- `paper_analyzer.py` - 自动论文分析生成器 ⭐ 新增
- `paper_api_server.py` - Flask API服务器
- `paper_collector.py` - 论文收集器
- `analysis_reports/` - 自动生成的分析报告目录 ⭐ 新增
- `agentscope_blog_report.html` - AgentScope详细分析报告
- `papers_by_category.md` - 论文分类整理（智能体框架、语音技术）
- `timeline_by_category.md` - 分类时间线发展分析
- `paper_selection_criteria.md` - 论文筛选标准与评分体系

## 当前进展 (2025-09-18更新)
- ✅ 收集4,339篇AI/ML论文 (2025年1月-9月，已去重)
- ✅ 实现100分制评分系统
- ✅ Flask API服务器运行正常
- ✅ 网页界面支持按钮式质量筛选
- ✅ 默认显示80分以上的61篇高质量论文
- ⭐ 新增：完整的自动论文分析系统
- ⭐ 新增：GitHub仓库自动分析功能
- ⭐ 新增：日语技术报告自动生成
- ⭐ 新增：分析状态智能检测
- ✅ 修复：论文重复问题（清理1967篇重复）
- ✅ 修复：GitHub标记显示问题
- ✅ 代码已上传到GitHub: https://github.com/zixuniaowu/paper-analysis-hub

## 自动分析功能使用說明 ⭐ 新增
### 如何使用論文分析功能：
1. 在主頁找到有GitHub標記的論文
2. 點擊論文卡片的「詳細分析」按鈕
3. 系統會自動：
   - 檢查是否已有分析頁面
   - 如果沒有，顯示生成進度
   - 分析GitHub倉庫信息
   - 生成詳細的日語技術報告
   - 跳轉到分析頁面

### API端點：
- `GET /api/papers/{id}/analysis-status` - 檢查分析狀態
- `POST /api/papers/{id}/generate-analysis` - 生成分析報告

## 自动启动说明
明天用户提示启动时，Claude会自动运行HTTP服务器命令并提供访问链接。