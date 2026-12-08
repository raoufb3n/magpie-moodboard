---
name: sources
description: Show or change which reference sources Magpie uses (Mobbin and Refero). Use when the user wants to switch Mobbin or Refero on or off, got or cancelled a plan, or asks which sources Magpie will search.
---

# Moodboard sources

Show the current choice and let the user change it.

1. Read `moodboard/sources.json` in the current project with the Read tool. If it is missing or has no `sources` key,
   nothing has been chosen yet: say so and ask the question from the first-run section of the moodboard skill.
2. Tell the user in one short list what moodboard will use: Lazyweb (always on, free), and Mobbin and Refero as
   `enabled` or `declined`.
3. Ask what to change with AskUserQuestion (multi-select over Mobbin and Refero, each option saying what it will become).
   Skip the question if the user already said what they want.
4. Save the new values with the Write tool to `moodboard/sources.json`, in the shape
   `{"schema":1,"asked":"YYYY-MM-DD","sources":{"mobbin":"enabled|declined","refero":"enabled|declined"}}`. Change only
   the sources the user changed, keep every other key, and set `asked` to today.
5. For a source that was just enabled, check whether a server for it already answers (any server counts). If none
   does, offer to sign in through Claude with the tool whose name ends in `mobbin__authenticate` or
   `refero__authenticate`, then check again. Only without such a tool: run `/mcp`, pick `plugin:magpie-moodboard:mobbin`
   or `plugin:magpie-moodboard:refero`, and choose Authenticate. It needs the user's own paid plan; this plugin includes
   no access to it.
6. For a source that was just declined, confirm it will not be used or mentioned again.
