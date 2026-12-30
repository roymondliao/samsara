# 系統設計｜沿用原本的工作流程

[需求](requirements.md) · [低階設計](low-level-design.md) · [實作任務](tasks.md)

## 一般工程與 Agent 改善的分界

```mermaid
flowchart TD
  A["任務及既有契約"] --> B["列出必要成果與反例"]
  B --> C{"有受重送或中斷影響的效果？"}
  C -->|有| D["核對身分、實際狀態與復原能力"]
  C -->|無| E["選最小可行變更"]
  D --> E
  E --> F["依授權執行與驗證"]
  F --> G{"有可追溯的判斷失誤嗎？"}
  G -->|沒有| H["交付結果或說明限制"]
  G -->|有| I["分類並核對成因"]
  I -->|產品缺陷| J["留在專案處理"]
  I -->|方法缺陷或獲授權回饋| K["既有 RSI 認領與候選流程"]
  I -->|個人偏好| L["依授權提議 Profile 差異"]
  I -->|缺乏依據| H
```

例如一次通知重送產生兩封信，應先處理專案的副作用。若 Agent 只觀察 HTTP 回應就宣告通知只寄一次，另有一個驗證方法問題。兩者可以同時存在，證據和修改授權分開。

## 最小整合方案

下表為工作樹的整合位置，路徑相對於 `skills/samsara/`。沿用單一入口，依任務讀取兩份原則和一份參考資料。

| 何時觸發 | 讀取者與責任 | 需保留的界線 |
|---|---|---|
| 方案增加長期負擔或要求簡化 | Change、Architecture Design、Review 按需共用 `principles/right-sized-engineering.md`，沿用 Foundational Thinking 的前置判斷 | 小修改直接做必要檢查，不強制列替代方案 |
| 會寫入、送出、重試或復原 | Change、Repair、Verification 按需引用 `principles/idempotency.md`，描述目標產品應保護的效果 | 既有 Resume 負責 Agent 委派恢復，不能把宿主操作協定套給所有產品 |
| 有已授權的新證據 | `references/session-end.md` 做最小分類，`playbooks/improvement.md` 於取得 Claim 後引用 `references/improvement-strategies.md` | 不查其他 Session，不擴大讀取或寫入範圍。缺 Host 時只能在對話內提出分析 |
| 要比較候選或移除規則 | 在既有 Improvement 和 Judge 說明補上實驗適用性、負對照與載入證據 | 依現有外部評估契約取得結果，日常任務不預載評估流程 |

## 借鏡來源與取捨

- pstack [Laziness Protocol](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/principle-laziness-protocol/SKILL.md) 與 [Subtract Before You Add](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/principle-subtract-before-you-add/SKILL.md) 引導先尋找可省略的責任。保留降低錯誤後果或閱讀負擔的必要邊界。
- [Make Operations Idempotent](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/principle-make-operations-idempotent/SKILL.md) 引導從實際結果恢復。對無法查證的外部操作，保留未知及人工介入出口。
- [Correct](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/correct/SKILL.md) 與 [Reflect](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/reflect/SKILL.md) 提供結構性預防與持久知識篩選。專案控制由專案工作流程負責，改善候選不能自行改評測。
- [No Prose](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/no-prose/SKILL.md) 與 [Eval](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/poteto-mode/playbooks/eval.md) 用對照檢查每段指引的價值。採用隔離、盲評與退化檢查，不預設固定模型、次數或自動刪除。
