# Samsara 安裝後如何執行工具

2026-12-28 · 內部執行入口已實作，真實模型行為待驗 · 基準 `1568045` · [派工順序](tasks.md#工具執行環境) · [低階設計](low-level-design.md#t30)

**保留 Python 標準函式庫，隨 Skill 提供一個內部執行入口。** 使用者只安裝 `samsara`，用自然語言提出任務。Agent 依工具說明傳入資料，毋須替每次操作臨時寫 Python。安裝、一般問答、理解專案與規劃均不建立執行環境。

## 使用者會看到什麼

| 情境 | Samsara 的回應 |
|---|---|
| 「說明這段設計」 | 讀取適用原則和手冊，零次 Runtime 探測 |
| 「比較 A、B 的峰值」且有相容 Python | 依原始序列重算，再回答「102 → 99 MB，下降 3 MB」。到此停止 |
| 「所以符合上限嗎？」但只有最後一筆 99 MB | 另走證據核對，回覆「未知，缺少全程峰值」 |
| 必要的 Python 不可用 | 指出哪一項未執行及恢復方法。已能完成的工作照常交付 |
| 例行 RSI 檢查缺少執行條件 | 略過本次維護，不打斷主任務、不下載、不派工。明示要求維護時說明缺口 |

使用者不必安裝 Samsara CLI、開發環境或 Docker。有可用 Python 時也不需要 uv。首次缺少必要環境才說明如何補足。拒絕後不反覆詢問。

## 由 Agent 協助準備環境

使用者可以說「幫我準備 Samsara 需要的環境，然後繼續剛才的比較」。主對話依本節處理，啟動檔只探測與執行。整個過程沿用同一入口。

1. **確認缺口。** 先重查實際安裝副本、執行權限與本機版本。若已有合格環境，直接使用。缺少 Shell、工具檔案或授權時，補裝 Python 無法解決問題。
2. **說明影響。** 明示任務受阻且缺少相容 Python 時，說明需要的版本、下載來源、寫入範圍及用途。例如「比較工具需要 Python 3.14。我可以用現有 uv 下載到你的使用者目錄，不改專案或 PATH。要我準備好後繼續比較嗎？」已有涵蓋本次操作的明確授權就沿用。
3. **代為準備。** 取得同意且宿主允許後，由主 Agent 執行[已核對的準備方式](#執行環境如何選)。無 uv 時先查使用者既有的安裝方式。若需新增套件管理器、提高權限或更動系統設定，先說明新增影響，不能沿用較窄的授權。使用者可選擇自行處理或略過。
4. **驗證並接續。** 從同一安裝副本重新探測。確認版本符合、原始輸入與授權仍有效、先前的操作尚未開始後，執行原本的唯讀請求一次。以實際工具結果交付。安裝指令成功不能單獨證明工具可用。若使用者只要求準備環境，就只回報探測結果。
5. **失敗時保留進度。** 明列已變更的項目、尚缺條件與可繼續的工作。不同意或準備失敗時不重複下載。寫入、派工、認領及未知效果一律回原流程核對，準備環境的授權不包含這些動作。

## 入口與責任

```mermaid
flowchart TD
    U[使用者] --> S[samsara / SKILL.md]
    S --> P{這一步需要程式證據嗎}
    P -->|否| M[依原則和手冊交付]
    P -->|是| T[只讀選定操作的契約]
    T --> A{有執行及資料權限嗎}
    A -->|否| G[列出缺口，繼續其他工作]
    A -->|純資料且已授權| L[scripts/run.sh 離線尋找相容 Python]
    L -->|不可用| G
    L -->|找到| R[runtime.py 驗證輸入與操作]
    R -->|純運算| F[現有 Python 函式]
    A -->|涉及宿主權限或副作用| H{可信宿主能提供必要證據嗎}
    H -->|否| G
    H -->|是| C[由可信呼叫端執行既有授權、版本、鎖與回執檢查]
    F --> E[結構化結果與限制]
    C --> E
    E --> S2[主對話核實後交付]
```

```text
skills/samsara/
├── SKILL.md                         唯一公開入口，只保留觸發條件與參照
├── references/runtime.md            共用執行與錯誤處理，按需讀取
├── scripts/
│   ├── run.sh                       POSIX 啟動檔，負責尋找直譯器
│   ├── runtime.py                   固定操作表、輸入驗證及回傳
│   ├── observations.py              比較與判定共用的序列核對
│   └── dispatch/ evaluation/ judge/ memory/ rsi/  既有領域模組
└── tools/
    ├── formal-verification/         TOOL.md 與 TLC、Lean 執行及審核腳本
    ├── compare-observations/        TOOL.md、input.schema.json 與 scripts/compare.py
    └── check-evidence/              TOOL.md、input.schema.json 與 scripts/check.py
```

以上檔案隨同一份安裝交付，不另註冊 Skill、全域命令、hook 或服務。Markdown 負責選擇動作，啟動檔不負責選 Playbook。只有確實需要的領域模組才載入。缺少 RSI 檔案或鎖能力不應阻止已安裝的比較工具。完整發行的打包檢查仍須拒絕缺件。

## 執行環境如何選

1. **由宿主定位。** 取得目前生效的 `SKILL.md` 所在目錄，解析整個安裝根的合法連結。拒絕內部檔案逸出該根。無法確認實際副本，就不從 cwd、另一個專案、舊版快取或網路補檔。
2. **只查本機。** 從宿主信任的可執行檔位置尋找 CPython，排除相對路徑、專案內直譯器、已啟用的專案 venv 與會自動下載的轉接程式。若已有可信 uv，可離線尋找它管理的版本。檢查實際版本及必要能力，不能只看檔名。每次啟動只選一個合格環境，業務操作開始後禁止換環境重跑。
3. **依操作決定相容性。** 比較與核對接受 CPython 3.12、3.13、3.14。其餘操作接受 3.14。版本重播結果見[驗收紀錄](acceptance.md#安裝後的工具調用)。這兩個工具只使用 Python 標準庫與同一安裝副本內的程式。其他模組仍含 3.14 語法，不能據此降低整個 repo 的版本要求。首版以 macOS、Linux 的 POSIX shell 為目標。原生 Windows 暫不宣稱支援 launcher 或 `fcntl` 寫入。
4. **隔離執行。** 啟動檔以選定直譯器的絕對路徑及 [CPython 選項](https://docs.python.org/3.14/using/cmdline.html) `-I -S -B` 執行固定的 `runtime.py`。不載入使用者 site、專案套件或 `PYTHONPATH`，不產生 bytecode。這些旗標不提供作業系統沙箱。讀寫權仍由宿主限制。版本探測的 stdin 指向空裝置，啟動檔把完整請求交給選定的 runner。
5. **安裝另行授權。** 查無相容版本就返回缺口。使用者授權下載時，可由可信 uv 以 [`uv python install --no-config --no-bin 3.14`](https://docs.astral.sh/uv/reference/cli/#uv-python-install) 補足，再重查。限制於使用者管理的 Runtime 儲存區，不改 PATH、專案、Plugin 快取或 shell 設定。無 uv 時沿用使用者既有的 Python 安裝方式。離線、無網路授權或背景維護都不啟動安裝。涉及寫入的原操作須另行核對後才能繼續。

**本機探測紀錄。** 在已啟用開發 venv 的 macOS 上，uv 0.12.0 啟用 `--managed-python --no-project` 但未加 `--system` 仍選到 repo 的 `.venv`。以下[查詢](https://docs.astral.sh/uv/reference/cli/#uv-python-find)改為選到 uv 管理的 3.14，查未安裝的 3.11 則退出 2。這只驗證查找方式。尚未驗證自動調用或安裝，實作以 `--no-cache` 在暫存區查詢，不讀取使用者專案配置。

```sh
uv python find --system --managed-python --no-project --no-config --no-cache --no-python-downloads --offline 3.14
```

repo 開發與測試繼續遵守 [AGENTS.md](../../AGENTS.md) 的 venv、uv 及 pytest 約定。不得要求外部使用者在自己的專案執行 `uv sync`。

## 一次調用的契約

[啟動檔](../../skills/samsara/scripts/run.sh)與[執行器](../../skills/samsara/scripts/runtime.py)共用下列介面。由宿主將安裝根綁定至 `SKILL_ROOT`，或直接傳入等價的絕對路徑。無法解析時停止。這不是假設每個宿主都內建該變數。

```sh
/bin/sh "$SKILL_ROOT/scripts/run.sh" compare-observations
```

只檢查是否準備好時使用 `/bin/sh "$SKILL_ROOT/scripts/run.sh" --probe compare-observations`。成功會返回 `probe: true` 與實際版本，沒有業務結果。可用位置限宿主 PATH 中的 `/opt/homebrew/bin`、`/usr/local/bin`、`/usr/bin`、`/bin`。uv 也可來自 `~/.local/bin`。自訂安裝路徑可能無法被偵測。未找到版本時先核對位置，避免重複安裝。

執行資料操作的命令只有固定操作名。宿主用 stdin 傳入一份 UTF-8 JSON，資料不得拼入命令、模板、程式碼或 argv。缺安全輸入通道時回報缺口。範例以既有 [比較函式](../../skills/samsara/tools/compare-observations/scripts/compare.py) 為準。

```json
{
  "v": 1,
  "input": {
    "baseline": {"source":"#/traces/A","snapshot":"A","metric":"peak","unit":"MB","conditions":{"method":"all-transitions","statistic":"max"},"value":102},
    "candidate": {"source":"#/traces/B","snapshot":"B","metric":"peak","unit":"MB","conditions":{"method":"all-transitions","statistic":"max"},"value":99},
    "traces": {"A":[96,102,99],"B":[96,99,99]}
  }
}
```

預期 stdout 只有一份 JSON。Agent 核對版本、操作名與結構，保留來源。未獨立確認原始資料的歸屬與完整性時，結論僅適用於提供的序列。

```json
{"v":1,"op":"compare-observations","status":"ok","result":{"comparable":true,"delta":-3,"unit":"MB","sources":["#/traces/A","#/traces/B"]}}
```

| 退出碼 | 回應 | 呼叫方的處理 |
|---|---|---|
| 0 | `ok` 與原函式結果 | 操作成功執行。仍須分辨不可比、fail、unknown、deny 或 busy |
| 2 | `invalid` 與原因代碼 | 輸入、操作或協定錯誤，修正後才能再試 |
| 3 | `blocked` 與缺少的能力 | 停止依賴該能力的步驟，不自動擴權 |
| 127 | `blocked`，原因為 `runtime_missing` | 啟動檔已運行但找不到相容 Python，用固定 JSON 回覆 |
| 1、其他異常或無有效回應 | 執行故障或效果未知 | 禁止推定通過。可能有副作用時，先查實際結果與回執 |

stdout 與退出碼矛盾、輸出遭截斷或 Shell 本身拒絕執行時，不能當成工具的正常回應。診斷只寫經去敏的 stderr，不輸出原始請求。請求大小要有上限，首版試用 1 MiB，超限拒絕，不能截取部分序列計算峰值。拒絕重複鍵、非有限數字、未知欄位與不合型別的資料。對已知資料結構內的缺證情形保留工具原有的不可比或未知語意。

回覆範例為 `{"v":1,"op":"compare-observations","status":"blocked","reason":"runtime_missing"}`。執行器只接受已知操作，未知操作名稱不回顯。可用穩定代碼記錄缺口，不回傳敏感路徑。主對話以宿主執行紀錄連結請求、實際載入版本和結果。缺少執行紀錄時不宣稱已用程式驗證。

## 比較與判定的輸入契約

[T38](tasks/T38.md) 提供 [compare-observations](../../skills/samsara/tools/compare-observations/input.schema.json) 和 [check-evidence](../../skills/samsara/tools/check-evidence/input.schema.json) 各自的 Draft 2020-12 Schema。由命令決定操作，stdin 送入完整的 `v` 與 `input` 封包。Agent 從選定工具的 TOOL.md 查閱同一副本的契約。只有開發測試使用 `jsonschema` 套件。執行器仍以標準庫檢查原始輸入，例如版本須寫整數 `1`，即使 Schema 接受 `1.0` 也會拒絕。
[T37](tasks/T37.md) 讓指標由專案命名。保留 v1 封包，收緊序列判定條件。舊資料如未保存量測方法與統計方式，回到原始記錄補證，不能靠指標名稱推測。對外無新增命令。

- [runtime.py](../../skills/samsara/scripts/runtime.py) 以 Python 規則檢查 JSON 結構。拒絕重複鍵、非有限數、錯誤版本、未知操作欄位和不符的型別。專案條件可自訂，但提供 `method` 或 `statistic` 時須為字串。
- [序列核對](../../skills/samsara/scripts/observations.py) 要求量測方法、統計方式與可重算的數值序列。統計方式可選 max、min、last。比較時不得把方法或統計方式列為受控差異來跳過核對。
- `check-evidence` 的數值上限要求事先固定量測方法。使用序列時須在需求和觀察傳入相符的條件，包含統計方式。來源使用 `#/traces/<id>`。非序列的型別相等判定可使用其他可回查的來源。
- 型別錯誤回傳 invalid，合法但缺證的資料回傳不可比或 unknown。資料合法不代表觀察完整。收集器是否真的走過必要情境、能否拒絕已知錯誤，由調用端另行核對。

## 形式化驗證的執行邊界

[T35](tasks/T35.md) 另以 `scripts/run.sh --formal` 接受明確的檔案路徑與目標。這條路徑會啟動外部驗證器，須先核對來源、工具鏈與執行權限。只有這條路徑會載入形式化驗證程式。七個純資料操作不接受外部程式或工具鏈路徑。詳見[使用契約](../../skills/samsara/tools/formal-verification/TOOL.md)。

## 哪些操作可以執行

| 既有模組 | 交付邊界 |
|---|---|
| `compare.py`、`check.py` | 首批提供 `compare-observations` 與 `check-evidence`。後者輸入為 requirements、criteria、evidence、snapshot 及可選 traces，回傳逐項 verdicts、overall、gaps |
| `dispatch/preflight.py` | `dispatch-preflight`、`dispatch-record-reply` 僅核對既有資料，RSI 背景提案保留相關檢查。一般協作直接使用宿主原生能力，無須調用這兩項操作 |
| `judge/validate.py`、`evaluation/exchange.py` | `judge-validate` 只驗回答格式，`evaluation-prepare`、`evaluation-match` 只準備及比對資料。獨立 Judge 與對外傳送另需宿主能力 |
| `memory/store.py` | 可信宿主以 `memory_root()` 取得 `~/.samsara/memory/`，依作用域、授權與版本操作。HOME 內只允許這個根，試驗另外隔離 |
| `rsi/workflow.py` | 主對話持有待辦、認領、交接與復原。僅允許已確認的共用儲存根。操作須經下述宿主核對 |
| `rsi/storage/quota.py`、`rsi/retention/policy.py` | 內部交易與清理規則。不得提供任意目標寫入、刪除或強制解鎖命令 |
| `rsi/candidates/propose.py`、`rsi/decisions/apply.py` | 保留隔離提案、評估及復原。需要真實檢查回呼的操作不可由 JSON 代替，正式採用與發布沿用獨立授權 |

**宿主核對。** T30–T34 不新增 Claude Code 或 Codex 的特權轉接器。一般 Shell 介面只開放表列的純資料操作。需要原始證據、授權、獨立回查或回執的步驟，由可信呼叫端在同一程序提供現有 Python API 所需的函式與受限根目錄。只有 Markdown 與 Shell 的安裝仍可產生唯讀改善提案，無法單靠這個啟動檔完成受控寫入。不得讓 Agent 送入 `authorized: true`、自填 owner、回傳成功的程式片段或任意模組路徑來取得權限。

以 RSI 為例，可信呼叫端重查來源後執行 `Inbox.enter`。只有新的 `dispatch_ready` 可以交宿主派一次，接著用 `acknowledge` 保存回執。回覆遺失時維持原認領，跨 Session 或未綁回執時以原操作 ID 呼叫宿主的 `reconcile`，再交 `finish` 核對。缺少可信呼叫端時，保留文字提案，不建立認領、不模擬已派工、不宣告已寫入。完整規則見 [RSI Workflow](rsi-workflow.md)。

## 取捨與驗收

借用 pstack 的 [statechart 啟動檔](https://github.com/cursor/plugins/blob/3f7f415a493a0d5d42c8a178469f0146e8e7f6a1/pstack/skills/statechart/scripts/statechart)分離命令與 Runtime 的做法。現有 11 個模組都只用標準函式庫，無須照搬 [watch-pr 的依賴安裝](https://github.com/cursor/plugins/blob/3f7f415a493a0d5d42c8a178469f0146e8e7f6a1/pstack/skills/poteto-mode/scripts/bootstrap.ts)。重寫為 Node 或發布多平台執行檔會增加第二套行為驗證或發行維護成本。待使用者環境實測顯示 Python 可用率過低，再依同一套契約評估替代方案。

驗收分三層。第一層重播既有函式，第二層從唯讀的已安裝副本經命令重播，第三層在 Claude Code 和 Codex 以自然語言要求同一項操作。每層分列通過、失敗與未驗。只有第三層能驗證 Agent 自行選取、執行並正確引用結果。測試矩陣見 [T34](low-level-design.md#t34)。
