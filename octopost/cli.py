"""OctoPost CLI: add / list / plan / validate / adapters / prepare.

Standard library only (YAML manifests additionally use PyYAML if present).
`plan` is always a dry run: it prints when each post *would* go out.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from . import __version__
from .adapters import ADAPTERS, resolve
from .core import ledger, load_manifest, plan, save_manifest, slugify, validate


def _queue_path(args) -> Path:
    return Path(args.queue)


def cmd_add(args) -> int:
    path = _queue_path(args)
    data = load_manifest(path) if path.exists() else {"items": []}
    platforms = [resolve(p).name for p in args.platforms.split(",") if p.strip()]
    item = {
        "id": args.id or slugify(args.title, f"item-{len(data['items']) + 1}"),
        "video": args.video,
        "cover": args.cover,
        "title": args.title,
        "description": args.description or "",
        "captions": {},
        "platforms": platforms,
        "ai_disclosure": {"is_ai_generated": bool(args.ai_generated)},
        "cost": {
            "amount": args.cost_amount,
            "currency": args.cost_currency,
            "points": args.cost_points,
            "usable_seconds": args.usable_seconds,
            "note": args.cost_note or "",
        },
        "schedule": {"earliest": args.earliest},
        "status": {},
    }
    if args.caption:
        for name in platforms:
            item["captions"][name] = args.caption
    if any(i.get("id") == item["id"] for i in data["items"]):
        print(f"error: id {item['id']!r} already in queue", file=sys.stderr)
        return 2
    data["items"].append(item)
    save_manifest(path, data)
    print(f"added {item['id']} -> {', '.join(platforms)} ({path})")
    return 0


def cmd_list(args) -> int:
    data = load_manifest(_queue_path(args))
    for item in data["items"]:
        status = item.get("status") or {}
        done = [p for p, s in status.items() if (s or {}).get("state") == "published"]
        cost = item.get("cost") or {}
        cost_txt = f"{cost['points']}pts" if cost.get("points") else "-"
        print(
            f"{item.get('id'):<24} {item.get('title','')[:38]:<38} "
            f"platforms={','.join(item.get('platforms') or [])} "
            f"published={','.join(done) or '-'} cost={cost_txt}"
        )
    led = ledger(data)
    print(
        f"\nledger: {led['points']} points, {led['usable_seconds']} usable seconds"
        + (f", {led['points_per_usable_second']} pts/usable-sec" if "points_per_usable_second" in led else "")
        + (f", totals={led['by_currency']}" if led["by_currency"] else "")
    )
    return 0


def cmd_plan(args) -> int:
    data = load_manifest(_queue_path(args))
    problems = validate(data)
    start = datetime.fromisoformat(args.start) if args.start else None
    overrides = {}
    for pair in args.platform_spacing or []:
        name, _, minutes = pair.partition("=")
        overrides[resolve(name).name] = int(minutes)
    slots = plan(data, start=start, global_spacing_minutes=args.spacing_minutes,
                 platform_spacing=overrides)
    if args.json:
        print(json.dumps({"problems": problems, "slots": slots}, ensure_ascii=False, indent=2))
        return 0
    for p in problems:
        print(f"WARNING: {p}")
    for s in slots:
        click = " HUMAN-CLICK" if s["human_click"] else ""
        print(f"{s['at']}  {s['platform']:<12} {s['item']:<24} [{s['mode']}{click}] {s['title']}")
    print(f"\n{len(slots)} posts planned (dry run, nothing published).")
    return 0


def cmd_validate(args) -> int:
    problems = validate(load_manifest(_queue_path(args)))
    for p in problems:
        print(f"- {p}")
    print("OK" if not problems else f"{len(problems)} problem(s)")
    return 0 if not problems else 1


def cmd_adapters(args) -> int:
    for ad in ADAPTERS.values():
        print(
            f"{ad.name:<12} {ad.display:<22} {ad.region:<6} {ad.mode:<9} "
            f"human_click={ad.human_click} min_interval={ad.min_interval_minutes}m "
            f"daily_cap={ad.daily_cap}"
        )
    return 0


def cmd_prepare(args) -> int:
    data = load_manifest(_queue_path(args))
    item = next((i for i in data["items"] if i.get("id") == args.item), None)
    if item is None:
        print(f"error: no item {args.item!r}", file=sys.stderr)
        return 2
    for step in resolve(args.platform).prepare(item):
        print(f"- {step}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="octopost", description=__doc__)
    ap.add_argument("--version", action="version", version=__version__)
    ap.add_argument("--queue", default="queue.json", help="manifest path (.json or .yaml)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("add", help="append a video to the queue")
    a.add_argument("--video", required=True)
    a.add_argument("--title", required=True)
    a.add_argument("--platforms", required=True, help="comma list, e.g. bilibili,instagram,x")
    a.add_argument("--id")
    a.add_argument("--cover")
    a.add_argument("--description")
    a.add_argument("--caption", help="caption used for every platform (edit manifest for per-platform)")
    a.add_argument("--ai-generated", action="store_true")
    a.add_argument("--earliest", help="ISO time, e.g. 2026-12-15T09:00:00-08:00")
    a.add_argument("--cost-amount", type=float)
    a.add_argument("--cost-currency", default="USD")
    a.add_argument("--cost-points", type=float)
    a.add_argument("--usable-seconds", type=float)
    a.add_argument("--cost-note")
    a.set_defaults(fn=cmd_add)

    sub.add_parser("list", help="show queue + cost ledger").set_defaults(fn=cmd_list)

    p = sub.add_parser("plan", help="dry-run spaced schedule with rate-limit guards")
    p.add_argument("--start", help="ISO time to start from (default: now)")
    p.add_argument("--spacing-minutes", type=int, default=30,
                   help="minimum minutes between any two posts (default 30)")
    p.add_argument("--platform-spacing", action="append", metavar="PLATFORM=MINUTES",
                   help="override a platform's minimum interval, repeatable")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_plan)

    sub.add_parser("validate", help="check manifest, AI disclosure, limits").set_defaults(fn=cmd_validate)
    sub.add_parser("adapters", help="list platform adapters and guards").set_defaults(fn=cmd_adapters)

    pr = sub.add_parser("prepare", help="print the publish checklist for one item/platform")
    pr.add_argument("item")
    pr.add_argument("platform")
    pr.set_defaults(fn=cmd_prepare)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
