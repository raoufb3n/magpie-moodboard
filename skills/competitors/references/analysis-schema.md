# analysis.json

The shape, cut to one competitor. A real file needs at least two, and `examples/sample-analysis/analysis.json` is a complete one.

```json
{
  "title": "How three wallets handle sending money",
  "slug": "wallet-send-money",
  "created": "2026-12-25",
  "lang": "en",
  "summary": "The answer in two sentences.",
  "competitors": [{"id": "nomo", "name": "Nomo", "note": "Wallet for freelancers"}],
  "steps": ["Choose who", "Enter amount", "Review", "Done"],
  "screens": [{
    "id": "nomo-0", "competitor": "nomo", "step": 0, "platform": "ios",
    "image_url": "https://...", "source_url": "https://...",
    "marks": [{"ref": "S1", "x": 80, "y": 36}]
  }],
  "patterns": [{
    "name": "Recent people first", "note": "Saves typing on repeat payments",
    "seen": {"nomo": "yes"}, "verdict": "edge"
  }],
  "findings": [{
    "ref": "S1", "kind": "strong", "competitor": "nomo", "severity": null,
    "title": "Recent people come first", "why": "Repeat payments take one tap.",
    "evidence": [
      {"type": "screen", "label": "Choose who"},
      {"type": "review", "label": "App Store review, March 2026", "url": "https://..."}
    ]
  }],
  "opportunities": [{"title": "Start from people, not forms", "how": "Open on recent recipients.", "from": ["S1"]}]
}
```

| Field | Values |
|---|---|
| `competitors[].id` | lowercase, unique, used everywhere else |
| `screens[].step` | position in `steps`, starting at 0. At most one screen per competitor and step; leave the others out |
| `screens[].platform` | `ios`, `android` or `web`. Without it, wide images count as web |
| `screens[].image_url` | what `fetch_images.py` downloads. It adds `local_path`; a user's own image needs only `local_path`, inside the analysis folder |
| `screens[].source_url` | the page at the source (`mobbin_url`, `refero_url`, the finalized Lazyweb `url`) |
| `marks[].x`, `y` | percent of the whole image, 0 to 100. A finding with `screen` evidence needs a mark on a screen of its own competitor |
| `patterns[].seen` | `yes`, `partial`, `no` or `unknown` per competitor. Left out means `unknown` |
| `patterns[].verdict` | `standard`, `edge`, `gap` or `check`. `gap` is refused while any competitor is `unknown`, or when one is `yes` |
| `findings[].ref` | a letter and a number: `W1`.. for weak points, `S1`.. for strengths |
| `findings[].kind` | `weak` or `strong` |
| `findings[].severity` | `high`, `medium`, `low`, or `null` for a strength |
| `evidence[].type` | `screen`, `review` or `web`. `review` and `web` need a `url` |
| `opportunities[].from` | the findings behind it, at least one |

Write the text in the user's language and set `lang`. The page's own labels are in English.
