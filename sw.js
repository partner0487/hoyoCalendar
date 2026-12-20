// Service Worker：讓網站可以「加到主畫面」，並在沒有網路時仍能打開。
// 一律先走網路、失敗才用快取，所以不會讓使用者看到舊版網站。
// 活動資料本來就存在 localStorage，離線時會顯示上次載入的內容。
const CACHE = "hoyo-calendar-v4"; // 檔案清單變動時改版本號，舊快取會在 activate 時清掉

// 離線時打開網站需要的檔案
const CORE = [
  "/",
  "/css/btn.css",
  "/css/calendar.css",
  "/css/footer.css",
  "/css/check.css",
  "/js/loading.js",
  "/js/subscribe.js",
  "/assets/logo-100.webp",
  "/assets/genshin-64.webp",
  "/assets/starrail-64.webp",
  "/assets/wuwa-64.webp",
  "/assets/nte-64.webp",
  "/assets/zzz-64.webp",
  "/loading/loading1.mp4", // 初始化畫面的小動畫
  "https://cdn.jsdelivr.net/npm/fullcalendar@6.1.11/index.global.min.js",
];

self.addEventListener("install", (event) => {
  // 個別加入：其中一個檔案失敗不影響其他檔案，也不會讓安裝失敗
  event.waitUntil(
    caches.open(CACHE).then((cache) =>
      Promise.all(CORE.map((url) => cache.add(url).catch(() => {})))
    )
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  // 清掉舊版本的快取，並立刻接管已開啟的頁面
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;

  const url = new URL(req.url);
  const sameOrigin = url.origin === self.location.origin;
  const isFullCalendar = url.href.startsWith("https://cdn.jsdelivr.net/npm/fullcalendar@");

  // 資料 API 與訂閱連結一定要拿最新的；其他外部資源不經手
  if (sameOrigin && (url.pathname.startsWith("/api/") || url.pathname.endsWith(".ics"))) return;
  if (!sameOrigin && !isFullCalendar) return;

  event.respondWith(
    fetch(req)
      .then((res) => {
        // 只快取完整的 200 回應；影片的分段回應（206）Cache API 不接受
        if (res.status === 200) {
          const copy = res.clone();
          caches.open(CACHE).then((cache) => cache.put(req, copy));
        }
        return res;
      })
      .catch(async () => {
        const cached = await caches.match(req, { ignoreSearch: req.mode === "navigate" });
        if (cached) return cached;
        if (req.mode === "navigate") return (await caches.match("/")) || Response.error();
        return Response.error();
      })
  );
});
