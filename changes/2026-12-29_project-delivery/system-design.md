# 系統設計｜從情境選擇結構與交付順序

[導覽](README.md) · [需求](requirements.md) · [低階設計](low-level-design.md) · [派工索引](tasks.md)

## 現有能力如何接上新設計

在 v2.0.0，主對話透過 [Understand Project](../../skills/samsara/playbooks/understand-project.md) 對齊目標，透過 [Change](../../skills/samsara/playbooks/change.md) 規劃與執行變更，最後用 [Verification](../../skills/samsara/playbooks/verification.md) 核對結果。本次增加三個內部方法。它們交給下一步的是同一件工作的不同資訊，沒有各自的任務清單。

| 方法 | 何時需要 | 讀取什麼 | 交給下一步什麼 |
|---|---|---|---|
| Project Kickoff | 確認是新專案，而且使用者要求起始設計 | 第一個使用者、行為、技術限制與驗收情境 | 讓這個行為能啟動、執行及測試的最小前置 |
| Architecture Design | 變更會新增或改變責任、公開契約或寫入路徑 | 現存系統的實際路徑或新專案草圖、不可破壞的條件 | 哪個模組保護哪個條件，檔案如何落位，還有什麼路徑可能繞過保護 |
| Delivery Planning | 使用者要拆功能、排序、分 PR 或判斷下一步 | 已確認成果、影響範圍、現存追蹤記錄及證據 | 可展示的 Slice、完成所需的小步驟、先後關係及驗收方式 |

先定出第一個值得交付的行為，才能判斷架構需要多少基礎設施。反過來，若追蹤程式後發現另一個寫入者，必須將它納入同一個不變條件的保護與驗收。此時只調整受影響的部分，毋須重新進行整場需求訪談。

## 使用者看見的流程

```mermaid
flowchart TD
    A["samsara 依目的與授權選主手冊"] --> B["共用 Base 與已確認情境"]
    B --> C{"有現存系統嗎？"}
    C -->|確認沒有| D["選第一個可展示行為，設計最小起始結構"]
    C -->|有| E["追蹤既有入口、模組、契約與測試"]
    C -->|未知| F["調查，保留未知"]
    F -->|找到新依據| C
    F -->|仍無法判定| O["交代可確認範圍與缺少的資料，停止依賴該資料的設計"]
    D --> G["確認模組責任與第一個 Slice"]
    E --> G
    G --> H["列出前置、可平行項目、驗收及待決項"]
    H -->|只規劃| I["交付可執行計畫，在此停止"]
    H -->|允許實作| J["選一個可開始的 Slice"]
    J --> K["逐個 Work Unit 實作並檢查"]
    K --> L["從使用入口驗收整個 Slice"]
    L -->|反例或證據不足| M["回報影響，依授權修正或補驗"]
    L -->|通過| N["交付證據，更新後續可做的工作"]
    M -->|已有新證據| L
    M -->|需修正且已獲授權| K
    M -->|缺少條件| P["交接已完成範圍、剩餘缺口及下一步"]
    N -->|仍有已授權且可開始的工作| J
    N -->|本次範圍已結束| P
```

這張圖展開多步 Feature。只要求架構就停在結構與取捨。只要求下一步就讀取現況與依賴。產品政策未定時，列出會產生不同結果的最小案例，只暫停受影響的工作。

## 入口與目錄

沿用 [SKILL.md](../../skills/samsara/SKILL.md) 選一份主要 Playbook。釐清目的走 Understand Project，具體設計、交付規劃與實作走 Change。新內容按條件引用，不增加公開命令。

以下為 **Samsara 安裝包內** 的變更。這與使用者專案的目錄分開。

```text
skills/samsara/
├── SKILL.md                              既有入口，補充可辨識目的
├── principles/
│   ├── domain-modeling.md                狀態、轉移與非法組合
│   ├── module-boundaries.md              介面、依賴與擁有者
│   ├── foundational-thinking.md          共用前置的必要性
│   ├── vertical-slicing.md               以使用者行為定義範圍
│   └── incremental-delivery.md           安全順序與逐步交付
├── playbooks/
│   ├── context.md                        既有，接手時核對追蹤記錄及證據
│   ├── understand-project.md             既有，確認來源與待決事項
│   ├── change.md                         既有，依缺口組合下列方法
│   ├── project-kickoff.md                確認空白起點時才使用
│   ├── architecture-design.md            責任、介面或狀態邊界改變時使用
│   └── delivery-planning.md              功能切分、多階段或接續計畫
└── references/
    ├── project-structure.md              新舊專案實例
    ├── vertical-slice-examples.md        成果與反例
    ├── dependency-planning.md            排序、共用寫入及多 PR
    └── project-tracking.md               現有追蹤方式與交接範例
```

只在決策需要時讀取對應 Principle 或 Reference。既有 [Backward Planning](../../skills/samsara/playbooks/backward-planning.md) 回推必要條件，Delivery Planning 決定如何分批交付。兩者共用 Base、假設、驗收來源及探索預算。驗證、委派、恢復與 RSI 沿用現行規則。

### 讀取路徑和停止條件

