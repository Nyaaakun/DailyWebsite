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
- Windows 工作排程「DailyWebsite Inbox Import」每 5 分鐘檢查一次，把檔案上傳到網站的匯入 API（方式 B）。匯入成功 → 移到 `inbox\processed\`；格式錯誤 → 移到 `inbox\failed\`；網站連不上或維護中 → 留在 inbox，下次排程再試。`processed\` 超過 30 天、`failed\` 超過 90 天的檔案會自動刪除
- 排程也會維護 `inbox\state\acg_items.json`：網站上目前所有 ACG 項目（未結束、日期未定、最近 7 天發售）的 `id`、名稱、日期、狀態、是否已有圖片。每次匯入 ACG 後會更新，每天至少更新一次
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
      "content": "用自己的話整理的內容。段落之間用空行分隔（\\n\\n）。",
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
| `content` | ✔ | 文章內容：用自己的話整理多個來源的事實，不要整段複製或直接翻譯原文 |
| `analysis` | ✔ | 觀點分析 |
| `sources` | ✔ | 至少一個來源，每個需有 `name` 與 `url`；`name` 只寫媒體名稱（例如 `Reuters`、`Yahoo Finance`），不要寫原文標題 |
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
      "image_url": "https://官方宣傳圖.jpg",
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
| `episode` | | 最新集數，數字或文字皆可（例如 `5`、`"12 (完)"`）。只寫這一季的集數，不要寫通算集數；查不到就填 `"?"`，不要加其他說明文字 |
| `synopsis` | | 作品簡介：用自己的話寫，不要複製官方或平台的簡介 |
| `official_url` | | 官方網站 |
| `image_url` | | 宣傳圖網址（主視覺或海報），規則和 ACG 的 `image_url` 一樣：必須是 `https://`、直接指向圖片檔（jpg / png / webp / gif / avif），不能是 svg 或網頁。不符合的話網站只會丟掉圖片，其他資料照常匯入。顯示在追蹤清單、全部作品和作品資訊卡。只要給過一次，之後不用重複給 |
| `premiere_date` | | 首播日期（`YYYY-MM-DD`），用來決定「追蹤清單」的開播季度。沒給的話以第一次匯入的日期推算。只要第一次給過，之後每天不用重複給 |
| `platforms` | | 台灣可觀看平台，`url` 可為 `null` |

**覆蓋規則**：
1. 以 `title` 比對，已存在就覆蓋，不存在就新增。
2. **有提供的欄位才覆蓋，沒提供的欄位保留舊值**。例如第一次給完整資料，之後每天只給 `title` + `episode` 也可以。
3. **要清空某個欄位，就明確送 `null`**，例如 `"official_url": null`。`episode`、`synopsis`、`official_url`、`image_url`、`premiere_date`、`platforms` 都可以這樣清空。
4. `platforms` 有提供時會整組替換。
5. 如果匯入的 `date` 比作品目前的最後更新日期還舊，會略過那部作品，不會蓋掉較新的資料。
6. 「追蹤」和「評分」只能在網站上設定，匯入不會改動。

**顯示規則**（網站自動處理，schedule 不用管）：
- 同一星期欄中，沒出現在最近一次匯入的作品 → 反灰
- 超過 30 天沒更新 → 隱藏（天數可在 `backend\.env` 設定 `ANIME_HIDE_AFTER_DAYS`）

---

## 三之二、動畫補資料格式（type = "anime_info"）

替**已經存在**的作品補上或修正資料（宣傳圖、觀看平台、官網、簡介、首播日），一次可以送很多部。

和每日的 `anime` 匯入不同：**不會**改作品的星期、最後更新日期和集數，所以週期表不會變、追番提醒信也不會因此多列作品。網站上找不到的 `title` 會略過，並寄一封警報列出名稱。

```json
{
  "type": "anime_info",
  "items": [
    {
      "title": "葬送的芙莉蓮 第二季",
      "image_url": "https://官方宣傳圖.jpg",
      "platforms": [
        { "name": "巴哈姆特動畫瘋", "url": "https://ani.gamer.com.tw/..." },
        { "name": "Netflix", "url": "https://www.netflix.com/..." }
      ]
    }
  ]
}
```

