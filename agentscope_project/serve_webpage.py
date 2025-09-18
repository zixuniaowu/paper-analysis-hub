#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Simple HTTP server to view the AgentScope research report
"""

import http.server
import socketserver
import webbrowser
import os
import sys
from pathlib import Path

PORT = 8888
DIRECTORY = Path(__file__).parent

class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)
    
    def end_headers(self):
        # Add cache control headers
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate')
        self.send_header('Expires', '0')
        super().end_headers()
    
    def do_GET(self):
        # Redirect root to the report
        if self.path == '/':
            self.path = '/agentscope_report.html'
        return super().do_GET()

def start_server():
    """Start the HTTP server and open browser"""
    print(f"🌐 啟動網頁伺服器...")
    print(f"📁 服務目錄: {DIRECTORY}")
    print(f"🔗 訪問地址: http://localhost:{PORT}/")
    print(f"📄 報告頁面: http://localhost:{PORT}/agentscope_report.html")
    print(f"\n按 Ctrl+C 停止伺服器\n")
    
    with socketserver.TCPServer(("", PORT), MyHTTPRequestHandler) as httpd:
        # Try to open browser automatically
        try:
            webbrowser.open(f'http://localhost:{PORT}/agentscope_report.html')
            print("✅ 已自動開啟瀏覽器")
        except:
            print("⚠️  請手動開啟瀏覽器訪問上述地址")
        
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n\n🛑 伺服器已停止")
            sys.exit(0)

if __name__ == "__main__":
    # Check if the HTML file exists
    html_file = DIRECTORY / "agentscope_report.html"
    if not html_file.exists():
        print(f"❌ 找不到報告文件: {html_file}")
        print("請確保 agentscope_report.html 文件存在於當前目錄")
        sys.exit(1)
    
    start_server()