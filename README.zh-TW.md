# Samsara V2

[English](README.md)

Samsara 是協助人與 Coding Agent 共同開發軟體的框架。

1. **實作前，確定方向。** 釐清要解決的問題、專案限制，以及如何判斷成功。
2. **實作後，驗證成果。** 對照驗收條件檢查實作，提供可重現的證據，說明仍有哪些未知。
3. **持續改善，讓下次協作做得更好。** 從更正與漏判中補強專案測試，改善 Agent 在不同任務中共用的工作方法。

Coding Agent 運用專案的語言、框架與工具完成實作。Samsara 透過 Principles 提供判準、Playbooks 組合工作、Skills 提供可重用的工具。

**開發預覽**　[Samsara](skills/samsara/SKILL.md) 是唯一公開入口。原生 Plugin 與獨立安裝的 Skill 都包含比較、證據核對與形式化驗證的工具說明和腳本。技能以英文撰寫，回覆沿用使用者語言。原生宿主訂閱試驗仍待驗證，詳見[實作審查](changes/2026-12-25_samsara-v2/implementation-review.md)。

## 透過 `npx skills` 安裝

準備 Node.js 22.20 以上版本與 `npx`，選擇一種安裝範圍即可。[skills CLI](https://github.com/vercel-labs/skills#quick-start) 可以直接從 GitHub 取得 Samsara。

**只在目前專案使用。** 進入要使用 Samsara 的專案根目錄。以下以 Codex 為例，安裝後確認清單中出現 `samsara`。

```sh
npx skills add roymondliao/samsara --skill samsara --agent codex
npx skills list
```

**目前使用者的所有專案。** 加上 `-g` 即可全域安裝。以下以 Claude Code 為例。

```sh
npx skills add roymondliao/samsara --skill samsara --agent claude-code -g
npx skills list -g
```

兩種範圍都可以指定 `--agent codex` 或 `--agent claude-code`。省略 `--agent` 可互動選擇。

**測試本機分支。** 上述 GitHub 指令會安裝預設分支的版本。若要試用尚未合併的變更，請在目標專案執行下列指令，將路徑換成本機 Samsara 儲存庫內的技能目錄。

```sh
npx skills add /path/to/samsara/skills/samsara --skill samsara --agent codex
```

## 開始對話

安裝後開啟新 Session，選擇 `samsara`。想[了解用法](skills/samsara/references/getting-started.md)或直接交辦任務，都用同一個入口。

| 試著這樣開始 | 預期回應 |
|---|---|
| 只呼叫 `samsara` | 用一個問題提供幾個方向，也可以直接說自己的想法。 |
| 「怎麼請 Samsara 驗證修復結果？」 | 簡短說明，提供一句可以直接用的提示詞，等你提出要求才執行驗證。 |
| 「請規劃預約 API，先不要改檔。」 | 直接進入規劃，保留檔案原狀。 |

## 設計與驗收

- [驗收結果與已知缺口](changes/2026-12-25_samsara-v2/acceptance.md)
- [產品需求與驗收條件](changes/2026-12-25_samsara-v2/requirements.md)
- [系統設計與實作順序](changes/2026-12-25_samsara-v2/system-design.md)
- [設計基線](docs/v2/07-design-baseline.md)與[討論頁](docs/v2/html/README.md)

## 從需求到交付

可以先說「我們要做會議室預約 API，請規劃第一個合作夥伴能試用的行為，先不要改檔」。Samsara 會[按可驗收的行為拆分工作](skills/samsara/playbooks/delivery-planning.md)，說明呼叫者應看到什麼，以及同時搶訂時必須維持的條件。新專案可以要求[最小起始結構](skills/samsara/playbooks/project-kickoff.md)，既有系統則可追查[受影響的模組與寫入路徑](skills/samsara/playbooks/architecture-design.md)。

也可以問「預約已寫入，但回覆逾時。需要另外建一個佇列嗎？」Samsara 會[確認現有設計能提供哪些保證](skills/samsara/principles/right-sized-engineering.md)，再[追查重送的效果](skills/samsara/principles/idempotency.md)。驗證時要核對重送後實際建立幾筆預約，也要確認另一筆合法請求仍能成功。

接手時可以問「建立預約的 PR 已合併。能開始做取消嗎？還缺哪些驗證？」[交接指引](skills/samsara/references/project-tracking.md)會分開核對識別碼契約與並發安全的證據。只問進度不會改動看板。

## 處理 Pull Request

沿用 `samsara` 入口。若有多個可能的目標，請指明 repo 和 PR 編號。

| 使用者的說法 | Agent 做到哪裡 |
|---|---|
| 「幫我寫 PR 說明，先不要發。」 | 依照專案範本撰寫，沒有適用範本才用[內建範本](skills/samsara/references/pull-request-template.md)。只回傳文字。 |
| 「用 gh 向 main 發 PR。」 | [檢查待發佈內容並建立 PR](skills/samsara/playbooks/opening-a-pr.md)，回查連結與提交版本。 |
| 「查一次 PR #42 的狀態。」 | [回報目前狀態](skills/samsara/playbooks/babysit.md)，查完就停。 |
| 「追蹤 PR #42 到 CI 結束，只回報。」 | 在宿主能力內追蹤，不改程式、不回覆留言。 |
| 「哪些 review comments 有道理？」 | [逐項查證](skills/samsara/references/review-triage.md)，在對話中提供證據。 |
| 「PR #42 可以合併了嗎？」 | [判斷是否符合合併條件](skills/samsara/playbooks/shipping.md)，實際合併需要明確指示。 |

遇到[相依的 PR](skills/samsara/references/dependency-planning.md#land-dependent-pull-requests)，前一筆仍在佇列中，後一筆就得等。合併後先確認後續 PR 實際指向的分支和剩餘變更，再判斷先前的驗證是否適用。

## 確認彼此的理解

從同一個 `samsara` 入口提出[知識傳遞](skills/samsara/playbooks/knowledge-transfer.md)需求。以下三種問法可單獨使用或組合。

- 「我們把兩個步驟都叫做『訂好了』。請依 API 和 Glossary [釐清術語](skills/samsara/references/reframe.md)。」
- 「請[用自己的話重述目標](skills/samsara/references/in-your-own-words.md)。如果申請已受理，最後卻沒訂到房間呢？」
- 「我跟不上這個計畫了。請從寄出確認信[往回畫出必要條件](skills/samsara/references/visual-explanation.md#draw-a-backward-plan)，標出替代方案和還缺的證據。」

單一事實用一句話回答，流程和相依關係可以直接在對話中畫圖。當讀者需要切換條件比較結果，且任務允許建立檔案時，Samsara 優先採用[離線互動 HTML](skills/samsara/references/interactive-html.md)。只說「畫給我看」時會留在對話中。

可以說「做一份獨立 HTML，讓我切換 CI、審查和 rebase，看看什麼時候能合併 PR。」下載[本 repo 的互動範例](changes/2026-12-31_visual-explanation/pr-readiness.html)，直接用瀏覽器開啟即可模擬。

## 安全與隱私

可以先說「只有本人能下載匯出檔。請追查網頁與背景工作兩條路徑，只做規劃」。[威脅建模](skills/samsara/playbooks/threat-modeling.md)會追到資料實際交給誰。授權實作後，Agent 依照專案的機制落實保護，核對合法操作、拒絕結果及後續副作用。

公開前可以說「只審查準備推送的提交與發行檔案有沒有機密或私人資料。保留已核准的作者資訊，只報位置，不貼原值」。[安全與隱私審查](skills/samsara/playbooks/security-review.md)會分開列出已觀察的問題和未檢查範圍。[Agent 操作指引](skills/samsara/references/agent-security.md)無法替代宿主隔離或實際存取控制。

## 工具執行環境

規劃與討論無須先安裝 Python。在 macOS 與 Linux 上，比較與證據核對使用本機 CPython 3.12–3.14，其餘資料操作與形式化驗證入口使用 3.14。無須第三方 Python 套件。缺少 Python 時可以說「請幫我準備環境，然後繼續比較」。啟動檔只做離線查找，Agent 取得授權後才會協助下載。儲存與背景工作另需可信宿主整合。詳見[使用條件](skills/samsara/references/runtime.md)。

## 多 Agent 協作

可以說「請兩位 Worker 各自提出取消預約的做法，比較失敗情境，再整合兩案的優點」。Samsara 提供[協作指引](skills/samsara/playbooks/delegate.md)，由各家 Harness 管理 Agent 與權限。一般委派無須設定 Python，主對話負責核對整合結果。

## Samsara 記憶

可信宿主首次執行獲授權的更新時，才會建立 [Samsara 記憶](skills/samsara/principles/memory.md)目錄 `~/.samsara/memory/`。使用同一 HOME 的 Samsara 共用這個儲存區，專案記憶按專案識別碼分隔。各家 Harness 的原生記憶獨立運作。只安裝 Skill 不會建立記憶檔案。

## 改善 Samsara

在統一入口說「列出本專案待處理的 RSI 項目」。預設 `suggest` 只提示。選 `manual` 可停用主動檢查。選 `delegate` 並授權後，宿主支援時可在首次符合條件的任務背景派一位唯讀 worker 提案。每項同時只能由一個 session 處理。詳見[使用條件與中斷復原](skills/samsara/references/rsi.md)。

也可以問「兩次審查都漏看同一種副作用，需要再加一條規則嗎？」Samsara 會先[查明原因](skills/samsara/references/improvement-strategies.md)，也可能建議保留現況或退役指引。只憑提示詞變短，無法證明原有保護仍然有效。

## 驗證策略

可以問「PR 已經 rebase，哪些結果還能沿用？由誰驗證？」Samsara 會[逐項核對舊證據與目前版本](skills/samsara/references/evidence-validity.md)。例如付款重送兩次都收到成功回應，仍可能重複扣款。透過[獨立驗證](skills/samsara/references/independent-verification.md)核對實際入帳紀錄，才能分辨這兩種結果。

可以先說「使用者能把商品數量從一件改成兩件。還有哪些情境沒想到？先規劃就好」。Samsara 會[拓展情境](skills/samsara/references/scenario-expansion.md)，查核專案已有的決策，列出不同選擇對使用者的影響。確認後再據此規劃測試，必要時結合形式化驗證。

可以請 Samsara「確認新增 GET /health 後，既有路由行為維持不變」。[驗證手冊](skills/samsara/playbooks/verification.md)從可能出錯的地方選擇檢查方式，交付證據與缺口。幾個 HTTP 請求就能發現路由匹配過寬。其他需求可組合併發測試、故障注入、量測等方法。

需要形式化驗證時，可以請 Samsara「用 TLC 檢查 Claim.tla 的 Exclusive」或「驗證 Capacity.lean 的 Samsara.reservedPeak」。[操作說明](skills/samsara/tools/formal-verification/TOOL.md)列出所需的 TLA+ tools 1.7.4 與 Java，或 Lean 4.34.1。僅在核准的環境執行可信檔案。模型與定理的結論只涵蓋指定範圍，實作仍須另外測試。

## 開發與驗證

使用 `.python-version` 指定的 Python 和 uv。瀏覽器測試需要 Chromium。

```sh
uv sync --locked
source .venv/bin/activate
uv run pre-commit install
uv run playwright install chromium
uv run pytest
uv run pre-commit run --all-files
```

每次 clone 後安裝一次 Git hook，Gitleaks 就會在本機提交前掃描暫存區的變更。CI 會略過 Gitleaks。需要另查本機歷史時，可執行 `uv run pre-commit run --hook-stage manual gitleaks-history --all-files`。

離線判定與選用的 Docker 試驗見 [Samsara 驗證環境](changes/2026-12-25_samsara-v2/evaluation-environment.md)。

## 版本管理

`.claude-plugin/marketplace.json` 是唯一版本來源。啟用虛擬環境後可預覽差異並核對版本。準備正式變更版本時才移除 `--check` 寫入。

```sh
uv run -m tools.release.commands sync-version --check
uv run -m tools.release.commands check-version
```
