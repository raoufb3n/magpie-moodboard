#!/usr/bin/env python3
"""Render a board.json into a single private, interactive HTML moodboard.

Usage: render_board.py board.json out.html [--embed]
--embed inlines local images as base64 so the page is one portable file.

The page has two views, switched from the toolbar: Board (the interactive board) and Collage (every reference packed
edge to edge, uncropped, on one framed canvas; see collage.py). The Collage view can download itself as a PNG in the
browser and copies a request for Claude to send it to Figma.
Stdlib only. All text is HTML-escaped; the page makes no network requests.

The page themes itself from the board's own palette (background, text, primary),
checks contrast, and falls back to neutral light/dark when the palette is missing or weak.
"""
import base64, html, json, mimetypes, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import collage  # layout engine for the collage wall

SOURCES = {"mobbin": "Mobbin", "refero": "Refero", "lazyweb": "Lazyweb", "awwwards": "Awwwards", "pinterest": "Pinterest", "user": "Your find"}
TYPES = {"screen": "Screen", "flow": "Flow", "section": "Section", "style": "Style", "image": "Image"}
PLATFORMS = {"ios": "iOS", "web": "Web", "android": "Android", "print": "Print and brand"}

# ---------- colour helpers ----------
def norm_hex(h):
    m = re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})", str(h or "").strip())
    if not m: return None
    v = m.group(1)
    if len(v) == 3: v = "".join(c * 2 for c in v)
    return "#" + v[:6].lower()

def lum(h):
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)

def contrast(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)

INK, PAPER = "#101214", "#f5f6f7"
def on_color(bg): return PAPER if contrast(bg, PAPER) >= contrast(bg, INK) else INK

def role_map(pal):
    m = {}
    for c in pal:
        hx = norm_hex(c.get("hex"))
        if not hx: continue
        for k in (c.get("role"), c.get("name")):
            if k: m.setdefault(str(k).lower().strip(), hx)
    return m

def pick_accent(m, bg, fg):
    for k in ("primary", "accent", "primary-alt", "brand", "secondary"):
        if k in m and contrast(m[k], bg) >= 3: return m[k]
    return fg

def theme_vars(bg, fg, surface, acc):
    return f"--bg:{bg};--fg:{fg};--surface:{surface};--acc:{acc};--on-acc:{on_color(acc)}"

def build_themes(pal):
    m = role_map(pal)
    css, names = [], []
    bg = m.get("background") or m.get("bg")
    if bg:
        fg = m.get("text") or m.get("foreground")
        if not fg or contrast(bg, fg) < 4.5: fg = INK if lum(bg) > 0.4 else PAPER
        surf = m.get("surface") or m.get("card") or bg
        acc = pick_accent(m, bg, fg)
        scheme = "light" if lum(bg) > 0.4 else "dark"
        css.append(f":root[data-theme=board]{{{theme_vars(bg, fg, surf, acc)};color-scheme:{scheme}}}")
        names.append("board")
    for name, bg, fg, surf in (("light", "#f3f4f6", "#14171a", "#ffffff"), ("dark", "#0e1012", "#eceef0", "#17191c")):
        acc = pick_accent(m, bg, fg)
        css.append(f":root[data-theme={name}]{{{theme_vars(bg, fg, surf, acc)};color-scheme:{name}}}")
        names.append(name)
    return "".join(css), names

# ---------- small utils ----------
def e(x): return html.escape(str(x if x is not None else ""))
def js(x): return json.dumps(x).replace("</", "<\\/")
def sentence(k): return str(k).replace("_", " ").replace("-", " ").strip().capitalize()
def slug(s): return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-") or "color"

def img_src(item, base, embed):
    lp = item.get("local_path")
    if lp:
        p = os.path.join(base, lp)
        if os.path.exists(p):
            if embed:
                mt = mimetypes.guess_type(p)[0] or "image/webp"
                with open(p, "rb") as f: return f"data:{mt};base64," + base64.b64encode(f.read()).decode()
            return lp
    u = item.get("image_url") or ""
    return u if u.startswith("http") else ""

def safe_url(u):
    return u if isinstance(u, str) and u.startswith(("http://", "https://")) else ""

I = {
 "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
 "heart": '<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/>',
 "note": '<path d="M5 5h14v11H10l-5 4z"/>',
 "mirror": '<path d="M12 3v18M8 7l-5 5 5 5zM16 7l5 5-5 5z"/>',
 "theme": '<circle cx="12" cy="12" r="8"/><path d="M12 4a8 8 0 0 1 0 16z" fill="currentColor"/>',
 "close": '<path d="M6 6l12 12M18 6 6 18"/>',
 "prev": '<path d="m15 5-7 7 7 7"/>',
 "next": '<path d="m9 5 7 7-7 7"/>',
 "ext": '<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
 "copy": '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 0 1 2-2h8"/>',
 "download": '<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>',
 "figma": '<path d="M9 3h3v6H9a3 3 0 0 1 0-6zM12 3h3a3 3 0 0 1 0 6h-3zM9 9h3v6H9a3 3 0 0 1 0-6zM15 9a3 3 0 1 1 0 6 3 3 0 0 1 0-6zM9 15h3v3a3 3 0 1 1-3-3z"/>',
 "grid": '<rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/>',
 "mosaic": '<rect x="4" y="4" width="7" height="16" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/>',
}
def icon(n, cls=""): return f'<svg class="i {cls}" viewBox="0 0 24 24" aria-hidden="true">{I[n]}</svg>'

# ---------- page pieces ----------
def tile(it, base, embed):
    src = img_src(it, base, embed)
    title = it.get("title") or "Untitled"
    source = it.get("source") or "ref"
    typ = it.get("type") or ""
    q = " ".join(str(x) for x in (title, it.get("take"), it.get("caption"), SOURCES.get(source, source), typ) if x).lower()
    data = (f'data-id="{e(it.get("id") or title)}" data-title="{e(title)}" data-take="{e(it.get("take"))}" '
            f'data-cap="{e(it.get("caption"))}" data-url="{e(safe_url(it.get("source_url")))}" data-source="{e(source)}" '
            f'data-type="{e(TYPES.get(typ, typ))}" data-platform="{e(PLATFORMS.get(it.get("platform"), it.get("platform") or ""))}" '
            f'data-q="{e(q)}"')
    face = f'<img src="{e(src)}" alt="{e(title)}" loading="lazy" decoding="async">' if src else f'<span class="ph">{e(TYPES.get(typ, "Reference"))}</span>'
    take = f'<p class="note">{e(it.get("take"))}</p>' if it.get("take") else ""
    return (f'<li class="tile" {data}><button class="shot" type="button" aria-label="Open {e(title)}">{face}</button>'
            f'<button class="fav" type="button" aria-pressed="false" aria-label="Save: {e(title)}">{icon("heart")}</button>'
            f'<h3>{e(title)}</h3>{take}</li>')

