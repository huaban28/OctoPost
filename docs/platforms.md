# Platform notes (learned by actually publishing)

OctoPost's adapters encode these. They are guardrails, not bypasses:
spacing exists so you do not trip rate limits, and domestic platforms are
fill-only because a human click is what keeps the account safe.

| Platform | Mode | Human click | Min interval | Daily cap | AI disclosure |
|---|---|---|---|---|---|
| Bilibili | fill-only | yes | 180m | 3 | 含AI生成内容 + 自制 checkboxes |
| Xiaohongshu | fill-only | yes | 720m | 2 | platform label + body text |
| Douyin | fill-only | yes | 180m | 3 | declaration checkbox |
| Instagram | API/connector | no | 180m | 4 | AI-info label + caption |
| Facebook | API/connector | no | 180m | 4 | AI-info label + caption |
| X | browser | no | 60m | 6 | caption text |
| YouTube | browser | no | 180m | 4 | altered-content Yes |
| TikTok | browser | no | 180m | 4 | AI-generated label |

Real incidents behind the numbers:

- **Bilibili**: a second submission minutes after the first was rate-limited;
  an earlier automated submit click drew a risk-control rejection and,
  after retries, a ban (appealed and lifted). Hence fill-only, human click,
  never retry a rejection. Automated file grants can drop the MP4 MIME
  type; pasted text may not register in the editor — type, then re-read.
- **Xiaohongshu**: 20-char titles, golden windows (Beijing 11:00–13:00 /
  17:00–21:00, submit ~30m early), Creator Center → 笔记灵感 entry,
  paragraph blank lines, publish once, verify the rendered note.
- **Instagram**: every Reel needs a cover image; native scheduling returns
  403 on some accounts, so timed immediate publishes are the fallback;
  HTTP 429 means stop, not retry.
- **Facebook**: a Reel is one video on a profile or Page; "processing"
  means read back, not repost.
- **X / YouTube / TikTok**: owner's logged-in browser works; YouTube gets a
  separate brand channel so AI films never mix with personal videos.
