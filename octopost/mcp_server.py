"""OctoPost MCP server: let an AI agent drive the queue.

Standard-library only. Speaks the Model Context Protocol over stdio as
newline-delimited JSON-RPC 2.0 (the transport MCP clients such as
Claude Code, Cursor, and other agent hosts use for local servers):

    python3 -m octopost.mcp_server [--queue queue.json]

Tools mirror the CLI one-for-one — ``octopost_add``, ``octopost_list``,
``octopost_plan``, ``octopost_validate``, ``octopost_prepare``,
``octopost_adapters`` — so an agent that just generated a film can queue
it, validate AI disclosure, get a rate-limit-spaced dry-run plan, and
fetch the per-platform publish checklist without shelling out.

Safety model is unchanged from the CLI: ``plan`` is always a dry run,
nothing here publishes, and domestic platforms stay fill-only — the
checklist ends with a human clicking publish. The queue path resolves
per call: tool argument ``queue`` > ``--queue`` > ``$OCTOPOST_QUEUE`` >
``queue.json``.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, TextIO

from . import __version__
from .adapters import ADAPTERS, resolve
from .core import ledger, load_manifest, plan, save_manifest, slugify, validate

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "octopost", "version": __version__}

_QUEUE_PROP = {
    "type": "string",
    "description": "Manifest path (.json or .yaml). Defaults to the server's --queue / $OCTOPOST_QUEUE / queue.json.",
}

TOOLS: list[dict[str, Any]] = [
    {
        "name": "octopost_add",
        "description": (
            "Append one finished video to the OctoPost queue manifest (created if missing). "
            "Use right after generating a film so it is not wasted sitting in a folder. "
            "Does not publish anything."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "queue": _QUEUE_PROP,
                "video": {"type": "string", "description": "Path to the video file."},
                "title": {"type": "string", "description": "Post title (per-platform limits checked by octopost_validate)."},
                "platforms": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Target platforms, e.g. [\"bilibili\", \"instagram\", \"x\", \"youtube\"]. Aliases ig/fb/yt/xhs/bili work.",
                },
                "id": {"type": "string", "description": "Queue id; defaults to a slug of the title."},
                "cover": {"type": "string", "description": "Cover image path (required by Instagram/Xiaohongshu)."},
                "description": {"type": "string"},
                "caption": {"type": "string", "description": "Caption used for every platform unless overridden in captions."},
                "captions": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Per-platform captions, keyed by platform name.",
                },
                "ai_generated": {
                    "type": "boolean",
                    "description": "True if the video is AI-generated; drives each platform's disclosure step. Required in spirit — validate flags it when unset.",
                },
                "earliest": {"type": "string", "description": "ISO time before which this item must not be scheduled."},
                "cost_points": {"type": "number", "description": "Generation cost in points/credits, for the ledger."},
                "cost_amount": {"type": "number", "description": "Generation cost in money, for the ledger."},
                "cost_currency": {"type": "string", "default": "USD"},
                "usable_seconds": {"type": "number", "description": "Usable seconds of finished film, for cost-per-second."},
                "cost_note": {"type": "string"},
            },
            "required": ["video", "title", "platforms"],
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False},
    },
    {
        "name": "octopost_list",
        "description": "List queue items with platforms, published state, and the generation-cost ledger.",
        "inputSchema": {"type": "object", "properties": {"queue": _QUEUE_PROP}},
        "annotations": {"readOnlyHint": True},
    },
    {
        "name": "octopost_plan",
        "description": (
            "Dry-run spaced schedule: one slot per (item, platform), respecting the global gap, "
            "each platform's minimum interval and daily cap, skipping already-published pairs. "
            "Nothing is published. Slots flag human_click for fill-only domestic platforms."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "queue": _QUEUE_PROP,
                "start": {"type": "string", "description": "ISO time to start from (default: now)."},
                "spacing_minutes": {
                    "type": "integer",
                    "default": 30,
                    "description": "Minimum minutes between any two posts.",
                },
                "platform_spacing": {
                    "type": "object",
                    "additionalProperties": {"type": "integer"},
                    "description": "Per-platform minimum-interval overrides in minutes, e.g. {\"bilibili\": 240}.",
                },
            },
        },
        "annotations": {"readOnlyHint": True},
    },
    {
        "name": "octopost_validate",
        "description": (
            "Check the manifest: AI disclosure set, per-platform title/caption limits, "
            "cover requirements, unknown platforms, duplicate ids. Empty problems = clean."
        ),
        "inputSchema": {"type": "object", "properties": {"queue": _QUEUE_PROP}},
        "annotations": {"readOnlyHint": True},
    },
    {
        "name": "octopost_prepare",
        "description": (
            "Ordered publish checklist for one item on one platform, traps included. "
            "For bilibili/xiaohongshu/douyin the last step is STOP: a human clicks publish."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "queue": _QUEUE_PROP,
                "item": {"type": "string", "description": "Queue item id."},
                "platform": {"type": "string", "description": "Platform name or alias."},
            },
            "required": ["item", "platform"],
        },
        "annotations": {"readOnlyHint": True},
    },
    {
        "name": "octopost_adapters",
        "description": "List platform adapters: region, mode (fill-only/api/browser), human-click, rate-limit guards, AI-disclosure mechanism.",
        "inputSchema": {"type": "object", "properties": {}},
        "annotations": {"readOnlyHint": True},
    },
]


class ToolError(Exception):
    """A tool-level failure, returned to the agent as isError content."""


class OctoPostMCP:
    def __init__(self, default_queue: str | None = None) -> None:
        self.default_queue = default_queue or os.environ.get("OCTOPOST_QUEUE") or "queue.json"

    # ------------------------------------------------------------ helpers
    def _queue(self, args: dict) -> Path:
        return Path(args.get("queue") or self.default_queue)

    def _load(self, args: dict) -> dict:
        path = self._queue(args)
        if not path.exists():
            raise ToolError(f"queue manifest not found: {path} (add an item first with octopost_add)")
        try:
            return load_manifest(path)
        except SystemExit as e:  # YAML without PyYAML
            raise ToolError(str(e)) from e
        except (ValueError, OSError) as e:
            raise ToolError(f"cannot read {path}: {e}") from e

    # --------------------------------------------------------------- tools
    def tool_add(self, args: dict) -> dict:
        path = self._queue(args)
        for field_name in ("video", "title", "platforms"):
            if not args.get(field_name):
                raise ToolError(f"missing required argument: {field_name}")
        raw_platforms = args["platforms"]
        if isinstance(raw_platforms, str):
            raw_platforms = [p for p in raw_platforms.split(",") if p.strip()]
        try:
            platforms = [resolve(p).name for p in raw_platforms]
        except KeyError as e:
            raise ToolError(str(e)) from e
        if path.exists():
            data = self._load(args)
        else:
            data = {"items": []}
        item = {
            "id": args.get("id") or slugify(args["title"], f"item-{len(data['items']) + 1}"),
            "video": args["video"],
            "cover": args.get("cover"),
            "title": args["title"],
            "description": args.get("description") or "",
            "captions": {},
            "platforms": platforms,
            "ai_disclosure": {"is_ai_generated": bool(args.get("ai_generated"))},
            "cost": {
                "amount": args.get("cost_amount"),
                "currency": args.get("cost_currency") or "USD",
                "points": args.get("cost_points"),
                "usable_seconds": args.get("usable_seconds"),
                "note": args.get("cost_note") or "",
            },
            "schedule": {"earliest": args.get("earliest")},
            "status": {},
        }
        if args.get("caption"):
            for name in platforms:
                item["captions"][name] = args["caption"]
        for name, caption in (args.get("captions") or {}).items():
            try:
                item["captions"][resolve(name).name] = caption
            except KeyError as e:
                raise ToolError(str(e)) from e
        if any(i.get("id") == item["id"] for i in data["items"]):
            raise ToolError(f"id {item['id']!r} already in queue")
        data["items"].append(item)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            save_manifest(path, data)
        except SystemExit as e:
            raise ToolError(str(e)) from e
        except OSError as e:
            raise ToolError(f"cannot write {path}: {e}") from e
        return {"added": item["id"], "platforms": platforms, "queue": str(path),
                "problems": validate(data)}

    def tool_list(self, args: dict) -> dict:
        data = self._load(args)
        items = []
        for item in data["items"]:
            status = item.get("status") or {}
            items.append({
                "id": item.get("id"),
                "title": item.get("title"),
                "video": item.get("video"),
                "platforms": item.get("platforms") or [],
                "published": [p for p, s in status.items() if (s or {}).get("state") == "published"],
                "ai_generated": (item.get("ai_disclosure") or {}).get("is_ai_generated"),
                "cost": item.get("cost") or {},
            })
        return {"queue": str(self._queue(args)), "items": items, "ledger": ledger(data)}

    def tool_plan(self, args: dict) -> dict:
        data = self._load(args)
        start = None
        if args.get("start"):
            try:
                start = datetime.fromisoformat(str(args["start"]).replace("Z", "+00:00"))
            except ValueError as e:
                raise ToolError(f"invalid start time {args['start']!r}: {e}") from e
        overrides = {}
        for name, minutes in (args.get("platform_spacing") or {}).items():
            try:
                overrides[resolve(name).name] = int(minutes)
            except (KeyError, ValueError) as e:
                raise ToolError(f"invalid platform_spacing entry {name!r}: {e}") from e
        try:
            slots = plan(
                data,
                start=start,
                global_spacing_minutes=int(args.get("spacing_minutes", 30)),
                platform_spacing=overrides,
            )
        except KeyError as e:
            raise ToolError(str(e)) from e
        return {"problems": validate(data), "slots": slots, "count": len(slots),
                "dry_run": True}

    def tool_validate(self, args: dict) -> dict:
        problems = validate(self._load(args))
        return {"ok": not problems, "problems": problems}

    def tool_prepare(self, args: dict) -> dict:
        data = self._load(args)
        item = next((i for i in data["items"] if i.get("id") == args.get("item")), None)
        if item is None:
            raise ToolError(f"no item {args.get('item')!r} in queue")
        try:
            adapter = resolve(args.get("platform") or "")
        except KeyError as e:
            raise ToolError(str(e)) from e
        return {
            "item": item.get("id"),
            "platform": adapter.name,
            "mode": adapter.mode,
            "human_click": adapter.human_click,
            "steps": adapter.prepare(item),
        }

    def tool_adapters(self, args: dict) -> dict:
        return {"adapters": [
            {
                "name": ad.name,
                "display": ad.display,
                "region": ad.region,
                "mode": ad.mode,
                "human_click": ad.human_click,
                "min_interval_minutes": ad.min_interval_minutes,
                "daily_cap": ad.daily_cap,
                "title_limit": ad.title_limit,
                "caption_limit": ad.caption_limit,
                "cover_required": ad.cover_required,
                "ai_disclosure": ad.disclosure,
                "notes": list(ad.notes),
            }
            for ad in ADAPTERS.values()
        ]}

    def call_tool(self, name: str, args: dict) -> dict:
        handlers = {
            "octopost_add": self.tool_add,
            "octopost_list": self.tool_list,
            "octopost_plan": self.tool_plan,
            "octopost_validate": self.tool_validate,
            "octopost_prepare": self.tool_prepare,
            "octopost_adapters": self.tool_adapters,
        }
        if name not in handlers:
            raise ToolError(f"unknown tool {name!r}; known: {', '.join(sorted(handlers))}")
        if not isinstance(args, dict):
            raise ToolError("tool arguments must be a JSON object")
        return handlers[name](args)

    # ------------------------------------------------------------ protocol
    def handle(self, request: dict) -> dict | None:
        """One JSON-RPC message in, one response out (None for notifications)."""
        method = request.get("method")
        req_id = request.get("id")
        params = request.get("params") or {}

        def result(payload: dict) -> dict:
            return {"jsonrpc": "2.0", "id": req_id, "result": payload}

        def error(code: int, message: str) -> dict:
            return {"jsonrpc": "2.0", "id": req_id,
                    "error": {"code": code, "message": message}}

        if method == "initialize":
            return result({
                "protocolVersion": params.get("protocolVersion") or PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": SERVER_INFO,
                "instructions": (
                    "Queue finished videos with octopost_add, check them with "
                    "octopost_validate, get a rate-limit-spaced dry-run schedule with "
                    "octopost_plan, and fetch per-platform publish checklists with "
                    "octopost_prepare. Nothing here publishes; bilibili/xiaohongshu/"
                    "douyin are fill-only and a human clicks publish."
                ),
            })
        if method in ("notifications/initialized", "notifications/cancelled"):
            return None
        if method == "ping":
            return result({})
        if method == "tools/list":
            return result({"tools": TOOLS})
        if method == "tools/call":
            name = params.get("name") or ""
            try:
                payload = self.call_tool(name, params.get("arguments") or {})
            except ToolError as e:
                return result({
                    "content": [{"type": "text", "text": str(e)}],
                    "isError": True,
                })
            return result({
                "content": [{
                    "type": "text",
                    "text": json.dumps(payload, ensure_ascii=False, indent=2),
                }],
                "structuredContent": payload,
                "isError": False,
            })
        if req_id is None:  # unknown notification: ignore, per JSON-RPC
            return None
        return error(-32601, f"method not found: {method}")

    def serve(self, stdin: TextIO, stdout: TextIO) -> int:
        for line in stdin:
            line = line.strip()
            if not line:
                continue
            try:
                request = json.loads(line)
            except ValueError:
                response = {"jsonrpc": "2.0", "id": None,
                            "error": {"code": -32700, "message": "parse error"}}
                stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
                stdout.flush()
                continue
            response = self.handle(request)
            if response is not None:
                stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
                stdout.flush()
        return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="octopost-mcp", description=__doc__)
    ap.add_argument("--queue", help="default manifest path (default: $OCTOPOST_QUEUE or queue.json)")
    args = ap.parse_args(argv)
    return OctoPostMCP(default_queue=args.queue).serve(sys.stdin, sys.stdout)


if __name__ == "__main__":
    raise SystemExit(main())
