# 二遊更新日曆 (hoyoCalendar)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Vercel](https://img.shields.io/badge/Vercel-Deployed-black?style=flat&logo=vercel)](https://hoyo-calendar.vercel.app)

把 **《原神》、《崩壞：星穹鐵道》、《鳴潮》、《異環》、《絕區零》** 的版本更新、卡池與活動日期，自動整理成一個日曆。
不用登入，就能直接訂閱到 **Google 日曆、Apple 行事曆或 Outlook**，新活動會自動同步過去。

**👉 [https://hoyo-calendar.vercel.app](https://hoyo-calendar.vercel.app)**

![二遊更新日曆主畫面](assets/UI.png)

---

## 功能

### 看日曆
- **五款遊戲一次看**：自動抓取各遊戲官方公告，整理出版本更新、版本前瞻、上下半卡池、深境螺旋、幻想真境劇詩、混沌回憶、末日幻影、虛構敘事、逆境深塔、冥歌海墟、軌外之境、危局強襲戰、式輿防衛戰等日期。
- **開場動畫與更新通知**：開啟網站時會播一段小動畫，資料準備好後畫面往上滑開（點一下可以略過）；按「更新資料」時右下角會顯示進度，完成或失敗都會提示。
- **遊戲篩選**：上方的遊戲按鈕可以只看想關注的遊戲，選擇會記在瀏覽器裡。
- **即將到來**：日曆上方的卡片會顯示每款遊戲的下一個活動和倒數天數，點卡片會跳到那一天。
- **進行中與已結束**：活動會一直維持亮色，直到下一次同類活動開始才淡化（例如深境螺旋到下次深境螺旋、卡池到換下一個卡池），一眼就能看出目前進行中的內容。
- **版本前瞻**：原神、崩壞：星穹鐵道、鳴潮、絕區零會抓取官方的前瞻公告，使用真實日期。官方還沒公告時先用推估日期：多數遊戲為版本更新前 12 天，異環因台服較晚更新，為更新前 14 天。
- **下個版本推算**：官方通常在更新當天才公告新版本，所以網站會依「一個版本約 42 天」推算下個版本更新日。推算的活動有斜紋和「（預估）」標示；官方公告出來後會自動改用真實日期。
- **異環下半卡池**：官方沒有公告新角色卡池的版本，會在版本開始後第 21 天補上「下半卡池」；官方公告後會改顯示角色名稱。
- **活動大圖與官方公告**：滑鼠移到附圖片的活動上會預覽官方大圖，點一下可以放大；再點大圖會在新分頁開啟那則官方公告，點旁邊空白關閉。手機也能用。
- **固定週期玩法**：鳴潮的逆境深塔、冥歌海墟（每 28 天），以及絕區零的式輿防衛戰、危局強襲戰（各 14 天、隔週輪流）依固定週期推算。

### 訂閱到自己的日曆
- **一鍵訂閱**：按「訂閱日曆」→「加入 Google 日曆」或「加入 Apple / Outlook 日曆」即可，不需要登入。
- **自動同步**：加入一次後，新活動會自動出現。更新頻率由日曆 App 決定，Google 日曆大約每 8–24 小時同步一次。
- **每款遊戲分開訂閱**：訂閱的日曆只能有一種顏色，想讓每款遊戲不同顏色，可以分開訂閱。Apple 行事曆會自動套用遊戲顏色；Google 日曆需要在日曆名稱旁的「⋮」選單自行設定一次。
- **附官方公告連結**：訂閱日曆裡的活動附有官方公告網址，Apple 行事曆可以直接點開，Google 日曆顯示在活動說明中。
- **取消很簡單**：在日曆 App 中取消訂閱，所有活動會一併移除。

| 訂閱內容 | 網址 |
|---|---|
| 全部遊戲 | `https://hoyo-calendar.vercel.app/calendar.ics` |
| 原神 | `https://hoyo-calendar.vercel.app/calendar/genshin.ics` |
| 崩壞：星穹鐵道 | `https://hoyo-calendar.vercel.app/calendar/starrail.ics` |
| 鳴潮 | `https://hoyo-calendar.vercel.app/calendar/ww.ics` |
| 異環 | `https://hoyo-calendar.vercel.app/calendar/nte.ics` |
| 絕區零 | `https://hoyo-calendar.vercel.app/calendar/zzz.ics` |

> Google 日曆請用**電腦**加入：手機 App 不支援用網址訂閱，在手機上加入會顯示「日曆不存在」，所以手機版的 Google 按鈕會改成顯示說明。用電腦加入一次後，手機 App 就會自動同步。iPhone 可以直接用「加入 Apple / Outlook 日曆」。

### 手機與離線
- **手機版**：小螢幕會自動切換成清單模式，按鈕與遊戲篩選都排成一行。
- **加到主畫面**：在手機瀏覽器選單選「加到主畫面」，就能像 App 一樣開啟。
- **離線也能開**：沒有網路時會顯示上次載入的活動。

---

## 技術架構

### 前端
- **FullCalendar v6**：月曆（桌面）與清單（手機）顯示。
- **原生 JavaScript（ES Modules）**：活動渲染、遊戲篩選、倒數卡片、開場動畫、更新通知、訂閱視窗。
- **Service Worker + Web App Manifest**：可安裝到主畫面、離線開啟；一律先走網路，不會顯示舊版網站。

### 後端（Vercel Serverless Functions，Python）
- **`/api/update`**：網站使用的活動資料（JSON）。
- **`/calendar.ics`、`/calendar/<遊戲>.ics`**：iCalendar 訂閱檔，可用 `?games=原神,鐵道` 篩選遊戲。
- **爬蟲**：`requests` + `BeautifulSoup4` 解析各遊戲官方公告；五款遊戲同時抓取，整體最多等 8 秒，某個官網卡住時只略過那款遊戲。
- **推算**：`backend/predict.py` 依最新版本推算下個版本與版本前瞻；已抓到官方前瞻公告的版本就不再推估。固定週期的玩法由各遊戲爬蟲從基準日推算。
- **CDN 快取**：成功的回應會在 Vercel CDN 快取 10 分鐘，避免重複抓取官網。
- **部署地區**：函式部署在新加坡（`sin1`），離各遊戲的資料來源都近。

### 專案結構

```
├─ index.html              網站頁面
├─ Privacy.html            隱私權政策
├─ js/
│  ├─ loading.js           日曆、篩選、倒數卡片、開場動畫、更新通知
│  └─ subscribe.js         訂閱日曆視窗
├─ css/                    樣式
├─ assets/                 遊戲圖示、網站圖示、README 截圖
├─ loading/                開場小動畫（loading1.mp4）
├─ sw.js                   Service Worker（離線、加到主畫面）
├─ manifest.webmanifest    App 名稱與圖示
├─ robots.txt / sitemap.xml   給搜尋引擎（Google Search Console）
├─ api/                    Vercel 函式入口
│  ├─ update.py            /api/update
│  └─ subscribe.py         /calendar.ics 訂閱檔
├─ backend/
│  ├─ main.py              同時抓取五款遊戲、合併結果
│  ├─ predict.py           下個版本與版本前瞻推算
│  ├─ feed.py              產生 iCalendar（.ics）
│  └─ scrapers/            各遊戲爬蟲
│     ├─ hoyoverse.py      原神、鐵道、絕區零共用的官網文章 API
│     ├─ genshin.py / starrail.py / zzz.py
│     └─ ww.py / nte.py
└─ vercel.json             路由、部署地區、安全標頭
```

### 本機執行

```bash
pip install -r requirements.txt
python -m backend.main                # 抓取所有遊戲並輸出 events.json
python -m backend.scrapers.starrail   # 單獨測試某款遊戲的爬蟲
```

---

## 隱私權與資安

- **不需登入、不收集個人資料**：網站沒有帳號系統，也沒有 Cookie 或分析追蹤工具。
- **不接觸你的日曆**：訂閱是由你的日曆 App 自己下載公開的活動清單，網站無法讀取或修改你日曆中的任何資料。
- **只存在你的裝置**：活動清單與遊戲篩選只存在瀏覽器本機。
- **安全標頭**：以 `X-Frame-Options`、`Content-Security-Policy: frame-ancestors 'none'` 防止被其他網站嵌入，並設定 `nosniff` 與 `Referrer-Policy`。

詳見 [隱私權政策](https://hoyo-calendar.vercel.app/Privacy.html)。

---

## 貢獻與反饋

歡迎提交 [Issue](https://github.com/partner0487/hoyoCalendar/issues) 或 Pull Request！無論是新增遊戲爬蟲、修正官網改版造成的解析問題，或是介面改善，都很歡迎。

- **開發人員**：夥伴 (partner0487)
- **電子郵件**：[partner0487@gmail.com](mailto:partner0487@gmail.com)
- **GitHub**：[@partner0487](https://github.com/partner0487)

---

## 📄 授權條款

此專案採用 **[MIT 授權條款](LICENSE)** 開源，歡迎自由使用、學習與修改。

本專案為非官方的粉絲工具，與 HoYoverse、庫洛遊戲及《異環》開發商無關；遊戲名稱、圖片與公告內容的權利屬於各自的權利人。
