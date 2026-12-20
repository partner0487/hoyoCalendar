import time
import requests, re
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor

ARTICLE_URL = "https://wutheringwaves.kurogames.com/zh-tw/main/news/detail/{}"  # 來源公告，點大圖時開啟
DETAIL_WORKERS = 4  # 同時抓詳細頁的數量，不要開太多以免被官網擋
PERIODIC_HISTORY_DAYS = 84  # 逆境深塔、冥歌海墟往前保留 3 期（每期 28 天），和其他遊戲的歷史長度差不多

# 用海外 CDN（hw-media-cdn）的繁體中文版。原本的簡體版放在中國大陸 CDN，
# 從 Vercel 連線時快時慢、常常超過 8 秒被略過，導致網站上鳴潮整個消失
WW_BASE = "https://hw-media-cdn-mingchao.kurogame.com/akiwebsite/website2.0/json/G152/zh-tw"

def get_ww_periodic_events():
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    end_limit = today + timedelta(days=42)
    
    periodic_configs = [
        {"title": "逆境深塔 更新", "base_date": datetime(2025, 2, 3)},
        {"title": "冥歌海墟 更新", "base_date": datetime(2025, 2, 17)}
    ]
    
    periodic_events = []
    for config in periodic_configs:
        current_pointer = config["base_date"]
        while current_pointer <= end_limit:
            # 保留最近幾期：進行中的那一期（開始日在今天之前）也要顯示，不能只留今天之後的
            if current_pointer >= today - timedelta(days=PERIODIC_HISTORY_DAYS):
                periodic_events.append({
                    "game": "鳴潮",
                    "title": config["title"],
                    "dates": current_pointer.strftime("%Y-%m-%d"),
                    "image": None
                })
            current_pointer += timedelta(days=28) 
            
    return periodic_events

def parse_version_tuple(title):
    match = re.search(r"(\d+)\.(\d+)", title)
    if match:
        return (int(match.group(1)), int(match.group(2)))
    return (0, 0)

def _fetch_version_post(post, headers):
    """抓單篇更新公告的詳細頁，回傳版本與下半卡池事件（失敗回傳空清單）。"""
    clean_title = post['articleTitle'].split('更')[0].split('》')[-1].strip()
    url_detail = f"{WW_BASE}/article/{post['articleId']}.json"

    det = None
    for _ in range(2):
        try:
            det = requests.get(url_detail, headers=headers, timeout=10).json()
            break
        except Exception:
            time.sleep(0.3)

    if not det:
        return []

    try:
        content = det.get("articleContent", "")
        soup = BeautifulSoup(content, "html.parser")

        text = soup.get_text(separator="\n")
        # 繁體「更新維護時間」與簡體「更新维护时间」都接受
        matches = re.findall(r"✦更新(?:維護|维护)(?:時間|时间)：\s*(\d{4}年\d{1,2}月\d{1,2}日)", text)
        if not matches:
            # 沒有日期的事件無法放上行事曆（前端會拿到 null）
            print(f"鳴潮公告找不到更新日期，已略過：{post['articleTitle']}")
            return []
        dt = datetime.strptime(matches[0], "%Y年%m月%d日")

        # 標題只有「X.X版本更新維護預告」，版本名稱寫在內文第一段：「進行4.0版本「歸於暮鄉的舊痂」的更新維護」
        version_number = clean_title.replace("版本", "").strip()
        name_match = re.search(re.escape(version_number) + r"版本「([^」]+)」", text)
        version_title = f"{version_number}版本「{name_match.group(1)}」更新" if name_match else f"{version_number}版本 更新"

        img_url = None
        img_tag = soup.find("img")
        if img_tag and img_tag.get("src"):
            img_url = img_tag["src"]

        second_half_date = dt + timedelta(days=21)
        second_half_title = f"{version_number}版本 下半卡池"
        return [
            {
                "game": "鳴潮",
                "url": ARTICLE_URL.format(post["articleId"]),
                "title": version_title,
                "dates": dt.strftime("%Y-%m-%d"),
                "image": img_url,
                "type": "version",  # 給 predict.py 推算下個版本與前瞻用
            },
            {
                "game": "鳴潮",
                "url": ARTICLE_URL.format(post["articleId"]),
                "title": second_half_title,
                "dates": second_half_date.strftime("%Y-%m-%d"),
                "image": None
            },
        ]
    except Exception as e:
        print(f"Detail parsing error: {e}")
        return []


