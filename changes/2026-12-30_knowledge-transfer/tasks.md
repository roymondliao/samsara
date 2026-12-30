# Knowledge Transfer｜實作與交接

[需求](requirements.md) · [系統責任](system-design.md) · [低階設計](low-level-design.md) · [驗收](acceptance.md)

**K1–K4 的指引已接到工作樹與測試安裝副本。** [驗收紀錄](acceptance.md)區分已執行的檔案及安裝檢查、待重播的模型行為、跨 Session 交接與真人理解效果。

## K1　讓新讀者能分清楚 How 和 Why

- **依據**　R1、R2、R6–R8 · [讀者與基準](low-level-design.md#k1) · [A1](acceptance.md#a1)
- **詞義與意圖**　從實際術語追到可區分的行為。依問題分別取用 `references/reframe.md` 和 `references/in-your-own-words.md`。
- **起點**　讀 [入口](../../skills/samsara/SKILL.md)、Presentation 與既有 Understand Project。保留已接入的 Security、Privacy 與 Project Delivery 路徑。
- **修改**　沿用單一入口，接入內部 `playbooks/knowledge-transfer.md`。明確區分說明、回顧、調查與授權修改。從同一個案例取出事實、理由、影響、證據和下一步，按讀者需要選用。
- **交付**　能正確說明機制且不捏造歷史動機，對單一事實直接回答。交給 K2 的是能改變決定的一個差異和已知來源。

## K2　用最少的圖說清楚差異

- **依據**　R3、R6、R9 · [圖型與取捨](low-level-design.md#k2) · [A2](acceptance.md#a2)
- **回推**　由 Backward Planning 按需選圖，複雜依賴主動顯示關鍵分支。保留 AND、OR、必要條件與未知。
- **起點**　取得 K1 的實際案例。先判斷不用圖能否表達清楚。
- **修改**　由 `principles/presentation.md` 與 K1 手冊按需引用 `references/visual-explanation.md`。保留既有媒介，提供不支援圖形時的替代。不得綁定特定外掛、下載外部資產或把本提案的範例當執行依賴。
- **交付**　對同一需求產生一份可掃讀的說明和一個能反駁它的案例。讓 K3 能追到圖中每項決策的來源與未知。

## K3　把不同預測帶回正確的工作

- **依據**　R2、R4、R5、R7、R8 · [回饋分流](low-level-design.md#k3) · [A3](acceptance.md#a3)
- **起點**　從 K2 的相同輸入，分別提供說明錯誤、意圖更正、政策改變、實測違約及未回覆。
- **修改**　整合 Knowledge Transfer、Understand Project、Change 與 Handoff。沿用原有缺陷修復、驗證和授權邊界。只修正受影響的結論。
- **交付**　能辨認每種差異的下一步與待決者，說明後不自動改契約或採用 RSI。交給 K4 的是範圍明確的共識、分歧與證據。

## K4　驗證跨人與跨 Session 的交接

- **依據**　R1–R9 · [交接](low-level-design.md#k4) · [A4](acceptance.md#a4)
- **起點**　取 K3 的已確認事項與缺口，核對最新版本。接手者只取得原授權允許的工作資料。
- **修改**　連接 Handoff、Context、既有追蹤資料與雙語 README。依授權留下必要的位置和重播說明。不要新建使用者理解分數或持久化個人標籤。
- **交付**　分開報告安裝路由、Agent 實際表現、接手結果及參與者的直接回饋。沒有真人參與時，Human 理解效果保留未知。

## 共用實作約定

`skills/samsara/` 正文用英文，設計和重播說明用繁中。新增內部檔案時同步 [發行清單](../../tools/verification/release.py)、[安裝檢查](../../tools/verification/package-trial.sh)及[安裝副本測試](../../tests/integration/skills/test_installed_release.py)。測試依行為與模組組織。每卡核對工作樹、前置版本、授權和已存在的修改。若一個入口變更會影響工具的直接結果格式，保留原工具契約，將人類說明放回主對話。
