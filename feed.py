"""把活動清單轉成 iCalendar（.ics）訂閱格式。

使用者把訂閱網址加到 Google 日曆、Apple 行事曆或 Outlook 後，
日曆 App 會定期重新抓取，新活動自動出現，不需要登入。
"""
import hashlib
from datetime import datetime, timedelta, timezone

CALENDAR_NAME = "二遊更新日曆"
SITE_URL = "https://hoyo-calendar.vercel.app"

# 單一遊戲訂閱（/calendar/genshin.ics 等）用的網址代號、日曆顏色。
# 日曆 App 的訂閱日曆只能有一種顏色，所以每款遊戲分開訂閱才能各自上色。
GAME_CODES = {"genshin": "原神", "starrail": "鐵道", "ww": "鳴潮", "nte": "異環", "zzz": "絕區零"}
GAME_COLORS = {"原神": "#4CAF50", "鐵道": "#3F51B5", "鳴潮": "#E91E63", "異環": "#7B1FA2", "絕區零": "#EF6C00"}
ALL_GAMES = list(GAME_CODES.values())


def calendar_name(games):
    """日曆名稱要依內容區分，Google 才不會把不同遊戲的訂閱當成同一個日曆。"""
    if not games or set(games) >= set(ALL_GAMES):
        return CALENDAR_NAME
    ordered = [g for g in ALL_GAMES if g in games]
    if len(ordered) == 1:
        return f"{CALENDAR_NAME}・{ordered[0]}"
    return f"{CALENDAR_NAME}（{'、'.join(ordered)}）"


def _escape(text):
    """iCalendar 文字欄位要跳脫反斜線、分號、逗號與換行。"""
    return (
        str(text)
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def _fold(line):
    """每行最多 75 bytes，超過要折行（續行以空白開頭）；以 UTF-8 計算且不切斷中文字。"""
    out, current, size = [], "", 0
    for ch in line:
        n = len(ch.encode("utf-8"))
        limit = 75 if not out else 74  # 續行的開頭空白也算 1 byte
        if size + n > limit:
            out.append(current)
            current, size = "", 0
        current += ch
        size += n
    out.append(current)
    return "\r\n ".join(out)


def _uid(event):
    key = f"{event['game']}|{event['title']}|{event['dates']}"
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:20] + "@hoyo-calendar"


def build_ics(events, games=None):
    """games 為要包含的遊戲名稱集合；None 或空集合代表全部。"""
    now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//hoyo-calendar//zh-TW",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{_escape(calendar_name(games))}",
        f"X-WR-CALDESC:{_escape('原神、崩壞：星穹鐵道、鳴潮、異環、絕區零的版本與活動更新 ' + SITE_URL)}",
        "X-WR-TIMEZONE:Asia/Taipei",
        # 建議日曆 App 每 6 小時重新抓一次（實際頻率由各 App 決定，Google 約 8–24 小時）
        "REFRESH-INTERVAL;VALUE=DURATION:PT6H",
        "X-PUBLISHED-TTL:PT6H",
    ]
    # 單一遊戲時提示日曆顏色（Apple 行事曆會採用；Google 不支援，需在 Google 日曆手動設定）
    if games and len(games) == 1:
        color = GAME_COLORS.get(next(iter(games)))
        if color:
            lines.append(f"X-APPLE-CALENDAR-COLOR:{color}")

    for e in events:
        if games and e.get("game") not in games:
            continue
        try:
            start = datetime.strptime(e["dates"], "%Y-%m-%d")
        except (KeyError, TypeError, ValueError):
            continue
        end = start + timedelta(days=1)

        source = e.get("url") if str(e.get("url") or "").startswith(("https://", "http://")) else None
        description = "由 Hoyo-Calendar 自動產生"
        if e.get("estimated"):
            description = "日期為推估，以官方公告為準。\n" + description
        if source:
            description = f"官方公告：{source}\n" + description
        description += f"\n{SITE_URL}"

        lines += [
            "BEGIN:VEVENT",
            f"UID:{_uid(e)}",
            f"DTSTAMP:{now}",
            f"DTSTART;VALUE=DATE:{start:%Y%m%d}",
            f"DTEND;VALUE=DATE:{end:%Y%m%d}",
            f"SUMMARY:{_escape(e['game'] + ' ' + e['title'])}",
            f"DESCRIPTION:{_escape(description)}",
            "TRANSP:TRANSPARENT",  # 整天活動不要把行程標成「忙碌」
        ]
        if source:
            lines.append(f"URL:{source}")  # Apple 行事曆會顯示成可點的連結
        lines.append("END:VEVENT")

    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold(line) for line in lines) + "\r\n"
