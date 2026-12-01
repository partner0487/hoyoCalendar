"""把活動清單轉成 iCalendar（.ics）訂閱格式。

使用者把訂閱網址加到 Google 日曆、Apple 行事曆或 Outlook 後，
日曆 App 會定期重新抓取，新活動自動出現，不需要登入。
"""
import hashlib
from datetime import datetime, timedelta, timezone

CALENDAR_NAME = "二遊更新日曆"
SITE_URL = "https://hoyo-calendar.vercel.app"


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
        f"X-WR-CALNAME:{_escape(CALENDAR_NAME)}",
        f"X-WR-CALDESC:{_escape('原神、崩壞：星穹鐵道、鳴潮、異環的版本與活動更新 ' + SITE_URL)}",
        "X-WR-TIMEZONE:Asia/Taipei",
        # 建議日曆 App 每 6 小時重新抓一次（實際頻率由各 App 決定，Google 約 8–24 小時）
        "REFRESH-INTERVAL;VALUE=DURATION:PT6H",
        "X-PUBLISHED-TTL:PT6H",
    ]

    for e in events:
        if games and e.get("game") not in games:
            continue
        try:
            start = datetime.strptime(e["dates"], "%Y-%m-%d")
        except (KeyError, TypeError, ValueError):
            continue
        end = start + timedelta(days=1)

        description = "由 Hoyo-Calendar 自動產生"
        if e.get("estimated"):
            description = "日期為推估，以官方公告為準。\n" + description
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
            "END:VEVENT",
        ]

    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold(line) for line in lines) + "\r\n"
