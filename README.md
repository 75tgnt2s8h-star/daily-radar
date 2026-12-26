# daily-radar · 每日精选

> 你的中文 AI 每日雷达：抓 GitHub Trending + B站热门 → LLM 翻译点评 → 一份每天早上的中文简报。
> 一条命令跑完，零服务器、零费用（用的是你自己的 API key）。

```
python -m daily_radar
```

## 它做什么

| 步骤 | 说明 |
|---|---|
| 1. 抓取 | GitHub Trending（日榜/周榜，页面挂了自动回退 API）+ B站热门（只留科技/知识类） |
| 2. 过滤 | 黑名单剔掉游戏、破解、NSFW；白名单（ai/llm/agent/cli/...）加分排序 |
| 3. 摘要 | 用任意 OpenAI 兼容 LLM：英文简介翻中文 + 每条一句「这玩意儿能用来干嘛」 |
| 4. 输出 | Markdown + 纯文本，可写文件、发邮件、发 Webhook（企业微信/钉钉） |

实测效果见 [examples/sample-digest.md](examples/sample-digest.md)。

## 快速开始

```bash
git clone https://github.com/75tgnt2s8h-star/daily-radar.git
cd daily-radar
pip install -r requirements.txt

cp config.example.toml config.toml      # 按需改：模型、条数、推送方式
export DEEPSEEK_API_KEY=sk-xxx           # 或 OpenAI 兼容接口的 key

python -m daily_radar --stdout           # 跑一次，看结果
```

不想用 LLM？加 `--no-llm`，只出原始英文列表。

## 配置（config.toml）

```toml
[llm]
base_url = "https://api.deepseek.com"   # 任何 OpenAI 兼容接口
model = "deepseek-chat"
api_key_env = "DEEPSEEK_API_KEY"

[sources.github]
enabled = true
since = "daily"      # daily | weekly
top_n = 10
blacklist = [...]    # 命中即丢弃
whitelist = [...]    # 命中越多排越前

[sources.bilibili]
limit = 20
categories = ["数码", "科学科普", "计算机技术", ...]

[deliver]
output_dir = "out"
file = true

[deliver.email]
enabled = true
smtp_host = "smtp.qq.com"   # QQ 邮箱填授权码，不是登录密码
username = "you@qq.com"
to = "you@qq.com"
password_env = "SMTP_PASSWORD"

[deliver.webhook]
enabled = false
url = ""
```

## 命令行参数

```
--config PATH      配置文件（默认 ./config.toml）
--date YYYY-MM-DD  日期标签（默认今天）
--no-llm           不调 LLM
--no-github        跳过 GitHub
--no-bilibili      跳过 B站
--stdout           打印到终端
--no-save          不写文件
--no-mail          不发邮件
```

两边都抓取失败时**不发空简报**，进程返回码 2——方便定时任务判断。

## 每天自动跑

**Linux / macOS（cron）**

```cron
30 22 * * * cd /path/to/daily-radar && /usr/bin/python3 -m daily_radar >> run.log 2>&1
```

**Windows（计划任务）**

```bat
schtasks /create /tn DailyRadar /tr "powershell -NoProfile -Command cd D:\daily-radar; python -m daily_radar" /sc daily /st 22:30 /f
```

> 注意：任务要有 `DEEPSEEK_API_KEY` / `SMTP_PASSWORD` 环境变量。Windows 上可以写成 `.bat` 文件先 `set` 再跑，不要在 `schtasks` 参数里塞环境变量。
> 开机补跑时网络没就绪会空跑——建议脚本里加一个重试（见下）。

**失败重试（可选）**：第一次返回码为 2 就 30 分钟后重跑一次：

```bash
python -m daily_radar || (sleep 1800 && python -m daily_radar)
```

## 作为 Agent Skill 使用

`SKILL.md` 放在仓库根目录，Claude Code / Codex / Cursor 等支持 skills 的客户端可以直接加载：

- Claude Code：`~/.claude/skills/daily-radar/SKILL.md`
- Minis：`/var/minis/skills/daily-radar/SKILL.md`

之后说一句「来份今天的每日精选」，agent 就会调它。

## 为什么不用别人现成的？

像 Horizon 这样的项目很好，但它是完整的应用，要自己部署一堆东西。daily-radar 的定位是：

- **只做一件事**：读简报
- **中文友好**：英文描述自动翻译，还带一句人话点评
- **可被 agent 调用**：一个 SKILL.md 就接进 Claude Code / Codex / Cursor
- **150 行纯 Python**：没有框架、没有数据库、改起来没负担

## 致谢

参考了 [Horizon](https://github.com/Thysrael/Horizon) 的思路，以及「每日精选」在 Windows 上跑了几百次的实战经验（B站 cookie、退避重试、空简报不发）。

## License

MIT
