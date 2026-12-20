# api/subscribe.py — 日曆訂閱網址 /calendar.ics（vercel.json 轉到這裡）
# 檔名不能叫 calendar.py：會蓋掉 Python 內建的 calendar 模組，requests 會跟著壞掉
import traceback
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

from backend.feed import GAME_CODES, build_ics
from backend.main import fetch_all, timing_header

# 跟 /api/update 一樣讓 Vercel CDN 快取，日曆 App 定期抓取時不會每次都去爬官網
CACHE_OK = "public, max-age=0, s-maxage=600, stale-while-revalidate=86400"


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self._respond(send_body=True)

    def do_HEAD(self):
        # 有些日曆服務會先用 HEAD 確認網址可用，沒有實作會回 501 導致訂閱失敗
        self._respond(send_body=False)

    def _respond(self, send_body):
        # ?games=原神,鐵道 只訂閱特定遊戲；沒給就是全部
        # /calendar/genshin.ics 這類單一遊戲網址由 vercel.json 轉成 ?game=genshin
        query = parse_qs(urlparse(self.path).query)
        games = {g.strip() for v in query.get("games", []) for g in v.split(",") if g.strip()}
        games |= {GAME_CODES[c] for c in query.get("game", []) if c in GAME_CODES}

        try:
            body = build_ics(fetch_all(), games).encode("utf-8")
        except Exception:
            # 回傳錯誤時日曆 App 會保留上次的內容，細節只記在 Vercel log
            traceback.print_exc()
            message = "日曆產生失敗，請稍後再試".encode("utf-8")
            self.send_response(500)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(message)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if send_body:
                self.wfile.write(message)
            return

        self.send_response(200)
        self.send_header("Content-Type", "text/calendar; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Disposition", 'inline; filename="hoyo-calendar.ics"')
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", CACHE_OK)
        # 各遊戲抓取耗時，例如 genshin=0.3s; ww=timeout，用來排查哪個官網變慢
        self.send_header("X-Fetch-Timing", timing_header())
        self.end_headers()
        if send_body:
            self.wfile.write(body)
