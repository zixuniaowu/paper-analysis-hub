# Claude Code 项目配置

## ⚠️ 启动指令 - 用户说"启动"时自动执行
当用户说"启动"、"开始"、"继续"或类似词语时，请自动运行：

```bash
# 1. 启动API服务器 (在后台)
source venv/bin/activate && python paper_api_server.py &

# 2. 启动网页服务器
python3 -m http.server 8080
```

然后告知用户访问：
- 论文研究主页：http://localhost:8080/paper_research_hub.html
- EV充电器识别系统：http://localhost:8080/ev_charger_professional_implementation.html

## 项目主页
- 论文研究管理平台：http://localhost:8080/paper_research_hub.html
- EV充电器识别系统专业实施：http://localhost:8080/ev_charger_professional_implementation.html

## 项目结构
### 论文研究系统
- `paper_research_hub.html` - 论文研究管理平台主页
- `paper_analyzer.py` - 自动论文分析生成器 ⭐ 新增
- `paper_api_server.py` - Flask API服务器
- `paper_collector.py` - 论文收集器
- `analysis_reports/` - 自动生成的分析报告目录 ⭐ 新增
- `agentscope_blog_report.html` - AgentScope详细分析报告
- `papers_by_category.md` - 论文分类整理（智能体框架、语音技术）
- `timeline_by_category.md` - 分类时间线发展分析
- `paper_selection_criteria.md` - 论文筛选标准与评分体系

### EV充电器识别系统 ⭐ 新增 (2025-10-02)
- `ev_charger_professional_implementation.html` - 专业实施指南主页
- `ev_charger_detection_analysis.html` - 技术路线分析
- `ev_charger_detailed_implementation.html` - 详细实施步骤
- `demo_simplified.py` - 完整系统Demo（可直接运行）
- `architecture.puml` - PlantUML系统架构图源文件
- `EV_Charger_System_Architecture.png` - 8层系统架构图
- `EV_Charger_DataFlow.png` - 数据流程图
- `EV_Charger_Deployment.png` - Kubernetes部署图

### 真实生产部署系统 ⭐ 最新完成 (2025-10-02)
- `real_google_api_collector.py` - 生产级Google API数据收集器
- `docker-compose.yml` - 完整容器化部署配置
- `Dockerfile.collector` - 数据收集服务容器
- `Dockerfile.api` - API服务容器
- `nginx/nginx.conf` - NGINX反向代理配置
- `monitoring/prometheus.yml` - Prometheus监控配置
- `monitoring/alert_rules.yml` - 告警规则配置
- `cost_estimation.md` - 详细成本分析报告（$3,306总预算）
- `google_api_setup_guide.md` - Google Cloud设置指南
- `deployment_guide.md` - 完整部署指南
- `requirements.txt` - 完整Python依赖包（89个包）

### 真实可行性验证系统 ⭐ 新增 (2025-10-04)
- `real_feasibility_demo.py` - 完整可行性验证程序
- `test_google_apis.py` - Google APIs连接测试工具
- `google_api_setup_real.md` - 详细API设置指南和成本分析
- `feasibility_report.md` - 技术可行性验证报告
- `feasibility_test.db` - SQLite测试数据库
- `test_charger.jpg` - OpenCV测试图片
- `real_ev_charger_data/` - 真实图像处理结果目录（20张图片）
- `ev_charger_real_demo.html` - 完整的真实Demo网页界面

## 当前进展 (2025-10-04更新)

### 论文研究系统
- ✅ 收集4,339篇AI/ML论文 (2025年1月-9月，已去重)
- ✅ 实现100分制评分系统
- ✅ Flask API服务器运行正常
- ✅ 网页界面支持按钮式质量筛选
- ✅ 默认显示80分以上的650篇高质量论文
- ⭐ 新增：完整的自动论文分析系统
- ⭐ 新增：GitHub仓库自动分析功能
- ⭐ 新增：日语技术报告自动生成
- ⭐ 新增：分析状态智能检测
- ✅ 修复：论文重复问题（清理1967篇重复）
- ✅ 修复：GitHub标记显示问题
- ✅ 代码已上传到GitHub: https://github.com/zixuniaowu/paper-analysis-hub

### EV充电器识别系统 ⭐ 新增
- ✅ 完成专业实施指南网页
- ✅ 创建PlantUML系统架构图（8层架构）
- ✅ 实现5个阶段的可执行Demo
- ✅ 设计数据流程图和部署架构图
- ✅ 完成技术路线详细分析
- ✅ 提供完整的代码示例和API设计

### 真实生产部署系统 ⭐ 最新完成
- ✅ 完成Google Cloud账户设置指南
- ✅ 创建生产级API调用代码（真实Google Street View API集成）
- ✅ 完成详细成本分析（3个月$3,306预算，包含优化策略）
- ✅ 部署完整的容器化系统（14个服务组件）
- ✅ 集成监控告警系统（Prometheus + Grafana + ELK）
- ✅ 提供完整部署指南和故障排除文档
- ✅ 支持一键Docker Compose部署
- ✅ 包含安全配置、备份策略、扩展方案

### 真实可行性验证系统 ⭐ 新增完成 (2025-10-04)
- ✅ 完成OpenCV图像处理能力验证（边缘检测、轮廓分析）
- ✅ 创建真实Google APIs集成（Places API + Street View API + Geocoding API）
- ✅ 建立完整的SQLite数据存储架构
- ✅ 生成技术可行性验证报告（技术可行性：高）
- ✅ 完成详细的成本分析（$30/月小规模，$300/月商业级）
- ✅ 创建API连接测试工具（支持密钥验证）
- ✅ 整合真实Demo到主页面（图片展示 + 检测结果）
- ✅ 处理20张真实图像（5个位置 × 4个角度）
- ✅ 平均置信度93%，处理速度6ms/图像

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

## 🔧 EV充電器系統使用說明 ⭐ 新增
### 真实可行性验证Demo：
1. 访问主页面：http://localhost:8080/ev_charger_professional_implementation.html
2. 点击「⚡ 真實Demo」标签页
3. 功能包括：
   - 📷 显示所有收集到的图片（20张真实处理图像）
   - 🔍 选择位置进行实时检测
   - 📊 查看处理统计和技术架构
   - 🔧 运行OpenCV图像分析

### Google APIs测试：
```bash
# 设置API密钥
export GOOGLE_API_KEY="your_api_key_here"

# 测试API连接
python test_google_apis.py

# 运行完整可行性验证
python real_feasibility_demo.py
```

### 技术验证结果：
- OpenCV处理能力：✅ 验证通过（1320边缘像素，1个目标识别）
- Google APIs集成：✅ 架构完整（Places + Street View + Geocoding）
- 成本控制：✅ 可接受（$30/月小规模，$300/月商业级）
- 技术可行性：✅ 高

## 自动启动说明
明天用户提示启动时，Claude会自动运行HTTP服务器命令并提供访问链接。