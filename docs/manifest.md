# Manifest schema

A queue is one JSON (standard library) or YAML (needs PyYAML) file:

```json
{
  "name": "batch-8",
  "items": [{
    "id": "01-bingmeishi",
    "video": "videos/01-bingmeishi.mp4",
    "cover": "videos/01-bingmeishi-cover.jpg",
    "title": "双人份冰美式：她每年只点一杯双人份",
    "description": "fallback caption for platforms without their own",
    "captions": {"bilibili": "...", "x": "..."},
    "platforms": ["bilibili", "instagram", "facebook", "x", "youtube"],
    "ai_disclosure": {"is_ai_generated": true},
    "cost": {"amount": null, "currency": "CNY", "points": 180,
             "usable_seconds": 30, "note": "six 5s generations"},
    "schedule": {"earliest": "2026-12-15T09:00:00-08:00"},
    "status": {"bilibili": {"state": "published", "url": "https://..."}}
  }]
}
```

- `ai_disclosure.is_ai_generated` is required (true or false). When true,
  `plan`/`prepare` attach each platform's disclosure action and `validate`
  flags caption-disclosure platforms whose text never says AI生成.
- `cost` is the generation ledger: money and/or platform points, plus
  `usable_seconds` so `list` can report cost per usable second — the number
  that exposes a 270-point failure honestly.
- `status.<platform>.state = "published"` removes that pair from future
  plans. Record the URL when you mark it.
- Paths are yours; OctoPost never uploads anything by itself in the MVP.
