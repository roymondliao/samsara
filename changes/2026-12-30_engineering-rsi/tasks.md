# 工程取捨與 RSI｜實作任務

[設計背景](README.md) · [需求](requirements.md) · [系統設計](system-design.md) · [重播](acceptance.md)

**E1–E4 已實作。** 下列路徑相對於 `skills/samsara/`。安裝檢查與程式測試見[驗收紀錄](acceptance.md)。A1–A4 仍需獨立模型重播才能判定實際行為。

| 任務 | 起點及修改範圍 | 交付與驗收 |
|---|---|---|
| [E1 適度設計](low-level-design.md#e1) | R1、R2。既有 Change、Architecture Design、Review 引用 `principles/right-sized-engineering.md`。與 Foundational Thinking 分工 | 能說出保留、延後和重評理由。用 [A1](acceptance.md#a1) 同時檢查過度設計與保護不足 |
| [E2 冪等與復原](low-level-design.md#e2) | R2–R4。沿用 E1 的判斷，從 Change、Repair、Verification 連至 `principles/idempotency.md` | 對 [A2](acceptance.md#a2) 提供效果、故障點與可安全進行的下一步。原有 Resume 不放寬 |
| [E3 失敗分類](low-level-design.md#e3) | R5、R6。核對現有 Inbox、Session End 和 Judge，將可重用分類與成因辨識放入 `references/improvement-strategies.md` | 以 [A3](acceptance.md#a3) 區分專案缺陷、方法缺陷及缺少能力。交給 E4 一項可被推翻的假設 |
| [E4 改善與刪減](low-level-design.md#e4) | R6–R8。延伸 E3 的參考和既有 Improvement，核對候選與採用契約 | 以 [A4](acceptance.md#a4) 驗證能提出最小差異、保留或拒絕，並說明復原與不可歸因處 |

## 交接約定

- 從根目錄 [AGENTS.md](../../AGENTS.md) 及當次授權開始。先讀前置卡的實際成果，不能以設計稿代替。共用檔案依序修改。技能內容英文，設計與重播說明用繁中。
- 保留單一入口及直接工具行為。按需更新 [內部發行清單](../../tools/verification/release.py)、[安裝試驗](../../tools/verification/package-trial.sh)與[模組測試](../../tests/integration/skills/test_installed_release.py)。禁止把本 repo 案例或答案寫入通用技能。
- 每卡交回版本與工作樹差異、實際輸入、預期與觀察、證據位置、限制和下一步。若需變更持久化格式或宿主 API，先列出現有契約無法滿足的具體案例及相容性影響。
