<div align="center">

# OctoPost 双栖发布

### One video. Eight platforms. Chinese *and* global — the $29/month tools can't do both.

### 一条视频，八个平台。中文+海外双栖——月费$29的工具做不到。

**Bilibili · Xiaohongshu · Douyin** 🇨🇳 &nbsp;+&nbsp; **Instagram · Facebook · X · YouTube · TikTok** 🌍

Open source · self-hosted · free · AI-video native
开源免费 · 自托管 · 为AI视频而生

> **花钱生成的视频，不要浪费。**
> **You paid to generate these videos. Don't waste them sitting in a folder.**

**English** · [中文说明](README_ZH.md)

</div>

> [!NOTE]
> **Honest status — what works today:** OctoPost v0.1 is a **planner +
> MCP server**, not yet a one-click publisher. The manifest queue,
> validation, rate-limit-spaced dry-run planning, per-platform publish
> checklists, cost ledger and the MCP tools for AI agents all work and
> are tested. The **executors** that actually click/upload (browser-fill
> for X/YouTube/TikTok, API for Instagram/Facebook, fill-only form
> drivers for Bilibili/Xiaohongshu/Douyin) are on the
> [roadmap](#roadmap--路线图) — today you (or your agent, in your own
> logged-in session) publish from the checklists OctoPost prepares.
>
> And one thing will never change: on Chinese platforms OctoPost is
> **fill-only by design — a human clicks publish**. That is a safety
> feature, not a missing feature. Automated submit clicks trigger
> risk control; retries get accounts banned. We learned that the hard
> way so the tool doesn't have to relearn it on your account.

---

## The problem / 痛点

You generated a film. It cost real money — generation points, retries, the
failed takes you paid for too. Now it has to go *everywhere*, and every
platform is its own little war:

- Post a second Bilibili video minutes after the first → **rate-limited**.
- Click submit by automation on a Chinese platform → risk-control rejection.
  Retry it → **account ban** (we learned this the hard way; appeal granted,
  lesson kept).
- Instagram scheduling → **403 "Content scheduling is not available for
  this account."** 429 means stop everything.
- Every platform wants a different title length, caption, cover, and a
  different AI-disclosure switch — Bilibili's 含AI生成内容 checkbox,
  YouTube's altered-content Yes, TikTok's AI label, plain caption text on X.
- The hosted schedulers charge **~$29/month** and cover **zero** Chinese
  platforms. The Chinese tools cover **zero** global ones. If your audience
  lives on both sides, you are the integration layer. Manually. Eight times.

生成一条片子花的是真金白银——积分、重跑、失败的版本都算钱。然后它得
发到所有平台，而每个平台都是战场：B站连发第二条就限速；国内平台自动化
点投稿触发风控、重试挨封号（我们真挨过，申诉回来，教训留下）；IG排期
直接403；每个平台标题长度、文案、封面、AI声明开关全不一样。海外托管
工具月费约$29且**一个中文平台都没有**，中文工具又**一个海外平台都没有**。
观众在两边的人，只能自己当集成层，手动发八遍。

**OctoPost is the thin scheduler that lives in both habitats.**
**OctoPost就是那个双栖的薄调度层。**

## How it compares / 对比

| | OctoPost | Postiz | WoopSocial & co. | 麦田 |
|---|---|---|---|---|
| Bilibili / Xiaohongshu / Douyin | ✅ | ❌ | ❌ | ✅ |
| Instagram / Facebook / X / YouTube / TikTok | ✅ | ✅ | ✅ | 部分 |
| **Chinese + global in one queue** | ✅ | ❌ | ❌ | ❌ |
| AI-video native (disclosure per platform, cost ledger) | ✅ | ❌ | ❌ | ❌ |
| Rate-limit spacing built in (learned from real bans) | ✅ | 部分 | 部分 | 部分 |
| Fill-only, human clicks publish on CN platforms | ✅ | — | — | ✅ |
| Price | **Free, MIT** (hosted $19 target) | $29/mo hosted | paid tiers | Free |

Postiz is great — for one habitat. 麦田 is great — for the other.
OctoPost is for creators whose audience, like their films, crosses over.

## Born from a real batch / 真实故事

This isn't a weekend idea. It's the tool we needed on the morning we had
**eight finished AI short films** — 1,110 generation points of them,
including two expensive failures (a one-sentence prompt that burned 270
points; a story summarized into women carrying sausage baskets, another
270) — and a simple rule: *we spent the money creating these videos,
don't waste them.*

So film #1 went to Bilibili, Instagram, X, YouTube and Facebook in one
morning. Film #2 hit Bilibili's rate limit. Instagram refused scheduling
with a 403. Every platform needed its own caption, cover and AI checkbox.
OctoPost is that morning, turned into software: one manifest, spaced
slots that respect each platform's limits, disclosure handled per
platform, and a ledger that tells you what each usable second cost —
failures included.

