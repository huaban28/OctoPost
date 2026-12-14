"""Publish tracking: an append-only JSONL ledger of what went where.

One record per publish event — a video, a platform, a status, when, and
the resulting URL — so "which of my 8 films is live on which of the 8
platforms, and since when?" is a lookup, not archaeology across tabs.

The log is append-only: a status change is a new record, never an edit.
The current state of a (video, platform) pair is its latest record.
Statuses: planned -> filled (form filled, human must click / rate-limit
wait) -> published | processing | failed. Views/likes are optional
snapshots recorded when known; later records supersede earlier ones.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .adapters import ADAPTERS, resolve

STATUSES = ("planned", "filled", "published", "processing", "failed")
# Matrix cell glyphs: published is the only "done" that counts.
GLYPHS = {"published": "✓", "processing": "◐", "filled": "✎",
          "planned": "·", "failed": "✗"}


def make_record(video_id: str, platform: str, status: str,
                timestamp: str | None = None, url: str | None = None,
                views: int | None = None, likes: int | None = None,
                note: str | None = None) -> dict:
    if status not in STATUSES:
        raise ValueError(f"unknown status {status!r}; known: {', '.join(STATUSES)}")
    record = {
        "video_id": video_id,
        "platform": resolve(platform).name,
        "status": status,
        "timestamp": timestamp or datetime.now(timezone.utc).astimezone().isoformat(),
        "url": url,
        "views": views,
        "likes": likes,
        "note": note,
    }
    return record


def append_record(path: str | Path, record: dict) -> dict:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def load_log(path: str | Path) -> list[dict]:
    p = Path(path)
    if not p.exists():
        return []
    records = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            records.append(json.loads(line))
    return records


def latest(records: list[dict]) -> dict[tuple[str, str], dict]:
    """Current state per (video_id, platform): the last record wins."""
    state: dict[tuple[str, str], dict] = {}
    for record in records:
        state[(record["video_id"], record["platform"])] = record
    return state


def matrix(records: list[dict], items: list[dict] | None = None) -> dict:
    """Video x platform grid. Rows from the queue manifest when given
    (so unposted films show as empty rows), else from the log itself."""
    state = latest(records)
    if items:
        videos = [i.get("id") for i in items]
        platforms: list[str] = []
        for item in items:
            for name in item.get("platforms") or []:
                canonical = resolve(name).name
                if canonical not in platforms:
                    platforms.append(canonical)
    else:
        videos = sorted({v for v, _ in state})
        platforms = [p for p in ADAPTERS if any(pl == p for _, pl in state)]
    cells = {}
    for video in videos:
        for platform in platforms:
            record = state.get((video, platform))
            cells[f"{video}|{platform}"] = record["status"] if record else None
    return {"videos": videos, "platforms": platforms, "cells": cells}


def render_matrix(grid: dict) -> str:
    videos, platforms, cells = grid["videos"], grid["platforms"], grid["cells"]
    width = max((len(v) for v in videos), default=5)
    header = "video".ljust(width) + "  " + "  ".join(p[:4].ljust(4) for p in platforms)
    lines = [header]
    for video in videos:
        row = []
        for platform in platforms:
            status = cells.get(f"{video}|{platform}")
            row.append((GLYPHS.get(status, " ") if status else " ").ljust(4))
        lines.append(video.ljust(width) + "  " + "  ".join(row))
    lines.append("\n✓ published  ◐ processing  ✎ filled (awaiting click)  "
                 "· planned  ✗ failed  (blank = not started)")
    return "\n".join(lines)


def report(records: list[dict], items: list[dict] | None = None) -> dict:
    """Counts by status/platform plus the latest record per pair."""
    state = latest(records)
    by_status: dict[str, int] = {}
    by_platform: dict[str, dict[str, int]] = {}
    total_views = total_likes = 0
    for record in state.values():
        by_status[record["status"]] = by_status.get(record["status"], 0) + 1
        bucket = by_platform.setdefault(record["platform"], {})
        bucket[record["status"]] = bucket.get(record["status"], 0) + 1
        total_views += record.get("views") or 0
        total_likes += record.get("likes") or 0
    return {
        "records": len(records),
        "pairs": len(state),
        "by_status": by_status,
        "by_platform": by_platform,
        "total_views": total_views,
        "total_likes": total_likes,
        "latest": [state[k] for k in sorted(state)],
        "matrix": matrix(records, items),
    }
