# 工程取捨與 RSI｜哪一層需要改，哪一層可以省？

2026-12-30 · 基準 `5c42da5` · E1–E4 已在工作樹實作。安裝與程式檢查、獨立模型尚待驗證的部分見[驗收紀錄](acceptance.md)。

[產品需求](requirements.md) · [系統設計](system-design.md) · [低階設計](low-level-design.md) · [實作任務](tasks.md) · [驗收與重播](acceptance.md)

## 先用 Samsara 自己的問題走一次

> Session A 派出 RSI Worker 後逾時。Session B 也看見同一個改善項目，可以再派一次嗎？

**先不要重派。** 逾時只能證明 A 沒有收到確認。第一份工作可能仍在執行。三個看似合理的設計，只有一個同時符合目前需求與成本。

| 方案 | 如果第一份工作還在執行 | 工程決定 |
|---|---|---|
| 逾時就釋放鎖 | B 可能重複派出同一項工作 | 破壞單一擁有者，排除 |
| 沿用現有 Claim、操作識別與宿主查證 | B 看見忙碌狀態，先處理其他事。原工作確認停止後才依結果處理 | 目前採用。需保留查證與復原能力 |
| 另建監控服務與第二份工作狀態表 | 若沒有可靠宿主訊號，第二份表仍然不知道工作是否停止 | 未證明額外收益，且新增同步、清理與復原責任，暫不採用 |

這就是本案採用的 **Right-Sized Engineering**。必要的保護留下，沒有解決額外問題的機制先不建。如果日後要求跨主機協調，現有同一儲存根目錄的假設不再成立，再重新評估。

## 一個逾時如何改變三個決定

```mermaid
sequenceDiagram
    participant A as Session A
    participant I as RSI Inbox
    participant H as 宿主
    participant B as Session B
    A->>I: 認領原始事件
    A->>H: 送出操作 X
    Note over A,H: 等待逾時，X 的結果未知
    B->>I: 嘗試取得同一事件
    I-->>B: busy，保留原 Claim
    B->>H: 有復原授權時查證 X
    alt 無法確認已停止
        H-->>B: 仍在執行或缺少證據
        Note over B,I: 保留 Claim，不重派
    else 已確認取消且結果一致
        H-->>B: X 已停止，附可查證的回覆
        B->>I: 完成復原，項目回到 pending
        Note over B,I: 下一次認領才可建立新操作
    end
```

1. [工程取捨](../../skills/samsara/principles/right-sized-engineering.md)先核對現有機制，不為逾時增加另一套狀態管理。
2. [冪等與復原](../../skills/samsara/principles/idempotency.md)區分同一事件、同一次操作和下一次合法嘗試。先查副作用，再決定能否重試。
3. [RSI](../../skills/samsara/references/improvement-strategies.md)先查 Agent 為什麼一再把逾時解釋成失敗。上圖描述的正常阻擋本身沒有構成 RSI 缺陷。

這是 repo 的開發案例。通用 Skill 只需要教 Agent 如何判斷等效方案、辨認操作身分和挑選有證據的改善方式。
