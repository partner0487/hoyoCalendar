"""《絕區零》：從官網「公告」與「新聞」分類抓版本更新、限時頻道（卡池）與版本前瞻；危局強襲戰、式輿防衛戰依固定週期推算。"""
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import requests
from bs4 import BeautifulSoup

API = "https://sg-public-api-static.hoyoverse.com/content_v2_user/app/3e9196a4b9274bd7/getContentList"
ARTICLE_URL = "https://zenless.hoyoverse.com/zh-tw/news/{}"  # 來源公告，點大圖時開啟
NOTICE_CHANNEL = 296  # 「公告」：版本更新公告、限時頻道
NEWS_CHANNEL = 295    # 「新聞」：前瞻特別節目預告
NOTICE_PAGE_SIZE = 60  # 每個版本約 20 則公告，60 則約涵蓋最近 3 個版本
NEWS_PAGE_SIZE = 100  # 新聞發文多，100 則約涵蓋最近 3 個版本的前瞻
# 式輿防衛戰、危局強襲戰：各自每 14 天一期、和版本更新無關，兩者隔週輪流（例如 12/11 式輿、12/18 危局）
ENDGAME_CYCLE_DAYS = 14
ENDGAME_SCHEDULE = [("式輿防衛戰 更新", datetime(2026, 12, 11)), ("危局強襲戰 更新", datetime(2026, 12, 18))]
ENDGAME_HISTORY_DAYS = 84  # 往前保留 6 期，進行中的那一期也要顯示
ENDGAME_FUTURE_DAYS = 42

VERSION_TITLE = re.compile(r"(\d+\.\d+)版本「([^」]+)」更新公告")
VERSION_DATE = re.compile(r"【更新開始時間】\s*(\d{4}/\d{1,2}/\d{1,2})")
BANNER_TITLE = re.compile(r"(\d+\.\d+)版本限時頻道(?:（(上期|下期)）)?")
BANNER_START = re.compile(r"調頻活動時間為：\s*(?:(\d{4}/\d{1,2}/\d{1,2})|(\d+\.\d+)版本更新後)")
BANNER_AGENT = re.compile(r"限定S級代理人\[([^\[\]（(]+)")
PREVIEW_TITLE = re.compile(r"(\d+\.\d+)版本「[^」]*」前瞻特別節目(預告|｜情報總覽)")
PREVIEW_DATE = re.compile(r"將於(\d{1,2})月(\d{1,2})日")


def _get_posts(channel, size):
    params = {"iChanId": channel, "iPageSize": size, "iPage": 1, "sLangKey": "zh-tw", "isPreview": 0}
    try:
        return requests.get(API, params=params, timeout=10).json().get("data", {}).get("list", []) or []
    except Exception as e:
        print(f"ZZZ 頻道 {channel} 抓取失敗：{e}")
        return []


def _text(post):
    return BeautifulSoup(post.get("sContent") or "", "html.parser").get_text("\n")


def _banner_image(post):
    try:
        return json.loads(post.get("sExt") or "{}").get("news-banner", [{}])[0].get("url")
    except (ValueError, TypeError, AttributeError, IndexError):
        return None


def _date(s):
    try:
        return datetime.strptime(s, "%Y/%m/%d")
    except ValueError:
        return None


def _event(title, date, image=None, post=None, **extra):
    event = {"game": "絕區零", "title": title, "dates": date.strftime("%Y-%m-%d"), "image": image, **extra}
    if post and post.get("iInfoId"):
        event["url"] = ARTICLE_URL.format(post["iInfoId"])
    return event


def parse_versions(posts):
    """版本更新公告 → 版本更新；另外回傳 {版本號: 更新日}，給限時頻道「X.X版本更新後」用。"""
    events, version_dates = [], {}
    for post in posts:
        title = VERSION_TITLE.search(post.get("sTitle") or "")
        if not title:
            continue
        text = _text(post)
        date_match = VERSION_DATE.search(text)
        version_date = _date(date_match.group(1)) if date_match else None
        if not version_date:
            print(f"ZZZ 版本公告找不到更新日期，已略過：{post.get('sTitle')}")
            continue
        version, name = title.groups()
        version_dates[version] = version_date
        events.append(_event(f"{version}版本「{name}」更新", version_date, _banner_image(post), post, type="version"))
    return events, version_dates


