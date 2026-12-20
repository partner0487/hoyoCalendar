// 「訂閱日曆」視窗：產生 /calendar.ics 訂閱網址，讓 Google、Apple、Outlook 日曆自動同步活動。
// 不需要登入，網站也不會接觸到使用者的日曆。
const FEED_PATH = "/calendar.ics";
const ALL_GAMES = ["原神", "鐵道", "鳴潮", "異環", "絕區零"];

// 每款遊戲分開訂閱：訂閱日曆只能有一種顏色，分開訂閱才能各自上色。
// 用不同路徑（不是 ?games= 參數），Google 才不會把它們當成同一個日曆。
const GAME_FEEDS = {
  原神: { path: "/calendar/genshin.ics", icon: "/assets/genshin-64.webp", color: "#4CAF50" },
  鐵道: { path: "/calendar/starrail.ics", icon: "/assets/starrail-64.webp", color: "#3F51B5" },
  鳴潮: { path: "/calendar/ww.ics", icon: "/assets/wuwa-64.webp", color: "#E91E63" },
  異環: { path: "/calendar/nte.ics", icon: "/assets/nte-64.webp", color: "#7B1FA2" },
  絕區零: { path: "/calendar/zzz.ics", icon: "/assets/zzz-64.webp", color: "#EF6C00" },
};

// 手機（Google 日曆在手機上只能開 App，無法用網址訂閱）
const onPhone = /Android|iPhone|iPod|iPad/i.test(navigator.userAgent) ||
  (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1); // iPadOS 會偽裝成 Mac

const toWebcal = (url) => url.replace(/^https?:/, "webcal:");
// Google 一鍵加入：cid 要給 webcal:// 網址（給 https:// 會直接顯示「無法新增日曆」）
const googleAddLink = (url) => "https://calendar.google.com/calendar/render?cid=" + encodeURIComponent(toWebcal(url));

function selectedGames() {
  return [...document.querySelectorAll("#gameFilter input:checked")].map((cb) => cb.value);
}

// 全部勾選時不帶參數，網址比較短；否則只訂閱勾選的遊戲
function feedUrl(games) {
  const url = new URL(FEED_PATH, location.origin);
  if (games.length && games.length < ALL_GAMES.length) url.searchParams.set("games", games.join(","));
  return url.href;
}

function el(tag, props = {}, children = []) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

