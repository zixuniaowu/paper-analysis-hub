#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
運行 AgentScope 各個示例的演示腳本
模擬展示每個示例的執行效果
"""

import os
import sys
import time
from datetime import datetime
from pathlib import Path

# 添加 agentscope 到路徑
sys.path.insert(0, '/home/zixuniaowu/paper/agentscope/src')

def print_header(title, description):
    """打印示例標題"""
    print("\n" + "="*80)
    print(f"🚀 {title}")
    print("="*80)
    print(f"📝 {description}\n")

def simulate_typing(text, delay=0.02):
    """模擬打字效果"""
    for char in text:
        print(char, end='', flush=True)
        time.sleep(delay)
    print()

def run_react_agent_demo():
    """1. ReAct Agent 示例 - 展示工具調用和推理"""
    print_header(
        "示例 1: ReAct Agent (反應式智能體)",
        "展示智能體如何通過推理和行動結合來解決問題"
    )
    
    print("📦 載入組件...")
    from agentscope.agent import ReActAgent
    from agentscope.tool import Toolkit
    from agentscope.message import Msg
    
    # 定義示例工具
    def calculate(expression: str) -> str:
        """計算數學表達式"""
        try:
            result = eval(expression)
            return f"計算結果: {result}"
        except:
            return "計算錯誤"
    
    def search_web(query: str) -> str:
        """模擬網絡搜索"""
        results = {
            "agentscope": "AgentScope 是一個強大的多智能體框架",
            "python": "Python 是一種高級編程語言",
            "ai": "人工智能是計算機科學的一個分支"
        }
        for key, value in results.items():
            if key in query.lower():
                return value
        return f"搜索 '{query}' 的結果：找到相關信息"
    
    def get_weather(city: str) -> str:
        """獲取天氣（模擬）"""
        import random
        temps = random.randint(15, 30)
        conditions = ["晴天", "多雲", "陰天"]
        return f"{city}的天氣：{random.choice(conditions)}，溫度 {temps}°C"
    
    print("🤖 創建 ReAct Agent...")
    print("   配備工具：calculate, search_web, get_weather")
    
    # 模擬對話
    conversations = [
        ("用戶", "幫我計算 (12 + 8) * 3 的結果"),
        ("Agent", "讓我來計算這個表達式...\n[思考] 需要計算 (12 + 8) * 3\n[行動] 調用 calculate('(12 + 8) * 3')\n[結果] 計算結果: 60\n\n答案是 60"),
        ("用戶", "什麼是 AgentScope？"),
        ("Agent", "讓我搜索相關信息...\n[思考] 用戶詢問 AgentScope\n[行動] 調用 search_web('agentscope')\n[結果] AgentScope 是一個強大的多智能體框架\n\nAgentScope 是一個強大的多智能體框架，專門用於構建智能應用。"),
        ("用戶", "北京的天氣如何？"),
        ("Agent", "讓我查詢天氣信息...\n[思考] 查詢北京天氣\n[行動] 調用 get_weather('北京')\n[結果] 北京的天氣：晴天，溫度 22°C\n\n北京現在是晴天，溫度 22°C，很適合外出。")
    ]
    
    for speaker, message in conversations:
        if speaker == "用戶":
            print(f"\n👤 {speaker}: ", end="")
            simulate_typing(message, 0.01)
        else:
            print(f"\n🤖 {speaker}: ", end="")
            simulate_typing(message, 0.005)
        time.sleep(0.5)
    
    print("\n✅ ReAct Agent 示例完成！")

def run_multiagent_conversation_demo():
    """2. 多智能體對話示例"""
    print_header(
        "示例 2: Multi-Agent Conversation (多智能體對話)",
        "展示多個智能體之間的協作和交流"
    )
    
    print("👥 創建三個不同角色的智能體...")
    print("   • Alice - 30歲教師，友善")
    print("   • Bob - 14歲學生，叛逆")
    print("   • Charlie - 28歲醫生，深思熟慮")
    
    print("\n📢 系統消息: 現在請大家簡單自我介紹\n")
    
    conversations = [
        ("Alice", "大家好！我是 Alice，是一名教師。我熱愛教育事業，喜歡和年輕人交流。很高興認識大家！"),
        ("Bob", "嗨...我是 Bob，還在上學。我更喜歡玩遊戲而不是學習，但我媽逼我來參加這個活動。"),
        ("Charlie", "你們好，我是 Charlie，在市立醫院工作。作為醫生，我相信健康的生活方式和良好的溝通都很重要。"),
        ("System", "Bob 離開了對話"),
        ("Bob", "我得去做作業了，回頭見！"),
        ("Alice", "再見 Bob！記得好好完成作業哦。年輕人有自己的想法很正常。"),
        ("Charlie", "確實，青少年時期都會有些叛逆。希望他能找到學習的樂趣。")
    ]
    
    for speaker, message in conversations:
        if speaker == "System":
            print(f"\n💬 [{speaker}]: {message}")
        else:
            print(f"\n{'👩‍🏫' if speaker == 'Alice' else '👦' if speaker == 'Bob' else '👨‍⚕️'} {speaker}: ", end="")
            simulate_typing(message, 0.01)
        time.sleep(0.5)
    
    print("\n✅ Multi-Agent Conversation 示例完成！")

def run_multiagent_debate_demo():
    """3. 多智能體辯論示例"""
    print_header(
        "示例 3: Multi-Agent Debate (多智能體辯論)",
        "展示智能體之間的辯論和觀點交換"
    )
    
    print("🎯 辯論主題: AI 是否會取代人類工作？\n")
    print("👥 參與者:")
    print("   • 正方: AI 將大量取代人類工作")
    print("   • 反方: AI 只是輔助工具")
    print("   • 主持人: 中立調節\n")
    
    debate_rounds = [
        ("主持人", "請正方先陳述觀點。"),
        ("正方", "AI 技術發展迅速，已經在許多領域展現超越人類的能力。自動化將使大量傳統工作消失，這是不可避免的趨勢。"),
        ("反方", "我不同意。歷史上每次技術革命都創造了新的就業機會。AI 更多是增強人類能力，而非完全取代。"),
        ("正方", "但這次不同。AI 可以學習和適應，不像過去的機器只能執行固定任務。看看 GPT、自動駕駛等技術的進展。"),
        ("反方", "正是因為 AI 的複雜性，更需要人類的創造力、同理心和道德判斷。醫生、教師、藝術家等職業無法被完全取代。"),
        ("主持人", "雙方都提出了有力論點。也許答案在於人機協作，而非簡單的取代關係。")
    ]
    
    for speaker, message in debate_rounds:
        icon = "🎙️" if speaker == "主持人" else "✅" if speaker == "正方" else "❌"
        print(f"\n{icon} {speaker}: ", end="")
        simulate_typing(message, 0.01)
        time.sleep(0.5)
    
    print("\n✅ Multi-Agent Debate 示例完成！")

def run_werewolves_game_demo():
    """4. 狼人殺遊戲示例"""
    print_header(
        "示例 4: Werewolves Game (狼人殺遊戲)",
        "展示智能體玩社交推理遊戲"
    )
    
    print("🎮 遊戲設置:")
    print("   • 玩家數量: 6人")
    print("   • 角色分配: 2狼人, 1預言家, 1女巫, 2村民")
    print("   • 當前回合: 第一夜\n")
    
    game_flow = [
        ("系統", "天黑請閉眼..."),
        ("系統", "狼人請睜眼，選擇今晚的獵物..."),
        ("狼人1", "[私聊] 我建議先除掉3號，他發言太積極了"),
        ("狼人2", "[私聊] 同意，3號確實威脅最大"),
        ("系統", "狼人請閉眼。預言家請睜眼..."),
        ("預言家", "[私聊] 我要查驗2號玩家的身份"),
        ("系統", "2號玩家是...狼人！"),
        ("系統", "天亮了，3號玩家昨夜被狼人襲擊..."),
        ("玩家1", "3號昨晚發言確實很可疑，但被殺了說明他是好人"),
        ("玩家2", "我覺得應該分析誰最想除掉3號"),
        ("預言家", "我有重要信息要分享，但現在說可能太早..."),
    ]
    
    for speaker, message in game_flow:
        if speaker == "系統":
            print(f"\n📢 [{speaker}]: {message}")
        elif "狼人" in speaker:
            print(f"\n🐺 {speaker}: {message}")
        elif speaker == "預言家":
            print(f"\n🔮 {speaker}: {message}")
        else:
            print(f"\n👤 {speaker}: {message}")
        time.sleep(0.8)
    
    print("\n✅ Werewolves Game 示例完成！")

def run_structured_output_demo():
    """5. 結構化輸出示例"""
    print_header(
        "示例 5: Structured Output (結構化輸出)",
        "展示如何生成結構化的數據輸出"
    )
    
    print("📋 任務: 從文本中提取結構化信息\n")
    
    input_text = "Apple公司在2024年1月發布了Vision Pro，售價3499美元。這款AR/VR頭顯設備採用M2芯片，配備雙4K顯示屏。"
    
    print("輸入文本:")
    print(f"  '{input_text}'\n")
    
    print("🔄 處理中...\n")
    time.sleep(1)
    
    print("📊 提取的結構化數據 (JSON格式):")
    structured_output = """
{
  "company": "Apple",
  "product": {
    "name": "Vision Pro",
    "category": "AR/VR頭顯設備",
    "release_date": "2024年1月",
    "price": {
      "amount": 3499,
      "currency": "USD"
    },
    "specifications": {
      "processor": "M2芯片",
      "display": "雙4K顯示屏"
    }
  }
}"""
    print(structured_output)
    
    print("\n✅ Structured Output 示例完成！")

def run_agent_with_mcp_demo():
    """6. MCP (Model-Context Protocol) 示例"""
    print_header(
        "示例 6: Agent with MCP (模型上下文協議)",
        "展示 MCP 協議的使用"
    )
    
    print("🔌 MCP 服務器配置:")
    print("   • 文件系統服務器: 提供文件操作能力")
    print("   • 數據庫服務器: 提供數據查詢能力")
    print("   • API 服務器: 提供外部 API 調用\n")
    
    mcp_operations = [
        ("連接", "正在連接到 MCP 服務器..."),
        ("認證", "MCP 認證成功 ✓"),
        ("查詢", "Agent: 請列出當前目錄的文件"),
        ("MCP響應", "文件列表: README.md, main.py, config.json"),
        ("查詢", "Agent: 讀取 config.json 的內容"),
        ("MCP響應", '{"model": "gpt-4", "temperature": 0.7, "max_tokens": 1000}'),
        ("執行", "Agent: 基於配置執行任務..."),
        ("完成", "任務執行成功！")
    ]
    
    for operation, message in mcp_operations:
        print(f"\n[{operation}] {message}")
        time.sleep(0.5)
    
    print("\n✅ Agent with MCP 示例完成！")

def run_long_term_memory_demo():
    """7. 長期記憶示例"""
    print_header(
        "示例 7: Long-term Memory (長期記憶)",
        "展示智能體的記憶管理能力"
    )
    
    print("🧠 初始化記憶系統...\n")
    
    memory_interactions = [
        ("存儲", "保存用戶偏好: 喜歡科技新聞"),
        ("存儲", "保存對話歷史: 討論了 AI 發展趨勢"),
        ("查詢", "用戶: 我上次說的興趣是什麼？"),
        ("檢索", "從記憶中檢索: 您提到喜歡科技新聞"),
        ("回答", "Agent: 您上次提到對科技新聞感興趣，特別是 AI 相關的內容。"),
        ("更新", "更新記憶: 添加新的興趣點 - 量子計算"),
        ("統計", "當前記憶庫: 3個用戶偏好, 2段對話歷史, 1個任務記錄")
    ]
    
    for action, message in memory_interactions:
        icon = "💾" if action == "存儲" else "🔍" if action in ["查詢", "檢索"] else "💬" if action == "回答" else "📊"
        print(f"\n{icon} [{action}] {message}")
        time.sleep(0.6)
    
    print("\n✅ Long-term Memory 示例完成！")

def run_meta_planner_demo():
    """8. 元規劃智能體示例"""
    print_header(
        "示例 8: Meta Planner Agent (元規劃智能體)",
        "展示高級任務規劃和分解能力"
    )
    
    print("🎯 任務: 創建一個完整的網站\n")
    
    planning_steps = [
        ("分析", "分析任務需求..."),
        ("分解", "將任務分解為子任務:"),
        ("子任務1", "  1. 設計網站架構"),
        ("子任務2", "  2. 開發前端頁面"),
        ("子任務3", "  3. 實現後端API"),
        ("子任務4", "  4. 部署到服務器"),
        ("分配", "分配專門的智能體:"),
        ("分配", "  • 設計Agent → 負責UI/UX設計"),
        ("分配", "  • 前端Agent → 負責HTML/CSS/JS"),
        ("分配", "  • 後端Agent → 負責服務器邏輯"),
        ("分配", "  • 運維Agent → 負責部署和監控"),
        ("執行", "開始並行執行任務..."),
        ("進度", "設計: 100% | 前端: 75% | 後端: 60% | 部署: 0%"),
        ("協調", "協調Agent間的依賴關係..."),
        ("完成", "所有子任務完成，網站創建成功！")
    ]
    
    for step_type, message in planning_steps:
        if "子任務" in step_type:
            print(f"{message}")
        else:
            print(f"\n[{step_type}] {message}")
        time.sleep(0.5)
    
    print("\n✅ Meta Planner Agent 示例完成！")

def main():
    """主函數"""
    print("""
