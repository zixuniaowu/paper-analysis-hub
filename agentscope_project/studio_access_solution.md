# 🔧 AgentScope Studio 訪問解決方案

## ✅ 服務狀態
AgentScope Studio **已成功運行**！服務正在以下地址監聽：
- 本地訪問: `http://localhost:5173/`
- 網絡訪問: `http://172.20.103.169:5173/`

## 🚨 ERR_CONNECTION_RESET 錯誤解決

### 方案1: 使用 IP 地址訪問
嘗試使用以下地址：
```
http://172.20.103.169:5173/
```

### 方案2: 檢查 WSL 網絡設置
如果您在 Windows WSL 中運行，可能需要：

1. **在 Windows PowerShell (管理員) 中運行：**
```powershell
# 查看 WSL IP
wsl hostname -I

# 添加端口轉發
netsh interface portproxy add v4tov4 listenport=5173 listenaddress=0.0.0.0 connectport=5173 connectaddress=172.20.103.169

# 查看轉發規則
netsh interface portproxy show all
```

2. **允許防火牆訪問：**
```powershell
# Windows 防火牆規則
New-NetFirewallRule -DisplayName "AgentScope Studio" -Direction Inbound -Protocol TCP -LocalPort 5173 -Action Allow
```

### 方案3: 使用 SSH 隧道
如果遠程訪問，可以使用 SSH 隧道：
```bash
# 在本地機器運行
ssh -L 5173:localhost:5173 user@your-server
# 然後訪問 http://localhost:5173
```

### 方案4: 命令行界面代替
如果 Web 界面無法訪問，可以使用命令行界面：
```bash
cd /home/zixuniaowu/paper
source agentscope_env/bin/activate
python start_agentscope_interface.py
```

## 📊 驗證服務運行

### 檢查服務狀態
```bash
# 檢查端口監聽
lsof -i :5173

# 測試本地訪問
curl http://localhost:5173

# 查看進程
ps aux | grep node
```

### 當前狀態
```
✅ 前端服務: 運行中 (端口 5173)
✅ 後端服務: 運行中 (端口 3000)
✅ 數據庫: SQLite 已連接
✅ 網絡綁定: 0.0.0.0 (所有接口)
```

## 🎯 替代界面選項

### 1. AgentScope 命令行界面 ✅
- **優點**: 不需要瀏覽器，直接在終端運行
- **啟動**: `python start_agentscope_interface.py`
- **功能**: 對話、工具調用、ReAct 演示

### 2. 直接使用 API
```python
import requests

# 測試 API
response = requests.get('http://localhost:3000/api/health')
print(response.json())
```

### 3. 使用 Python 腳本控制
```python
from agentscope.agent import ReActAgent
# 直接編程控制，不需要界面
```

## 🔍 診斷步驟

1. **檢查服務是否運行**
```bash
curl -I http://localhost:5173
# 應該返回 HTTP/1.1 200 OK
```

2. **檢查網絡連接**
```bash
ping localhost
telnet localhost 5173
```

3. **查看日誌**
```bash
# 查看 Studio 輸出
# 在運行 npm run dev 的終端查看錯誤信息
```

## 💡 建議

如果您：
- **在 WSL 中**: 使用 IP 地址或端口轉發
- **在遠程服務器**: 使用 SSH 隧道
- **只需要測試功能**: 使用命令行界面
- **需要完整體驗**: 解決網絡連接問題

## 📱 成功訪問後您將看到

AgentScope Studio 的 Web 界面包含：
- 項目管理儀表板
- 智能體配置界面
- 實時監控面板
- 工作流編輯器
- 評估工具

---

**當前推薦**: 先使用命令行界面體驗功能，同時解決網絡訪問問題。