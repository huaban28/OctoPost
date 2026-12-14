"""Platform adapter registry.

Each adapter describes *how* a post may legitimately reach a platform and
the guardrails learned from real publishing. Adapters are stubs in the MVP:
``prepare()`` returns an ordered checklist for a human or an agent driving
the user's own logged-in browser / official API. Nothing here automates
around a platform's risk controls, and domestic platforms are fill-only:
a human clicks publish.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Adapter:
    name: str
    display: str
    region: str  # "cn" | "global"
    mode: str  # fill-only | api | browser
    human_click: bool
    min_interval_minutes: int
    daily_cap: int
    title_limit: int | None
    caption_limit: int | None
    cover_required: bool
    disclosure: str  # how AI-generated content is declared on this platform
    notes: tuple[str, ...] = field(default_factory=tuple)

    def prepare(self, item: dict) -> list[str]:
        """Ordered pre-publish checklist for one queue item."""
        steps = [f"Open {self.display} in the account owner's own session/API."]
        steps.append(f"Attach video: {item.get('video', '<missing>')}")
        if self.cover_required:
            steps.append(f"Attach cover (required): {item.get('cover') or '<MISSING>'}")
        elif item.get("cover"):
            steps.append(f"Attach cover if the form offers one: {item['cover']}")
        steps.append(f"Title: {item.get('title', '')}")
        caption = (item.get("captions") or {}).get(self.name) or item.get("description", "")
        if caption:
            steps.append(f"Caption/description: {caption}")
        if (item.get("ai_disclosure") or {}).get("is_ai_generated"):
            steps.append(f"AI disclosure: {self.disclosure}")
        steps.extend(self.notes)
        if self.human_click:
            steps.append("STOP: human reviews the filled form and clicks publish.")
        else:
            steps.append("Publish, then verify the rendered post before marking done.")
        return steps


ADAPTERS: dict[str, Adapter] = {
    a.name: a
    for a in [
        Adapter(
            "bilibili", "Bilibili 哔哩哔哩", "cn", "fill-only", True, 180, 3, 80, 2000, False,
            "Tick 含AI生成内容 and 自制 in the submission form.",
            (
                "Uploading a second video minutes after the first triggers a rate limit; space submissions hours apart and never retry a risk-control rejection repeatedly.",
                "Automated file-picker grants can drop the MP4 MIME type and the uploader rejects it; the human selects the file from disk.",
                "Cover attach via automation may not register; pick a system frame or let the human choose the cover.",
                "Pasted text may not register in the editor state; type as real keystrokes and re-read every field before submit.",
                "Choose the category explicitly (e.g. 影视 for short films); do not accept the auto-suggested one blindly.",
            ),
        ),
        Adapter(
            "xiaohongshu", "Xiaohongshu 小红书", "cn", "fill-only", True, 720, 2, 20, 1000, True,
            "Use the platform AI-content label where offered; state AI生成 in the body.",
            (
                "Title limit is 20 characters; the cover frame does the pulling, use an attractive or evidence-specific still.",
                "Publish in a golden window (Beijing 11:00-13:00 / 17:00-21:00), submit ~30 min early for review; draft saved early, publish once.",
                "Enter via Creator Center -> 笔记灵感 so platform activities can attach; exposure levers default to yes.",
                "Body needs real blank lines between paragraphs; verify the rendered note, not the editor.",
                "Do not edit/re-upload repeatedly; weak early data gets one cover/title adjustment at most.",
            ),
        ),
        Adapter(
            "douyin", "Douyin 抖音", "cn", "fill-only", True, 180, 3, 55, 1000, False,
            "Tick the AI-generated content declaration in the publish form.",
            (
                "Fill-only like other domestic platforms: human clicks publish.",
                "Vertical 9:16; first 3 seconds must carry the hook with sound off.",
            ),
        ),
        Adapter(
            "instagram", "Instagram Reels", "global", "api", False, 180, 4, None, 2200, True,
            "Set the AI-info label; also state AI生成短片 in the caption.",
            (
                "Every Reel needs a JPEG/PNG/WebP cover image.",
                "Native scheduling is not available on every account (403 'Content scheduling is not available'); fall back to timed immediate publishes.",
                "On HTTP 429 stop all calls to the platform for this run; do not retry writes with unknown outcome.",
            ),
        ),
        Adapter(
            "facebook", "Facebook Reels", "global", "api", False, 180, 4, None, 2200, False,
            "Use the AI-info label where offered; state AI生成短片 in the caption.",
            (
                "A personal Reel is a profile post with exactly one video; a Page Reel is a Page post with one video.",
                "The API may return 'processing'; read the post back instead of posting again.",
            ),
        ),
        Adapter(
            "x", "X", "global", "browser", False, 60, 6, None, 280, False,
            "State AI生成短片 in the post text.",
            (
                "Browser compose with the owner's logged-in session; video attach + Post click verified working.",
                "Keep text within 280 characters including hashtags.",
            ),
        ),
        Adapter(
            "youtube", "YouTube Shorts", "global", "browser", False, 180, 4, 100, 5000, False,
            "Answer Yes to altered/AI-generated content disclosure during upload.",
            (
                "Use a separate brand channel under the same Google account so films do not mix with personal videos.",
                "Set audience 'not made for kids' unless it truly is; add #Shorts for vertical <=60s (now up to 3 min).",
            ),
        ),
        Adapter(
            "tiktok", "TikTok", "global", "browser", False, 180, 4, None, 2200, False,
            "Turn on the AI-generated content label in the upload form.",
            (
                "No official posting API for most creators; browser upload in the owner's session.",
                "AI label is mandatory for realistic AI video; unlabeled realistic AI content can be removed.",
            ),
        ),
    ]
}

ALIASES = {"ig": "instagram", "fb": "facebook", "yt": "youtube", "xhs": "xiaohongshu", "bili": "bilibili"}


def resolve(name: str) -> Adapter:
    key = ALIASES.get(name.strip().lower(), name.strip().lower())
    if key not in ADAPTERS:
        raise KeyError(f"unknown platform {name!r}; known: {', '.join(sorted(ADAPTERS))}")
    return ADAPTERS[key]
