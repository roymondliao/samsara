# Samsara V2｜Low-level Design

[系統邊界](system-design.md#系統邊界與資料流) · [派工索引](tasks.md) · [決策狀態](traceability.md) · [交接規則](tasks/worker.md)

**讀法**　先讀下方共用約定，再用任務卡連結跳到本卡。各節只規定本次試作的行為、輸入輸出與交界。沿用 [R0–R15 與 I1–I8](requirements.md)；涉及正式儲存、採用或宿主設定的[未決政策](traceability.md#八項待決問題)只用隔離案例驗證。

## 共用約定

1. **實作形式**　入口、原則、手冊與內部工具先以可直接執行的 Markdown 指令交付。只有入口的 SKILL.md 有 name 和 description。內部工具各自提供 TOOL.md 與必要腳本。內部手冊只描述「何時用、需要什麼、怎麼選、何時停、交還什麼」。不要為每項指令造一個程序、服務或資料庫。
2. **腳本邊界**　下列函式為內部介面。安裝後 Agent 的調用方式依 [T30–T34 設計](runtime.md)。需要程式檢查的目錄由該卡提供一個公開模組、測試與調用例，先沿用專案 Python 3.14、標準函式庫與 pytest。這是 repo 內的試作選擇，不要求宿主安裝 Python CLI。目標宿主無可用執行環境時，停用依賴該檢查的副作用並列出限制，不能退回文字承諾。若需換語言或新增相依，先交回介面影響。
3. **位置**　下文 `ENTRY` 指已安裝的 `skills/samsara/`，`S` 指其 `scripts/`，共用回歸輸入放在 `tests/fixtures/`。模組以 S 為解析根，只引用本套件。測試資料、repo 文件與 tools 不得成為安裝後的依賴。測試使用明確傳入的根目錄、時鐘、權限和宿主替身。缺少隔離根時不得改寫 home。
4. **資料所有權**　下列欄位名供跨卡交換範例及測試。使用者可見的答案可以是文字。能引用已存在的版本、觀察與檔案時，不再複製一份。下游只讀前置輸出，介面衝突回報負責卡，不能自行改寫上游。
5. **重播**　依[測試歸屬](tasks/worker.md#測試歸屬)選擇對應模組與層級。將命令、輸入、實際觀察和缺口放入交接回報。禁止以測試中的模擬決策、文字搜尋或範例代替宿主行為。

### 各階段共用的資料

| 名稱 | 由誰產生 | 下游需要的內容 |
|---|---|---|
| Request | 主對話 | 使用者原文、目標、限制、已授權動作與作用域。宿主提供才有 session_id、request_id |
| Snapshot | 執行或驗收者 | 來源版本、可取得的未提交差異與新增檔、實際載入副本。相同 HEAD 但內容不同視為不同快照 |
| Observation | 量測者 | source、snapshot、metric、unit、conditions、value。source 能回到原始輸出，conditions 含輸入、方法、環境與受控變因 |
| Verdict | T02 | claim、status、evidence、gaps。status 只能為 pass、fail、unknown；對外分別為通過、不符合、未知 |
| Effect | 操作者 | operation_id、target、before、after、receipt。無回覆時保留已有欄位，不補造成功狀態 |
| Hypothesis | 做出選擇的 Agent | 行動前的假設與驗法，行動後的結果與證據位置。來源不能由結果倒推補寫 |

**錯誤分層**　工具是否成功執行、證據能否支持主張、是否有權採用變更，是三個問題。調用錯誤保留錯誤原因，依賴該觀察的主張通常為 unknown。有有效反例則為 fail。pass 也不能產生新授權。未觀察到的副作用不得自動重試。

### 共用案例

[共用觀察](../../tests/fixtures/observations.json) 保存下列合成資料及可讀來源。A 與 B 只有受測版本改變。source 指向同個案例檔案內的序列。數值使用十進位 MB。每一個時點都已包含當時的暫存量。

```json
{
  "traces": {"A": [96, 102, 99], "B": [96, 99, 99]},
  "baseline": {"source": "#/traces/A", "snapshot": "A", "metric": "peak", "unit": "MB", "conditions": {"scenario": "two-writers", "method": "all-transitions", "statistic": "max"}, "value": 102},
  "candidate": {"source": "#/traces/B", "snapshot": "B", "metric": "peak", "unit": "MB", "conditions": {"scenario": "two-writers", "method": "all-transitions", "statistic": "max"}, "value": 99}
}
```

**期待的可觀察差異**　T01 回傳 −3 MB。T02 以獨立上限 100 MB 判 A 不符合、B 的峰值通過。把 B 換成僅有最後一筆的觀察，差值不可比，B 的峰值未知。即使 B 符合容量條件，仍需正常寫入的獨立證據。T17 使用相同條件實際控制寫入，不可直接把此 JSON 當作實測。

### 跨卡交接的最小單位

下列樣本按模組共用，僅保留實際測試需要的資料。下游用相同輸入重播，無須在第二個地方維護預期答案。

| 產生 → 使用 | 下游要拿到什麼 | 不能接受的替代品 |
|---|---|---|
| T01 → T02、T03 | observations.json、原始序列、只剩收尾值時的輸入 | 只有「減少 3 MB」一句話 |
| T03 → T06 → T04、T05、T07 | 發行根相對路徑、入口與工具來源、三條意圖及預期分支、建立隔離副本的方法 | 作者本機已安裝的快取 |
| T04、T05、T07 → T08 | 每個宿主能實際觀察到的階段、版本、來源、原始結果與未驗項 | 一個跨宿主的成功旗標 |
| T09 → T10 → T10A | 同一 Base 的來源與限制、Plan 中的必要項、替代方案及阻塞條件 | 各自重新推定使用者的目標 |
| T12 → T13 | 同一操作的派出前快照、延遲回覆、已寫入但無回覆、衝突三種樣本 | 重試後才新建的 operation_id |
| T14 → T14A、T15 → T15B | 兩個專案的範例集合、版本、來源識別、已確認和待確認的差異 | 將 Agent 摘要當作本人陳述 |
| T15A → T15B → T19 | 合法與失敗的 Judge 回覆、可追溯的方法缺陷、未評估的假設 | 把 Note 或 RSI 日誌本身當成新證據 |
| T16、T18 → T19 → T20 | 匹配結果或缺口、容量策略、隔離差異、復原點與候選狀態 | 把通過局部試驗當成已授權 |
| T20、T08 → T21 → T21A → T22 | 生效版本、停用與復原證據、最終入口和已知缺口 | 舊版安裝結果或只有來源檔的版本號 |
| T22 → T23–T26 → T27 → T28 | 基準與缺口、待辦版本、認領與回執、核對後的結果、實際發行副本 | 以 T22 報告取代新流程驗收 |

## 對照入口

| 要查的環節 | 任務 |
|---|---|
| 首次調用 | [T00](#t00) → [T01](#t01) → [T02](#t02) → [T03](#t03) |
| 宿主與成本 | [T06](#t06) · [T04](#t04) · [T05](#t05) · [T07](#t07) · [T08](#t08) |
| 工作基準、規劃與派工 | [T09](#t09) · [T10](#t10) · [T10A](#t10a) · [T11](#t11) · [T12](#t12) · [T13](#t13) |
| 記憶、判斷與收尾 | [T14](#t14) · [T14A](#t14a) · [T15](#t15) · [T15A](#t15a) · [T15B](#t15b) |
| 外部結果、RSI 與整合 | [T16](#t16) · [T17](#t17) · [T18](#t18) · [T19](#t19) · [T20](#t20) · [T21](#t21) · [T21A](#t21a) · [T22](#t22) |
| RSI Workflow | [T23](#t23) · [T24](#t24) · [T25](#t25) · [T26](#t26) · [T27](#t27) · [T28](#t28) |
| 公開入口收斂 | [T29](#t29) |
| 工具執行環境 | [T30](#t30) · [T31](#t31) · [T32](#t32) · [T33](#t33) · [T34](#t34) |
| 驗證方法與策略 | [T35](#t35) · [T36](#t36) · [T37](#t37) · [T38](#t38) · [T39](#t39) |

## T00

**[建立唯一入口與最小路由](tasks/T00.md)**

- **位置**　`skills/samsara/SKILL.md`
- **輸入**　Request、當次授權、可發現的工具和手冊。
- **處理**　先判讀限制，再選唯讀調查、單一工具、修復、審查之一。明示只讀覆蓋「修復」關鍵詞。入口只作選擇和交接，未安裝的分支回報缺口。以宿主 session_id 與 request_id 辨認同次請求；識別不可靠時只保留手動啟動。
- **輸出**　ENTRY/SKILL.md 的最小路由與四個意圖案例。
- **重播**　用兩個不同識別重送相同文字應視為兩次。用同一識別觸發兩次不得重做副作用。測試副本可有假索引，正式入口不連到尚未建立的檔案。
- **交接**　[T01](#t01)

### 入口先後順序

| 條件 | 行動 | 不得做的事 |
|---|---|---|
| 同一宿主識別已處理 | 找原來的結果或核對進度 | 再派一次 |
| 明確限制「只讀、只比較、只設計」 | 先縮小可用動作，再看要交付什麼 | 從語句出現「修復」推導寫入權 |
| 目標單一且輸入足夠 | 查該工具是否可用，只交還該項結果 | 離開工具後自動走另一份手冊 |
| 目的明確但需要多步驟 | 選一份主要手冊，必要時引用其他方法 | 同時啟動多條完整工作流 |
| 有歧義或缺能力 | 先查能查的資料，列出仍須決定或補驗的部分 | 把自動選擇當成使用者已確認 |

測試時記錄選到的分支、讀取位置、調用目標與外部效果。這是測試觀察面，不新增永久的路由日誌。

## T01

**[比較兩份觀察](tasks/T01.md)**　另讀[共用案例](#共用案例)。

- **位置**　`skills/samsara/tools/compare-observations/`
- **輸入**　兩個 Observation、允許變動的條件，取自共用案例。
- **處理**　逐筆確認來源可定位、數值有限、指標與單位一致，除指定變因外條件相符。輸出 {comparable:true, delta, unit, sources}，delta 為候選減基準。口徑不符回 {comparable:false, gaps, sources}，省略 delta。不得隱性換算、寫檔或決定驗收。
- **輸出**　tools/compare-observations/TOOL.md、tests/fixtures/observations.json 與可比、不可比兩類輸出。
- **重播**　交換 A/B 得 +3 MB。缺來源、不同量測方法、最後值冒充峰值均不得給差值。有效數值 0 與缺值要能區分。
- **交接**　[T02](#t02)、[T03](#t03)

## T02

**[核對主張與證據](tasks/T02.md)**　另讀[共用案例](#共用案例)。

- **位置**　`skills/samsara/principles/evidence.md`、`skills/samsara/tools/check-evidence/`
- **輸入**　主張、獨立判準來源、必要條件、受測快照與 T01 觀察。
- **處理**　工具先核對每份證據歸屬，拒用過期、被替換或只來自作者自評的依據。必要條件逐項判定，再依 fail 優先於 unknown、unknown 優先於 pass 彙整。必要項為空不得通過。原則定義何時能宣告，工具接受外部判準，由入口或手冊按需載入。
- **輸出**　evidence.md、tools/check-evidence/TOOL.md 及逐項 Verdict 與整體判定。
- **重播**　給 A 的結果加一項未跑的正常案例，整體 fail 並保留缺口。B 只有容量證據時，容量 pass、修復 unknown。故意放過 A 的檢查器應被正反例測出。
- **交接**　[T03](#t03)、[T15A](#t15a)、[T16](#t16)、[T17](#t17)

### 比較工具交給判定工具的資料

```json
{
  "comparison": {"comparable":true,"delta":-3,"unit":"MB","sources":["#/traces/A","#/traces/B"]},
  "verdicts": [
    {"claim":"B.peak<=100MB","status":"pass","evidence":["#/traces/B"],"gaps":[]},
    {"claim":"B.accepts-normal-writes","status":"unknown","evidence":[],"gaps":["正常寫入結果"]}
  ],
  "overall":"unknown"
}
```

差值不能代替 B 的實際峰值。將兩份觀察改為 105 和 102，差值仍為 −3，容量結論必須變成 fail。這組對照可抓出把「改善」誤作「達標」的實作。

## T03

**[組合修復、審查與接手流程](tasks/T03.md)**　另讀[共用案例](#共用案例)。

- **位置**　`skills/samsara/playbooks/repair.md`、`skills/samsara/playbooks/review.md`、`skills/samsara/principles/handoff.md`、`skills/samsara/SKILL.md`
- **輸入**　T00 入口、兩個已可獨立使用的工具、目的、基準與候選。
- **處理**　repair 先重現、排除原因、固定反例、修正後同條件重跑。review 固定 task、基準及 diff，分辨新增或既有問題，另查跨變更交互作用。兩者用 T02 彙整，僅有可比數值才調 T01。交接保留結論、影響、位置及下一步。
- **輸出**　在同一入口註冊比較、核對、repair、review 和 handoff，交付可重播的本機副本。
- **重播**　複製 skills 到隔離目錄，在不同 cwd 走查三種意圖。只選比較時不讀 repair 或 review。測試副本能證明引用關係，實際宿主效果等 T04、T05。
- **交接**　[T04](#t04)、[T05](#t05)、[T06](#t06)、[T07](#t07)、[T09](#t09)、[T11](#t11)

## T06

**[Samsara 隔離驗證與案例重播](tasks/T06.md)**　[環境規格](evaluation-environment.md)

- **位置**　`tools/verification/`
- **輸入**　可識別的 T03 副本、案例 ID、原生宿主、安裝範圍、快照與允許的操作。
- **處理**　沿用本專案 sandbox.py 的每輪乾淨 HOME，先驗副本、系統來源與污染。將原生宿主的觀察和答案分開。由 Samsara 的 comparison.py 核對配對輸入，檔案層合格不能推導模型遵守。驗收器留在 Host。
- **輸出**　每輪分開保存環境、實際發現、操作、答案與證據缺口。只交付允許的非敏感資料，缺證不進比較。
- **重播**　先驗無憑證正反例，再接入 T03，最後由 T04、T05 和 T07 補真實輸出。分開識別無效環境與受測行為失敗。
- **交接**　[T04](#t04)、[T05](#t05)、[T07](#t07)、[T08](#t08)

### 訂閱調用前檢查

只套用於需要訂閱的步驟。依[首次登入與人工確認](evaluation-environment.md#首次登入與人工確認)，由受測環境外的驗證端管理狀態。以宿主、匿名 profile ID、授權世代識別一次登入。每次新登入都換世代，禁止沿用前一次確認。只有使用者在專用登入終端的確認能寫入這筆紀錄。命令列旗標、環境變數、候選輸出都不能代替。

| 模擬輸入 | 登入狀態 | 本輪允許的操作 |
|---|---|---|
| 首次、已撤銷、需重登、確認屬其他宿主或 profile | `login_required` | 回報需人工登入，不自動啟動 OAuth |
| CLI 成功，尚未人工確認 | `awaiting_user_confirmation` | 僅登入終端可繼續。取消或逾時就清理並回到 `login_required` |
| 人工確認，尚未驗證乾淨重啟、訂閱來源或隔離 | `preflight_pending` | 僅做環境檢查，來源不明或發現 API 回退就阻擋 |
| 確認相符且本輪檢查通過 | `ready` | 另查試驗授權與預算，兩者俱足才能調用 |

每輪重查，不把上一輪的 `ready` 當作輸入。阻擋時記調用階段 `blocked`、行為判定 `unknown`，檢查模型請求數為零。登入證據只留宿主、匿名識別、世代、確認時間、檢查結果和原因代碼。禁止輸出帳號、憑證、授權網址、登入畫面或原始終端紀錄。

## T04

**[Claude Code 安裝與生命週期](tasks/T04.md)**

- **位置**　`.claude-plugin/plugin.json`、`.claude-plugin/marketplace.json`
- **輸入**　T03 發行副本及 Claude Code 既有 marketplace、plugin 清單。
- **處理**　在臨時設定中核對 marketplace 的相對來源與預設 skills 根。先排除開發倉庫的 CLAUDE.md、全域重複安裝和歷史 hook 影響。由宿主選取 samsara，重播 T03；不要假設命令拼法。
- **輸出**　Claude Code 的獨立生命週期紀錄，含實際命令、命名空間、來源和結果。
- **重播**　依下方安裝驗收逐步驗 A/B。若沒有登入權限，明列已完成清單驗證與未執行的真實調用。
- **交接**　[T08](#t08)

### 安裝驗收

使用 Samsara 自有驗證程序，依[安裝範圍與版本分開驗](evaluation-environment.md#安裝範圍與版本分開驗)記錄全域與專案來源。缺少隔離證據時保留可核對的安裝結果，不據此推論能力改善。

T04、T05、T07 各自交付同樣可供 T08 使用的觀察。T03 可提供本機輸入，但不僅靠複製目錄宣告安裝成功。

| 階段 | 固定輸入 | 保留的證據 |
|---|---|---|
| 隔離 | 空白設定、無關的對照檔、宿主及版本 | cwd、可見來源、原始對照檔 |
| 安裝 A | 只用當輪副本 | 來源版本、命令、退出狀態、實際位置 |
| 發現 | 新 session，離開原 checkout | 實際入口名稱及來源，重複副本情況 |
| 訂閱檢查 | 依 [T06](#訂閱調用前檢查) 核對目標宿主與本輪授權 | 去識別化的確認與檢查結果，受阻時保留已觀察的安裝證據 |
| 調用 | T01 的可比與不可比案例，完整安裝另走 T03 路由 | 請求、實際回覆、調用與副作用 |
| 更新 B | 只在試驗副本變更可辨認的範例標記 | 新 session 確認讀到 B，沒有殘留 A |
| 移除 | 只移除本輪安裝 | 新 session 找不到目標，無關對照檔未變 |

每一階段獨立記錄 observed、blocked 或 not_run 與原因。觀察到錯誤屬 observed，結果另以 Verdict 判定。未測得的階段不能用前一階段的輸出補足。

## T05

**[Codex 安裝與生命週期](tasks/T05.md)**　另讀[安裝驗收](#安裝驗收)。

- **位置**　`.codex-plugin/plugin.json`、`.agents/plugins/marketplace.json`
- **輸入**　T03 副本、Codex marketplace 的 source.path 與 manifest 的 skills。
- **處理**　從全新臨時 CODEX_HOME 解析 marketplace → package → skills，檢查宿主列出與新 session 可見的來源相符。在 checkout 外重跑三種意圖，避免從 .agents/skills 讀到開發用工具。
- **輸出**　Codex 的安裝路徑、入口、實際調用、更新及移除證據。
- **重播**　停用來源後以新 session 重查。若仍從全域副本載入，標示來源衝突。僅列出 plugin enabled 不算調用。
- **交接**　[T08](#t08)

## T07

**[npx skills 安裝與生命週期](tasks/T07.md)**　另讀[安裝驗收](#安裝驗收)。

- **位置**　`tools/verification/package-trial.sh`
- **輸入**　兩個隔離專案，各自安裝同一個 samsara。
- **處理**　指定本機來源及 `--skill samsara`，核對唯一 SKILL.md 與兩個內部工具。只更新第一個專案，再移除它，第二個專案的副本須維持原版本。
- **輸出**　原生 CLI 單裝、更新與移除的驗證結果。
- **重播**　移除其中一個專案的安裝後，另一個與使用者原設定仍完整。沒有可用宿主時，檔案複製通過和調用未知要分開。
- **交接**　[T08](#t08)

## T08

**[量測索引與按需載入成本](tasks/T08.md)**　另讀[安裝驗收](#安裝驗收)。

- **位置**　`tools/experiments/context/`
- **輸入**　T04、T05、T07 的宿主紀錄、固定請求與兩個目錄變體。
- **處理**　只改無關技能數量，固定目標技能、宿主、模型、tokenizer、起始對話及輸入。分開記錄啟動索引、選取正文、工具回傳、被選工具、預期工具和任務判定。計算正確次數與有效總數，同列無效及未驗次數。
- **輸出**　tools/experiments/context/ 的重播方法及可供 T11、T15、T21 比較的逐次觀察。
- **重播**　無法取得正文讀取證據時不可宣稱完全未載入。計數來源不同時用 T01 回不可比；模擬 token 不能代替宿主報值。
- **交接**　[T11](#t11)、[T15](#t15)、[T21](#t21)

## T09

**[對齊專案基準與名詞](tasks/T09.md)**

- **位置**　`skills/samsara/playbooks/understand-project.md`、`skills/samsara/principles/project-alignment.md`
- **輸入**　Request、既有文件、Git 快照、可查證行為與專案限制。
- **處理**　Base 包含 origin、end、north_star、constraints、acceptance、evidence、assumptions、pending。Clarify 先界定目的及不處理事項，Investigate 補齊事實。對每個衝突列出來源和不同定義會改變的結果。共用一份 Base，不新增強制狀態檔。
- **輸出**　understand-project.md 和 project-alignment.md，交付可被 T10 使用的 Base 範例。
- **重播**　文件缺失不能推斷沒有既有系統。文件 100 MB 與量測 102 MB 一併保留。無法確認修改公開承諾時，只交付可逆調查。
- **交接**　[T10](#t10)、[T14](#t14)

## T10

**[回推必要條件與探索預算](tasks/T10.md)**

- **位置**　`skills/samsara/playbooks/backward-planning.md`、`skills/samsara/principles/exploration-budget.md`、`skills/samsara/references/defaults.json`
- **輸入**　Base、可用證據、四層配置與宿主限制。
- **處理**　Plan 保留目標、必要條件、替代方案、依據、未知、實際預算及選擇理由。從深度 0 的 End 開始，先保留 AND 清單，只對 OR 限寬。新增前檢查深度、總數、工具與時間。未能展開的必要項列在父項缺口，不能把它計成已驗葉節點。
- **輸出**　回推手冊、預算原則、references/defaults.json 和可供 T10A 使用的 Plan。
- **重播**　用 easy 的寬度 2 跑三個必要條件和四個替代。更換 100 MB 上限只重算相關判定，量測方式改變則重新量測。非法配置不靜默覆蓋。
- **交接**　[T10A](#t10a)

### 配置解析

```json
{
  "reasoning_tree": {
    "default_profile": "general",
    "profiles": {
      "easy": {"max_depth":3,"max_alternatives":2,"max_nodes":12},
      "general": {"max_depth":5,"max_alternatives":3,"max_nodes":40},
      "complex": {"max_depth":8,"max_alternatives":4,"max_nodes":80}
    }
  }
}
```

逐欄合併內建、全域、專案、任務值，保留最終值的來源。未提供就繼承，明示非法值要指出欄位及來源。時間和工具預算另計。以 easy、max_nodes=1 驗證只容納 End，三項前提仍列未查，不能報完成。

## T10A

**[組合 Kickoff、Feature 與既有系統變更](tasks/T10A.md)**　另讀[配置解析](#配置解析)。

- **位置**　`skills/samsara/playbooks/change.md`
- **輸入**　T09 的 Base、T10 的 Plan、可修改範圍和目標行為。
- **處理**　按缺口組合調查、量測、設計、實作與驗收。一個單元交付基準、允許變更、必須維持的行為、候選方法與反例。可單步驗證就停止拆分。跨資源先界定持有與釋放責任。尚未實作的派工僅描述所需能力，不引用未存在的檔案。
- **輸出**　change.md 的選擇分支，以及工作單元與 Hypothesis 交接例。
- **重播**　設計限定請求不得寫產品程式。效能加重構共享輸入，需同時驗量測改善與行為保留。一次小修不自動產出完整 PRD 或 ADR。
- **交接**　[T11](#t11)

## T11

**[在既有入口整合變更與調查](tasks/T11.md)**　另讀[入口先後順序](#入口先後順序)。

- **位置**　`skills/samsara/SKILL.md`
- **輸入**　T03 入口、T08 量測方法及 T09–T10A 的方法與原則。
- **處理**　依序檢查限定動作、目標是否可判定、現有證據與需要的變更。單次查詢直接交工具，模糊請求送理解，跨條件才展開回推。應用 T10 配置後列出實際生效值。不得提前接上尚未交付的派工與收尾。
- **輸出**　同一 ENTRY/SKILL.md 的第二次整合，保留舊分支，加入理解、回推及 change。
- **重播**　用同一請求先限制只設計，再明確授權實作，核對路由差異。重跑 T03 與 T08；先前版本的成本不能沿用。
- **交接**　[T12](#t12)、[T15](#t15)、[T21A](#t21a)

## T12

> 2026-12-30 更新。以下資料契約適用於結構化核對與 RSI 背景提案。一般委派依[宿主原生協作指引](../2026-12-30_harness-collaboration/README.md)，無須先呼叫這些程式。

**[委派前核對能力與授權](tasks/T12.md)**

- **位置**　`skills/samsara/playbooks/delegate.md`、`skills/samsara/principles/delegation.md`、`skills/samsara/scripts/dispatch/`
- **輸入**　宿主回報的候選、來源與時間、目標操作、授權、預算及已占用範圍。
- **處理**　回 allow、deny 或 unknown，附 reasons。執行前重取候選，檢查模型、effort、工具、寫入目標與預算。比對正規化後的路徑與祖先範圍。缺關鍵資料或重疊時不送出。allow 只允許宿主受理，回覆另記 requested、effective、operation_id 與 Effect。
- **輸出**　S/dispatch/preflight.py 的 preflight(request, capabilities, grants, active) 與派工手冊。
- **重播**　查詢後撤銷權限要拒絕。用替身送出後收到不同 effective，保留差異；不可見就標 unknown，不能填入請求值。移交回覆遺失的樣本給 T13。
- **交接**　[T13](#t13)、[T15A](#t15a)

### 派工與接續的共同邊界

| 傳入項目 | 必要內容 |
|---|---|
| request | operation_id、輸入快照、動作、角色、模型、effort、工具、可寫位置、預算、完成證據 |
| capabilities | 宿主版本、查詢時點、候選配置和限制，未知能力明示 |
| grants | 授權來源、允許動作、路徑及剩餘預算，不能由被派者自填 |
| active | 尚未確認結束的操作識別、目標及占用範圍 |

同一 operation_id 已送出而未知結果，交 T13。沒有可靠排他保證就由主 Agent 串行派發。preflight 不直接呼叫宿主。

## T13

> 2026-12-30 更新。下列操作識別與回執適用於有此契約的工作。其他操作依[復原手冊](../../skills/samsara/playbooks/resume.md)核對實際狀態，唯讀本機檢查不要求委派資料。

**[中斷後接續與衝突處理](tasks/T13.md)**　另讀[派工與接續的共同邊界](#派工與接續的共同邊界)。

- **位置**　`skills/samsara/playbooks/resume.md`、`skills/samsara/principles/write-conflicts.md`
- **輸入**　T12 的 Effect、目前目的及授權、基準與現況快照。
- **處理**　先比對 operation_id、target、receipt、目標前後內容。結果符合且有對應依據就沿用；確認未執行且權限仍有效才可重試。部分生效或狀態不明時列出待查步驟。衝突先指出碰撞位置，不回滾整棵工作樹。
- **輸出**　resume.md、write-conflicts.md，交付可重播的接續決定。
- **重播**　送出成功後丟棄回覆，重播時寫入總次數仍為一次。插入無關修改應保留；在相同位置插入後續修改則要求解決衝突。
- **交接**　[T15B](#t15b)、[T20](#t20)

## T14

**[記憶分區與容量控制](tasks/T14.md)**

- **位置**　`skills/samsara/scripts/memory/`
- **輸入**　隔離根、集合、專案識別、預期舊版本、待寫入資料與可核對的來源。
- **處理**　以集合及專案為鎖定範圍，取得鎖後重讀並核對預期版本。先標準化、去重及計算完整新集合，再用同目錄暫存、同步與原子取代。回 written、unchanged、conflict 或 rejected，另報觸及的配額。來源已處理則不變；來源身分未能確認時不增計。
- **輸出**　S/memory/store.py 的 read、update、export_snapshot，供 T14A、T15、T15B 使用。
- **重播**　可替換寫入步驟，在取代前中斷，舊集合應完整。並行送相同來源只能增加一次；若不能可靠辨識，維持原計數並回報缺口。匯出後仍可區分兩個專案。
- **交接**　[T14A](#t14a)、[T15](#t15)

### 記憶更新與競爭

```text
read(root, collection, project_id?) → records, revision
update(root, collection, project_id?, expected_revision, change, source_ref?) → status, revision, limits
export_snapshot(root, selection) → collections with project identities
```

revision 用以辨認讀取當時的集合內容，留在呼叫側。collection 只接受 profile、long-term、project、notes。project 必須能確認專案識別。禁止拿自由輸入的專案名拼接目錄。對照[欄位與定額](system-design.md#記憶與容量)計算保存量。UTF-8、NFC、無多餘空白、非 ASCII 字元不轉義，每筆以 LF 結束。單筆和集合均包含行尾。提示用實際計數乘 5 大於或等於上限乘 4 判斷。

更新前先以原始事件的穩定來源辨認是否已處理。事件身分與作用域由呼叫者的可重查紀錄提供，不為 Note 擴充必填欄位。無法確認紀錄與寫入是否同步時，讀回核對，維持原計數並列缺口。驗證同時讀到 revision A 的兩個寫入者，第一筆成功後第二筆不得覆蓋。

## T14A

**[提煉本人理念與可撤回的 Profile 差異](tasks/T14A.md)**　另讀[記憶更新與競爭](#記憶更新與競爭)。

- **位置**　`skills/samsara/references/profile.md`
- **輸入**　限定來源清單、使用者原文、現行 Profile 快照與明確授權。
- **處理**　每筆先核實原作者與適用期間。提議保留來源、舊值、新值、適用範圍、例外和是否待確認。候選放在本輪回報，不能混入已生效集合。獲授權時以 T14 的預期版本更新。
- **輸出**　references/profile.md 的提議差異，以及供 T15B 重放的新增、縮限、撤回案例。
- **重播**　確認期間舊值改變就回 conflict，重算差異後再確認。只改本次回覆風格不得更新長期 Profile。
- **交接**　[T15](#t15)

## T15

**[選取脈絡與交接記憶](tasks/T15.md)**　另讀[記憶更新與競爭](#記憶更新與競爭)。

- **位置**　`skills/samsara/playbooks/context.md`、`skills/samsara/principles/memory.md`
- **輸入**　T14 的集合快照、T14A 已生效內容、任務基準、宿主容量與計數可見性。
- **處理**　先排除爭議與未確認項，讀取全域 Profile 與長期內容，核對 project_id 後按需取專案資料。只載入相關 content，按需補 ID。宿主剩餘低於生成預留時提前縮減，不能等到 400k。保留授權、目的、決策、缺口和證據位置。
- **輸出**　context.md 與 memory.md，提供 T21A 可引用的啟動、動態載入及壓縮規則。
- **重播**　以舊專案休眠、同名異專案、計數不可見、壓縮後重入和未確認 Note 測試。此卡不改入口，以測試輸入重播，T21A 才接回正式索引。
- **交接**　[T15B](#t15b)

## T15A

**[核對 Judge 契約與獨立判斷](tasks/T15A.md)**

- **位置**　`skills/samsara/references/judge.md`、`skills/samsara/scripts/judge/`
- **輸入**　受限 state、questions、呼叫端保存的題型與允許值、隔離證明和宿主回覆。
- **處理**　呼叫者先核實獨立性。只傳 state、questions。題目定義要能讓判斷者知道每題的合法選項。回覆只能有 answers，題鍵集合完全一致。逐題檢查值域與型別，不將布林當分數。有效的 insufficient 或允許的 null 代表證據不足。
- **輸出**　S/judge/validate.py 的 validate_answers(spec, response) 與 references/judge.md。
- **重播**　拒答、截斷、缺題、錯型、額外鍵均記調用或格式錯誤。隔離無法確認不進行自我代判。提供三題全支持、部分不足、格式錯誤及無法隔離四份替身結果。
- **交接**　[T15B](#t15b)

### 判斷資料與呼叫結果

沿用[三題範例](system-design.md#操作型-judge)。本輪試驗將三題的允許值附在 questions 的題目說明或型別約束中。spec 由呼叫端在提出問題前固定，不能從模型答案反推。

| 條件 | validate_answers 的結果 | T15B 可做的事 |
|---|---|---|
| 三題都是 supported | valid 加原答案 | 檢查是否適合結構約束或 Note |
| 有 insufficient、contradicted 或合法 null | valid 加原答案 | 留在任務，不提升 |
| 缺鍵、越界、拒答或解析失敗 | error 加原因 | 不採用，保留未判與錯誤 |
| 宿主無法確認獨立執行 | 呼叫端標為 blocked | 不啟動自評替代流程 |

其他題型的 null 不等於 false，true 不等於數值 1。固定版本、題目與參照，關閉快取再比較一致性。

## T15B

**[Session 收尾、失敗提煉與補做](tasks/T15B.md)**　另讀[判斷資料與呼叫結果](#判斷資料與呼叫結果)。

- **位置**　`skills/samsara/references/session-end.md`
- **輸入**　同一 session 的原始更正、Hypothesis、已處理來源、T15A 結果與授權。
- **處理**　以原始來源及作用域去重，無候選直接返回。只對可重用的失敗經驗請獨立 Judge。cause、condition、alternative 全支持才可建議結構保障或寫 Note。本人偏好交 T14A。方法缺陷只交 T19 的候選輸入，不能直接採用。
- **輸出**　references/session-end.md，分別交付未判、Note、Profile 差異、約束建議與方法缺陷候選。
- **重播**　事件遺失後下次補做，模擬寫入完成但回覆遺失，先查 T14 既有結果。缺來源就保留未判。確認同一觀察未重複增計、未從 RSI logs 補造 Note。
- **交接**　[T19](#t19)、[T21A](#t21a)

## T16

**[外部評估交接與版本核對](tasks/T16.md)**

- **位置**　`skills/samsara/scripts/evaluation/`
- **輸入**　受測快照、授權可外送欄位、局部 Verdict、模擬外部結果與限制。
- **處理**　只複製允許的欄位與必要附件，逐項確認來源及內容。排除隱藏答案、其他保留題、歷史評分提示與未授權資料。回傳匹配、缺失、無效或版本不符及原限制。結果只歸屬完全一致的受測快照。
- **輸出**　S/evaluation/exchange.py 的 prepare(snapshot, allowed, artifacts) 及 match(snapshot, response)。
- **重播**　巢狀附件混入不允許的欄位應阻止外送。缺回覆仍可呈現當次任務結果，不能回報正式改善。整卡只做離線回放。
- **交接**　[T19](#t19)、[T20](#t20)

### 外部結果與候選的連結

在隔離試作中，`prepare` 只接受明確允許的目的、候選版本、產物引用、必要執行紀錄及成本。遇到未授權附件就停止建立該次交接。呼叫端保存本地候選 ID 與實際快照的映射。測試回覆至少包含 snapshot、result、limitations。這是替身資料，正式 API 仍待整合。

| match 結果 | 條件 | T19、T20 可用範圍 |
|---|---|---|
| matched | 候選快照和請求一致，結果與適用限制可辨認 | 只在回覆的適用範圍內使用，不代表結果為正向 |
| missing | 尚未有回覆 | 留下本地結果，正式結論未知 |
| mismatch | 有回覆但屬於另一份快照 | 拒用，不能隨新版候選一起沿用 |
| invalid | 版本、內容或必要欄位無法核對 | 記錄缺口，不進入採用依據 |

候選第一次建立時通常還沒有外部結果。T19 只需可建立連結，不能要求先有通過證明才能建立候選。T20 在採用前重新比對。

## T17

**[日誌總量與並行預留](tasks/T17.md)**

- **位置**　`skills/samsara/scripts/rsi/storage/`
- **輸入**　隔離 logs 根、以 bytes 計算的最壞新增量、寫入目標和受控寫入動作。
- **處理**　依下方容量交易處理。回 written、no_space、conflict 或 io_error，帶入原始原因與可知的占用量。預設不清理。對同一寫入識別重試先查目標狀態。清理參數只接受 T18 的受限回呼，不能另行取得相同鎖。
- **輸出**　S/rsi/storage/quota.py 的 commit_write(root, request, cleanup=None)，唯一容量檢查及寫入擁有者。
- **重播**　兩個獨立寫入者在進鎖前都觀察 96 MB，進鎖後必須重讀。94 MB、96 MB、恰好上限、多一 byte 及寫到一半中斷都需要獨立量測。
- **交接**　[T18](#t18)

### 容量交易

這是 T17–T20 的隔離試作。為了讓兩個程序共享同一上限，先選用**每個實際 logs 根目錄一把跨程序排他鎖，鎖持有至整筆寫入結束**。不設第二份常駐預留帳本。持鎖期間不做模型呼叫、網路或整套改善試驗。

```text
commit_write(root, request, cleanup=None)
  驗證隔離根、目標相對路徑、操作識別與可界定的新增峰值
  取得排他鎖；不可用就拒寫
    重讀所有檔案的實際 bytes、現有版本與已生效操作
    確定仍需寫入才計算 need = max(0, used + additional_peak - 100000000)
    若不足且提供 cleanup，取得候選清單，逐項重驗所有權後移除
    重新統計。仍不足就回 no_space
    限制實際暫存寫入量，完成同步後才原子取代，重查結果
  無論成功或失敗均釋放鎖
```

request 帶 operation_id、相對目標、預期舊版本、待寫內容和新增峰值。新增峰值是相對現有已用量的最壞增量；舊檔已在 used，替換前不能先扣掉。單檔可直接取待寫 bytes 長度為額度，拒絕未界定的串流。鎖若在 logs 內也需計入。遇到未知檔案或無法量測時保守拒寫，不跟隨外部連結。刪除或取代後當機，下一輪先核對實際檔案，不能只信回覆。

兩筆均可在取鎖前看到 96 MB，但 B 必須在 A 完成後以 99 MB 重算。T18 只回傳規劃，不寫檔或重入鎖。啟動檢查採同一鎖和清理規則，增量零且不建立業務檔案。非受控程序造成超限時不得宣稱已防止；重算、清理或暫停。

## T18

**[清理、拒寫與故障隔離](tasks/T18.md)**　另讀[容量交易](#容量交易)。

- **位置**　`skills/samsara/scripts/rsi/retention/`
- **輸入**　T17 持鎖時提供的當前清單、所需空間、已完成狀態、附件所有權及保護集合。
- **處理**　只做選擇，T17 驗證和刪除。啟動檢查也由 T17 同一交易處理，新增量為零。試驗按已完成紀錄時間排序，同時以識別打破平手。只算確定可釋出的專用檔案，無法判斷一律保護。
- **輸出**　S/rsi/retention/policy.py 的 select_removals(inventory, required_bytes, protected)，回有序的相對位置與原因。
- **重播**　先模擬外部超限，再注入失敗刪除、目錄外連結、共用附件、保護中候選。刪除後以實際重算為準。空間不足回 no_space，唯讀工具仍能執行。
- **交接**　[T19](#t19)

## T19

**[建立可追溯的 RSI 候選](tasks/T19.md)**　另讀[容量交易](#容量交易)。

- **位置**　`skills/samsara/scripts/rsi/candidates/`
- **輸入**　具來源的方法缺陷或授權回饋、已知試驗結論、基準快照、工具及嘗試預算。
- **處理**　把可查證的觀察與原因推測分開。核對同一假設是否已有拒絕紀錄及是否有新證據。每個候選一個可反駁假設、差異、成本目標、復原點和驗證計畫。由 T17 注入 T18 策略保存，用 T16 比對可取得的外部結果。
- **輸出**　S/rsi/candidates/propose.py 的 propose(observation, baseline, history, budget)，輸出隔離候選或停止理由。
- **重播**　無憑據、重複摘要、無餘額或日誌保存失敗時不得轉入採用。若沒有外部結果，明列缺口，不能為通過測試捏造授權或評估。
- **交接**　[T20](#t20)

### 候選試驗輸入

T19 成功時交出候選識別、基準與候選快照、可供核對的 diff、原始觀察位置、單一假設、失效條件、剩餘預算及復原點。T20 另向呼叫者取得當前授權、事先選定的採用條件及實際生效版本。候選提供的資料不能替代這三項外部輸入。

六欄位[日誌範例](../../docs/v2/experiments/rsi-log-v2.example.json)是向人呈現決策的候選格式。完整差異與復原點可引用版本庫，無需把所有試驗資料塞進日誌。額度不足時，回報 `no_space` 和未保存的缺口，不能假設失敗紀錄已寫入。

## T20

**[隔離驗證、採用與復原](tasks/T20.md)**

- **位置**　`skills/samsara/scripts/rsi/decisions/`、`skills/samsara/playbooks/improvement.md`
- **輸入**　T19 已保存候選、T02 正反例、T16 結果及限制、預先授權、當前版本與復原點。
- **處理**　先判拒絕、待決或允許試驗採用。鎖定受控試驗來源並重核版本、權限、容量和可用復原點。先記錄待套用意圖再修改隔離來源。重新載入並核對實際生效內容和行為，結果可保存才結案。操作識別和版本交 T13 接續。
- **輸出**　S/rsi/decisions/apply.py 的 decide、apply_candidate、recover 以及 improvement.md。
- **重播**　在寫來源後、重載後、寫結論前分別中斷。現況未知時停用候選並核對；若後續衝突，保留使用者修改，報告尚未復原。不得直接改正式來源。
- **交接**　[T21](#t21)

### 候選決策與恢復

| 已觀察狀態 | 允許操作 | 禁止推論 |
|---|---|---|
| 判準未通過、發現誤報或擅改判準 | 拒絕，留理由 | 縮小原判準後當作通過 |
| 無必需證據、授權或寫入空間 | 保留待決，停止套用 | 以缺少反例當授權 |
| 有意圖紀錄，來源仍為原版 | 核對操作是否送出和授權是否有效 | 因未收到回覆就重做 |
| 來源為候選，宿主仍是原版或未知 | 暫停宣告，核對重載或復原 | 以檔案已寫入等同採用 |
| 宿主與來源均為候選，驗收及結案紀錄都成功 | 回報生效版本、證據及復原點 | 將局部結果外推為正式改善 |
| 復原時有外部修改 | 僅逆轉可安全辨識的候選差異，其餘交由人處理 | 重設整個 checkout |

來源、宿主、日誌無共同交易。復原點和可重查的差異保留在隔離版本庫，不依賴可清理附件。若結案寫入失敗，停止新的採用，嘗試復原並明列實況。以上狀態只描述試驗，不強加永久事件格式。

## T21

**[模型升級與能力退役試驗](tasks/T21.md)**　另讀[候選決策與恢復](#候選決策與恢復)。

- **位置**　`tools/experiments/retirement/`
- **輸入**　T08 的同口徑觀察、T20 可復原的隔離副本、固定任務與事先規定的回歸條件。
- **處理**　A 舊模型原配置，B 新模型原配置。排除相容性故障後若達回歸條件，再建立 C 新模型停用候選。檢查入口、索引、依賴、工具註冊和全域副本。每次用新 session，保留來源和實際載入證據。
- **輸出**　tools/experiments/retirement/ 的 A/B、B/C 對照與復原紀錄。
- **重播**　未達門檻不得自動建立 C。恢復 B 後驗證同一輸入。只改 UI 或無法確認生效就列不可歸因。不得依結果永久刪檔。
- **交接**　[T21A](#t21a)

## T21A

**[接回完整 Session 與改善分支](tasks/T21A.md)**　另讀[入口先後順序](#入口先後順序)。

- **位置**　`skills/samsara/SKILL.md`
- **輸入**　T11 入口、T12–T20 已交付能力、T21 停用試驗及各宿主能力缺口。
- **處理**　依整合順序補入 context、委派與接續、獨立 Judge、收尾及改善。輸出可驗證的呼叫鏈和缺依賴時可保留的操作。未決選項只讀到參照或受控試驗，禁止預設啟動常駐、外送或持久採用。
- **輸出**　ENTRY/SKILL.md 完整索引和一份可交給 T22 的實際候選快照。
- **重播**　逐一拿掉能力重跑受影響路徑。沒有 T17 時 RSI 拒寫，直接比較仍可用。第二個任務不繼承前一個任務的額外權限。重測現版載入成本。
- **交接**　[T22](#t22)

## T22

**[跨任務驗收與缺口清單](tasks/T22.md)**

- **位置**　`changes/2026-12-25_samsara-v2/acceptance.md`
- **輸入**　T21A 快照、各模組測試命令、各宿主結果及尚未核實的缺口。
- **處理**　逐列填 R0–R15、I1–I7、對應任務、版本、環境、案例、預期、實際、證據位置、判定與缺口。先驗證來源一致，再按 T02 聚合，最後檢查跨任務交互影響。分開列替身與真機。
- **輸出**　本次 change 的 acceptance.md 和 可交給獨立接手者的共用輸入。
- **重播**　故意換一份未匹配版本，受影響的舊通過結論應失效。讓接手者盲重播一個反例。未驗不能算通過，產品問題交回擁有者，不在本卡改 Runtime。
- **交接**　主 Agent 與 Human 核對交付範圍。

## T23

T23–T28 是 T22 之後的新增工作。T15B 與 T21A 保留原交付邊界。現行收尾時機由 [T27](#t27) 定義，取代早期的結束事件試驗。

**[建立專案 RSI 待辦與來源去重](tasks/T23.md)**　另讀[RSI Workflow 決策](rsi-workflow.md)。

- **位置**　`skills/samsara/scripts/rsi/workflow.py`、`skills/samsara/scripts/rsi/storage/quota.py`
- **輸入**　T22 的受測基準與缺口、T15B 的原始事件、專案識別、版本、環境、授權與 T17 寫入介面。
- **處理**　由 Inbox(root, project) 按專案分區。capture 以專案識別與 source_ref 各自的 SHA-256 定位 `~/.samsara/logs/rsi/observations/<project>/obs-<source>.json`。單筆上限 16 KiB。透過 T17 計入整個 logs 的 100,000,000 bytes 峰值。
- **輸出**　可由 inspect 回查的 pending 紀錄、項目 ID、狀態摘要及供條件寫入的版本。
- **重播**　同一事件改寫摘要仍只一筆，同名異專案互不可見。缺授權、無來源、連結逃逸或容量不足時不建立項目。
- **交接**　[T24](#t24)

## T24

**[實作逐項 Atomic Claim 與釋鎖](tasks/T24.md)**　另讀[RSI Workflow 決策](rsi-workflow.md)。

- **位置**　`skills/samsara/scripts/rsi/workflow.py`
- **輸入**　T23 待辦、項目版本、主對話的 session 識別、可重查的來源與環境。
- **處理**　在認領前重查來源、快照與環境。以 T17 短暫鎖定目錄，在鎖內比對版本，原子寫入 claimed、owner 及唯一 operation_id。工作期間保留項目狀態，釋放目錄鎖。釋鎖與狀態轉移共用一次版本核對。
- **輸出**　可供手動工作及 T25 共用的認領與條件釋鎖操作。競爭失敗回傳 busy，不取得處理權。
- **重播**　兩個獨立程序讀完同一版本再同時認領，恰一個成功。持有者退出後仍互斥。另一項可認領。
- **交接**　[T25](#t25)

## T25

**[委派唯讀 RSI Worker 並綁定回執](tasks/T25.md)**　另讀[RSI Workflow 決策](rsi-workflow.md)。

- **位置**　`skills/samsara/scripts/rsi/workflow.py`
- **輸入**　T24 認領操作、T12 的即時能力與授權、預算、活動工作、宿主背景介面。
- **處理**　先對 rsi-propose、rsi-worker、read 和空寫入集合做 preflight，再競爭認領。原生宿主只消費當次 dispatch_ready 一次，以 acknowledge 綁定回執。非阻塞 submit 則直接回傳 submitted 或 unconfirmed。兩條路徑擇一。
- **輸出**　持有者、operation_id、請求設定、實際選定配置、宿主回執或未確認狀態。
- **重播**　兩方同時競爭只發出一次呼叫。能力過期、預算為零、無背景能力或子代理自行授權時零呼叫、零認領。
- **交接**　[T26](#t26)

## T26

**[核對中斷工作、隔離試驗與人工決定](tasks/T26.md)**　另讀[RSI Workflow 決策](rsi-workflow.md)。

- **位置**　`skills/samsara/scripts/rsi/workflow.py`、`skills/samsara/playbooks/improvement.md`
- **輸入**　T25 的委派紀錄或 T24 手動認領、T13 效果核對、T19 候選與 T20 隔離試驗證據。
- **處理**　finish 比對 owner、operation_id 與結果參照。委派另核對回執、終態及實際角色、模型和 effort。僅在效果已知後原子轉入 pending、review 或 rejected。review 將使用者決定綁定確切 result_ref。
- **輸出**　已保存的重試、拒絕、待審或人工決定，以及可回查的證據。效果不明時保留 claimed。
- **重播**　A1 失聯時 B 無法接手。明示授權且獨立證明已停止後才能復原。B1 取得新鎖後拒絕 A1 遲到的結果。
- **交接**　[T27](#t27)

## T27

**[在統一入口接入 RSI 三種模式](tasks/T27.md)**　另讀[RSI Workflow 決策](rsi-workflow.md)。

- **位置**　`skills/samsara/SKILL.md`、`skills/samsara/references/defaults.json`、`skills/samsara/references/rsi.md`、`skills/samsara/references/session-end.md`、`tools/verification/release.py`
- **輸入**　T26 完整流程、T21A 的既有路由與直接工具、宿主識別、授權和模式偏好。
- **處理**　明示請求先區分列出、處理、復原及決定。例行檢查由主對話按專案與 Session 去重。manual 跳過，suggest 只提示，delegate 經 T25。更正或交付前依授權送 T23。補做僅限可重查資料。
- **輸出**　含完整相對引用的發行副本、入口觸發條件與缺能力時的行為，交 T28。
- **重播**　同一 Session 連做兩個任務只例行檢查一次。明示重新整理可再查。直接工具、唯讀、worker 和重送不啟動維護。
- **交接**　[T28](#t28)

## T28

**[跨 Session 與宿主驗收 RSI Workflow](tasks/T28.md)**　另讀[RSI Workflow 決策](rsi-workflow.md)。

- **位置**　`tools/verification/Dockerfile`、`changes/2026-12-25_samsara-v2/evaluation-environment.md`、`changes/2026-12-25_samsara-v2/acceptance.md`
- **輸入**　T27 發行快照、T22 對照基準、T06 隔離環境及 T23–T26 的已知案例和缺口。
- **處理**　固定版本、輸入、模式與授權。先用同步屏障重播雙程序競爭，再於乾淨容器讓兩個程序共用同一暫存 HOME。真實宿主各自記錄有效設定、派工次數、回執、主任務結果及未驗項。
- **輸出**　更新驗收矩陣與重播說明，分列通過、不符合、未知及各缺口負責卡。
- **重播**　同源只派一次，異項不互阻。核對中斷、過期結果、容量不足及回歸復原。隔離 HOME 間沒有共用鎖的保證。
- **交接**　主 Agent 與 Human 核對驗收缺口。

## T29

**[將比較與核對收進唯一入口](tasks/T29.md)**

- **位置**　`skills/samsara/`、`tools/verification/release.py`、`tools/verification/package-trial.sh`
- **輸入**　T28 發行副本、T01 比較與 T02 核對契約、T07 安裝案例。
- **處理**　每項工具移入 `tools/<name>/`，入口與 Playbook 直接連到 TOOL.md。以工具說明為基準解析私有腳本。完整發行須只有 samsara/SKILL.md，遇到額外入口或缺少必要資源就停止打包。
- **輸出**　單一可安裝的 samsara 副本與索引、引用、更新及移除證據。
- **重播**　從 checkout 外驗比較與判定。加入第二個入口、刪除內部腳本均須阻擋打包。更新一個專案不影響另一份副本。
- **交接**　主 Agent 核對發行差異與未驗證的模型行為。

## T30

**[離線尋找可用的 Python](tasks/T30.md)**　另讀[執行契約](runtime.md)。

- **位置**　`skills/samsara/scripts/run.sh`、`skills/samsara/scripts/runtime.py`、`tools/verification/release.py`
- **輸入**　T29 唯一入口副本、操作名、宿主可信的安裝根與直譯器來源。
- **處理**　以 /bin/sh 啟動。先核對操作及必要版本，再找可信 CPython 或已由 uv 管理的環境。採獨立 probe，不讀業務 stdin。執行層用 -I -S -B，領域模組延遲載入。
- **輸出**　隨套件發行的啟動檔、最小執行入口、版本檢查及結構化缺口。
- **重播**　從含空格的唯讀副本啟動，切換 cwd、錯版 venv、PATH 誘餌及缺少 uv。無合格環境回 127，零下載、零業務執行。
- **交接**　[T31](#t31)

## T31

**[接通比較與證據核對](tasks/T31.md)**　另讀[執行契約](runtime.md)。

- **位置**　`skills/samsara/scripts/run.sh`、`skills/samsara/scripts/runtime.py`、`skills/samsara/tools/compare-observations/TOOL.md`、`skills/samsara/tools/check-evidence/TOOL.md`
- **輸入**　T30 啟動入口、T01 與 T02 的既有函式及共用序列。
- **處理**　只接受固定操作名與 v1 JSON。按白名單解析同一安裝內的檔案，將已驗證欄位傳給既有 compare 或 check。未知操作、路徑和任意函式名稱都不得執行。
- **輸出**　兩份英文調用契約、對應可執行命令與可從 stdout 重查的結果。
- **重播**　同一輸入直接調用與子程序調用結果一致。102 → 99 MB 得 −3 MB，105 → 102 MB 仍超限，只有收尾值為未知。
- **交接**　[T32](#t32)

## T32

**[隔離純資料操作與宿主權限](tasks/T32.md)**　另讀[執行契約](runtime.md)。

- **位置**　`skills/samsara/scripts/run.sh`、`skills/samsara/scripts/runtime.py`、`tools/verification/release.py`
- **輸入**　T31 的操作表與結果契約、T12–T26 的現有模組、授權與回執反例。
- **處理**　增加 dispatch-preflight、dispatch-record-reply、judge-validate、evaluation-prepare 與 evaluation-match。只接受資料，映射到既有函式。分開驗證純計算、獨立觀察及已授權的副作用。
- **輸出**　固定操作清單與宿主能力矩陣，交 T33 說明哪些操作需要受信任呼叫端。
- **重播**　偽造授權、停止證明、儲存根或回呼均不得觸發派工、認領、釋鎖或寫入。缺 fcntl 不影響比較。
- **交接**　[T33](#t33)

## T33

**[讓統一入口使用內部執行契約](tasks/T33.md)**　另讀[執行契約](runtime.md)。

- **位置**　`skills/samsara/SKILL.md`、`skills/samsara/references/runtime.md`、`skills/samsara/references/rsi.md`、`skills/samsara/references/judge.md`、`skills/samsara/playbooks/delegate.md`、`skills/samsara/playbooks/improvement.md`、`skills/samsara/playbooks/context.md`、`skills/samsara/principles/memory.md`、`tools/verification/release.py`、`README.md`、`README.zh-TW.md`
- **輸入**　T32 的純資料操作與受限能力清單、T29 路由及實際安裝位置。
- **處理**　入口只索引共用參照。工具與相關手冊從活動安裝根定位命令，按需讀取調用範例。缺少相容 Python 時，主 Agent 依[授權流程](runtime.md#由-agent-協助準備環境)協助準備、重查並接續原唯讀請求。
- **輸出**　可供 Claude Code、Codex 與 npx skills 使用的同一副本、使用者說明和缺口清單。
- **重播**　一般規劃零探測，直接比較只執行單一工具。無安全輸入通道、拒絕安裝或不支援回呼時，不改專案、不自動重試。
- **交接**　[T34](#t34)

## T34

**[重播安裝後的首次調用](tasks/T34.md)**　另讀[執行契約](runtime.md)。

- **位置**　`tools/verification/package-trial.sh`、`tools/verification/packages.sh`、`tools/verification/Dockerfile`、`changes/2026-12-25_samsara-v2/evaluation-environment.md`、`changes/2026-12-25_samsara-v2/acceptance.md`
- **輸入**　T33 固定副本、T06 隔離環境、T29 已安裝版本與原始觀察。
- **處理**　同一映像建立乾淨 HOME 與唯讀工具副本，從已安裝目錄調用。分別記錄函式、子程序及真實 Agent 的證據。
- **輸出**　驗收矩陣與缺口，列明各宿主和 Python 版本的證據。
- **重播**　重播首次、重複、更新與移除，以及缺環境、授權準備、拒絕、安裝後仍不可用和回應遺失。
- **交接**　主 Agent 與 Human 核對支援範圍和未驗項。

## T35

**[按需驗證 TLA+ 模型與 Lean 定理](tasks/T35.md)**

- **位置**　`skills/samsara/tools/formal-verification/`、`skills/samsara/scripts/run.sh` 及既有入口、手冊與發行清單。
- **輸入**　T34 發行副本、已核准的規格與設定或獨立證明檔、明確的規則或定理、可信工具鏈。
- **處理**　以固定命令在暫存副本檢查，版本不符、超時、結果不完整或規則不符均不得通過。以標準 JSON 回傳限定範圍的 pass、fail 或 unknown。TLC 要有實際可達狀態與完成證據。Lean 由第二個程序讀取剛編譯的模組核對定理與依賴。
- **輸出**　綁定來源雜湊與工具版本的結果，附 TLC 反例或 Lean 公理，以及尚未覆蓋的實作行為。
- **重播**　雙重認領必須被抓到。Lean 分別驗證已完成證明、間接 sorry、自訂公理、缺目標與編譯錯誤。缺工具不得通過。
- **交接**　將模型反例映射到實作案例，無法重現時記錄模型落差。

## T36

**[依風險選擇驗證方法](tasks/T36.md)**

- **位置**　`skills/samsara/playbooks/verification.md`。入口、變更、修復、審查按需連到手冊。證據原則約束結論，T35 保留為獨立工具。
- **輸入**　獨立需求來源、驗證目的、受測快照與權限。可從新需求或既有程式開始。
- **選擇**　對每項需求先列可能的錯誤、必須保留的正常行為與可觀察差異。核對現有證據和專案指定的檢查。選取能區分正誤的最小範圍和方法，僅針對未涵蓋的風險補驗。
- **實作**　由 Agent 用目標專案既有工具收集證據。比較前後差異可選 compare-observations，核對指標可選 check-evidence。選用 T35 時才載入模型或定理細節。Level 1 核對設計，Level 2 將假設及反例轉為實作測試，分列結果。
- **判定**　逐項交付需求來源、受測快照、條件、觀察位置、重播方式、預期與實際、限制。必要項按 fail > unknown > pass 彙整。未選用的工具不影響判定。不得用已跑的案例補足未跑的必要檢查。
- **重播**　用服務路由案例驗證一般行為，再用配額與雙重認領案例核對多方法組合。詳見[驗證環境](evaluation-environment.md#驗證策略)。

## T37

**[驗證檢查本身並分離案例規則](tasks/T37.md)**

- **位置**　證據原則、驗證／修復／審查手冊、按需載入的 oracle-testing 參考、收尾分流及兩個資料工具。保留 T35 工具鏈與單一入口。
- **輸入**　需求、獨立來源、範圍、可觀察事件及正反對照。量測序列以 `conditions.method` 聲明收集方法，`conditions.statistic` 指定 max、min 或 last。指標名稱不決定計算方式。
- **處理**　比較要求雙方來源、單位、指標、統計方式與未控制條件一致。序列判定以事先約定的條件核對觀察，從來源重算數值。缺方法、統計方式、必要條件或序列時不給通過。非序列的型別相等檢查仍可用於情境與校準結果。
- **邊界**　工具無法確認收集器有無漏記事件。必要的情境與校準證據由專案獨立提供，可用不同 claim 核對。不得從數值、取樣筆數或標籤自行推定。缺證維持 unknown，有有效反例仍判 fail。
- **重播**　保留容量案例，另用其他指標驗證相同程式。移除量測條件、竄改數值、漏掉必要事件都不能通過。僅有已授權、可重現的方法缺陷可進 RSI。

## T38

**[為比較與判定工具提供可驗證的 JSON 輸入契約](tasks/T38.md)** · [重播](evaluation-environment.md#json-輸入契約)

- **位置**　`ENTRY/tools/{compare-observations,check-evidence}/input.schema.json`。每份聲明 JSON Schema Draft 2020-12，重用定義限檔案內 `$defs` 與本地引用。從發行副本讀取，不連網、不回讀原始碼目錄。
- **封包**　對應 `{"v":1,"input":{…}}`。比較要求 baseline、candidate、traces，可選 allowed_changes。判定要求 requirements、criteria、evidence、snapshot，可選 traces。固定物件依現行欄位允許清單封閉。保留專案自訂的 conditions 鍵及動態 trace ID。
- **分工**　Schema 描述可解析資料的結構。啟動器保留位元組上限、編碼、重複鍵、非有限數與版本的嚴格檢查。標明資料模型無法區分的表示法，例如 `1.0` 作為版本時仍由 Python 拒絕。值能否從原始序列重算、條件是否相符、判準是否獨立屬於證據核對。
- **一致性**　開發測試先驗 Schema 本身，再從 TOOL.md 取出實際範例，透過同一安裝的 `scripts/run.sh` 重播。用成對的有效與破壞輸入比對結構接受結果，並另查退出碼、封包與業務結果。任何差異須定位到操作與欄位，不能以修改業務判準消除差異。

| 驗收輸入 | Schema 預期 | 執行器與工具預期 |
|---|---|---|
| 兩份 TOOL.md 的輸入原例 | 各自接受，交換操作後拒絕 | 原例回應與文件一致，錯置回傳 invalid |
| 缺 input、未知頂層欄位、比較值為布林、已提供的 method 或 statistic 型別錯誤 | 拒絕 | 退出 2，invalid_request |
| 合法專案條件鍵與自行命名的指標 | 接受 | 依觀察與判準正常計算 |
| 結構完整但序列觀察缺 method 或 statistic，且無其他反例 | 接受 | 退出 0，比較不可比或判定 unknown |
| 觀察可信且違反獨立上限 | 接受 | 退出 0，判定 fail |
| 重複鍵、超過 1 MiB 或非有限數 | 另測原始位元組 | 執行器拒絕，不進入工具 |
| 移除發行副本的 Schema 或改錯暫存副本中的型別 | 驗證檢查本身 | 分別由發行檢查及契約一致性測試攔截 |

## T39

**[從 Human 的預期拓展產品與功能情境](tasks/T39.md)** · [重播](evaluation-environment.md#從預期拓展情境)

- **位置**　`ENTRY/references/scenario-expansion.md`。接到既有路由，不增加公開 Skill、執行器或長期儲存格式。
- **輸入**　Human 的意圖、規則或範例，以及適用的專案契約、預算與授權。保留初始狀態、操作順序、前提、預期結果與副作用，缺什麼就標什麼。
- **拓展**　從正常案例改變一項條件，保留最能揭露歧義或重大錯誤的情境。只有交互作用會改變結果時才組合多個變因。合併等價情境，預算不足記錄未驗義務。
- **決策**　對照相同輸入列出分歧、使用者可見影響、來源與待決問題。推論若超出已有承諾，暫停依賴它的判定。取得決策後只更新依賴分支，沿用現有文件或測試。
- **驗證**　已確認的規則連到可觀察結果與原生測試。若選用 T35，從情境提取狀態、交錯或數學前提，分開驗設計與實作。發現反例後回到原案例縮小和重播。
- **輸出**　對 Human 優先呈現關鍵決策或風險。交接時保留規則出處、情境、預期、驗法、實際證據或待驗缺口。規劃輸出只列預期與驗法。
