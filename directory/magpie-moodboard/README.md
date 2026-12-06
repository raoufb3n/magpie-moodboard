# Magpie Moodboard

Magpie turns a project brief into a curated moodboard of real UI references, with a "what to borrow" note on every
tile. It searches through **your own** Mobbin, Refero and Lazyweb connections, then writes a design direction you can
hand to code generation. No backend, no hosted content.

```
/magpie-moodboard:moodboard fintech wallet for freelancers, ios, trust-forward, Arabic RTL, 16 refs
```

You can also just ask in plain words ("make me a moodboard for a ride-hailing app"); the skill picks it up.

This is the directory edition of Magpie: skills and remote connectors only, nothing runs on your computer. The
[full edition on GitHub](https://github.com/raoufb3n/magpie-moodboard) adds the Awwwards source, a PNG export and
boards that keep working offline.

## Install

Find **Magpie Moodboard** in the plugin directory and install it, or run:

```
/plugin install magpie-moodboard --marketplace raoufb3n/magpie-moodboard
```

That line installs the full edition from GitHub. The directory installs this one.

## Sign in to Lazyweb (one time, free)

Lazyweb is free but needs an account. Run `/mcp`, pick **plugin:magpie-moodboard:lazyweb**, choose **Authenticate**,
and enter your email and the 6-digit code it sends you. If the sign-in page says port 47819 is in use, close the app
holding that port and try again.

## First run: choose your sources

The first time you run it, Magpie asks whether you have a paid Mobbin and/or Refero plan you want to use.

- **Yes**: pick which, then sign in the same way as Lazyweb: `/mcp`, then **plugin:magpie-moodboard:mobbin** or
  **plugin:magpie-moodboard:refero**, then **Authenticate**. Magpie uses the other sources until you do.
- **Neither**: Magpie builds the board from the free sources and does not mention Mobbin or Refero again.

The answer is saved in `moodboard/sources.json` in your project. Change it any time with `/magpie-moodboard:sources`.

| Source | Account | What it adds |
|---|---|---|
| Lazyweb | Free account | Mobile and desktop screens and flows, strong on fintech and crypto |
| Mobbin | **Your own paid plan** | Real app screens, flows and website sections |
| Refero | **Your own paid plan** | Screens with colour and font metadata, flows, style guides |
| Your own files and links | None | Anything you already collected |

This plugin includes no access to Mobbin or Refero; each user brings their own account and sign-in. If you already
have your own Mobbin, Refero or Lazyweb connector, Magpie finds its tools by name and uses it.

## What you get (in `./moodboard/<slug>/`)

- `board.html`: one private, interactive board. It is themed from the board's own palette, with click-to-copy colours,
  search and source filters, favourites, a detail view with keyboard navigation, and an RTL mirror preview. Images
  load from the sources' own image links, so open the board while you are online. Mobbin image links expire after
  about 30 days; a tile whose image has expired shows its source link instead.
- `DESIGN.md` and `tokens.json`: palette, type, density, radius and patterns, as design context for code generation.
- `board.json`: the structured board.
- Optional: an organized Figma board when the Figma connector is connected, in a new file or a new page of an existing
  one. It has a Direction section (cover, palette bound to local variables, type, cues, patterns, avoid) and one
  section per cluster with numbered reference cards that link back to their source.

Magpie asks to write these files in your project; approve each write when Claude Code asks.

## Privacy and data flow

- Searches go to the connectors you signed in to (Mobbin, Refero, Lazyweb) under your own accounts.
- The board shows images straight from those services' image hosts; nothing is downloaded or uploaded by the plugin.
  The Figma export asks Figma to fetch each image from the same links.
- Your source choice is stored in `moodboard/sources.json` in your project. Nothing else is stored or sent by this
  plugin.

## Terms, boards and trademarks

Boards are private working files. Every service restricts redistribution of its content, so:

- Do not publish a board or upload it to public hosting. Share the links and `DESIGN.md` instead.
- Mobbin's terms restrict caching and re-hosting its content. Read [Mobbin's terms](https://mobbin.com/terms) before
  commercial use.
- Refero's terms allow its content in moodboards and design files for your own and client work, but not
  redistribution. See [Refero's terms](https://doc.refero.design/legal/terms-of-use).
- Lazyweb screenshots remain the property of their owners.
- Pinterest, Dribbble and Behance are not scraped; bring your own finds as user-provided items.

Mobbin, Refero and Lazyweb are trademarks of their owners. This plugin is independent and is not affiliated with or
endorsed by them. This is not legal advice.

## License

MIT. See `LICENSE`.
