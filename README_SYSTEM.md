# 论文研究管理系统使用说明

## 系统架构

### 前端
- `paper_research_hub.html` - 主界面，提供可视化管理
- 功能模块：
  - 📊 总览 - 查看所有论文和统计信息
  - ⭐ 收藏 - 管理收藏的重要论文
  - 📅 时间线 - 按时间顺序查看论文
  - 📈 分析 - 数据分析和可视化

### 后端
- `paper_collector.py` - 论文收集和管理核心模块
- `paper_api_server.py` - RESTful API服务器
- `papers_data.json` - 论文数据持久化存储

## 安装和启动

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 启动API服务器
```bash
python3 paper_api_server.py
```
服务器将在 http://localhost:5001 启动

### 3. 访问网站
打开浏览器访问：http://localhost:8080/paper_research_hub.html
（或者通过API服务器访问：http://localhost:5001）

## 功能说明

### 论文收集功能
- **自动收集**：点击"🔍 收集新论文"按钮
- **收集源**：
  - arXiv (cs.AI, cs.SD, cs.LG等类别)
  - Papers With Code (带代码的论文)
- **收集策略**：
  - 按类别收集最新论文
  - 自动检测GitHub链接
  - 避免重复收集

### 论文管理
- **状态管理**：
  - 📋 待读 (todo)
  - 📖 在读 (reading)
  - ✅ 完成 (completed)
- **收藏功能**：标记重要论文
- **笔记功能**：为每篇论文添加笔记

### 数据分析
- **统计指标**：
  - 总论文数
  - 完成率
  - GitHub代码覆盖率
  - 类别分布
  - 月度趋势
- **可视化**：
  - 进度条
  - 分布图
  - 热门领域排行

## API接口文档

### 获取论文列表
```
GET /api/papers?status=todo&category=agent-framework
```

### 更新论文状态
```
PUT /api/papers/{paper_id}/status
Body: {"status": "completed"}
```

### 切换收藏
```
POST /api/papers/{paper_id}/favorite
```

### 收集新论文
```
POST /api/collect
Body: {
  "categories": ["agent-framework", "speech-audio"],
  "days_back": 7
}
```

### 获取统计
```
GET /api/stats
```

### 获取时间线
```
GET /api/timeline
```

### 获取分析数据
```
GET /api/analytics
```

## 数据结构

### 论文数据格式
```json
{
  "id": "2309.12345",
  "title": "论文标题",
  "authors": ["作者1", "作者2"],
  "summary": "摘要",
  "arxiv_url": "https://arxiv.org/abs/2309.12345",
  "github_url": "https://github.com/xxx/yyy",
  "status": "todo",
  "favorited": false,
  "notes": "",
  "primary_category": "agent-framework",
  "published": "2025-09-15",
  "collected_at": "2025-09-16T10:00:00"
}
```

## 配置选项

### 收集类别
在 `paper_collector.py` 中配置：
```python
category_queries = {
    'agent-framework': 'cat:cs.AI AND (agent OR "multi-agent")',
    'speech-audio': 'cat:cs.SD AND (TTS OR "speech synthesis")',
    'reasoning': 'cat:cs.AI AND (reasoning OR CoT)',
    'multimodal': 'cat:cs.CV AND (multimodal OR VLM)',
    'reinforcement-learning': 'cat:cs.LG AND (RL OR PPO)'
}
```

### 端口配置
在 `paper_api_server.py` 中修改：
```python
app.run(host='0.0.0.0', port=5001)  # 默认端口5001，可改为其他未占用端口
```

## 注意事项

1. **首次使用**：系统会自动创建 `papers_data.json` 文件
2. **数据备份**：定期备份 `papers_data.json` 文件
3. **API限制**：arXiv API有请求频率限制，避免频繁请求
4. **浏览器兼容**：推荐使用Chrome/Firefox最新版本

## 扩展开发

### 添加新的收集源
在 `paper_collector.py` 中添加新方法：
```python
def search_new_source(self, query):
    # 实现新的论文源搜索
    pass
```

### 自定义分析指标
在 `paper_api_server.py` 的 `get_analytics` 函数中添加新指标。

## 故障排除

### 问题：无法收集论文
- 检查网络连接
- 确认API服务器正在运行
- 查看控制台错误信息

### 问题：统计数据不更新
- 刷新页面
- 检查 `papers_data.json` 文件权限
- 重启API服务器

## 更新日志

### v1.0.0 (2025-09-16)
- ✅ 实现论文自动收集
- ✅ 添加收藏功能
- ✅ 实现时间线视图
- ✅ 添加数据分析功能
- ✅ 支持数据持久化存储