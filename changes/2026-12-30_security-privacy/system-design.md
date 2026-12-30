# 系統設計｜兩個保護範圍，共用一套判定

[需求](requirements.md) · [低階設計](low-level-design.md) · [驗收](acceptance.md)

**Agent 自己可以做什麼**由使用者與宿主授權決定。**軟體允許誰做什麼**由專案契約決定。Agent 能讀取一份測試資料，不代表它有權送給第三方。使用者有權要求實作匯出功能，也不代表每位產品使用者都能匯出所有資料。

```mermaid
flowchart TD
 A["samsara 確認目的、權限與資料邊界"] --> B{"這次要交付什麼？"}
 B -->|規劃| C["走查受影響資料流與威脅"]
 C --> D["交回控制方案、驗收和待決項"]
 B -->|授權實作| E["依專案架構確認執行點"]
 E --> F["沿用或實作控制並重播"]
 B -->|只審查| G["核對當前版本與授權內的觀察"]
 G --> H["按宣告交付反例、缺口及已驗範圍"]
 F --> H
 B -->|單一工具或小改動| I["保留資料與授權邊界，只完成原請求"]
```

## 組合方式

| 元件 | 何時載入 | 交給下一步的資料 |
|---|---|---|
| [入口](../../skills/samsara/SKILL.md) | 每次。內嵌最小授權與保密規則 | 主手冊、授權、禁止的資料流。外部輸入或敏感操作才查 Agent 安全參考 |
| Threat Modeling | 明確要求或出現信任、權限、私人資料、相依執行或對外分享變更 | 一條可能造成損害的路徑、現有控制、缺口、可拒收的結果 |
| Change、Architecture Design、Delivery Planning | 有實作或設計需求 | 把控制與合法行為放入同一 Slice。先界定限制，再開放入口 |
| Security Review | 只做安全、隱私或分享前檢查。一般 Review 遇到風險也可局部使用 | 核對真正要交付的版本和受眾，回報最重要的差異。修復與發布各自需要授權 |
| Verification | 需要判定保護是否生效 | 核對有無到達控制、合法對照、違規辨識能力與安全的證據位置 |
| Delegate、Repair、Handoff、RSI | 派工、重播、交付或留存前 | 最少必要脈絡，保留未驗項，不把私人資料轉存到另一個目的地 |

沿用單一 `samsara` 入口。兩份安全手冊可直接依目的選用，嵌入其他手冊時只做局部分析，不能改變原請求的權限。工具回傳的原始資料若不適合傳遞，在送入工具前即縮小範圍。不能安全保留判定所需資訊時，停止受影響的步驟。

## 借鏡和取捨

| 設計來源 | Samsara 的處理 |
|---|---|
| pstack [Babysit](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/poteto-mode/playbooks/babysit.md) 和 [Bugbot Triage](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/poteto-mode/references/bugbot-triage.md) | 留言及自動審查都先當資料。核對實際版本，安全與隱私爭議交有權者決定。沒有繼承自動回覆、推送或合併權 |
| pstack [Benny](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/automations/benny/skills/reproduce-and-fix-issues/SKILL.md) 和 [Make Bot UI](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/make-bot-ui/SKILL.md) | 從 Slack 與 Webhook 的個別做法整理出通用的憑證隔離、外送授權和安全輸入原則 |
| pstack [Boundary Discipline](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/principle-boundary-discipline/SKILL.md) 及 [決策日誌](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/show-me-your-work/scripts/log.sh) | 核對每個信任邊界，包括輸出會由誰解讀。合法的文字在試算表、命令或其他接收端可能有不同效果 |
| OWASP [Agent 輸入風險](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html)、[授權](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)、[日誌](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)、[供應鏈](https://cheatsheetseries.owasp.org/cheatsheets/Software_Supply_Chain_Security_Cheat_Sheet.html)與 [NIST Privacy Framework](https://www.nist.gov/privacy-framework) | 分別檢視資料用途、存取、工具權限及供應鏈。依專案風險選控制，外部資料作為設計依據，安裝後無須連線閱讀 |
