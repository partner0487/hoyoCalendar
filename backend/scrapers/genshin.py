"""《原神》：從官網「資訊」分類的版本更新說明抓版本更新、下半池、幻想真境劇詩、深境螺旋；從「新聞」抓版本前瞻。"""
import re
from datetime import datetime, timedelta

from .hoyoverse import get_posts, post_image, post_text

APP_KEY = "a1b1f9d3315447cc"
APP_PARAMS = {"iAppId": 32}
ARTICLE_URL = "https://genshin.hoyoverse.com/zh-tw/news/detail/{}"  # 來源公告，點大圖時開啟
NOTICE_CHANNEL = 397  # 「資訊」：版本更新說明
NEWS_CHANNEL = 396    # 「新聞」：版本前瞻的「特別節目預告」

# 版本內排程的玩法：公告寫「將於X月X日更新」，年份有時會寫、有時不寫
SCHEDULED_EVENTS = [
    ("幻想真境劇詩 更新", r"幻想真境劇詩將於(?:(\d{4})年)?(\d{1,2})月(\d{1,2})日"),
    ("深境螺旋 更新", r"深境螺旋將於(?:(\d{4})年)?(\d{1,2})月(\d{1,2})日"),
]
PREVIEW_TITLE = re.compile(r"(.+?)版本特別節目預告")
PREVIEW_DATE = re.compile(r"將於(\d{4})/(\d{1,2})/(\d{1,2})")


def fetch_genshin():
    posts = get_posts(APP_KEY, NOTICE_CHANNEL, 5, "Genshin", **APP_PARAMS)

    all_matches = []
    for post in posts:
        post_url = ARTICLE_URL.format(post.get("iInfoId"))
        raw_title = post.get("sTitle") or ""
        if not raw_title or not post.get("sContent"):
            continue

        img_url = post_image(post, "banner")
        content_text = post_text(post)

        clean_title = raw_title.split("更")[0].strip()
        version_date = None

        # 1. 版本更新
        for d in re.findall(r"〓更新時間〓\s*(\d{4}/\d{2}/\d{2})", content_text):
            try:
                version_date = datetime.strptime(d, "%Y/%m/%d")
            except ValueError:
                print(f"Genshin 日期格式錯誤，已略過：{d}")
                continue
            all_matches.append({
                "game": "原神",
                "url": post_url,
                "title": clean_title + " 更新",
                "dates": version_date.strftime("%Y-%m-%d"),
                "image": img_url,
                "type": "version",  # 給 predict.py 推算下個版本與前瞻用
            })

        if version_date:
            second_half_date = version_date + timedelta(days=20)
            all_matches.append({
                "game": "原神",
                "url": post_url,
                "title": clean_title.replace("更新", "").strip() + " 下半池",
                "dates": second_half_date.strftime("%Y-%m-%d"),
                "image": None,
            })

        # 2. 幻想真境劇詩、深境螺旋
        for title, pattern in SCHEDULED_EVENTS:
            for year, month, day in re.findall(pattern, content_text):
                month, day = int(month), int(day)
                if year:
                    year = int(year)
                elif version_date:
                    # 公告只寫「X月X日」：月份比版本月份小代表跨年（例如 12 月版本、1 月螺旋）
                    year = version_date.year + (1 if month < version_date.month else 0)
                else:
                    continue
                try:
                    dt = datetime(year=year, month=month, day=day)
                except ValueError:
                    print(f"Genshin {title}日期錯誤，已略過：{month}月{day}日")
                    continue
                all_matches.append({
                    "game": "原神",
                    "url": post_url,
                    "title": title,
                    "dates": dt.strftime("%Y-%m-%d"),
                    "image": None,
                })

    all_matches.extend(fetch_genshin_previews())
    return all_matches


def fetch_genshin_previews():
    """官方會在前瞻直播前幾天發「X.X版本特別節目預告」，抓到就用真實日期（取代 predict.py 的預估）。"""
    results = []
    for post in get_posts(APP_KEY, NEWS_CHANNEL, 15, "Genshin 前瞻", **APP_PARAMS):
        title_match = PREVIEW_TITLE.search(post.get("sTitle") or "")
        if not title_match:
            continue
        date_match = PREVIEW_DATE.search(post_text(post))
        if not date_match:
            continue
        try:
            dt = datetime(*map(int, date_match.groups()))
        except ValueError:
            continue
        results.append({
            "game": "原神",
            "url": ARTICLE_URL.format(post.get("iInfoId")),
            "title": f"{title_match.group(1).strip()}版本前瞻",
            "dates": dt.strftime("%Y-%m-%d"),
            "image": post_image(post, "banner"),
            "type": "preview",  # predict.py 看到真實前瞻就不再加預估的
        })
    return results


if __name__ == "__main__":
    import pprint
    pprint.pprint(fetch_genshin())