这不是周末拍脑袋的想法。某个早上我们手里有**8条做完的AI短片**——
1,110个生成积分，含两次昂贵的失败（一句话提示词烧掉270分；故事被概括
成提篮子散步，又270分）——和一条简单规矩：*花钱做的视频，不要浪费。*
第1条一上午发了B站/IG/X/YouTube/Facebook；第2条撞上B站限速；IG排期
403拒绝；每个平台文案、封面、AI声明各搞一套。OctoPost就是把那个早上
做成软件：一个清单、尊重各平台限速的间隔排期、逐平台AI声明、还有一本
账——每秒可用画面花了多少钱，失败也算。

## What it does / 功能

- 📋 **One manifest, eight platforms** — video, cover, per-platform
  titles/captions, AI disclosure, cost. JSON (no dependencies) or YAML.
  一个清单管八个平台。
- ⏱️ **Spacing is the product** — global gap + per-platform minimum
  interval + daily cap, tuned from real rate limits and one real ban.
  `plan` is always a dry run you read before anything goes out.
  间隔排期就是产品本身——限速和封号换来的参数。
- 🤖 **AI-disclosure native** — required in the manifest; each adapter
  knows its platform's mechanism, and `validate` flags captions that
  never say AI生成 where the caption *is* the disclosure.
  AI声明原生：逐平台开关，校验兜底。
- 💸 **Generation-cost ledger** — money and/or points + usable seconds →
  cost per usable second, failures included. Know if a film paid for
  itself. 生成成本账本：失败也入账。
- ✋ **Fill-only where it matters** — Bilibili / Xiaohongshu / Douyin are
  fill-only: OctoPost prepares everything, **a human clicks publish**.
  No rule-bypassing, no risk-control roulette.
  国内平台只填表，人点发布——不跟风控赌。