def palette_html(pal):
    cols = []
    for n, c in enumerate(pal):
        hx = norm_hex(c.get("hex"))
        if not hx: continue
        t = on_color(hx)
        label = c.get("role") or c.get("name") or hx
        extra = ""
        if c.get("name") and c.get("role"): extra += f'<span class="nm">{e(c["name"])}</span>'
        src = c.get("source") or ""
        if c.get("approximate"):
            src = (src[:1].upper() + src[1:]) if src.lower().startswith("estimat") else ("Estimated. " + src).strip()
        if src: extra += f'<span class="sr">{e(src)}</span>'
        cols.append(f'<button type="button" class="col" style="--c:{hx};--t:{t};--i:{n}" data-hex="{hx}" data-var="{e(slug(label))}" '
                    f'aria-label="Copy {e(label)} {hx}"><span class="role">{e(label)}</span>'
                    f'<span class="more">{extra}</span><span class="hex">{hx}</span></button>')
    if not cols: return ""
    return ('<section class="blk" id="palette"><div class="sh"><h2>Palette</h2><p>Click a colour to copy its hex. '
            'Hover one to see where the value came from and whether it is an estimate.</p></div>'
            f'<div class="band">{"".join(cols)}</div>'
            f'<p class="after"><button type="button" class="ghost" id="cssvars">{icon("copy")}<span>Copy as CSS variables</span></button></p></section>')

def direction_html(b):
    ty, cues = b.get("typography", {}) or {}, b.get("cues", {}) or {}
    tabs = []
    def dl(d): return "<dl>" + "".join(f"<div><dt>{e(sentence(k))}</dt><dd>{e(v)}</dd></div>" for k, v in d.items() if v) + "</dl>"
    if ty: tabs.append(("type", "Type", dl(ty)))
    if cues: tabs.append(("feel", "Shape and feel", dl(cues)))
    if b.get("patterns"): tabs.append(("patterns", "Patterns seen", "<ul>" + "".join(f"<li>{e(p)}</li>" for p in b["patterns"]) + "</ul>"))
    av = (b.get("direction") or {}).get("avoid")
    if av: tabs.append(("avoid", "Avoid", "<ul class='no'>" + "".join(f"<li>{e(p)}</li>" for p in av) + "</ul>"))
    if b.get("assumptions"): tabs.append(("assumptions", "Assumptions", "<ul>" + "".join(f"<li>{e(p)}</li>" for p in b["assumptions"]) + "</ul>"))
    if not tabs: return ""
    bar = "".join(f'<button type="button" role="tab" id="t-{k}" aria-controls="p-{k}" aria-selected="{"true" if i == 0 else "false"}" tabindex="{0 if i == 0 else -1}">{e(l)}</button>' for i, (k, l, _) in enumerate(tabs))
    panels = "".join(f'<div class="panel" role="tabpanel" id="p-{k}" aria-labelledby="t-{k}"{"" if i == 0 else " hidden"}>{h}</div>' for i, (k, _, h) in enumerate(tabs))
    return ('<section class="blk" id="direction"><div class="sh"><h2>Direction</h2><p>The details behind the thesis, kept out of the way until you want them.</p></div>'
            f'<div class="tabs" role="tablist" aria-label="Direction details">{bar}</div>{panels}</section>')

def views_html():
    return ('<div class="views" role="group" aria-label="View">'
            f'<button type="button" data-view="board" aria-pressed="true">{icon("grid")}<span>Board</span></button>'
            f'<button type="button" data-view="collage" aria-pressed="false">{icon("mosaic")}<span>Collage</span></button></div>')

def wall_html(b, base, title, meta_bits, pal):
    """The collage wall: one framed poster with every reference edge to edge. Each cell carries two positions, a wide
    one for desktop and a tall one for phones, as CSS variables, so one image serves both. The image itself is copied
    from the matching tile by the script, so an embedded board does not carry each picture twice."""
    wide, W, H = collage.board_layout(b, base, "wide")
    tall, TW, TH = collage.board_layout(b, base, "tall")
    if not wide: return ""
    tpos = {r["id"]: r for r in tall}
    pct = lambda v, t: f"{v / t * 100:.3f}%"
    cells = []
    for r in wide:
        t = tpos.get(r["id"], r)
        style = (f'--x:{pct(r["x"], W)};--y:{pct(r["y"], H)};--w:{pct(r["w"], W)};--h:{pct(r["h"], H)};'
                 f'--tx:{pct(t["x"], TW)};--ty:{pct(t["y"], TH)};--tw:{pct(t["w"], TW)};--th:{pct(t["h"], TH)}')
        geo = f'data-g="{r["x"]},{r["y"]},{r["w"]},{r["h"]}"'
        cells.append(f'<button type="button" class="cell" style="{style}" {geo} data-n="R{r["n"]:02d}" data-for="{e(r["id"])}" aria-label="Open reference R{r["n"]:02d}">'
                     f'<img alt="" decoding="async"><span class="cn">R{r["n"]:02d}</span><span class="ct"></span></button>')
    dots = "".join(f'<i style="background:{hx}" title="{hx}"></i>' for hx in [norm_hex(c.get("hex")) for c in pal] if hx)
    sub = " · ".join(e(x) for x in meta_bits if x)
    slug = str(b.get("slug") or "")
    return (f'<section class="cview" id="wall" hidden><div class="ch"><div><h2>Collage</h2><p>Every reference on one canvas, each screen whole. '
            f'Larger tiles lead their cluster. Click a tile for its note and source.</p></div>'
            f'<div class="acts"><button type="button" class="ghost" id="dlpng">{icon("download")}<span>Download PNG</span></button>'
            f'<button type="button" class="ghost" id="tofigma">{icon("figma")}<span>Send to Figma</span></button></div></div>'
            f'<figure class="wall" style="--ar:{W}/{H};--tar:{TW}/{TH}" data-w="{W}" data-h="{H}" data-slug="{e(slug)}" data-title="{e(title)}" data-sub="{sub}">'
            f'<div class="canvas">{"".join(cells)}</div>'
            f'<figcaption><strong>{e(title)}</strong><span class="dots">{dots}</span><span class="sub">{sub}</span></figcaption></figure></section>')

