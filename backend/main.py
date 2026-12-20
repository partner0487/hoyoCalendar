import json
import time
from concurrent.futures import ThreadPoolExecutor, wait
from .predict import predict_events
from .scrapers.genshin import fetch_genshin
from .scrapers.nte import fetch_nte
from .scrapers.starrail import fetch_starrail
from .scrapers.ww import fetch_ww
from .scrapers.zzz import fetch_zzz


# (顯示名稱, header 用的英文代號, 抓取函式)
FETCHERS = [
    ("原神", "genshin", fetch_genshin),
    ("鐵道", "starrail", fetch_starrail),
    ("鳴潮", "ww", fetch_ww),
    ("異環", "nte", fetch_nte),
    ("絕區零", "zzz", fetch_zzz),
]

# 整體最多等幾秒。日曆 App（例如 Google 日曆）抓訂閱網址的逾時很短，
# 某個官網卡住時寧可這次少一款遊戲，也不能讓整個回應卡住而訂閱失敗。
FETCH_DEADLINE_SECONDS = 8

# 最近一次 fetch_all 各遊戲的耗時，API 會放在 X-Fetch-Timing header 方便除錯
last_timing = {}


def _safe_fetch(name, fetch):
    # 每個遊戲各自處理錯誤：其中一個官網改版壞掉，其他遊戲仍能正常顯示
    start = time.monotonic()
    try:
        return fetch(), time.monotonic() - start
    except Exception as e:
        print(f"{name} 抓取失敗，已略過：{e}")
        return [], time.monotonic() - start


def fetch_all(deadline=FETCH_DEADLINE_SECONDS):
    # 五款遊戲同時抓，總時間約等於最慢的那一個；超過 deadline 還沒完成的遊戲這次略過
    pool = ThreadPoolExecutor(max_workers=len(FETCHERS))
    futures = [pool.submit(_safe_fetch, name, fetch) for name, _, fetch in FETCHERS]
    wait(futures, timeout=deadline)
    # 不等待卡住的執行緒（用 with 的話離開時會一直等到它們結束）
    pool.shutdown(wait=False, cancel_futures=True)

    results = []
    timing = {}
    for (name, code, _), f in zip(FETCHERS, futures):  # 依 FETCHERS 順序合併，輸出順序跟以前一樣
        if f.done() and not f.cancelled():
            events, seconds = f.result()
            results.extend(events)
            timing[code] = f"{seconds:.1f}s"
        else:
            print(f"{name} 超過 {deadline} 秒未完成，這次略過")
            timing[code] = "timeout"
    last_timing.clear()
    last_timing.update(timing)

    # 推算下個版本與版本前瞻（標題帶「（預估）」）
    results.extend(predict_events(results))

    return results


def timing_header():
    return "; ".join(f"{k}={v}" for k, v in last_timing.items())


def generate_events():
    data = fetch_all()

    with open("events.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print("✅ events.json 已更新")

if __name__ == "__main__":
    generate_events()
