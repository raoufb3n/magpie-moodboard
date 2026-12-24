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
          "image_url": "https://... (expires in 30 days; fetch_images.py downloads it)",
          "local_path": "assets/mobbin-xxxx.webp",
          "source_url": "https://mobbin.com/..., https://refero.design/... or https://www.lazyweb.com/agentic-search/<id>",
          "platform": "ios"
        }
      ]
    }
  ]
}
```

Every board also has a Collage view (in `board.html`, `export_png.py --view collage` and the Figma `collage` script).
It is laid out by `scripts/collage.py`:
the wall is a tree of side-by-side and stacked cuts, so every tile has exactly its image's shape and no screen is
cut (only captures longer than 1:3.3, such as full-page scrolls, are trimmed from the bottom). The first item of each
section is steered onto a larger tile. Set `"feature": true` on an item to give it a larger tile, or
`"feature": false` to keep a section's first item small.

`type` is one of `screen`, `flow`, `section`, `style`, `image` (a poster, logo, package, layout or other finished piece). For flows, put the first screen preview in `image_url` and list
step names in `caption`. Items without an image are rendered as text tiles (useful for style entries).
`local_path` is filled by `scripts/fetch_images.py`; `render_board.py` prefers it over `image_url`.

`platform` is `ios`, `web`, `android` or `print` (graphic design: identity, posters, packaging, editorial, social).

`source` is `mobbin`, `refero`, `lazyweb`, `awwwards`, `pinterest` or `user`. Lazyweb has no public page per screen, so every Lazyweb item uses the
finalized Agentic Search `url` (private to the user's Lazyweb account) as `source_url`, keeps the app name in `title`, and
uses `id: "lazyweb-<result_ref suffix>"` (for `screens:5cb2e09…` the id is `lazyweb-5cb2e09…`). Lazyweb image URLs are
signed and long-lived, but still run `fetch_images.py` so the board does not depend on them.

Awwwards items are whole websites: `type` is `section` (a landing page or one of its sections) or `style` (visual
direction only), `platform` is `web`, `id` is `awwwards-<slug>`, `source_url` is `https://www.awwwards.com/sites/<slug>`,
`image_url` is the `ogImage` from `get_site_details`, and `caption` names the live site URL and the award with its jury
score when one is reported.

Pinterest items are pins the user saved to a folder, added by `scripts/import_images.py`: `id` is
`pinterest-<content hash>`, `type` is `image`, and `local_path` is already set, so they have no `image_url`. `source_url`
is the page of the pin itself (`https://www.pinterest.com/pin/<pin number>/`), never built from the content hash; leave it out when it is unknown.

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
