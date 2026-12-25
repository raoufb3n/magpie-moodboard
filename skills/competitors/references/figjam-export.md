# FigJam export

`scripts/figjam_board.py` prints the scripts that build the board, so every board is laid out the same way:

- a heading with the summary;
- **Where you can win**: the opportunities, each naming its findings;
- **Journey**: one row per competitor and one column per step, with numbered pins (red for weak points, green for
  strengths) on the screens and a source link under each;
- **Patterns**: an editable FigJam table;
- **Findings**, one section per competitor that has any: a sticky note per finding, so the team can move, group and vote on them.

In an existing board everything goes to the right of what is there. Nothing already on the board is changed.

## Requirements

- The official Figma MCP server with `use_figma`, `upload_assets` and `create_new_file` (ToolSearch
  `use_figma upload_assets`; the full names differ between setups).
- A FigJam file, `figma.com/board/...`. For a `/design/` or `/slides/` link, ask for a FigJam link or make a new board.
- Before the first `use_figma` call, load the `figma-use` and `figma-use-figjam` skills, or read
  `skill://figma/figma-use/SKILL.md` and `skill://figma/figma-use-figjam/SKILL.md`. Pass both in `skillNames` on every
  `use_figma` call, with the prefix `resource:` when they were read as resources.

## Steps

`S` is `${CLAUDE_PLUGIN_ROOT}/skills/competitors/scripts/figjam_board.py` and `A` is `moodboard/<slug>/analysis.json`. Run
each command as its own Bash call. Pass each printed script to `use_figma` **exactly as printed**.

1. **Plan.** `python3 "S" plan A` prints `fileName`, the image count and `findingParts`.
2. **File.**
   - **New board:** load the `figma-create-new-file` skill if it exists, then call `whoami`. Use the only plan's `key`; if
     there are several, ask which team. Call `create_new_file` with that `fileName` and `editorType` "figjam".
   - **Existing board:** take the key from the link, `figma.com/board/<fileKey>/...`.

   Then call `create_session` with the file key and a short description, and pass its `sessionId` on every later Figma call.
3. **Start.** `python3 "S" script A start`, then `use_figma`. It returns `lastId`, `pageId` and `images`, a list of
   `[screenId, nodeId]` pairs. Keep the pairs in order.
4. **Images.** Do this straight away: upload URLs work once and expire after about 10 minutes.
   1. Call `upload_assets` with `fileKey`, `sessionId`, `currentPageId` (the `pageId`), `count` and `nodeIds` (the node ids, in the same order). At most 60
      per call.
   2. Write `moodboard/<slug>/figma-uploads.json` as `[{"id": "<screenId>", "url": "<submitUrl>"}, ...]`, matching each
      `targetNodeId` to its screen.
   3. `python3 "S" upload A moodboard/<slug>/figma-uploads.json` sends the images, then deletes that file.
5. **Patterns.** `python3 "S" script A patterns --after <lastId>`, then `use_figma`. Skip it when `plan` says 0 patterns.
6. **Findings.** For each part `n` from 1 to `findingParts`: `python3 "S" script A findings <n> --after <lastId>`, then
   `use_figma`. Always use the `lastId` from the script just before, one at a time.
7. **Finish.** `python3 "S" script A finish --in <lastId from step 3>`, then `use_figma`. It shows the top of very tall screens and returns `missing`:
   screens whose image did not arrive. Retry those once through step 4.
8. **Check.** Take one `get_screenshot` of the Journey section and one of a Findings section. Fix only what is clipped or
   overlapping.
9. **Report** the board link, whether it is new or existing, and any `missing` screens. Say that the board holds
   third-party screenshots, so it should stay within the team.

If a `use_figma` call fails, obey its `safeToRetryWithoutCanvasRead`. If Figma keeps failing, say so and keep
`analysis.html` as the result. Never claim a board that was not built.
