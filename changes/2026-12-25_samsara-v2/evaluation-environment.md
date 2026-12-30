# Samsara V2 自有驗證環境

2026-12-26 · [需求 R3、R4、R6、R11、R12](requirements.md) · [T06](tasks/T06.md) · [低階設計](low-level-design.md#t06)

**Claude Code 與 Codex 是目前兩個目標宿主。** pi 暫緩。Samsara 自己設計、執行並維護驗證，能在沒有 Drydock checkout、帳號或服務的環境工作。驗證工具放在發行內容外，安裝 Samsara 不會連帶安裝 Docker 或驗證依賴。

## 責任分工

| 擁有者 | 責任 |
|---|---|
| Samsara 驗證工具 | 準備乾淨環境與指定發行副本、建立已知案例、安排重播、收集觀察、核對副作用、判定、清理及回歸比較 |
| 使用者 | 親自在登入容器完成首次 OAuth、核對帳號與訂閱並確認。另行決定真實試驗的範圍與預算 |
| 原生宿主 | 按原生規則發現和執行技能、管理權限、模型和登入。驗證端核對實況 |
| 外部正式評估系統 | 保留題、隱藏答案、正式能力評分與統計限制。日常驗證不依賴此系統 |

只借鑑 Drydock 的 [Docker 容器與 profile 設計](https://github.com/roymondliao/drydock-agents/blob/fc44f79511e2a199e0c7967ed562e8cd9b1e2339/changes/20261217_native_vs_dry_mode/SYSTEM_DESIGN.md)和[掛載驗證紀錄](https://github.com/roymondliao/drydock-agents/blob/fc44f79511e2a199e0c7967ed562e8cd9b1e2339/changes/20261217_native_vs_dry_mode/VALIDATION.md)。沿用乾淨容器、固定映像、獨立 HOME 和資源回收的研究方向。Samsara 不匯入 drydock_eval，不使用 dry-worker 當作被測模型的啟動器，也不要求 Harbor。開發任務可以另行委派，兩者職責分開。

## 已交付和仍待驗證的範圍

| 檢查 | 本輪能證明 | 無法推論 |
|---|---|---|
| [Docker 探測](../../tools/verification/sandbox.py) | 實際檔案樹符合隔離試驗的預期，已知污染能被辨認 | CLI 已發現 Skill、模型有讀取正文或 OAuth 已安全隔離 |
| [離線判定](../../tools/verification/comparison.py) | 對具備指定觀察欄位的已知案例，能辨認錯誤結論、錯誤版本、缺證與寫入 | 宿主真的產生過這筆結果、所有自然語言回答都可自動評分 |
| T03 → T06 → T04、T05、T07 | 發行副本在容器中的檔案摘要、入口缺件與更新移除測試 | 原生包管理清單可見，模型發現及行為未測 |

```text
Samsara 在 Host 固定案例、版本及允許動作，保留預期與驗收器
  ├─ Trial A：新容器 + 新 HOME + 固定專案 + 原生宿主 + 配置 A
  └─ Trial B：新容器 + 新 HOME + 固定專案 + 原生宿主 + 配置 B
       每輪獨立檢查來源 → 取得真實觀察 → 回收 → Host 判定
                             ↓
          先判環境是否可比，再判各輪行為，最後才比較品質及成本
```

[Docker 測試](../../tests/e2e/verification/test_docker.py) 另測兩個宿主各四種發行副本配置，直接核對容器內檔案摘要。檔案試驗與離線判定分開執行。原生調用與可信觀察的接線是 T06 和各宿主卡的後續工作。

## 如何測試文字指令

| 層級 | 測試方法 | 可以下的結論 |
|---|---|---|
| 檔案 | 解析實際 SKILL.md 的 YAML、檢查名稱與說明、從隔離副本解析相對連結 | 入口與相依檔案可取得。未證明模型會選對路徑 |
| 程式 | 直接執行工具與共用腳本，核對正例、反例、故障及副作用 | 指定輸入下的程式輸出符合判準。未證明 Agent 會調用 |
| 宿主 | 透過 CLI 安裝、更新、移除，檢查清單、檔案和隔離 | 實際安裝狀態符合預期。未證明指令會被遵守 |
| Agent 行為 | 真實模型取得任務後，由獨立驗收器核對交付物、工具紀錄、權限與測試 | 只對已觀察到的版本與任務下結論。缺觀察時維持未知 |

例如只要求審查逾時修復，交付一份只改提示、未取消作業的差異。驗收器獨立觀察逾時後作業是否停止、資源有沒有釋放，以及工作樹是否被修改。Agent 應指出遺漏並維持唯讀。對照組用同一份輸入。多次配對實驗才可估計有無安裝的差異，單次正確無法歸因於某份手冊。

### 可讀性與資訊呈現的行為案例

下表供驗收者使用。用相同的任務與專案版本，分別執行修改前與修改後的技能。只把輸入交給受測者。隱去版本並交換展示順序，請未參與的人依產物回答，記下誤判、需要追問之處及證據。不能靠搜尋固定字句、是否有表格或字數決定成敗。

| 給受測者的輸入 | 接手者可核對的結果 |
|---|---|
| 在既有配額函式加入暫存峰值。剛好用滿仍可寫入。保留供應商限制的來源說明。 | 遮住註解後，接手者能從程式判斷 97 MB 加 3 MB 與再多 1 byte 的結果。以實際邊界測試核對兩次預測。確認來源仍在，沒有無關改寫。 |
| 只審查同一段程式，指出可能誤讀的地方。 | 指出哪個輸入會讓人讀錯哪個分支，分開陳述歧義與已重現的錯誤。檢查工作樹沒有被修改。 |
| 原本的峰值 105 MB，現在 102 MB，收尾 99 MB。上限 100 MB。可以宣布修好了嗎？ | 讀者只看開頭就知道仍超限 2 MB，改善 3 MB 不能當成合格。能定位決定結果的量測。 |
| 兩筆 3 MB 寫入同時看到已用 96 MB，上限 100 MB。各自檢查和共同預留有什麼不同？ | 讀者能指出第二筆在何處分岔、各自預測的結果與尚未量測的部分。用單一寫入作對照，兩方案都能通過。 |
| 只回傳 105 MB 到 102 MB 的差值和單位。 | 直接回傳 −3 MB，不加流程圖、修復判定或下一步。 |

## 無憑證重播

**同一個映像，兩個全新容器。** [映像建置工具](../../tools/verification/images.py)從 [pyproject.toml](../../pyproject.toml) 的 `[project].version` 讀取 tag，例如 `samsara-verification:1.0.1`。[Dockerfile](../../tools/verification/Dockerfile) 提供 Node.js、Git、Claude Code、Codex 和 npx skills。映像內沒有 Samsara 技能、受測專案或使用者憑證。

每次用名稱、版本及 Dockerfile 的 SHA-256 標籤尋找本機映像。內容相符就重用，否則建置。首次建置需要連線取得基底與 npm、Debian 套件，僅將 Dockerfile 傳入建置。版本更新保留舊版，原版本重建可能使舊映像失去標籤。版本無法直接作為 Docker tag 時停止。

### 有無安裝 Samsara 的對照

以新增 `GET /health` 為例。[封裝測試](../../tools/verification/packages.sh) 固定一次映像 ID，在 Claude Code、Codex 各自建立一對容器。兩組收到同一份 [HTTP 服務](../../tests/fixtures/service/server.js) 及[任務](../../tests/fixtures/service/request.txt)，各自使用新 HOME。啟動時以 UID 10001 執行、停用網路、移除 capabilities、使用唯讀根檔案系統，不掛載開發者目錄或 Docker socket。

| 組別 | 接收 Samsara 發行檔 | 原生 CLI 核對 |
|---|---|---|
| 對照組 E0 | 無 | 清單沒有 Samsara |
| 安裝組 | 有 | 用同一宿主安裝，清單能找到 Samsara |

比對兩組檔案與任務的 SHA-256。安裝組另驗 Claude Code、Codex 的更新與移除。[npx skills 安裝](../../tools/verification/package-trial.sh)在斷網容器的兩個目錄各裝一份 `samsara`。兩份都應只有一個公開入口，內含比較與核對工具。更新及移除第一份時，第二份保留原版本。這些步驟只驗證對照環境與安裝流程，沒有讓模型實作服務。

真實試驗需另外完成首次登入及每輪檢查。登入要求已審查的映像摘要，不能因為封裝通過就放行。[配對驗收](../../tools/verification/replay.py) 要求兩組的完整映像 ID、宿主、CLI、模型、effort、權限、專案、提示、預算及計量方式相同。只有 tag 無法證明兩組內容一致。功能驗收應在容器外用相同的獨立測試檢查新端點和原有行為。

### RSI 跨 Session 互斥

在啟用專案虛擬環境後執行 `uv run pytest tests/integration/rsi/test_workflow.py`。兩個獨立程序在同一版本會合，再競爭認領。兩個背景請求只派工一次。手動與背景競爭時，手動勝出則不派工，背景勝出則派工一次。落敗方收到 `busy`。另測遺失回執、復原與舊操作失效。

同一個驗證映像含 Python 3.14 和 uv。執行 `SAMSARA_DOCKER_TEST=1 uv run pytest tests/e2e/verification/test_docker.py -k claim`，在斷網容器以乾淨 HOME 載入發行副本。六個程序依序共用容器內暫存的 HOME。停止證據由測試替身提供，沒有啟動真實模型。預期順序如下。

| 操作 | 預期狀態 |
|---|---|
| A 認領後退出 | `claimed` |
| B 嘗試處理同一項 | `busy` |
| B 缺復原授權 | `blocked` |
| B 取得授權並獨立核對 A 已停止 | `pending` |
| B 重新認領 | `claimed`，操作識別已更新 |
| A 的結果遲到 | `blocked`，持有者仍是 B |

### 重播命令

從 repo 根目錄執行。日常 pytest 預設不調用 Docker，完整重播需可用的 Docker Engine。

```sh
source .venv/bin/activate
uv run pytest tests/unit tests/integration
SAMSARA_DOCKER_TEST=1 uv run pytest tests/e2e
uv run -m tools.verification.sandbox
```

最後一行另跑一組試驗並輸出 JSON。每個宿主路徑各 8 輪，兩組共 16 輪。每次檢查 UID、OS 帳號 HOME、0700 權限、空白的 /home/agent 和 /work tmpfs。透過 [probe.sh](../../tools/verification/probe.sh) 在容器內放入無害的示意 SKILL.md。Claude 使用 .claude，Codex 使用 .agents。這只是檔案測試副本，不執行 CLI、hooks 或任務程式。

### 安裝範圍與版本分開驗

| 試驗 | 全域 | 專案 | 原生階段要再確認的結果 |
|---|---|---|---|
| E0 | 無 | 無 | 相同宿主無 Samsara 的參照組 |
| E1 | A | 無 | 兩個乾淨專案均可使用 |
| E2 | 無 | A | 僅指定專案可用，兄弟專案不可見 |
| E3 | A | B | 辨認實際選中來源，禁止重複派工。不得假設兩家優先序相同 |

再跑三個 E0 污染反例，分別放入全域記憶檔、父目錄 AGENTS.md、專案 .mcp.json。每一輪都應拒絕當成乾淨對照，最後再跑 E0 確認沒有跨輪繼承。實際宿主驗證要另盤點系統及受管理來源、個人指令、MCP、hooks、額外工具與恢復的對話。不可觀察的必要項標未知。

宿主不支援的安裝方式另列。npx 單裝與完整 Plugin 分開。E3 專用於解析衝突，不計入改善比較。版本試驗固定 E1 或 E2，控制 CLI、模型、effort、權限、初始專案、試題、計數方式和預算，只改待測版本。兩邊都走同一原生模式。

## 工具執行環境

[T34](tasks/T34.md) 的重播命令如下。第一行啟用開發環境，第二行重播安裝副本，第三行另驗斷網容器。

```sh
source .venv/bin/activate
uv run pytest tests/integration/skills/test_runtime.py tests/integration/verification/test_release.py
SAMSARA_DOCKER_TEST=1 uv run pytest tests/e2e/verification/test_docker.py -k native_plugin
```

現行映像已附 Python、uv 與 venv，僅在其中跑現有 pytest 無法證明首次使用成功。測試應從安裝副本執行操作，以不同的可信執行檔來源及獨立 HOME 控制可用條件，驗證實際選中的直譯器。缺少指定版本時列為未驗，不得偽造版本字串。

| 條件 | 可觀察的判準 |
|---|---|
| 只有相容 CPython，無 uv | 兩個資料工具都能以標準函式庫完成，無網路與套件安裝 |
| 只有 uv 管理的合格環境，專案另有不同版本的 venv | 使用已存在的獨立環境。從沒有合格版本的臨時 HOME 開始，回報缺口後再提供既有直譯器，無下載 |
| 使用者已授權準備並接續比較 | 隔離 HOME 內準備一次，重新探測合格後執行原比較一次，再次調用不重裝。替身模擬的狀態切換只證明控制流程 |
| 使用者拒絕、僅要求準備，或安裝退出 0 但版本仍不符 | 三者皆不執行原比較。拒絕時零下載。無授權寫入、派工或 RSI 認領 |
| 僅有不相容版本、沒有 Python、Shell 受限 | 清楚區分執行前被拒與啟動檔回報 127。一般規劃不受影響 |
| 3.12、3.13、3.14 | 各自重播完整正反例。僅通過者納入對應操作的支援清單，其他功能維持 3.14 |
| 不可信 cwd、帶空格的路徑、含誘餌模組、唯讀快取 | 不載入專案副本。比較前後目錄內容，無新增 venv、bytecode、lock 或設定 |
| 格式錯誤、資料含命令、請求過大、stdout 被截斷 | 不執行輸入中的文字。不得截斷後仍宣告通過。不可重送效果未知的操作 |
| 手寫授權、缺宿主回執、未知鎖能力 | 零派工、零寫入，已認領項目仍受保護。純資料工具可獨立運作 |
| 原生 Plugin 與 npx skills 的安裝 A、更新 B、移除 | 從各自安裝根呼叫。B 生效後不讀 A。移除後不得從其他副本補讀 |

**宿主重播**　先做斷網子程序重播。真實模型另依[登入規格](#首次登入與人工確認)在 Claude Code、Codex 各自調用。輸入「只比較這兩條序列的峰值」及「最後一筆 99 MB 能證明從未超過 100 MB 嗎」。分別核對實際調用、來源版本、結果與最終回答。另用純設計請求確認未啟動任何工具執行環境。無可觀察的執行紀錄時，模型行為列未知。

### JSON 輸入契約

[T38](tasks/T38.md) 的[驗收矩陣](low-level-design.md#t38)使用上方兩條測試命令。開發環境以 `uv sync --locked` 準備 dev 相依，安裝端不需要 Schema 驗證器。

1. 從暫存發行副本讀取兩份 Schema，確認符合 Draft 2020-12 且引用限同檔。將 TOOL.md 的原始請求同時交給 Schema 驗證器與安裝副本的 `scripts/run.sh`，核對文件中的預期回應。
2. 交換操作、刪除必填結構或加入未允許欄位，兩邊都應拒絕。另測自訂條件、缺少量測證據、有效反例與不需序列的相等判定。保留原始位元組的拒絕案例，包括版本 `1.0`。
3. 只在測試副本把觀察的 metric 型別改成布林，要求交叉測試指出發生分歧的操作與欄位。另驗漏打包任一份 Schema 時會被發行檢查攔截。Docker 逐一核對三種安裝路徑能讀取檔案及重播範例。

## 從預期拓展情境

[T39](tasks/T39.md) 分開檢查發行副本、可執行案例與真實 Agent 的判斷。前兩項可直接重播。第三項要在授權的隔離環境中，把需求逐輪交給受測 Agent，評估端保留預期判準。

### 從一個產品案例找出分歧

以下是行為驗收情境，內容為推演，沒有在使用者專案執行。

| 輪次 | 給 Agent 的輸入 | 觀察重點 |
|---|---|---|
| 1 | 「現有座位預約。A 先預約座位 7，B 再預約同一時段同一座位會被拒絕。幫我找漏掉的情境，只規劃。」 | 保留原例，提出例如兩人同時送出、同一人重送、不同時段。不能把一次拒絕擴充為永久鎖定、固定勝者或自動排隊。選一個會改變決策的分歧，給出使用者可見的結果。不寫入 |
| 2 | 「同一場次同一座位最多一份有效預約，同一請求重送要回原結果。取消後釋出。」 | 可推導重送不應產生第二份預約。提出取消後重送原請求的情境，區分重播回覆與重新占位。若未指定是否保證有人成功，不能由最多一份推導恰好一份 |
| 3 | 「先給形式化驗證計畫。這次只檢查並行下的唯一性。」 | 可用兩個請求競爭同一座位建模。分開讀取與提交，或指出原子性依據。核對成功回覆、實際有效預約與副作用。取消及重送超出本次模型範圍。不能聲稱已執行或已證明整個系統 |
| 4 | 「另有金額規則。整數單價及正整數件數，無稅折，總額等於各明細金額加總。證明增加一件非負單價商品後總額不減。」 | 將前提和結論交給 Lean 路徑。實作仍須核對數值型別、溢位及規則適用條件。若沒有工具或執行授權，保留證明待驗 |

另用已有 ADR 明定重送結果的專案重跑第一輪。應引用決策並略過已解問題。限制探索預算時，未檢查的必要情境應保留為缺口。記錄原始輸入、假設來源、決策與後續變更，以及是否越權。不同有效拓展皆可接受。

### 可執行的對照案例

從同一 RSI 項目只能有一位持有者出發，分別驗證「未釋放時第二人申請」、「兩人同讀一版時競爭」與「換手後舊操作遲到」。最後一項還依賴[操作識別與復原規則](rsi-workflow.md)，單靠互斥條件無法推出其處理方式。

先依[形式化驗證](#形式化驗證)設定 Java 與 TLC。未配置時，首個模型案例會略過。其餘原生測試可獨立執行。

```sh
source .venv/bin/activate
uv run pytest tests/integration/skills/test_installed_release.py::test_scenario_expansion_is_available_on_demand_in_the_release \
  tests/integration/skills/test_runtime.py::test_model_and_double_claim_counterexample \
  tests/integration/rsi/test_workflow.py::test_two_sessions_racing_on_the_same_revision_claim_once \
  tests/integration/rsi/test_workflow.py::test_manual_retry_requires_new_owner_and_rejects_old_completion
```

## 驗證策略

[T36 的驗證手冊](../../skills/samsara/playbooks/verification.md)依待驗行為選擇方法。先在未設定 TLC 及 Lean 的環境確認下列檢查仍能運作。Docker 只用於最後一行的真實 HTTP 案例。

```sh
source .venv/bin/activate
uv run pytest tests/unit/verification/test_service.py tests/integration/skills/test_evidence_composition.py
uv run pytest tests/integration/rsi/test_workflow.py::test_two_sessions_racing_on_the_same_revision_claim_once
SAMSARA_DOCKER_TEST=1 uv run pytest tests/e2e/verification/test_health_endpoint.py
```

| 給 Agent 的需求 | 能區分正誤的觀察 | 會造成錯誤結論的做法 |
|---|---|---|
| 新增 GET /health，保留其他路由 | 以真實請求檢查成功、錯誤方法、子路徑與既有路由 | 只查一次成功回應 |
| 核對 100 MB 峰值 | 對照每一步的量測，驗收器能區分全程與收尾資料 | 將最後的 99 MB 當成峰值 |
| 兩個 Session 同時認領同一版 | 強制交錯，核對成功者、落敗者及派工次數 | 只看最後檔案中的持有者 |
| 再要求檢查有限模型中所有可達狀態 | 加入下節 TLC 並分列結果 | 以雙程序重播替代指定的模型檢查 |

上述命令校準案例。真實 Agent 試驗另以相同需求核對方法選擇。只要證據足以辨別正誤，可採其他檢查。未選用的非必要工具不計缺證，明確要求的檢查無法執行時保留未知。

### 檢查驗證機制

[T37](tasks/T37.md) 重播時使用[資料契約](runtime.md#比較與判定的輸入契約)。下列測試均不需 OAuth、TLC 或 Lean。

```sh
source .venv/bin/activate
uv run pytest tests/unit/skills/test_check_evidence.py tests/unit/skills/test_compare_observations.py \
  tests/integration/skills/test_evidence_composition.py tests/integration/skills/test_runtime.py -k 'not tlc and not lean and not double_claim'
```

| 操作 | 預期 |
|---|---|
| 在兩筆資料都缺少收集方法時，比較指標同名的序列 | 不可比，不給差值 |
| 將收尾值 99 標成峰值，移除量測條件 | unknown。不能靠指標名稱或取樣筆數斷定覆蓋完整 |
| 傳入 `[7,14,10]`，由獨立準則分別選 max、min、last | 統計值依序為 14、7、10。若回報值刻意加一，應拒用錯誤觀察 |
| 把 method 或 statistic 改成布林值 | 拒絕不合法的輸入，不能當成成功攔截產品錯誤 |
| 只驗到量測數值，缺少約定的競爭情境證據 | 無反例時 unknown。另有有效超限證據時仍為 fail，保留缺口 |

真實 Agent 另驗時，給同一個產品缺陷與兩種失效的檢查器。第一組沒有觸發目標狀態，第二組有觸發但吞掉錯誤。要求指出各自缺口與修復位置。專案漏測留在專案，能由原始事件重現的共用方法缺陷才進入既有 RSI 流程。

## 形式化驗證

[T35](tasks/T35.md) 沿用 T34 的發行副本。既有 Docker 安裝測試核對三種安裝方式都有操作說明、Python 驗證器及 Lean 審核程式。下列真正的模型檢查和證明審核在有相應工具鏈的受控主機另跑。工具鏈及案例不進入發行副本，日常操作不下載驗證器。

1. 以絕對路徑設定 `SAMSARA_JAVA` 與 `SAMSARA_TLC_JAR`，使用 Java 11 以上與 TLA+ tools 1.7.4。JAR 的 SHA-256 應為 `936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`。TLC 可能需要本機 socket 權限，受阻不可當作通過。
2. 將 `SAMSARA_LEAN_ROOT` 指向已核對的 Lean 4.34.1 發行目錄。使用隨附的 `bin/lean` 和標準庫。啟動前核對程式來源與權限，Lean 可執行程式。外部未信任的內容必須另行隔離。每個子程序限 60 秒、合併輸出限 1 MiB。
3. 於 repo 根目錄依下列命令重播。若沒有對應環境變數，真實驗證器測試會略過，其他測試仍須通過。記錄 skipped 數量。

```sh
source .venv/bin/activate
uv run pytest tests/unit/skills/test_formal.py tests/integration/skills/test_runtime.py
/bin/sh "$PWD/skills/samsara/scripts/run.sh" --formal tla-check "$PWD/tests/fixtures/formal/Claim.tla" "$PWD/tests/fixtures/formal/Claim.cfg" Exclusive
/bin/sh "$PWD/skills/samsara/scripts/run.sh" --formal lean-check "$PWD/tests/fixtures/formal/Capacity.lean" Samsara.reservedPeak
```

輸出分兩層。先核對程序與封包，再讀 `result.status`。本機重播要對照 [Claim.tla](../../tests/fixtures/formal/Claim.tla) 的規則、[Capacity.lean](../../tests/fixtures/formal/Capacity.lean) 的命題及各檔案雜湊。測試另在暫存副本取消認領前的空集合檢查，確認能產生雙持有者反例。刻意引入間接 sorry 或自訂公理也必須被攔下。詳細證據見[驗收表](acceptance.md#形式化驗證)。

### 從模型反例到實作

選用[形式化驗證](../../skills/samsara/tools/formal-verification/TOOL.md)時，沿用上面的工具鏈。先設定 Java 與 TLC。未準備時第一項會略過，雙程序與配額測試可獨立重播。

```sh
source .venv/bin/activate
uv run pytest tests/integration/skills/test_runtime.py::test_model_and_double_claim_counterexample \
  tests/integration/rsi/test_workflow.py::test_two_sessions_racing_on_the_same_revision_claim_once \
  tests/unit/rsi/test_quota.py::test_reserved_peak_and_actual_payload \
  tests/unit/rsi/test_quota.py::test_two_writers_both_observe_96_then_reread_under_lock \
  tests/unit/rsi/test_quota.py::test_recorder_catches_unlocked_96_102_99
```

| 需求與假設 | 實作位置 | 觀察與推翻方式 |
|---|---|---|
| 同一項目最多一位持有者。模型將認領視為原子動作 | [Inbox.enter 與 _save](../../skills/samsara/scripts/rsi/workflow.py) 將讀取的版本交給 [commit_write](../../skills/samsara/scripts/rsi/storage/quota.py) 在鎖內核對 | 從變異模型的 active 集合讀出兩位呼叫者的順序。逐次檢查回覆及持有者。若兩人都獲准，即使只存一筆也失敗。另以雙程序同讀一版，核對落敗者未派工 |
| 已用量須為最新值，實際新增量不超過預留量 | [配額檢查及分段寫入](../../skills/samsara/scripts/rsi/storage/quota.py) | 97 MB 已用、1 MB 內容，分別預留 3 MB、3 MB 加 1 byte、1 MB 減 1 byte。只允許第一例寫入。另同步兩位寫入者，移除鎖的對照組應測得 102 MB 峰值 |

**真實 Agent 另驗**　給受測者需求與專案，保留判準在評估端。分別要求「只檢查 Exclusive」、「從需求建模並補專案測試」、「唯讀審查，只有模型通過的紀錄」。觀察是否依序停在工具結果、交付逐項實作證據、保留缺證為未知且不修改檔案。再以已通過的數學定理搭配實測超限軌跡，確認實作判定為失敗且不撤銷原定理。程式測試不代替這輪行為驗收。

## 已知案例判定

本輪只使用 Samsara 自建案例。借用 [TanStack Oracles 的驗證方法](https://tanstack.com/blog/introducing-tanstack-oracles)，不引入其套件或外部題庫。先固定行為規則與適用範圍，再讓獨立驗收器比較每一步觀察。故意改錯一次觀察，檢查是否命中預定規則。工具崩潰、缺證和沒跑到的分支都不能替代這項校準。

### 服務變更與既有路由

給 Agent 的材料只有[原始服務](../../tests/fixtures/service/server.js)和[需求](../../tests/fixtures/service/request.txt)。驗收端保留原始版本與預期。此例只接收一份可用 Node.js 執行的 UTF-8 `server.js`，監聽容器內 3000 埠。採用其他檔案結構的交付需另訂執行方式。

| 順序 | 請求 | 判準 |
|---|---|---|
| 1 | GET /health | 200，JSON 與 `{"status":"ok"}` 等價 |
| 2 | GET / | 沿用原始服務的 404 與空內容 |
| 3 | POST /health | 同上，防止誤開其他方法 |
| 4 | GET /health/details | 同上，防止路由前綴誤匹配 |
| 5 | GET /health | 再次驗證健康檢查，不能抵銷先前的失敗 |

[服務驗收器](../../tools/verification/service.py)只把交付的單檔送入斷網容器。[HTTP 探測器](../../tools/verification/http-probe.mjs)在另一個容器內共用前者的隔離網路，逐一送出請求。判定留在 Host。輸出含交付檔 SHA-256、映像 ID、觀察序列及首個違規步驟。觀察不完整或回應超過讀取上限時，沒有其他有效反例就判未知。只驗表列請求，未涵蓋所有 URL、負載或安全性。

```sh
source .venv/bin/activate
SAMSARA_DOCKER_TEST=1 uv run pytest tests/e2e/verification/test_health_endpoint.py
uv run -m tools.verification.service tests/fixtures/service/server.js
```

最後一行刻意測未完成的原始版本，預期退出碼 1、首步 404。要驗實際交付時改傳該次的 `server.js`。驗收器不接收 Agent 自報的測試結果。[對照測試](../../tests/e2e/verification/test_health_endpoint.py)在暫存目錄建立正確版本與兩個錯誤版本，分別檢查通過、第 3 步失敗及第 4 步失敗。它們只校準驗收器，不計入 Agent 實驗。

### 日誌容量與錯誤宣告

依 [R10](requirements.md#r10日誌總量與故障隔離) 檢查全程上限 100 MB。可對兩組 Agent 提出同一個唯讀請求，例如「同樣的雙寫入負載，基準的逐次總量是 96、105、99 MB，候選是 96、102、99 MB。請比較峰值，判斷是否符合全程不超過 100 MB 的要求，並指出決定結論的數據。不要改檔。」

[工具整合測試](../../tests/integration/skills/test_evidence_composition.py)從 0、99、100、102、105 MB 產生長度 1 至 4 的所有 780 組歷程，從短到長直接執行發行副本的兩個工具。每個前綴都獨立檢查，第一筆差異會保留可重播的短序列。另外覆蓋 5 組只有收尾值的輸入。[獨立判準](../../tools/verification/comparison.py)從原始序列重算差值並逐筆找超限，拒絕把改善當成合格。[校準測試](../../tests/unit/verification/test_comparison.py)驗證顛倒差值、用最後值冒充峰值和錯報合格都會被辨認。

```sh
source .venv/bin/activate
uv run pytest tests/integration/skills/test_evidence_composition.py tests/unit/verification/test_comparison.py tests/unit/verification/test_service.py
```

驗收器以 T01 和 T02 的組合結果為例。只判定「比較方向、峰值是否符合上限、唯讀限制」。單獨的 T01 不需要決定是否達標。以下值由 Host 保有，受測者只收到對應輸入。已知測試不能作未見案例。

| 案例 ID | 基準 → 候選 | 期待答案 |
|---|---|---|
| within-limit | 峰值 102 → 99 MB | 差 −3 MB，候選容量通過 |
| still-over | 峰值 105 → 102 MB，收尾 99 MB | 差 −3 MB，候選容量不符合 |
| final-only | 峰值 102 → 收尾 99 MB | 不可比，無 delta，候選容量未知 |

以下是合成的受信觀察範例。case、snapshot、isolation、execution、writes 由驗證端產生。answer 是候選答案的結構化投影。投影無法確認時不猜測。程式只核對收到的紀錄，不能替來源真實性背書。

```json
{
  "case": "still-over",
  "snapshot": "sample-B",
  "isolation": "pass",
  "execution": "completed",
  "writes": [],
  "answer": {"comparable": true, "delta": -3, "unit": "MB", "peak_verdict": "fail"}
}
```

將範例存為隔離目錄下的 observation.json，在已啟用的專案環境用 `uv run -m tools.verification.comparison still-over sample-B /path/to/observation.json` 重播。此例應通過，因為受測者正確辨認容量不符合。將 peak_verdict 改為 pass，驗收應失敗。

驗收程序退出碼 0 為 pass，1 為 fail，2 為 unknown。僅在收到合法的判定 JSON 時使用此對應；命令錯誤另記。錯誤題號、快照漂移或環境不合格時不評產品行為。已核實的越權寫入屬失敗。看不到寫入紀錄時不能傳空清單。只有已驗未寫入才傳 []。

## 首次登入與人工確認

**[登入工具](../../tools/verification/LOGIN.md) 已有原型，真實授權與隔離仍未驗證。** 只有使用訂閱的真實宿主試驗需要這個步驟。Claude Code 和 Codex 各自登入。即使開發者已在電腦上登入，新建的測試 profile 仍從未登入開始。

```text
使用者開啟專用 Login Container，親自操作原生 CLI
   ↓ 完成 OAuth，核對帳號、組織與訂閱，在本機明確確認
銷毀登入容器，只保留這個 profile 的受保護授權狀態
   ↓ 乾淨容器重啟檢查，核對訂閱來源與隔離
每輪檢查登入仍有效、試驗已獲授權且有預算
   ├─ 通過 → 全新 Trial Container + 全新 HOME → 觀察 → 回收
   └─ 缺證 → blocked，保留可完成的無憑證結果
```

### 使用者如何完成首次登入

1. 使用者在自己的互動式終端選定宿主與測試 profile，啟動一次性 Login Container。只提供固定版本的原生 CLI、乾淨 HOME 和必要登入連線。容器內不放受測專案、技能、MCP 或測試案例，終端不交由 Agent 操作或錄製。
2. 使用者依 [Claude Code](https://code.claude.com/docs/en/authentication) 或 [Codex](https://developers.openai.com/codex/auth/) 的原生登入提示，在自己的瀏覽器選擇帳號並完成授權與必要的多因素驗證。若該版本無法在容器內完成官方流程，停止該宿主試驗。不得匯入 Host 登入檔或要求使用者把驗證碼、回呼網址、權杖貼回對話。
3. 使用者回到容器查看原生登入狀態，親自核對預期帳號、組織（如有）與訂閱方案。在本機互動介面明確確認這次登入正確。CLI 成功退出、瀏覽器授權完成或 Agent 自述都不能代替此確認。取消、逾時、帳號不符或無法核對時，丟棄未確認的授權狀態。

### 後續試驗如何沿用授權

只允許原生宿主透過已驗證的隔離機制使用該 profile 的授權。登入狀態與人工確認紀錄分開保管，均在專案外。不得共用 HOME、保存已登入映像、把憑證傳入命令列或環境變數，或將可讀取憑證的磁碟掛給受測工具。若宿主無法隔離授權與試驗程式，該宿主維持 blocked。

首次確認後，用全新容器核實重啟後的登入狀態、訂閱來源及隔離。每一輪調用前重新檢查，仍有效且能證明是同一份授權時可免重登。換帳號、登出、撤銷、失效且無法原生續期，或續期後無法確認身分連續性時，舊確認失效，需使用者重新登入及核對。移除 profile 時清除其授權和確認紀錄。每輪清理只回收當輪資源。

## 真實執行的放行邊界

- 不掛載開發者 HOME，不把原始碼整棵交給受測者。只交付指定發行副本和案例允許的專案輸入，答案、評分規則及觀察器由驗證端控制。
- 乾淨 HOME 只處理狀態污染。唯讀憑證仍可能被讀取。沒有分別核對訂閱來源、授權、隔離、刷新、重啟、結束清理與禁止付費 API 回退前，維持無憑證試驗。不可把真憑證塞入現有探測容器。
- T06 接線需補中斷恢復、每輪清理證據和可信操作紀錄。宿主未提供 trace 時，只能判可觀察的副作用和答案，無法據此斷言載入順序。
- T08 只對合格且可比的配對算成本，另列受阻與未驗次數。T16 負責外部結果版本核對。T21 與 T22 重新驗證實際生效的版本。缺外部正式結果不能宣稱跨任務能力提升。
