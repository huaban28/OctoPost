"""Manifest loading/validation, spaced planning, and the cost ledger."""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .adapters import ADAPTERS, resolve

AI_MARKERS = ("ai生成", "ai 生成", "ai-generated", "ai generated", "#ai")


# ---------------------------------------------------------------- manifest
def load_manifest(path: str | Path) -> dict:
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    if p.suffix.lower() in {".yaml", ".yml"}:
        try:
            import yaml  # optional; JSON works with the standard library alone
        except ImportError as e:
            raise SystemExit("YAML manifests need PyYAML (pip install pyyaml); JSON needs nothing.") from e
        data = yaml.safe_load(text)
    else:
        data = json.loads(text)
    if isinstance(data, list):
        data = {"items": data}
    data.setdefault("items", [])
    return data


def save_manifest(path: str | Path, data: dict) -> None:
    p = Path(path)
    if p.suffix.lower() in {".yaml", ".yml"}:
        try:
            import yaml
        except ImportError as e:
            raise SystemExit("YAML manifests need PyYAML (pip install pyyaml); JSON needs nothing.") from e
        p.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    else:
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def slugify(title: str, fallback: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug or fallback


def validate(data: dict) -> list[str]:
    """Return human-readable problems/warnings; empty list means clean."""
    problems: list[str] = []
    seen: set[str] = set()
    for i, item in enumerate(data.get("items", []), 1):
        label = item.get("id") or f"item {i}"
        if item.get("id") in seen:
            problems.append(f"{label}: duplicate id")
        seen.add(item.get("id"))
        for field_name in ("video", "title", "platforms"):
            if not item.get(field_name):
                problems.append(f"{label}: missing {field_name}")
        ai = (item.get("ai_disclosure") or {}).get("is_ai_generated")
        for name in item.get("platforms") or []:
            try:
                ad = resolve(name)
            except KeyError as e:
                problems.append(f"{label}: {e}")
                continue
            if ad.cover_required and not item.get("cover"):
                problems.append(f"{label}: {ad.name} requires a cover image")
            if ad.title_limit and len(item.get("title", "")) > ad.title_limit:
                problems.append(
                    f"{label}: title is {len(item['title'])} chars, {ad.name} limit is {ad.title_limit}"
                )
            caption = (item.get("captions") or {}).get(ad.name) or item.get("description", "")
            if ad.caption_limit and len(caption) > ad.caption_limit:
                problems.append(f"{label}: caption for {ad.name} exceeds {ad.caption_limit} chars")
            if ai and ad.mode != "fill-only":
                # Checkbox/label platforms are handled in prepare(); caption-
                # disclosure platforms must actually say it in the text.
                haystack = f"{item.get('title','')} {caption}".lower()
                if ad.name in {"x"} and not any(m in haystack for m in AI_MARKERS):
                    problems.append(f"{label}: AI-generated but {ad.name} caption has no AI disclosure")
        if ai is None:
            problems.append(f"{label}: ai_disclosure.is_ai_generated not set (true/false required)")
    return problems


# ------------------------------------------------------------------ ledger
def ledger(data: dict) -> dict:
    """Generation-cost totals: what the films cost, per usable second."""
    by_currency: dict[str, float] = {}
    points = 0.0
    usable = 0.0
    for item in data.get("items", []):
        cost = item.get("cost") or {}
        if cost.get("amount") is not None:
            cur = cost.get("currency", "USD")
            by_currency[cur] = by_currency.get(cur, 0.0) + float(cost["amount"])
        points += float(cost.get("points") or 0)
        usable += float(cost.get("usable_seconds") or 0)
    out: dict = {"by_currency": by_currency, "points": points, "usable_seconds": usable}
    if usable:
        out["points_per_usable_second"] = round(points / usable, 3)
        out["amount_per_usable_second"] = {
            cur: round(total / usable, 4) for cur, total in by_currency.items()
        }
    return out


# ----------------------------------------------------------------- planner
def _parse_time(value: str | None, default: datetime) -> datetime:
    if not value:
        return default
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=default.tzinfo)


def plan(
    data: dict,
    start: datetime | None = None,
    global_spacing_minutes: int = 30,
    platform_spacing: dict[str, int] | None = None,
) -> list[dict]:
    """Dry-run schedule: one slot per (item, platform), spaced so no
    platform is hit faster than its rate-limit guard and no two posts
    anywhere go out closer than the global spacing. Already-published
    (item, platform) pairs are skipped."""
    start = start or datetime.now(timezone.utc).astimezone()
    overrides = platform_spacing or {}
    last_global: datetime | None = None
    last_platform: dict[str, datetime] = {}
    per_day: dict[tuple[str, object], int] = {}
    slots: list[dict] = []

    for item in data.get("items", []):
        earliest = _parse_time((item.get("schedule") or {}).get("earliest"), start)
        status = item.get("status") or {}
        for name in item.get("platforms") or []:
            ad = resolve(name)
            if (status.get(ad.name) or {}).get("state") == "published":
                continue
            interval = overrides.get(ad.name, ad.min_interval_minutes)
            slot = max(start, earliest)
            if last_global is not None:
                slot = max(slot, last_global + timedelta(minutes=global_spacing_minutes))
            if ad.name in last_platform:
                slot = max(slot, last_platform[ad.name] + timedelta(minutes=interval))
            # Daily cap guard: push to the next day, same wall-clock time.
            while per_day.get((ad.name, slot.date()), 0) >= ad.daily_cap:
                slot += timedelta(days=1)
                if ad.name in last_platform:
                    slot = max(slot, last_platform[ad.name] + timedelta(minutes=interval))
            slots.append(
                {
                    "at": slot.isoformat(),
                    "item": item.get("id"),
                    "title": item.get("title"),
                    "platform": ad.name,
                    "mode": ad.mode,
                    "human_click": ad.human_click,
                    "ai_disclosure": ad.disclosure
                    if (item.get("ai_disclosure") or {}).get("is_ai_generated")
                    else None,
                }
            )
            last_global = slot
            last_platform[ad.name] = slot
            per_day[(ad.name, slot.date())] = per_day.get((ad.name, slot.date()), 0) + 1
    return slots
