"""原神、崩壞：星穹鐵道、絕區零共用：HoYoverse 官網的文章 API。

三款遊戲的官網用同一支 API，只差在 app key、頻道編號與附圖欄位名稱。
官網改版時，通常只要改這個檔案。
"""
import json
from datetime import datetime

import requests
from bs4 import BeautifulSoup

API = "https://sg-public-api-static.hoyoverse.com/content_v2_user/app/{key}/getContentList"


def get_posts(key, channel, size, label, **extra_params):
    """抓某個頻道（公告、新聞…）最新的 size 篇文章；失敗時回傳空清單，不讓整個流程崩潰。"""
    params = {"iChanId": channel, "iPageSize": size, "iPage": 1, "sLangKey": "zh-tw", "isPreview": 0, **extra_params}
    try:
        return requests.get(API.format(key=key), params=params, timeout=10).json().get("data", {}).get("list", []) or []
    except Exception as e:
        print(f"{label} 頻道 {channel} 抓取失敗：{e}")
        return []


def post_text(post, separator=""):
    """文章內文 HTML → 純文字。"""
    return BeautifulSoup(post.get("sContent") or "", "html.parser").get_text(separator)


def post_image(post, field):
    """文章附圖：sExt 是 JSON 字串，各遊戲的欄位名稱不同（banner、news-poster、news-banner）。"""
    try:
        return json.loads(post.get("sExt") or "{}").get(field, [{}])[0].get("url")
    except (ValueError, TypeError, AttributeError, IndexError):
        return None


def post_date(post):
    """發文日期（dtStartTime 的日期部分）；格式不對時回傳 None。"""
    try:
        return datetime.strptime((post.get("dtStartTime") or "")[:10], "%Y-%m-%d")
    except ValueError:
        return None
