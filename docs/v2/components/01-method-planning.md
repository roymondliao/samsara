# C1 — 工作方法與規劃

> 專案理解與自主調查的現行方向見 [設計基線](../07-design-baseline.md)。以下人機互動描述不要求每個可逆調查步驟等待使用者。詳細格式仍是候選。

> 狀態：已記錄兩個子模組及「有 base／no base」的共同判準；詳細契約、檔案落點與實作仍待討論。元件範圍見 [總覽](../06-components.md)；未決項見 [90-open-questions.md](../90-open-questions.md)。

## 設計方向

C1 下設 Clarify 與 Investigate 兩個邏輯子模組，兩者皆由 Human 與 AI 互動完成。Clarify 定案本輪出發點、終點與 North Star；Investigate 依此取得知識、釐清細節並形成需求及系統設計文件。

所有 request 都從 project 的同一份 base 發展。先判斷有 base 或 no base，再依目的與實際缺口決定需要調查、建立或更新的內容。八種工作情境是共同方法的案例，可同時出現在一個 request 中，不是八套互不相通的流程。

本輪範圍包含需求理解與方案設計；後續 phase／task 拆解、實作、測試、派工及上線仍待後續討論。尚未建立或安裝可執行 skill。

## Base 的定義與兩種起點

此處 base 指 project 已存在、可作為本次工作依據的需求、設計、決策、程式、系統行為及相關證據，不等同單一 `request-base.md` 檔案。

| 起點 | 含義 | Clarify 的工作 | Investigate 的工作 |
|---|---|---|---|
| No base | 本輪定義的 kickoff：project 尚無既有需求、設計與實作可沿用 | 確認從零開始的狀況、目的、終點、North Star 與限制 | 建立初始 PRD、System Design，並記錄形成設計的 ADR |
| 有 base | 其他情境均以既有 project 為基礎，改變其中相關部分 | 指認本次採用的現況與版本，確認要達成的改變及不能破壞的條件 | 沿用有效內容，調查缺口並 add／modify／delete 受影響的需求或設計，保留決策依據 |

No base 是 project 層的起點，不表示沒有 Human 的目的、外部領域知識或環境限制。既有 project 缺少文件、文件過期或 AI 尚未取得資料，也不等於 no base；需查證並補齊相關現況，不能當成從零設計。

有 base 時，以本輪 Clarify 指認的版本與證據作為共同基準；不同工作情境不各自複製一份互相漂移的 project base。

## Clarify — 定案目的與本輪基準

### 輸入與互動

輸入為原始 request、觸發背景、Human 已提供的意圖，以及可取得的 project 現況。AI 重述理解、辨認歧義、執行建立出發點所需的初步查證，再提出問題、建議答案與理由，由 Human 修正或確認。

每輪集中處理一個主題，先釐清會影響其他問題的前提。能查證的事實先查；Human 對系統行為的描述仍可能需要查證，不能一律標為已驗證。

### 定案內容與產出

產出為本輪 Clarify 結果，文件名稱與位置未定；最少包含：

| 內容 | 要確定什麼 |
|---|---|
| 原始需求與原因 | 誰提出、為什麼現在要處理、影響誰 |
| 出發點 Origin | 有 base／no base、相關現況、採用版本與證據，以及尚未確認的部分 |
| 終點 End | 完成後的可觀察結果，以及什麼條件會使這個目標不成立 |
| North Star | 本次工作服務哪個上層目標；project 可定義目標，較小工作說明如何承接既有目標 |
| 範圍與限制 | 本輪處理與不處理的部分、必須保持的條件 |
| 成功判準 | 如何知道抵達終點、需要哪些結果與證據 |

定案指 Human 確認的明確版本，不把未知轉成事實。若缺少足以建立 Origin 的資訊，先查證或明確標示阻塞；確認的記錄方式與容許保留的未知見 C1-Q4。

## Investigate — 依基準形成需求與設計

### 輸入與互動

輸入是 Clarify 定案結果及其指向的 project base。AI 依目的辨認知識缺口，查閱相關文件、程式、量測與外部資料；Human 補充領域概念、情境、限制與取捨，雙方用具體案例定義細節並比較方案。

Investigate 包含現況查證、需求細化與方案設計。已查證事實、Human 確認的定義或決策、候選方案與假設需可區分。

### 文件責任與層級

