# Changelog

All notable changes to Magpie. Versions match `version` in `.claude-plugin/plugin.json`; bump it with every
release so installed copies update (`claude plugin update magpie-moodboard@magpie-plugins`).

## Unreleased

### Added
- **Pinterest and graphic design boards.** Magpie now works for identity, poster, packaging, editorial and social briefs.
  - `/magpie-moodboard:moodboard ... --images <folder>` adds a folder of pins (or any images) the user saved to the board,
    through the new `scripts/import_images.py`. It skips duplicates, flags thumbnails and unusable formats, and on macOS recovers the pin link the browser recorded.
  - Pinterest is its own source in the board filters, the detail view and the Figma board.
  - New `print` platform, `image` item type and graphic design playbook, with Pinterest searches for the user to run.
  - Magpie never contacts Pinterest, whose terms forbid automated access. The directory edition is unchanged.

## 0.8.0 - 2026-12-25

### Added
- **Competitor analysis**, for product designers: `/magpie-moodboard:competitors` compares how 3-5 products handle one
  journey and writes `analysis.html`: opportunities, the journey side by side with marked screens, a pattern table and
  findings. Every finding needs evidence, and an open gap is refused while any competitor has not been checked.
- **FigJam export** of the analysis: screens with numbered pins, an editable table and a sticky note per finding, in a
  new or an existing board.

### Changed
- `fetch_images.py` also downloads the screens of an `analysis.json`.

## 0.7.0 - 2026-12-08

### Added
- **Collage view.** Every board now has two views, switched from the toolbar of `board.html`: Board (as before) and
  Collage. A new `scripts/collage.py` builds one wall of edge-to-edge tiles in which every tile has exactly its
  image's shape, so no screen is cut, and the lead reference of each cluster lands on a larger tile
  (`"feature": true|false` overrides it).
  - In `board.html` the Collage view has a tall arrangement on phones, opens the detail view from any tile, dims the
    tiles that search and source filters hide, and remembers itself. **Download PNG** draws the collage in the browser;
    **Send to Figma** copies a request to paste into Claude Code.
  - `export_png.py --view collage` writes `collage.png`: the collage, a footer and a numbered key.
  - `figma_board.py script <board> collage` builds the collage as its own Section, on a new page or under the board.
  - The Board view, the default PNG poster and the Figma board are unchanged.

