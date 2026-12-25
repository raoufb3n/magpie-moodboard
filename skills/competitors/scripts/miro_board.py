#!/usr/bin/env python3
"""Turn a competitor analysis.json into SVG documents for the Miro MCP, and upload its screens.

Usage:
  miro_board.py plan   <analysis.json>                        summary: name, size, parts, images (prints JSON)
  miro_board.py svg    <analysis.json> start [--at X,Y]        heading, opportunities, journey
  miro_board.py svg    <analysis.json> patterns [--at X,Y]     the pattern grid
  miro_board.py svg    <analysis.json> findings [--at X,Y]     a frame of sticky notes per competitor
  miro_board.py svg    <analysis.json> pins --in <frameId>     the numbered pins, inside the Journey frame
  miro_board.py images <analysis.json>                         arguments for image_get_upload_url, one entry per screen
  miro_board.py upload <analysis.json> <uploads.json>          PUT each screen to its upload URL, then delete the file

--at is the top-left corner of the whole analysis on the board (default 0,0): pass the same one to every part.
Every position is computed here, so the parts fit together in any order, except that pins go on after the images.
uploads.json is a list of {"id": "<screen id>", "url": "<upload_url>"}.
Each `svg` command prints one document to pass on exactly as printed: pins to canvas_update_from_svg, because only that
tool adds items to an existing frame, the others to canvas_create_from_svg. Stdlib only.
"""
import base64, json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "moodboard", "scripts")]
from figjam_board import finding_parts, pattern_data, screens, start_data
from figma_board import image_size, mime, post_images
from render_analysis import check, local_image, screen_id
from render_board import e

MAX_SVG = 200000             # canvas_create_from_svg limit
MAX_IMAGE = 6000000          # image_get_upload_url limit, in bytes
PAD, GAP, HEAD = 64, 64, 144  # HEAD: from the top of a frame to its content
NAME_W, PHONE_W, PIN = 280, 300, 48
NOTE_W, NOTE_H = 480, 312
PATTERN_W, CELL_W, VERDICT_W = 420, 150, 220  # smallest pattern name and cell, and the last column
INK, BODY = "#1a1a1a", "#595959"
SEEN_FILL = {"yes": "#adf0c7", "partial": "#fff6b6", "no": "#ffc6c6", "unknown": "#ffffff"}


# ---------- text ----------
def height(text, size, width, bold=False):
    """Room for wrapped text: a little more than Miro uses, because the text box grows with its content."""
    em, rows = 0.6 if bold else 0.56, 0
    for para in str(text).split("\n"):
        line = 0
        rows += 1
        for word in para.split():
            w = sum(size * (1 if ord(c) > 0x2E7F else em) for c in word)
            if line and line + size * em + w > width:
                rows += 1; line = 0
            line += w + (size * em if line else 0)
            if line > width:  # one long word breaks over several lines
                rows += math.ceil(line / width) - 1; line %= width
    return math.ceil(rows * size * 1.4)


def text(s, x, y, width, size=24, bold=False, fill=INK, url=None):
    body = e(s).replace("\n", "<br/>")
    if url: body = f'<a href="{e(url)}">{body}</a>'
    if bold: body = f"<b>{body}</b>"
    return f'<textArea x="{round(x)}" y="{round(y)}" width="{round(width)}" font-size="{size}" font-family="noto_sans" fill="{fill}">{body}</textArea>'


class Stack:
    """Places wrapped texts under each other and keeps count of the height."""
    def __init__(self, x, y, width): self.x, self.y, self.w, self.top, self.out = x, y, width, y, []

    def add(self, s, size=24, bold=False, fill=INK, url=None, gap=12):
        if not s: return self
        if self.out: self.y += gap
        self.out.append(text(s, self.x, self.y, self.w, size, bold, fill, url))
        self.y += height(s, size, self.w, bold)
        return self

    @property
    def h(self): return self.y - self.top


def frame(title, w, h, fill, items):
    return {"title": title, "w": round(w), "h": round(h), "fill": fill, "items": [text(title, PAD, PAD, w - PAD * 2, 40, True)] + items}


