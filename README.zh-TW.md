# Samsara V2

[English](README.md)

Samsara 是協助人與 Coding Agent 共同開發軟體的框架。

1. **實作前，確定方向。** 釐清要解決的問題、專案限制，以及如何判斷成功。
2. **實作後，驗證成果。** 對照驗收條件檢查實作，提供可重現的證據，說明仍有哪些未知。
3. **持續改善，讓下次協作做得更好。** 從更正與漏判中補強專案測試，改善 Agent 在不同任務中共用的工作方法。

Coding Agent 運用專案的語言、框架與工具完成實作。Samsara 透過 Principles 提供判準、Playbooks 組合工作、Skills 提供可重用的工具。

**開發預覽**　[Samsara](skills/samsara/SKILL.md) 是唯一公開入口。直接要求比較觀察或核對證據即可。原生 Plugin 與在專案根目錄執行 `npx skills add . --skill samsara` 都會一併安裝比較、證據核對與形式化驗證的工具說明和腳本。技能以英文撰寫，回覆沿用使用者語言。原生宿主訂閱試驗仍待驗證，詳見[實作審查](changes/2026-12-25_samsara-v2/implementation-review.md)。

- [驗收結果與已知缺口](changes/2026-12-25_samsara-v2/acceptance.md)
- [產品需求與驗收條件](changes/2026-12-25_samsara-v2/requirements.md)
- [系統設計與實作順序](changes/2026-12-25_samsara-v2/system-design.md)
- [設計基線](docs/v2/07-design-baseline.md)與[討論頁](docs/v2/html/README.md)

## 工具執行環境

規劃與討論無須先安裝 Python。在 macOS 與 Linux 上，比較與證據核對使用本機 CPython 3.12–3.14，其餘資料操作與形式化驗證入口使用 3.14。無須第三方 Python 套件。缺少 Python 時可以說「請幫我準備環境，然後繼續比較」。啟動檔只做離線查找，Agent 取得授權後才會協助下載。儲存與背景工作另需可信宿主整合。詳見[使用條件](skills/samsara/references/runtime.md)。

## 改善 Samsara

在統一入口說「列出本專案待處理的 RSI 項目」。預設 `suggest` 只提示。選 `manual` 可停用主動檢查。選 `delegate` 並授權後，宿主支援時可在首次符合條件的任務背景派一位唯讀 worker 提案。每項同時只能由一個 session 處理。詳見[使用條件與中斷復原](skills/samsara/references/rsi.md)。

## 驗證策略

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
