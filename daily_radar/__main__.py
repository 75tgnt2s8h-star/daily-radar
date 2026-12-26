"""命令行入口：python -m daily_radar"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import load_config
from .deliver import post_webhook, save_output, send_email
from .filters import filter_and_rank
from .render import render_markdown, render_text
from .sources.bilibili import fetch_popular
from .sources.github_trending import enrich_descriptions, fetch_trending
from .summarize import comment_items, translate_texts


def _short_desc(s: str, limit: int = 300) -> str:
    """截断到 limit 字符，保留一个省略号（避免翻到一半被切断）。"""
    s = " ".join(s.split())
    if len(s) <= limit:
        return s
    return s[: limit - 1].rstrip(" ,.;:，。；：") + "…"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="daily-radar",
        description="每日精选：GitHub Trending + B站热门 → 中文摘要 → 邮件/文件/Webhook",
    )
    p.add_argument("--config", default=None, help="配置文件路径（默认 ./config.toml）")
    p.add_argument("--date", default=None, help="日期标签，默认今天（YYYY-MM-DD）")
    p.add_argument("--no-llm", action="store_true", help="不调用 LLM（不翻译、不点评）")
    p.add_argument("--no-github", action="store_true", help="跳过 GitHub 源")
    p.add_argument("--no-bilibili", action="store_true", help="跳过 B站源")
    p.add_argument("--stdout", action="store_true", help="打印到终端")
    p.add_argument("--no-save", action="store_true", help="不写文件")
    p.add_argument("--no-mail", action="store_true", help="不发邮件")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    cfg = load_config(args.config)

    date = args.date or __import__("datetime").date.today().isoformat()

    src_cfg = cfg.get("sources", {})
    gh_cfg = src_cfg.get("github", {})
    bl_cfg = src_cfg.get("bilibili", {})

    # ---------- 1. GitHub ----------
    gh_items: list[dict] = []
    gh_note = ""
    if not args.no_github:
        raw, gh_note = fetch_trending(
            since=gh_cfg.get("since", "daily"),
            limit=int(gh_cfg.get("fetch_limit", 16)),
        )
        if raw:
            gh_items = filter_and_rank(
                raw,
                blacklist=gh_cfg.get("blacklist"),
                whitelist=gh_cfg.get("whitelist"),
                top_n=int(gh_cfg.get("top_n", 10)),
            )
            enrich_descriptions(gh_items)

    # ---------- 2. B站 ----------
    bl_items: list[dict] = []
    if not args.no_bilibili:
        bl_items = fetch_popular(
            categories=bl_cfg.get("categories"),
            limit=int(bl_cfg.get("limit", 20)),
        )

    # ---------- 3. LLM ----------
    if not args.no_llm and gh_items:
        texts = [_short_desc(it.get("desc") or "") for it in gh_items]
        zh = translate_texts(texts, cfg)
        for it, z in zip(gh_items, zh):
            if z:
                it["zh"] = z
        uses = comment_items(gh_items, cfg)
        for it, u in zip(gh_items, uses):
            if u:
                it["use"] = u

    # ---------- 4. 渲染 ----------
    gh_failed = (not args.no_github) and not gh_items
    bl_failed = (not args.no_bilibili) and not bl_items

    md = render_markdown(date, gh_items, bl_items, gh_note, gh_failed, bl_failed)
    text = render_text(date, gh_items, bl_items, gh_note, gh_failed, bl_failed)

    if args.stdout or not (cfg.get("deliver") or {}).get("file", True):
        print(text)

    # 两边都失败 → 不发空简报
    if gh_failed and bl_failed:
        print("[fail] GitHub 和 B站都抓取失败，不发送。", file=sys.stderr)
        return 2

    # ---------- 5. 输出 ----------
    deliver = cfg.get("deliver", {})
    out_dir = Path(deliver.get("output_dir") or "out")
    if not args.no_save and deliver.get("file", True):
        p = save_output(out_dir, date, md, text)
        print(f"[out] {p}")

    if not args.no_mail:
        em = deliver.get("email") or {}
        if em.get("enabled"):
            send_email(em, f"每日精选 · {date}", text)

    wh = deliver.get("webhook") or {}
    if wh.get("enabled"):
        post_webhook(wh, text)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
