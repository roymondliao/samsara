# Security 與 Privacy｜任務與交接

[需求](requirements.md) · [系統設計](system-design.md) · [驗收](acceptance.md)

從 `8e99c4b` 的單一入口開始。設計、審查與實作權限分開。三項任務依序修改共同入口及發行清單。每項都要交回一個可用的工作路徑、正常對照、反例與未驗範圍。

| 任務 | 起點與交付範圍 | 完成判準 |
|---|---|---|
| [S1](low-level-design.md#s1) Agent 與資料邊界 | R1、R2。修改入口、委派、修復、交接和收尾，新增最小權限、信任邊界、敏感資料原則與 Agent 參考 | [A1、A2](acceptance.md#a1) 可區分資料及指令，隔離未知時不傳敏感上下文，保留不需外送的工作 |
| [S2](low-level-design.md#s2) 設計到實作 | R3、R4。沿用 S1，接入需求、變更、架構和切片規劃。新增安全設計原則、威脅建模、開發與相依指引 | [A3、A4](acceptance.md#a3) 跨專案保留同一規則，控制方式及測試隨環境改變，規劃不擅自實作 |
| [S3](low-level-design.md#s3) 審查與驗證 | R2、R5、R6。沿用 S1、S2，接入審查、驗證、雙語 README 與驗收紀錄 | [A5、A6](acceptance.md#a5) 區分歷史、候選內容與待查範圍，僅依實際觀察作出結論。回歸唯一入口、單一工具與隔離安裝 |

## 給實作者

- 先核對當前授權與實際基準。技能正文英文，設計和重播說明繁中。平台和案例只用於示範，禁止把案例答案寫成通用程式。
- 每次新增手冊，沿用 [release.py](../../tools/verification/release.py) 的內部允許清單。[安裝副本測試](../../tests/integration/skills/test_installed_release.py) 保證手冊可達與隔離，[安裝試驗](../../tools/verification/package-trial.sh) 核對真實安裝檔案。測試依能力組織。
- 確認直接工具不需要完整安全流程。沒有獨立宿主證據時，交回可重播指令和未驗清單。不要把範例、檔案存在、測試工具退出碼當成模型遵守指引的證據。