def render(b, base, embed):
    d = b.get("direction", {}) or {}
    title = b.get("title", "Moodboard")
    sections = b.get("sections", []) or []
    pal = b.get("palette", []) or []
    theme_css, themes = build_themes(pal)
    total = sum(len(s.get("items", [])) for s in sections)
    sources = []
    for s in sections:
        for i in s.get("items", []):
            k = i.get("source") or "ref"
            if k not in sources: sources.append(k)
    rtl_hint = bool(re.search(r"\b(rtl|arabic)\b|[؀-ۿ]", " ".join([str(b.get("brief", ""))] + [str(a) for a in b.get("assumptions", [])]), re.I))
    key = "moodboard:" + str(b.get("slug") or title)
    meta_bits = [PLATFORMS.get(b.get("platform"), b.get("platform")), f"{total} references", b.get("created")]
    wall = wall_html(b, base, title, meta_bits, pal) if total else ""

    toc = []
    if any(norm_hex(c.get("hex")) for c in pal): toc.append(("palette", "Palette", None))
    if direction_html(b): toc.append(("direction", "Direction", None))
    toc += [(f"s{n}", s.get("name") or f"Section {n + 1}", len(s.get("items", []))) for n, s in enumerate(sections)]
    side = "".join(f'<a href="#{i}" data-s="{i}"><span>{e(l)}</span>' + (f'<span class="count" data-c="{i}">{c}</span>' if c is not None else "") + "</a>" for i, l, c in toc)

    meta = "".join(f"<span>{e(x)}</span>" for x in [PLATFORMS.get(b.get("platform"), b.get("platform")), b.get("created"), f"{total} references"] if x)
    kw = "<ul class='kw'>" + "".join(f"<li>{e(k)}</li>" for k in d.get("keywords", [])) + "</ul>" if d.get("keywords") else ""
    notice = ""
    if b.get("sparse_coverage"):
        notice = ('<p class="notice" role="note"><strong>Sparse coverage.</strong> The sources had few close matches for this brief, so some sections borrow from adjacent products. '
                  + ('<button type="button" class="linkish" data-tab="assumptions">See the assumptions</button>' if b.get("assumptions") else "") + "</p>")

    seg = ""
    if len(sources) > 1:
        seg = ('<div class="seg" role="group" aria-label="Filter by source"><button type="button" data-src="all" aria-pressed="true">All</button>'
               + "".join(f'<button type="button" data-src="{e(s)}" aria-pressed="false">{e(SOURCES.get(s, s))}</button>' for s in sources) + "</div>")
    mirror = f'<button type="button" class="tg" id="mirror" aria-pressed="false" title="Preview the layout mirrored for right-to-left">{icon("mirror")}<span class="lbl">Mirror</span></button>' if rtl_hint else ""

    secs = []
    for n, s in enumerate(sections):
        items = "".join(tile(i, base, embed) for i in s.get("items", []))
        why = f'<p>{e(s["why"])}</p>' if s.get("why") else "<span></span>"
        secs.append(f'<section class="sec" id="s{n}"><div class="sh"><h2>{e(s.get("name"))}<span class="count" data-c="s{n}">{len(s.get("items", []))}</span></h2>{why}</div><ul class="grid">{items}</ul></section>')

    head_js = ("(function(){var T=%s,t=null;try{t=(JSON.parse(localStorage.getItem(%s))||{}).theme}catch(e){}"
               "if(T.indexOf(t)<0){t=T[0];if(T.indexOf('board')<0&&matchMedia('(prefers-color-scheme:dark)').matches)t='dark'}"
               "document.documentElement.setAttribute('data-theme',t)})()") % (js(themes), js(key))
    script = SCRIPT.replace("__KEYJS__", js(key)).replace("__THEMESJS__", js(themes)).replace("__TOTAL__", str(total))
    rep = {
        "__TITLE__": e(title), "__THEMECSS__": theme_css, "__CSS__": CSS, "__HEADJS__": head_js,
        "__VIEWS__": views_html() if wall else "", "__SEG__": seg, "__MIRROR__": mirror, "__SIDE__": side, "__SIDETITLE__": e(title),
        "__META__": meta, "__H1__": e(title),
        "__BRIEF__": f'<p class="brief">{e(b["brief"])}</p>' if b.get("brief") else "",
        "__THESIS__": f'<p class="thesis">{e(d["thesis"])}</p>' if d.get("thesis") else "",
        "__KW__": kw, "__NOTICE__": notice, "__WALL__": wall, "__PALETTE__": palette_html(pal),
        "__DIRECTION__": direction_html(b), "__SECTIONS__": "".join(secs),
        "__ICON_SEARCH__": icon("search"), "__ICON_HEART__": icon("heart"), "__ICON_NOTE__": icon("note"),
        "__ICON_THEME__": icon("theme"), "__ICON_CLOSE__": icon("close"), "__ICON_PREV__": icon("prev", "flip"),
        "__ICON_NEXT__": icon("next", "flip"), "__ICON_EXT__": icon("ext"), "__ICON_COPY__": icon("copy"),
    }
    # one pass over PAGE so user text containing a placeholder-like string is never re-substituted
    pat = re.compile("|".join(re.escape(k) for k in rep))
    page = pat.sub(lambda m: rep[m.group(0)], PAGE.replace("__SCRIPT__", "\0SCRIPT\0"))
    return page.replace("\0SCRIPT\0", script)

