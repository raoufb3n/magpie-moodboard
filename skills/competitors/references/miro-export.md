# Miro export

`scripts/miro_board.py` prints the SVG documents that build the board, so every board is laid out the same way:

- a heading with the summary;
- **Where you can win**: the opportunities, each naming its findings;
- **The journey, side by side**: one row per competitor and one column per step, with numbered pins (red for weak points,
  green for strengths) on the screens and a source link under each;
- **Shared patterns and gaps**: a grid of coloured, editable cells;
- **Findings**, one frame per competitor that has any: a sticky note per finding, so the team can move, group and vote on them.

Nothing already on a board is changed.

## Requirements

- The official Miro MCP server (ToolSearch `miro canvas image upload`; the full names differ between setups) with
  `canvas_get_canvas_composer_skill`, `canvas_search`, `canvas_create_from_svg`, `canvas_update_from_svg`,
  `canvas_read_as_svg`, `image_get_upload_url` and `image_create`. If one is missing, say so before you start.
  A new board also needs `board_create`: without it, offer only an existing board.
- Before the first `canvas_*` call, call `canvas_get_canvas_composer_skill` once without arguments, as Miro asks. The script
  already follows Miro's format, so skip its design steps, and do not restyle or rewrite what the script prints. Read its
  long `step` "dsl" only if Miro refuses a document.

## Steps

`S` is `${CLAUDE_PLUGIN_ROOT}/skills/competitors/scripts/miro_board.py` and `A` is `moodboard/<slug>/analysis.json`. Run
each command as its own Bash call. Pass each printed document on **exactly as printed**.

1. **Plan.** `python3 "S" plan A` prints `boardName`, `width`, `height`, `parts`, and the image and pin counts.
2. **Board.**
   - **New board:** only when the user chose one after reading the note about plan limits in `SKILL.md`. Call `board_create`
     once with that `boardName`. If the answer has a `plan_limit_notice`, tell the user in your report: a board of theirs is
     now view-only. `X,Y` is `0,0`.
   - **Existing board:** use the link the user gave. Call `canvas_search` with `result_mode` "overview" and take the scopes
     it returns. `X` is the largest `x + width` plus 400 and `Y` the smallest `y`, as whole numbers; on an empty board, `0,0`.
3. **Start.** `python3 "S" svg A start --at X,Y`, then `canvas_create_from_svg`. In `result_svg`, keep the `data-miro-id` of
   the frame "The journey, side by side": it is `F` below. If the answer says that auto-placement moved the batch, add that
   shift to `X,Y` for the next steps.
4. **Images.** `python3 "S" images A` prints one entry per screen. `B` is the board link with `?moveToWidget=F`.
   1. For each entry, call `image_get_upload_url` with `miro_url` `B` and the entry's `content_type`, `title`, `x`, `y` and
      `width`. Several calls can go in one turn. A link works once and expires after 10 minutes, so with many screens do
      about six at a time, through step 3 below.
   2. Write `moodboard/<slug>/miro-uploads.json` as `[{"id": "<id>", "url": "<upload_url>"}, ...]`, copying each link whole,
      then run `python3 "S" upload A moodboard/<slug>/miro-uploads.json`. It sends the images and deletes that file. If some
      fail, it leaves only those in the file: get a new link for each, replace the old ones, and run it once more.
   3. For each uploaded screen, call `image_create` with `miro_url` `B` and its `token` as `image_token`.
5. **Pins**, after all images, because new items land on top. `python3 "S" svg A pins --in F`, then `canvas_update_from_svg`.
   Skip it when `plan` says 0 pins.
6. **Patterns and findings.** For each of the two that `plan` lists in `parts`: `python3 "S" svg A <part> --at X,Y`, then
   `canvas_create_from_svg`.
7. **Check.** Look at `failed_items` in every answer. Miro always reports that some sizes were measured differently: that is
   expected, and the layout leaves room for it. Read the journey frame once with `canvas_read_as_svg` (`widget_ids` `F`) and
   confirm that it holds as many images and pins as `plan` said.
8. **Report** the board link, whether it is new or existing, any plan notice, and any screen that is missing. Say that the
   board holds third-party screenshots, so it should stay within the team. Do not share the board or change who can see it.

If Miro keeps failing, say so and keep `analysis.html` as the result. Never claim a board that was not built, and never
delete anything on a board.