| 主對話收到的請求 | 從既有入口進入的路徑 | 避免的副作用 |
|---|---|---|
| 只釐清需求 | Understand Project → 視需要展開情境 → 回傳 Base | 沒有自動跳到 Kickoff |
| 新專案規劃 | Change → 確認起點 → Kickoff → 必要架構決定 → Delivery Planning | 設計不會建立專案或寫入看板 |
| 既有功能擴充 | Change → 追蹤現有路徑 → 必要架構決定 → 按行為切分 | 已有資料就不重建基礎結構 |
| 只問進度 | Context 核對交接資料 → 按需讀取 Project Tracking → 說明下一步 | 不從頭讀完整設計或重跑工作 |
| 只問證據是否足夠 | 既有證據工具或 Verification，依輸入種類選擇 | 不新增規劃階段 |

新手冊只由既有讀取者在需要時連入。Change 連到三份手冊。Kickoff 指出哪些架構決策尚缺資料，回到 Change 續接，避免兩份手冊互相呼叫。Delivery Planning 與既有 Context 共用 Project Tracking。安裝時檔案完整可用，執行單一任務時只讀命中的部分。

### 哪裡保存什麼

| 資訊 | 優先查閱 | 缺少或有衝突時 |
|---|---|---|
| 產品規則與術語 | 專案原則、Glossary、已確認的需求或 ADR | 把實際行為列作觀察，不能直接升格為產品決策 |
| 模組與狀態所有權 | 專案結構、實際呼叫、寫入路徑和測試 | 以可重現的差異指出文件過時或程式違約，未釐清前保留兩者 |
| 任務狀態與責任人 | 團隊指定的 Issue、看板或計畫檔 | 只有口頭規劃時留在對話。有寫入授權才保存，沒有權限就提供建議差異 |
| 驗收結論 | 對應版本的測試結果、執行紀錄和觀察 | 連結過期、版本不同或缺少必要觀察，保留受影響的未知項 |

例如工程師把 Issue 狀態改成 Done，僅代表追蹤工具發生了狀態變更。主對話仍要找出該版本的驗收觀察。下一個 Session 若只能看見舊摘要，就明示最後可確認的狀態，不能把離線資料當成當前進度。

## 使用者專案中的結構

以 HTTP 預約服務為例，以下為初始方案，假設呼叫者是 API 客戶端。若承諾的是瀏覽器操作，驗收須包含該入口。

```text
src/
├── reservations/
│   ├── create             建立預約的公開操作
│   ├── rules              重疊判定與狀態規則
│   └── store              原子寫入與衝突處理
└── http/
    └── reservations       輸入解析與回應映射
tests/
├── unit/                  區間與狀態規則
└── integration/           真實請求、並發寫入與持久化結果
```

HTTP 入口呼叫建立操作。領域規則不依賴 HTTP。預約模組擁有有效預約的寫入權，儲存層在同一原子操作內防止衝突。只有先查空位再寫入會留下競爭窗口。是否拆檔由實際框架、現有責任及變更成本決定。

既有專案若採 controllers、services、repositories 分層，沿用原路徑完成同一行為即可。Vertical Slice 決定交付內容，不要求搬移目錄。測試依模組和整合邊界歸屬。

### 使用相同需求比較兩種落點

假設既有專案收到「讓合作夥伴也能預約」的要求。原本只有批次匯入。下表的路徑僅供推演。

| 路徑 | 決定 | 理由及核對方式 |
|---|---|---|
| `controllers/reservations` | 新增 HTTP 操作 | 解析輸入，把成功和衝突映射為已約定的回應，保留業務規則的單一來源 |
| `services/reservations` | 沿用或補上建立操作 | 確認誰能預約及哪些狀態有效，避免讓兩個入口各自定義重疊 |
| `jobs/import` | 檢查是否直接寫入 | 若直接寫入，確認它也受保護並保留既有匯入錯誤格式 |
| `repositories/reservations` | 確認資料庫寫入是否具有原子保護 | 同房同時段從兩個入口搶訂，核對兩方收到的結果及最終保存的資料 |
| `tests/integration/` | 補跨入口案例 | 單獨驗 HTTP 無法揭露批次匯入繞過規則的問題 |

如果兩個入口都必經同一個原子操作，可沿用這個邊界。若匯入由另一個服務直接寫資料，單純抽出共用函式仍會漏掉它。此時比較將保護放在共同儲存邊界與收斂所有寫入路徑的成本，記錄能推翻選擇的證據。沒有資料庫或服務拓撲的證據時，只提出條件式方案。

## 設計來源與取捨

| 來源 | 採用方式 |
|---|---|
| pstack [Architect](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/architect/SKILL.md) 與 [Foundational Thinking](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/principle-foundational-thinking/SKILL.md) | 先追蹤使用路徑與狀態擁有者。共用前置要能指出由哪個近期行為消費 |
| pstack [Feature](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/poteto-mode/playbooks/feature.md) 與 [Multi-phase plan](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/poteto-mode/playbooks/multi-phase-plan.md) | 記錄前置、寫入邊界、交付順序和證據。委派與提交遵守 Samsara 的授權，效能驗證由風險決定 |
| [既有設計比較](../../docs/v2/right_sized_implementation_skills_comparison.md) 與 [行為切片](https://github.com/mattpocock/skills/blob/main/skills/engineering/tdd/SKILL.md) | 每輪完成一個能展示的行為。允許 TDD，驗收方法依專案契約選擇 |
| [Right-Sized Implementation](../../docs/v2/right_sized_implementation.md) | 先交付最小可靠範圍。未知決策不預拆成確定任務，也不延後必要安全條件 |
