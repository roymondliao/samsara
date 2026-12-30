# RSI 如何啟動，以及誰能改善同一項

2026-12-28 · V2 設計決策 · [需求 R9、R15](requirements.md) · [系統設計](system-design.md#agent-rsi) · [派工順序](tasks.md#rsi-workflow) · [低階設計](low-level-design.md#t23)

**決策**　沿用 Samsara 統一入口。使用者可以定期主動要求改善，也可授權主對話在首次符合條件的任務委派一項。手動處理和背景委派共用同一把項目鎖。一般工作不等 RSI 完成。

## 何時執行

| 討論過的時機 | 取捨 | V2 的行為 |
|---|---|---|
| 使用者定期調用 | 時機與成本由人控制，容易忘記 | 隨時支援列出待辦、指定改善、審查結果及復原 |
| 開始 Session | 開啟視窗時，Skill 可能尚未載入 | 等主對話首次透過 Samsara 處理該專案符合條件的任務，最多檢查一次 |
| 關閉 Session | 需要依賴宿主事件，中斷時可能沒有通知 | 更正發生或交付前，依授權記下可重查的證據。下次只接續已留下的紀錄 |

V2 不安裝 hooks，不引入排程、常駐程序或設定用 CLI。完全沒進入 Samsara 的 Session 不會自動維護。直接調用單一工具、唯讀任務及 subagent 不觸發例行檢查。

## 使用者如何控制

| 模式 | 使用者可以怎麼說 | 行為邊界 |
|---|---|---|
| `manual` | 「只有我要求時才整理 RSI。現在列出待辦。」 | 列出後停止。指定處理才認領 |
| `suggest`（預設） | 「有待改善項目時提醒我。」 | 只提示待辦或待審數量，不派工、不認領 |
| `delegate` | 「這個專案允許背景分析一項 RSI，只交提案。」 | 核對範圍、證據、版本、預算與宿主能力，至多派一位唯讀 worker |

模式本身不授予讀寫或付費權限。缺少可信的 Session 識別時只接受明示維護。缺少背景能力或授權時延後，主對話繼續使用者的任務。worker 不得再派工、修改來源、自評或自行採用。

## 讀報告與復原試驗

同一份「測試全部通過」的結果，先確認受測版本，再看現在是否有獲授權且已套用的試驗。報告本身不授權修改任何狀態。

| 情境 | 可以下的結論 | 下一步與停止點 |
|---|---|---|
| 只審查舊報告，沒有當時的載入紀錄 | 無法確認候選效果，該主張為 `unknown` | 指出缺少哪一版的載入證據，停止。不要停用、復原、認領或重跑。 |
| 已套用隔離候選，重載後仍是舊版 | 本次試驗為 `unconfirmed`。舊版通過或失敗都不能證明候選的行為 | 先核對程式回傳的復原結果。若已復原，核對版本即可。若復原不完整，保留認領，交代尚未排除的影響與衝突。 |
| 已確認候選生效，觀察到有效反例 | 受影響的主張為 `fail`，即使其他主張未知也應拒絕候選 | 保留反例與其餘缺口。僅在已套用的隔離試驗內處理本次變更，不覆蓋他人修改。 |

交接時把下列三個問題分開回答，不要只寫「pending」。

| 問題 | 依據與狀態 |
|---|---|
| 證據支持哪個主張？ | [證據判定](../../skills/samsara/references/improvement-strategies.md#compare-the-effect)對各主張給出 `pass`、`fail` 或 `unknown`。 |
| 候選能進入隔離試驗嗎？ | [試驗決策](../../skills/samsara/playbooks/improvement.md#work-on-a-candidate)的 `pending` 表示前提尚缺，`reject` 表示拒絕，`trial` 只允許進入本次隔離試驗。 |
| 這項工作還能被其他 Session 認領嗎？ | [Inbox](../../skills/samsara/references/rsi.md#reconcile-and-release) 只有 `pending` 可供認領。試驗決策不直接改動這個狀態。 |

例如 Worker 已完成提案，但缺少候選載入證據，試驗決策可以是 `pending`。若回執、實際設定和副作用都已核清，且提案與結果已有不可變的引用，便可將缺口一併送入 Inbox 的 `review`。已完成的委派不能退回 `pending` 讓其他 Session 重做。若工作是否停止仍不明，維持 `claimed`。

## 兩個 Session 同時發現同一個缺陷

假設某次驗證只檢查收尾值 99 MB，漏掉過程中的峰值 102 MB。兩個 Session 都取得同一筆原始驗證紀錄。

| 時間 | Session A | Session B | 同一項目的狀態 |
|---|---|---|---|
| 1 | 讀到待辦版本 1 | 讀到待辦版本 1 | `pending` |
| 2 | 原子認領成功，取得操作識別 A1 | 用版本 1 認領失敗，收到 `busy` | `claimed(A1)` |
| 3 | 派一位 worker 提案，保存宿主回執 | 繼續主工作，不能接手這項 | `claimed(A1)` |
| 4 | 核對結果及隔離重播，送審並釋鎖 | 下次讀到待審，不能重做 | `review` |
| 5 | 使用者核對差異與證據後決定 | 讀到同一決定 | `approved` 或 `rejected` |

**鎖的範圍**　以穩定的專案識別和原始事件識別認定同一項。改寫摘要不會建立新項。不同來源即使描述相似也不自動合併。互斥保證限共用同一個本機儲存目錄的 Session。各自隔離的 HOME 無法共享這把鎖。

**為何需要持久認領**　派工之後，執行認領的短程序通常已經退出。只依賴程序鎖會提早解鎖。共用目錄鎖只保護版本核對和原子寫入，工作期間由持久的項目狀態記住持有者與操作識別。其他項目仍能進行。

**中斷時**　如果 A 在第 3 步失聯，B 不能依時間推定工作已停止。先按 A1 查核宿主回執與實際效果。跨 Session 復原還需明示授權。確認可安全重試才釋鎖回到 `pending`。B 重新認領後會取得 B1，此後遲到的 A1 不得寫入結果或釋放 B1。查不到結果就保留鎖並呈報缺口。

## 如何驗收

2026-12-30 補充。以 `e1943fa` 加本次指引和測試變更，在根目錄重播以下案例。

```sh
source .venv/bin/activate
uv run pytest tests/integration/verification/test_evidence_pipeline.py::test_isolated_checker_improvement_and_recovery \
  tests/integration/rsi/test_adoption.py::test_removing_an_instruction_requires_exposure_and_preserved_behavior \
  tests/integration/rsi/test_adoption.py::test_host_still_old_or_unknown_disables_candidate \
  tests/integration/rsi/test_adoption.py::test_host_crash_counts_as_unknown \
  tests/integration/rsi/test_workflow.py::test_delegated_completion_and_release
```

五項通過。缺證時判定為 `unknown`，決策為 `pending`，認領及試驗目錄不變。宿主仍載入舊版且回報全數通過時，程式仍復原候選。宿主無法回覆時，檔案雖已還原，復原狀態仍為 `partial`。已完成的 Worker 無法退回待辦，第二個 Session 無法接手，核對後可送審。這些是程式與宿主替身的檢查，尚未重測 Agent 對新版文字的理解。

### 原始工作流程驗收

以 T22 的現有驗收報告為基準，依序派出六張新卡。T15B 的收尾試驗與 T21A 的入口整合保留原範圍。這次的觸發時機由 T27 接手。

| 新任務 | 沿用的能力 | 必須看見的結果 |
|---|---|---|
| [T23 專案待辦](tasks/T23.md) | T15B 原始證據、T17 容量交易 | 同一事件只記一次。缺來源不補造，專案之間不洩漏 |
| [T24 Atomic Claim](tasks/T24.md) | T23 紀錄與版本 | 同版本只有一方成功。程序退出後鎖仍有效。不同項目能各自認領 |
| [T25 背景委派](tasks/T25.md) | T12 權限核對、T24 認領 | 未授權零派工。競爭時最多一次。回執不明不重送 |
| [T26 復原與審查](tasks/T26.md) | T13 效果核對、T19–T20 隔離試驗 | 遲到的 A1 不能解除 B1。決定綁定確切結果，核准不自動發布 |
| [T27 統一入口](tasks/T27.md) | T21A 路由、T23–T26 操作 | 三種模式各守邊界。單一工具與唯讀工作不觸發維護 |
| [T28 獨立驗收](tasks/T28.md) | T06 隔離環境、T22 基準 | 分列程序、容器與真實宿主證據，替身成功不能證明模型遵循 |

重播方式見[驗證環境](evaluation-environment.md#rsi-跨-session-互斥)。實際通過與未驗項記在[驗收紀錄](acceptance.md)。
