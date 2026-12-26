"""GitHub Trending 抓取（解析页面 + 搜索 API 回退 + description 补全）。"""

from __future__ import annotations

import html
import os
import re
import time

import requests

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

SKIP_OWNERS = {"sponsors", "apps", "login", "features", "orgs", "topics", "collections"}


def _headers(extra: dict | None = None) -> dict:
    h = {"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"}
    token = os.environ.get("GITHUB_TOKEN", "")
    if token:
        h["Authorization"] = f"Bearer {token}"
    if extra:
        h.update(extra)
    return h


def _parse_trending_html(page: str, limit: int = 16) -> list[dict]:
    items: list[dict] = []
    seen: set[str] = set()
    for chunk in page.split('<article class="Box-row">')[1:]:
        m = re.search(r'<h2[^>]*>\s*<a[^>]*href="/([^"]+)"', chunk)
        if not m:
            continue
        repo = m.group(1).strip().split("?")[0]
        if "/" not in repo or repo.split("/")[0] in SKIP_OWNERS:
            continue
        if repo in seen:
            continue
        dm = re.search(r'<p[^>]*class="[^"]*color-fg-muted[^"]*"[^>]*>(.*?)</p>', chunk, re.S)
        desc = html.unescape(re.sub(r"<[^>]+>", " ", dm.group(1))) if dm else ""
        desc = re.sub(r"https?://\S+", "", desc)
        desc = re.sub(r"\s+", " ", desc).strip()
        lm = re.search(r'itemprop="programmingLanguage">([^<]+)<', chunk)
        seen.add(repo)
        items.append({"repo": repo, "lang": lm.group(1) if lm else "", "desc": desc})
        if len(items) >= limit:
            break
    return items


def _fallback_search(timeout: int = 25) -> list[dict]:
    """trending 页面不可用时，用近 7 天新建仓库搜索兜底。"""
    since = time.strftime("%Y-%m-%d", time.localtime(time.time() - 7 * 86400))
    url = (
        "https://api.github.com/search/repositories"
        f"?q=created:%3E{since}&sort=stars&order=desc&per_page=15"
    )
    try:
        r = requests.get(
            url, headers=_headers({"Accept": "application/vnd.github+json"}), timeout=timeout
        )
        r.raise_for_status()
        out = []
        for it in r.json().get("items", []):
            desc = re.sub(r"\s+", " ", it.get("description") or "").strip()
            out.append(
                {
                    "repo": it.get("full_name", ""),
                    "lang": it.get("language") or "",
                    "desc": desc,
                }
            )
        return [i for i in out if i["repo"]]
    except Exception as exc:  # noqa: BLE001
        print(f"[github] 搜索回退失败: {exc}")
        return []


def fetch_trending(since: str = "daily", limit: int = 16, timeout: int = 25) -> tuple[list[dict], str]:
    """返回 (items, source_note)。items 为空表示抓取失败。"""
    url = f"https://github.com/trending?since={since}"
    try:
        r = requests.get(url, headers=_headers(), timeout=timeout)
        r.raise_for_status()
        items = _parse_trending_html(r.text, limit=limit)
        if items:
            return items, "GitHub Trending（今日）" if since == "daily" else "GitHub Trending（本周）"
    except Exception as exc:  # noqa: BLE001
        print(f"[github] trending 页面抓取失败: {exc}")
    items = _fallback_search(timeout=timeout)
    if items:
        return items, "GitHub 近7天新建（trending 不可用，已回退）"
    return [], ""


def enrich_descriptions(items: list[dict], timeout: int = 20) -> None:
    """给没有 description 的仓库补简介：先 API，再 README。"""
    for it in items:
        if it.get("desc"):
            continue
        repo = it["repo"]
        try:
            r = requests.get(
                f"https://api.github.com/repos/{repo}",
                headers=_headers({"Accept": "application/vnd.github+json"}),
                timeout=timeout,
            )
            if r.ok:
                d = (r.json().get("description") or "").strip()
                if d:
                    it["desc"] = re.sub(r"\s+", " ", d)
                    continue
        except Exception:  # noqa: BLE001
            pass
        try:
            r = requests.get(
                f"https://api.github.com/repos/{repo}/readme",
                headers=_headers({"Accept": "application/vnd.github.raw"}),
                timeout=timeout,
            )
            if r.ok:
                t = r.text.strip()
                if t.startswith("---"):
                    t = re.sub(r"(?s)^---.*?---\s*", "", t, count=1)
                t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)
                t = re.sub(r"<[^>]+>", " ", t)
                t = re.sub(r"[#*`>\[\]|]", " ", t)
                t = re.sub(r"\s+", " ", t).strip()
                if t:
                    it["desc"] = t[:200]
        except Exception:  # noqa: BLE001
            pass
        if it.get("desc"):
            continue
        # 最后兜底：仓库页面 <meta name="description">（API 限流时常走到这里）
        try:
            r = requests.get(f"https://github.com/{repo}", headers=_headers(), timeout=timeout)
            if r.ok:
                m = re.search(r'<meta name="description" content="([^"]+)"', r.text)
                if m:
                    d = html.unescape(m.group(1)).strip()
                    d = re.sub(r"\s+", " ", d)
                    if d and "contribute to" not in d.lower():
                        it["desc"] = d[:300]
        except Exception:  # noqa: BLE001
            pass