# ---------- sections ----------
def column_widths(d):
    return [max([PHONE_W] + [s["w"] for s in d["screens"] if s["s"] == i]) for i in range(len(d["steps"]))]


def heading(d, width):
    st = Stack(0, 0, min(width, 1400))
    st.add(d["title"], 64, True).add(d["summary"], 24, fill=BODY, gap=20).add(d["meta"], 16, fill=BODY, gap=20)
    return {"title": None, "w": width, "h": st.h, "items": st.out}


def opportunities(d, width):
    n = min(3, len(d["opps"]))
    w, y, row, out = (width - PAD * 2 - GAP * (n - 1)) / n, HEAD, 0, []
    for i, (title, how, because) in enumerate(d["opps"]):
        if i and i % n == 0: y += row + GAP; row = 0
        st = Stack(PAD + (i % n) * (w + GAP), y, w)
        st.add(f"{i + 1}. {title}", bold=True).add(how, fill=BODY).add(because and "Because of " + because, 16, fill=BODY, gap=16)
        out += st.out; row = max(row, st.h)
    return frame("Where you can win", width, y + row + PAD, "#eaf9ef", out)


def journey(d, width):
    """The journey frame, plus the box of every image inside it: {screen id: (x, y, w, h)}."""
    cols, xs, x = column_widths(d), [], PAD + NAME_W
    for w in cols: xs.append(x); x += w + GAP
    out, boxes, y = [], {}, HEAD
    for i, step in enumerate(d["steps"]): out.append(text(f"{i + 1}. {step}", xs[i], y, cols[i], bold=True))
    y += max(height(f"{i + 1}. {s}", 24, cols[i], True) for i, s in enumerate(d["steps"])) + 32
    for cid, name, note in d["comps"]:
        st = Stack(PAD, y, NAME_W - 40).add(name, bold=True).add(note, 16, fill=BODY, gap=8)
        out += st.out; row = st.h
        for i in range(len(d["steps"])):
            s = next((s for s in d["screens"] if s["c"] == cid and s["s"] == i), None)
            if s and s["img"]:
                boxes[s["id"]] = (xs[i], y, s["w"], s["h"]); h = s["h"]
                if s["url"]:
                    out.append(text("See the source", xs[i], y + h + 12, s["w"], 16, fill=BODY, url=s["url"])); h += 12 + height("See the source", 16, s["w"])
            else:
                label = "The image is not downloaded" if s else "No screen found for this step"
                h = height(label, 16, cols[i]); out.append(text(label, xs[i], y, cols[i], 16, fill=BODY, url=s and s["url"]))
            row = max(row, h)
        y += row + GAP
    return frame("The journey, side by side", width, y - GAP + PAD, "#ffffff", out), boxes


def patterns(a, width):
    d = pattern_data(a)
    n, last = len(d["head"]) - 2, VERDICT_W
    cell = min(240, max(CELL_W, (width - PAD * 2 - PATTERN_W - 16 - last) / n - 16))
    first = width - PAD * 2 - last - n * (cell + 16) - 16
    xs = [PAD + first + 16 + i * (cell + 16) for i in range(n)] + [width - PAD - last]
    y, out = HEAD, [text(d["head"][0], PAD, HEAD, first, 16, True, BODY)]
    out += [text(h, x, y, cell if i < n else last, 16, True, BODY) for i, (h, x) in enumerate(zip(d["head"][1:], xs))]
    y += max(height(h, 16, cell, True) for h in d["head"][1:]) + 20
    for r in d["rows"]:
        st = Stack(PAD, y, first).add(r["name"], bold=True).add(r["note"], 16, fill=BODY, gap=8)
        h = max(72, st.h); out += st.out
        for x, (k, label) in zip(xs, r["seen"]):
            border = 'stroke="#b0b0b0" stroke-width="2"' if k == "unknown" else 'stroke="none"'
            out.append(f'<rect x="{round(x)}" y="{round(y)}" width="{round(cell)}" height="{round(h)}" rx="12" fill="{SEEN_FILL[k]}" {border} '
                       f'data-content="{e(label)}" data-text-color="{INK}" data-font-family="noto_sans" data-font-size="20"/>')
        out.append(text(r["verdict"], xs[-1], y + (h - height(r["verdict"], 24, last, True)) / 2, last, 24, True))
        y += h + 20
    return frame("Shared patterns and gaps", width, y - 20 + PAD, "#f0f5fd", out)


