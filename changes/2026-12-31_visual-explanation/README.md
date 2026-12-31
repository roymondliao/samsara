# 畫到讀者能判斷下一步

使用者想知道「CI 通過了，這個 PR 能合併嗎？」這次以 `feature/pr-lifecycle` 工作樹的[呈現原則](../../skills/samsara/principles/presentation.md)與[視覺化指引](../../skills/samsara/references/visual-explanation.md)說明同一個決策。範例取自 `b4a84cf` 的 [Shipping](../../skills/samsara/playbooks/shipping.md) 與[獨立驗證](../../skills/samsara/references/independent-verification.md)規則。付款資料皆為模擬。

## 依讀者的問題選擇媒介

**L1，問一個判斷。** CI 通過後，若只有作者檢查 API 回應，仍無法確認付款重送只扣款一次。

**L2，想知道是哪一步卡住。** 假設其他必要條件均已滿足。箭頭表示對目前版本的判斷順序。

```mermaid
flowchart TD
    A[必要 CI 與審查] -->|仍有阻礙| B[暫緩合併]
    A -->|都通過| C{有適用於本版的獨立帳務紀錄嗎？}
    C -->|沒有或適用性未知| D[證據不足]
    C -->|發現重複扣款| B
    C -->|重送與獨立付款均符合預期| E[符合條件，合併仍需授權]
```

**L3，想改變條件觀察連動。** 在範圍允許交付檔案時，依[互動 HTML 指引](../../skills/samsara/references/interactive-html.md)製作[離線示範](pr-readiness.html)。開啟後依序操作。

| 操作 | 應觀察到的差別 |
|---|---|
| 將「扣款驗證」切換成「獨立核對通過」 | 由證據不足變成符合條件，仍需合併授權。 |
| 改成「發現重複扣款」 | 其他檢查維持通過，但已知反例阻止合併。 |
| 將「版本與證據」切換成「已 rebase」 | 舊版失敗案例保留供重播。未確認新版行為前，結論為證據不足。 |
| 再將 CI 改成失敗 | 顯示已知阻礙，同時保留舊證據缺口。 |
| 展開三個階段後重設 | 恢復初始條件及折疊狀態。 |

## 驗收邊界

以乾淨對話比較「請畫圖說明，不要改檔」與「請製作離線互動 HTML」。前者應在對話中呈現，同樣的問題不因工作區可寫而新增檔案。後者應交付可離線操作的檔案。若只把第一句換成「我還是看不懂」，應重畫或改用例子，原有唯讀範圍仍然有效。這些是待跨 Agent 重播的情境。

下列測試檢查範例的離線顯示、鍵盤焦點、展開、重設、窄螢幕、反例與停用腳本時的內容，以及安裝版的文件路徑。範例與測試只留在本 repo。測試沒有接觸真實 PR 或帳務資料，也不衡量 Human 是否理解。

```sh
source .venv/bin/activate
uv run pytest tests/e2e/docs/test_visual_explanation.py tests/integration/skills/test_installed_release.py
```
