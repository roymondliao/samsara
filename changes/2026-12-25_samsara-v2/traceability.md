# V2 討論如何進入實作

[需求](requirements.md)定義可觀察結果，[設計](system-design.md)指定責任與建議路徑，[Low-level Design](low-level-design.md#對照入口)定義每張卡的介面與失敗處理，[任務](tasks.md)控制本輪可寫範圍。本表讓接手者追查來源。它不是執行時必須讀入的提示。

**2026-12-26 更新**　Claude Code 與 Codex 為目前兩個宿主，pi 暫緩。T06 改由 Samsara 自建[隔離驗證](evaluation-environment.md)。Drydock 的參考範圍只到容器研究；正式能力比較仍走 R12 的外部交接。

## 採信順序

[T39](tasks/T39.md) 承接[三項產品定位](../../docs/v2/07-design-baseline.md#產品定位)。Human 決定意圖，Agent 拓展可檢查的情境，證據支持限定範圍的結論。實作前可先對齊規格，實作後沿用相同案例驗證，漏判回到專案或 RSI 改善。

[T35](tasks/T35.md) 從 [pstack statechart 固定版本](https://github.com/cursor/plugins/tree/3f7f415a493a0d5d42c8a178469f0146e8e7f6a1/pstack/skills/statechart) 取用 TLC 訊息判定與 Lean 公理核對方式，沿用 [MIT 授權](../../skills/samsara/references/pstack-LICENSE.md)。Samsara 使用獨立編譯和暫存副本，不接受自訂 view、外部重播資料或自動安裝。

[T36](tasks/T36.md) 依「形式化驗證只是其中一種方法」調整為共用[驗證策略](../../skills/samsara/playbooks/verification.md)。從失效情境選方法，I1 約束每個結論的證據。僅在選用形式化驗證時區分 Design Verification 和 Implementation Conformance。

[T37](tasks/T37.md) 參考 [TanStack Oracles](https://tanstack.com/blog/introducing-tanstack-oracles) 的獨立規則、情境確認、校準和漏判調查。延伸 [C5](../../docs/v2/components/02-skill-verification.md) 與 I8。保留專案原生測試，案例規則不隨工具發行。

[工具執行環境](runtime.md)是 T29 後已確認的設計。使用者可授權主 Agent 代為準備環境，原任務的權限仍須分別核對。沿用單一入口、按需載入與可驗證證據。已交付的啟動命令、資料契約及各版本實測結果見[T30–T34 驗收](acceptance.md#安裝後的工具調用)。

2026-12-28 的 [RSI 決策](rsi-workflow.md)更新討論頁第 2、4、8 題，採用統一入口、交付前取證及跨 Session 互斥。[T23–T28](tasks.md#rsi-workflow) 獨立交付此變更。各宿主的背景能力仍需個別驗證。

1. 本輪明確指定的單一入口，補足 HTML 問題 2 的命令分歧。2026-12-28 由 [T29](tasks/T29.md) 收斂成單一公開 Skill，工具仍能獨立操作。
2. [07 已確認基線](../../docs/v2/07-design-baseline.md)負責跨元件決策。[06](../../docs/v2/06-components.md)定義 C1–C8，[C1](../../docs/v2/components/01-method-planning.md)及 [C5](../../docs/v2/components/02-skill-verification.md)提供操作細節。
3. [討論頁](../../docs/v2/html/index.html)內容版 2026-12-25.1 與[留言](../../docs/v2/html/feedback.json) revision 115 提供例子與使用者確認。第 00 節是歷史摘要。當摘要、章末提案與明確回覆不同時，保留已確認的行為，標出尚未決定的手段。留言已處理不等於整段設計定案。
4. [未決清單](../../docs/v2/90-open-questions.md)與舊稿保留研究脈絡。工作區的目錄名、檔案名、T 編號和測試排程是實作設計，不是聲稱原始討論已逐一決定。

## 討論頁逐節對照

| 來源 | 對應需求 | 具體落點和驗收 |
|---|---|---|
| [01 理念](../../docs/v2/html/index.html#direction) | R1、R7、R13 | T09、T14A。專案優先、範圍授權、本人來源、候選差異與撤回。轉貼不變成偏好 |
| [02 專案](../../docs/v2/html/index.html#project) | R1、R7 | T09、T10A。Clarify 和 Investigate 共用基準。八情境可組合，無文件不等於新專案 |
| [03 組合](../../docs/v2/html/index.html#composition) | R0、R3、R4 | T00–T08、T11、T21A、T27、T29。單入口、按需讀原則與手冊、直接用工具，分開驗原生 Plugin 和 npx skills 的單入口安裝 |
| [04 記憶](../../docs/v2/html/index.html#memory) | R8、R13 | T08、T14、T14A、T15。四集合、五加二欄、字元與 token 分計、去重與減法、400k |
| [05 改善](../../docs/v2/html/index.html#improvement) | R9、R10、R14 | T15A、T17–T20。Judge 與呼叫者分工、候選歸因、日誌總量和保護 |
| [06 評估](../../docs/v2/html/index.html#evaluation) | R6、R12 | T02、T03、T16。檢查者正反例、證據版本、外部盲測隔離。無外部結果不得宣稱泛化 |
| [07 思考](../../docs/v2/html/index.html#deliberation) | R2、R7、R14 | T09、T10、T10A、T15B。檢視、刪除、簡化、加速、自動化。提案前查前提，選擇時列替代，交付後比預期 |
| [08 協作](../../docs/v2/html/index.html#agents) | R5 | T12、T13。宿主清單、主 Agent 選擇、程式檢查、宿主派工。測過期配置與未知結果 |
| [09 回推](../../docs/v2/html/index.html#reasoning) | R2 | T10。必要與替代、四層覆寫、深度與節點、失效分支重查 |
| [10 審查](../../docs/v2/html/index.html#review) | R6 | T03、T22。目的 → SHA 與 diff → 漏項、回歸與整合風險。以逾時未取消為反例 |
| [11 架構](../../docs/v2/html/index.html#architecture) | R4、R5 | T04、T05、T07、T10A、T12。共用技能，分開宿主責任。查資源持有者，防止重複接管 |
| [12 整合](../../docs/v2/html/index.html#integration) | R9、R11、R15 | T20、T21、T21A、T24–T26。先比較模型，再隔離候選。驗真實停用、依賴和復原 |
| [13 失敗經驗](../../docs/v2/html/index.html#failure) | R13、R14 | T14A、T15A、T15B、T19、T23。假設、驗證、結果、證據。三題獨判，區分 Note、結構約束及 RSI |
| [14 Session](../../docs/v2/html/index.html#session-flow) | R5、R7、R15 | T13、T15、T15B、T21A、T22、T23–T28。需求未對齊、假設被推翻、本人更正三種返回。測補做與重入 |

## pstack 如何借用

依[固定來源 0b8e952](https://github.com/cursor/plugins/blob/0b8e952052d482ee6de06deebf14d590d77b1b34/pstack/skills/poteto-mode/SKILL.md)的[本地研究](../../docs/research/pstack/index.html)和 HTML 03、13 的流程對照。對同一責任只留一份可執行定義。

| 參考 | 採用方式 | 差異與替代保障 |
|---|---|---|
| poteto-mode | 沿用主對話持有入口、原則索引、路由與直接觸發 | 入口名 samsara。純判準以內部 Markdown 承載，降低描述成本。T08 量測 |
| Feature、figure-it-out | 調整為 change 加基準、回推 | 多方案要有比較與拒絕理由。未綁定 arena、interrogate 或固定多 Agent 配置。無適配手冊先定目標和試驗，不擅自提交 |
| Bug fix | 沿用重現、原因證據與原介面重驗 | 便宜可重播時先建失敗案例，否則保留原始觀察與限制。提交和 PR 另看授權 |
| correct、reflect | 調整為結構約束與 session 收尾 | 不照搬固定數量的審查者。獨立判斷、確認反例、無候選不啟動 |
| automate-me | 調整為可編輯 Profile | 僅指定來源，確認後生效，禁止把任務轉述當本人原話 |

## 八項待決問題

| HTML 問題 | 已可實作 | 仍不得當成既定政策 |
|---|---|---|
| [1 Profile](../../docs/v2/html/index.html#ask-profile) | 原始作者、允許範圍、差異與確認 | 自動或手動產生候選、何時邀請確認 |
| [2 入口](../../docs/v2/html/index.html#ask-entry) | 單一入口，按需使用工具，不安裝 hooks | 各宿主實際命令、背景派工與回執能力 |
| [3 Judge](../../docs/v2/html/index.html#ask-judge) | state、questions、answers 與三題獨判 | 第一個真實評估案例、模型、重複次數和門檻 |
| [4 RSI](../../docs/v2/html/index.html#ask-rsi) | 憑據、100 MB、清理、失敗保護 | 六欄位、清理排序、正式採用依據 |
| [5 Tags](../../docs/v2/html/index.html#ask-tags) | 區分證據與未確認假設 | 是否需要五個機器標記 |
| [6 退役](../../docs/v2/html/index.html#ask-retire) | 兩階段比較與隔離重載 | 觸發門檻、採用權限及正式復原政策 |
| [7 提煉](../../docs/v2/html/index.html#ask-failure-placement) | 由 subagent 依證據判斷，成功不另存 | 是否另建提煉 Skill |
| [8 收尾](../../docs/v2/html/index.html#ask-session-end) | 更正或交付前整理，統一入口補做，逐項認領 | 真實宿主中斷與跨 session 恢復 |

## 舊候選如何處理

- [00](../../docs/v2/00-canvas-rule.md)、[01](../../docs/v2/01-philosophy.md)、[02](../../docs/v2/02-method.md)保留從目標推導、必要性與外部依據、失效時剩餘能力。回推採有界探索；不強制整樹先長滿或逐節點五選一。
- [03](../../docs/v2/03-system.md)、[04](../../docs/v2/04-skills-subagents.md)、[05](../../docs/v2/05-validation.md)保留可攜性與隔離風險。現行宿主按原生能力分工，Subagent 可執行或審查，改善可修改也可刪減。正式評估留在外部。
- [實作尺度](../../docs/v2/right_sized_implementation.md)與[技能比較](../../docs/v2/right_sized_implementation_skills_comparison.md)用於 T10A 比較方案的實際收益、承諾及維護負擔。不要把單一案例轉成普遍禁令。
- [案頭樹](../../docs/v2/experiments/v1-to-v2-backward-tree.json)只用於辨識預算與未知，不作現行架構。[舊事件日誌](../../docs/v2/experiments/rsi-log-v1.example.jsonl)已撤回，[六欄位](../../docs/v2/experiments/rsi-log-v2.example.json)仍是試驗。
