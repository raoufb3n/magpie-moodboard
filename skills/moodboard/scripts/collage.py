#!/usr/bin/env python3
"""Collage layout: pack a board's references into one wall of edge-to-edge tiles, each screen shown whole.

This is the engine behind the Collage view of every board. The wall is a tree of
cuts (a guillotine layout): every cut puts two groups side by side or one above the other, across one even gutter.
Sizes are not chosen first and filled after; they follow from the images. In a side-by-side cut both groups share a
height, in a stacked cut both share a width, so every tile comes out at exactly its image's own shape and no screen
is cut. The wall has no holes, and its outline is whatever the tree adds up to.

The work is choosing the tree. A few thousand trees are built from a fixed seed (the same board always gets the same
wall) and scored: the outline should match the canvas shape asked for (wide for desktop and the poster, tall for
phones), no tile should shrink to a sliver next to a giant one, and the lead reference of each cluster should land on
one of the larger tiles. The best tree wins.

Used by render_board.py (the Collage view in board.html), export_png.py (--view collage) and figma_board.py
(script ... collage).
Stdlib only.

Usage (debug): collage.py board.json [--wide|--tall]   prints the rectangles as JSON
"""
import json, math, os, random, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figma_board as fb  # image_size, item_platform, load

# Target canvas shapes, in abstract units. The width is fixed; the height follows from the layout and lands close to
# the one given here. Wide is for desktop screens and the poster, tall is for phones.
CANVAS = {"wide": (1600, 960), "tall": (900, 1500)}
GUTTER = 10
TRIES = 3000  # trees tried per wall; well under a second for 24 references
DEFAULT_ASPECT = {"ios": 0.46, "web": 1.6, "print": 0.71}   # width / height when an item has no readable image
MIN_ASPECT, MAX_ASPECT = 0.3, 3.0            # only longer captures (full-page scrolls) are trimmed, from the bottom


def aspects(board, base):
    """Every item in board order as {id, aspect, true_aspect, n, section, lead}. n is the R01.. number used elsewhere."""
    out, n = [], 0
    for si, sec in enumerate(board.get("sections", []) or []):
        for it in sec.get("items", []) or []:
            n += 1
            true = None
            lp = it.get("local_path")
            if lp:
                size = fb.image_size(os.path.join(base, lp))
                if size and size[0] and size[1]:
                    true = size[0] / size[1]
            if not true:
                true = DEFAULT_ASPECT[fb.item_platform(board, it)]
            # the lead reference of each cluster (or any item marked "feature": true) should get a larger tile
            lead = it.get("feature") is True or (it.get("feature") is None and not any(o["section"] == si for o in out))
            out.append({"id": str(it.get("id") or it.get("title") or f"item-{n}"), "n": n, "section": si, "lead": bool(lead),
                        "aspect": min(MAX_ASPECT, max(MIN_ASPECT, true)), "true_aspect": true})
    return out


def _interleave(items):
    """Spread the clusters through the wall: one from each in turn, so a cluster does not sit in one corner."""
    by = {}
    for it in items:
        by.setdefault(it["section"], []).append(it)
    queues, out = list(by.values()), []
    while any(queues):
        for q in queues:
            if q:
                out.append(q.pop(0))
    return out


# A node's width is an affine function of its height, w = a*h + b (b collects the gutters inside it).
#   leaf:          a = aspect, b = 0
#   side by side:  both share h, so a = a1 + a2, b = b1 + b2 + gap
#   stacked:       both share w; h = (w - b1)/a1 + (w - b2)/a2 + gap, solved for w
def _leaf(item):
    return {"item": item, "a": item["aspect"], "b": 0.0}


def _join(n1, n2, kind, gap):
    if kind == "row":
        a, b = n1["a"] + n2["a"], n1["b"] + n2["b"] + gap
    else:
        s = 1 / n1["a"] + 1 / n2["a"]
        a, b = 1 / s, (n1["b"] / n1["a"] + n2["b"] / n2["a"] - gap) / s
    return {"kids": (n1, n2), "kind": kind, "a": a, "b": b}


