# Exports: Figma board and PNG

## Figma board (only when asked)

Prerequisites: the Figma MCP is connected, the user has a Full seat (or a draft file), and the `figma-use` skill is loaded
(it is MANDATORY before calling `use_figma`). Boards go into the **user's own file**; they stay private working material.

1. Get or create the target file: ask for a Figma URL, or call `create_new_file` ("Moodboard - <title>"), then
   `create_session` with the file key before any file tool.
2. Upload local images with `upload_assets` from `moodboard/<slug>/assets/` (Mobbin URLs expire, so never hotlink).
3. Build with `use_figma` on one page named "Moodboard":
   - Top frame "Direction": thesis text, keyword chips, avoid list.
   - "Palette" frame: swatches as **local color variables** (collection "Moodboard") named by role, plus labeled rectangles.
   - "Type" frame: text styles for heading and body (use fonts that exist in Figma; fall back to Inter and note it).
   - One auto-layout section frame per cluster (wrap on, 24px gap), each tile = image + title + "take" caption + source link text.
4. Verify with `get_screenshot` and fix overlaps and overflowing text. Report the file link.
5. If `use_figma` fails or is unavailable, say so, deliver `board.html`, and offer to retry. Do not fake a Figma file.

## PNG of the board

After `board.html` exists, try in order:
```bash
# Chrome or Chromium (macOS path shown)
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu \
  --hide-scrollbars --window-size=1600,2400 --screenshot=board.png board.html
# or: chromium --headless --screenshot=board.png --window-size=1600,2400 board.html
# or: npx playwright screenshot --full-page --viewport-size=1600,1000 board.html board.png
```
If none is available, tell the user to open `board.html` and use the browser's full-page screenshot.
