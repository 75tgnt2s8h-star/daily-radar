from __future__ import annotations

import os
import tomllib
from pathlib import Path

DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "config.toml"


def load_config(path: str | Path | None = None) -> dict:
    """读取 TOML 配置；字段缺失时由调用方用 .get() 兜底。"""
    p = Path(path) if path else DEFAULT_CONFIG
    if not p.exists():
        raise SystemExit(
            f"找不到配置文件: {p}\n"
            "请把 config.example.toml 复制为 config.toml 后按注释填写。"
        )
    with p.open("rb") as f:
        return tomllib.load(f)


def get_env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


def require_env(name: str, hint: str = "") -> str:
    v = os.environ.get(name, "")
    if not v:
        raise SystemExit(f"缺少环境变量 {name}。{hint}")
    return v
