# Right-Sized Implementation 與 mattpocock/skills 比對

> 日期：2026-10-01
>
> 用途：保留本次討論與來源，供另一個專案接續研究；目前是分析筆記，尚未定案為新的 skill 或強制開發流程。

## 背景與問題

Strategy Automation 的多次實作中，曾出現超出實際需要的狀態、metadata 與狀態檔案，以及將偶發 Chart Symbol 當成 Resume identity 的設計。經過討論後，系統沿用既有 manifest 管理 Symbol 狀態，並保留真正支援一致性與恢復的必要機制。

這些經驗促成了 [Right-Sized Software Implementation](./right_sized_implementation.md)：設計投入應與問題的重要性相稱，設計承諾應與理解程度相稱，並評估整個系統的收益與負擔。

接著的問題是：新 AI session 沒有共同經歷，如何理解「合適」？能否透過抽象概念引導它權衡，而不只是列出過去犯過的錯與禁止事項？本次以 [mattpocock/skills](https://github.com/mattpocock/skills) 的相關內容作為比較對象。

## 查閱範圍與證據限制

比對依據是本次查閱的 GitHub `main` 中相關 `SKILL.md` 與參考文件。下列連結指向可變動的 `main`，未固定 commit；未來若要做可重現的評估，應先保存當時的 commit SHA 與實際採用內容。

本文區分「來源明確提供的機制」與「我們對其適用性的判斷」。這是文件分析，沒有安裝整套 skills 進行對照實驗，也沒有證據證明它能在所有模型或專案中穩定消除過度設計。社群評價本身不作為有效性的證據。

## 比對結論

這份 repo 已提供多個支援設計判斷的工具，包括抽象設計原則、需求對齊、方案比較、漸進規劃、行為驗證與 scope review。它與我們的方向高度相關，但是否採用某個流程、投入多少，以及何時停止，仍需依情境判斷。

| 我們關心的問題 | 來源中的對應機制 | 對本次問題的意義 |
| --- | --- | --- |
| 如何以抽象概念引導新 session？ | [writing-for-agents](https://github.com/mattpocock/skills/blob/main/skills/productivity/writing-for-agents/SKILL.md)：leading words、context pointers、資訊層次 | 用可理解的概念與明確讀取時機，降低重複堆疊規則的需要。 |
| 抽象化是否值得？ | [codebase-design](https://github.com/mattpocock/skills/blob/main/skills/engineering/codebase-design/SKILL.md)：depth、leverage、locality、deletion test | 評估介面負擔及修改集中程度，而非只看 code 長短。 |
| 是否太快接受第一個方案？ | [Design It Twice](https://github.com/mattpocock/skills/blob/main/skills/engineering/codebase-design/DESIGN-IT-TWICE.md)：比較不同介面設計並提出建議 | 讓方案的取捨可見，避免把第一個可行方案當成唯一答案。 |
| 未知是否被過早拆成實作任務？ | [wayfinder](https://github.com/mattpocock/skills/blob/main/skills/engineering/wayfinder/SKILL.md)：destination、fog of war、decision tickets | 允許計畫不完整，隨理解增加再具體化。 |
| 是否實作了尚未需要的能力？ | [tdd](https://github.com/mattpocock/skills/blob/main/skills/engineering/tdd/SKILL.md)：逐個行為切片實作；[code-review](https://github.com/mattpocock/skills/blob/main/skills/engineering/code-review/SKILL.md)：speculative generality 與 scope creep 檢查 | 減少憑想像擴充，並在完成後檢查偏離需求的行為。 |
| 新 session 如何理解先前取捨？ | [domain-modeling](https://github.com/mattpocock/skills/blob/main/skills/engineering/domain-modeling/SKILL.md)：共同術語、具體情境與選擇性的 ADR | 留下概念與決策理由，避免後續 session 重新猜測。 |

## 值得借鏡的判斷方式

### 抽象概念需要能引導可觀察的判斷

`writing-for-agents` 提出的 leading words，是利用模型已理解的概念，例如 tracer bullets 或 fog of war，喚起相關的工作方式。它也重視指引執行過程，而不是要求每次產生相同輸出。這是作者提出的設計方法，不能直接當成普遍有效的實驗結論。[來源](https://github.com/mattpocock/skills/blob/main/skills/productivity/writing-for-agents/SKILL.md)

我們的判斷：只寫「請做合適的實作」仍太模糊。概念需要連到可觀察的問題，例如這項 abstraction 讓誰少理解哪些細節、增加了什麼維護責任，以及什麼證據會改變選擇。

### 抽象化的價值可以從呼叫者與維護者評估

`codebase-design` 以 leverage 表示呼叫者從介面取得的能力，以 locality 表示修改、知識與驗證的集中程度。它的 deletion test 問的是：移除 module 後，複雜度會消失，還是重新散落到多個呼叫者？[來源](https://github.com/mattpocock/skills/blob/main/skills/engineering/codebase-design/SKILL.md)

套用到本次 Symbol export 共用邊界，重點是抽出 module 是否集中真正共用的責任與保證。單純有重複 code，或多增加一層 delegation，都不足以證明設計改善。

### 尚未理解的部分可以暫時保持不完整

`wayfinder` 把範圍內但尚無法精確描述的問題保留為未指定部分，待前置決策釐清後才形成 tickets。它也區分「尚未看清楚」與「不在本次範圍」，並指出小到一個 session 就能清楚處理的工作不需要建立 map。[來源](https://github.com/mattpocock/skills/blob/main/skills/engineering/wayfinder/SKILL.md)

套用到本次 durable 設計，應先確認現有 manifest 可以承擔什麼，再決定是否需要額外儲存機制。尚未理解恢復流程時就拆出 checkpoint、progress log、result.json 等任務，會讓未驗證假設先變成實作承諾。

### 保存決策理由也應控制成本

`domain-modeling` 在決策難以撤回、缺少背景會令人困惑，而且存在真實取捨時才建議 ADR。其格式可以只用一個段落記錄背景、決定與原因，其他區段按價值增加。[來源：domain-modeling](https://github.com/mattpocock/skills/blob/main/skills/engineering/domain-modeling/SKILL.md)、[ADR format](https://github.com/mattpocock/skills/blob/main/skills/engineering/domain-modeling/ADR-FORMAT.md)

這能幫助新的 session 理解固定 retry policy 等選擇。真正需要傳遞的是當時的目的與理由，以及可能需要重新考慮的條件；不必為每個局部選擇建立完整文件。

## 尚未被完全解決的部分

### 符合 spec 不等於 spec 本身合適

`code-review` 分別檢查 coding standards 與 spec，包括缺漏需求、錯誤實作及未要求的行為，也把推測性的抽象列為 code smell；它明確將 smell 視為需要判斷的啟發式，而非一律違規。[來源](https://github.com/mattpocock/skills/blob/main/skills/engineering/code-review/SKILL.md)

我們的判斷：如果 spec 已要求多份不必要的狀態檔，忠實實作仍可能得到過度設計的系統。這個 review 可以發現偏離，卻不足以單獨證明需求與方案投入相稱。對 spec 與 plan 本身的權衡仍然重要。

### 流程的強度也需要選擇

`grilling` 要求逐步處理設計樹的分支並取得使用者確認；`tdd` 要求先確認測試邊界；Design It Twice 則採多個 agent 產生不同介面方案。[來源：grilling](https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md)、[tdd](https://github.com/mattpocock/skills/blob/main/skills/engineering/tdd/SKILL.md)、[Design It Twice](https://github.com/mattpocock/skills/blob/main/skills/engineering/codebase-design/DESIGN-IT-TWICE.md)

我們的判斷：這些流程能支援重要設計，但套用到每個小修正，可能增加不相稱的訪談、等待與協調成本。Repo 中已有適用範圍與部分停止條件；實際選擇哪個 skill、何時使用，仍需校準。

### 原則仍需放回使用情境

例如 `codebase-design` 以是否有實際變化作為引入 seam 的依據，是防止推測性擴充的有用提醒。[來源](https://github.com/mattpocock/skills/blob/main/skills/engineering/codebase-design/SKILL.md)

我們的判斷：這類原則不宜只轉成數量門檻。即使只有一個 production implementation，隔離重要 policy、提供驗證方式或限制變更影響，也可能值得；反過來，多個相似 implementation 也未必代表同一種責任。

## 在另一個專案可接續討論的問題

以下是待研究方向，尚未決定要建立新的 skill、修改既有 skills，或採用完整流程：

1. **指引放在哪裡？** 合適性原則適合常駐於 agent instructions，還是遇到重要取捨時才讀取的 skill／reference？如何兼顧可見性與 context 成本？
2. **如何辨認需要權衡的時機？** 新增 persisted state、public contract、abstraction 或 recovery behavior 可能是訊號，但應如何避免每個小改動都啟動完整設計流程？
3. **如何校準新 session？** 目的、失敗代價、系統邊界與決策理由，哪些能自行查證，哪些需要人補充？
4. **如何審視 plan 本身？** 除了 implementation 是否符合 spec，如何及早發現 spec 中投入與收益不相稱的設計？
5. **如何驗證效果？** 可比較沒有額外引導、只有抽象原則、以及原則搭配選定 skills 的工作結果；觀察需求完成、必要風險、操作與維護負擔，而非只計算檔案或 code 行數。
6. **如何避免規範再次過度貼合案例？** 使用不同領域與規模的任務，也包含確實需要額外保護的案例，檢查是否只是把過度設計換成保護不足。

目前的工作假設是：我們的筆記提供投入、承諾與停止時機的權衡方向；這份 repo 提供將判斷落實為設計比較、漸進規劃、驗證與 review 的工具。這個互補關係值得在新專案中驗證，不能先當成已證實的結論。
