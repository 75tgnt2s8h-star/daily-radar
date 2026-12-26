"""GitHub 条目的过滤与排序（剔除游戏/破解类，AI/工具类优先）。"""

from __future__ import annotations

DEFAULT_BLACKLIST = [
    "game", "gaming", "gta", "emulator", "recompil", "cheat", "crack",
    "mod menu", "onlyfans", "nsfw", "porn", "bypass", "0day", "exploit",
    "piracy", "torrent", "rom hack", "nintendo", "playstation", "xbox",
]

DEFAULT_WHITELIST = [
    "ai", "llm", "agent", "gpt", "model", "cli", "sdk", "api", "framework",
    "library", "tool", "python", "rust", "docker", "kubernetes", "database",
    "compiler", "tutorial", "course", "learn", "rag", "inference", "mcp",
]


def filter_and_rank(
    items: list[dict],
    blacklist: list[str] | None = None,
    whitelist: list[str] | None = None,
    top_n: int = 10,
) -> list[dict]:
    bl = [w.lower() for w in (blacklist if blacklist is not None else DEFAULT_BLACKLIST)]
    wl = [w.lower() for w in (whitelist if whitelist is not None else DEFAULT_WHITELIST)]

    ranked: list[tuple[int, int, dict]] = []
    for idx, it in enumerate(items):
        text = f"{it.get('repo', '')} {it.get('desc', '')}".lower()
        if any(b in text for b in bl):
            continue
        score = sum(1 for w in wl if w in text)
        ranked.append((score, idx, it))

    ranked.sort(key=lambda x: (-x[0], x[1]))
    return [it for _, _, it in ranked[:top_n]]