| 欄位 | 必填 | 說明 |
|---|---|---|
| `type` | ✔ | 固定 `"anime_info"` |
| `items` | ✔ | 要補資料的作品，最多 1000 部 |
| `title` | ✔ | 必須和網站上的名稱**一字不差**（見 `inbox\state\anime_items.json`） |
| `image_url`、`official_url`、`synopsis`、`premiere_date`、`platforms` | | 規則和 `anime` 格式一樣 |

覆蓋規則和 `anime` 一樣：有給的欄位才改，沒給的保留；送 `null` 會清空。**例外是 `image_url`**：送 `null` 或不合規則的網址都會被忽略，保留原本的圖（補資料只會新增或換圖，不會刪圖）。`platforms` 有給時整組替換（所以要列出**全部**平台，不能只列要補網址的那一個）。不能放 `episode` 或 `date`。

---

## 四、ACG 新品與活動格式（type = "acg"）

每天一個檔案，內容是「**新出現或有變動的項目**」，不用每次重送全部。沒有變動的日子可以不產生檔案。

```json
{
  "type": "acg",
  "date": "2026-12-18",
  "items": [
    {
      "id": "movie-frieren-movie-tw",
      "kind": "movie",
      "region": "tw",
      "title": "劇場版 葬送的芙莉蓮",
      "starts_on": "2027-01-22",
      "ends_on": null,
      "date_note": "",
      "status": "scheduled",
      "location": "",
      "platforms": [],
      "related": "葬送的芙莉蓮",
      "summary": "一兩句說明",
      "url": "https://官方網站",
      "image_url": null,
      "sources": [{ "name": "木棉花", "url": "https://..." }]
    }
  ]
}
```

| 欄位 | 必填 | 說明 |
|---|---|---|
| `type` | ✔ | 固定 `"acg"` |
| `date` | ✔ | 產生資料的日期（`YYYY-MM-DD`），只做紀錄 |
| `items` | ✔ | 項目陣列（上限 500） |
| `id` | ✔ | **固定識別碼**，覆蓋用的 key，不能有空白。格式 `<kind>-<英文或拼音簡稱>-<tw/jp>`，例如 `game-mhwilds-dlc2-jp`。**同一個項目之後每次都要用同一個 id，延期也不能改** |
| `kind` | ✔ | `movie` 電影、`game` 遊戲、`book` 漫畫／輕小說、`event` 展覽活動（含快閃店、聯名咖啡廳）、`concert` 演唱會（動畫歌曲、聲優、虛擬歌手、遊戲音樂會，含 Live Viewing）、`goods` 周邊／一番賞 |
| `title` | ✔ | 名稱（繁體中文；沒有中文名稱用原名） |
| `region` | | `tw`（預設）或 `jp` |
| `starts_on` | | 上映／發售／開始日期 `YYYY-MM-DD`。日期還不確定就給 `null`，並寫 `date_note` |
| `ends_on` | | 活動結束日，單日項目不用給 |
| `sale_on` | | 售票／開放預購日期 `YYYY-MM-DD`（演唱會、活動門票、限量預購）。還不確定就不要給 |
| `sale_note` | | 售票補充（100 字內），例如 `"12:00 拓元售票"`、`"會員預購"` |
| `date_note` | | 日期補充，例如 `"2027 年春"`、`"日期未定"`、`"預購至 1/10"` |
| `status` | | `scheduled`（預設）、`delayed` 延期、`cancelled` 取消 |
| `location` | | 地點（活動、演唱會），例如 `"華山 1914 文創園區"` |
| `platforms` | | 平台（遊戲），例如 `["PS5", "Switch 2", "PC"]` |
| `related` | | 相關的動畫或作品名稱，寫法跟動畫匯入的 `title` 一樣，網站會用它標出「你追蹤的動畫」 |
| `summary` | | 一兩句說明（中文版、限定特典、需預約等） |
| `url` | | 官方網址 |
| `image_url` | | 宣傳圖網址：必須是 `https://`、直接指向圖片檔（jpg / png / webp / gif / avif），不能是 svg 或網頁，檔案不超過 2 MB。不符合的話網站只會丟掉圖片，其他資料照常匯入 |
| `sources` | | 來源 `[{"name","url"}]` |

