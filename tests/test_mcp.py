import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from octopost.mcp_server import TOOLS, OctoPostMCP

ROOT = Path(__file__).resolve().parents[1]
START = "2026-12-14T09:00:00-08:00"


def rpc(server, method, params=None, req_id=1):
    return server.handle({"jsonrpc": "2.0", "id": req_id, "method": method,
                          "params": params or {}})


def call(server, name, arguments=None):
    resp = rpc(server, "tools/call", {"name": name, "arguments": arguments or {}})
    result = resp["result"]
    return result, json.loads(result["content"][0]["text"]) if not result["isError"] else None


class ToolsList(unittest.TestCase):
    def test_tools_list_names_and_schemas(self):
        resp = rpc(OctoPostMCP(), "tools/list")
        tools = resp["result"]["tools"]
        self.assertEqual(
            [t["name"] for t in tools],
            ["octopost_add", "octopost_list", "octopost_plan",
             "octopost_validate", "octopost_prepare", "octopost_adapters"],
        )
        for tool in tools:
            self.assertTrue(tool["description"])
            self.assertEqual(tool["inputSchema"]["type"], "object")
        add = next(t for t in TOOLS if t["name"] == "octopost_add")
        self.assertEqual(add["inputSchema"]["required"], ["video", "title", "platforms"])

    def test_initialize_and_unknown_method(self):
        server = OctoPostMCP()
        resp = rpc(server, "initialize", {"protocolVersion": "2024-11-05"})
        self.assertEqual(resp["result"]["serverInfo"]["name"], "octopost")
        self.assertIn("tools", resp["result"]["capabilities"])
        self.assertIsNone(server.handle({"jsonrpc": "2.0",
                                         "method": "notifications/initialized"}))
        err = rpc(server, "nope/nope")
        self.assertEqual(err["error"]["code"], -32601)


class PlanCall(unittest.TestCase):
    def test_plan_call_on_sample_queue(self):
        server = OctoPostMCP()
        result, payload = call(server, "octopost_plan", {
            "queue": str(ROOT / "examples" / "batch-8.json"),
            "start": START,
        })
        self.assertFalse(result["isError"])
        self.assertTrue(payload["dry_run"])
        self.assertEqual(payload["problems"], [])
        self.assertEqual(payload["count"], 8 * 5)
        first = payload["slots"][0]
        self.assertEqual(first["platform"], "bilibili")
        self.assertTrue(first["human_click"])  # fill-only: human clicks publish
        self.assertTrue(all(s["ai_disclosure"] for s in payload["slots"]))

    def test_add_then_plan_roundtrip_and_errors(self):
        with tempfile.TemporaryDirectory() as td:
            queue = str(Path(td) / "queue.json")
            server = OctoPostMCP(default_queue=queue)
            result, payload = call(server, "octopost_add", {
                "video": "v.mp4", "cover": "c.jpg", "title": "Test Film",
                "platforms": ["bilibili", "x"], "ai_generated": True,
                "caption": "AI生成短片", "cost_points": 30, "usable_seconds": 5,
            })
            self.assertFalse(result["isError"])
            self.assertEqual(payload["added"], "test-film")
            self.assertEqual(payload["problems"], [])

            _, payload = call(server, "octopost_plan", {"start": START})
            self.assertEqual(payload["count"], 2)

            _, payload = call(server, "octopost_prepare",
                              {"item": "test-film", "platform": "bili"})
            self.assertTrue(payload["human_click"])
            self.assertIn("STOP", payload["steps"][-1])

            # Duplicate id and unknown tool come back as isError, not a crash.
            result, _ = call(server, "octopost_add", {
                "video": "v.mp4", "title": "Test Film", "platforms": ["x"],
            })
            self.assertTrue(result["isError"])
            result, _ = call(server, "octopost_nope")
            self.assertTrue(result["isError"])


class StdioTransport(unittest.TestCase):
    def test_stdio_initialize_list_plan(self):
        messages = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                        "clientInfo": {"name": "test", "version": "0"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
             "params": {"name": "octopost_plan",
                        "arguments": {"queue": str(ROOT / "examples" / "batch-8.json"),
                                      "start": START}}},
        ]
        proc = subprocess.run(
            [sys.executable, "-m", "octopost.mcp_server"],
            input="\n".join(json.dumps(m) for m in messages) + "\n",
            cwd=ROOT, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        responses = [json.loads(line) for line in proc.stdout.splitlines()]
        self.assertEqual([r["id"] for r in responses], [1, 2, 3])
        self.assertEqual(len(responses[1]["result"]["tools"]), 6)
        payload = json.loads(responses[2]["result"]["content"][0]["text"])
        self.assertEqual(payload["count"], 40)


if __name__ == "__main__":
    unittest.main()
