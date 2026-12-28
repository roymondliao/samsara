# 訂閱測試登入

只有使用者本人可操作。這是待人工驗證的開發工具。目前沒有經驗證的宿主映像或安全授權轉接，真實模型試驗保持關閉。無憑證測試不需要登入。

1. 準備已審查且本地可用的固定 CLI 映像，使用非 root UID 10001，可寫的空白 /auth 由該使用者持有。不得包含金鑰、外部設定或預裝技能。以完整 image@sha256 摘要指定。映像與版本需另驗證。
2. 在自己的終端從 repo 根目錄執行 `source .venv/bin/activate`。Claude Code 用 `uv run -m tools.verification.login login claude p-01 --image "$CLAUDE_IMAGE"`，Codex 用 `uv run -m tools.verification.login login codex p-02 --image "$CODEX_IMAGE"`。各自使用匿名 profile。命令會建立該世代專用的 Docker volume，原生設定僅掛給登入和狀態檢查容器。不要手動掛給試驗容器。
3. 在本機瀏覽器完成 OAuth 與必要的多因素驗證。回到終端逐一核對原生狀態、帳號、組織和訂閱，無法確認就拒絕。不要提供驗證碼、回呼網址、登入輸出或畫面。確認後僅進入 preflight_pending。獨立檢查未完成前不得使用真實訂閱。
4. 登出與移除時先到提供者撤銷授權，再執行 `uv run -m tools.verification.login remove claude p-01` 或 `uv run -m tools.verification.login remove codex p-02`。只移除該次登入的專用 volume 和本機確認紀錄。中斷時先核對該 profile 的殘留，禁止廣泛清理。變更身分或授權失效須重新登入。

本機確認檔放在 ~/.local/state/samsara-login，與憑證分開。終端確認依賴可信本機操作者，無法證明終端背後的人身分。程式提供的試驗檢查介面目前只用於替身，不能把手填狀態當成真實驗證。
