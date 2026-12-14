import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from octopost.adapters import ADAPTERS
from octopost.core import ledger, load_manifest, plan, validate

START = datetime(2026, 12, 14, 9, 0, tzinfo=timezone(timedelta(hours=-8)))
ROOT = Path(__file__).resolve().parents[1]


def item(i, platforms, **kw):
    base = {
        "id": f"film-{i}",
        "video": f"videos/{i}.mp4",
        "cover": f"videos/{i}.jpg",
        "title": f"Film {i}",
        "description": "AI生成短片",
        "captions": {},
        "platforms": platforms,
        "ai_disclosure": {"is_ai_generated": True},
        "cost": {"points": 30, "usable_seconds": 5},
        "schedule": {},
        "status": {},
    }
    base.update(kw)
    return base


class PlanSpacing(unittest.TestCase):
    def test_platform_min_interval_respected(self):
        data = {"items": [item(i, ["bilibili"]) for i in range(3)]}
        slots = plan(data, start=START, global_spacing_minutes=0)
        times = [datetime.fromisoformat(s["at"]) for s in slots]
        gaps = [(b - a).total_seconds() / 60 for a, b in zip(times, times[1:])]
        self.assertTrue(all(g >= ADAPTERS["bilibili"].min_interval_minutes for g in gaps), gaps)

    def test_global_spacing_respected(self):
        data = {"items": [item(1, ["x", "youtube", "instagram"])]}
        slots = plan(data, start=START, global_spacing_minutes=45)
        times = [datetime.fromisoformat(s["at"]) for s in slots]
        gaps = [(b - a).total_seconds() / 60 for a, b in zip(times, times[1:])]
        self.assertTrue(all(g >= 45 for g in gaps), gaps)

    def test_daily_cap_pushes_to_next_day(self):
        cap = ADAPTERS["bilibili"].daily_cap
        data = {"items": [item(i, ["bilibili"]) for i in range(cap + 1)]}
        slots = plan(data, start=START, global_spacing_minutes=0,
                     platform_spacing={"bilibili": 10})
        days = [datetime.fromisoformat(s["at"]).date() for s in slots]
        self.assertEqual(days.count(days[0]), cap)
        self.assertGreater(days[-1], days[0])

    def test_published_pairs_skipped_and_earliest_honored(self):
        later = (START + timedelta(days=2)).isoformat()
        data = {"items": [item(1, ["x", "youtube"],
                               schedule={"earliest": later},
                               status={"x": {"state": "published", "url": "u"}})]}
        slots = plan(data, start=START)
        self.assertEqual([s["platform"] for s in slots], ["youtube"])
        self.assertGreaterEqual(datetime.fromisoformat(slots[0]["at"]),
                                datetime.fromisoformat(later))

    def test_human_click_flags_domestic(self):
        data = {"items": [item(1, ["bilibili", "xiaohongshu", "douyin", "x"])]}
        flags = {s["platform"]: s["human_click"] for s in plan(data, start=START)}
        self.assertEqual(flags, {"bilibili": True, "xiaohongshu": True,
                                 "douyin": True, "x": False})


class ValidateAndLedger(unittest.TestCase):
    def test_ai_caption_disclosure_required_on_x(self):
        bad = {"items": [item(1, ["x"], description="a film", title="Film")]}
        self.assertTrue(any("AI disclosure" in p for p in validate(bad)))
        good = {"items": [item(1, ["x"])]}
        self.assertEqual(validate(good), [])

    def test_title_and_cover_limits(self):
        data = {"items": [item(1, ["xiaohongshu", "instagram"],
                               title="x" * 21, cover=None)]}
        problems = validate(data)
        self.assertTrue(any("xiaohongshu limit" in p for p in problems))
        self.assertTrue(any("requires a cover" in p for p in problems))

    def test_ledger_cost_per_usable_second(self):
        data = {"items": [item(1, ["x"]), item(2, ["x"], cost={"points": 270, "usable_seconds": 45})]}
        led = ledger(data)
        self.assertEqual(led["points"], 300)
        self.assertEqual(led["points_per_usable_second"], 6.0)


class SampleAndCli(unittest.TestCase):
    def test_sample_manifest_valid_and_plans(self):
        data = load_manifest(ROOT / "examples" / "batch-8.json")
        self.assertEqual(len(data["items"]), 8)
        self.assertEqual(validate(data), [])
        slots = plan(data, start=START)
        self.assertEqual(len(slots), 8 * 5)
        self.assertTrue(all(s["ai_disclosure"] for s in slots))

    def test_cli_add_list_plan_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            q = str(Path(td) / "queue.json")
            env = [sys.executable, "-m", "octopost", "--queue", q]
            subprocess.run(env + ["add", "--video", "v.mp4", "--cover", "c.jpg",
                                  "--title", "Test Film", "--platforms", "bilibili,x",
                                  "--ai-generated", "--caption", "AI生成短片",
                                  "--cost-points", "30", "--usable-seconds", "5"],
                           cwd=ROOT, check=True, capture_output=True, text=True)
            out = subprocess.run(env + ["plan", "--start", START.isoformat(), "--json"],
                                 cwd=ROOT, check=True, capture_output=True, text=True)
            payload = json.loads(out.stdout)
            self.assertEqual(len(payload["slots"]), 2)
            self.assertEqual(payload["problems"], [])


if __name__ == "__main__":
    unittest.main()