def endgame_events(today=None):
    """式輿防衛戰、危局強襲戰：從固定基準日每 14 天推算，不看公告（公告寫的是版本內容，不是每期的換期日）。"""
    today = today or datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    first, last = today - timedelta(days=ENDGAME_HISTORY_DAYS), today + timedelta(days=ENDGAME_FUTURE_DAYS)
    events = []
    for title, anchor in ENDGAME_SCHEDULE:
        # 從基準日往前或往後跳到第一個 >= first 的日期
        date = anchor + timedelta(days=ENDGAME_CYCLE_DAYS * -((anchor - first).days // ENDGAME_CYCLE_DAYS))
        while date <= last:
            events.append(_event(title, date))
            date += timedelta(days=ENDGAME_CYCLE_DAYS)
    return events


def parse_banners(posts, version_dates, version_list):
    """限時頻道公告 → 卡池。有分上下期時各一篇；只有一篇時整個版本同一期。
    第一期會直接併進 version_list 裡的版本更新事件（原地修改標題），不另外產生事件。"""
    version_events = {}
    for e in version_list:
        m = re.match(r"(\d+\.\d+)版本", e["title"])
        if m:
            version_events[m.group(1)] = e

    events = []
    for post in posts:
        title = BANNER_TITLE.search(post.get("sTitle") or "")
        if not title:
            continue
        version, half = title.groups()
        if version not in version_dates:
            continue  # 只保留有抓到版本公告的版本，避免出現孤立的舊卡池
        text = _text(post)
        start = BANNER_START.search(text)
        if not start:
            continue
        date = _date(start.group(1)) if start.group(1) else version_dates.get(start.group(2))
        if not date:
            continue  # 「X.X版本更新後」但沒抓到該版本的更新公告
        agents = "、".join(dict.fromkeys(a.strip() for a in BANNER_AGENT.findall(text)))

        # 第一期卡池一定和版本更新同一天：合併成一筆，角色接在版本更新標題後面
        version_event = version_events.get(version)
        if half != "下期" and version_event and version_event["dates"] == date.strftime("%Y-%m-%d"):
            if agents:
                version_event["title"] += f"（{agents}）"
            continue

        label = f"「{agents}」" if agents else " "
        prefix = f"{version}版本 下半" if half == "下期" else f"{version}版本"
        events.append(_event(f"{prefix}{label}卡池".replace("  ", " "), date, _banner_image(post), post))
    return events


def parse_previews(posts):
    """前瞻：「預告」內文寫直播日期（提早幾天發），「情報總覽」在直播當天發；同一版本只留一筆。"""
    previews = {}
    for post in posts:
        title = PREVIEW_TITLE.search(post.get("sTitle") or "")
        if not title:
            continue
        version, kind = title.groups()
        try:
            posted = datetime.strptime((post.get("dtStartTime") or "")[:10], "%Y-%m-%d")
        except ValueError:
            continue
        if kind == "預告":
            m = PREVIEW_DATE.search(_text(post))
            if not m:
                continue
            month, day = int(m.group(1)), int(m.group(2))
            # 內文只寫月日：比發文月份小代表跨年（例如 12 月發文、1 月直播）
            year = posted.year + (1 if month < posted.month else 0)
            try:
                date = datetime(year, month, day)
            except ValueError:
                continue
        else:
            date = posted
        if version not in previews or kind != "預告":  # 兩篇都有時以直播當天的情報總覽為準
            previews[version] = _event(f"{version}版本前瞻", date, _banner_image(post), post, type="preview")
    return list(previews.values())


def fetch_zzz():
    with ThreadPoolExecutor(max_workers=2) as pool:
        notices_future = pool.submit(_get_posts, NOTICE_CHANNEL, NOTICE_PAGE_SIZE)
        news_future = pool.submit(_get_posts, NEWS_CHANNEL, NEWS_PAGE_SIZE)
        notices, news = notices_future.result(), news_future.result()

    events, version_dates = parse_versions(notices)
    events.extend(parse_banners(notices, version_dates, [e for e in events if e.get("type") == "version"]))
    events.extend(parse_previews(news))
    events.extend(endgame_events())
    return events


if __name__ == "__main__":
    import pprint
    pprint.pprint(fetch_zzz())
