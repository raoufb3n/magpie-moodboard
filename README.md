<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo/magpie-logo-dark.svg">
    <img src="assets/logo/magpie-logo.svg" alt="Magpie" width="420">
  </picture>
</p>


Magpie is a Claude Code plugin that turns a project brief into a curated moodboard of real UI references, with a "what to borrow"
note on every tile. It searches through **your own** Mobbin, Refero, Lazyweb and Awwwards connections, then writes a
design direction you can hand to code generation. No backend, no hosted content.

```
/magpie:moodboard fintech wallet for freelancers, ios, trust-forward, Arabic RTL, 16 refs
```

You can also just ask for it in plain words ("make me a moodboard for a ride-hailing app"); the skill picks it up.

## Install

```
/plugin marketplace add raoufb3n/magpie-moodboard
/plugin install magpie@magpie-plugins
```

Installing registers all four MCP servers for you; there is nothing to edit. On first use the plugin asks which
sources you want (see below). Needs a recent Claude Code (the one-step form
`/plugin install magpie --marketplace raoufb3n/magpie-moodboard` needs v2.1.275 or later) and Node 22.13+ for the Awwwards source.

## First run: choose your sources

The first time you run it, Magpie asks one question: do you have a paid Mobbin and/or Refero plan you want to use?

- **Yes** - pick which. Magpie tells you to sign in through `/mcp` (choose the server, then Authenticate) and
  carries on with the other sources until you do.
- **Neither** - Magpie builds the board from the free sources and never mentions Mobbin or Refero again.

The answer is saved once. Change it any time with `/magpie:sources`.

| Source | Account | What it adds |
|---|---|---|
| Lazyweb | Free account (sign-in through `/mcp`; limits can change) | Mobile and desktop screens and flows, strong on fintech and crypto |
| Awwwards | None | Award-winning websites for web boards (runs locally through `npx`) |
| Mobbin | **Your own paid plan** | Real app screens, flows and website sections |
| Refero | **Your own paid plan** | Screens with colour and font metadata, flows, style guides |
| Your own files and links | None | Anything you already collected |

This plugin includes no access to Mobbin or Refero; each user brings their own account and sign-in.

Plugins cannot start a sign-in or drop an MCP server by themselves, so all four servers stay registered. If you never
sign in to Mobbin or Refero, `/mcp` lists them as needing sign-in and Claude Code may mention that once at startup.
That is harmless. To switch one off completely, turn it off in `/mcp`, or add a deny rule such as
`mcp__plugin_magpie_mobbin` to `~/.claude/settings.json`.

If you already have your own Mobbin or Refero MCP server configured, Claude Code connects to yours instead of the
plugin's copy, and moodboard finds the tools by name and capability either way.

## What you get (in `./moodboard/<slug>/`)
- `board.html` - one private, self-contained, interactive board (images embedded, source links on every tile): themed from the board's own palette, click-to-copy colours, search and source filters, save favourites, a detail view with keyboard navigation, and an RTL mirror preview
- `DESIGN.md` + `tokens.json` - palette, type, density, radius, patterns: design context for code generation
- `board.json` + `assets/` - the structured board and downloaded images
- Optional: an editable Figma board (via the Figma MCP) and a PNG export

The plugin writes `moodboard/.gitignore` so `assets/` and `board.html` stay out of git.

## Privacy and data flow
- Searches go to the MCP servers you connected (Mobbin, Refero, Lazyweb, Awwwards) under your own accounts.
- Reference images are **downloaded from those services' image hosts to your disk** (`assets/`), once per board.
  Mobbin image links expire after 30 days, which is why they are downloaded.
- Your source choice is stored in the plugin's data folder on your machine (`config.json`). Nothing else is stored or sent by this plugin.
- The `awwwards` server is a community npm package run with `npx` and is pinned to an exact version (`awwwards-mcp@1.22.1`).
  Bump it deliberately after reading its changelog.

## Terms, boards and trademarks
Boards are private working files. Every service restricts redistribution of its content, so:
- Do not publish a board, upload it to public hosting, or commit its images. Share the links and `DESIGN.md` instead.
- Mobbin's terms restrict caching and re-hosting its content, and cover derivative works. Treat downloaded Mobbin images as
  transient personal research and read [Mobbin's terms](https://mobbin.com/terms) before commercial use.
- Refero's terms allow its content in moodboards and design files for your own and client work, but not redistribution, and
  forbid sharing accounts. See [Refero's terms](https://doc.refero.design/legal/terms-of-use).
- Lazyweb and Awwwards screenshots remain the property of their owners; Awwwards material is for personal inspiration.
- Pinterest, Dribbble and Behance are not scraped; bring your own finds as user-provided items.
- Never put an access token in this repo; sign in through OAuth with `/mcp`.

Mobbin, Refero, Lazyweb and Awwwards are trademarks of their owners. This plugin is independent and is not affiliated
with or endorsed by them. This is not legal advice.

## Local test without MCP
```
python3 skills/moodboard/scripts/render_board.py examples/sample-board.json /tmp/board.html --embed
```

## Roadmap
1. Phase 1 (this): Mobbin + Refero + Lazyweb (free fallback) + Awwwards (web sites), HTML board, DESIGN.md/tokens, Figma export recipe
2. Phase 2: Codex manifest, PNG export script, own-Pinterest-boards import, pattern/trend counts
3. Phase 3: Arabic/RTL and MENA pattern pack built from your own captures

MIT licensed.
