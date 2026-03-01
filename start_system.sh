#!/bin/bash
# 一键启动完整系统

echo "╔══════════════════════════════════════════════════════════════╗"
echo "║     AI论文研究管理系统 - 完整版启动                          ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "❌ 虚拟环境不存在"
    exit 1
fi

# 激活虚拟环境
echo "🔧 激活虚拟环境..."
source venv/bin/activate

# 检查数据库
if [ ! -f "papers.db" ]; then
    echo "⚠️  数据库不存在，需要先运行数据迁移"
    echo "   python3 migrate_database.py migrate"
    exit 1
fi

# 检查环境配置
if [ ! -f ".env" ]; then
    echo "📝 创建环境配置..."
    cp .env.example .env 2>/dev/null || echo "DISABLE_AUTH=true" > .env
fi

# 显示系统信息
echo ""
echo "📊 系统信息"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
python3 << EOF
from database import DatabaseManager
db = DatabaseManager('papers.db')
stats = db.get_statistics()
print(f"  论文总数:     {stats['total']}")
print(f"  有GitHub:     {stats['with_github']}")
print(f"  分类数:       {len(stats['categories'])}")
print(f"  数据库大小:   $(du -h papers.db | cut -f1)")
EOF

echo ""
echo "🚀 启动选项"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  1. 启动最终版API服务器（推荐）"
echo "  2. 启动基础API服务器"
echo "  3. 运行测试套件"
echo "  4. 批量分析高分论文"
echo "  5. 查看API文档"
echo "  0. 退出"
echo ""
read -p "请选择 [1-5]: " choice

case $choice in
    1)
        echo ""
        echo "🎯 启动最终版API服务器..."
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        echo "  主页:      http://localhost:5002/"
        echo "  健康检查:  http://localhost:5002/health"
        echo "  API文档:   http://localhost:5002/api/docs"
        echo "  统计:      http://localhost:5002/api/stats"
        echo ""
        echo "按 Ctrl+C 停止服务器"
        echo ""
        python3 paper_api_server_final.py
        ;;
    2)
        echo ""
        echo "🎯 启动基础API服务器..."
        python3 paper_api_server_new.py
        ;;
    3)
        echo ""
        echo "🧪 运行测试套件..."
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        python3 -m pytest test_comprehensive.py -v --tb=short
        ;;
    4)
        echo ""
        echo "📊 批量分析高分论文"
        read -p "最低分数 [80-100]: " min_score
        read -p "最大数量 [1-200]: " max_count
        read -p "工作线程 [1-5]: " workers
        
        echo ""
        echo "开始批量分析..."
        python3 << EOF
from batch_analyzer import auto_analyze_high_score_papers
from database import DatabaseManager

db = DatabaseManager('papers.db')
result = auto_analyze_high_score_papers(
    db, 
    min_score=${min_score:-80},
    max_count=${max_count:-50},
    workers=${workers:-3}
)

print(f"\n完成！")
print(f"  总任务: {result['total']}")
print(f"  完成:   {result['completed']}")
print(f"  失败:   {result['failed']}")
print(f"  成功率: {result['success_rate']:.2f}%")
EOF
        ;;
    5)
        echo ""
        echo "📖 打开API文档..."
        echo "  请在浏览器访问: http://localhost:5002/api/docs"
        echo ""
        echo "  如果服务器未运行，请先选择选项1启动服务器"
        ;;
    0)
        echo "退出"
        exit 0
        ;;
    *)
        echo "❌ 无效选择"
        exit 1
        ;;
esac