**覆蓋規則**：
1. 以 `id` 比對，已存在就更新，不存在就新增。
2. 已存在的項目只更新有提供的欄位，沒提供的保留舊值；要清空就送 `null`。
3. 網站**不會自動刪除**項目：取消請送 `"status": "cancelled"`，延期請改 `starts_on` 並送 `"status": "delayed"`。
4. 「追蹤」只能在網站上設定，匯入不會改動。

**顯示規則**（網站自動處理）：
- 有 `ends_on` 的（活動）：結束日過了就移到「過去」。
- 沒有 `ends_on` 的（上映、發售、出版）：發售日之後 7 天內放在「最近 7 天發售・上映」，之後移到「過去」。電影不用另外給下檔日。
- `starts_on` 為 `null` 的放在「日期未定」。
- 有 `sale_on` 而且還沒到的項目，會在列表出現兩次：售票日一次（標「開賣」）、活動日期一次。追蹤的使用者在開賣前一天也會收到提醒。
- 結束超過一年的項目會從資料庫刪除。

---

## 五、可直接貼給 Schedule 的指示範本

> 完成今日資料整理後，請輸出兩個 UTF-8 JSON 檔案到 `C:\Users\hp\Desktop\DailyWebsite\inbox\`：
>
> 1. `news_<今天日期>.json`：`{"type":"news","date":"<今天 YYYY-MM-DD>","international":[5 篇],"tech":[5 篇]}`，每篇包含 `title`、`summary`、`content`（用自己的話整理的內容，段落用空行分隔）、`analysis`（觀點分析）、`sources`（`[{"name","url"}]`，至少一個）。
> 2. `anime_<昨天日期>.json`：`{"type":"anime","date":"<昨天 YYYY-MM-DD>","items":[...]}`，只列出昨天有更新的作品，每部包含 `title`、`episode`、`synopsis`、`official_url`、`image_url`（官方宣傳圖，規則見下方）、`premiere_date`（這一季的首播日期 YYYY-MM-DD；續作如「第二季」請填第二季的首播日）、`platforms`（`[{"name","url"}]`，台灣可觀看平台）。
>
> 規則：
> - 先讀 `C:\Users\hp\Desktop\DailyWebsite\inbox\state\anime_items.json`（週期表上 30 天內有更新的作品）。裡面 `has_synopsis` 為 `true` 的作品已經有簡介，不要再送 `synopsis`；`has_image` 為 `true` 的已經有能顯示的宣傳圖，不要再送 `image_url`。檔案裡沒有的作品是新作品，簡介和宣傳圖都要送。
> - 新聞 `content` 要**用自己的話**整理多個來源的事實，不要整段複製原文，也不要把外文報導直接翻成中文；需要引用原文時只引一兩句，並寫明出自哪個媒體。`summary`、`analysis` 也一樣要自己寫。
> - 新聞來源 `sources` 的 `name` 只寫媒體名稱（例如 `Reuters`、`Yahoo Finance`、`中央社`），不要加原文標題或「via」之類的說明；轉載的文章寫實際刊登的網站名稱。
> - 動畫簡介 `synopsis` 用繁體中文、自己的話寫兩三句，不要複製官方網站或平台上的簡介，也不要劇透。
> - 作品名稱 `title` 必須使用固定寫法（統一使用官方繁體中文名稱，季數固定寫成「第二季」這種格式），同一部作品每次都要一模一樣。
> - 所有網址（`url`、`image_url`、`official_url`）都必須是 `http://` 或 `https://` 開頭的完整網址，沒有網址就填 `null`。
> - 動畫宣傳圖 `image_url`：請找官方主視覺或海報，優先用官方網站或官方社群上的圖。網址必須是 `https://` 開頭、直接指向 jpg / png / webp / gif / avif 圖片檔（不是網頁、不是 svg）。檔案不要超過 2 MB，優先用官網的分享圖（網頁 `og:image`，通常 1200×630）而不是原尺寸主視覺。不要用短網址、圖床轉貼、搜尋引擎快取或來路不明的網站。找不到合適的就不要送這個欄位（送 `null` 會清掉已經有的圖）。
> - 集數 `episode` 只寫這一季的集數（例如 `5`，完結寫 `"12 (完)"`），不要寫通算集數；查不到就填 `"?"`，不要加「集數未確認」之類的文字。
> - 只輸出純 JSON，不要加註解或 Markdown。
> - 格式範例見 `C:\Users\hp\Desktop\DailyWebsite\docs\examples\`。

---

## 六、ACG 新品與活動的 Schedule 指示範本

> 每天整理一次「ACG 新品與活動」，輸出 UTF-8 JSON 檔到 `C:\Users\hp\Desktop\DailyWebsite\inbox\acg_<今天 YYYY-MM-DD>.json`，格式見 `C:\Users\hp\Desktop\DailyWebsite\docs\INGEST_SPEC.md` 第四節。
>
> **收錄範圍**（今天起 90 天內，重大作品可以更遠）
> - 台灣：動畫電影在台上映、遊戲發售（含中文版）、台灣代理的漫畫／輕小說新刊、展覽活動（FF、台北國際動漫節、台北國際電玩展、快閃店、聯名咖啡廳）、演唱會（動畫歌手、聲優、虛擬歌手來台演出、遊戲音樂會、Live Viewing）、周邊與一番賞
> - 日本：只收重要的，例如大型作品的劇場版上映、知名系列新作遊戲發售、Jump Festa / AnimeJapan / Comiket 等大型活動、Animelo Summer Live 等大型演唱會、熱門作品新刊
> - 跟當季熱門動畫有關的項目優先
>
> **步驟**
> 1. 先讀 `C:\Users\hp\Desktop\DailyWebsite\inbox\state\acg_items.json`，裡面是網站上目前所有項目的 `id`、名稱、日期、售票日期（`sale_on`）、狀態、`has_image`（是否已有**實際顯示得出來**的宣傳圖）和 `image_broken`（有圖片網址但顯示不出來，原因寫在 `image_problem`）。檔案不存在就當作還沒有任何項目。
> 2. 上網搜尋最新消息（官方網站、片商、出版社、遊戲公司、活動官網、巴哈姆特 GNN、4Gamers 等）。
> 3. 只輸出**新的項目**，以及**跟之前送過的內容不一樣的項目**（日期改了、延期、取消、公布售票日期、新增地點或平台等），以及**這次找到新宣傳圖**的項目（`has_image` 為 `false` 的舊項目）。沒有任何新項目或變動時，不要產生檔案。
>
> **規則**
> - `id`：已經送過的項目一定要沿用原本的 `id`。新項目用 `<kind>-<英文或拼音簡稱>-<tw|jp>`，只用小寫英數字和 `-`，例如 `movie-chainsawman-reze-tw`。
> - 日期一定要有來源可以查證，**不要猜**。只知道大概時間就 `starts_on: null`，寫在 `date_note`（例如 `"2027 年春"`）。台灣的項目寫台灣的日期，不要寫日本的日期。
> - 延期：改 `starts_on`，並加 `"status": "delayed"`。取消：`"status": "cancelled"`。
> - 展覽活動要給 `starts_on`、`ends_on`、`location`；演唱會要給 `starts_on`、`location`（多天場次加 `ends_on`）；有公布售票或預購日期就給 `sale_on`，時間和售票平台寫在 `sale_note`（有多階段預購時給最近一個還沒到的日期，過了再更新成下一個）；遊戲要給 `platforms`，有中文版就在 `summary` 註明。
> - `related` 寫相關動畫的名稱，寫法跟動畫匯入檔的 `title` 一樣（官方繁體中文名稱，季數寫成「第二季」）。
> - `title`、`summary` 用繁體中文，`summary` 一兩句就好。
> - 宣傳圖 `image_url`：新項目和 `has_image` 為 `false` 的項目（包含 `image_broken` 為 `true` 的），請找官方宣傳圖（主視覺、海報、遊戲 key art、書封），優先用官方網站、官方社群、出版社或片商頁面上的圖。網址必須是 `https://` 開頭、直接指向 jpg / png / webp / gif / avif 圖片檔（不是網頁、不是 svg）。檔案不要超過 2 MB，優先用官網的分享圖（網頁 `og:image`，通常 1200×630）而不是原尺寸主視覺。不要用短網址、圖床轉貼、搜尋引擎快取或來路不明的網站。找不到合適的就填 `null`。已經有圖的項目不用再送 `image_url`。`image_broken` 為 `true` 的項目，原本那張圖網站顯示不出來（例如檔案太大，或官網禁止其他網站引用），請換**另一個網站**或更小的圖。舊項目只換圖時，只要送 `id`、`kind`、`title` 和 `image_url`，其他欄位不送就會保留原本的內容。
> - 每個項目至少一個 `sources`；所有網址都用 `https://` 開頭的完整網址（`http://` 會被自動改成 `https://`），只用官方或知名媒體的網址，不要用短網址或轉址連結，沒有就填 `null`。
> - 只輸出純 JSON，不要加註解或 Markdown。

