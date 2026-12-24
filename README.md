# Daily

每日新聞與動畫更新網站。資料由 Claude Schedule 產生，網站只負責接收、儲存、呈現。

- 後端：Python / FastAPI / SQLModel / Postgres（Neon；本機開發預設 SQLite）
- 前端：Vue 3 / Vite / TypeScript / Tailwind CSS（RWD、手機底部導覽、亮暗色切換）
- 資料匯入格式：[docs/INGEST_SPEC.md](docs/INGEST_SPEC.md)

## 啟動

```bash
powershell -ExecutionPolicy Bypass -File scripts\start.ps1
```

第一次會自動建立 Python 環境並打包前端。前端程式有修改時加上 `-Rebuild`。
啟動後會列出網址：電腦用 `http://localhost:8000`，手機（同一個 Wi-Fi）用 `http://<電腦IP>:8000`。

- 手機連不上時：Windows 防火牆需允許 Python 的「私人網路」連線（第一次啟動時會跳出詢問視窗）。
- 出門在外也想看：電腦與手機都安裝 Tailscale，用 Tailscale 顯示的 IP 連線即可。
- 手機瀏覽器選「加到主畫面」可像 App 一樣使用。

## 開發模式

```bash
cd backend; .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
cd frontend; npm run dev
```

前端開發伺服器（`http://localhost:5173`）會把 `/api` 轉給後端。

## 設定（backend/.env，皆為選填）

| 變數 | 預設 | 說明 |
|---|---|---|
| `ANIME_HIDE_AFTER_DAYS` | 30 | 動畫超過幾天未更新就隱藏 |
| `INGEST_API_KEY` | （空） | 設定後 POST /api/ingest 需帶 `X-API-Key` |

## 部署到 Vercel

- Vercel 專案的 Root Directory 留空（repo 根目錄），設定由根目錄的 `vercel.json` 提供
- 前端打包到 `frontend/dist`，`/api/*` 由 `api/index.py`（FastAPI）處理
- Vercel 環境變數：`DATABASE_URL`（Postgres，建議用 pooled 連線字串）、`INGEST_API_KEY`（必填，否則匯入 API 一律拒絕）
- Google 登入用的環境變數：`GOOGLE_CLIENT_ID`、`GOOGLE_CLIENT_SECRET`。允許登入的名單存在資料庫（`allowed_email` 表），由管理者在網站的管理頁維護
- 資料用 `POST https://<網站>/api/ingest` 加 `X-API-Key` 匯入，本機 inbox 排程也是走這個 API
- 選填 `SAFE_BROWSING_API_KEY`：每次匯入（新聞、動畫、ACG）都用 Google Safe Browsing 檢查資料裡的所有網址（來源、官網、播放平台、圖片），惡意連結會被移除並寄 warning 警報（Cloud Console 啟用 Safe Browsing API，金鑰限制只能用這個 API）
- 資料庫只有 Vercel 會連：本機的 `backend/.env` 不放 `DATABASE_URL`（沒設時本機開發用 `backend/data/app.db` 的 SQLite）

## Google 登入

整個網站要登入才能看，追蹤清單和評分每個帳號各自分開。管理者由資料庫 `app_user.is_admin` 決定，管理者可以在網站的管理頁加入或移除允許登入的 email。網站不存密碼，只存 Google 帳號的 email、名字、頭像和登入 session（90 天，常用會自動延長）。匯入（`/api/ingest` 與 inbox）不需要登入。

使用者點右上角頭像會進到帳號頁 `/account`（個人資料、登出），再連到各自獨立的訂閱一覽 `/account/subscriptions`、使用說明 `/account/guide`、回報問題 `/account/feedback`、刪除帳號 `/account/delete`。回報問題會寄 `DailyWebsiteFeedback: [問題|建議|其他] <內容開頭>` 給 `ALERT_TO`，信裡附使用者帳號、來源頁面和瀏覽器，每人 24 小時最多 5 次。刪除帳號會立即永久刪除該使用者的 session、追蹤、評分、ACG 追蹤、訂閱、寄信紀錄，並從允許名單移除，同時寄 `DailyWebsiteNotification: 帳號已刪除：<名稱>` 給 `ALERT_TO`；管理者帳號不能自行刪除。

管理者在新聞文章頁、動畫資訊卡（圖片、簡介）和 ACG 卡片（圖片、整個項目）上有紅色「移除」按鈕。移除的內容會記進 `blocked_content` 表，之後匯入會自動略過並寄 warning（`app/blocklist/service.py`），管理頁「已移除的內容」可以解除。新聞保留一年，舊的由 daily-check 刪除。

每頁頁尾在「隱私權政策」旁有「內容來源與著作權」頁 `/copyright`（不用登入），頁內附「著作權與內容移除申請」表單（`takedown_request` 表）：送出後寄 `DailyWebsiteAlert: [copyright] 著作權與內容移除申請：<名稱>` 給 `ALERT_TO`，管理頁列出申請並可標記已處理，管理按鈕上的紅點顯示未處理的移除申請和使用申請件數，網站不會自動移除內容。防濫用：隱藏欄位、同一 IP 每小時 3 次、全站每天 20 次；已處理的申請一年後由 daily-check 刪除。

