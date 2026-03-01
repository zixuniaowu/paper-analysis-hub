#!/bin/bash
# E2E测试运行脚本

set -e

echo "========================================="
echo "论文研究平台 E2E 测试套件"
echo "========================================="

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 检查Python环境
echo -e "\n${YELLOW}[1/7] 检查Python环境...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}错误: Python3未安装${NC}"
    exit 1
fi
python3 --version

# 检查依赖
echo -e "\n${YELLOW}[2/7] 检查依赖包...${NC}"
python3 -c "import pytest; import playwright" 2>/dev/null || {
    echo -e "${RED}错误: 缺少必需的包${NC}"
    echo "请运行: pip install -r requirements.txt"
    exit 1
}
echo -e "${GREEN}✓ 依赖检查通过${NC}"

# 启动API服务器
echo -e "\n${YELLOW}[3/7] 启动API服务器...${NC}"
if lsof -Pi :5002 -sTCP:LISTEN -t >/dev/null ; then
    echo -e "${GREEN}✓ API服务器已在运行 (端口5002)${NC}"
else
    echo "启动API服务器..."
    nohup python3 paper_api_server.py > logs/api_test.log 2>&1 &
    API_PID=$!
    echo "API服务器PID: $API_PID"
    sleep 3
    
    # 验证API服务器启动
    if curl -s http://localhost:5002/api/papers > /dev/null; then
        echo -e "${GREEN}✓ API服务器启动成功${NC}"
    else
        echo -e "${RED}错误: API服务器启动失败${NC}"
        exit 1
    fi
fi

# 启动静态文件服务器
echo -e "\n${YELLOW}[4/7] 启动静态文件服务器...${NC}"
if lsof -Pi :8080 -sTCP:LISTEN -t >/dev/null ; then
    echo -e "${GREEN}✓ 静态服务器已在运行 (端口8080)${NC}"
else
    echo "启动静态服务器..."
    nohup python3 -m http.server 8080 > logs/http_test.log 2>&1 &
    HTTP_PID=$!
    echo "HTTP服务器PID: $HTTP_PID"
    sleep 2
    echo -e "${GREEN}✓ 静态服务器启动成功${NC}"
fi

# 安装Playwright浏览器（如果需要）
echo -e "\n${YELLOW}[5/7] 检查Playwright浏览器...${NC}"
if [ ! -d "$HOME/.cache/ms-playwright" ]; then
    echo "首次运行，安装Playwright浏览器..."
    python3 -m playwright install chromium
else
    echo -e "${GREEN}✓ Playwright浏览器已安装${NC}"
fi

# 运行测试
echo -e "\n${YELLOW}[6/7] 运行测试套件...${NC}"
echo "========================================="

# 解析命令行参数
TEST_TYPE=${1:-all}

case $TEST_TYPE in
    smoke)
        echo "运行冒烟测试..."
        python3 -m pytest tests/ -m smoke --html=tests/smoke_report.html --self-contained-html
        ;;
    api)
        echo "运行API测试..."
        python3 -m pytest tests/test_api_endpoints.py --html=tests/api_report.html --self-contained-html
        ;;
    ui)
        echo "运行UI测试..."
        python3 -m pytest tests/test_paper_hub.py tests/test_user_journeys.py --html=tests/ui_report.html --self-contained-html
        ;;
    data)
        echo "运行数据测试..."
        python3 -m pytest tests/test_data_pipeline.py --html=tests/data_report.html --self-contained-html
        ;;
    performance)
        echo "运行性能测试..."
        python3 -m pytest tests/ -m performance --html=tests/performance_report.html --self-contained-html
        ;;
    all)
        echo "运行完整测试套件..."
        python3 -m pytest tests/ --html=tests/test_report.html --self-contained-html
        ;;
    *)
        echo "未知测试类型: $TEST_TYPE"
        echo "用法: $0 [smoke|api|ui|data|performance|all]"
        exit 1
        ;;
esac

TEST_EXIT_CODE=$?

# 生成测试报告
echo -e "\n${YELLOW}[7/7] 生成测试报告...${NC}"
if [ $TEST_EXIT_CODE -eq 0 ]; then
    echo -e "${GREEN}=========================================${NC}"
    echo -e "${GREEN}✓ 所有测试通过!${NC}"
    echo -e "${GREEN}=========================================${NC}"
else
    echo -e "${RED}=========================================${NC}"
    echo -e "${RED}✗ 测试失败${NC}"
    echo -e "${RED}=========================================${NC}"
fi

# 显示报告位置
echo -e "\n测试报告已生成:"
if [ "$TEST_TYPE" = "all" ]; then
    echo "  📊 tests/test_report.html"
else
    echo "  📊 tests/${TEST_TYPE}_report.html"
fi

# 清理选项（可选）
read -p "是否停止测试服务器? (y/N) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "停止服务器..."
    if [ ! -z "$API_PID" ]; then
        kill $API_PID 2>/dev/null || true
    fi
    if [ ! -z "$HTTP_PID" ]; then
        kill $HTTP_PID 2>/dev/null || true
    fi
    
    # 如果进程仍在运行，强制停止
    pkill -f "paper_api_server.py" || true
    pkill -f "http.server 8080" || true
    
    echo -e "${GREEN}✓ 服务器已停止${NC}"
fi

exit $TEST_EXIT_CODE
