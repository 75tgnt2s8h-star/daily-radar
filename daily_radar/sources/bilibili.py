"""B 站热门（科技/知识类）抓取。

加固点（踩过的坑）：
- 先访问首页拿 buvid3 cookie，否则 popular 接口可能返回 -352
- 失败退避重试 + 备用接口（ranking/v2）
"""

from __future__ import annotations

import re
import time

import requests

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

DEFAULT_KEEP_CATEGORIES = [
    "数码",
    "科学科普",
    "校园学习",
    "社科·法律·心理",
    "人文历史",
    "计算机技术",
    "软件应用",
    "科工机械",
    "财经商业",
    "机械",
]

APIS = [
    "https://api.bilibili.com/x/web-interface/popular?ps=50&pn=1",
    "https://api.bilibili.com/x/web-interface/ranking/v2?rid=0&type=all",
]


def _get_buvid3(timeout: int = 15) -> str:
    try:
        r = requests.get(
            "https://www.bilibili.com",
            headers={"User-Agent": UA},
            timeout=timeout,
        )
        v = r.cookies.get("buvid3")
        if v:
            return v
        m = re.search(r"buvid3=([^;,\s]+)", r.headers.get("set-cookie", ""))
        if m:
            return m.group(1)
    except Exception:  # noqa: BLE001
        pass
    return "8F1E9A3C-1234-4B5D-9E2F-1A2B3C4D5E6Finfoc"


def _get_json(url: str, buvid3: str, timeout: int = 25) -> dict | None:
    try:
        r = requests.get(
            url,
            headers={
                "User-Agent": UA,
                "Referer": "https://www.bilibili.com",
                "Cookie": f"buvid3={buvid3}",
            },
            timeout=timeout,
        )
        if r.status_code != 200 or len(r.content) < 500:
            print(f"[bilibili] http={r.status_code} bytes={len(r.content)} {url}")
            return None
        j = r.json()
        if j.get("code") != 0:
            print(f"[bilibili] api code={j.get('code')} msg={j.get('message')}")
            return None
        if not (j.get("data") or {}).get("list"):
            print("[bilibili] empty list")
            return None
        return j
    except Exception as exc:  # noqa: BLE001
        print(f"[bilibili] 请求/解析失败: {exc}")
        return None


def fetch_popular(
    categories: list[str] | None = None,
    limit: int = 20,
    timeout: int = 25,
) -> list[dict]:
    """返回 [{tname, title, owner, view, url, date}]，失败返回 []。"""
    keep = set(categories or DEFAULT_KEEP_CATEGORIES)
    buvid3 = _get_buvid3(timeout=timeout)

    data = None
    for url in APIS:
        for attempt in range(3):
            if attempt:
                time.sleep(2**attempt)
            data = _get_json(url, buvid3, timeout=timeout)
            if data:
                break
        if data:
            break
    if not data:
        return []

    out: list[dict] = []
    for v in data["data"]["list"]:
        tname = v.get("tname", "")
        if tname not in keep:
            continue
        out.append(
            {
                "tname": tname,
                "title": v.get("title", ""),
                "owner": (v.get("owner") or {}).get("name", ""),
                "view": (v.get("stat") or {}).get("view", 0),
                "url": f"https://www.bilibili.com/video/{v.get('bvid', '')}",
                "date": time.strftime("%m-%d", time.localtime(v.get("pubdate", 0))),
            }
        )
        if len(out) >= limit:
            break
    return out
