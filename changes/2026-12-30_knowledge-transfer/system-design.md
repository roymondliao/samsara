# 系統設計｜讓解釋可以被更正

[需求](requirements.md) · [低階設計](low-level-design.md) · [任務](tasks.md) · [驗收](acceptance.md)

## 先理解差異，再選呈現方式

人看完這次交付後，應該能做哪個決定？如果只要知道版本，一句話已足夠。若要判斷通知會不會寄錯，就需要指出哪一步改變了對外承諾。遇到「為什麼」還要能區分當年的理由與今天的解釋。

```text
Human 提出問題、預期或更正
       ↓
主 Agent 核對目標、讀者與已知基準 ─────→ 只缺一個事實 → 直接回答
       ↓
選一個會改變決定的案例
       ├─ How   追蹤實際入口、狀態、結果與副作用
       ├─ Why   查閱有來源的決策與被排除方案
       └─ Impact 對照受影響的使用者與下一步
       ↓
Agent → Human   先交付後果，再展開差異與證據
       ├─ 沒有分歧或不需回覆 → 結束，不推定理解或授權
       └─ 出現不同預測 → 核對原意、實作與說明 → 僅重查受影響部分
       ↓
Agent → Agent   沿用同一份基準，交接已確認、仍未知與待決事項
```

## 與既有架構的整合

以下路徑相對於 `skills/samsara/`。由 [Presentation](../../skills/samsara/principles/presentation.md) 定義資訊順序，統一入口只增加一條 Knowledge Transfer 路由。三份參考資料可各自查閱，不構成必跑順序。

| 讀取者 | 觸發與輸入 | 交付及停止位置 |
|---|---|---|
| `SKILL.md` → `playbooks/knowledge-transfer.md` | 主目的為解釋、教學、回顧差異或理解決策 | 唯讀回答。若要更改產品，回到原授權範圍 |
| Knowledge Transfer、Project Alignment 或 Understand Project → [Reframe](../../skills/samsara/references/reframe.md) | 同名異義、缺乏領域詞彙或使用者要求換成專業說法 | 用同一個觀察區分含義，重寫描述，未採用的名稱標為提議 |
| Knowledge Transfer、Understand Project 或 Change → [In Your Own Words](../../skills/samsara/references/in-your-own-words.md) | 使用者要求重述、更正原意，或高影響決策存在多種解讀 | 用讀者熟悉的說法和可反駁的預期供人核對。單純重述後停止 |
| Backward Planning → [回推圖](../../skills/samsara/references/visual-explanation.md#draw-a-backward-plan) | 依賴複雜、讀者不理解或指定圖解 | 新規劃先回推，既有計畫只調整呈現。只展開已知分支並保留未知 |
| `principles/presentation.md` → `references/visual-explanation.md` | 有需要對照的時序、狀態、因果、結構或證據缺口 | 一張足以指出分歧的圖或表，保留文字替代。短答與直接工具不必載入 |
| `playbooks/understand-project.md` 和 `playbooks/change.md` | 重大承諾、難以撤回的決策、使用者提出不同理解 | 用相同案例確認預期，帶回受影響的規則，保留待決分支 |
| `principles/handoff.md` 與 `playbooks/context.md` | 跨 Session、長任務交付或接手 | 交付與 Human 看到的結果一致的快照、差異、依據與未決項，不額外複製長對話 |
| `playbooks/verification.md` 及 `references/session-end.md` | 發現程式與承諾不符，或有重複且可驗證的方法錯誤 | 產品差異交專案驗收，方法缺陷依既有 RSI 規則處理。禁止把「使用者不懂」當成診斷 |

**單一資料來源。** 需求與已核准 ADR 說明承諾，受測版本與觀察說明實況，Feature Map 指出操作入口。解釋、圖與接手摘要都指回這些資料。若檔案不存在，保留未知。只有明確要求保存時才更新相應文件。

## 如何借鏡 pstack 與 diagram-design

| 參考 | 採用的判斷 | Samsara 的取捨 |
|---|---|---|
| pstack [Reframe](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/reframe/SKILL.md) | 從原始描述及實作找出可改變決定的術語，必要時借用其他領域的概念並交代類比邊界 | 以專案現有用語為先。不設定術語或領域數量，未查證的來源不引用 |
| pstack [In Your Own Words](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/in-your-own-words/SKILL.md) | 以自己的話重述問題和目標 | 重大分歧再加入案例與反例，避免把每次對話變成確認流程 |
| pstack [How](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/how/SKILL.md)、[Why](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/why/SKILL.md)、[Teach](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/teach/SKILL.md) | 機制與動機分別取證，再用使用者關心的結果串起來 | 不強制派工或列出所有細節。缺歷史資料時不能假裝知道原作者的動機 |
| pstack [Ketchup](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/ketchup/SKILL.md) | 從人上次掌握的位置，整理真正的改變與仍需決定的事項 | 只在知道基準時描述期間差異，保留會改變決策的失敗和未知 |
| diagram-design [選圖與閱讀負擔](https://github.com/cathrynlavery/diagram-design/blob/main/skills/diagram-design/SKILL.md) | 先判斷圖能否增進理解，選對圖型，以少量視覺強調引導閱讀 | 沿用專案媒介，不引進另一套入口、外部字體、品牌設定或固定圖型目錄 |
| diagram-design [架構差異](https://github.com/cathrynlavery/diagram-design/blob/main/skills/diagram-design/references/type-architecture-delta.md) 與 [需求追溯](https://github.com/cathrynlavery/diagram-design/blob/main/skills/diagram-design/references/type-requirement-traceability.md) | 保持同一物件的身分與可比較位置，明示新增、移除、改接及缺少證據 | 不為了把線接完而補造理由、事件或測試。圖與實測分開核對 |

外部來源供維護者查閱。diagram-design 參考的是 2026-12-30 查閱的 main，連結內容可能變動。未引入其套件、程式或自動產圖服務。

## 授權與隱私

唯讀說明預設在對話中完成。若已獲准產出文件，依使用環境選 Markdown、專案能渲染的圖或離線 HTML 與 SVG。畫面、隱藏文字、無障礙描述、下載內容和圖檔中繼資料都受[相同資料規則](../2026-12-30_security-privacy/requirements.md)約束。操作會對外傳送或需要額外環境時，先改用已允許的本地表示法。
