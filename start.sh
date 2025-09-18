#!/bin/bash

echo "=========================================="
echo "AgentScope 項目啟動腳本"
echo "=========================================="

cd agentscope_project

if [ "$1" == "studio" ]; then
    echo "啟動 AgentScope Studio..."
    cd agentscope-studio
    npm install
    npm run dev
elif [ "$1" == "examples" ]; then
    echo "運行 AgentScope 示例..."
    source agentscope_env/bin/activate 2>/dev/null || {
        echo "創建虛擬環境..."
        python3 -m venv agentscope_env
        source agentscope_env/bin/activate
        pip install -e agentscope/
    }
    python run_examples.py
elif [ "$1" == "test" ]; then
    echo "運行測試..."
    source agentscope_env/bin/activate 2>/dev/null || {
        echo "創建虛擬環境..."
        python3 -m venv agentscope_env
        source agentscope_env/bin/activate
        pip install -e agentscope/
    }
    python test_agentscope.py
elif [ "$1" == "interface" ]; then
    echo "啟動 AgentScope 界面..."
    source agentscope_env/bin/activate 2>/dev/null || {
        echo "創建虛擬環境..."
        python3 -m venv agentscope_env
        source agentscope_env/bin/activate
        pip install -e agentscope/
    }
    python start_agentscope_interface.py
else
    echo "使用方法："
    echo "  ./start.sh studio     - 啟動 AgentScope Studio"
    echo "  ./start.sh examples   - 運行 AgentScope 示例"
    echo "  ./start.sh test       - 運行測試"
    echo "  ./start.sh interface  - 啟動 AgentScope 界面"
    echo ""
    echo "可用的文檔："
    echo "  - README_AgentScope.md (項目說明)"
    echo "  - agentscope_project/agentscope_paper.pdf"
    echo "  - agentscope_project/agentscope_report.html"
    echo "  - agentscope_project/agentscope_summary.md"
fi