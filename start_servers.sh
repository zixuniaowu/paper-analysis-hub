#!/bin/bash
cd /home/zixuniaowu/paper

# 启动HTTP服务器
python3 -m http.server 8080 > /tmp/http_8080.log 2>&1 &
echo $! > /tmp/http_8080.pid
echo "✅ HTTP服务器已启动 (端口8080)"

# 启动API服务器
source venv/bin/activate
python3 paper_api_server.py > /tmp/api_5002.log 2>&1 &
echo $! > /tmp/api_5002.pid
echo "✅ API服务器已启动 (端口5002)"

sleep 3

echo ""
echo "服务器状态检查:"
curl -s http://localhost:8080/ > /dev/null && echo "✅ HTTP服务器正常" || echo "❌ HTTP服务器异常"
curl -s http://localhost:5002/api/papers?min_score=0 > /dev/null && echo "✅ API服务器正常" || echo "❌ API服务器异常"

echo ""
echo "请访问: http://localhost:8080/paper_research_hub.html"
