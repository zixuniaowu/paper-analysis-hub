# AI論文研究管理系統

## 🚀 主要功能

### 1. 論文收集與管理
- 自動從 Hugging Face Papers 收集2025年最新AI/ML論文
- 智能去重和數據清理
- 100分制質量評分系統
- 支持按分數、類別、狀態篩選

### 2. 自動分析系統 ⭐ 
- **智能檢測**：自動判斷論文是否已有分析頁面
- **GitHub集成**：分析論文對應的GitHub倉庫
- **報告生成**：自動生成詳細的日語技術分析報告
- **一鍵跳轉**：點擊「詳細分析」按鈕即可獲得完整分析

### 3. 現代化Web界面
- 響應式設計，支持移動端
- 實時統計和數據可視化
- 論文卡片布局，直觀展示
- 支持收藏和狀態管理

## 🛠 技術架構

### 後端
- **Flask API服務器** - RESTful API設計
- **PaperCollector** - 論文收集和數據管理
- **PaperAnalyzer** - GitHub分析和報告生成
- **SQLite/JSON** - 數據存儲

### 前端
- **純JavaScript** - 現代ES6+語法
- **CSS Grid/Flexbox** - 響應式布局
- **Fetch API** - 異步數據交互
- **模態框** - 用戶體驗優化

## 📁 核心文件

```
paper_research_hub.html     # 主界面
paper_api_server.py         # API服務器
paper_collector.py          # 論文收集器
paper_analyzer.py          # 分析生成器 ⭐
analysis_reports/          # 分析報告目錄
papers_data.json          # 論文數據庫
```

## 🚀 快速啟動

```bash
# 1. 安裝依賴
pip install -r requirements.txt

# 2. 啟動API服務器
python paper_api_server.py

# 3. 啟動Web服務器
python3 -m http.server 8080

# 4. 訪問主頁
http://localhost:8080/paper_research_hub.html
```

## 🎯 使用說明

1. **瀏覽論文**：主頁顯示所有收集的論文，默認按80分以上篩選
2. **質量篩選**：使用頂部按鈕快速篩選不同質量的論文
3. **詳細分析**：
   - 點擊論文卡片的「詳細分析」按鈕
   - 系統自動檢測是否已有分析
   - 如果沒有，會分析GitHub倉庫並生成報告
   - 生成完成後自動跳轉到分析頁面

## 📊 數據統計

- **收集論文**：4,339篇（2025年1-9月）
- **有GitHub**：1,110篇
- **高質量（80+）**：61篇
- **已完成分析**：AgentScope + 2篇新增

## 🔧 最新更新

### 2025-09-18
- ✅ 實現完整的自動論文分析系統
- ✅ GitHub倉庫信息自動獲取和分析
- ✅ 日語技術報告自動生成
- ✅ 前端界面完美集成
- ✅ 修復重複論文問題（清理1967篇）
- ✅ 修復GitHub標記顯示問題

## 🤝 貢獻

此項目由Claude Code輔助開發，包含：
- 智能代碼生成
- 自動化測試
- 系統架構設計
- UI/UX優化

---

**🎌 本系統專注於日語AI研究社區，所有分析報告均為日語格式**