#!/bin/bash
# 第一阶段部署脚本 - 数据库迁移、认证和日志

set -e

echo "========================================="
echo "第一阶段部署 - 稳定性改进"
echo "========================================="

# 检查Python版本
echo -e "\n1. 检查Python环境..."
python3 --version

# 安装python-dotenv（如果需要）
echo -e "\n2. 安装依赖..."
pip install -q python-dotenv || true

# 创建必要的目录
echo -e "\n3. 创建目录结构..."
mkdir -p logs
mkdir -p analysis_reports
mkdir -p paper_videos

# 备份现有JSON数据
echo -e "\n4. 备份现有数据..."
if [ -f "papers_data.json" ]; then
    cp papers_data.json papers_data_backup_$(date +%Y%m%d_%H%M%S).json
    echo "   ✓ JSON数据已备份"
else
    echo "   ⚠ 未找到papers_data.json"
fi

# 创建.env文件（如果不存在）
if [ ! -f ".env" ]; then
    echo -e "\n5. 创建环境配置文件..."
    cp .env.example .env
    
    # 生成随机API密钥
    MASTER_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")
    
    # 更新.env文件
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        sed -i '' "s/your-master-api-key-here/$MASTER_KEY/" .env
    else
        # Linux
        sed -i "s/your-master-api-key-here/$MASTER_KEY/" .env
    fi
    
    echo "   ✓ .env文件已创建"
    echo "   ✓ 主API密钥: $MASTER_KEY"
    echo "   ⚠ 请保存此密钥，后续访问API需要使用"
else
    echo -e "\n5. 环境配置文件已存在"
fi

# 数据库迁移
echo -e "\n6. 数据库迁移..."
if [ -f "papers_data.json" ]; then
    python3 migrate_database.py migrate --json papers_data.json --db papers.db
    echo "   ✓ 数据迁移完成"
else
    echo "   ⚠ 跳过数据迁移（无源数据）"
    # 仅初始化数据库
    python3 -c "from database import DatabaseManager; DatabaseManager('papers.db')"
    echo "   ✓ 数据库初始化完成"
fi

# 验证数据库
echo -e "\n7. 验证数据库..."
python3 << EOF
from database import DatabaseManager
db = DatabaseManager('papers.db')
stats = db.get_statistics()
print(f"   ✓ 总论文数: {stats['total']}")
print(f"   ✓ 有GitHub: {stats['with_github']}")
print(f"   ✓ 分类数: {len(stats['categories'])}")
EOF

# 切换到新API服务器
echo -e "\n8. 部署新API服务器..."
if [ -f "paper_api_server.py" ]; then
    mv paper_api_server.py paper_api_server_json_version.py
    echo "   ✓ 旧API已备份为 paper_api_server_json_version.py"
fi
mv paper_api_server_new.py paper_api_server.py
echo "   ✓ 新API已激活"

# 显示配置信息
echo -e "\n========================================="
echo "部署完成！"
echo "========================================="
echo ""
echo "📊 系统配置："
echo "   数据库: papers.db"
echo "   日志目录: logs/"
echo "   API端口: 5002"
echo ""
echo "🔑 认证信息："
if [ -f ".env" ]; then
    MASTER_KEY=$(grep MASTER_API_KEY .env | cut -d '=' -f2)
    echo "   主API密钥: $MASTER_KEY"
fi
echo "   认证状态: $(grep DISABLE_AUTH .env | cut -d '=' -f2)"
echo ""
echo "🚀 启动命令："
echo "   python3 paper_api_server.py"
echo ""
echo "📝 API使用示例："
echo "   # 获取论文列表（需要API密钥）"
echo "   curl -H \"X-API-Key: YOUR_KEY\" http://localhost:5002/api/papers"
echo ""
echo "   # 开发模式（禁用认证）"
echo "   export DISABLE_AUTH=true"
echo "   python3 paper_api_server.py"
echo ""
echo "✅ 第一阶段部署完成！"