---

## 七、動畫補資料（anime_info）的指示範本

一次性或偶爾執行即可，不用每天跑。

> 幫網站上已有的動畫補齊宣傳圖、簡介、官方網站和台灣觀看平台網址，輸出 UTF-8 JSON 檔到 `C:\Users\hp\Desktop\DailyWebsite\inbox\anime_info_<今天 YYYY-MM-DD>.json`，格式見 `C:\Users\hp\Desktop\DailyWebsite\docs\INGEST_SPEC.md` 第三之二節。
>
> **步驟**
> 1. 讀 `C:\Users\hp\Desktop\DailyWebsite\inbox\state\anime_items.json`，裡面是週期表上（30 天內有更新）的作品的 `title`、`has_image`（是否已有**實際顯示得出來**的宣傳圖）、`image_broken`（有圖片網址但顯示不出來，原因寫在 `image_problem`）、`has_synopsis`（是否已有簡介）、`has_official_url`，以及每個觀看平台的 `name` 和 `has_url`（是否已有網址）。
> 2. 只處理**缺資料**的作品：`has_image` 為 `false`（包含 `image_broken` 為 `true` 的），或有平台的 `has_url` 為 `false`，或 `has_official_url` 為 `false`，或 `has_synopsis` 為 `false`。資料都齊全的作品不要放進檔案。
> 3. 上網查每部作品缺少的資料：官方宣傳圖、作品簡介、官方網站，以及在台灣各平台上的作品頁面網址。
>
> **規則**
> - `type` 固定 `"anime_info"`，不要放 `date`、`episode`。
> - `title` 必須從 `anime_items.json` **原樣複製**，一個字都不能改，包含空格和「第二季」的寫法。檔案裡沒有的作品不要放。
> - 宣傳圖 `image_url`：找官方主視覺或海報，優先用官方網站或官方社群上的圖。網址必須是 `https://` 開頭、直接指向 jpg / png / webp / gif / avif 圖片檔（不是網頁、不是 svg）。檔案不要超過 2 MB，優先用官網的分享圖（網頁 `og:image`，通常 1200×630）而不是原尺寸主視覺。不要用短網址、圖床轉貼、搜尋引擎快取或來路不明的網站。已經有圖（`has_image` 為 `true`）或找不到合適的圖，就不要放這個欄位。`image_broken` 為 `true` 的作品，原本那張圖網站顯示不出來（例如官網禁止其他網站引用），請換**另一個網站**的圖，不要再用同一個網站。匯入前會再實際測試一次，顯示不出來的圖會被自動拿掉。
> - 觀看平台 `platforms`：只要有放，就要列出這部作品在台灣的**全部**平台（會整組替換），每個平台給 `name` 和 `url`。平台名稱沿用 `anime_items.json` 裡的寫法。`url` 要是該作品在平台上的頁面（例如巴哈姆特動畫瘋的作品頁），不是平台首頁；真的找不到就填 `null`。平台都已經有網址的作品不要放 `platforms`。
> - 官方網站 `official_url`：只補 `has_official_url` 為 `false` 的作品。
> - 簡介 `synopsis`：只補 `has_synopsis` 為 `false` 的作品，用繁體中文、自己的話寫兩三句，不要複製官方網站或平台上的簡介，也不要劇透。已經有簡介的作品不要放這個欄位。
> - 所有網址都用 `https://` 開頭的完整網址，只用官方或知名平台的網址，不要用短網址或轉址連結。
> - 不確定的資料不要猜，寧可不放。
> - 沒有任何要補的作品時，不要產生檔案。
> - 只輸出純 JSON，不要加註解或 Markdown。
