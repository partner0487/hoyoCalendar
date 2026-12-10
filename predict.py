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
# 個別遊戲的前瞻提前天數：異環台服比國際服晚更新，前瞻在台服更新前 14 天（例如 1.6 版本 12/23 → 前瞻 12/09）
PREVIEW_DAYS_BEFORE_BY_GAME = {"異環": 14}
PREVIEW_MATCH_DAYS = 10  # 真實前瞻與預估相差幾天內，視為同一場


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

    # 官方已公告的前瞻（type == "preview"），附近就不再放預估的
    real_previews = [
        (e["game"], datetime.strptime(e["dates"], "%Y-%m-%d"))
        for e in events
        if e.get("type") == "preview"
    ]

    def has_real_preview(game, date):
        return any(g == game and abs((d - date).days) <= PREVIEW_MATCH_DAYS for g, d in real_previews)

    predicted = []
    for game, (date, title) in latest.items():
        version = _version_number(title)
        preview_before = timedelta(days=PREVIEW_DAYS_BEFORE_BY_GAME.get(game, PREVIEW_DAYS_BEFORE))

        # 最新版本還沒到更新日（官方提早公告）時，它的前瞻也還有參考價值
        preview_date = date - preview_before
        if date >= today and not has_real_preview(game, preview_date):
            predicted.append(_event(game, f"{_label(version)}前瞻", preview_date))

        next_date = date + timedelta(days=VERSION_CYCLE_DAYS)
        next_label = _next_version_label(version)
        next_preview = next_date - preview_before
        if not has_real_preview(game, next_preview):
            predicted.append(_event(game, f"{next_label}前瞻", next_preview))
        next_event = _event(game, f"{next_label}更新", next_date)
        next_event["type"] = "version"
        predicted.append(next_event)

    return predicted
