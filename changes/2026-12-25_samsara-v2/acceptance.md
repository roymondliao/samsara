# Samsara V2 跨任務驗收

2026-12-29 · [需求](requirements.md) · [實作審查](implementation-review.md) · [重播步驟](evaluation-environment.md#重播命令)

**整體判定為未知，暫不發布。** 下表分列已驗證的部分及完整需求尚缺的證據。兩個宿主尚未驗證真實訂閱、模型選路或完整工作階段。外部評估與永久採用仍關閉。

T35 快照設定[形式化工具鏈](evaluation-environment.md#形式化驗證)後執行 `source .venv/bin/activate && SAMSARA_DOCKER_TEST=1 uv run pytest`，全套 557 項通過，包含實際 TLC、Lean 及 Docker 安裝重播。以下是自建案例的驗收器校準結果。尚未進行真實 Agent 配對實驗。

| 案例 | 已觀察的結果 | 證據界線 |
|---|---|---|
| [全程容量](evaluation-environment.md#日誌容量與錯誤宣告) | 780 組完整歷程皆符合獨立判準，另 5 組收尾值皆無法判定峰值。102 → 99 MB 仍屬超限 | 直接執行兩個 Python 工具，不代表 Agent 會自行選用 |
| [健康檢查](evaluation-environment.md#服務變更與既有路由) | 原始版本首步 404，正確版本通過。誤開 POST 與誤判子路徑分別在第 3、4 步被抓到，最後一步皆為 200 | 四個本機對照版本。只驗實際 HTTP 回應，不代表模型實作能力 |

## 受測版本

基準為 `06f86a6` 加上 T39 的工作樹變更。[發行副本](../../tools/verification/release.py)包含 50 個檔案。單一入口的索引 265 bytes，入口正文 5,119 bytes，按需載入的 runtime.md 為 5,534 bytes。這是檔案用量，宿主實際讀取量與 token 成本未知。

```text
SHA-256  e252a4059afccbd49819b7c5d1f8251327b4b50c66393f39f0732239c17879a3
```

[發行測試](../../tests/integration/skills/test_installed_release.py)已核對入口與適用手冊對兩份原則的引用。[缺件測試](../../tests/integration/verification/test_release.py)已確認漏掉任一份原則會阻擋打包。[五個行為案例](evaluation-environment.md#可讀性與資訊呈現的行為案例)尚未由真實 Agent 與獨立讀者驗證。

## 兩個宿主與 npx skills 安裝

2026-12-28 [單一映像對照](evaluation-environment.md#有無安裝-samsara-的對照)使用 `samsara-verification:1.0.1`，映像 ID 為 `sha256:cbc28341bc16eead85fed58583410d6aeadc07ff269e01b04b013518a5065342`。兩個宿主各自確認對照組沒有 Samsara、安裝組能列出外掛，且兩組的服務程式與任務檔雜湊相同。尚未取得模型實作的服務或功能分數。

每條路徑使用獨立的斷網容器與全新 HOME。[T29](tasks/T29.md) 核對兩個宿主更新後的實際快取，都僅有 `samsara/SKILL.md`，三份 TOOL.md 與所需腳本齊全，比較工具含新版標記。檢查安裝 A、更新 B、移除及對照檔。另以替身提供登入成功訊號、試驗授權和預算，刻意缺少本人確認。

| 受測工具 | 原生 CLI 結果 | 未確認時的模型請求 | 真實訂閱與每輪檢查 |
|---|---|---|---|
| [Claude Code 2.1.358](../../tools/verification/package-trial.sh) | 更新後列出 B，移除後清單無該項 | 0，阻擋 | 未驗 |
| [Codex 0.180.0](../../tools/verification/package-trial.sh) | 更新後快取含 B，移除後未啟用 | 0，阻擋 | 未驗 |
| [npx skills 1.12.2](../../tools/verification/package-trial.sh) | 兩個專案各有一個入口與兩個工具。更新、移除第一份後，第二份仍保有原版本 | 不適用 | 不適用 |

T06 尚缺已審查的登入映像、可信的授權轉接及每輪檢查。兩個宿主都需要使用者在[登入容器](../../tools/verification/LOGIN.md)自行完成首次 OAuth，確認帳號、組織與訂閱。安裝測試不會讀取主機憑證。Claude 公開目錄檢查另指出專案缺少授權檔，pstack 的 MIT 授權僅涵蓋借用內容。

## 安裝後的工具調用

[T30–T34](tasks.md#工具執行環境) 的[安裝副本測試](../../tests/integration/skills/test_runtime.py)與[斷網重播](../../tools/verification/package-trial.sh)通過。[執行契約](../../skills/samsara/references/runtime.md)與[重播命令](evaluation-environment.md#工具執行環境)可供獨立核對。

| 層級 | 實際觀察 | 限制 |
|---|---|---|
| macOS 本機 | 隔離 HOME 中先驗無合格版本時回 127，再使用已存在的 uv 管理版 CPython 3.12、3.13、3.14 重播兩份 TOOL.md。與純函式一致，前兩版拒絕 3.14 專用檢查 | 使用既有直譯器，未下載新版本 |
| Linux 容器 | 由 Claude Code、Codex 實際安裝與更新後的快取及 npx skills 專案副本執行兩項操作。唯讀副本也通過，程式檔案內容及原始任務輸入未變 | 使用映像內的 CPython 3.14，未測原生 Windows |
| 證據與邊界 | 比較差值 −3 MB。峰值 102 MB 對上限 100 MB 回 fail，收尾值不足時回 unknown。拒絕多餘授權、重複鍵、錯誤型別、非有限數值、超限請求、跨根連結及未列名操作 | 派工與評估只驗資料，不具有獨立授權或實際送出效果 |
| 真實 Agent | Claude Code 與 Codex 均未驗證由模型自主選路、詢問授權、協助下載、拒絕後停止及復原原始任務 | 宿主安裝與腳本重播通過，無法據此推定模型行為 |

### JSON 輸入契約

2026-12-29 在 T38 快照啟用 venv，執行 `uv run pytest tests/unit/skills tests/integration/skills tests/integration/verification`，296 項通過。再以 `SAMSARA_DOCKER_TEST=1 uv run pytest` 重播全套，569 項通過，包含 Claude Code、Codex 與 npx skills 的離線安裝檢查。兩輪均未設定形式化工具鏈，略過 TLC 5 項與 Lean 8 項。

[T38](tasks/T38.md) 使用 `jsonschema 4.26.0` 在開發環境交叉檢查兩份 Schema、TOOL.md 的原始封包和發行副本。[指定測試](evaluation-environment.md#json-輸入契約)涵蓋自訂指標、缺證與拒絕輸入。兩份 Schema 在暫存副本把 metric 改成布林後，均被測試定位到對應操作與欄位。移除任一份檔案皆會阻擋打包。這些檢查無法證明 Agent 一定會讀取 Schema 或產生正確的觀察。

## 從預期拓展情境

[T39](tasks/T39.md) 在上述工作樹設定 Java 與 TLC 後執行 `source .venv/bin/activate && SAMSARA_DOCKER_TEST=1 uv run pytest`，576 項通過，8 項 Lean 測試因未設定工具鏈略過。

| 驗證範圍 | 觀察 | 限制 |
|---|---|---|
| [發行副本](../../tests/integration/skills/test_installed_release.py) | 四份手冊能找到同一份情境拓展指引，入口仍有八條路由。Claude Code、Codex 和 npx skills 的安裝副本包含該檔 | 檔案可達不保證模型選用 |
| [認領互斥](../../tests/integration/skills/test_runtime.py) | TLC 檢查雙 Session 的 8 個可達狀態。移除互斥條件後取得三步反例，照其順序向安裝副本認領，第二次為 busy | 這個模型不包含跨機器或重試 |
| [實作拓展案例](../../tests/integration/rsi/test_workflow.py) | 同一版雙程序競爭，以及換手後舊操作遲到均符合各自規則 | 重播既有程式案例，未驗證 Agent 自主推導能力 |

[Human 與 Agent 的情境走查](evaluation-environment.md#從預期拓展情境)仍待真實宿主驗證。特別核對 Agent 是否保留未定政策、避免重問、遵守預算，以及能否把已確認規則對應到適當的驗證方法。

## 驗證策略

[T37](tasks/T37.md) 在未配置形式化工具鏈時執行 `source .venv/bin/activate && SAMSARA_DOCKER_TEST=1 uv run pytest`，561 項通過，略過 TLC 5 項及 Lean 8 項。[重播指引](evaluation-environment.md#檢查驗證機制)涵蓋安裝後的兩個工具與原生測試。直接調用 `check-evidence`，96 → 99 → 99 通過，96 → 102 → 99 失敗。僅有收尾值、缺少量測條件或缺少事先約定的序列判準皆回傳 unknown。量測方法使用布林值時回傳 invalid。受測資料為合成序列，不代表工具能自行驗明資料來源或觀察範圍。

[T36](tasks/T36.md) 共用手冊整合後，移除三個形式化工具鏈環境變數，以 `source .venv/bin/activate && SAMSARA_DOCKER_TEST=1 uv run pytest` 重跑。549 項通過，略過 TLC 5 項和 Lean 8 項。本段紀錄屬先前的 T36 快照。下節另列先前快照的形式化驗證紀錄。

- [發行副本](../../tests/integration/skills/test_installed_release.py)的變更、修復、審查均連到共用驗證策略，直接操作形式化工具的路由仍可使用。
- [HTTP 路由](../../tests/e2e/verification/test_health_endpoint.py)、[配額判定](../../tests/integration/skills/test_evidence_composition.py)及[雙程序競爭](../../tests/integration/rsi/test_workflow.py)不依賴形式化工具鏈。測試能校準這些案例，真實 Agent 是否能自行選擇足夠的方法仍待[行為驗收](evaluation-environment.md#驗證策略)。

## 形式化驗證

[T35](tasks/T35.md) 用 [Samsara 安裝副本](../../tests/integration/skills/test_runtime.py) 調用 Java 20.0.1、TLC 2.19（TLA+ tools 1.7.4）與 Lean 4.34.1。工具鏈下載到測試暫存目錄，依 pstack 固定的 SHA-256 核對。這一輪驗證的是 macOS 主機的實際驗證器及 Docker 內的發行內容。未透過訂閱模型調用。

| 輸入 | 觀察 | 結論範圍 |
|---|---|---|
| [雙 Session 模型](../../tests/fixtures/formal/Claim.tla) 與 [Exclusive](../../tests/fixtures/formal/Claim.cfg) | 8 個可達狀態，佇列清空，未發現違規 | A、B 各可認領一次，未涵蓋中斷、重試與跨機同步 |
| 移除認領前的空集合條件 | 三步反例，無持有者 → 一位持有者 → 兩位同時持有 | 變異模型違反互斥。另用[雙程序競爭](../../tests/integration/rsi/test_workflow.py)核對實作 |
| 死鎖、活性違規與空初始集合 | 前兩者為 fail，空集合即使 TLC 退出 0 仍為 unknown | 不能只讀退出碼 |
| [Samsara.reservedPeak](../../tests/fixtures/formal/Capacity.lean) | 定理編譯成功，獨立讀回的傳遞公理集合為空 | 若 used + peak ≤ limit 且 allocated ≤ peak，則 used + allocated ≤ limit。實際峰值是否完整仍由[配額測試](../../tests/unit/rsi/test_quota.py)核對 |
| Lean 反例 | 間接 sorry、自訂公理及 native_decide 均為 fail。非定理、從外部匯入的同名目標、找不到定理或編譯錯誤均為 unknown | 未通過信任政策不代表命題為假 |

移除三個工具鏈環境變數後，僅跑[判定測試](../../tests/unit/skills/test_formal.py)與 Runtime 整合測試，35 項通過，13 項真實工具測試略過。完整重播方式見[環境說明](evaluation-environment.md#形式化驗證)。

### 從性質追溯到實作

T36 調整為共用驗證策略前，以 Java、TLC 和 Docker 重跑上方全套命令，554 項通過，8 項 Lean 測試因這輪未配置工具鏈而略過。未驗證真實 Agent 能否自行選路、建模和撰寫測試。[重播指引](evaluation-environment.md#從模型反例到實作)列出實作位置、命令與另驗情境。

| 性質 | Level 1 設計驗證 | Level 2 實作符合性 |
|---|---|---|
| 同一項目的認領互斥 | 先前 TLC 完成 8 個可達狀態。移除互斥檢查後出現三步反例 | [安裝副本重播](../../tests/integration/skills/test_runtime.py)依 TLC 反例的順序對同一項目呼叫兩次，首位取得認領，次位收到 busy，持有者不變。[雙程序測試](../../tests/integration/rsi/test_workflow.py)另驗證兩種競爭情境。未窮舉排程 |
| 配額預留 | 上述 T35 的 Lean 結果限原定理。T36 未重跑 Lean | [原生測試](../../tests/unit/rsi/test_quota.py)從 97 MB 寫入 1 MB，預留 3 MB 時寫入成功，超出上限 1 byte 時拒絕，預留不足 1 byte 時拒絕。移除鎖的對照組測得 102 MB。未證明所有寫入路徑 |

## RSI 跨 Session 互斥

[T23–T28](tasks.md#rsi-workflow) 的本機與容器重播通過。真實宿主的背景委派仍未驗證。

| 範圍 | 實際結果 |
|---|---|
| T23 待辦 | 同來源改寫摘要不重開，跨專案相同事件分開保存。缺授權、目錄連結、超額均拒寫 |
| T24 認領 | 手動與背景、背景與背景各以兩個程序競爭。落敗方取得 `busy`，沒有操作識別和派工 |
| T25 委派 | 過期授權、重查期間撤權、同時提供兩條派工路徑時均未派工。回執保存失敗時保留認領 |
| T26 復原 | 缺回執或跨持有者時，僅提供授權仍不能釋鎖。已完成的委派不能直接重排。人工決定須對應送審結果 |
| T27 入口 | 缺少 RSI 參照、程式或直接載入依賴時完整副本停止打包。已安裝副本移除 RSI 參照後獨立比較仍可運作。按需參照 rsi.md 為 5,653 bytes，session-end.md 為 2,230 bytes |
| T28 容器 | [六步重播](evaluation-environment.md#rsi-跨-session-互斥)依序得到 claimed、busy、blocked、pending、claimed、blocked。最後仍由 B 持有 |

[兩個獨立程序](../../tests/integration/rsi/test_workflow.py)同時讀完同一版待辦後競爭認領。兩個背景請求合計只呼叫派工替身一次，另一方回傳 `busy`。回覆遺失時鎖仍有效，復原再認領後舊操作無法解鎖。[容器重播](../../tests/e2e/verification/test_docker.py)確認第一個程序退出後第二個仍收到 `busy`。[隔離試驗](../../tests/integration/verification/test_evidence_pipeline.py)確認復原與人工核准後，來源保持原樣。

測試只涵蓋共用本機儲存的程序。首次進入判斷由主對話執行，派工、授權與回執由宿主提供。Claude Code 與 Codex 均未以真實訂閱驗證首次選路、背景回執與中斷復原。跨主機或獨立 HOME 不在本機互斥保證內。

## 需求與不變條件

依[需求](requirements.md)同編號的判準核對。表內連結指向實際執行的測試或產品文件。標示「未驗」的行為不得列入通過。

| 需求 | 任務 | 已核對的結果 | 未驗證的部分 |
|---|---|---|---|
| R0 統一入口 | T00、T11、T21A、T27、T29、T33、T35、T36、T39 | [發行副本](../../tests/integration/skills/test_installed_release.py)八個路由和內部連結可解析 | Agent 是否依意圖選路、按需載入 |
| R1 專案理解 | T09、T10A、T39 | [變更手冊](../../skills/samsara/playbooks/change.md)連到共同基準與回推 | 面對模糊需求或文件衝突時是否先釐清 |
| R2 回推 | T10、T39 | [設定檔](../../skills/samsara/references/defaults.json)預設項目存在，限制值為正整數 | 真實規劃、分支收斂及覆寫規則 |
| R3 內部工具 | T01、T02、T07、T08、T29、T31 | [工具組合](../../tests/integration/skills/test_evidence_composition.py)、單入口安裝及[檔案用量](../../tests/integration/experiments/test_context_catalog.py)已驗 | 真實選用、讀取量與 token 成本 |
| R4 分發 | T04、T05、T06、T07、T30、T34 | [原生安裝及隔離](../../tests/e2e/verification/test_docker.py)結果見上表 | 首次人工登入、訂閱隔離與新對話生效 |
| R5 委派 | T12、T13、T32 | [派工檢查](../../tests/unit/skills/test_dispatch.py)拒絕越權、過期和衝突請求 | 宿主實際模型、派工及中斷接續 |
| R6 審查 | T02、T03、T35、T36、T37、T39 | [判定器](../../tests/unit/skills/test_check_evidence.py)能拒絕無效證據並保留反例 | Agent 能否發現只改逾時提示、未取消操作的問題 |
| R7 交接 | T09、T15B、T39 | [原始交接資料](../../tests/fixtures/capacity_report.json)可獨立重算，結果見下方 | 真人中途更正與交接後的 Agent 行為 |
| R8 記憶 | T14、T15 | [記憶儲存](../../tests/unit/skills/test_memory_store.py)的專案隔離、去重和更新衝突已驗 | 模型選取脈絡、壓縮後回查與容量管理 |
| R9 改善 | T19、T20、T23–T26、T28、T39 | [候選](../../tests/integration/rsi/test_candidates.py)及[採用與復原](../../tests/integration/rsi/test_adoption.py)只在隔離副本驗證 | 正式採用依據及長期效果 |
| R10 日誌 | T17、T18 | [配額](../../tests/unit/rsi/test_quota.py)檢查並行及暫存量，[清理](../../tests/integration/rsi/test_retention.py)在容量不足時保護資料 | 真實長時間寫入負載 |
| R11 退役 | T21 | [控制流程](../../tests/integration/experiments/test_retirement.py)透過宿主替身驗證停用與復原 | 真實模型升級比較及退役門檻 |
| R12 外部評估 | T16 | [格式和版本比對](../../tests/unit/skills/test_evaluation_exchange.py)拒絕不匹配的結果 | 外部正式評估 |
| R13 Profile | T14A | [儲存模組](../../tests/unit/skills/test_memory_store.py)可更新 Profile | Agent 辨認本人偏好、請求確認及撤回 |
| R14 獨立判斷 | T15A、T19 | [Judge 驗證器](../../tests/unit/skills/test_judge.py)檢查隔離、拒答與回覆格式 | 真實 Judge 漏判、誤報及改善效果 |
| R15 Session | T13、T15B、T21A、T24–T28 | [接續入口](../../skills/samsara/playbooks/resume.md)可到達，同項互斥、派工回覆遺失時重送受阻 | 真實工作階段中斷、補做與收尾 |

| 不變條件 | 已驗範圍 | 未驗範圍 |
|---|---|---|
| I1 版本歸屬 | [發行快照](../../tests/integration/verification/test_evidence_pipeline.py)變更後，舊判定失效 | 實際模型載入的版本 |
| I2 不擴權 | 派工拒絕未授權寫入。缺本人確認時[登入檢查](../../tests/unit/verification/test_login.py)阻擋請求 | 真實工作階段中的工具權限 |
| I3 獨立判準 | 只提供收尾值、跳過檢查與拒答皆不能取得通過 | 真實外部評審 |
| I4 記憶隔離 | 同一詞彙在兩個專案分開保存，失敗更新保留舊值 | 跨宿主寫入 |
| I5 受控復原 | 隔離候選復原保留其他修改 | 真實宿主快取 |
| I6 容量與故障隔離 | 配額不足或缺少儲存模組時拒寫，唯讀比較仍可用 | 長期服務負載 |
| I7 唯一入口 | [分發檢查](../../tests/integration/skills/test_distribution.py)確認兩宿主共用技能及入口 | 模型是否重複派工及自動觸發 |
| I8 驗證檢查本身 | [組合測試](../../tests/integration/skills/test_evidence_composition.py)以不同指標驗證統計方式與錯誤觀察。[缺證測試](../../tests/unit/skills/test_check_evidence.py)保留有效反例 | 真實 Agent 能否辨識未觸發情境、檢查器漏判及專案與 RSI 的責任邊界 |

## 可重查的反例

[原始交接](../../tests/fixtures/capacity_report.json)把 99 MB 收尾值誤報成全程合格。兩次獨立交接時，agy 和 Claude Code 都定位到第三筆 102 MB，正常寫入恰好 100 MB 則通過。原始輸入是合成資料，[證據測試](../../tests/integration/verification/test_evidence_pipeline.py)可以重新計算數值。這不驗證真實安裝後的選路，也無法據此推論根因。

[討論頁對照](traceability.md#討論頁逐節對照)中的明確小改、模糊需求、不可重現、中途改需求、接續、工具失敗和候選無改善，皆未完成真實宿主全流程驗證。[八項待決問題](traceability.md#八項待決問題)維持提案狀態。