def findings(part, width):
    n, out = max(1, int((width - PAD * 2 + 32) // (NOTE_W + 32))), []
    for i, f in enumerate(part["notes"]):
        ev = "<br>".join(f'<a href="{e(u)}">{e(label)}</a>' if u else e(label) for label, u in f["ev"])
        body = f'{e(f["tag"])}<br><b>{e(f["title"])}</b><br>' + (e(f["why"]) + "<br>" if f["why"] else "") + ev
        out.append(f'<rect data-type="sticky" x="{PAD + (i % n) * (NOTE_W + 32)}" y="{HEAD + (i // n) * (NOTE_H + 32)}" width="{NOTE_W}" height="{NOTE_H}" '
                   f'data-color="{"light_pink" if f["kind"] == "weak" else "light_green"}" data-content="{e(body)}"/>')
    rows = math.ceil(len(part["notes"]) / n)
    return frame("Findings: " + part["name"], width, HEAD + rows * (NOTE_H + 32) - 32 + PAD, "#f7f7f7", out)


def layout(a, base):
    """Every section with its y, from top to bottom, and the image boxes inside the Journey frame."""
    d = start_data(a, base)
    cols = column_widths(d)
    width = max(1600, PAD * 2 + NAME_W + sum(cols) + GAP * (len(cols) - 1),
                PAD * 2 + PATTERN_W + 16 + len(d["comps"]) * (CELL_W + 16) + VERDICT_W)
    main, boxes = journey(d, width)
    parts = [("start", heading(d, width))] + ([("start", opportunities(d, width))] if d["opps"] else []) + [("start", main)]
    if a.get("patterns"): parts.append(("patterns", patterns(a, width)))
    parts += [("findings", findings(p, width)) for p in finding_parts(a)]
    y = 0
    for _, s in parts: s["y"] = y; y += s["h"] + (80 if s["title"] is None else 160)
    return parts, boxes, width, y - 160


def svg(sections, x0, y0):
    out = []
    for s in sections:
        x, y = x0, y0 + round(s["y"])
        if s["title"] is None:  # loose texts have no frame, so they carry board coordinates themselves
            out += [re.sub(r' x="(-?\d+)" y="(-?\d+)"', lambda m: f' x="{int(m[1]) + x}" y="{int(m[2]) + y}"', t, count=1) for t in s["items"]]
        else:
            out += [f'<g transform="translate({x},{y})" data-frame="{e(s["title"])}">',
                    f'<rect data-type="frame" x="0" y="0" width="{s["w"]}" height="{s["h"]}" fill="{s["fill"]}" data-title="{e(s["title"])}"/>', *s["items"], "</g>"]
    return "<svg>\n" + "\n".join(out) + "\n</svg>"


def pins(d, boxes, frame_id):
    out = []
    for s in d["screens"]:
        if s["id"] not in boxes: continue
        x, y, w, h = boxes[s["id"]]
        for ref, mx, my in s["marks"]:
            cy = y + min(h - PIN / 2, max(PIN / 2, h * my / 100))
            fill = "#bd0a0a" if d["kinds"][ref] == "weak" else "#067429"
            out.append(f'<circle cx="{round(x + w * mx / 100)}" cy="{round(cy)}" r="{PIN // 2}" fill="{fill}" stroke="#ffffff" stroke-width="3" '
                       f'data-content="{e(ref)}" data-text-color="#ffffff" data-font-family="noto_sans" data-font-size="16" data-font-weight="bold"/>')
    return f'<svg>\n<g data-miro-id="{frame_id}" data-frame="">\n' + "\n".join(out) + "\n</g>\n</svg>" if out else ""


# ---------- images ----------
def image_body(s):
    """(type, function that returns the bytes) as Miro takes them.

    Miro has no crop and no WebP, so a very tall or WebP screen is wrapped in an SVG that shows its top part.
    """
    kind = mime(s["file"])
    def raw():
        with open(s["file"], "rb") as f: return f.read()
    size = image_size(s["file"])
    if (kind != "image/webp" and s["keep"] >= 1) or not size: return kind, raw
    def wrapped():
        w, h = size
        src = f"data:{kind};base64," + base64.b64encode(raw()).decode()
        show = round(h * s["keep"])
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{show}" viewBox="0 0 {w} {show}">'
                f'<image width="{w}" height="{h}" xlink:href="{src}"/></svg>').encode()
    return "image/svg+xml", wrapped


def main(argv):
    args, at, frame_id = argv[1:], (0, 0), ""
    if "--in" in args:
        i = args.index("--in"); frame_id = args[i + 1] if i + 1 < len(args) else ""; del args[i:i + 2]
        if not re.fullmatch(r"\d+", frame_id):
            print("error: --in must be the data-miro-id of the Journey frame", file=sys.stderr); return 2
    if "--at" in args:
        i = args.index("--at"); m = re.fullmatch(r"(-?\d+),(-?\d+)", args[i + 1] if i + 1 < len(args) else ""); del args[i:i + 2]
        if not m:
            print("error: --at must look like 1200,-400 (whole numbers)", file=sys.stderr); return 2
        at = (int(m[1]), int(m[2]))
    if len(args) < 2 or args[0] not in ("plan", "svg", "images", "upload") or (args[0] in ("svg", "upload") and len(args) < 3):
        print(__doc__, file=sys.stderr); return 2
    with open(args[1], encoding="utf-8") as f: a = json.load(f)
    bad = check(a)
    if bad:
        print("error: " + "; ".join(bad), file=sys.stderr); return 1
    base = os.path.dirname(os.path.abspath(args[1]))
    odd = [s for s in a.get("screens", []) if local_image(s, base) and not mime(local_image(s, base))]
    if odd:
        print("WARN left out, not a PNG, JPEG, GIF or WebP file: " + ", ".join(screen_id(s) for s in odd) + ". Convert it and update local_path.", file=sys.stderr)
        for s in odd: s["local_path"] = ""
    shots = {s["id"]: s for s in screens(a, base)}
    sections, boxes, width, total = layout(a, base)
    if args[0] == "plan":
        name = "Competitor analysis · " + a["title"]
        print(json.dumps({"boardName": name if len(name) <= 60 else name[:59].rstrip() + "…", "width": width, "height": round(total),
                          "parts": list(dict.fromkeys(p for p, _ in sections)), "images": len(boxes),
                          "noImage": [i for i in shots if i not in boxes], "pins": sum(len(shots[i]["marks"]) for i in boxes)}, ensure_ascii=False, indent=1)); return 0
    if args[0] == "images":  # x and y are the image's centre, inside the Journey frame
        names = {c["id"]: c["name"] for c in a["competitors"]}
        print(json.dumps([{"id": i, "title": f'{names[shots[i]["c"]]}: {a["steps"][shots[i]["s"]]}', "content_type": image_body(shots[i])[0],
                           "x": round(x + w / 2), "y": round(y + h / 2), "width": w} for i, (x, y, w, h) in boxes.items()], ensure_ascii=False, indent=1)); return 0
    if args[0] == "upload":
        return post_images({i: image_body(shots[i]) for i in boxes}, args[2], method="PUT", limit=MAX_IMAGE)
    part = args[2]
    known = list(dict.fromkeys(p for p, _ in sections)) + ["pins"]
    if part not in known:
        print(f"error: part must be one of: {', '.join(known)}", file=sys.stderr); return 2
    if part == "pins" and not frame_id:
        print("error: pins needs --in <frameId>, the data-miro-id of the Journey frame", file=sys.stderr); return 2
    doc = pins(start_data(a, base), boxes, frame_id) if part == "pins" else svg([s for p, s in sections if p == part], *at)
    if not doc:
        print("error: there are no pins to place", file=sys.stderr); return 1
    if len(doc) > MAX_SVG:
        print(f"error: the {part} document is {len(doc)} characters, over the {MAX_SVG} limit. Shorten the texts or split the analysis.", file=sys.stderr); return 1
    print(doc); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
