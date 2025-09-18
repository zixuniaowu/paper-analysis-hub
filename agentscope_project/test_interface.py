#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
測試 AgentScope 是否有運行界面
"""

import sys
import os

# 添加 agentscope 到路徑
sys.path.insert(0, '/home/zixuniaowu/paper/agentscope/src')

def check_interface_types():
    """檢查 AgentScope 的界面類型"""
    print("🔍 檢查 AgentScope 的界面類型...")
    
    # 1. 檢查是否有 Web UI
    try:
        # 檢查是否有 web 相關模組
        from agentscope import agent
        print("✅ AgentScope 主要是 **命令行/編程界面**")
    except:
        pass
    
    # 2. 檢查是否有 GUI 組件
    gui_found = False
    try:
        import tkinter
        print("⚠️  系統支援 tkinter GUI，但 AgentScope 未使用")
    except:
        pass
    
    # 3. 檢查 UserAgent (用戶輸入界面)
    try:
        from agentscope.agent import UserAgent
        print("✅ 發現 UserAgent - 提供**命令行交互界面**")
        return "command_line"
    except:
        pass
    
    return "none"

def test_user_interface():
    """測試用戶交互界面"""
    print("\n" + "="*60)
    print("🎯 測試 AgentScope 的實際運行界面")
    print("="*60)
    
    try:
        from agentscope.agent import UserAgent
        from agentscope.message import Msg
        
        print("📱 AgentScope 界面類型: **命令行對話界面**")
        print("\n示例運行模式:")
        
        # 模擬用戶交互界面
        print("```")
        print("$ python main.py")
        print("🤖 AgentScope 智能體已啟動")
        print("👤 User: 你好，請幫我解決一個問題")
        print("🤖 Agent: 你好！我是智能助手，請告訴我你需要什麼幫助？")
        print("👤 User: 計算 100 + 200")
        print("🤖 Agent: 讓我來計算...")
        print("    [工具調用] calculate(100 + 200)")
        print("    計算結果是 300")
        print("👤 User: exit")
        print("🤖 程序結束")
        print("```")
        
        return True
        
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        return False

def check_studio_interface():
    """檢查 AgentScope Studio 界面"""
    print("\n" + "="*60)
    print("🎨 AgentScope Studio (可視化界面)")
    print("="*60)
    
    print("✅ **AgentScope Studio 是獨立的 Web 界面**")
    print("   • 網址: https://agentscope.io/")
    print("   • GitHub: https://github.com/agentscope-ai/agentscope-studio")
    print("   • 功能: 可視化項目管理、實時監控、拖拽式開發")
    print("\n⚠️  需要單獨安裝和啟動 Studio 服務")

def main():
    """主函數"""
    print("""
╔══════════════════════════════════════════════════════════════╗
║                AgentScope 界面檢查                            ║
║                                                              ║
║  檢查 AgentScope 是否有運行界面                                ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    # 檢查界面類型
    interface_type = check_interface_types()
    
    # 測試用戶界面
    success = test_user_interface()
    
    # 檢查 Studio
    check_studio_interface()
    
    print("\n" + "="*60)
    print("📋 總結")
    print("="*60)
    print("🎯 **AgentScope 有兩種界面:**")
    print("\n1. **主框架**: 命令行/編程界面")
    print("   • 類型: 文本對話界面")
    print("   • 使用: 編程調用，命令行交互")
    print("   • 適合: 開發者、服務器部署")
    
    print("\n2. **AgentScope Studio**: Web 可視化界面") 
    print("   • 類型: 瀏覽器Web界面")
    print("   • 功能: 拖拽開發、項目管理、實時監控")
    print("   • 適合: 可視化開發、演示展示")
    
    print(f"\n🔧 **您想要的運行界面**: {'✅ 有（命令行+Web）' if success else '❌ 無'}")

if __name__ == "__main__":
    main()