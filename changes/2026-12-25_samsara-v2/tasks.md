# Samsara V2｜實作任務與派工順序

**[工具執行環境 T30–T34](#工具執行環境) 已接通，真實宿主行為見[驗收缺口](acceptance.md#安裝後的工具調用)。** RSI Workflow 從 [T23](tasks/T23.md) 開始，依序交接至 [T28](tasks/T28.md)。初版 V2 從 [T00](tasks/T00.md) 開始。統一入口是第一個交付物。本輪結果見[實作審查](implementation-review.md)與[驗收缺口](acceptance.md)。[產品需求](requirements.md) · [目錄與所有權](system-design.md#目錄與所有權) · [Low-level Design](low-level-design.md) · [決策對照](traceability.md) · [Worker 規則](tasks/worker.md)

```text
T00 入口 → T01 比較 → T02 驗證 → T03 接通三條路徑
  T03 → T06 隔離驗證 → T04、T05、T07 各安裝方式 → T08 載入成本 ──┐
  T03 → T09 基準 → T10 回推 → T10A 變更 ────┴→ T11 擴充入口 → T12 委派 → T13 接續
  T09 → T14 記憶 → T14A 本人偏好 → T15 脈絡 ─┐
  T02、T12 → T15A Judge ──────────────────────┴→ 加 T13 → T15B 收尾
  T02 → T16 外部交接、T17 → T18 容量治理
  T15B、T16、T18 → T19 候選 → T20 採用與復原 → T21 升級比較
  T21A 完整入口 → T22 跨宿主與端到端驗收
  T22 基準 → T23 待辦 → T24 認領 → T25 委派 → T26 復原與審查 → T27 入口 → T28 驗收
  T29 唯一入口 → T30 環境 → T31 比較與核對 → T32 權限邊界 → T33 入口整合 → T34 首次調用驗收 → T35 形式化驗證 → T36 驗證策略 → T37 驗證檢查本身 → T38 JSON 輸入契約
  T35、T36、T37 → T39 從預期拓展情境
```

上圖突出主線，完整依賴以表格為準。保留原任務編號，新增 T00、T10A、T14A、T15A、T15B、T21A。T00 → T03 → T11 → T21A → T27 → T29 → T33 → T35 → T36 → T39 依序更新同一份入口檔案，每次都要保留前面已驗證的行為。

## 主 Agent 如何核對交接

- 從下表選卡，點「介面」取得本卡輸入、處理、輸出與重播重點。準備前置卡的實際交付版本、可用位置與未驗項。卡片中的範例不是前置成果。
- 前置尚未完成時，可用已標示的替身驗證局部設計。若這項任務需要真實副作用、安裝或獨立判斷，沒有實測就不能結案為已驗證。
- 共用檔案依序改寫。T03 驗本機組合，再交各宿主試裝。T15 交付載入方法，T21A 才負責接入。T18 提供清理策略，寫入與刪除都由 T17 的同一容量交易執行。
- 交接時依[測試歸屬](tasks/worker.md#測試歸屬)檢查受影響的模組及執行結果，核對原始產物與版本，再選下游卡。主 Agent 不把未授權的外部存取、真實 home 或發布權限傳給 worker。

## 如何派出一張卡

1. 核對目標 checkout 確實包含本輪文件、已清理的 V2 基準與前置產物。不能只靠舊 HEAD 建 worktree。記錄目前版本與未提交差異，隔離並行寫入。前置使用替身時，後續只能主張試驗結果。
2. 依 dry-worker 手冊選路徑與可用後端。每輪給出授權 checkout 的絕對路徑、任務卡、共同規則、所需前置成果與缺口。只授予需要的目錄和命令。若無權限執行測試，主 Agent 補驗。
3. 逐項核對原始證據、新增檔案、實際 diff 和反例。記錄下游可以使用的入口與版本。不要用 worker 的完成回覆替代驗收。

### T00 結構化請求範例

送出前替換工作區與快照。其他卡沿用同一種輸入，附上對應的前置資料及模組測試範圍。

```json
{
  "task": "在 <checkout 絕對路徑> 只實作 changes/2026-12-25_samsara-v2/tasks/T00.md 的統一入口與測試。",
  "context": "基準 <版本與工作樹差異>。先讀 AGENTS.md、tasks/worker.md、tasks/T00.md、low-level-design.md 的共用約定與 T00 節，並核對卡內指定的需求與設計段落。工作目錄為 checkout 根目錄。",
  "requirements": [
    "只寫 skills/samsara/SKILL.md 與 tests/integration/skills/，不變更暫存區。",
    "按卡片順序驗收。若有測試與執行權，在根目錄執行 source .venv/bin/activate && uv run pytest tests/integration/skills/。",
    "回傳變更、輸入與實際觀察、未驗證項、T01 需要的工具識別及 T03 如何擴充同一入口。"
  ]
}
```

## 統一入口與第一個端到端案例

| 任務 | 介面 | 直接前置 | 需求 | 不變條件 |
|---|---|---|---|---|
| [T00 建立唯一入口與最小路由](tasks/T00.md) | [LLD](low-level-design.md#t00) | 無 | R0 R3 R4 | I1 I2 I7 |
| [T01 比較兩份觀察](tasks/T01.md) | [LLD](low-level-design.md#t01) | T00 | R3 R6 | I1 I2 I3 |
| [T02 核對主張與證據](tasks/T02.md) | [LLD](low-level-design.md#t02) | T01 | R6 R12 | I1 I3 |
| [T03 組合修復、審查與接手流程](tasks/T03.md) | [LLD](low-level-design.md#t03) | T01、T02 | R0 R3 R6 R7 | I1 I2 I3 I7 |

## 宿主與成本

T06 已由 pi 改為 [Samsara 自有驗證環境](evaluation-environment.md)。無憑證探測已接入發行副本。真實訂閱調用另需使用者在登入容器完成[首次 OAuth 與人工確認](evaluation-environment.md#首次登入與人工確認)，授權隔離及原生調用尚未實測。

| 任務 | 介面 | 直接前置 | 需求 | 不變條件 |
|---|---|---|---|---|
| [T06 Samsara 隔離驗證與案例重播](tasks/T06.md) | [LLD](low-level-design.md#t06) | T03 | R3 R4 R6 R11 R12 | I1 I2 I3 I7 |
| [T04 Claude Code 安裝與生命週期](tasks/T04.md) | [LLD](low-level-design.md#t04) | T03、T06 | R0 R4 R3 | I1 I2 I7 |
| [T05 Codex 安裝與生命週期](tasks/T05.md) | [LLD](low-level-design.md#t05) | T03、T06 | R0 R4 R3 | I1 I2 I7 |
| [T07 npx skills 安裝與生命週期](tasks/T07.md) | [LLD](low-level-design.md#t07) | T03、T06 | R0 R4 R3 | I1 I2 I7 |
| [T08 量測索引與按需載入成本](tasks/T08.md) | [LLD](low-level-design.md#t08) | T04、T05、T06、T07 | R3 R8 | I1 I3 |

## 工作基準、入口與執行

| 任務 | 介面 | 直接前置 | 需求 | 不變條件 |
|---|---|---|---|---|
| [T09 對齊專案基準與名詞](tasks/T09.md) | [LLD](low-level-design.md#t09) | T03 | R1 R7 | I2 I3 I4 |
| [T10 回推必要條件與探索預算](tasks/T10.md) | [LLD](low-level-design.md#t10) | T09 | R2 | I1 I3 |
| [T10A 組合 Kickoff、Feature 與既有系統變更](tasks/T10A.md) | [LLD](low-level-design.md#t10a) | T10 | R1 R2 R5 R6 R7 | I1 I2 I3 I7 |
| [T11 在既有入口整合變更與調查](tasks/T11.md) | [LLD](low-level-design.md#t11) | T03、T08、T10A | R0 R1 R2 R3 R7 R8 | I1 I2 I3 I7 |
| [T12 委派前核對能力與授權](tasks/T12.md) | [LLD](low-level-design.md#t12) | T11 | R5 | I2 I3 |
| [T13 中斷後接續與衝突處理](tasks/T13.md) | [LLD](low-level-design.md#t13) | T12 | R5 R7 | I1 I2 |

## 記憶與收尾

| 任務 | 介面 | 直接前置 | 需求 | 不變條件 |
|---|---|---|---|---|
| [T14 記憶分區與容量控制](tasks/T14.md) | [LLD](low-level-design.md#t14) | T09 | R8 | I2 I4 |
| [T14A 提煉本人理念與可撤回的 Profile 差異](tasks/T14A.md) | [LLD](low-level-design.md#t14a) | T14 | R8 R13 | I2 I4 |
| [T15 選取脈絡與交接記憶](tasks/T15.md) | [LLD](low-level-design.md#t15) | T08、T11、T14、T14A | R7 R8 | I2 I4 |
| [T15A 核對 Judge 契約與獨立判斷](tasks/T15A.md) | [LLD](low-level-design.md#t15a) | T02、T12 | R6 R14 | I1 I2 I3 I4 |
| [T15B Session 收尾、失敗提煉與補做](tasks/T15B.md) | [LLD](low-level-design.md#t15b) | T13、T15、T15A | R7 R8 R13 R14 R15 | I1 I2 I3 I4 I5 |

## 評估、RSI 與整體驗收

T00–T22 交付既有 V2 基準。後續派工見 [RSI Workflow](#rsi-workflow)。

| 任務 | 介面 | 直接前置 | 需求 | 不變條件 |
|---|---|---|---|---|
| [T16 外部評估交接與版本核對](tasks/T16.md) | [LLD](low-level-design.md#t16) | T02 | R12 R6 | I1 I2 I3 |
| [T17 日誌總量與並行預留](tasks/T17.md) | [LLD](low-level-design.md#t17) | T02 | R10 R6 | I4 I6 |
| [T18 清理、拒寫與故障隔離](tasks/T18.md) | [LLD](low-level-design.md#t18) | T17 | R10 | I4 I5 I6 |
| [T19 建立可追溯的 RSI 候選](tasks/T19.md) | [LLD](low-level-design.md#t19) | T16、T18、T15B | R9 R10 | I2 I3 I5 I6 |
| [T20 隔離驗證、採用與復原](tasks/T20.md) | [LLD](low-level-design.md#t20) | T13、T16、T19 | R9 R12 | I1 I2 I3 I5 I6 |
| [T21 模型升級與能力退役試驗](tasks/T21.md) | [LLD](low-level-design.md#t21) | T08、T20 | R11 R3 | I1 I3 I5 |
| [T21A 接回完整 Session 與改善分支](tasks/T21A.md) | [LLD](low-level-design.md#t21a) | T11、T15B、T21 | R0 R3 R4 R5 R7 R8 R9 R11 R13 R14 R15 | I1 I2 I3 I4 I5 I6 I7 |
| [T22 跨任務驗收與缺口清單](tasks/T22.md) | [LLD](low-level-design.md#t22) | T21A | R0–R15 | I1–I7 |

## RSI Workflow

先讀[啟動、委派與跨 Session 互斥決策](rsi-workflow.md)。T22 提供既有產物與未驗清單，無須等待真實訂閱試驗通過。T23–T26 依序修改同一個 `workflow.py`，T27 才接回統一入口。T28 以新快照獨立驗收。既有工作樹中的試作可供核對，各卡依實際差異及重播證據判定完成度。

| 任務 | 介面 | 直接前置 | 需求 | 不變條件 |
|---|---|---|---|---|
| [T23 建立專案 RSI 待辦與來源去重](tasks/T23.md) | [LLD](low-level-design.md#t23) | T22 | R8 R9 R10 R14 R15 | I1 I2 I4 I5 I6 |
| [T24 實作逐項 Atomic Claim 與釋鎖](tasks/T24.md) | [LLD](low-level-design.md#t24) | T23 | R9 R10 R15 | I1 I2 I5 I6 |
| [T25 委派唯讀 RSI Worker 並綁定回執](tasks/T25.md) | [LLD](low-level-design.md#t25) | T24 | R5 R9 R15 | I1 I2 I3 I5 I6 |
| [T26 核對中斷工作、隔離試驗與人工決定](tasks/T26.md) | [LLD](low-level-design.md#t26) | T25 | R5 R7 R9 R12 R15 | I1 I2 I3 I5 I6 |
| [T27 在統一入口接入 RSI 三種模式](tasks/T27.md) | [LLD](low-level-design.md#t27) | T26 | R0 R3 R5 R9 R14 R15 | I2 I4 I5 I6 I7 |
| [T28 跨 Session 與宿主驗收 RSI Workflow](tasks/T28.md) | [LLD](low-level-design.md#t28) | T27 | R0 R4 R5 R6 R9 R10 R15 | I1 I2 I3 I4 I5 I6 I7 |

## 公開入口收斂

| 任務 | 介面 | 直接前置 | 需求 | 不變條件 |
|---|---|---|---|---|
| [T29 將比較與核對收進唯一入口](tasks/T29.md) | [LLD](low-level-design.md#t29) | T28 | R0 R3 R4 R6 | I1 I2 I3 I7 |

## 工具執行環境

先讀[安裝後如何執行工具](runtime.md)。基準為 T29。T30–T32 串行交接同一個執行入口。T33 才調整技能索引。T34 從已安裝的副本重播，不把函式測試等同 Agent 使用成功。

| 任務 | 介面 | 直接前置 | 需求 | 不變條件 |
|---|---|---|---|---|
| [T30 離線尋找可用的 Python](tasks/T30.md) | [LLD](low-level-design.md#t30) | T29 | R3 R4 | I2 I7 |
| [T31 接通比較與證據核對](tasks/T31.md) | [LLD](low-level-design.md#t31) | T30 | R3 R4 R6 | I1 I2 I3 I7 |
| [T32 隔離純資料操作與宿主權限](tasks/T32.md) | [LLD](low-level-design.md#t32) | T31 | R5 R8 R9 R10 R12 R14 R15 | I1 I2 I3 I4 I5 I6 |
| [T33 讓統一入口使用內部執行契約](tasks/T33.md) | [LLD](low-level-design.md#t33) | T32 | R0 R3 R4 R5 R9 R15 | I1 I2 I3 I7 |
| [T34 重播安裝後的首次調用](tasks/T34.md) | [LLD](low-level-design.md#t34) | T33 | R0 R3 R4 R5 R6 R9 R15 | I1 I2 I3 I6 I7 |

## 驗證方法與策略

| 任務 | 介面 | 直接前置 | 需求 | 不變條件 |
|---|---|---|---|---|
| [T35 按需驗證 TLA+ 模型與 Lean 定理](tasks/T35.md) | [LLD](low-level-design.md#t35) | T34 | R0 R1 R3 R4 R6 | I1 I2 I3 I7 |
| [T36 依風險選擇驗證方法](tasks/T36.md) | [LLD](low-level-design.md#t36) | T35 | R0 R1 R3 R4 R6 | I1 I2 I3 I7 |
| [T37 驗證檢查本身並分離案例規則](tasks/T37.md) | [LLD](low-level-design.md#t37) | T36 | R3 R4 R6 R9 R15 | I1 I2 I3 I7 I8 |
| [T38 為比較與判定工具提供可驗證的 JSON 輸入契約](tasks/T38.md) | [LLD](low-level-design.md#t38) | T37 | R3 R4 R6 | I1 I2 I3 I7 I8 |
| [T39 從 Human 的預期拓展產品與功能情境](tasks/T39.md) | [LLD](low-level-design.md#t39) | T35、T36、T37 | R0 R1 R2 R6 R7 R9 | I1 I2 I3 I7 I8 |

## 執行邊界

[八項待決問題](traceability.md#八項待決問題)可用隔離試驗進行比較。未獲授權不得啟動常駐接點、掃描真實個人資料、進行付費調用、修改安裝快取或發布。T22 報告仍缺的證據，不自動開啟永久 RSI。
