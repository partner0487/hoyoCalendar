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
  // Google 一鍵加入：cid 要給 webcal:// 網址（給 https:// 會直接顯示「無法新增日曆」）
  const googleOneClick = "https://calendar.google.com/calendar/render?cid=" + encodeURIComponent(webcalUrl);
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
      textContent: "加入 Google 日曆",
    });

    // 一鍵加入失敗時的備用方式：複製網址並開啟「加入日曆網址」頁面
    const fallbackLink = el("button", { type: "button", className: "sub-fallback", textContent: "加不進去？改用貼上網址的方式" });
    googleHint.append(" ", fallbackLink);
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

    body.push(
      el("p", { className: "sub-games", textContent: `包含：${games.join("、")}（依上方勾選的遊戲）` }),
      el("div", { className: "sub-actions" }, [
        googleBtn,
        el("a", { className: "sub-btn sub-apple", href: webcalUrl, textContent: "加入 Apple / Outlook 日曆" }),
      ]),
      googleHint,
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