CSS = r"""
:root{--ui:system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;--serif:"Iowan Old Style","Palatino Linotype",Palatino,"Book Antiqua",Georgia,serif;
--mut:color-mix(in srgb,var(--fg) 68%,var(--bg));--line:color-mix(in srgb,var(--fg) 14%,transparent);--wash:color-mix(in srgb,var(--fg) 6%,var(--bg))}
*{box-sizing:border-box}
html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 var(--ui)}
[hidden]{display:none!important}
button{font:inherit;color:inherit;cursor:pointer}
a{color:inherit}
:focus-visible{outline:2px solid var(--acc);outline-offset:3px;border-radius:8px}
.i{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;flex:none}
[dir=rtl] .flip{transform:scaleX(-1)}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}

.tb{position:sticky;top:0;z-index:30;background:color-mix(in srgb,var(--bg) 93%,transparent);-webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px);border-block-end:1px solid var(--line)}
.tb-in{max-width:1240px;margin:0 auto;padding:10px 24px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.search{position:relative;flex:1 1 200px;max-width:320px}
.search .i{position:absolute;inset-inline-start:12px;top:50%;translate:0 -50%;opacity:.6;pointer-events:none;width:16px;height:16px}
.search input{width:100%;height:38px;padding-inline:38px 12px;border-radius:10px;border:1px solid var(--line);background:var(--wash);color:inherit;font:inherit;font-size:15px}
.search input::placeholder{color:var(--mut)}
.search kbd{position:absolute;inset-inline-end:10px;top:50%;translate:0 -50%;font:12px var(--ui);color:var(--mut);border:1px solid var(--line);border-radius:6px;padding:1px 7px;pointer-events:none}
.search input:focus+kbd,.search input:not(:placeholder-shown)+kbd{display:none}
@media(hover:none){.search kbd{display:none}}
.seg{display:flex;padding:3px;border-radius:11px;background:var(--wash);gap:2px}
.seg button{border:0;background:none;padding:5px 12px;border-radius:8px;font-size:14px;color:var(--mut)}
.seg button[aria-pressed=true]{background:var(--bg);color:var(--fg);box-shadow:0 0 0 1px var(--line)}
.spacer{flex:1}
.tg{display:inline-flex;gap:7px;align-items:center;height:38px;padding-inline:12px;border-radius:10px;border:1px solid var(--line);background:none;font-size:14px}
.tg[aria-pressed=true]{background:var(--acc);color:var(--on-acc);border-color:transparent}
.tg .n{font-variant-numeric:tabular-nums}
.mtoc{display:none}

.shell{max-width:1240px;margin:0 auto;padding:0 24px;display:grid;grid-template-columns:200px minmax(0,1fr);column-gap:56px}
.side{position:sticky;top:60px;align-self:start;padding-block:40px 24px;max-height:calc(100vh - 60px);overflow:auto}
.side strong{display:block;font-size:15px;line-height:1.3;margin:0 0 18px}
.side a{display:flex;justify-content:space-between;gap:10px;padding:7px 10px;margin-inline:-10px;border-radius:8px;color:var(--mut);text-decoration:none;font-size:14px;line-height:1.35}
.side a:hover{color:var(--fg)}
.side a[aria-current=true]{color:var(--fg);background:var(--wash)}
.count{font-variant-numeric:tabular-nums;color:var(--mut)}
main{min-width:0;padding-block-end:80px}

.hero{padding-block:56px 24px}
.meta{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 22px}
.meta span{font-size:13px;color:var(--mut);padding:3px 11px;border-radius:999px;border:1px solid var(--line)}
h1{font:700 clamp(2.25rem,5vw,3.9rem)/1.04 var(--ui);letter-spacing:-.035em;margin:0 0 22px;max-width:17ch;text-wrap:balance}
.thesis{font:400 clamp(1.2rem,2.1vw,1.6rem)/1.5 var(--serif);max-width:56ch;margin:0 0 20px;text-wrap:pretty}
.brief{color:var(--mut);max-width:64ch;margin:0 0 24px}
.kw{display:flex;flex-wrap:wrap;gap:8px;list-style:none;padding:0;margin:0 0 8px}
.kw li{padding:5px 13px;border-radius:999px;background:var(--wash);font-size:14px}
.notice{margin:24px 0 0;max-width:64ch;padding:12px 16px;border-inline-start:3px solid var(--acc);background:var(--wash);border-radius:10px;font-size:14.5px}
.linkish{border:0;background:none;padding:0;text-decoration:underline;text-underline-offset:3px}

.blk,.sec{scroll-margin-top:72px}
.blk{padding-block:56px 8px}
.sec{padding-block:56px 0}
.sh{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.5fr);gap:8px 40px;align-items:end;margin-block-end:26px}
.sh h2{font:650 1.7rem/1.2 var(--ui);letter-spacing:-.02em;margin:0}
.sh h2 .count{font-size:.9rem;font-weight:400;margin-inline-start:12px}
.sh p{margin:0;color:var(--mut);max-width:60ch;font-size:15px}

.band{display:flex;height:clamp(190px,24vw,280px);border-radius:24px;overflow:hidden;box-shadow:0 0 0 1px var(--line)}
.col{flex:1 1 0;min-width:0;border:0;border-radius:0;background:var(--c);color:var(--t);display:flex;flex-direction:column;justify-content:space-between;align-items:flex-start;text-align:start;padding:16px 12px;gap:8px;
 transition:flex-grow .5s cubic-bezier(.2,.8,.2,1);animation:rise .7s cubic-bezier(.2,.8,.2,1) both;animation-delay:calc(var(--i) * 60ms)}
.col:hover,.col:focus-visible,.col.open{flex-grow:3.4}
.col:focus-visible{outline-offset:-5px;outline-color:var(--t)}
.col .role{font-weight:600;font-size:14px;white-space:nowrap;writing-mode:vertical-rl;transform:rotate(180deg);align-self:flex-start;max-height:100%;overflow:hidden;text-overflow:ellipsis}
.col:hover .role,.col:focus-visible .role,.col.open .role{writing-mode:horizontal-tb;transform:none;align-self:stretch}
.col .more{display:flex;flex-direction:column;gap:4px;font-size:13px;line-height:1.4;max-height:0;opacity:0;overflow:hidden;transition:opacity .3s .1s;width:100%}
.col:hover .more,.col:focus-visible .more,.col.open .more{opacity:.9;max-height:120px}
.col .nm{font-weight:600}
.col .hex{font-variant-numeric:tabular-nums;font-size:13px;letter-spacing:-.01em;white-space:nowrap}
.after{margin:14px 0 0}
.ghost{display:inline-flex;gap:8px;align-items:center;height:36px;padding-inline:14px;border-radius:10px;border:1px solid var(--line);background:none;font-size:14px}
.ghost:hover{background:var(--wash)}
@keyframes rise{from{transform:translateY(16px);opacity:0}}

.views{display:flex;padding:3px;border-radius:11px;background:var(--wash);gap:2px}
.views button{display:inline-flex;gap:6px;align-items:center;border:0;background:none;padding:5px 12px;border-radius:8px;font-size:14px;color:var(--mut)}
.views button[aria-pressed=true]{background:var(--bg);color:var(--fg);box-shadow:0 0 0 1px var(--line)}
.views .i{width:16px;height:16px}
[data-view=collage] .shell{grid-template-columns:minmax(0,1fr)}
[data-view=collage] .side,[data-view=collage] .mtoc,[data-view=collage] #onlysaved,[data-view=collage] #notes{display:none}
[data-view=collage] main>:not(#wall):not(.empty){display:none}
[data-view=collage] #wall{display:block}
.cview{padding-block:40px 64px}
.ch{display:flex;justify-content:space-between;align-items:end;gap:16px 32px;flex-wrap:wrap;margin-block-end:22px}
.ch h2{font:650 1.7rem/1.2 var(--ui);letter-spacing:-.02em;margin:0 0 6px}
.ch p{margin:0;color:var(--mut);max-width:60ch;font-size:15px}
.acts{display:flex;gap:8px;flex-wrap:wrap}
.wall{margin:0;background:#0b0b0c;color:#f2f2f3;border-radius:20px;padding:clamp(6px,.9vw,12px);box-shadow:0 30px 60px -40px rgba(0,0,0,.6)}
.canvas{position:relative;aspect-ratio:var(--ar);overflow:hidden;border-radius:10px}
.cell{position:absolute;left:var(--x);top:var(--y);width:var(--w);height:var(--h);padding:0;border:0;background:#1c1c1f;overflow:hidden;border-radius:4px;
 transition:opacity .25s,filter .25s}
[dir=rtl] .cell{left:auto;right:var(--x)}
[dir=rtl] .cell img{object-position:top right}
.cell img{display:block;width:100%;height:100%;object-fit:cover;object-position:top left;transition:transform .5s cubic-bezier(.2,.8,.2,1)}
.cell:hover img,.cell:focus-visible img{transform:scale(1.035)}
.cell:focus-visible{outline:2px solid #fff;outline-offset:-2px}
.cell .cn,.cell .ct{position:absolute;inset-inline-start:8px;font-size:11px;line-height:1.3;padding:3px 7px;border-radius:6px;background:rgba(11,11,12,.78);color:#f2f2f3;
 opacity:0;transition:opacity .2s;pointer-events:none;text-align:start}
.cell .cn{inset-block-start:8px;font-variant-numeric:tabular-nums;font-weight:600}
.cell .ct{inset-block-end:8px;inset-inline-end:8px;width:max-content;max-width:calc(100% - 16px)}
.cell .ct:empty{display:none}
.cell:hover .cn,.cell:hover .ct,.cell:focus-visible .cn,.cell:focus-visible .ct{opacity:1}
@media(hover:none){.cell .cn{opacity:1}}
.cell.dim{opacity:.12;filter:grayscale(1)}
.cell.noimg .ct{opacity:1;inset:50% auto auto 50%;translate:-50% -50%;background:none;color:#9a9aa2;font-size:14px;text-align:center;max-width:80%}
[dir=rtl] .cell.noimg .ct{translate:50% -50%}
.wall figcaption{display:flex;align-items:center;gap:16px;padding:clamp(12px,1.4vw,18px) clamp(6px,.8vw,10px) clamp(6px,.6vw,8px)}
.wall figcaption strong{font-size:clamp(15px,1.5vw,20px);font-weight:650;letter-spacing:-.01em;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.dots{display:flex;gap:5px;flex:1;justify-content:center}
.dots i{width:12px;height:12px;border-radius:50%;box-shadow:inset 0 0 0 1px rgba(255,255,255,.18)}
.wall .sub{font-size:13px;color:#9a9aa2;white-space:nowrap}

.tabs{display:flex;gap:4px;margin:0 0 26px;overflow:auto;padding-block-end:2px}
.tabs button{border:0;background:none;padding:8px 15px;border-radius:999px;color:var(--mut);white-space:nowrap;font-size:15px}
.tabs button:hover{color:var(--fg)}
.tabs button[aria-selected=true]{background:var(--fg);color:var(--bg)}
.panel dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:26px 40px;margin:0}
.panel dt{font-size:14px;color:var(--mut);margin:0 0 4px}
.panel dd{margin:0;max-width:52ch}
.panel ul{list-style:none;margin:0;padding:0;max-width:72ch}
.panel li{padding:14px 0;border-block-end:1px solid var(--line)}
.panel li:first-child{padding-block-start:0}
.panel ul.no li::before{content:"\00d7";margin-inline-end:12px;color:var(--mut);font-weight:600}

.status{display:flex;gap:12px;align-items:center;flex-wrap:wrap;min-height:24px;margin:48px 0 0;color:var(--mut);font-size:14px}
.empty{padding:56px 0;max-width:46ch}
.empty p{margin:0 0 12px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(var(--w,210px),1fr));gap:30px 22px;align-items:start;list-style:none;padding:0;margin:0}
.sec.land .grid{--w:380px}
.tile{position:relative;min-width:0}
.shot{display:block;width:100%;padding:0;border:0;background:var(--wash);border-radius:22px;overflow:hidden;box-shadow:0 0 0 1px var(--line);transition:transform .3s cubic-bezier(.2,.8,.2,1),box-shadow .3s}
.shot img{display:block;width:100%;height:auto}
.shot:hover{transform:translateY(-4px);box-shadow:0 0 0 2px var(--acc),0 20px 32px -20px color-mix(in srgb,var(--fg) 55%,transparent)}
.shot .ph{display:grid;place-items:center;min-height:180px;color:var(--mut);font-size:14px}
.tile h3{font-size:15px;font-weight:600;line-height:1.35;margin:12px 6px 0}
.note{margin:4px 6px 0;font-size:14px;line-height:1.45;color:var(--mut)}
.notes-off .note{display:none}
.fav{position:absolute;inset-block-start:10px;inset-inline-end:10px;width:36px;height:36px;border-radius:50%;border:0;display:grid;place-items:center;
 background:color-mix(in srgb,var(--bg) 84%,transparent);-webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px);opacity:0;transition:opacity .2s,transform .2s}
.tile:hover .fav,.fav:focus-visible,.fav[aria-pressed=true]{opacity:1}
.fav:active{transform:scale(.9)}
@media(hover:none){.fav{opacity:1}}
.fav[aria-pressed=true] .i,.lbsave[aria-pressed=true] .i{fill:var(--acc);stroke:var(--acc)}

dialog{border:0;padding:0;width:min(1120px,94vw);max-width:none;max-height:92vh;border-radius:26px;background:var(--bg);color:var(--fg);overflow:hidden;box-shadow:0 40px 90px -30px rgba(0,0,0,.55)}
dialog::backdrop{background:rgba(8,9,10,.62);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px)}
dialog[open]{animation:pop .22s cubic-bezier(.2,.8,.2,1)}
@keyframes pop{from{opacity:0;transform:scale(.97) translateY(8px)}}
.lb{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(300px,400px);max-height:92vh}
.lb-img{background:var(--wash);display:grid;place-items:center;padding:28px;overflow:auto;max-height:92vh}
.lb-img img{display:block;max-width:100%;max-height:calc(92vh - 56px);width:auto;height:auto;border-radius:20px;box-shadow:0 0 0 1px var(--line)}
.lb-side{padding:28px;display:flex;flex-direction:column;gap:16px;overflow:auto;max-height:92vh}
.lb-top{display:flex;justify-content:space-between;align-items:center;gap:8px}
.lb-count{font-size:14px;color:var(--mut);font-variant-numeric:tabular-nums}
.iconbtn{width:40px;height:40px;border-radius:12px;border:1px solid var(--line);background:none;display:grid;place-items:center}
.iconbtn:hover{background:var(--wash)}
.lb-title{font:650 1.45rem/1.25 var(--ui);letter-spacing:-.015em;margin:4px 0 0}
.lb-tags{display:flex;flex-wrap:wrap;gap:6px;margin:0;padding:0;list-style:none}
.lb-tags li{font-size:13px;color:var(--mut);padding:2px 10px;border-radius:999px;border:1px solid var(--line)}
.lb-take{font:400 1.12rem/1.5 var(--serif);margin:0}
.lb-cap{margin:0;color:var(--mut);font-size:15px}
.lb-act{display:flex;gap:8px;flex-wrap:wrap;margin-block-start:auto;padding-block-start:8px}
.btn{display:inline-flex;gap:8px;align-items:center;height:42px;padding-inline:16px;border-radius:12px;border:0;background:var(--acc);color:var(--on-acc);text-decoration:none;font-size:15px;font-weight:600}
.btn:hover{filter:brightness(1.07)}
.lbsave{display:inline-flex;gap:8px;align-items:center;height:42px;padding-inline:14px;border-radius:12px;border:1px solid var(--line);background:none;font-size:15px}
.lb-nav{display:flex;gap:8px}
.kbd{font-size:13px;color:var(--mut);margin:0}

.toast{position:fixed;inset-inline:0;bottom:24px;margin-inline:auto;width:max-content;max-width:90vw;z-index:60;padding:10px 18px;border-radius:12px;background:var(--fg);color:var(--bg);font-size:14px;opacity:0;translate:0 12px;pointer-events:none;transition:opacity .2s,translate .2s}
.toast.on{opacity:1;translate:0 0}
footer{padding-block:48px 56px;color:var(--mut);font-size:13px;max-width:70ch}

@media(max-width:1000px){
 .shell{display:block}.side{display:none}
 .mtoc{display:flex;gap:6px;overflow:auto;padding:0 24px 10px;max-width:1240px;margin:0 auto}
 .mtoc a{flex:none;display:inline-flex;gap:8px;padding:6px 13px;border-radius:999px;font-size:14px;text-decoration:none;color:var(--mut);background:var(--wash)}
 .blk,.sec{scroll-margin-top:120px}
 .mtoc a[aria-current=true]{background:var(--fg);color:var(--bg)}
 .hero{padding-block-start:36px}
}
@media(max-width:800px){
 .sh{grid-template-columns:1fr}
 .lb{grid-template-columns:1fr;overflow:auto}.lb-img{max-height:none;padding:18px}.lb-img img{max-height:70vh}.lb-side{max-height:none;padding:20px}
 dialog{max-height:96vh;overflow:auto;width:96vw}
}
@media(max-width:700px){
 .tb-in,.shell,.mtoc{padding-inline:16px}
 .tb-in{gap:8px;padding-block:8px}
 .search{flex:1 1 120px;min-width:120px}.search kbd{display:none}
 .spacer{display:none}
 .seg{order:5;flex:1 1 100%}.seg button{flex:1}
 .tg .lbl{display:none}.tg{padding-inline:11px;height:40px}.tg .n{min-width:.6em}
 .band{flex-direction:column;height:auto}
 .col .role{writing-mode:horizontal-tb;transform:none;align-self:auto}
 .col{flex-direction:row;align-items:center;min-height:58px;flex:none;padding:12px 16px}
 .col .more{display:none}
 .col:hover,.col:focus-visible,.col.open{flex-grow:0}
 .col .role{flex:1}
 .grid{--w:150px;gap:24px 14px}
 .sec.land .grid{--w:100%}
 .canvas{aspect-ratio:var(--tar)}
 .cell{left:var(--tx);top:var(--ty);width:var(--tw);height:var(--th)}
 [dir=rtl] .cell{left:auto;right:var(--tx)}
 .dots{display:none}
 .wall figcaption{justify-content:space-between}
 .views button span{display:none}.views button{padding:5px 9px}
}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}*,*::before,*::after{animation:none!important;transition:none!important}}
"""

