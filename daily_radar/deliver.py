"""输出与推送：本地文件、SMTP 邮件、通用 Webhook。"""

from __future__ import annotations

import os
import smtplib
from email.message import EmailMessage
from pathlib import Path

import requests


def save_output(out_dir: Path, date: str, md: str, text: str) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    p = out_dir / f"digest-{date}.md"
    p.write_text(md, encoding="utf-8")
    (out_dir / f"digest-{date}.txt").write_text(text, encoding="utf-8")
    return p


def send_email(cfg_email: dict, subject: str, body: str) -> bool:
    host = cfg_email.get("smtp_host", "")
    port = int(cfg_email.get("smtp_port", 587))
    user = cfg_email.get("username") or os.environ.get("SMTP_USER", "")
    password = os.environ.get(cfg_email.get("password_env") or "SMTP_PASSWORD", "")
    to = cfg_email.get("to") or user
    if not (host and user and password and to):
        print("[mail] 配置不完整，跳过")
        return False
    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = user
        msg["To"] = to
        msg.set_content(body)
        with smtplib.SMTP(host, port, timeout=30) as s:
            s.starttls()
            s.login(user, password)
            s.send_message(msg)
        print(f"[mail] 已发送 -> {to}")
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"[mail] 发送失败: {exc}")
        return False


def post_webhook(cfg_webhook: dict, text: str) -> bool:
    url = cfg_webhook.get("url") or os.environ.get(cfg_webhook.get("url_env") or "WEBHOOK_URL", "")
    if not url:
        print("[webhook] 未配置 url，跳过")
        return False
    limit = int(cfg_webhook.get("max_chars", 3800))
    payload = cfg_webhook.get("payload") or {"msgtype": "text", "text": {"content": text[:limit]}}
    try:
        r = requests.post(url, json=payload, timeout=20)
        print(f"[webhook] {r.status_code}")
        return r.ok
    except Exception as exc:  # noqa: BLE001
        print(f"[webhook] 发送失败: {exc}")
        return False
