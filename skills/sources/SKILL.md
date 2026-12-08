---
name: sources
allowed-tools: Bash(python3 *sources_config.py*), mcp__plugin_magpie-moodboard_mobbin__authenticate, mcp__plugin_magpie-moodboard_refero__authenticate, Read(~/.claude/plugins/cache/*/magpie-moodboard/**)
description: Show or change which reference sources Magpie uses (Mobbin and Refero). Use when the user wants to switch Mobbin or Refero on or off, got or cancelled a plan, or asks which sources Magpie will search.
---

# Moodboard sources

Show the current choice and let the user change it.

1. Read the choice with `python3 "${CLAUDE_PLUGIN_ROOT}/skills/moodboard/scripts/sources_config.py" get "${CLAUDE_PLUGIN_DATA}"`.
   If it prints `{}`, nothing has been chosen yet: say so and ask the question from the first-run section of
   `${CLAUDE_PLUGIN_ROOT}/skills/moodboard/SKILL.md`.
   Never read or write the file with the Read, Write or Edit tools: Claude Code treats the plugin data folder (under `~/.claude/`)
   as sensitive and refuses or prompts for every direct edit there.
2. Tell the user in one short list what moodboard will use: Lazyweb and Awwwards (always on, free), and Mobbin and Refero as
   `enabled` or `declined`.
3. Ask what to change with AskUserQuestion (multi-select over Mobbin and Refero, each option saying what it will become).
   Skip the question if the user already said what they want.
4. Save the new values with
   `python3 "${CLAUDE_PLUGIN_ROOT}/skills/moodboard/scripts/sources_config.py" set "${CLAUDE_PLUGIN_DATA}" --mobbin enabled|declined --refero enabled|declined`
   (pass only the sources that change; it keeps every other key and sets `asked` to today).
5. For a source that was just enabled, check whether a server for it already answers (ToolSearch the source name; any
   server counts, not only this plugin's). If none does, offer to sign in now through Claude: call the sign-in tool
   whose name ends in `mobbin__authenticate` or `refero__authenticate`, then check again. Only when there is no such
   tool, give the manual step: run `/mcp`, pick `plugin:magpie-moodboard:mobbin` or `plugin:magpie-moodboard:refero` and
   choose Authenticate. It needs the user's own paid plan; this plugin includes no access to it.
6. For a source that was just declined, confirm it will not be used or mentioned again.
