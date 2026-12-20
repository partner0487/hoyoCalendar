"""《崩壞：星穹鐵道》：從官網「公告」的版本更新說明抓版本更新、下半池與副本；從「新聞」抓版本前瞻。"""
import re
from datetime import datetime, timedelta

from .hoyoverse import get_posts, post_date, post_image, post_text

APP_KEY = "113fe6d3b4514cdd"
ARTICLE_URL = "https://hsr.hoyoverse.com/zh-tw/news/{}"  # 來源公告，點大圖時開啟
NOTICE_CHANNEL = 250  # 「公告」：版本更新說明
NEWS_CHANNEL = 248    # 「新聞」：「X.X版本預告」在前瞻直播當天發
NOTICE_PAGE_SIZE = 20  # 頻道裡也有抽卡機率、服裝等公告，抓多一點避免版本更新說明被擠到第 2 頁
NEWS_PAGE_SIZE = 30    # 每版本約 10 則新聞，30 則約涵蓋最近 3 個版本
MAX_VERSIONS = 3  # 只保留最新幾個版本的更新說明
DUNGEON_LINE = re.compile(r"(?:虛構敘事|混沌回憶|末日幻影)[•·][^\s」』，。、]+")
PREVIEW_TITLE = re.compile(r"(\d+\.\d+)版本預告")


def _parse_date(s):
    """把 'YYYY/MM/DD' 轉成 datetime；公告打錯日期時回傳 None，不讓整個流程崩潰。"""
    try:
        return datetime.strptime(s, "%Y/%m/%d")
    except ValueError:
        print(f"HSR 日期格式錯誤，已略過：{s}")
        return None


def fetch_starrail():
    posts = get_posts(APP_KEY, NOTICE_CHANNEL, NOTICE_PAGE_SIZE, "HSR")

    all_matches = []
    version_posts = 0

    for post in posts:
        post_url = ARTICLE_URL.format(post.get("iInfoId"))
        raw_title = post.get("sTitle") or ""
        if "版本更新說明" not in raw_title:
            continue
        if version_posts >= MAX_VERSIONS:
            break
        version_posts += 1
        if not post.get("sContent"):
            continue

        img_url = post_image(post, "news-poster")
        clean_title = raw_title.replace("說明", "").strip()
        content_text = post_text(post, "\n")

        # ===== 1. 版本更新與下半池 =====
        # 只取第一個「■更新時間」，避免同一篇公告重複產生版本 / 下半池事件
        version_match = re.search(r"■更新時間\s*(\d{4}/\d{2}/\d{2})", content_text)
        version_date = _parse_date(version_match.group(1)) if version_match else None

        if version_date:
            all_matches.append({
                "game": "鐵道",
                "url": post_url,
                "title": clean_title,
                "dates": version_date.strftime("%Y-%m-%d"),
                "image": img_url,
                "type": "version",  # 給 predict.py 推算下個版本與前瞻用
            })

            # 下半池：版本更新說明裡沒有寫下半池日期，只能用版本日 + 20 天推估
            second_half_date = version_date + timedelta(days=20)
            all_matches.append({
                "game": "鐵道",
                "url": post_url,
                "title": clean_title.replace("更新", "").strip() + " 下半池",
                "dates": second_half_date.strftime("%Y-%m-%d"),
                "image": None,
            })

        # ===== 2. 副本日期 =====
        # 公告格式：副本名稱獨佔一行，下一行是開放期間，例如
        #   混沌回憶•來生泅渡
        #   4.6版本更新後 - 2026/11/02 03:59 (伺服器時間)
        #   末日幻影•支配遺忘
        #   2026/10/05 04:00 - 2026/11/16 03:59 (伺服器時間)
        # 只認「整行就是副本名稱」的行，前言句子裡提到的副本不會被誤抓。
        lines = [ln.strip() for ln in content_text.splitlines() if ln.strip()]
        handled_dungeons = set()

        for name, period in zip(lines, lines[1:]):
            if not DUNGEON_LINE.fullmatch(name) or name in handled_dungeons:
                continue

            start = re.match(r"(\d{4}/\d{2}/\d{2})", period)
            if start:
                dt = _parse_date(start.group(1))
            elif "版本更新後" in period:
                dt = version_date
            else:
                dt = None

            if not dt:
                continue

            handled_dungeons.add(name)
            all_matches.append({
                "game": "鐵道",
                "url": post_url,
                "title": name,
                "dates": dt.strftime("%Y-%m-%d"),
                "image": None,
            })

    all_matches.extend(fetch_starrail_previews())
    return all_matches


def fetch_starrail_previews():
    """鐵道的前瞻公告在直播當天發，發文日期就是前瞻日（取代 predict.py 的預估）。"""
    results = []
    for post in get_posts(APP_KEY, NEWS_CHANNEL, NEWS_PAGE_SIZE, "HSR 前瞻"):
        title_match = PREVIEW_TITLE.search(post.get("sTitle") or "")
        dt = post_date(post)
        if not title_match or not dt:
            continue
        results.append({
            "game": "鐵道",
            "url": ARTICLE_URL.format(post.get("iInfoId")),
            "title": f"{title_match.group(1)}版本前瞻",
            "dates": dt.strftime("%Y-%m-%d"),
            "image": post_image(post, "news-poster"),
            "type": "preview",  # predict.py 看到真實前瞻就不再加預估的
        })
    return results


if __name__ == "__main__":
    import pprint
    pprint.pprint(fetch_starrail())
