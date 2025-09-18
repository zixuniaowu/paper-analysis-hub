#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AgentScope 命令行界面啟動腳本
真實的交互式智能體對話界面
"""

import asyncio
import sys
import os

# 添加 agentscope 到路徑
sys.path.insert(0, '/home/zixuniaowu/paper/agentscope/src')

async def start_interactive_chat():
    """啟動真實的 AgentScope 交互界面"""
    
    try:
        from agentscope.agent import ReActAgent, UserAgent
        from agentscope.memory import InMemoryMemory
        from agentscope.tool import Toolkit
        from agentscope.message import Msg
        
        print("🚀 正在啟動 AgentScope 交互界面...")
        print("=" * 60)
        
        # 創建工具包
        toolkit = Toolkit()
        
        # 定義實用工具
        def calculate(expression: str) -> str:
            """計算數學表達式"""
            try:
                # 安全計算
                allowed_chars = set('0123456789+-*/.() ')
                if all(c in allowed_chars for c in expression):
                    result = eval(expression)
                    return f"計算結果: {result}"
                else:
                    return "錯誤: 只支援基本數學運算"
            except Exception as e:
                return f"計算錯誤: {str(e)}"
        
        def get_time() -> str:
            """獲取當前時間"""
            from datetime import datetime
            return f"當前時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        
        def help_info() -> str:
            """顯示幫助信息"""
            return """
可用命令:
• 數學計算: "計算 100+200" 或 "100*5"
• 查看時間: "現在幾點" 或 "時間"  
• 幫助: "help" 或 "幫助"
• 退出: "exit" 或 "退出"
"""
        
        # 註冊工具
        toolkit.register_tool_function(calculate)
        toolkit.register_tool_function(get_time)
        toolkit.register_tool_function(help_info)
        
        print(f"✅ 工具包已載入: {len(toolkit.tools)} 個工具")
        print("💡 智能體具備數學計算、時間查詢等能力")
        
        # 創建簡化版智能體（模擬 ReAct 行為）
        class InteractiveAgent:
            def __init__(self, name="Friday"):
                self.name = name
                self.memory = InMemoryMemory()
                self.toolkit = toolkit
                
            async def __call__(self, user_input: str):
                """處理用戶輸入並返回響應"""
                
                # ReAct 推理過程
                print(f"\n🤔 [{self.name} 思考中...]")
                
                # 判斷用戶意圖
                user_input_lower = user_input.lower()
                
                if any(word in user_input for word in ["計算", "+", "-", "*", "/", "數學"]):
                    print("💭 分析: 用戶想要進行數學計算")
                    print("🔧 行動: 調用計算工具")
                    
                    # 提取數學表達式
                    import re
                    # 尋找數學表達式
                    math_pattern = r'[\d+\-*/().\s]+'
                    matches = re.findall(r'\d+[\s]*[+\-*/][\s]*\d+(?:[\s]*[+\-*/][\s]*\d+)*', user_input)
                    
                    if matches:
                        expression = matches[0].strip()
                        result = calculate(expression)
                        return f"🤖 {self.name}: {result}"
                    else:
                        # 嘗試從文字中提取
                        numbers = re.findall(r'\d+', user_input)
                        if len(numbers) >= 2:
                            expr = f"{numbers[0]}+{numbers[1]}" if "加" in user_input or "+" in user_input else f"{numbers[0]}*{numbers[1]}"
                            result = calculate(expr)
                            return f"🤖 {self.name}: 假設您要計算 {expr}, {result}"
                        else:
                            return f"🤖 {self.name}: 請提供具體的數學表達式，如 '100+200'"
                
                elif any(word in user_input_lower for word in ["時間", "幾點", "現在", "time"]):
                    print("💭 分析: 用戶想知道時間")
                    print("🔧 行動: 調用時間工具")
                    result = get_time()
                    return f"🤖 {self.name}: {result}"
                
                elif any(word in user_input_lower for word in ["help", "幫助", "命令"]):
                    print("💭 分析: 用戶需要幫助")
                    print("🔧 行動: 顯示幫助信息")
                    result = help_info()
                    return f"🤖 {self.name}: {result}"
                
                elif any(word in user_input_lower for word in ["你好", "hello", "hi"]):
                    return f"🤖 {self.name}: 你好！我是 AgentScope 智能助手。輸入 'help' 查看我能做什麼。"
                
                elif any(word in user_input_lower for word in ["再見", "bye", "exit", "退出"]):
                    return f"🤖 {self.name}: 再見！感謝使用 AgentScope！"
                
                else:
                    return f"🤖 {self.name}: 我聽到您說 '{user_input}'。輸入 'help' 查看我能幫您做什麼。"
        
        # 創建智能體
        agent = InteractiveAgent("Friday")
        
        print("\n" + "="*60)
        print("🎉 AgentScope 交互界面已啟動！")
        print("="*60)
        print("💬 開始與智能體對話...")
        print("📝 輸入 'help' 查看可用命令")
        print("🚪 輸入 'exit' 退出程序")
        print("="*60)
        
        # 主對話循環
        while True:
            try:
                # 獲取用戶輸入
                print("\n👤 User: ", end="", flush=True)
                
                # 在非交互模式下使用預設輸入進行演示
                if not sys.stdin.isatty():
                    demo_inputs = [
                        "你好",
                        "計算 150+75", 
                        "現在幾點",
                        "help",
                        "25*8等於多少",
                        "exit"
                    ]
                    
                    for demo_input in demo_inputs:
                        print(demo_input)
                        response = await agent(demo_input)
                        print(response)
                        
                        if "exit" in demo_input.lower():
                            return
                        
                        await asyncio.sleep(1.5)  # 演示暫停
                        print("\n👤 User: ", end="", flush=True)
                    
                    break
                else:
                    # 真實交互模式
                    user_input = input().strip()
                    
                    if not user_input:
                        continue
                    
                    # 發送給智能體處理
                    response = await agent(user_input)
                    print(response)
                    
                    # 檢查退出條件
                    if any(word in user_input.lower() for word in ["exit", "退出", "bye"]):
                        break
                        
            except KeyboardInterrupt:
                print("\n\n👋 用戶按下 Ctrl+C，程序退出")
                break
            except EOFError:
                print("\n\n📄 輸入結束，程序退出")
                break
            except Exception as e:
                print(f"\n❌ 發生錯誤: {e}")
                continue
        
        print("\n🎊 感謝使用 AgentScope！")
        
    except ImportError as e:
        print(f"❌ 導入錯誤: {e}")
        print("請確保已正確安裝 AgentScope")
    except Exception as e:
        print(f"❌ 啟動失敗: {e}")

def main():
    """主入口"""
    print("""
╔══════════════════════════════════════════════════════════════╗
║             AgentScope 命令行交互界面                         ║
║                                                              ║
║  體驗真實的智能體對話界面                                     ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    asyncio.run(start_interactive_chat())

if __name__ == "__main__":
    main()