不在名單上的帳號登入時會自動送出「使用申請」（`access_request` 表），登入頁顯示「申請中」，並寄一封 `DailyWebsiteNotification: 新的使用申請：<名稱>` 給 `ALERT_TO`（同一個帳號重複登入不會重寄）。管理者在管理頁核准後，帳號加入允許名單，並寄 `DailyWebsiteNotification: 你的 Daily 帳號已開通` 給對方；拒絕後對方再登入只會看到沒有權限，不會再通知。待審核申請超過 30 筆時暫停接受新申請。

1. 到 Google Cloud Console 建立專案，設定「OAuth 同意畫面」（外部，只要 `openid`、`email`、`profile`）
2. 建立「OAuth 用戶端 ID」（網頁應用程式），已授權的重新導向 URI 填 `https://<網站網址>/api/auth/callback`（本機測試可再加 `http://localhost:8000/api/auth/callback`）
3. 把 Client ID 和 Client Secret 填進 Vercel 環境變數（本機則是 `backend/.env`），重新部署

## Email 訂閱通知

新聞頁和動畫頁有「訂閱 email」按鈕。資料匯入後，Vercel 會替訂閱者準備最新一天的新聞信（國際、科技各一封，每篇只放摘要、來源和網站全文連結）；動畫只列訂閱者自己追蹤、而且當天有更新的作品，都沒有更新就不寄。每人每天每種最多一封，不會重複。ACG 頁的訂閱是個人提醒：使用者追蹤的項目在開始（或多天活動的最後一天）前一天寄一封，由匯入後和每天 10:00 的 daily-check 檢查。信件由 Google Apps Script 在你的 Gmail 建立成草稿，再由你自己的寄信程式寄出。信件同時有 HTML 排版版本和純文字版本，收件端會自動選擇。

1. 在 Gmail 帳號建立 Apps Script，貼上 `docs/notify_apps_script.gs`；在「專案設定」勾選顯示 `appsscript.json`，內容換成 `docs/notify_appsscript.json`（只要求 `gmail.compose` 權限：能建立草稿，不能讀取或刪除信件）
2. 指令碼屬性：`NOTIFY_SECRET`（必填，一串亂碼）、`SENDER_NAME`（選填，寄件人顯示名稱；不設就用 Gmail 帳號本身的名稱）、`ALERT_TO`（選填，問題警報的收件人；不設就寄給 Apps Script 所屬的 Gmail 帳號）
3. 部署成網頁應用程式（執行身分：我；存取權：所有人）
4. Vercel 環境變數：`APPS_SCRIPT_URL`（部署網址）、`APPS_SCRIPT_SECRET`（同 `NOTIFY_SECRET`）。信裡的網站連結預設用 Vercel 的正式網址，有自訂網域時另設 `PUBLIC_URL`
5. 觸發方式：每次 `POST /api/ingest` 匯入成功後自動準備信件（本機 inbox 排程也是走這個 API）

## 問題警報

程式出問題時呼叫 `app.alerts.service`，會透過同一個 Apps Script 在 Gmail 建立主旨為 `DailyWebsiteAlert: [等級] 內容` 的草稿。收件人是 Apps Script 指令碼屬性 `ALERT_TO`，沒設就是 Apps Script 所屬的 Gmail 帳號本身（email 不存在網站或 repo 裡）。

```python
from app.alerts import service as alerts
alerts.critical("資料庫連線失敗")      # 網站崩潰、產生大量費用、用戶資料安全
alerts.error("新聞匯入失敗", detail="...")  # 部分功能失敗
alerts.warning("Apps Script 回應變慢")  # 不影響運作的例外
```

- 在 `except` 區塊裡呼叫會自動附上 traceback；`report()` 本身不會丟出例外
- 同一個問題（等級 + 內容相同）在冷卻時間內只寄一封：critical 15 分鐘、error 1 小時、warning 24 小時，期間的次數會寫在下一封信裡。紀錄存在 `alert_log` 表，資料庫連不上時改用記憶體判斷
- **critical 會自動進入維護模式**（使用者看到「系統偵測到異常，暫停服務中」），信裡會註明；確認沒問題後到管理頁解除
- 管理頁可以寄測試警報（不受冷卻限制，也不會觸發維護模式）

目前會發出的警報（偵測程式在 `backend/app/monitor.py`）：