PAGE = """<!doctype html>
<html lang="en" dir="ltr" data-theme="light">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<script>__HEADJS__</script>
<style>__THEMECSS__
__CSS__</style></head>
<body>
<header class="tb" id="top"><div class="tb-in">
__VIEWS__
<label class="search"><span class="sr-only">Search references</span>__ICON_SEARCH__<input id="q" type="search" placeholder="Search references" autocomplete="off"><kbd>/</kbd></label>
__SEG__
<span class="spacer"></span>
<button type="button" class="tg" id="onlysaved" aria-pressed="false" title="Show only saved references">__ICON_HEART__<span class="lbl">Saved</span><span class="n" id="savedN">0</span></button>
<button type="button" class="tg" id="notes" aria-pressed="false" title="Show the &quot;what to borrow&quot; note under each reference">__ICON_NOTE__<span class="lbl">Notes</span></button>
__MIRROR__
<button type="button" class="tg" id="theme" title="Switch colour theme">__ICON_THEME__<span class="lbl" id="themeLbl">Theme</span></button>
</div>
<nav class="mtoc" aria-label="Sections">__SIDE__</nav></header>
<div class="shell">
<aside class="side"><strong>__SIDETITLE__</strong><nav aria-label="Sections">__SIDE__</nav></aside>
<main>
__WALL__
<section class="hero"><div class="meta">__META__</div><h1>__H1__</h1>__THESIS____BRIEF____KW____NOTICE__</section>
__PALETTE__
__DIRECTION__
<p class="status" id="status" aria-live="polite"></p>
<div class="empty" id="empty" hidden><p id="emptyMsg"></p><button type="button" class="ghost" id="clear">Clear filters</button></div>
<div id="secs" class="notes-off">__SECTIONS__</div>
<footer>Private working board. References are third-party work shown for personal design research with source links; do not publish or redistribute. Generated by Magpie.</footer>
</main></div>

<dialog id="lb" aria-label="Reference detail"><div class="lb">
<div class="lb-img"><img alt=""></div>
<div class="lb-side">
<div class="lb-top"><span class="lb-count"></span><button type="button" class="iconbtn" id="lbclose" aria-label="Close">__ICON_CLOSE__</button></div>
<h2 class="lb-title"></h2><ul class="lb-tags"></ul>
<p class="lb-take"></p><p class="lb-cap"></p>
<div class="lb-act"><a class="btn" id="lbsrc" target="_blank" rel="noopener noreferrer">__ICON_EXT__<span>Open source</span></a>
<button type="button" class="lbsave" id="lbsave" aria-pressed="false">__ICON_HEART__<span>Save</span></button></div>
<div class="lb-nav"><button type="button" class="iconbtn" id="lbprev" aria-label="Previous reference">__ICON_PREV__</button><button type="button" class="iconbtn" id="lbnext" aria-label="Next reference">__ICON_NEXT__</button></div>
<p class="kbd">Arrow keys move between references. F saves. Esc closes.</p>
</div></div></dialog>
<div class="toast" id="toast" role="status"></div>
<script>__SCRIPT__</script>
</body></html>
"""