PREVIEW_TITLE = re.compile(r"版本前瞻\s*\|\s*(\d+\.\d+)版本")
MAX_PREVIEWS = 3  # 只保留最近幾個版本的前瞻


def _fetch_first_image(article_id, headers):
    """詳細頁內文的第一張圖（清單裡的內文被截斷，沒有圖）；失敗回傳 None，不影響日期。"""
    try:
        det = requests.get(f"{WW_BASE}/article/{article_id}.json", headers=headers, timeout=10).json()
        img_tag = BeautifulSoup(det.get("articleContent") or "", "html.parser").find("img")
        return img_tag.get("src") if img_tag else None
    except Exception:
        return None


def get_ww_preview_events(posts, headers):
    """「《鳴潮》版本前瞻 | X.X版本…」在前瞻直播當天發，發文時間就是前瞻日（取代 predict.py 的預估）。"""
    results, article_ids = [], []
    for post in sorted(posts, key=lambda p: p.get("startTime") or "", reverse=True):
        title_match = PREVIEW_TITLE.search(post.get("articleTitle") or "")
        if not title_match:
            continue
        try:
            dt = datetime.strptime((post.get("startTime") or "")[:10], "%Y-%m-%d")
        except ValueError:
            continue
        results.append({
            "game": "鳴潮",
            "title": f"{title_match.group(1)}版本前瞻",
            "dates": dt.strftime("%Y-%m-%d"),
            "image": None,
            "type": "preview",  # predict.py 看到真實前瞻就不再加預估的
            "url": ARTICLE_URL.format(post["articleId"]),
        })
        article_ids.append(post["articleId"])
        if len(results) >= MAX_PREVIEWS:
            break

    with ThreadPoolExecutor(max_workers=DETAIL_WORKERS) as pool:
        for event, img in zip(results, pool.map(lambda i: _fetch_first_image(i, headers), article_ids)):
            event["image"] = img
    return results


def fetch_ww(target_count=7):
    url_list = f"{WW_BASE}/ArticleMenu.json"

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://mingchao.kurogame.com/"
    }

    try:
        posts = requests.get(url_list, headers=headers, timeout=15).json()
    except Exception as e:
        print(f"Fetch list failed: {e}")
        return []

    # 1. 篩選出所有更新維護公告
    all_version_posts = [
        p for p in posts
        if re.search(r"\d+\.\d+", p.get("articleTitle", "")) and re.search(r"更新(?:維護|维护)(?:預告|预告)", p.get("articleTitle", ""))
    ]

    # 2. 依照版本號進行數字排序（例如 3.6 > 3.5 > 3.4 ...），不受 JSON 原始順序影響
    all_version_posts.sort(key=lambda x: parse_version_tuple(x.get("articleTitle", "")), reverse=True)

    # 3. 精準只取最新排序的前 target_count 篇
    filtered = all_version_posts[:target_count]

    # 4. 同時抓各篇詳細頁（依序抓每篇要等前一篇，7 篇加起來好幾秒）
    with ThreadPoolExecutor(max_workers=DETAIL_WORKERS) as pool:
        per_post = list(pool.map(lambda p: _fetch_version_post(p, headers), filtered))

    results = [event for events in per_post for event in events]
    results.extend(get_ww_preview_events(posts, headers))

    periodic_events = get_ww_periodic_events()
    results.extend(periodic_events)
    
    return results

if __name__ == "__main__":
    import pprint
    pprint.pprint(fetch_ww())