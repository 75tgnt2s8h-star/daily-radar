---
name: daily-radar
description: 生成「每日精选」中文简报——抓 GitHub Trending 和 B站热门，用 LLM 翻译并逐条点评，输出 Markdown / 邮件 / Webhook。当用户说「来份今天的每日精选 / 早报 / 每日雷达」、想订阅 AI 热点、或要配置每天定时推送时使用。
---

# daily-radar · 每日精选

零服务器：一条 Python 命令，抓取 → 过滤 → LLM 摘要 → 输出。

## 何时用

- 用户说「今天有什么新项目 / 每日精选 / 早报 / 热点」
- 用户想每天定时收到一份 AI 圈简报
- 用户想把日报推到邮件 / 企业微信 / 钉钉

## 运行步骤

1. 确认目录里已有 `config.toml`（没有就 `cp config.example.toml config.toml`）
2. 确认环境变量里有 `DEEPSEEK_API_KEY`（或 config 里指定的那个）
3. 跑：

```bash
python -m daily_radar --stdout
```

## 常用参数

| 参数 | 作用 |
|---|---|
| `--no-llm` | 不调 LLM，只出原始列表 |
| `--no-github` | 只看 B站 |
| `--no-bilibili` | 只看 GitHub |
| `--stdout` | 打印到终端（要展示给用户时必须加） |
| `--date YYYY-MM-DD` | 指定日期标签 |

## 输出

`out/digest-YYYY-MM-DD.md`（Markdown）与 `out/digest-YYYY-MM-DD.txt`（纯文本）。

## 边界与排错

- 进程返回码 `2` = GitHub 和 B站两边都抓取失败（此时不写文件、不发邮件）。
  可等 30 分钟重跑：`python -m daily_radar || (sleep 1800 && python -m daily_radar)`
- B站返回 `-352` 或空列表：通常是 cookie/风控，脚本会自动退避重试并换备用接口。
- 没有 `DEEPSEEK_API_KEY`：脚本不会崩，但所有条目只有英文原文。要中文就配 key。
- 邮件发不出去：QQ 邮箱要在网页端开 SMTP 并填**授权码**（不是登录密码）。
