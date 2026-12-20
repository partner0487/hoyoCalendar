const gameColors = {
  原神: "#4CAF50",
  鐵道: "#3F51B5",
  鳴潮: "#E91E63",
  異環: "#7B1FA2",
  絕區零: "#EF6C00",
};

// 日曆事件前的遊戲圖示（與上方篩選按鈕同一組圖）
const gameIcons = {
  原神: "/assets/genshin-64.webp",
  鐵道: "/assets/starrail-64.webp",
  鳴潮: "/assets/wuwa-64.webp",
  異環: "/assets/nte-64.webp",
  絕區零: "/assets/zzz-64.webp",
};

let selectedGames = new Set(Object.keys(gameColors));

// 讀取快取的事件；舊版可能存過 API 的錯誤物件，不是陣列就當作沒有快取
function loadCachedEvents() {
  try {
    const data = JSON.parse(localStorage.getItem("calendarEvents") || "[]");
    return Array.isArray(data) ? data : [];
  } catch {
    return [];
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const calendarEl = document.getElementById("calendar");
  const updateBtn = document.getElementById("updateBtn");

  const allGames = [...document.querySelectorAll("#gameFilter input")].map((cb) => cb.value);
  const savedGames = JSON.parse(localStorage.getItem("selectedGames") || JSON.stringify(allGames));
  // 之前存過篩選的人，新加入的遊戲（例如絕區零）預設要勾選，不能因為舊紀錄裡沒有就被隱藏
  const knownGames = JSON.parse(localStorage.getItem("knownGames") || '["原神","鐵道","鳴潮","異環"]');
  allGames.filter((g) => !knownGames.includes(g)).forEach((g) => savedGames.push(g));
  localStorage.setItem("knownGames", JSON.stringify(allGames));
  localStorage.setItem("selectedGames", JSON.stringify(savedGames));

  selectedGames = new Set(savedGames);

  document.querySelectorAll("#gameFilter input").forEach((cb) => {
    cb.checked = selectedGames.has(cb.value);
  });

  // 窄螢幕（手機）用清單模式，月曆格子太小放不下標題（想看月曆可在手機開電腦版網站）
  const narrowScreen = window.matchMedia("(max-width: 600px)");
  // 只有滑鼠這類能 hover 的裝置才顯示跟隨游標的預覽圖；手機點一下會觸發 mouseenter 卻不會 mouseleave
  const canHover = window.matchMedia("(hover: hover)");
  const viewForScreen = () => (narrowScreen.matches ? "listMonth" : "dayGridMonth");
  // 手機清單依內容長高，避免日曆內部出現小捲軸；桌面月曆維持預設比例
  const heightForScreen = () => (narrowScreen.matches ? "auto" : undefined);

  const calendar = new FullCalendar.Calendar(calendarEl, {
    initialView: viewForScreen(),
    locale: "zh-tw",
    // 全域 bundle 沒有附中文語系檔，按鈕與清單文字要自己翻
    buttonText: { today: "今天" },
    noEventsText: "這個月沒有活動",
    // 活動都是整天的，清單不顯示「全天」時間欄
    displayEventTime: false,
    height: heightForScreen(),
    events: [],
    // 事件內容：遊戲圖示 + 標題（網站上用圖示代替遊戲名；訂閱的日曆裡仍是文字）
    eventContent: function (arg) {
      const game = arg.event.extendedProps.game;
      const wrap = document.createElement("div");
      wrap.className = "event-content";

      if (gameIcons[game]) {
        const icon = document.createElement("img");
        icon.src = gameIcons[game];
        icon.alt = game; // 螢幕閱讀器仍會念出遊戲名
        icon.className = "event-game-icon";
        wrap.appendChild(icon);
      }

      const title = document.createElement("span");
      title.className = "event-title";
      title.textContent = arg.event.title; // 用 textContent，標題不會被當成 HTML
      wrap.appendChild(title);

      return { domNodes: [wrap] };
    },
    eventClick: function (info) {
      const imgUrl = info.event.extendedProps.image;
      // 標題本來就完整顯示，只有附圖片的事件需要點開
      if (!imgUrl) return;
      removeTooltip(info.el);
      // 日曆上靠圖示分辨遊戲，說明則補上遊戲名稱
      showImageModal(`${info.event.extendedProps.game} ${info.event.title}`, imgUrl, info.event.extendedProps.url);
    },
    eventMouseEnter: function (info) {
      const imgUrl = info.event.extendedProps.image;
      if (!imgUrl || !canHover.matches) return;

      // 1. 建立 Tooltip 容器
      const tooltip = document.createElement("div");
      tooltip.id = "imgTooltip";
      tooltip.style.position = "fixed"; // 相對於視窗定位
      tooltip.style.zIndex = "9999";
      tooltip.style.pointerEvents = "none"; // 避免遮擋滑鼠點擊

      const imgNode = document.createElement("img");
      imgNode.src = imgUrl; // 即使 imgUrl 含有惡意代碼，也會被瀏覽器當成純字串處理
      imgNode.style.width = "300px";
      imgNode.style.borderRadius = "10px";
      imgNode.style.boxShadow = "0 0 10px rgba(0,0,0,0.5)";

      tooltip.appendChild(imgNode);
      document.body.appendChild(tooltip);

      function move(e) {
        let left = e.clientX + 15;
        let top = e.clientY + 15;

        // ─── 💡 邊界防禦：如果圖片會衝出右側螢幕，改顯示在滑鼠左邊 ───
        const tooltipWidth = 320; // 圖片寬 300px + 留白 20px
        if (left + tooltipWidth > window.innerWidth) {
          left = e.clientX - tooltipWidth - 15; // 移到滑鼠左邊
        }
        // ────────────────────────────────────────────────────────

        tooltip.style.left = left + "px";
        tooltip.style.top = top + "px";
      }

      // 初始化位置
      move(info.jsEvent);

      // 監聽並將 move 函式綁定在元件上，以便移出時精準卸載
      document.addEventListener("mousemove", move);
      info.el._moveHandler = move;
    },

    eventMouseLeave: function (info) {
      removeTooltip(info.el);
    },
  });

  calendar.render();

  narrowScreen.addEventListener("change", () => {
    calendar.setOption("height", heightForScreen());
    calendar.changeView(viewForScreen());
  });

  function removeTooltip(el) {
    const tooltip = document.getElementById("imgTooltip");
    if (tooltip) tooltip.remove();

    if (el._moveHandler) {
      document.removeEventListener("mousemove", el._moveHandler);
      delete el._moveHandler; // 清理物件屬性
    }
  }

  // 點擊事件時顯示大圖（手機沒有 hover，只能靠點擊看圖）；點大圖前往官方公告，點旁邊空白關閉
  function showImageModal(title, imgUrl, sourceUrl) {
    const modal = document.createElement("div");
    modal.id = "imgModal";

    const box = document.createElement("div");
    box.className = "img-modal-box";

    const img = document.createElement("img");
    img.src = imgUrl;
    img.alt = title;

    const caption = document.createElement("p");
    caption.textContent = title; // 用 textContent，標題不會被當成 HTML

    // 只接受 http(s) 網址，避免 javascript: 之類的連結
    const safeUrl = /^https?:\/\//.test(sourceUrl || "") ? sourceUrl : null;
    if (safeUrl) {
      const link = document.createElement("a");
      link.className = "img-modal-link";
      link.href = safeUrl;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.title = "前往官方公告";
      link.appendChild(img);

      const hint = document.createElement("a");
      hint.className = "img-modal-hint";
      hint.href = safeUrl;
      hint.target = "_blank";
      hint.rel = "noopener noreferrer";
      hint.textContent = "點圖片前往官方公告 ↗";

      box.append(link, caption, hint);
    } else {
      box.append(img, caption);
    }
    modal.appendChild(box);
    document.body.appendChild(modal);

    const close = () => {
      modal.remove();
      document.removeEventListener("keydown", onKey);
    };
    const onKey = (e) => {
      if (e.key === "Escape") close();
    };
    modal.addEventListener("click", close);
    document.addEventListener("keydown", onKey);
  }

  // ─── 活動什麼時候「結束」：到下一次同類活動開始為止（例如深境螺旋到下次深境螺旋） ───
  const FALLBACK_DAYS = 42; // 找不到下一次時，最多維持一個版本的長度

  function eventKind(e) {
    if (e.title.includes("前瞻")) return "preview";
    // 卡池（下半池、異環的版本卡池與新角色卡池）：換下一個卡池或下個版本更新時結束
    if (e.title.includes("下半") || e.title.includes("卡池")) return "banner";
    if (e.type === "version") return "version";
    // 副本類：「混沌回憶•來生泅渡」→「混沌回憶」、「深境螺旋 更新」→「深境螺旋」
    return "dungeon:" + e.title.split(/[•·]/)[0].replace(/\s*更新.*$/, "").trim();
  }

  // 回傳 Set：已經結束（下一次同類活動已開始）的活動
  function findEndedEvents(events) {
    const today = new Date();
    today.setHours(0, 0, 0, 0);

    // 每款遊戲、每種「下一次」的開始日期（排序後用來找下一次）
    const starts = {};
    const add = (key, date) => (starts[key] ||= []).push(date);
    events.forEach((e) => {
      if (e.dates) add(`${e.game}|${eventKind(e)}`, parseLocalDate(e.dates));
    });

    const ended = new Set();
    events.forEach((e) => {
      if (!e.dates) return;
      const start = parseLocalDate(e.dates);
      const kind = eventKind(e);
      // 卡池類：下一個卡池或下個版本更新，哪個先到就在那天結束；其他到下一次同類活動
      const candidates = kind === "banner"
        ? [...(starts[`${e.game}|banner`] || []), ...(starts[`${e.game}|version`] || [])]
        : starts[`${e.game}|${kind}`] || [];
      const later = candidates.filter((d) => d > start);
      const next = later.length ? new Date(Math.min(...later)) : null;
      const end = next || new Date(start.getTime() + FALLBACK_DAYS * 86400000);
      if (end <= today) ended.add(e);
    });
    return ended;
  }

  function renderEvents(events) {
    calendar.removeAllEvents();
    const ended = findEndedEvents(events);

    events
      .filter((e) => selectedGames.has(e.game))
      .forEach((e) => {
        calendar.addEvent({
          // 遊戲由顏色和 eventContent 的圖示表示，標題不重複遊戲名；訂閱的日曆（feed.py）會加上文字
          title: e.title,
          start: e.dates,
          color: gameColors[e.game] || "#2196F3",
          classNames: [e.image && "has-image", e.estimated && "is-estimated", ended.has(e) && "is-ended"].filter(Boolean),
          extendedProps: {
            game: e.game,
            image: e.image,
            url: e.url, // 官方公告網址，點大圖時開啟
          },
        });
      });

    renderUpcoming(events);
  }

  // ─── 「即將到來」卡片：每款勾選的遊戲顯示最近的下一個活動與倒數天數 ───
  const upcomingEl = document.getElementById("upcoming");
  const WEEKDAYS = ["日", "一", "二", "三", "四", "五", "六"];

  // "YYYY-MM-DD" 轉成本地時間當天 0 點（直接 new Date("YYYY-MM-DD") 會被當成 UTC）
  function parseLocalDate(s) {
    const [y, m, d] = s.split("-").map(Number);
    return new Date(y, m - 1, d);
  }

  function countdownText(days) {
    if (days === 0) return "今天";
    if (days === 1) return "明天";
    return `還有 ${days} 天`;
  }

  function renderUpcoming(events) {
    const today = new Date();
    today.setHours(0, 0, 0, 0);

    upcomingEl.replaceChildren();
    for (const game of Object.keys(gameColors)) {
      if (!selectedGames.has(game)) continue;

      // 同一天有多個活動時，優先顯示官方公告的（非預估）
      const next = events
        .filter((e) => e.game === game && e.dates && parseLocalDate(e.dates) >= today)
        .sort((a, b) => a.dates.localeCompare(b.dates) || Number(!!a.estimated) - Number(!!b.estimated))[0];
      if (!next) continue;

      const date = parseLocalDate(next.dates);
      const days = Math.round((date - today) / 86400000);

      const card = document.createElement("button");
      card.type = "button";
      card.className = "upcoming-card";
      card.style.setProperty("--game-color", gameColors[game]);
      card.title = "在月曆上查看";
      card.addEventListener("click", () => calendar.gotoDate(next.dates));

      const head = document.createElement("div");
      head.className = "upcoming-head";
      const icon = document.createElement("img");
      icon.src = gameIcons[game];
      icon.alt = "";
      icon.width = icon.height = 20;
      const name = document.createElement("span");
      name.className = "upcoming-game";
      name.textContent = game;
      const count = document.createElement("span");
      count.className = "upcoming-count" + (days <= 1 ? " is-soon" : "");
      count.textContent = countdownText(days);
      head.append(icon, name, count);

      const title = document.createElement("div");
      title.className = "upcoming-title";
      title.textContent = next.title.replace("（預估）", ""); // 預估改用標籤顯示

      const meta = document.createElement("div");
      meta.className = "upcoming-date";
      meta.textContent = `${date.getMonth() + 1}/${date.getDate()}（${WEEKDAYS[date.getDay()]}）`;
      if (next.estimated) {
        const tag = document.createElement("span");
        tag.className = "upcoming-tag";
        tag.textContent = "預估";
        meta.append(" ", tag);
      }

      card.append(head, title, meta);
      upcomingEl.appendChild(card);
    }
    upcomingEl.hidden = !upcomingEl.childElementCount;
  }

  // 只改按鈕裡的文字 span，保留 SVG 圖示
  const updateText = document.getElementById("updateText");

  // ─── 右下角的黑色小通知 ───
  const loadingToast = document.getElementById("loadingToast");
  const toastText = document.getElementById("toastText");
  const TOAST_DELAY_MS = 400; // 背景自動更新很快就載完時不顯示，避免通知閃一下就消失
  let toastTimer = null;

  // state："loading" 轉圈圈、"done" 打勾、"error" 驚嘆號；完成或失敗的通知幾秒後自動消失
  function showToast(text, state, delay = 0) {
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toastText.textContent = text;
      loadingToast.classList.toggle("is-done", state === "done");
      loadingToast.classList.toggle("is-error", state === "error");
      loadingToast.hidden = false;
      if (state !== "loading") {
        toastTimer = setTimeout(() => (loadingToast.hidden = true), state === "error" ? 3000 : 1500);
      }
    }, delay);
  }

  function hideToast() {
    clearTimeout(toastTimer);
    loadingToast.hidden = true;
  }

  // manual：使用者按「更新資料」時立刻顯示通知，完成後也告訴他已更新
  async function loadCalendarData(url, { manual = false } = {}) {
    showToast("正在更新資料…", "loading", manual ? 0 : TOAST_DELAY_MS);
    updateBtn.disabled = true;
    updateBtn.classList.add("is-loading");
    updateText.textContent = "更新中...";

    let events = [];
    let failed = false;

    try {
      const res = await fetch(url);
      const data = await res.json();
      // API 出錯時回傳的是 {"error": ...}，不能拿來覆蓋快取
      if (!res.ok || !Array.isArray(data)) {
        throw new Error(data && data.error ? data.error : `HTTP ${res.status}`);
      }
      events = data;
      localStorage.setItem("calendarEvents", JSON.stringify(events));
    } catch (e) {
      console.error("抓取失敗，使用本地資料 fallback:", e);
      events = loadCachedEvents();
      failed = true;
    } finally {
      updateBtn.disabled = false;
      updateBtn.classList.remove("is-loading");
      updateText.textContent = "更新資料";
    }

    renderEvents(events);

    if (failed) showToast(events.length ? "更新失敗，先顯示上次載入的資料" : "更新失敗，請稍後再試", "error");
    else if (manual) showToast("資料已更新", "done");
    else hideToast();
  }

  // ─── 開啟網站時的初始化畫面：小動畫至少播完一輪，資料也準備好後才往上滑開 ───
  const initOverlay = document.getElementById("initOverlay");
  const initVideo = document.getElementById("initVideo");
  const INTRO_LOOP_MS = 1600; // 小動畫一輪約 1.6 秒
  const INTRO_MAX_WAIT_MS = 2500; // 影片載入太慢或被擋時，最多為了它等這麼久
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const introPlayed = new Promise((resolve) => {
    if (reduceMotion) {
      initVideo.pause();
      return resolve();
    }
    setTimeout(resolve, INTRO_MAX_WAIT_MS);
    initVideo.addEventListener("playing", () => setTimeout(resolve, INTRO_LOOP_MS), { once: true });
    initVideo.addEventListener("error", resolve, { once: true });
  });

  let overlayDismissed = false;
  function dismissInitOverlay() {
    if (overlayDismissed) return;
    overlayDismissed = true;
    initOverlay.classList.add("is-leaving"); // 往上滑動並淡出
    // 動畫結束後拔除，不影響任何點擊，影片也停止
    setTimeout(() => {
      initVideo.pause();
      initOverlay.remove();
    }, 600); // 對應 CSS transition 的 0.6s
  }
  initOverlay.addEventListener("click", dismissInitOverlay); // 點一下可以略過

  // 1. 先讀取本地快取，日曆馬上畫好
  const saved = loadCachedEvents();
  if (saved.length) renderEvents(saved);

  // 2. 隨後在背景抓取最新資料，更新 localStorage 並重繪日曆
  const firstLoad = loadCalendarData("/api/update");

  // 3. 有快取時小動畫播完一輪就拉開；第一次來的人還要等資料載完（多給日曆 200 毫秒完成排版）
  Promise.all([introPlayed, saved.length ? null : firstLoad.then(() => new Promise((r) => setTimeout(r, 200)))])
    .then(dismissInitOverlay);

  // 更新按鈕事件
  updateBtn.addEventListener("click", () => loadCalendarData("/api/update", { manual: true }));

  // 遊戲過濾器事件
  document.querySelectorAll("#gameFilter input").forEach((checkbox) => {
    checkbox.addEventListener("change", () => {
      selectedGames.clear();

      document.querySelectorAll("#gameFilter input:checked")
        .forEach(cb => selectedGames.add(cb.value));

      renderEvents(loadCachedEvents());

      localStorage.setItem(
        "selectedGames",
        JSON.stringify([...selectedGames])
      );
    });
  });
});

// 註冊 Service Worker：可加到主畫面，沒有網路時也能打開（顯示上次載入的活動）
if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js").catch((err) => console.warn("Service Worker 註冊失敗:", err));
  });
}
