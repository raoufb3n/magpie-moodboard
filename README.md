<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo/magpie-logo-dark.svg">
    <img src="assets/logo/magpie-logo.svg" alt="Magpie" width="420">
  </picture>
</p>

<p align="center"><a href="https://magpiemoodboard.tech/"><strong>magpiemoodboard.tech</strong></a> · the Magpie Moodboard plugin and skill for Claude Code</p>

Magpie Moodboard is a Claude Code plugin for design research. It searches real UI and graphic design references
through **your own** Mobbin, Refero, Lazyweb and Awwwards connections and does two jobs:

- **Moodboard**: turns a project brief into a curated board, with a "what to borrow" note on every tile and a design
  direction you can hand to code generation.
- **Competitor analysis** (new in 0.8.0): compares how 3-5 products handle one journey, and shows where yours can do
  better.

Both make a private interactive page on your computer, and both can go to Figma. No backend, no hosted content.

```
/magpie-moodboard:moodboard fintech wallet for freelancers, ios, trust-forward, Arabic RTL, 16 refs
/magpie-moodboard:competitors sending money in a wallet app, against Wise, Revolut and PayPal
```

Graphic designers can start from Pinterest: save the pins you like into a folder and point Magpie at it.

```
/magpie-moodboard:moodboard packaging for a specialty coffee roaster, print, warm and tactile --images ~/Desktop/coffee-pins
```

