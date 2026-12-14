# Daily

每日新聞與動畫更新網站。資料由 Claude Schedule 產生，網站只負責接收、儲存、呈現。

- 後端：Python / FastAPI / SQLModel / SQLite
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
| `INBOX_POLL_SECONDS` | 10 | inbox 檢查間隔 |
| `INGEST_API_KEY` | （空） | 設定後 POST /api/ingest 需帶 `X-API-Key` |

## 部署到 Vercel

- Vercel 專案的 Root Directory 留空（repo 根目錄），設定由根目錄的 `vercel.json` 提供
- 前端打包到 `frontend/dist`，`/api/*` 由 `api/index.py`（FastAPI）處理
- Vercel 環境變數：`DATABASE_URL`（Postgres，建議用 pooled 連線字串）、`INGEST_API_KEY`（必填，否則匯入 API 一律拒絕）
- Google 登入用的環境變數：`GOOGLE_CLIENT_ID`、`GOOGLE_CLIENT_SECRET`。允許登入的名單存在資料庫（`allowed_email` 表），由管理者在網站的管理頁維護
- Vercel 上沒有 inbox：資料用 `POST https://<網站>/api/ingest` 加 `X-API-Key` 匯入，或用下方的本機 inbox 匯入排程
- 把本機 SQLite 資料搬到 Postgres：在 `backend/.env` 設好 `DATABASE_URL` 後執行 `backend\.venv\Scripts\python.exe scripts\migrate_to_postgres.py`

## Google 登入

整個網站要登入才能看，追蹤清單和評分每個帳號各自分開。管理者由資料庫 `app_user.is_admin` 決定，管理者可以在網站的管理頁加入或移除允許登入的 email。網站不存密碼，只存 Google 帳號的 email、名字、頭像和登入 session（90 天，常用會自動延長）。匯入（`/api/ingest` 與 inbox）不需要登入。

1. 到 Google Cloud Console 建立專案，設定「OAuth 同意畫面」（外部，只要 `openid`、`email`、`profile`）
2. 建立「OAuth 用戶端 ID」（網頁應用程式），已授權的重新導向 URI 填 `https://<網站網址>/api/auth/callback`（本機測試可再加 `http://localhost:8000/api/auth/callback`）
3. 把 Client ID 和 Client Secret 填進 Vercel 環境變數（本機則是 `backend/.env`），重新部署

## 本機 inbox 匯入排程（不需要開網站）

`scripts\import_inbox.py` 只做一件事：把 `inbox\` 裡的 JSON 匯入 `backend/.env` 的 `DATABASE_URL`（Neon），成功移到 `processed\`、失敗移到 `failed\`。inbox 沒檔案時不會連資料庫。

```powershell
powershell -ExecutionPolicy Bypass -File scripts\install_import_task.ps1            # 安裝：每 5 分鐘執行一次
powershell -ExecutionPolicy Bypass -File scripts\install_import_task.ps1 -Remove    # 移除
```

紀錄寫在 `inbox\import.log`。不要同時開著本機網站（`start.ps1`），兩者都會讀 inbox。

## 結構

```
backend/app/
  main.py              入口（API + 提供前端）
  config.py            設定
  auth/                Google 登入、session、每個人的追蹤與評分
  ingest/              匯入：inbox 監看 + POST API + 匯入紀錄
  modules/news|anime|digest/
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
