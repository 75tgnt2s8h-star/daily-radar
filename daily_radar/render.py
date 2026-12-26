"""把抓取结果渲染成 Markdown 与纯文本。"""

from __future__ import annotations


def _fmt_view(n: int | str) -> str:
    try:
        n = int(n)
    except Exception:  # noqa: BLE001
        return str(n)
    if n >= 10000:
        return f"{n / 10000:.1f}万"
    return str(n)


def render_markdown(
    date: str,
    gh_items: list[dict],
    bl_items: list[dict],
    gh_note: str = "",
    gh_failed: bool = False,
    bl_failed: bool = False,
) -> str:
    lines = [f"# 每日精选 · {date}", ""]
    src = []
    if gh_note:
        src.append(gh_note)
    src.append("B站热门（科技/知识类）")
    lines.append("> 来源：" + " · ".join(src))
    lines.append("")

    lines.append("## 🔥 GitHub Trending")
    lines.append("")
    if gh_failed:
        lines.append("> ⚠️ 抓取失败")
    elif not gh_items:
        lines.append("> （今日无符合条件条目）")
    for i, it in enumerate(gh_items, 1):
        lang = f" `{it['lang']}`" if it.get("lang") else ""
        lines.append(f"{i}. **[{it['repo']}](https://github.com/{it['repo']})**{lang}")
        if it.get("zh") or it.get("desc"):
            lines.append(f"   {it.get('zh') or it.get('desc')}")
        if it.get("use"):
            lines.append(f"   - 看点：{it['use']}")
    lines.append("")

    lines.append("## 📺 B站热门 · 科技/知识类")
    lines.append("")
    if bl_failed:
        lines.append("> ⚠️ 抓取失败")
    elif not bl_items:
        lines.append("> （今日无符合分类的条目）")
    for v in bl_items:
        lines.append(
            f"- **{v['date']}** [{v['tname']}] [{v['title']}]({v['url']}) — "
            f"{v['owner']} · {_fmt_view(v['view'])}播放"
        )
    lines.append("")
    return "\n".join(lines)


def render_text(
    date: str,
    gh_items: list[dict],
    bl_items: list[dict],
    gh_note: str = "",
    gh_failed: bool = False,
    bl_failed: bool = False,
) -> str:
    lines = [f"每日精选 {date}", f"来源：{gh_note or 'GitHub'} · B站热门", ""]
    lines.append("=== GitHub ===")
    if gh_failed:
        lines.append("[抓取失败]")
    for i, it in enumerate(gh_items, 1):
        lines.append(f"{i}. {it['repo']} — {it.get('zh') or it.get('desc') or ''}")
        if it.get("use"):
            lines.append(f"   看点：{it['use']}")
        lines.append(f"   https://github.com/{it['repo']}")
    lines.append("")
    lines.append("=== B站热门 · 科技/知识类 ===")
    if bl_failed:
        lines.append("[抓取失败]")
    for v in bl_items:
        lines.append(
            f"{v['date']} [{v['tname']}] {v['title']} | {v['owner']} | {_fmt_view(v['view'])}播放"
        )
        lines.append(v["url"])
    return "\n".join(lines)
