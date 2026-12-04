---
name: sources
description: Show or change which reference sources Magpie uses (Mobbin and Refero). Use when the user wants to switch Mobbin or Refero on or off, got or cancelled a plan, or asks which sources Magpie will search.
---

# Moodboard sources

Show the current choice and let the user change it.

1. Read `${CLAUDE_PLUGIN_DATA}/config.json` with the Read tool. If it is missing, nothing has been chosen yet: say so and ask the
   question from the first-run section of the `moodboard` skill.
2. Tell the user in one short list what moodboard will use: Lazyweb and Awwwards (always on, free), and Mobbin and Refero as
   `enabled` or `declined`.
3. Ask what to change with AskUserQuestion (multi-select over Mobbin and Refero, each option saying what it will become).
   Skip the question if the user already said what they want.
4. Write the new `sources` values back with the Write tool, keeping every other key in the file and setting `asked` to today's date.
5. For a source that was just enabled, explain the one-time sign-in: run `/mcp`, pick that server, choose Authenticate. It needs
   the user's own paid plan; this plugin includes no access to it.
6. For a source that was just declined, confirm it will not be used or mentioned again.
