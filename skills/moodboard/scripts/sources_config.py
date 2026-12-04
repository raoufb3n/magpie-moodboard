#!/usr/bin/env python3
"""Read or save Magpie's source choice (which paid sources the user wants).

Usage:
  sources_config.py get <data_dir>
  sources_config.py set <data_dir> [--mobbin enabled|declined] [--refero enabled|declined]

<data_dir> is the plugin data folder (${CLAUDE_PLUGIN_DATA}); if empty, the CLAUDE_PLUGIN_DATA environment
variable is used. The file is <data_dir>/config.json:
  {"schema":1,"asked":"YYYY-MM-DD","sources":{"mobbin":"enabled|declined","refero":"enabled|declined"}}

`get` prints the stored JSON, or {} when nothing has been chosen yet (the normal first-run case).
`set` keeps every other key, sets `asked` to today and prints the saved JSON. Stdlib only.

This script exists because Claude Code treats files under ~/.claude/ as sensitive, so its Write tool asks
for (or, in headless runs, refuses) every edit to the plugin data folder, even with an allow rule.
"""
import datetime, json, os, sys, tempfile

SCHEMA = 1
SOURCES = ("mobbin", "refero")
VALUES = ("enabled", "declined")


def config_path(data_dir):
    data_dir = data_dir or os.environ.get("CLAUDE_PLUGIN_DATA", "")
    if not data_dir or "${" in data_dir:
        raise SystemExit("error: plugin data folder unknown (pass ${CLAUDE_PLUGIN_DATA} as the first argument)")
    return os.path.join(os.path.expanduser(data_dir), "config.json")


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as e:
        print(f"warning: ignoring unreadable {path}: {e}", file=sys.stderr)
        return {}


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".config-", suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def main(argv):
    if len(argv) < 3 or argv[1] not in ("get", "set"):
        print(__doc__, file=sys.stderr)
        return 2
    cmd, path, rest = argv[1], config_path(argv[2]), argv[3:]
    data = load(path)
    if cmd == "get":
        print(json.dumps(data, ensure_ascii=False))
        return 0
    changes = {}
    while rest:
        flag = rest.pop(0)
        name = flag[2:] if flag.startswith("--") else ""
        if name not in SOURCES or not rest or rest[0] not in VALUES:
            print(f"error: expected --mobbin|--refero followed by {'|'.join(VALUES)}, got {flag!r}", file=sys.stderr)
            return 2
        changes[name] = rest.pop(0)
    if not changes:
        print("error: nothing to set", file=sys.stderr)
        return 2
    sources = data.get("sources") if isinstance(data.get("sources"), dict) else {}
    sources.update(changes)
    data.update(schema=SCHEMA, asked=datetime.date.today().isoformat(), sources=sources)
    save(path, data)
    print(json.dumps(data, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