| 文件 | 擁有的內容 | 有 base 時的處理 |
|---|---|---|
| PRD | 產品需求、使用情境、行為、範圍與成功條件的詳細化 | 在相關 project／feature 層更新需求，引用上層目標及本輪 Clarify |
| System Design | 元件、介面、資料流、系統限制與採用方案 | 查證現況，描述並更新受影響的設計；明確區分現有系統與目標方案 |
| ADR | 重要決策、替代方案、取捨與後果 | 變更重要決策時以新紀錄標示取代關係，保留舊決策的歷史理由 |
| 問題／調查紀錄 | 重現方式、量測、原因證據、影響及未知 | 引用實際系統與文件，不因要填完紀錄而假定原因已知 |

文件層級取決於本輪目標與影響範圍；不為每個 request 重建全 project 文件。ADR 記錄實際發生的重要選擇，不以空白或虛構取捨補齊檔案數量。

### 同一份 base 上的八種案例

以下呈現需要的內容差異，不是固定路由表或八套文件模板。

| 情境 | Base | 需要調查與形成的內容 |
|---|---|---|
| Kickoff | No base | 建立 project 層 PRD、System Design 與初始重要決策的 ADR |
| New feature | 有 | 在既有需求與設計上 add／modify／delete，形成相應層級 PRD、System Design 與 ADR |
| Bug fix | 有 | 可重現方式、原因與支持證據、影響範圍、修復後預期行為；未查明原因時保持調查狀態 |
| Performance optimize | 有 | 沿用 Clarify 的優化目的，量測現況、定位瓶頸、比較取捨；形成相應層級 PRD、System Design、ADR 及效能證據 |
| Refactor | 有 | 結構問題與預期收益、必須保持不變的行為、重構設計與重要取捨 |
| Migration | 有 | 起終狀態、相容與過渡期間、資料轉換、切換及回復條件；形成相關需求與設計更新 |
| Integration／相容性變更 | 有 | 外部介面、版本、錯誤語意與相容要求；形成介面契約及相關設計與決策 |
| 小修改 | 有 | 精確差異與影響，簡短記錄並更新相關文件；深度依實際影響決定 |

例如「效能優化＋重構」共用同一份 Clarify 基準，Investigate 同時補足量測與行為不變條件，不分別重做兩輪完整需求理解。

### 完成與回到 Clarify

候選完成條件是所需需求與方案已有足夠依據、重要取捨有記錄、未決問題及影響可見；精確判定仍待 C1-Q4 討論。入口完成不等於實作或驗證已完成。

若新證據否定 Origin、改變 End／North Star 或超出已確認限制，帶著證據與影響回到 Clarify，由 Human 確認修訂。不得自行換掉基準，再宣稱符合原本需求。修訂後哪些文件失效、需重查哪些部分，見 C1-Q2。

## 實作與保存方向

採 skills 承載方法，Clarify／Investigate 分別有自己的責任與產出。先前「一個入口 skill＋兩份 references」仍是封裝候選；兩個邏輯子模組是否需各自成為 skill，以及入口如何載入它們，留在 C1-Q5 決定，尚未建立實際檔案。

方法與單次任務內容分開保存。先前把全部內容寫入 `request-base.md` 的方案，由 Clarify 結果與 Investigate 的相應文件取代；若保留 request 索引，只記文件位置與討論進度，避免複製需求及設計。最終檔名、目錄、必要欄位與接續方式仍待討論。

C2 支援來源與版本追溯，C4 支援資料取得與接續，C7 支援 Human 互動。C1 定義兩段方法及交接內容，不在此定案其他元件的儲存與執行機制。

宿主可提供對話、讀檔、搜尋等能力。Skill 指令本身不能保證理解或證據正確，需要用實際案例檢查目的對齊、查證、設計依據與跨 session 接續，再決定程式化控制的必要性。

## 外部參考與既有提案

前輪查閱的 [grill-with-docs](https://github.com/mattpocock/skills/blob/main/skills/engineering/grill-with-docs/SKILL.md) 組合 [grilling](https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md) 與 [domain-modeling](https://github.com/mattpocock/skills/blob/main/skills/engineering/domain-modeling/SKILL.md)。參考其互動釐清、問題附建議、查證與保存內容的方式；連結為可變動版本，不代表採用其全部指令或平台政策。

[02-method.md](../02-method.md) 的回推、釘點及剪枝仍是候選機制；後續需與本輪定案版本、明示修訂與文件層級整合。C1 的後續工作拆解與 C6 交接另行討論，未由本文件預先定案。
