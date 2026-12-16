# 資料匯入規格（給 Claude Schedule 使用）

網站不抓任何資料，全部由 Claude Schedule 產生後交給網站。
每種資料一個 JSON 檔，檔案內的 `"type"` 欄位決定是新聞還是動畫。

---

## 一、交付方式

### 方式 A（推薦）：寫入 inbox 資料夾

把 JSON 檔寫到：

```
C:\Users\hp\Desktop\DailyWebsite\inbox\
```

- 檔名建議：`news_2026-09-30.json`、`anime_2026-09-29.json`（檔名只要以 `.json` 結尾即可，內容才是判斷依據）
- 編碼：**UTF-8**
- Windows 工作排程「DailyWebsite Inbox Import」每 5 分鐘檢查一次，把檔案上傳到網站的匯入 API（方式 B）。匯入成功 → 移到 `inbox\processed\`；格式錯誤 → 移到 `inbox\failed\`；網站連不上或維護中 → 留在 inbox，下次排程再試
- 電腦關機時放進來的檔案，開機後下一次排程會自動補匯入
- （選用）若擔心檔案寫到一半被讀取，可以先寫成 `xxx.json.tmp`，寫完再改名為 `xxx.json`

### 方式 B：HTTP POST

```bash
curl -X POST https://<網站>/api/ingest -H "X-API-Key: <key>" -H "Content-Type: application/json; charset=utf-8" --data-binary @news_2026-09-30.json
```

- 成功回傳 `{"status":"ok","type":"news","count":10,"notify":{...}}`，並自動準備訂閱者的信件
- 格式錯誤回傳 HTTP 422，內容會指出哪個欄位有問題
- 金鑰錯誤回傳 401；維護模式中回傳 503

### 匯入紀錄

`GET https://<網站>/api/ingest/logs`（同樣要帶 `X-API-Key`）可看到最近的匯入結果與錯誤訊息。

---

## 二、新聞格式（type = "news"）

每天一個檔案，包含國際新聞與科技新聞各 5 篇。

```json
{
  "type": "news",
  "date": "2026-09-30",
  "international": [
    {
      "title": "文章標題",
      "summary": "一句話摘要（選填）",
      "content": "完整內容。段落之間用空行分隔（\\n\\n）。",
      "analysis": "觀點分析。段落之間用空行分隔。",
      "sources": [
        { "name": "Reuters", "url": "https://www.reuters.com/..." }
      ],
      "image_url": "https://...（選填，首頁跑馬燈會使用）"
    }
  ],
  "tech": [ ... 同上格式，5 篇 ... ]
}
```

| 欄位 | 必填 | 說明 |
|---|---|---|
| `type` | ✔ | 固定 `"news"` |
| `date` | ✔ | 新聞日期，格式 `YYYY-MM-DD` |
| `international` / `tech` | ✔ | 文章陣列，各 5 篇（上限 10），順序即顯示順序 |
| `title` | ✔ | 標題 |
| `content` | ✔ | 完整文章內容 |
| `analysis` | ✔ | 觀點分析 |
| `sources` | ✔ | 至少一個來源，每個需有 `name` 與 `url` |
| `summary` | | 摘要，顯示在內頁標題下方 |
| `image_url` | | 圖片網址 |

**覆蓋規則**：同一個 `date` 重新匯入時，該日的新聞會**整批替換**。所以重跑 schedule 不會產生重複文章。

---

## 三、動畫格式（type = "anime"）

每天一個檔案，內容為「**`date` 那一天有更新的作品**」（通常是前一天）。

```json
{
  "type": "anime",
  "date": "2026-09-29",
  "items": [
    {
      "title": "葬送的芙莉蓮 第二季",
      "episode": 5,
      "synopsis": "作品簡介",
      "official_url": "https://官方網站",
      "premiere_date": "2026-01-10",
      "platforms": [
        { "name": "巴哈姆特動畫瘋", "url": "https://ani.gamer.com.tw/..." },
        { "name": "Netflix", "url": null }
      ]
    }
  ]
}
```

| 欄位 | 必填 | 說明 |
|---|---|---|
| `type` | ✔ | 固定 `"anime"` |
| `date` | ✔ | 這些作品的**更新日期**（`YYYY-MM-DD`），決定作品放在週期表的哪一欄（星期幾） |
| `items` | ✔ | 當天更新的作品陣列 |
| `title` | ✔ | 作品名稱，**覆蓋用的 key，寫法必須每次一致** |
| `episode` | | 最新集數，數字或文字皆可（例如 `5`、`"12 (完)"`） |
| `synopsis` | | 作品簡介 |
| `official_url` | | 官方網站 |
| `premiere_date` | | 首播日期（`YYYY-MM-DD`），用來決定「追蹤清單」的開播季度。沒給的話以第一次匯入的日期推算。只要第一次給過，之後每天不用重複給 |
| `platforms` | | 台灣可觀看平台，`url` 可為 `null` |

**覆蓋規則**：
1. 以 `title` 比對，已存在就覆蓋，不存在就新增。
2. **有提供的欄位才覆蓋，沒提供的欄位保留舊值**。例如第一次給完整資料，之後每天只給 `title` + `episode` 也可以。
3. **要清空某個欄位，就明確送 `null`**，例如 `"official_url": null`。`episode`、`synopsis`、`official_url`、`premiere_date`、`platforms` 都可以這樣清空。
4. `platforms` 有提供時會整組替換。
5. 如果匯入的 `date` 比作品目前的最後更新日期還舊，會略過那部作品，不會蓋掉較新的資料。
6. 「追蹤」和「評分」只能在網站上設定，匯入不會改動。

**顯示規則**（網站自動處理，schedule 不用管）：
- 同一星期欄中，沒出現在最近一次匯入的作品 → 反灰
- 超過 30 天沒更新 → 隱藏（天數可在 `backend\.env` 設定 `ANIME_HIDE_AFTER_DAYS`）

---

## 四、可直接貼給 Schedule 的指示範本

> 完成今日資料整理後，請輸出兩個 UTF-8 JSON 檔案到 `C:\Users\hp\Desktop\DailyWebsite\inbox\`：
>
> 1. `news_<今天日期>.json`：`{"type":"news","date":"<今天 YYYY-MM-DD>","international":[5 篇],"tech":[5 篇]}`，每篇包含 `title`、`summary`、`content`（完整內容，段落用空行分隔）、`analysis`（觀點分析）、`sources`（`[{"name","url"}]`，至少一個）。
> 2. `anime_<昨天日期>.json`：`{"type":"anime","date":"<昨天 YYYY-MM-DD>","items":[...]}`，只列出昨天有更新的作品，每部包含 `title`、`episode`、`synopsis`、`official_url`、`premiere_date`（這一季的首播日期 YYYY-MM-DD；續作如「第二季」請填第二季的首播日）、`platforms`（`[{"name","url"}]`，台灣可觀看平台）。
>
> 規則：
> - 作品名稱 `title` 必須使用固定寫法（統一使用官方繁體中文名稱，季數固定寫成「第二季」這種格式），同一部作品每次都要一模一樣。
> - 所有網址（`url`、`image_url`、`official_url`）都必須是 `http://` 或 `https://` 開頭的完整網址，沒有網址就填 `null`。
> - 只輸出純 JSON，不要加註解或 Markdown。
> - 格式範例見 `C:\Users\hp\Desktop\DailyWebsite\docs\examples\`。