| 等級 | 情況 |
|---|---|
| critical（自動維護） | 單一伺服器 1 分鐘內超過 `FLOOD_REQUESTS_PER_MINUTE`（預設 300）個 API 請求 |
| critical | 5 分鐘內 3 次以上資料庫連線錯誤（資料庫掛了，無法寫入維護模式，所以只寄信） |
| critical | 開啟維護模式（手動或金鑰） |
| error | API 發生未處理的錯誤（500），附 traceback |
| error | 匯入、寄信、維護 API 收到錯誤的金鑰（附來源 IP） |
| error | 匯入資料格式錯誤；本機匯入檔不是 JSON 或太大 |
| error | 建立通知信草稿失敗；本機重試 6 次仍失敗 |
| error | 每天 10:00（台灣）還沒有當天的新聞或動畫匯入（Vercel Cron 呼叫 `/api/monitor/daily-check`，需設定 `CRON_SECRET`） |
| warning | Google 登入設定缺漏或驗證失敗、未授權帳號嘗試登入 |
| warning | 匯入時有動畫因日期較舊被略過 |
| warning | 匯入時被 Google Safe Browsing 判定為惡意的連結（已移除）；Safe Browsing 暫時無法使用（照常匯入） |
| warning | 解除維護模式 |

本機排程的問題透過網站的 `POST /api/alerts/report`（`X-API-Key`，只能送 error / warning）回報；本機連不上網站時改由每天的 daily-check 發現。

## 維護模式（緊急停止）

開啟後幾秒內生效（每台伺服器快取 5 秒）：除了管理者，所有 `/api` 請求都回 503，使用者會看到「網站暫停服務中」頁面，恢復後自動跳回；`/api/ingest`、`/api/notify/run` 也會停止，所以本機 inbox 排程的檔案會留在 inbox，解除後下一次排程再上傳。登入（`/api/auth/*`）和開關本身不受影響，管理者可以照常使用網站。開關時會寄一封警報。

- 開關在網站管理頁的「維護模式」
- 緊急停止金鑰 `MAINTENANCE_KEY`（Vercel 與本機 `backend/.env` 設同一個值）：**只能開啟、不能解除**，解除一定要管理者到管理頁操作。外洩的話最多只能讓網站暫停，而且每次開啟都會寄 critical 警報（附來源 IP）
  - 本機：`backend\.venv\Scripts\python.exe scripts\lock_site.py "原因"`，查狀態加 `--status`
  - API：`POST /api/maintenance/lock`，header `X-Maintenance-Key`，body `{"reason": "..."}`

狀態存在資料庫 `site_setting` 表。資料庫讀不到時視為關閉，不會擋住網站。

## 本機 inbox 匯入排程

`scripts\import_inbox.py` 把 `inbox\` 裡的 JSON 逐一上傳到網站的 `POST /api/ingest`，不會直接連資料庫。`backend/.env` 只需要 `PUBLIC_URL`（網站網址）和 `INGEST_API_KEY`（同 Vercel）。

- 匯入成功 → 移到 `processed\`；格式錯誤（422）→ 移到 `failed\`
- 網路不通、伺服器錯誤、維護模式、金鑰錯誤 → 檔案留在 `inbox\`，下一次排程再試
- 寄信失敗時，之後的排程會呼叫 `POST /api/notify/run` 重試，最多 6 次
- `processed\` 超過 30 天、`failed\` 超過 90 天的檔案自動刪除
- 維護 `inbox\state\acg_items.json`（網站上目前的 ACG 項目，給 Claude Schedule 沿用 id），匯入 ACG 後更新、每天至少一次
- inbox 沒檔案而且 ACG 狀態檔還新時不會連網站

```powershell
powershell -ExecutionPolicy Bypass -File scripts\install_import_task.ps1            # 安裝：每 5 分鐘執行一次
powershell -ExecutionPolicy Bypass -File scripts\install_import_task.ps1 -Remove    # 移除
```

紀錄寫在 `inbox\import.log`；伺服器端的匯入紀錄在 `GET /api/ingest/logs`（要帶 `X-API-Key`）。

## 輸入安全

- 資料庫查詢一律用 SQLModel 參數化，沒有字串拼接 SQL；搜尋的 `%`、`_` 會跳脫
- 所有 API 的輸入（`backend/app/inputs.py` 的 `InputModel`）會移除 NUL、控制字元、Unicode 雙向覆寫字元，並有長度上限
- 前端不使用 `v-html`，信件 HTML 一律跳脫；網址只接受 http(s)，ACG 只存 https，並經過 Google Safe Browsing
- 信件主旨和收件人送出前壓成單行，防止標頭注入

## 結構

```
backend/app/
  main.py              入口（API + 提供前端）
  config.py            設定
  auth/                Google 登入、session、每個人的追蹤與評分
  notify/              email 訂閱與通知
  ingest/              匯入：POST API + 匯入紀錄
  modules/news|anime|acg|digest/
frontend/src/
  features.ts          功能註冊表（header / 手機導覽 / 跑馬燈標籤）
  pages/  components/  api/  styles/theme.css
inbox/                 Claude Schedule 放檔案的地方
docs/                  匯入規格與範例
```

## 新增功能

1. 後端 `backend/app/modules/<name>/`（models / schemas / service / router），在 `main.py` 註冊 router
2. 若需要匯入資料，在 `backend/app/ingest/service.py` 的 `HANDLERS` 加一筆
3. 前端新增 page 與 route，在 `frontend/src/features.ts` 加一筆
4. 需要出現在首頁跑馬燈的話，在 `backend/app/modules/digest/router.py` 加 slide