def _build(order, rng, gap, target):
    """A random tree over the list, in order. Each cut is side by side or stacked, leaning toward whichever brings
    that part of the wall closer to the target shape, with some chance of the other so the trees vary."""
    if len(order) == 1:
        return _leaf(order[0])
    n = len(order)
    lo, hi = max(1, n // 4), min(n - 1, n - n // 4)
    k = rng.randint(lo, hi) if hi >= lo else rng.randint(1, n - 1)
    left, right = _build(order[:k], rng, gap, target), _build(order[k:], rng, gap, target)
    row, col = _join(left, right, "row", gap), _join(left, right, "col", gap)
    fit = lambda nd: abs(math.log(max(nd["a"], 1e-6) / target))
    better, worse = (row, col) if fit(row) <= fit(col) else (col, row)
    return better if rng.random() < 0.75 else worse


def _place(node, x, y, w, h, gap, out):
    if "item" in node:
        out.append(dict(node["item"], x=x, y=y, w=w, h=h))
        return
    n1, n2 = node["kids"]
    if node["kind"] == "row":
        w1 = n1["a"] * h + n1["b"]
        _place(n1, x, y, w1, h, gap, out)
        _place(n2, x + w1 + gap, y, w - w1 - gap, h, gap, out)
    else:
        h1 = (w - n1["b"]) / n1["a"]
        _place(n1, x, y, w, h1, gap, out)
        _place(n2, x, y + h1 + gap, w, h - h1 - gap, gap, out)


def _score(rects, h, target_h):
    """Lower is better."""
    shape = abs(math.log(h / target_h)) * 6                       # outline close to the canvas asked for
    areas = sorted(r["w"] * r["h"] for r in rects)
    mid = areas[len(areas) // 2]
    small = sum(max(0.0, 0.35 - a / mid) for a in areas) * 4       # no slivers next to giants
    big = sum(max(0.0, a / mid - 4.0) for a in areas)              # and no single tile swallowing the wall
    leads = [r["w"] * r["h"] for r in rects if r["lead"]]
    lead = sum(max(0.0, 1.5 - a / mid) for a in leads) * 0.8 if len(leads) < len(rects) else 0.0
    return shape + small + big + lead


def layout(items, width, height, gap=GUTTER, tries=TRIES, seed="magpie"):
    """(rects, wall height) for a wall `width` wide whose height lands close to `height`.
    Each rect is {id, n, x, y, w, h, crop}; crop is 0 unless an extreme capture was trimmed (see MIN_ASPECT)."""
    if not items:
        return [], float(height)
    rng = random.Random(str(seed))
    target = width / height
    base = _interleave(items)
    best = None
    for t in range(tries):
        order = base[:] if t == 0 else rng.sample(base, len(base))
        root = _build(order, rng, gap, target)
        h = (width - root["b"]) / root["a"]
        if h <= 0:
            continue
        rects = []
        _place(root, 0.0, 0.0, float(width), h, gap, rects)
        if min(min(r["w"], r["h"]) for r in rects) <= 1:
            continue
        sc = _score(rects, h, height)
        if best is None or sc < best[0]:
            best = (sc, rects, h)
    if best is None:  # cannot happen with sane gutters, but never return nothing
        return [], float(height)
    _, rects, h = best
    for r in rects:
        true = r.pop("true_aspect")
        r["crop"] = round(1 - min(true, r["aspect"]) / max(true, r["aspect"]), 3)
        for k in ("x", "y", "w", "h"):
            r[k] = round(r[k], 2)
    return sorted(rects, key=lambda r: (r["y"], r["x"])), round(h, 2)


def board_layout(board, base, shape="wide"):
    """(rects, width, height) for a board. The height follows from the layout."""
    w, h = CANVAS[shape]
    rects, real_h = layout(aspects(board, base), w, h, seed=board.get("slug") or board.get("title") or "magpie")
    return rects, w, real_h


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    b, base, _ = fb.load(sys.argv[1])
    shape = "tall" if "--tall" in sys.argv else "wide"
    rects, W, H = board_layout(b, base, shape)
    print(json.dumps({"canvas": [W, H], "tiles": rects}, indent=1))
