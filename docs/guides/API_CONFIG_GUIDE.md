# Paper2Video API配置指南

## 🎯 當前狀態
✅ **基本功能已啟用**：PDF到幻燈片轉換 + 視頻生成  
⚠️ **完整AI功能**：需要API密鑰配置

---

## 📊 功能對比

| 功能 | 基本版本 ✅ | 完整版本 🔑 |
|------|------------|------------|
| PDF轉幻燈片 | ✅ | ✅ |
| 幻燈片視頻生成 | ✅ | ✅ |
| AI智能字幕生成 | ❌ | ✅ |
| 智能演示腳本 | ❌ | ✅ |
| 語音合成 | ❌ | ✅ |
| 談話頭像生成 | ❌ | ✅ |

---

## 🔑 API密鑰配置（可選）

如果您想啟用完整的AI驅動功能，請配置以下API密鑰：

### 1. OpenAI API（推薦：GPT-4.1）
```bash
export OPENAI_API_KEY="sk-your-openai-key-here"
```

### 2. Google Gemini API（推薦：Gemini 2.5-Pro）
```bash
export GEMINI_API_KEY="your-gemini-key-here"
```

### 3. 重啟服務器以啟用API
```bash
# 停止當前服務器
pkill -f paper_api_server.py

# 重啟服務器（API密鑰將被自動檢測）
source venv/bin/activate && python paper_api_server.py &
```

---

## 💰 成本估算

### OpenAI API（GPT-4）
- **小規模使用**：$5-15/月（約50個視頻）
- **中規模使用**：$50-100/月（約200個視頻）

### Google Gemini API（Gemini 2.5-Pro）
- **小規模使用**：$3-10/月（約50個視頻）
- **中規模使用**：$30-60/月（約200個視頻）

---

## 🚀 快速啟動（無需API密鑰）

當前系統已經可以：
1. 訪問主頁：http://localhost:8080/paper_research_hub.html
2. 找到有GitHub標記的論文（如AgentScope）
3. 點擊「🎬ビデオ生成」按鈕
4. 立即獲得7頁幻燈片視頻

---

## 📈 升級建議

1. **立即可用**：繼續使用基本Paper2Video功能
2. **計劃升級**：根據需要配置API密鑰
3. **企業使用**：考慮本地部署開源模型（如Qwen）

當前的基本功能已經為大多數學術演示需求提供了足夠的價值！