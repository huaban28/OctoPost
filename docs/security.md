# Security & Privacy / 安全与隐私

OctoPost touches the most sensitive things a creator owns: logged-in
accounts on eight platforms, unpublished videos, and the schedule of
what goes out when. This document states the model plainly — what
stays on your machine, what a future hosted tier may and may not see,
and what we defend against.

> **Status:** v0.1 is a local planner + MCP server. It holds no
> credentials, uploads nothing, and publishes nothing by itself. The
> rules below bind every executor added later; an executor that cannot
> meet them does not ship.

## Principles

1. **Local-first.** Your videos, covers, queue manifest, publish
   ledger, and browser sessions live on your machine. OctoPost reads
   local files and writes local files. There is no OctoPost cloud in
   the open-source edition, and no telemetry, analytics, or phone-home
   of any kind.
2. **No video upload to us.** When an executor publishes, the video
   file goes from your disk directly to the platform (official API or
   your own logged-in browser). It never transits an OctoPost server —
   not for transcoding, not for "optimization", not for storage.
3. **We never see your passwords.** OctoPost does not ask for, store,
   or transmit platform passwords. Login happens in your own browser,
   or through the platform's official OAuth flow.
4. **Fill-only where automation is risky.** On Chinese platforms
   (Bilibili, Xiaohongshu, Douyin) OctoPost fills the form in your
   logged-in browser and stops. A human reviews and clicks publish.
   This is a safety feature, not a missing feature: automated final
   clicks trigger risk control and bans.
5. **Honest labels.** Every connector is labeled by how it works —
   `api` (official API), `browser` (your session, your IP), or
   `fill-only` (human clicks). We never promise zero ban risk.

## Credentials & tokens

When official-API executors land (YouTube, Instagram, Facebook,
TikTok, X), OAuth tokens are the crown jewels. Rules:

- **Storage:** OS keyring first (macOS Keychain, Windows Credential
  Manager, Linux Secret Service). Fallback is a file with `0600`
  permissions (owner read/write only) outside the project directory —
  never inside the queue manifest, the publish ledger, or any file a
  user might commit to git.
- **Scope:** request the narrowest OAuth scopes that allow uploading
  and reading back status. No broad account-management scopes.
- **Redaction:** tokens, cookies, and session identifiers are never
  written to stdout, logs, the publish ledger, error messages, or MCP
  tool results. Log lines that could contain them are scrubbed before
  printing; a test proves no token appears in any output surface.
- **Revocation:** disconnecting a platform deletes its stored token
  locally and links you to the platform's own revoke page. Tokens are
  per-platform and per-account; one platform's compromise does not
  expose another.
- **Browser sessions** stay in your browser profile. OctoPost drives
  the browser you already logged into; it does not extract, copy, or
  export cookies.

## Hosted tier (planned): metadata only

A hosted tier is on the roadmap ($19/mo target). Its privacy boundary
is designed now, before it exists:

- **What hosted may store:** scheduling metadata only — titles,
  captions, hashtags, platform list, planned times, publish status,
  public URLs, and cost/ROI numbers you enter.
- **What hosted must never store:** video or cover files, platform
  passwords, browser cookies/sessions, or OAuth refresh tokens for
  fill-only platforms. Publishing still executes from your machine
  (local bridge) or via official APIs with tokens you can revoke.
- **Deletion:** deleting your hosted account deletes the metadata.
  Export is one click, in the same JSON manifest format the local
  tool uses — leaving must be as easy as joining.
- If a future feature cannot be built inside this boundary, it stays
  local-only or does not ship.

## Threat model

| Threat | Defense |
|---|---|
| Token theft from disk | OS keyring / `0600` file outside project dir; per-platform tokens; narrow scopes |
| Token leak via logs, ledger, or MCP results | Secret redaction on every output surface; regression test |
| Accidental commit of secrets to git | Secrets never live in manifest/ledger; `.gitignore` covers local state files |
| Malicious or hallucinated agent publishing via MCP | Dry-run planning by default; fill-only human click on CN platforms; approval handshake before any executor runs |
| Platform ban from automation | Fill-only + human click, rate-limit spacing floors, daily caps, your own IP/session — never shared datacenter IPs |
| Double-posting after a crash | Append-only publish ledger is the source of truth; resume skips (video, platform) pairs already recorded published |
| Hosted-tier breach | Metadata-only design: a breach exposes titles and schedules, not videos, passwords, or sessions |
| Supply-chain compromise | Stdlib-only core, minimal dependencies, optional extras per platform; CI on every push |

Out of scope, stated honestly: if your machine or browser profile is
compromised, OctoPost cannot protect accounts logged in there. Keep
your OS and browser updated, and use platform 2FA everywhere.

## Reporting

Found a security issue? Please report it privately to the maintainer
rather than opening a public issue with exploit details. We will
acknowledge, fix, and credit you in the release notes unless you ask
not to be named.

---

## 中文摘要

- **本地优先**：视频、封面、队列、发布账本、浏览器登录态全在你自己
  电脑上；开源版无云端、无遥测。
- **视频不经过我们**：发布时文件从你的硬盘直达平台。
- **不碰密码**：登录在你自己的浏览器完成，或走官方 OAuth。
- **国内平台只填表、人点发布**：防风控、防封号，是安全功能。
- **Token**：进系统钥匙串，兜底文件 `0600` 权限且不在项目目录内；
  日志、账本、MCP 结果一律脱敏，永不出现密钥。
- **托管版（规划中）只存元数据**：标题、文案、排期、状态、公开链接；
  不存视频、不存密码、不存 cookie。删号即删数据，可一键导出。
