#!/usr/bin/env python3
"""Add images the user saved by hand (Pinterest pins, scans, screenshots) to a board.json.

Usage: import_images.py path/to/folder path/to/board.json [--source pinterest|user] [--section NAME] [--max 60]

Copies the images at the top level of the folder (newest first, at most --max) into assets/ next to board.json and
appends one item per image to a section (default "Saved images"), ready to be looked at, titled and clustered.
board.json is created when it does not exist. Running it again skips images that are already on the board.

Stdlib only, and it never goes online: Pinterest does not allow automated access, so a pin gets here only when its
user saved it. On macOS the browser records where a download came from; when that names a pin, its link becomes the
item's source_url and the item is marked as Pinterest.
"""
import argparse, hashlib, json, os, plistlib, re, subprocess, sys
from urllib.parse import urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figma_board import image_size

EXT = {b"\x89PNG": ".png", b"GIF8": ".gif", b"RIFF": ".webp", b"\xff\xd8\xff": ".jpg"}
UNREADABLE = (".avif", ".heic", ".heif", ".tif", ".tiff", ".bmp", ".svg")  # images the board cannot use as they are
SMALL = 400  # px; Pinterest's grid thumbnails are 236 wide


def where_from(path):
    """URLs macOS stored for a download (the file, then the page it was on); [] when there are none."""
    if sys.platform != "darwin":
        return []
    try:
        r = subprocess.run(["/usr/bin/xattr", "-px", "com.apple.metadata:kMDItemWhereFroms", path],
                           capture_output=True, text=True, timeout=10)
        urls = plistlib.loads(bytes.fromhex("".join(r.stdout.split()))) if r.returncode == 0 else []
    except (OSError, ValueError, subprocess.SubprocessError, plistlib.InvalidFileException):
        return []
    return [u for u in urls if isinstance(u, str)] if isinstance(urls, list) else []


def is_pinterest(url):
    host = (urlsplit(url).hostname or "").lower()
    return host == "pin.it" or host.endswith((".pinimg.com", ".pin.it")) or bool(
        re.fullmatch(r"([a-z0-9-]+\.)*pinterest\.(com|[a-z]{2}|com?\.[a-z]{2})", host))


def pin_link(urls):
    """The first pin page among the URLs, without tracking parameters."""
    for u in urls:
        if not (u.startswith("https://") and is_pinterest(u)):
            continue
        host, path = urlsplit(u).hostname, urlsplit(u).path
        m = re.match(r"/pin/[^/]+", path)
        if m:
            return f"https://{host}{m.group(0)}/"
        if host == "pin.it" and path.strip("/"):
            return f"https://pin.it{path}"
    return ""


def title_from(name):
    """A readable title from the file name, or a placeholder for hashes and "download (3)"."""
    words = re.sub(r"[\s_-]+", " ", re.sub(r"\(\d+\)", "", os.path.splitext(name)[0])).strip()
    junk = re.fullmatch(r"(?i)(download|images?|unnamed|untitled|img|[0-9a-f ]{16,}|[\d .]+)( [\d .]+)?", words)
    return "Untitled image" if junk or not words else words[:80]


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("board")
    ap.add_argument("--source", choices=("pinterest", "user"), default="user")
    ap.add_argument("--section", default="Saved images")
    ap.add_argument("--max", type=int, default=60)
    a = ap.parse_args(argv[1:])
    if a.max < 1: ap.error("--max must be 1 or more")

    folder = os.path.expanduser(a.folder)
    if not os.path.isdir(folder):
        print(f"error: no such folder: {folder}", file=sys.stderr); return 2
    board = {}
    if os.path.exists(a.board):
        with open(a.board, encoding="utf-8") as f: board = json.load(f)
    base = os.path.dirname(os.path.abspath(a.board))
    assets = os.path.join(base, "assets"); os.makedirs(assets, exist_ok=True)
    sections = board.setdefault("sections", [])
    seen = {str(it.get("id")).rsplit("-", 1)[-1] for s in sections for it in s.get("items", [])}

    files = [f.path for f in os.scandir(folder) if f.is_file() and not f.name.startswith(".")]
    files.sort(key=lambda p: (-os.path.getmtime(p), p))
    added, present, unusable, small, left = [], 0, [], [], 0
    for path in files:
        name = os.path.basename(path)
        with open(path, "rb") as f: head = f.read(4)
        ext = next((x for magic, x in EXT.items() if head.startswith(magic)), None)
        size = image_size(path) if ext else None
        if not size or not all(size):
            if ext or name.lower().endswith(UNREADABLE): unusable.append(name)
            continue
        if len(added) >= a.max:
            left += 1; continue
        with open(path, "rb") as f: data = f.read()
        digest = hashlib.sha1(data).hexdigest()[:12]
        if digest in seen:
            present += 1; continue
        seen.add(digest)
        urls = where_from(path)
        source = "pinterest" if any(map(is_pinterest, urls)) else a.source
        item = {"id": f"{source}-{digest}", "source": source, "type": "image", "title": title_from(name),
                "take": "", "caption": "", "local_path": f"assets/{source}-{digest}{ext}"}
        link = pin_link(urls)
        if link: item["source_url"] = link
        with open(os.path.join(base, item["local_path"]), "wb") as out: out.write(data)
        added.append(item)
        if size[0] < SMALL: small.append(f"{name} ({size[0]}x{size[1]})")

    if added:
        sec = next((s for s in sections if s.get("name") == a.section), None)
        if sec is None:
            sec = {"name": a.section, "why": "", "items": []}; sections.append(sec)
        sec.setdefault("items", []).extend(added)
    if added or not os.path.exists(a.board):
        with open(a.board, "w", encoding="utf-8") as f: json.dump(board, f, ensure_ascii=False, indent=2)
    print(f"images: {len(added)} added, {present} skipped as duplicates, {len(unusable)} unusable, {left} over the limit")
    print(f"without a source link: {sum('source_url' not in it for it in added)}")
    if unusable: print("unusable (re-save as PNG or JPEG): " + ", ".join(unusable))
    if small: print("low resolution (open the pin and download the full image): " + ", ".join(small))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
