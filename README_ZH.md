<div align="center">

# OctoPost 双栖发布

### 一条视频，八个平台。中文+海外双栖——月费$29的工具做不到。

**哔哩哔哩 · 小红书 · 抖音** 🇨🇳 &nbsp;+&nbsp; **Instagram · Facebook · X · YouTube · TikTok** 🌍

开源免费 · 自托管 · 为AI视频而生

> **花钱生成的视频，不要浪费。**

[English](README.md) · **中文说明**

</div>

> [!NOTE]
> **诚实状态——现在能用什么：** OctoPost v0.1 是**排期规划器 + MCP
> 服务**，还不是一键发布器。清单队列、校验、避限速的间隔排期
> （dry run）、逐平台发布清单、生成成本账本、给AI Agent用的MCP
> 工具都已可用且有测试。真正去点击/上传的**执行器**（X/YouTube/
> TikTok浏览器填表、Instagram/Facebook API、B站/小红书/抖音只填表
> 驱动）在[路线图](#路线图)里——今天发布这一步，由你（或你的
> Agent在你自己登录的会话里）照着OctoPost准备好的清单完成。
>
> 有一条永远不变：国内平台OctoPost**只填表，人点发布**。这是安全
> 设计，不是功能缺失。自动化点投稿会触发风控，重试会封号——这个
> 教训我们已经替你交过学费了。

---

## 痛点

生成一条片子花的是真金白银——积分、重跑、失败的版本都算钱。然后
它得发到所有平台，而每个平台都是战场：

- B站连发第二条，间隔太短 → **限速**。
- 国内平台自动化点投稿 → 风控拒绝；重试 → **封号**（我们真挨过，
  申诉回来，教训留下）。
- Instagram排期 → **403「此账号不支持内容排期」**；429意味着全部停。
- 每个平台标题长度、文案、封面、AI声明开关全不一样：B站的
  「含AI生成内容」勾选、YouTube的合成内容披露、TikTok的AI标签、
  X上只能写进文案。
- 海外托管工具月费约**$29**，且**一个中文平台都没有**；中文工具又
  **一个海外平台都没有**。观众在两边的人，只能自己当集成层，
  手动发八遍。

**OctoPost就是那个双栖的薄调度层。**

## 对比

| | OctoPost | Postiz | WoopSocial等 | 麦田 |
|---|---|---|---|---|
| B站 / 小红书 / 抖音 | ✅ | ❌ | ❌ | ✅ |
| Instagram / Facebook / X / YouTube / TikTok | ✅ | ✅ | ✅ | 部分 |
| **中文+海外一个队列** | ✅ | ❌ | ❌ | ❌ |
| AI视频原生（逐平台声明、成本账本） | ✅ | ❌ | ❌ | ❌ |
| 内置避限速间隔（封号换来的参数） | ✅ | 部分 | 部分 | 部分 |
| 国内平台只填表、人点发布 | ✅ | — | — | ✅ |
| 价格 | **免费 MIT**（托管版目标$19/月） | 托管$29/月 | 付费档 | 免费 |

Postiz很好——但只栖息一边。麦田也很好——栖息另一边。OctoPost给
观众和片子一样跨界的创作者。

## 真实故事

这不是周末拍脑袋的想法。某个早上我们手里有**8条做完的AI短片**——
1,110个生成积分，含两次昂贵的失败（一句话提示词烧掉270分；故事
被概括成提篮子散步，又270分）——和一条简单规矩：*花钱做的视频，
不要浪费。*第1条一上午发了B站/IG/X/YouTube/Facebook；第2条撞上
B站限速；IG排期403拒绝；每个平台文案、封面、AI声明各搞一套。
OctoPost就是把那个早上做成软件：一个清单、尊重各平台限速的间隔
排期、逐平台AI声明、还有一本账——每秒可用画面花了多少钱，
失败也算。

## 功能

- 📋 **一个清单，八个平台**——视频、封面、逐平台标题/文案、AI
  声明、生成成本。JSON零依赖，或YAML。
- ⏱️ **间隔排期就是产品本身**——全局间隔 + 逐平台最小间隔 + 每日
  上限，参数来自真实限速和一次真实封号。`plan`永远是先给你看的
  dry run。
- 🤖 **AI声明原生**——清单里必填；每个适配器知道自己平台的声明
  机制；文案即声明的平台，`validate`会揪出没写AI生成的文案。
- 💸 **生成成本账本**——金额和/或积分 + 可用秒数 → 每秒可用画面
  成本，失败也入账。知道一条片子回本没有。
- ✋ **该只填表的地方只填表**——B站/小红书/抖音：OctoPost准备好
  一切，**人点发布**。不绕规则，不跟风控赌。
- 🧾 **发布清单**——`prepare`输出逐平台验证过的步骤，踩过的坑都
  写在里面（上传丢MIME、粘贴不生效、黄金发布时间窗）。

## 快速开始

Python 3.10+，纯标准库。不用注册，不用绑卡。

```sh
git clone https://github.com/huaban28/OctoPost
cd OctoPost
pip install -e .          # 可选：得到 octopost 和 octopost-mcp 两个命令
python3 -m octopost --queue examples/batch-8.json list
python3 -m octopost --queue examples/batch-8.json plan --start 2026-12-15T09:00:00-08:00
```

我们自己8条片子的真实输出：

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

一条命令加你自己的片子：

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

清单格式：[docs/manifest.md](docs/manifest.md) ·
平台护栏与事故记录：[docs/platforms.md](docs/platforms.md) ·
安全与隐私（本地优先、Token 管理、威胁模型）：[docs/security.md](docs/security.md)

## 给AI Agent用（MCP）

OctoPost自带 [MCP](https://modelcontextprotocol.io) 服务：刚生成
完片子的Agent顺手就能把片子排进分发队列——不用切终端，不用把
标题往八个表单里粘。纯标准库，stdio传输，规矩和CLI一样：排期是
dry run，什么都不会自己发出去，国内平台只填表、人点发布。

| 工具 | Agent拿它做什么 |
|---|---|
| `octopost_add` | 把做完的片子入队（平台、封面、AI标记、生成成本） |
| `octopost_list` | 看队列 + 成本账本 |
| `octopost_validate` | AI声明、标题/文案长度、封面要求校验 |
| `octopost_plan` | 避限速间隔排期（dry run），人点发布的时点会标出来 |
| `octopost_prepare` | 逐平台发布清单，坑都在里面 |
| `octopost_adapters` | 各平台模式、护栏、声明机制 |

在任意MCP客户端（Claude Code、Cursor等）里注册：

```json
{
  "mcpServers": {
    "octopost": {
      "command": "octopost-mcp",
      "args": ["--queue", "/path/to/queue.json"]
    }
  }
}
```

（没装包的话用 `python3 -m octopost.mcp_server` 并设 `PYTHONPATH`，
见英文README。）

一句话闭环：「刚生成一条45秒的片子，270分，排上B站/IG/X/YouTube，
给我看排期」——Agent入队、校验、避开各平台限速排好、把清单递
给你。该人点的发布，还是人点。

## 状态

**MVP v0.1**——清单队列、校验、间隔排期（dry run）、适配器清单、
给AI Agent的MCP服务（19/19测试通过）。适配器输出验证过的清单，
供人或Agent在账号主自己的会话/API里执行。OctoPost不绕过任何平台
规则、限速或风控——它是绕着它们设计的。

## 路线图

- [ ] X / YouTube / TikTok 浏览器填表执行器（账号主自己的会话）
- [ ] Instagram / Facebook API执行器（账号允许时）
- [ ] B站 / 小红书 / 抖音 只填表驱动
- [ ] 逐平台文案改写（B站长标题 / X短句 / 小红书干货体）
- [ ] 一张图裁多尺寸封面（9:16 / 4:5 / 16:9）
- [ ] 黄金时间窗预设（小红书北京时间11:00–13:00 / 17:00–21:00）
- [ ] 导演台 → OctoPost：生成完成，分发自动入队
- [ ] 数据回流：每条片子哪个平台真跑起来了，对照它的成本
- [ ] 托管 Pro——**$19/月或$190/年**；Agency $49/月，打栖息单边的$29工具

## 仓库标签

建议的GitHub topics（Settings → Topics）：

`video-publishing` `cross-posting` `social-media-scheduler` `mcp`
`model-context-protocol` `ai-agents` `ai-video` `bilibili`
`xiaohongshu` `douyin` `instagram` `youtube-shorts` `tiktok`
`content-distribution` `open-source` `python`

## 许可

MIT——见 [LICENSE](LICENSE)。由 **Petalworks** 打造：作者被限速过、
被403过、被封过一次，全写进工具里，让它替你记住。


## 候补名单

想收到上线/更新消息？[加入候补名单](https://petalworks.pages.dev/waitlist/?product=octopost&source=github-octopost)——一封欢迎邮件，之后只发真实消息，不群发，可随时退订。