SCRIPT = r"""
(function(){
var D=document,R=D.documentElement,KEY=__KEYJS__,THEMES=__THEMESJS__,TOTAL=__TOTAL__;
function $(s,r){return (r||D).querySelector(s)}
function $$(s,r){return Array.prototype.slice.call((r||D).querySelectorAll(s))}
var st={saved:[],notes:false,rtl:false,theme:null};
try{var raw=localStorage.getItem(KEY);if(raw){var o=JSON.parse(raw);for(var k in o)st[k]=o[k]}}catch(e){}
function persist(){try{localStorage.setItem(KEY,JSON.stringify(st))}catch(e){}}
var tiles=$$('.tile'),saved={},f={q:'',src:'all',only:false};
(st.saved||[]).forEach(function(i){saved[i]=1});

var tt;function toast(m){var t=$('#toast');t.textContent=m;t.classList.add('on');clearTimeout(tt);tt=setTimeout(function(){t.classList.remove('on')},1800)}
function copy(txt,msg){
  function done(){toast(msg)}
  function fallback(){var a=D.createElement('textarea');a.value=txt;a.style.position='fixed';a.style.opacity='0';D.body.appendChild(a);a.select();try{D.execCommand('copy');done()}catch(e){toast('Copy is blocked in this browser')}D.body.removeChild(a)}
  if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(txt).then(done,fallback)}else fallback();
}
function savedCount(){return tiles.filter(function(t){return saved[t.dataset.id]}).length}

/* theme */
var LABEL={board:'Board colors',light:'Light',dark:'Dark'};
function setTheme(n){R.setAttribute('data-theme',n);$('#themeLbl').textContent=LABEL[n]||n;st.theme=n;persist()}
setTheme(R.getAttribute('data-theme'));
$('#theme').addEventListener('click',function(){var i=THEMES.indexOf(R.getAttribute('data-theme'));setTheme(THEMES[(i+1)%THEMES.length])});

/* notes + mirror */
function setNotes(on){st.notes=on;$('#secs').classList.toggle('notes-off',!on);$('#notes').setAttribute('aria-pressed',on);persist()}
setNotes(!!st.notes);
$('#notes').addEventListener('click',function(){setNotes(!st.notes)});
var mb=$('#mirror');
function setRtl(on){st.rtl=on;R.setAttribute('dir',on?'rtl':'ltr');if(mb)mb.setAttribute('aria-pressed',on);persist()}
if(mb){setRtl(!!st.rtl);mb.addEventListener('click',function(){setRtl(!st.rtl)})}

/* filtering */
function apply(){
  var q=f.q.toLowerCase().trim(),shown=0;
  tiles.forEach(function(t){
    var ok=(!q||t.dataset.q.indexOf(q)>-1)&&(f.src==='all'||t.dataset.source===f.src)&&(!f.only||saved[t.dataset.id]);
    t.hidden=!ok;if(ok)shown++});
  $$('.sec').forEach(function(s){
    var n=$$('.tile',s).filter(function(t){return !t.hidden}).length;s.hidden=!n;
    $$('[data-c="'+s.id+'"]').forEach(function(c){c.textContent=n})});
  var filtered=q||f.src!=='all'||f.only;
  var el=$('#status');el.textContent='';
  var span=D.createElement('span');span.textContent=filtered?(shown+' of '+TOTAL+' references'):(TOTAL+' references');el.appendChild(span);
  if(f.only&&shown){var b=D.createElement('button');b.type='button';b.className='ghost';b.textContent='Copy saved as a list';b.addEventListener('click',exportSaved);el.appendChild(b)}
  $('#empty').hidden=shown>0;
  if(typeof dimWall==='function')dimWall();
  if(!shown){$('#emptyMsg').textContent=(f.only&&!savedCount()&&!q&&f.src==='all')?'Nothing saved yet. Use the heart on any reference to keep it here.':'No references match these filters.'}
}
function exportSaved(){
  var lines=tiles.filter(function(t){return saved[t.dataset.id]}).map(function(t){var u=t.dataset.url;return '- '+(u?'['+t.dataset.title+']('+u+')':t.dataset.title)});
  copy(lines.join('\n'),'Copied '+lines.length+' saved references')}
$('#q').addEventListener('input',function(e){f.q=e.target.value;apply()});
$$('[data-src]').forEach(function(b){b.addEventListener('click',function(){f.src=b.dataset.src;$$('[data-src]').forEach(function(x){x.setAttribute('aria-pressed',x===b)});apply()})});
$('#onlysaved').addEventListener('click',function(){f.only=!f.only;this.setAttribute('aria-pressed',f.only);apply()});
$('#clear').addEventListener('click',function(){f={q:'',src:'all',only:false};$('#q').value='';$$('[data-src]').forEach(function(x){x.setAttribute('aria-pressed',x.dataset.src==='all')});$('#onlysaved').setAttribute('aria-pressed',false);apply()});
D.addEventListener('keydown',function(e){
  if(e.key==='/'&&!/input|textarea/i.test((D.activeElement||{}).tagName||'')&&!$('#lb').open){e.preventDefault();$('#q').focus()}
  if(e.key==='Escape'&&D.activeElement===$('#q')&&$('#q').value){$('#q').value='';f.q='';apply()}});

/* saving */
function sync(){
  tiles.forEach(function(t){var b=$('.fav',t),on=!!saved[t.dataset.id];b.setAttribute('aria-pressed',on);b.setAttribute('aria-label',(on?'Remove from saved: ':'Save: ')+t.dataset.title)});
  $('#savedN').textContent=savedCount();syncLb()}
function toggleSave(t){var id=t.dataset.id;if(saved[id])delete saved[id];else saved[id]=1;st.saved=Object.keys(saved);persist();sync();apply()}

/* lightbox */
var lb=$('#lb'),vis=[],cur=-1;
function openLb(t){vis=tiles.filter(function(x){return !x.hidden});cur=vis.indexOf(t);fillLb();if(!lb.open)lb.showModal()}
function fillLb(){
  var t=vis[cur];if(!t)return;var img=$('img',t),li=$('.lb-img img',lb);
  if(img){li.src=img.currentSrc||img.src;li.alt=img.alt;li.hidden=false}else{li.removeAttribute('src');li.hidden=true}
  $('.lb-count',lb).textContent=(cur+1)+' of '+vis.length;
  $('.lb-title',lb).textContent=t.dataset.title;
  var tags=$('.lb-tags',lb);tags.textContent='';
  var SRC={mobbin:'Mobbin',refero:'Refero',lazyweb:'Lazyweb',awwwards:'Awwwards',pinterest:'Pinterest',user:'Your find'};
  [SRC[t.dataset.source]||t.dataset.source,t.dataset.type,t.dataset.platform].forEach(function(x){if(x){var li2=D.createElement('li');li2.textContent=x;tags.appendChild(li2)}});
  var tk=$('.lb-take',lb),cp=$('.lb-cap',lb);tk.textContent=t.dataset.take;tk.hidden=!t.dataset.take;cp.textContent=t.dataset.cap;cp.hidden=!t.dataset.cap;
  var a=$('#lbsrc',lb);if(t.dataset.url){a.href=t.dataset.url;a.hidden=false}else{a.removeAttribute('href');a.hidden=true}
  $('.lb-img',lb).scrollTop=0;$('.lb-side',lb).scrollTop=0;syncLb()}
function syncLb(){var t=vis[cur];if(!t||!lb.open)return;var on=!!saved[t.dataset.id],b=$('#lbsave');b.setAttribute('aria-pressed',on);b.lastElementChild.textContent=on?'Saved':'Save'}
function go(d){if(!vis.length)return;cur=(cur+d+vis.length)%vis.length;fillLb()}
$('#lbprev').addEventListener('click',function(){go(-1)});
$('#lbnext').addEventListener('click',function(){go(1)});
$('#lbclose').addEventListener('click',function(){lb.close()});
$('#lbsave').addEventListener('click',function(){var t=vis[cur];if(t)toggleSave(t)});
lb.addEventListener('click',function(e){if(e.target===lb)lb.close()});
lb.addEventListener('keydown',function(e){
  var rtl=R.getAttribute('dir')==='rtl';
  if(e.key==='ArrowRight'){e.preventDefault();go(rtl?-1:1)}
  else if(e.key==='ArrowLeft'){e.preventDefault();go(rtl?1:-1)}
  else if((e.key==='f'||e.key==='F')&&!e.metaKey&&!e.ctrlKey){var t=vis[cur];if(t)toggleSave(t)}});
$$('.grid').forEach(function(g){g.addEventListener('click',function(e){
  var li=e.target.closest('.tile');if(!li)return;
  if(e.target.closest('.fav'))toggleSave(li);else if(e.target.closest('.shot'))openLb(li)})});

/* palette */
$$('.col').forEach(function(c){c.addEventListener('click',function(){
  $$('.col.open').forEach(function(x){if(x!==c)x.classList.remove('open')});c.classList.toggle('open');
  copy(c.dataset.hex,'Copied '+c.dataset.hex)})});
var cv=$('#cssvars');if(cv)cv.addEventListener('click',function(){
  var seen={},out=[':root{'];$$('.col').forEach(function(c){var n=c.dataset['var'],k=n,i=2;while(seen[k]){k=n+'-'+i++}seen[k]=1;out.push('  --'+k+': '+c.dataset.hex+';')});out.push('}');
  copy(out.join('\n'),'Copied CSS variables')});

/* direction tabs */
var tabs=$$('[role=tab]');
function pick(tab,focus){tabs.forEach(function(t){var on=t===tab;t.setAttribute('aria-selected',on);t.tabIndex=on?0:-1;$('#'+t.getAttribute('aria-controls')).hidden=!on});if(focus)tab.focus()}
tabs.forEach(function(t,i){t.addEventListener('click',function(){pick(t)});t.addEventListener('keydown',function(e){
  var rtl=R.getAttribute('dir')==='rtl',n=-1;
  if(e.key==='ArrowRight')n=i+(rtl?-1:1);else if(e.key==='ArrowLeft')n=i+(rtl?1:-1);else if(e.key==='Home')n=0;else if(e.key==='End')n=tabs.length-1;
  if(n>-1){e.preventDefault();pick(tabs[(n+tabs.length)%tabs.length],true)}})});
$$('[data-tab]').forEach(function(b){b.addEventListener('click',function(){var t=$('#t-'+b.dataset.tab);if(t){pick(t);$('#direction').scrollIntoView()}})});

/* collage wall: borrow each picture and title from its tile, open the tile on click, dim what the filters hide */
var cells=$$('.cell'),byId={};tiles.forEach(function(t){byId[t.dataset.id]=t});
cells.forEach(function(c){var t=byId[c.dataset.for];if(!t){c.hidden=true;return}
  var im=$('img',t),ci=$('img',c);if(im)ci.src=im.getAttribute('src');else{ci.hidden=true;c.classList.add('noimg')}
  $('.ct',c).textContent=t.dataset.title;c.setAttribute('aria-label','Open '+t.dataset.title);
  c.addEventListener('click',function(){if(!t.hidden)openLb(t)})});
/* views */
var VB=$$('[data-view]');
function setView(v){if(!cells.length)v='board';st.view=v;R.setAttribute('data-view',v);var w=$('#wall');if(w)w.hidden=v!=='collage';
  VB.forEach(function(b){b.setAttribute('aria-pressed',b.dataset.view===v)});persist()}
VB.forEach(function(b){b.addEventListener('click',function(){setView(b.dataset.view);scrollTo(0,0)})});
setView(st.view==='collage'?'collage':'board');

/* collage PNG: drawn in the browser from the pictures already on the page */
var fig=$('.wall');
function slug(){return (fig&&fig.dataset.slug)||'board'}
function ask(text,msg){copy(text,msg)}
function drawPng(){
  var W=+fig.dataset.w,H=+fig.dataset.h,S=1.5,P=64,F=150,cv=D.createElement('canvas'),x=cv.getContext('2d');
  cv.width=Math.round(W*S+2*P);cv.height=Math.round(H*S+2*P+F);
  x.fillStyle='#0b0b0c';x.fillRect(0,0,cv.width,cv.height);
  var UI='system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif';
  function rr(a,b,w,h,r){x.beginPath();if(x.roundRect)x.roundRect(a,b,w,h,r);else x.rect(a,b,w,h)}
  cells.forEach(function(c){
    var g=c.dataset.g.split(',').map(Number),a=P+g[0]*S,b=P+g[1]*S,w=g[2]*S,h=g[3]*S,im=$('img',c);
    x.save();rr(a,b,w,h,8);x.clip();x.fillStyle='#1c1c1f';x.fillRect(a,b,w,h);
    if(im&&!im.hidden&&im.naturalWidth){var iw=im.naturalWidth,ih=im.naturalHeight,k=Math.max(w/iw,h/ih);x.drawImage(im,a,b,iw*k,ih*k)}
    else{x.fillStyle='#9a9aa2';x.font='500 20px '+UI;x.textAlign='center';x.fillText(($('.ct',c).textContent||'').slice(0,48),a+w/2,b+h/2)}
    x.restore();
    x.font='600 18px '+UI;x.textAlign='left';var t=c.dataset.n,tw=x.measureText(t).width;
    x.fillStyle='rgba(11,11,12,.8)';rr(a+12,b+12,tw+18,30,8);x.fill();x.fillStyle='#f2f2f3';x.fillText(t,a+21,b+33)});
  var y=P+H*S+F/2+14;x.textAlign='left';x.fillStyle='#f2f2f3';x.font='700 44px '+UI;x.fillText(fig.dataset.title,P+4,y);
  x.textAlign='right';x.fillStyle='#9a9aa2';x.font='400 22px '+UI;x.fillText(fig.dataset.sub.replace(/&middot;/g,'·'),cv.width-P-4,y-4);
  var dots=$$('.dots i',fig),dx=cv.width/2-dots.length*15;dots.forEach(function(d,i){x.beginPath();x.arc(dx+i*30+12,y-14,12,0,7);x.fillStyle=d.title;x.fill()});
  return cv}
var dl=$('#dlpng');if(dl)dl.addEventListener('click',function(){
  var cv;try{cv=drawPng();cv.toBlob(function(bl){if(!bl){fail();return}var a=D.createElement('a');a.href=URL.createObjectURL(bl);a.download=slug()+'-collage.png';
    D.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);a.parentNode.removeChild(a)},1000);toast('Downloaded '+a.download)},'image/png')}catch(e){fail()}
  function fail(){ask('Export the collage view of moodboard/'+slug()+' as a PNG','This browser blocked the download. Copied a request: paste it into Claude Code instead')}});
var tf=$('#tofigma');if(tf)tf.addEventListener('click',function(){
  ask('Send the collage view of moodboard/'+slug()+' to Figma','Copied. Paste it into Claude Code to build this collage in Figma')});

function dimWall(){cells.forEach(function(c){var t=byId[c.dataset.for];var off=!t||t.hidden;c.classList.toggle('dim',off);c.tabIndex=off?-1:0})}
dimWall();

/* landscape sections get wider columns */
$$('.sec').forEach(function(s){
  var imgs=$$('img',s);function check(){var done=imgs.filter(function(i){return i.complete&&i.naturalWidth});if(!done.length)return;
    var wide=done.filter(function(i){return i.naturalWidth>i.naturalHeight*1.1}).length;s.classList.toggle('land',wide>done.length/2)}
  imgs.forEach(function(i){if(i.complete)check();else i.addEventListener('load',check)});check()});

/* scroll spy */
var links=$$('[data-s]');
if('IntersectionObserver' in window){
  var io=new IntersectionObserver(function(es){es.forEach(function(en){if(en.isIntersecting){links.forEach(function(a){if(a.dataset.s===en.target.id)a.setAttribute('aria-current','true');else a.removeAttribute('aria-current')})}})},{rootMargin:'-15% 0px -75% 0px'});
  $$('#palette,#direction,.sec').forEach(function(s){io.observe(s)})}

sync();apply();
})();
"""

def main(a):
    if len(a) < 3: print(__doc__); return 2
    with open(a[1], encoding="utf-8") as f: board = json.load(f)
    page = render(board, os.path.dirname(os.path.abspath(a[1])), "--embed" in a)
    with open(a[2], "w", encoding="utf-8") as f: f.write(page)
    n = sum(len(s.get("items", [])) for s in board.get("sections", []))
    print(f"wrote {a[2]} ({n} tiles, {len(page)//1024} KB)")
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv))
