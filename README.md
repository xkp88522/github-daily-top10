# GitHub 每日熱門 Top 10（GitHub Pages ＋ 官方 LINE 推播）

每天台灣時間 **08:30** 自動抓取 GitHub Trending Top 10，產生手機／電腦皆好閱讀的網頁，並發送 **1 則** LINE 連結通知（每月僅消耗約 30 則免費推播額度）。

---

## 上線設定 4 步驟

### 步驟 1：建立 GitHub Repository 並上傳本資料夾
1. 到 GitHub 新增一個 Repo（例如 `github-daily-top10`，建議設為 **Public** 即可免費使用 GitHub Pages 與無限次 GitHub Actions）。
2. 把本資料夾（`6. GitHub每日熱門追蹤` 內所有檔案與 `.github` 隱藏資料夾）推上該 Repo 的 `main` 分支。

### 步驟 2：開啟 GitHub Pages
1. 進入 Repo 的 **Settings → Pages**。
2. **Build and deployment → Source** 選 **Deploy from a branch**。
3. **Branch** 選 **`main`**，資料夾選 **`/docs`**，按 **Save**。
4. 約 1 分鐘後即可獲得固定網址：`https://<您的帳號>.github.io/<Repo名稱>/`（手機可加入主畫面）。

### 步驟 3：設定 GitHub Secrets（密鑰安全不外洩）
進入 Repo 的 **Settings → Secrets and variables → Actions → New repository secret**，依序新增以下 3 個（皆可選填，但 LINE 與 Gemini 建議填上）：

| Secret 名稱 | 說明 | 取得方式 |
| :--- | :--- | :--- |
| `GEMINI_API_KEY` | 免費將 Top 10 翻譯整理成繁體中文摘要 | Google AI Studio 免費申請一組 API Key（不填也能跑，會改顯示英文原簡介） |
| `LINE_CHANNEL_ACCESS_TOKEN` | 官方 LINE 發送推播用 Token | LINE Developers Console → Messaging API → Channel access token (long-lived) |
| `LINE_USER_ID` | 接收推播的「您本人」LINE User ID | LINE Developers Console → Basic settings → Your user ID（`U...` 開頭） |

> 並確認 Repo 的 **Settings → Actions → General → Workflow permissions** 勾選 **Read and write permissions**，讓 Actions 能每天自動存檔更新。

### 步驟 4：立即手動測試一次
1. 進入 Repo 的 **Actions → Daily GitHub Trending Top 10**。
2. 點右側 **Run workflow** 按鈕。
3. 跑完後約 30 秒，您的手機 LINE 就會收到今日 Top 3 精選與網頁連結，打開網頁即可看到完整 10 名與歷史日期切換！