You can also just ask in plain words ("make me a moodboard for a ride-hailing app", "how do other wallets handle sending
money?"); the right skill picks it up.

| Command | What it does |
|---|---|
| `/magpie-moodboard:moodboard` | Builds a [moodboard](#moodboard) from a brief |
| `/magpie-moodboard:competitors` | Makes a [competitor analysis](#competitor-analysis) of one journey |
| `/magpie-moodboard:sources` | Shows or changes [which sources Magpie uses](#first-run-choose-your-sources) |

See the [changelog](CHANGELOG.md) for what is new in each version.

## Install

```
/plugin marketplace add raoufb3n/magpie-moodboard
/plugin install magpie-moodboard@magpie-plugins
```

> **Upgrading from 0.5.0 or earlier?** The plugin was renamed from `magpie` to `magpie-moodboard` in 0.6.0. Run
> `claude plugin uninstall magpie@magpie-plugins` and `claude plugin marketplace update magpie-plugins`, install it
> again with the command above, then sign in to Lazyweb (and Mobbin or Refero) once more.

Installing registers all four MCP servers for you; there is nothing to edit. On first use the plugin asks which
sources you want (see below). Needs a recent Claude Code (the one-step form
`/plugin install magpie-moodboard --marketplace raoufb3n/magpie-moodboard` needs v2.1.275 or later) and Node 22.13+ for the Awwwards source.

### Update

```bash
claude plugin marketplace update magpie-plugins
claude plugin update magpie-moodboard@magpie-plugins
```

Then restart Claude Code, or open a new session in the desktop app.

### Directory edition

The Anthropic plugin directory only lists plugins that run nothing on your computer, so the directory carries a
lighter edition from [`directory/magpie-moodboard`](directory/magpie-moodboard). It has the same moodboard workflow
with Mobbin, Refero and Lazyweb. It has no competitor analysis, no Awwwards source and no PNG export, and its boards load
images from the sources' links instead of embedding them. Install from this marketplace (above) for the full edition.

## Sign in to Lazyweb (one time, free)

Lazyweb is free but needs an account. If you are not signed in, Magpie asks right after the sources
question and, if you say yes, opens the Lazyweb sign-in page in your browser for you. You can also sign in yourself
right after installing:

- In Claude Code, run `/mcp`, pick **plugin:magpie-moodboard:lazyweb**, and choose **Authenticate**.
- Or, in a terminal:
  ```bash
  claude mcp login plugin:magpie-moodboard:lazyweb
  ```

Your browser opens a page that says **Connect Lazyweb to Magpie**. Enter your email, then the 6-digit code Lazyweb
sends you. `/mcp` then shows Lazyweb as connected.

Awwwards needs no sign-in: it runs on your machine through `npx`. If `/mcp` shows **plugin:magpie-moodboard:awwwards** as failed,
check `node --version` (22.13 or newer is needed), update Node, then choose **Reconnect** in `/mcp`.

### If sign-in fails
- **"OAuth callback port 47819 is already in use"**: another app holds that port. Close it and try again.
- **"Couldn't verify this connector"** on the Lazyweb page: you are on an older Magpie. Run
  `claude plugin update magpie-moodboard@magpie-plugins`, restart Claude Code and sign in again.
- **Still stuck**: run `claude mcp get plugin:magpie-moodboard:lazyweb` and include its output when you open an issue.

## First run: choose your sources

The first time you run it, Magpie asks one question: do you have a paid Mobbin and/or Refero plan you want to use?

- **Yes** - pick which, then sign in the same way as Lazyweb: `/mcp` → **plugin:magpie-moodboard:mobbin** or
  **plugin:magpie-moodboard:refero** → **Authenticate** (or `claude mcp login plugin:magpie-moodboard:mobbin`). Magpie carries on with the
  other sources until you do.
- **Neither** - Magpie builds the board from the free sources and never mentions Mobbin or Refero again.

The answer is saved once. Change it any time with `/magpie-moodboard:sources`.

| Source | Account | What it adds |
|---|---|---|
| Lazyweb | Free account (sign-in through `/mcp`; limits can change) | Mobile and desktop screens and flows, strong on fintech and crypto |
| Awwwards | None | Award-winning websites for web moodboards (runs locally through `npx`); not used in competitor analyses |
| Mobbin | **Your own paid plan** | Real app screens, flows and website sections |
| Refero | **Your own paid plan** | Screens with colour and font metadata, flows, style guides |
| Pinterest | None for Magpie | Pins **you** saved to a folder: posters, identity, packaging, editorial, illustration |
| Your own files and links | None | Anything you already collected |

This plugin includes no access to Mobbin or Refero; each user brings their own account and sign-in.

Plugins cannot start a sign-in or drop an MCP server by themselves, so all four servers stay registered. If you never
sign in to Mobbin or Refero, `/mcp` lists them as needing sign-in and Claude Code may mention that once at startup.
That is harmless. To switch one off completely, turn it off in `/mcp`, or add a deny rule such as
`mcp__plugin_magpie-moodboard_mobbin` to `~/.claude/settings.json`.

If you already have your own Mobbin, Refero or Lazyweb MCP server configured, Claude Code connects to yours instead of the
plugin's copy, and moodboard finds the tools by name and capability either way.

Magpie's Lazyweb entry names a registered OAuth app ("Magpie", a public client with no secret) and a fixed callback port,
47819. Lazyweb currently rejects Claude Code's default sign-in for MCP servers, and this gets around it.

## Moodboard

You get, in `./moodboard/<slug>/`:
- `board.html` - one private, self-contained, interactive board (images embedded, source links on every tile): themed from the board's own palette, click-to-copy colours, search and source filters, save favourites, a detail view with keyboard navigation, and an RTL mirror preview
- Two views in every `board.html`, switched from the toolbar: **Board** (the interactive board) and **Collage**: every
  reference packed edge to edge, uncropped, on one framed canvas, with lead references on larger tiles. The Collage view
  downloads itself as a PNG and can be sent to Figma as its own section.
- `DESIGN.md` + `tokens.json` - palette, type, density, radius, patterns: design context for code generation
- `board.json` + `assets/` - the structured board and downloaded images
- Optional: an organized Figma board (when the Figma MCP is connected, Magpie asks whether to put it in a new file or a
  new page of an existing one). It has its own canvas layout: a Direction section (cover, palette bound to local variables,
  type, cues, patterns, avoid) and one section per cluster with numbered reference cards, each linking back to its source
- Optional: `board.png`, one image of the whole board in the same layout as the Figma board, for decks and docs
  (rendered locally by Chrome, Edge, Chromium or Brave in headless mode)

Magpie writes `moodboard/.gitignore` so `assets/`, `board.html`, `board.png`, `collage.png` and temporary Figma upload links stay out of git.

## Competitor analysis

```
/magpie-moodboard:competitors sending money in a wallet app, against Wise, Revolut and PayPal
```

For product designers: Magpie compares how 3-5 products handle one journey, using screens from Mobbin, Refero, Lazyweb and your
own screenshots, plus public reviews and help pages. You get `analysis.html` in `./moodboard/<slug>/`, one private interactive page with:
- **Where you can win**: a few changes for your product, each tied to the findings behind it
- **The journey side by side**: real screens, step by step, with marks on what works and what gets in the way
- **Shared patterns and gaps**: what users will expect, what sets one product apart, and what nobody does
- **Findings**: weak points and strengths, each with its evidence

![A sample competitor analysis: three opportunities, then the journey side by side with marks on each screen](assets/competitor-analysis.png)

<p align="center"><em>Sample data: these apps and findings are made up.</em></p>

Every finding needs evidence, and something Magpie did not find on a screen is shown as "Not seen", never as missing.

With the Figma MCP connected it also becomes a **FigJam board**: the journey with numbered pins, an editable pattern table
and a sticky note per finding, ready for a team session. Add `--figjam`, or use **Send to FigJam** on the page.

`analysis.html`, `analysis.json` and the screenshots stay out of git too.

## Privacy and data flow
- Searches go to the MCP servers you connected (Mobbin, Refero, Lazyweb, Awwwards) under your own accounts.
- A competitor analysis also uses Claude's web search for public reviews and help pages.
- Reference images are **downloaded from those services' image hosts to your disk** (`assets/`), once per board or analysis.
  Mobbin image links expire after 30 days, which is why they are downloaded.
- Your source choice is stored in the plugin's data folder on your machine (`config.json`). Nothing else is stored or sent by this plugin.
- The `awwwards` server is a community npm package run with `npx` and is pinned to an exact version (`awwwards-mcp@1.22.1`).
  Bump it deliberately after reading its changelog.

## Terms, boards and trademarks
Boards and competitor analyses are private working files. Every service restricts redistribution of its content, so:
- Do not publish a board or an analysis, upload it to public hosting, or commit its images. Share the links and `DESIGN.md` instead.
- A Figma or FigJam board holds the same third-party screenshots, so keep it within your team.
- Mobbin's terms restrict caching and re-hosting its content, and cover derivative works. Treat downloaded Mobbin images as
  transient personal research and read [Mobbin's terms](https://mobbin.com/terms) before commercial use.
- Refero's terms allow its content in moodboards and design files for your own and client work, but not redistribution, and
  forbid sharing accounts. See [Refero's terms](https://doc.refero.design/legal/terms-of-use).
- Lazyweb and Awwwards screenshots remain the property of their owners; Awwwards material is for personal inspiration.
- Pinterest, Dribbble and Behance are not scraped. [Pinterest's terms](https://policy.pinterest.com/en/terms-of-service)
  forbid automated access, and its [developer guidelines](https://policy.pinterest.com/en/developer-guidelines) forbid
  storing what the API returns. Magpie never contacts Pinterest: it reads the images you saved, on your disk.
- Never put an access token in this repo; sign in through OAuth with `/mcp`.

Mobbin, Refero, Lazyweb, Awwwards and Pinterest are trademarks of their owners. This plugin is independent and is not affiliated
with or endorsed by them. This is not legal advice.

## Local test without MCP
```
python3 skills/moodboard/scripts/render_board.py examples/sample-board.json /tmp/board.html --embed
python3 skills/moodboard/scripts/figma_board.py plan examples/sample-board.json
python3 skills/moodboard/scripts/export_png.py examples/sample-board.json /tmp/board.png
python3 skills/moodboard/scripts/export_png.py examples/sample-board.json /tmp/collage.png --view collage
python3 skills/moodboard/scripts/figma_board.py script examples/sample-board.json collage
python3 skills/competitors/scripts/render_analysis.py examples/sample-analysis/analysis.json /tmp/analysis.html
python3 skills/competitors/scripts/figjam_board.py script examples/sample-analysis/analysis.json start
```

## Roadmap
1. Phase 1 (shipped): Mobbin, Refero, Lazyweb and Awwwards sources, HTML board with a Collage view, DESIGN.md/tokens, PNG and Figma export, competitor analysis with FigJam export
2. Phase 2: Codex manifest, pattern/trend counts
3. Phase 3: Arabic/RTL and MENA pattern pack built from your own captures

MIT licensed.
