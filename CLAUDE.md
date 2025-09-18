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
- `agentscope_blog_report.html` - AgentScope详细分析报告
- `papers_by_category.md` - 论文分类整理（智能体框架、语音技术）
- `timeline_by_category.md` - 分类时间线发展分析
- `paper_selection_criteria.md` - 论文筛选标准与评分体系

## 当前进展 (2025-09-16更新)
- ✅ 收集886篇AI/ML论文 (2025年1月-9月)
- ✅ 实现100分制评分系统
- ✅ Flask API服务器运行正常
- ✅ 网页界面支持按钮式质量筛选
- ✅ 默认显示80分以上的61篇高质量论文
- 🔧 待解决：用户提到还有很多问题需要修改

## 自动启动说明
明天用户提示启动时，Claude会自动运行HTTP服务器命令并提供访问链接。