function openSubscribeModal() {
  const games = selectedGames();
  const httpsUrl = feedUrl(games);
  const webcalUrl = toWebcal(httpsUrl);
  const googleOneClick = googleAddLink(httpsUrl);
  // 備用：Google 日曆的「加入日曆網址」頁面，讓使用者自己貼上網址
  const googleAddByUrl = "https://calendar.google.com/calendar/u/0/r/settings/addbyurl";

  const close = () => {
    modal.remove();
    document.removeEventListener("keydown", onKey);
    document.getElementById("subscribeBtn").focus();
  };
  const onKey = (e) => {
    if (e.key === "Escape") close();
  };

  const closeBtn = el("button", { type: "button", className: "sub-close", ariaLabel: "關閉", textContent: "×" });
  closeBtn.addEventListener("click", close);

  const body = [];
  if (!games.length) {
    body.push(el("p", { className: "sub-warn", textContent: "請先在上方勾選至少一款遊戲。" }));
  } else {
    const urlInput = el("input", { className: "sub-url", type: "text", value: httpsUrl, readOnly: true });
    urlInput.addEventListener("focus", () => urlInput.select());

    const copyBtn = el("button", { type: "button", className: "sub-btn sub-copy", textContent: "複製連結" });
    copyBtn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(httpsUrl);
        copyBtn.textContent = "已複製！";
      } catch {
        // 不支援剪貼簿 API 時，選取文字讓使用者自己複製
        urlInput.focus();
        copyBtn.textContent = "請手動複製";
      }
      setTimeout(() => (copyBtn.textContent = "複製連結"), 2000);
    });

    const googleHint = el("p", { className: "sub-hint" }, [
      "Google 日曆請用電腦操作（手機 App 不支援用網址訂閱），加入後手機 App 會自動同步。",
    ]);

    const googleBtn = el("a", {
      className: "sub-btn sub-google",
      href: googleOneClick,
      target: "_blank",
      rel: "noopener noreferrer",
      textContent: onPhone ? "加入 Google 日曆（請用電腦）" : "加入 Google 日曆",
    });

    // 手機點 Google 連結會開啟 Google 日曆 App，App 不支援用網址訂閱，只會顯示「日曆不存在」，
    // 所以改成直接說明要用電腦加入
    const guardGoogleOnPhone = (link) => {
      if (!onPhone) return;
      link.addEventListener("click", (e) => {
        e.preventDefault();
        googleHint.textContent =
          "Google 日曆的手機 App 不支援用網址訂閱，在手機上加入會顯示「日曆不存在」。" +
          "請用電腦開啟這個網站，按「加入 Google 日曆」；加入一次後，手機 App 就會自動同步。";
        googleHint.classList.add("is-warn");
        googleHint.scrollIntoView({ block: "nearest", behavior: "smooth" });
      });
    };
    guardGoogleOnPhone(googleBtn);

    // 一鍵加入失敗時的備用方式：複製網址並開啟「加入日曆網址」頁面
    const fallbackLink = el("button", { type: "button", className: "sub-fallback", textContent: "加不進去？改用貼上網址的方式" });
    if (!onPhone) googleHint.append(" ", fallbackLink); // 手機上「加入日曆網址」頁面一樣會跳到 App，不顯示
    fallbackLink.addEventListener("click", () => {
      // 先發出複製（此時頁面還有焦點），再同步開新分頁，避免被瀏覽器當成彈出視窗擋掉
      const copied = navigator.clipboard?.writeText(httpsUrl) ?? Promise.reject();
      window.open(googleAddByUrl, "_blank", "noopener");
      copied.then(
        () => {
          googleHint.textContent = "✓ 網址已複製！請在剛開啟的 Google 日曆頁面貼上網址，再按「新增日曆」。";
          googleHint.classList.add("is-done");
        },
        () => {
          googleHint.textContent = "請複製下方的網址，貼到剛開啟的 Google 日曆頁面，再按「新增日曆」。";
          urlInput.focus();
        }
      );
    });

    // 每款遊戲一列：遊戲圖示 + 名稱 + Google / Apple 一鍵加入
    const perGameRows = games.map((game) => {
      const feed = GAME_FEEDS[game];
      const url = new URL(feed.path, location.origin).href;
      const googleMini = el("a", { className: "sub-mini sub-google", href: googleAddLink(url), target: "_blank", rel: "noopener noreferrer", textContent: "Google" });
      guardGoogleOnPhone(googleMini);
      return el("div", { className: "sub-game-row" }, [
        el("img", { src: feed.icon, alt: "", width: 24, height: 24 }),
        el("span", { className: "sub-game-name", textContent: game }),
        googleMini,
        el("a", { className: "sub-mini sub-apple", href: toWebcal(url), textContent: "Apple / Outlook" }),
      ]);
    });
    perGameRows.forEach((row, i) => row.style.setProperty("--game-color", GAME_FEEDS[games[i]].color));

    body.push(
      el("p", { className: "sub-section", textContent: "全部合在一個日曆（單一顏色）" }),
      el("p", { className: "sub-games", textContent: `包含：${games.join("、")}（依上方勾選的遊戲）` }),
      el("div", { className: "sub-actions" }, [
        googleBtn,
        el("a", { className: "sub-btn sub-apple", href: webcalUrl, textContent: "加入 Apple / Outlook 日曆" }),
      ]),
      googleHint,
      el("p", { className: "sub-section", textContent: "或每款遊戲分開訂閱（可各自設定顏色）" }),
      el("div", { className: "sub-game-list" }, perGameRows),
      el("p", {
        className: "sub-note sub-note-tight",
        textContent: "Apple 行事曆會自動套用遊戲顏色；Google 日曆請在左側日曆名稱旁的「⋮」選單自行選顏色。",
      }),
      el("p", { className: "sub-label", textContent: "其他日曆 App：複製以下網址，用「以網址新增日曆」加入" }),
      el("div", { className: "sub-copy-row" }, [urlInput, copyBtn]),
      el("p", {
        className: "sub-note",
        textContent:
          "加入一次後，新活動會自動出現。更新頻率由日曆 App 決定，Google 日曆大約每 8–24 小時同步一次。" +
          "想移除時，在日曆 App 中取消訂閱「二遊更新日曆」即可。",
      })
    );
  }

  const box = el("div", { className: "sub-box", role: "dialog", ariaModal: "true", ariaLabel: "訂閱日曆" }, [
    closeBtn,
    el("h2", { className: "sub-title", textContent: "訂閱日曆" }),
    ...body,
  ]);
  const modal = el("div", { className: "sub-modal" }, [box]);
  modal.addEventListener("click", (e) => {
    if (e.target === modal) close(); // 點視窗外的背景關閉
  });

  document.body.appendChild(modal);
  document.addEventListener("keydown", onKey);
  closeBtn.focus();
}

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("subscribeBtn").addEventListener("click", openSubscribeModal);
});
