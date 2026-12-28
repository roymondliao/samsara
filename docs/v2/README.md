# Samsara V2 — 設計討論入口

> 2026-12-25 更新。開發入口見[產品需求](../../changes/2026-12-25_samsara-v2/requirements.md)與[系統設計](../../changes/2026-12-25_samsara-v2/system-design.md)。RSI 精簡日誌與清理細節仍在討論，外部評估策略已移出範圍。

先看 [六項協作原則與一次流程走查](./07-design-baseline.md#人機協作的六項核心原則)，或在 [討論頁看圖例](./html/index.html#shared-understanding)。

**Trust through Verifiable Evidence**　[設計基線](./07-design-baseline.md#trust-through-verifiable-evidence) 採用 Principles × Playbooks × Skills。[C5 實作指引](./components/02-skill-verification.md) 說明如何組合、何時停止與如何驗收。[討論頁第 06 節](./html/index.html#skill-verification) 可直接比較兩次結果。

**Skill as a Tool**　[如何劃分能力與控制載入成本](./07-design-baseline.md#skill-as-a-tool) · [第 03 節組合圖例](./html/index.html#skill-as-a-tool)

## 目前的設計基線

- [已收斂的設計基線](./07-design-baseline.md)：擁有專案理解、外部評估、思考與回顧、模型協作、回推樹、審查、架構與整體流程的現行方向。
- [HTML 圖表與留言](./html/index.html)：保留既有基線。本輪以 RRSI 檢查改善約束，精簡日誌、限制 logs 為 100 MB，區分本地驗證與外部正式評估。
- [未決事項](./90-open-questions.md)：分開列出需討論的選擇與相關功能的實作檢查。
- [元件責任](./06-components.md)與[工作方法詳細候選](./components/01-method-planning.md)：保留責任與方法的研究內容。

已確認的設計逐輪納入基線。最新決策包含記憶最小格式、Claude Code、Codex 原生 Plugin 與 CLI 退役，以及 RSI 憑據和日誌位置。這不表示程式已完成，也不表示所有舊候選已定案。

`00`–`05` 保留既有候選設計。與 `07-design-baseline.md` 相同主題若有衝突，以基線為準。其餘條款與平台敘述仍需逐項確認。外部來源保留查證日期，實作前核對選定宿主。

- [V1 → V2 回推試跑紀錄](./experiments/v1-to-v2-backward-tree.json)：來源快照、候選剪枝與未解缺口。這不是 V2 已實作的證據。

## 既有候選設計的閱讀順序

```
00-canvas-rule.md      約束層 — 先於一切成立，其他文件都受它管
   ↓
01-philosophy.md       理念層 — 公理、太極、減法。不談機制
   ↓
02-method.md           方法層 — 終點回推法。不談實作平台
   ↓
03-system.md           系統層 — V2 自己的 End/Origin、封裝格式、可攜邊界
   ↓
04-skills-subagents.md 執行層 — 執行單位怎麼定義與呼叫
   ↓
05-validation.md       驗證層 — skill 的存活怎麼被判定
   ↓
90-open-questions.md   未決項 — 所有懸而未決的問題集中在此
```

## 內容所有權

一個規格只有一個 owner。`07-design-baseline.md` 擁有本輪已收斂方向，HTML 是其閱讀與討論視圖。其他文件引用基線，不另訂相衝突的現行規則。

`06-components.md` 擁有元件清單、責任邊界與討論順序；`components/` 中的文件擁有各元件的詳細提案；`90-open-questions.md` 統一擁有未決問題。`07-design-baseline.md` 優先擁有本輪已收斂的跨元件方向。以下為既有候選設計的所有權，後續整合時可調整：

| 文件 | 擁有 | 不碰 |
|---|---|---|
| `00-canvas-rule.md` | 空白畫布約束、空白/不空白的層界線、推導方向 | 任何設計內容 |
| `01-philosophy.md` | 公理與其層級提升、陰陽相互滲透的**原則**、物極必反、減法、命名 | 節點規則、樹的形狀 |
| `02-method.md` | End/Origin 定義、雙面節點的**規則**、樹的文法、剪枝、高度、遞迴 | 平台、封裝格式 |
| `03-system.md` | V2 的 End 與 Origin、agent-plugins 封裝約束、可攜層界線 | 單一執行單位的內部設計 |
| `04-skills-subagents.md` | skill 與 subagent 的職責切分、呼叫方式、隔離性 | 上層原則的重述 |
| `05-validation.md` | validation set／baseline 的取得程序、判決規則、重入觸發 | Origin 的定義、skill 的職責切分 |
| `90-open-questions.md` | 全部未決問題與其阻塞對象 | 已決的內容 |

## 分層的判準

要放進哪一層，用一個問題決定：**拿掉這一層，下面幾層還推導得出來嗎？**

- 推導得出來 → 它屬於更下層，往下移。
- 推導不出來 → 它是這一層的必要前提，留著。

這條同樣是公理在文件層的投影，見 [`01-philosophy.md`](./01-philosophy.md)。
