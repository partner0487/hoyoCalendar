// 「訂閱日曆」視窗：產生 /calendar.ics 訂閱網址，讓 Google、Apple、Outlook 日曆自動同步活動。
// 不需要登入，網站也不會接觸到使用者的日曆。
const FEED_PATH = "/calendar.ics";
const ALL_GAMES = ["原神", "鐵道", "鳴潮", "異環"];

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
  const webcalUrl = httpsUrl.replace(/^https?:/, "webcal:");
  // Google 要直接給 https 網址：webcal:// 會被 Google 當成 http:// 下載，遇到 Vercel 轉址到 https 就加不進去
  const googleUrl = "https://calendar.google.com/calendar/render?cid=" + encodeURIComponent(httpsUrl);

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

    body.push(
      el("p", { className: "sub-games", textContent: `包含：${games.join("、")}（依上方勾選的遊戲）` }),
      el("div", { className: "sub-actions" }, [
        el("a", { className: "sub-btn sub-google", href: googleUrl, target: "_blank", rel: "noopener noreferrer", textContent: "加入 Google 日曆" }),
        el("a", { className: "sub-btn sub-apple", href: webcalUrl, textContent: "加入 Apple / Outlook 日曆" }),
      ]),
      // Google 日曆手機 App 不能用網址新增訂閱，只有電腦版網頁可以
      el("p", {
        className: "sub-hint",
        textContent: "Google 日曆請用電腦開啟本網站再按「加入」（手機 App 不支援用網址訂閱），加入後手機 App 會自動同步。",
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
