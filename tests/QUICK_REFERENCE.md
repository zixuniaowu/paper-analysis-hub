# E2E测试快速参考

## 🚀 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt
python3 -m playwright install chromium

# 2. 运行所有测试
./run_tests.sh all

# 3. 查看报告
open tests/test_report.html
```

## 📊 测试统计

- **总测试数**: 57个
- **测试文件**: 4个
- **预计时间**: ~3-5分钟

## 🎯 常用命令

| 命令 | 说明 |
|------|------|
| `./run_tests.sh all` | 运行所有测试 |
| `./run_tests.sh smoke` | 快速冒烟测试 |
| `./run_tests.sh api` | 仅API测试 |
| `./run_tests.sh ui` | 仅UI测试 |
| `pytest -m smoke` | 使用标记运行 |
| `pytest -v -s` | 详细输出 |
| `pytest --lf` | 重跑失败测试 |

## 📁 测试文件结构

```
tests/
├── conftest.py                 # Pytest配置和Fixtures
├── pytest.ini                  # Pytest设置
├── test_paper_hub.py          # UI功能测试 (10个用例)
├── test_api_endpoints.py      # API端点测试 (18个用例)
├── test_user_journeys.py      # 用户旅程测试 (13个用例)
├── test_data_pipeline.py      # 数据管道测试 (16个用例)
├── E2E_TEST_GUIDE.md          # 完整文档
└── QUICK_REFERENCE.md         # 本文档
```

## 🏷️ 测试标记

```python
@pytest.mark.smoke        # 冒烟测试
@pytest.mark.regression   # 回归测试
@pytest.mark.performance  # 性能测试
@pytest.mark.api          # API测试
@pytest.mark.ui           # UI测试
```

## 🔧 前置条件

### 服务启动

```bash
# 终端1: API服务器
python3 paper_api_server.py

# 终端2: 静态服务器
python3 -m http.server 8080
```

### 检查服务

```bash
# 检查API
curl http://localhost:5002/api/papers

# 检查Web
curl http://localhost:8080/paper_research_hub.html
```

## 📝 测试用例概览

### UI测试 (test_paper_hub.py)

| ID | 测试 | 说明 |
|----|------|------|
| 001 | 页面加载 | 验证页面正常加载 |
| 002 | 默认过滤 | 默认显示80分论文 |
| 003 | 分数切换 | 高分/全部切换 |
| 004 | 类别筛选 | 按类别过滤 |
| 005 | 侧边栏统计 | 统计数字更新 |
| 006 | 论文卡片 | 卡片内容正确 |
| 007 | 搜索功能 | 搜索工作正常 |
| 008 | 响应式布局 | 多设备适配 |
| 009 | API集成 | API数据正确 |
| 010 | 性能测试 | 加载时间合格 |

### API测试 (test_api_endpoints.py)

**核心端点**
- ✅ GET /api/papers
- ✅ GET /api/papers/<id>
- ✅ PUT /api/papers/<id>/status
- ✅ PUT /api/papers/<id>/favorite
- ✅ GET /api/categories
- ✅ GET /api/statistics

**过滤参数**
- ✅ min_score
- ✅ category
- ✅ status
- ✅ favorited

### 用户旅程测试 (test_user_journeys.py)

**核心场景**
- 首次访问用户
- 研究者查找论文
- 论文管理工作流
- 多重过滤探索
- 移动端体验

**边界测试**
- 空类别处理
- 快速切换
- 浏览器导航
- 网络错误
- 大数据集

**可访问性**
- 键盘导航
- 颜色对比
- 屏幕阅读器

### 数据管道测试 (test_data_pipeline.py)

**数据验证**
- 文件存在性
- 数据结构
- ID唯一性
- 分数分布
- 类别分布

**系统检查**
- 数据库
- 分析报告
- GitHub集成
- 配置文件

## 🐛 常见问题

### 问题1: 服务器未启动
```bash
# 解决
./run_tests.sh all  # 自动启动服务
```

### 问题2: 浏览器缺失
```bash
# 解决
python3 -m playwright install chromium
```

### 问题3: 数据不匹配
```python
# 更新 conftest.py 中的 expected_counts
"high_score_papers": 61  # 根据实际调整
```

### 问题4: 端口占用
```bash
# 解决
lsof -ti:5002 | xargs kill -9
lsof -ti:8080 | xargs kill -9
```

## 📊 测试报告位置

```
tests/
├── test_report.html       # 完整报告
├── smoke_report.html      # 冒烟测试
├── api_report.html        # API测试
├── ui_report.html         # UI测试
└── data_report.html       # 数据测试
```

## 💡 最佳实践

### 1. 每次提交前运行冒烟测试
```bash
./run_tests.sh smoke
```

### 2. 每次发布前运行完整测试
```bash
./run_tests.sh all
```

### 3. 失败后重跑
```bash
pytest --lf -v
```

### 4. 调试单个测试
```bash
pytest tests/test_paper_hub.py::TestPaperHub::test_001_page_load -v -s
```

### 5. 查看详细日志
```bash
pytest -v -s --log-cli-level=DEBUG
```

## 🎨 截图和调试

```python
# 在测试中添加
page.screenshot(path="debug.png")
page.pause()  # 打开Inspector
```

## 📈 性能目标

| 测试套件 | 目标时间 |
|---------|---------|
| 冒烟测试 | <30秒 |
| API测试 | <30秒 |
| UI测试 | <90秒 |
| 完整测试 | <5分钟 |

## 🔄 持续集成

### GitHub Actions
```yaml
- name: Run tests
  run: ./run_tests.sh all
```

### 本地开发循环
```bash
# 1. 修改代码
# 2. 运行测试
./run_tests.sh smoke

# 3. 查看报告
# 4. 修复问题
# 5. 重复
```

## 📞 获取帮助

1. 查看完整文档: `tests/E2E_TEST_GUIDE.md`
2. 检查测试代码中的注释
3. 提交Issue

---

**版本**: 1.0  
**更新**: 2025-01-31
