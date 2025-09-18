# AgentScope 研究項目

## 項目概述

這是一個 AgentScope 多智能體框架的研究和驗證項目，包含了完整的 AgentScope 框架代碼、Studio 開發環境以及相關的文檔和測試。

## 目錄結構

```
paper/
├── start.sh                 # 主啟動腳本
├── README.md               # 本說明文件
└── agentscope_project/     # AgentScope 項目主目錄
    ├── agentscope/         # AgentScope 核心框架
    ├── agentscope-studio/  # AgentScope Studio 開發環境
    ├── agentscope_env/     # Python 虛擬環境
    ├── agentscope_paper.pdf        # 研究論文
    ├── agentscope_report.html      # 分析報告
    ├── agentscope_summary.md       # 項目總結
    └── ...                         # 其他支持文件
```

## 快速開始

### 啟動 AgentScope Studio
```bash
./start.sh studio
```

### 運行示例程序
```bash
./start.sh examples
```

### 運行測試
```bash
./start.sh test
```

### 啟動交互界面
```bash
./start.sh interface
```

## 主要組件

### 1. AgentScope 核心框架
- 多智能體系統框架
- 支持多種 LLM 模型（OpenAI、Gemini、Ollama 等）
- 豐富的工具集和管道功能
- 記憶和狀態管理系統

### 2. AgentScope Studio
- 基於 Web 的可視化開發環境
- 項目管理和運行時監控
- 實時調試和跟踪功能

### 3. 示例和測試
- 多種應用場景示例（遊戲、對話、研究等）
- 完整的測試套件
- 驗證和評估工具

## 文檔資源

- **研究論文**: `agentscope_project/agentscope_paper.pdf`
- **分析報告**: `agentscope_project/agentscope_report.html`
- **項目總結**: `agentscope_project/agentscope_summary.md`
- **Studio 設置指南**: `agentscope_project/agentscope_studio_setup.md`
- **快速入門指南**: `agentscope_project/how_to_start_agentscope.md`

## 系統要求

- Python 3.8+
- Node.js 14+ (for Studio)
- 支持的操作系統：Linux、macOS、Windows (WSL2)

## 許可證

本項目包含 AgentScope 開源框架，遵循其原始許可證。詳見各子項目的 LICENSE 文件。