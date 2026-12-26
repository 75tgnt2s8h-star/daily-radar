"""LLM 摘要：把 GitHub 描述翻成中文，并写一句「这玩意儿能用来干嘛」。

任何 OpenAI 兼容接口都能用（DeepSeek / OpenAI / 本地 vLLM…）。
"""

from __future__ import annotations

import json
import os
import re

import requests

TRANSLATE_SYS = (
    "You are a translation engine. Translate each \"text\" (English GitHub repo descriptions, "
    "may be truncated mid-sentence) into concise Simplified Chinese. Keep technical terms, "
    "product names, languages and code in original form (Rust, Python, CLI, LLM, MCP, API...). "
    "Fix obvious truncation by translating what is there. Output ONLY strict JSON: "
    "{\"items\":[{\"id\":<id>,\"zh\":\"<translation>\"}]}. No markdown fences, no explanation."
)

COMMENT_SYS = (
    "You are a pragmatic senior engineer briefing a Chinese developer on trending GitHub repos. "
    "For each item (repo, lang, Chinese description) write \"use\": ONE sentence in Simplified "
    "Chinese, max 30 characters, saying concretely what it is good for, who should look at it, "
    "or whether it is worth attention. Be specific: name the problem it solves or what you "
    "would use it to do. Do NOT restate the description and do NOT use marketing words "
    "(强大, 革命性, 一站式, 赋能). If it is a toy, a demo, a meme or a hot-topic bandwagon with "
    "little practical value, say so plainly (e.g. \"偏玩具，看看就好\"). Output ONLY strict JSON: "
    "{\"items\":[{\"id\":<id>,\"use\":\"<sentence>\"}]}. No markdown fences, no explanation."
)


def _llm_cfg(cfg: dict) -> tuple[str, str, str]:
    llm = cfg.get("llm", {})
    base_url = (llm.get("base_url") or "https://api.deepseek.com").rstrip("/")
    model = llm.get("model") or "deepseek-chat"
    key = os.environ.get(llm.get("api_key_env") or "DEEPSEEK_API_KEY", "")
    return base_url, model, key


def _chat(cfg: dict, system: str, user_content: str, max_tokens: int, temperature: float) -> str:
    base_url, model, key = _llm_cfg(cfg)
    if not key:
        return ""
    payload = {
        "model": model,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user_content},
        ],
    }
    try:
        r = requests.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json=payload,
            timeout=180,
        )
        r.raise_for_status()
        return (r.json()["choices"][0]["message"]["content"] or "")
    except Exception as exc:  # noqa: BLE001
        print(f"[llm] 调用失败: {exc}")
        return ""


def _parse_items(content: str) -> list[dict]:
    if not content:
        return []
    c = content.replace("```json", "").replace("```", "").strip()
    a, b = c.find("{"), c.rfind("}")
    if a >= 0 and b > a:
        c = c[a : b + 1]
    try:
        return (json.loads(c) or {}).get("items", []) or []
    except Exception:  # noqa: BLE001
        return []


def translate_texts(texts: list[str], cfg: dict) -> list[str]:
    """批量翻译；返回与输入等长的列表，失败项为空串。"""
    res = [""] * len(texts)
    todo = [{"id": i, "text": t} for i, t in enumerate(texts) if t]
    if not todo:
        return res
    content = _chat(
        cfg, TRANSLATE_SYS, json.dumps(todo, ensure_ascii=False), max_tokens=3000, temperature=0.2
    )
    n = 0
    for it in _parse_items(content):
        try:
            i = int(it.get("id", -1))
        except Exception:  # noqa: BLE001
            continue
        zh = it.get("zh") or ""
        if 0 <= i < len(res) and zh:
            res[i] = re.sub(r"\s+", " ", str(zh)).strip()
            n += 1
    print(f"[llm] 翻译 {n}/{len(todo)}")
    return res


def comment_items(items: list[dict], cfg: dict) -> list[str]:
    """给每条 GitHub item 一句中文点评（<=30 字）。"""
    if not items:
        return []
    payload = []
    for i, it in enumerate(items):
        payload.append(
            {
                "id": i,
                "repo": it.get("repo", ""),
                "lang": it.get("lang", ""),
                "desc": it.get("zh") or it.get("desc", ""),
            }
        )
    content = _chat(
        cfg,
        COMMENT_SYS,
        json.dumps(payload, ensure_ascii=False),
        max_tokens=2000,
        temperature=0.3,
    )
    res = [""] * len(items)
    n = 0
    for it in _parse_items(content):
        try:
            i = int(it.get("id", -1))
        except Exception:  # noqa: BLE001
            continue
        use = re.sub(r"\s+", " ", str(it.get("use") or "")).strip()
        if 0 <= i < len(res) and use:
            res[i] = use
            n += 1
    print(f"[llm] 点评 {n}/{len(items)}")
    return res
