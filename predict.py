"""推算下個版本更新與版本前瞻的日期。

官方通常在版本更新當天才公告新版本，所以下個版本的日期只能推估：
- 一個版本通常 42 天，下個版本 = 最新已知版本日 + 42 天
- 版本前瞻直播通常在版本更新前 12 天

抓到真正的下個版本公告後，「最新已知版本」就會變成新的那個，
預估自然往後推一版，不需要另外判斷是否要移除舊的預估。
"""
import re
from datetime import datetime, timedelta

VERSION_CYCLE_DAYS = 42
PREVIEW_DAYS_BEFORE = 12


def _version_number(title):
    m = re.search(r"(\d+)\.(\d+)", title)
    return (int(m.group(1)), int(m.group(2))) if m else None


def _next_version_label(current):
    """x.0–x.6 的下一版一定是 +0.1；x.7、x.8 之後可能直接跳下一個大版本（例如 3.8 → 4.0），不亂猜。"""
    if current and current[1] <= 6:
        return f"{current[0]}.{current[1] + 1}版本"
    return "下個版本"


def _label(version):
    return f"{version[0]}.{version[1]}版本" if version else "版本"


def _event(game, title, date):
    return {
        "game": game,
        "title": f"{title}（預估）",
        "dates": date.strftime("%Y-%m-%d"),
        "image": None,
        "estimated": True,
    }


def predict_events(events, today=None):
    """依各遊戲最新的版本事件（type == "version"），回傳要額外加入的預估事件。"""
    today = today or datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

    latest = {}
    for e in events:
        if e.get("type") != "version" or e.get("estimated"):
            continue
        try:
            date = datetime.strptime(e["dates"], "%Y-%m-%d")
        except (KeyError, TypeError, ValueError):
            continue
        if e["game"] not in latest or date > latest[e["game"]][0]:
            latest[e["game"]] = (date, e["title"])

    predicted = []
    for game, (date, title) in latest.items():
        version = _version_number(title)

        # 最新版本還沒到更新日（官方提早公告）時，它的前瞻也還有參考價值
        if date >= today:
            predicted.append(_event(game, f"{_label(version)}前瞻", date - timedelta(days=PREVIEW_DAYS_BEFORE)))

        next_date = date + timedelta(days=VERSION_CYCLE_DAYS)
        next_label = _next_version_label(version)
        predicted.append(_event(game, f"{next_label}前瞻", next_date - timedelta(days=PREVIEW_DAYS_BEFORE)))
        next_event = _event(game, f"{next_label}更新", next_date)
        next_event["type"] = "version"
        predicted.append(next_event)

    return predicted