### Fixed
- **Lazyweb asked to sign in while already connected.** The check only accepted tools from a server named `lazyweb`,
  so a Lazyweb connection under another name (the user's own server or a claude.ai connector), or a duplicate entry
  showing as needing sign-in, triggered the sign-in question. The skill now accepts Lazyweb tools from any server and
  confirms with one real call; only an auth error from that call counts as signed out.

### Changed
- **Sign-in goes through Claude.** When Lazyweb (or an enabled Mobbin or Refero) needs sign-in, the skill calls the
  server's `authenticate` tool, so the sign-in shows as a Claude action and the server reconnects by itself. The
  `/mcp` and `claude mcp login` steps remain only as a fallback. Same in the directory edition.

## 0.6.0 - 2026-12-06

### Added
- **Directory edition** in `directory/magpie-moodboard`, for the Anthropic plugin directory, which lists only plugins
  that run nothing on the user's computer. Same workflow, with these differences:
  - Sources: Mobbin, Refero and Lazyweb. No Awwwards, because it runs locally through `npx`.
  - `board.html` is a fixed template that draws the board from its embedded `board.json`, so the board needs no
    script. Images load from the sources' links and fall back to the source link when one has expired.
  - The Figma board is built by fixed scripts that read `board.json`, and Figma fetches each image itself.
  - No PNG export, no pre-approved commands, and the source choice is saved in `moodboard/sources.json`.

### Changed
- **Renamed the plugin from `magpie` to `magpie-moodboard`**, so it no longer shares its name with an unrelated
  "Magpie" plugin in the Anthropic Directory. This is a breaking change:
  - Install with `/plugin install magpie-moodboard@magpie-plugins`. The marketplace name is unchanged.
  - Commands are now `/magpie-moodboard:moodboard` and `/magpie-moodboard:sources`.
  - The MCP servers are now `plugin:magpie-moodboard:lazyweb`, `:mobbin`, `:refero` and `:awwwards`, so you sign in
    to them again once.
  - Upgrading from 0.5.0 or earlier: `claude plugin uninstall magpie@magpie-plugins`, then
    `claude plugin marketplace update magpie-plugins` and install the new name.

## 0.5.0 - 2026-12-05

### Added
- **PNG export.**
  - Once the HTML board is ready, `/magpie:moodboard` proposes the other formats in one question: a PNG, plus a new or
    existing Figma file when the Figma MCP is connected. The export question moved here from intake. `--png`,
    `--no-png`, `--figma`, `--no-figma` or a Figma link decide without asking.
  - `skills/moodboard/scripts/export_png.py` renders the board as one static poster in the same layout as the Figma
    board. A Chromium browser already on the machine (Chrome, Edge, Chromium or Brave) captures the whole page in
    headless mode, driven over its DevTools protocol.
  - The result is written to `moodboard/<slug>/board.png`, which is ignored by git.

## 0.4.0 - 2026-12-05

### Added
- **Figma board export.**
  - When the Figma MCP is connected, `/magpie:moodboard` asks once whether to also build the board in a **new Figma
    file** or as a **new page in an existing file** (paste its link). It never edits your existing pages.
  - `--figma` skips the question and creates a new file. `--no-figma` skips the question and the export. A
    `figma.com/design/...` link in the request uses that file.
- The Figma board has its own canvas layout, generated by `skills/moodboard/scripts/figma_board.py` so every board
  is consistent:
  - A `00 · Direction` section: cover, thesis, keywords, contents, sources, assumptions, palette, type scale, cues,
    patterns and avoid.
  - A local variable collection holding the palette colours plus radius, spacing and font-size tokens. The palette
    swatches are bound to these variables.
  - One section per cluster, with numbered reference cards (`R01`...). Each card has the image, source and type chips,
    the title, a "Borrow" box, the caption and a link to the source.
  - All sections share one width, so their edges line up.
- Images are uploaded into the file through the Figma MCP's `upload_assets` (never hotlinked) and tall screenshots
  are cropped from the top.

### Changed
- `moodboard/.gitignore` also ignores `*/figma-uploads.json`, the temporary list of single-use upload links.
- `mcp.figma.com` added to the plugin's network hosts.

## 0.3.5 - 2026-12-05

### Changed
- When Lazyweb is not signed in, moodboard asks right after the sources question. On yes it runs
  `claude mcp login plugin:magpie:lazyweb`, which opens the sign-in page in your browser, then checks that the tools
  loaded. Before, it only printed `/mcp` instructions.

## 0.3.4 - 2026-12-04

### Fixed
- Lazyweb sign-in ("Couldn't verify this connector"). The plugin's Lazyweb server now names a registered public OAuth
  client ("Magpie") on fixed callback port 47819.

### Added
- README help for the one-time sign-in, for Awwwards failing to start (Node 22.13+), and for common errors.

## 0.3.3 - 2026-12-04

### Fixed
- Headless runs no longer stop for approval:
  - Skills may read the plugin's own reference files and run its three scripts without prompting.
  - Each script now runs as its own Bash call.
  - Images are previewed through `fetch_images.py` instead of `curl`.

### Changed
- Logo lockup updated with the "moodboard" line.

## 0.3.2 - 2026-12-04

### Fixed
- The `allowed-tools` pattern now matches the quoted script path.

## 0.3.1 - 2026-12-04

### Fixed
- The source choice is saved through `sources_config.py` instead of the Write tool. Claude Code treats the plugin
  data folder as sensitive, so the Write tool asked for approval interactively and was refused in headless runs.

## 0.3.0 - 2026-12-04

### Added
- First release:
  - The `moodboard` skill: brief to curated board from your own Mobbin, Refero, Lazyweb and Awwwards connections.
  - The `sources` skill.
  - A stdlib HTML board renderer and image fetcher.
  - `DESIGN.md` and `tokens.json` output.
  - The `magpie-plugins` marketplace.
