# Board schema, DESIGN.md template, tokens

## board.json

```json
{
  "title": "Yassir-style ride-hailing refresh",
  "slug": "ride-hailing-refresh",
  "brief": "One or two sentences from the user's brief.",
  "platform": "ios",
  "created": "2026-12-02",
  "assumptions": ["Mobile first", "Arabic RTL required"],
  "sparse_coverage": false,
  "direction": {
    "thesis": "2-3 sentences on the look and feel the references converge on.",
    "keywords": ["confident", "high-contrast", "map-first"],
    "avoid": ["Heavy gradients", "Tiny tap targets"]
  },
  "palette": [
    { "role": "primary", "name": "Signal violet", "hex": "#5B3DF5", "source": "refero style", "approximate": false }
  ],
  "typography": {
    "heading": "Geometric sans, tight tracking, semibold",
    "body": "Humanist sans, 16/24",
    "scale": "12 14 16 20 24 32 40",
    "notes": "Arabic pairing: ..."
  },
  "cues": { "density": "medium", "radius": "12-16px cards", "spacing": "8pt grid", "elevation": "flat with 1px borders", "motion": "short, 150-200ms" },
  "patterns": ["7 of 12 onboarding flows ask for permissions after value is shown"],
  "sections": [
    {
      "name": "Onboarding",
      "why": "Why this cluster matters for the brief.",
      "items": [
        {
          "id": "mobbin-<uuid or refero uuid>",
          "source": "mobbin",
          "type": "screen",
          "title": "Bolt ride booking map",
          "take": "Bottom sheet keeps destination search above the fold.",
          "caption": "Why it fits this brief.",
          "image_url": "https://... (Mobbin links expire after about 30 days)",
          "source_url": "https://mobbin.com/..., https://refero.design/... or https://www.lazyweb.com/agentic-search/<id>",
          "platform": "ios"
        }
      ]
    }
  ]
}
```

`type` is one of `screen`, `flow`, `section`, `style`. For flows, put the first screen preview in `image_url` and list
step names in `caption`. Items without an image are rendered as text tiles (useful for style entries).
`image_url` must be an `https://` link returned by the source. Leave it out rather than guessing one. For an image the
user saved in the project, set `local_path` to its path relative to the board folder (for example `mine/hero.png`);
the board prefers it over `image_url`.

`source` is `mobbin`, `refero`, `lazyweb` or `user`. Lazyweb has no public page per screen, so every Lazyweb item uses the
finalized Agentic Search `url` (private to the user's Lazyweb account) as `source_url`, keeps the app name in `title`, and
uses `id: "lazyweb-<result_ref suffix>"` (for `screens:5cb2e09…` the id is `lazyweb-5cb2e09…`). Lazyweb image URLs are
signed and long-lived.


## DESIGN.md template (hand this to code generation)

```markdown
# Design direction: <title>

## Thesis
<2-3 sentences>

## Color
| Role | Hex | Notes |
|---|---|---|

## Typography
- Heading / Body / Scale / Arabic pairing (if RTL)

## Layout, density, radius, spacing, elevation, motion
- ...

## Components to build first
- <component>: borrow <pattern> from <reference title> (<source_url>)

## Patterns seen across references
- ...

## Avoid
- ...

## RTL adaptation (only if relevant)
- ...

## References
- <title> by <app/site> - <source_url>
```

## tokens.json

```json
{
  "color": { "background": "#0B0B0F", "surface": "#15151C", "text": "#F5F5F7", "primary": "#5B3DF5", "accent": "#00D4A6", "success": "#22C55E", "danger": "#EF4444" },
  "font": { "heading": "Inter", "body": "Inter", "mono": "JetBrains Mono" },
  "fontSize": { "xs": 12, "sm": 14, "md": 16, "lg": 20, "xl": 24, "2xl": 32 },
  "radius": { "sm": 8, "md": 12, "lg": 16, "full": 999 },
  "space": { "1": 4, "2": 8, "3": 12, "4": 16, "6": 24, "8": 32 }
}
```
Only include tokens the evidence supports; mark estimates in DESIGN.md.