- 🧾 **Publish checklists** — `prepare` emits the verified step list per
  platform (the traps included: MIME-dropping uploaders, paste that
  doesn't register, golden posting windows).
  逐平台发布清单，踩过的坑都写在里面。

## Quickstart / 快速开始

Python 3.10+, standard library only. No install, no account, no card.

```sh
git clone https://github.com/huaban28/OctoPost
cd OctoPost
pip install -e .          # optional: gives you `octopost` + `octopost-mcp` commands
python3 -m octopost --queue examples/batch-8.json list
python3 -m octopost --queue examples/batch-8.json plan --start 2026-12-15T09:00:00-08:00
```

Real output from our own 8-film batch:

```text
01-bingmeishi     双人份冰美式：她每年只点一杯双人份        platforms=bilibili,instagram,facebook,x,youtube cost=180pts
04-time-rift      时间裂缝：永恒的一秒，还是流动的一生        platforms=bilibili,instagram,facebook,x,youtube cost=270pts
05-xueye-failed   雪夜护镖（失败版）：一句话提示词坑了270分    platforms=bilibili,instagram,facebook,x,youtube cost=270pts
...
ledger: 1110.0 points, 365.0 usable seconds, 3.041 pts/usable-sec

2026-12-15T09:00:00-08:00  bilibili   01-bingmeishi  [fill-only HUMAN-CLICK] 双人份冰美式…
2026-12-15T09:30:00-08:00  instagram  01-bingmeishi  [api]     双人份冰美式…
2026-12-15T10:30:00-08:00  x          01-bingmeishi  [browser] 双人份冰美式…
2026-12-15T12:00:00-08:00  bilibili   02-huanxihuanhao [fill-only HUMAN-CLICK] 还没洗好…
```

Add your own film in one command:

```sh
python3 -m octopost --queue queue.json add \
  --video videos/my-film.mp4 --cover videos/my-film-cover.jpg \
  --title "我的短片" --platforms bilibili,instagram,x,youtube \
  --ai-generated --caption "AI生成短片 #AI短片" \
  --cost-points 270 --usable-seconds 45
python3 -m octopost --queue queue.json validate
python3 -m octopost --queue queue.json plan --spacing-minutes 30
python3 -m octopost adapters
```

Schema: [docs/manifest.md](docs/manifest.md) ·
Platform guardrails & incident notes: [docs/platforms.md](docs/platforms.md) ·
Security & privacy (local-first, token handling, threat model):
[docs/security.md](docs/security.md)

## Publish tracking / 发布追踪

Eight films x eight platforms is 64 cells of "did that one go out yet?"
OctoPost keeps an append-only JSONL ledger (`publish-log.jsonl`): one
record per publish event — video, platform, status
(`planned`/`filled`/`published`/`processing`/`failed`), timestamp, URL,
optional views/likes. A status change is a new record, never an edit;
the latest record per (video, platform) is the current truth.

```sh
python3 -m octopost track 01-bingmeishi bilibili published \
  --url https://www.bilibili.com/video/BV1mCUFzXEJo/
python3 -m octopost track 02-huanxihuanhao bilibili filled --note rate-limited
python3 -m octopost --queue examples/batch-8.json \
  --log examples/publish-log.jsonl status   # video x platform matrix
python3 -m octopost --queue examples/batch-8.json \
  --log examples/publish-log.jsonl report   # matrix + counts + URLs
python3 -m octopost --queue examples/batch-8.json \
  --log examples/publish-log.jsonl dashboard  # pretty dashboard.html, click a cell
```

The seeded example is real: film #1 published to Bilibili, Instagram, X
and YouTube on 2026-12-14 (Facebook still processing), film #2 filled
on Bilibili and stopped by the rate limit — exactly the state the
matrix exists to make visible. Agents record and query the same ledger
via the `octopost_track` / `octopost_status` MCP tools.

## For AI agents (MCP) / 给AI Agent用

OctoPost ships an [MCP](https://modelcontextprotocol.io) server, so the
agent that just generated your film can queue it for distribution in the
same breath — no shelling out, no copy-pasting titles into eight forms.
Standard library only, stdio transport, same guardrails as the CLI:
`plan` is a dry run, nothing publishes itself, and Bilibili /
Xiaohongshu / Douyin stay fill-only with a human clicking publish.

生成视频的Agent顺手就能把片子排进分发队列——不用切终端，不用把标题
往八个表单里粘。纯标准库，stdio传输，规矩和CLI一样：排期是dry run，
什么都不会自己发出去，国内平台只填表、人点发布。

| Tool | What the agent does with it |
|---|---|
| `octopost_add` | Queue a finished film (platforms, cover, AI flag, generation cost) |
| `octopost_list` | See the queue + cost ledger |
| `octopost_validate` | AI disclosure, title/caption limits, cover requirements |
| `octopost_plan` | Rate-limit-spaced dry-run schedule, human-click slots flagged |
| `octopost_prepare` | Per-platform publish checklist, traps included |
| `octopost_adapters` | Platform modes, guards, disclosure mechanisms |
| `octopost_track` | Append a publish event (status, URL, views/likes) to the ledger |
| `octopost_status` | Video x platform matrix + counts: what is live where |

Register it with any MCP client (Claude Code, Cursor, …):

```json
{
  "mcpServers": {
    "octopost": {
      "command": "python3",
      "args": ["-m", "octopost.mcp_server", "--queue", "/path/to/queue.json"],
      "env": { "PYTHONPATH": "/path/to/octopost" }
    }
  }
}
```

Then the whole loop is one conversation: *"I generated a 45s film, 270
points, queue it for Bilibili/IG/X/YouTube and show me the plan"* — the
agent adds, validates, plans around each platform's rate limits, and
hands you the checklists. You click publish where a human should.

一句话闭环：「刚生成一条45秒的片子，270分，排上B站/IG/X/YouTube，
给我看排期」——Agent入队、校验、避开各平台限速排好、把清单递给你。
该人点的发布，还是人点。

## Status / 状态

**MVP v0.1** — manifest queue, validation, spaced dry-run planning,
adapter checklists, MCP server for AI agents (19/19 tests). Adapters emit verified checklists for a
human or an agent in the owner's own session/API. OctoPost does not
bypass any platform's rules, rate limits, or risk controls — it is
designed around them.

MVP v0.1：清单队列、校验、间隔排期、适配器清单、给AI Agent的MCP
服务（19/19测试通过）。
不绕过任何平台规则/限速/风控——它是绕着它们设计的。

## Roadmap / 路线图

- [ ] Browser-fill executors for X / YouTube / TikTok (owner's session)
- [ ] API executors for Instagram / Facebook where the account allows
- [ ] Fill-only form drivers for Bilibili / Xiaohongshu / Douyin
- [ ] Per-platform caption rewriting (B站长标题 / X短句 / 小红书干货体)
- [ ] Cover multi-size crops (9:16 / 4:5 / 16:9) from one still
- [ ] Golden-window presets (Xiaohongshu Beijing 11:00–13:00 / 17:00–21:00)
- [ ] Director Desk → OctoPost: generation finished, distribution queued
- [ ] Analytics回流：which platform actually ran, per film, vs its cost
- [ ] Hosted Pro — **$19/mo or $190/yr**; Agency $49/mo, undercutting the $29 habitat-locked tools

## GitHub topics / 仓库标签

Suggested repository topics (Settings → Topics):

`video-publishing` `cross-posting` `social-media-scheduler` `mcp`
`model-context-protocol` `ai-agents` `ai-video` `bilibili`
`xiaohongshu` `douyin` `instagram` `youtube-shorts` `tiktok`
`content-distribution` `open-source` `python`

## License

MIT — see [LICENSE](LICENSE). Built by **Petalworks**, by a creator who
got rate-limited, 403'd, and banned once, and wrote it all down so the
tool remembers.

由Petalworks打造——作者被限速过、被403过、被封过一次，全写进工具里，
让它替你记住。


## Waitlist

Want launch/update news? [Join the waitlist](https://petalworks.pages.dev/waitlist/?product=octopost&source=github-octopost) — one welcome email, then only real news. No spam, unsubscribe anytime.