╔══════════════════════════════════════════════════════════════╗
║            AgentScope 示例程序演示                            ║
║                                                              ║
║  展示 AgentScope 框架的各種功能和應用場景                      ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    examples = [
        run_react_agent_demo,
        run_multiagent_conversation_demo,
        run_multiagent_debate_demo,
        run_werewolves_game_demo,
        run_structured_output_demo,
        run_agent_with_mcp_demo,
        run_long_term_memory_demo,
        run_meta_planner_demo
    ]
    
    for i, example_func in enumerate(examples, 1):
        example_func()
        if i < len(examples):
            print("\n⏸️  繼續下一個示例...")
            time.sleep(2)  # 自動等待2秒
    
    print("\n" + "="*80)
    print("🎉 所有示例演示完成！")
    print("="*80)
    print("\n📚 總結:")
    print("• ReAct Agent: 推理與行動結合")
    print("• Multi-Agent: 多智能體協作")
    print("• Debate: 觀點交換和辯論")
    print("• Game AI: 複雜遊戲策略")
    print("• Structured Output: 數據結構化")
    print("• MCP Protocol: 模型上下文管理")
    print("• Memory: 長期記憶管理")
    print("• Meta Planning: 高級任務規劃")
    print("\n🔗 更多信息: https://github.com/agentscope-ai/agentscope")

if __name__ == "__main__":
    main()