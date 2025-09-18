# 如何啟動 AgentScope 命令行界面

## 🚀 快速啟動指南

### 方法1: 使用我們的啟動腳本（推薦）

```bash
# 1. 切換到項目目錄
cd /home/zixuniaowu/paper

# 2. 激活虛擬環境
source agentscope_env/bin/activate

# 3. 啟動交互界面
python start_agentscope_interface.py
```

### 方法2: 運行官方示例

```bash
# 進入 AgentScope 目錄
cd /home/zixuniaowu/paper/agentscope

# 激活虛擬環境
source ../agentscope_env/bin/activate

# 運行 ReAct Agent 示例（需要API密鑰）
cd examples/react_agent
python main.py
```

### 方法3: 使用原始 AgentScope 代碼

```bash
# 創建簡單的啟動腳本
cat << 'EOF' > my_agentscope.py
import asyncio
from agentscope.agent import UserAgent
from agentscope.message import Msg

async def main():
    user = UserAgent("User")
    
    while True:
        msg = await user(None)  # 等待用戶輸入
        if msg.get_text_content() == "exit":
            break
        print(f"您說: {msg.get_text_content()}")

asyncio.run(main())
EOF

# 運行
python my_agentscope.py
```

## 📱 界面特點

### ✅ 您會看到的界面：

```
============================================================
🎉 AgentScope 交互界面已啟動！
============================================================
💬 開始與智能體對話...
📝 輸入 'help' 查看可用命令
🚪 輸入 'exit' 退出程序
============================================================

👤 User: 你好

🤔 [Friday 思考中...]
🤖 Friday: 你好！我是 AgentScope 智能助手...

👤 User: 計算 100+200

🤔 [Friday 思考中...]
💭 分析: 用戶想要進行數學計算
🔧 行動: 調用計算工具
🤖 Friday: 計算結果: 300
```

### 🎯 ReAct 範式演示

界面會顯示智能體的**思考過程**：
1. **🤔 思考**: 分析用戶意圖
2. **💭 推理**: 判斷需要什麼操作
3. **🔧 行動**: 調用相應工具
4. **🤖 回答**: 返回結果

## 🛠️ 可用命令

| 命令類型 | 示例輸入 | 智能體響應 |
|---------|----------|------------|
| **數學計算** | `計算 100+200` | 調用計算工具，返回結果 |
| **時間查詢** | `現在幾點` | 調用時間工具，返回當前時間 |
| **幫助信息** | `help` | 顯示所有可用命令 |
| **問候** | `你好` | 友好回應和介紹 |
| **退出** | `exit` | 結束對話並退出 |

## 🔧 需要 API 密鑰的功能

如果您想使用真實的LLM模型（如 OpenAI GPT、通義千問），需要設置 API 密鑰：

```bash
# 設置 OpenAI API 密鑰
export OPENAI_API_KEY="your-openai-api-key"

# 或設置 DashScope API 密鑰（通義千問）
export DASHSCOPE_API_KEY="your-dashscope-api-key"

# 然後運行帶真實模型的示例
cd agentscope/examples/react_agent
python main.py
```

## 🎨 AgentScope Studio（Web界面）

如果您想要圖形界面，可以使用 AgentScope Studio：

```bash
# 安裝 AgentScope Studio（需要單獨安裝）
git clone https://github.com/agentscope-ai/agentscope-studio.git
cd agentscope-studio

# 按照其 README 說明安裝和啟動
# 通常是：
npm install
npm start

# 然後在瀏覽器打開 http://localhost:3000
```

## 🚨 常見問題

### Q: 為什麼沒有彈出窗口界面？
A: AgentScope 主要是**命令行文本界面**，不是 GUI 桌面應用。如需圖形界面，請使用 AgentScope Studio。

### Q: 如何停止程序？
A: 輸入 `exit` 或按 `Ctrl+C`

### Q: 智能體不夠聊明怎麼辦？
A: 我們的演示使用的是模擬智能體。要使用真正的 AI，需要配置 OpenAI 或其他 LLM 的 API 密鑰。

### Q: 界面在哪裡？
A: 就在您的**終端/命令行窗口**中！這是文本交互界面，不是圖形窗口。

## 📋 總結

AgentScope 的"界面"是：
- ✅ **命令行文本對話界面** - 主要使用方式
- ✅ **AgentScope Studio Web界面** - 可視化開發（需單獨安裝）
- ❌ **不是桌面GUI應用** - 沒有彈出窗口

啟動後，您就可以在終端中與智能體進行文本對話了！