# 一般協作由 Harness 執行

基準為 `4c25bd2`。Samsara 提供判斷與交接指引。Main Agent 對目標、分工、驗證與整合負責。各家 Harness 依原生機制處理模型、權限、執行環境、建立、停止及接續。這項決定取代 T12、T13 將一般工作綁定固定派工欄位的做法。

## 以這個 repo 的審查為例

同一版入口曾交給 Claude Code 和 Codex 各自解讀。兩者都能區分錯字和權限變更，但都曾把「本專案待改善項目」預設為 RSI。這次的驗收目標是讓另一位讀者能從任務對象與實際產物決定下一步。只拿到文字回覆時，主對話仍須對照原文與測試，不因兩份結論相同就宣稱已驗證。

```mermaid
flowchart LR
    A[主對話確認目標與權限] --> B{委派能解決什麼問題？}
    B -->|單一明確產物| C[一位負責人]
    B -->|互不干擾的產物| D[分開並行]
    B -->|同一問題有多種做法| E[各自提出候選]
    C --> F[Harness 依原生能力執行]
    D --> F
    E --> F
    F --> G[主對話核對成果與缺口]
    G --> H[整合後重新驗證]
    B -->|沒有額外收益| I[主對話直接處理]
```

借鏡 pstack 的 [Worker](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/poteto-mode/worker.md)、[Swarm](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/swarm/SKILL.md) 與 [Arena](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/arena/SKILL.md)。不綁定模型名稱、固定人數、特定工具參數或額外安裝步驟。

## 實作與反例

| 情境 | 驗收方式 |
|---|---|
| 使用者授權原生唯讀協作，宿主不提供自訂收據 | [一般委派](../../skills/samsara/playbooks/delegate.md)可交付明確範圍與證據要求，無需執行 Python。若涉及私密內容且隔離不可確認，仍不可交出資料。 |
| 兩個候選都要修改同一檔案 | [協作方式](../../skills/samsara/references/collaboration-patterns.md)要求隔離版本或只交提案。交叉整合後重驗，不能同時寫同一工作樹。 |
| 本機測試已停止，另一個 Worker 寫入逾時 | [復原](../../skills/samsara/playbooks/resume.md)可重跑確認無副作用的唯讀測試。Worker 尚可能寫入時保留未決狀態，不能另派人覆蓋。 |
| 只列專案待辦，或只列 RSI inbox | 前者依專案紀錄，後者依 [RSI](../../skills/samsara/references/rsi.md) 的讀取授權，不要求先提失敗證據，也不取得鎖。背景提案仍需互斥與可查證的工作狀態。 |
| 同樣是兩個耗時，或同樣是修改下載權限 | 依要求的結論區分算術與正式比較。依評估對象區分設計風險和已有變更的審查。僅評估不得修改。 |

一般派工不再依賴 `dispatch-preflight`、`dispatch-record-reply`。為相容既有資料檢查和保留 RSI 的跨 Session 保護，保留既有工具。它們不能建立 Agent 或授予權限。獨立 Judge 的隔離證據要求不變。

## 驗收紀錄

2026-12-30，以基準加本輪變更驗證。依[清單算法](../../tools/verification/release.py)，發行副本含 77 個檔案，摘要為 `e936e1dbda4e2feb29b345132323b7cd3e407cd137dabbae728976402e1173cd`。

- [安裝副本](../../tests/integration/skills/test_installed_release.py)的新增測試先在舊版失敗，指出缺少 Worker、協作模式與復原連結。新版通過，兩份參考資料由委派手冊按需引用。一般委派與復原指引沒有直接依賴腳本或 Runtime 手冊。
- [RSI 工作流程](../../tests/integration/rsi/test_workflow.py)與[工具測試](../../tests/integration/skills/test_runtime.py)確認明確列出不派工、回覆遺失不重派及資料檢查不啟動 Worker。未修改 RSI 程式。
- 入口檔案從 6,121 增至 6,421 bytes。委派原則及手冊合計從 4,251 降至 2,301 bytes。此數字不含按需查閱的參考資料，不能換算成宿主的實際 token 或判斷任務是否更快。

根目錄重播以下完整測試，583 項通過，13 項選用的 TLC／Lean 測試略過。包含 Docker 安裝與文件站檢查。尚未在新版本重播真實跨 Agent 委派、同步寫入或故障回復。

```sh
source .venv/bin/activate
SAMSARA_DOCKER_TEST=1 uv run pytest
```
