#!/usr/bin/env python3
"""Render a competitor analysis.json as one self-contained interactive HTML page.

Usage: render_analysis.py <analysis.json> [out.html]

Sections: opportunities, the journey side by side, the pattern matrix and the findings. Images are embedded.
Every finding needs evidence, and a pattern that was not seen is shown as "not seen", never as "missing". Stdlib only.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "moodboard", "scripts"))
from figma_board import image_size
from render_board import e, img_src, safe_url

SEEN = {"yes": "Yes", "partial": "Partly", "no": "No", "unknown": "Not seen"}
VERDICT = {"standard": "Expected", "edge": "Sets one apart", "gap": "Open gap", "check": "Worth checking"}
KIND = {"weak": ("Weak point", "−"), "strong": ("Strength", "+")}
EVIDENCE = {"screen": "Seen on screen", "review": "User reviews", "web": "Public page"}
LEVELS = {"high": 0, "medium": 1, "low": 2}
MAX_RATIO = 2.4  # taller screens show their top part, but always down to the lowest mark


def screen_id(s):
    return str(s.get("id") or f'{s["competitor"]}-{s["step"]}')


def local_image(s, base):
    """The screen's image file, or "" when there is none. Only files inside the analysis folder count."""
    root, path = os.path.realpath(base), os.path.realpath(os.path.join(base, str(s.get("local_path") or "")))
    return path if path.startswith(root + os.sep) and os.path.isfile(path) else ""


def screen_shape(s, base):
    """(height / width, is it a wide web screen)"""
    size = image_size(local_image(s, base) or os.devnull)
    if size and size[0]:
        ratio = size[1] / size[0]
        return ratio, s.get("platform") == "web" or (s.get("platform") is None and ratio < 1.2)
    wide = s.get("platform") == "web"
    return (0.625 if wide else 2.164), wide


def shown(s, base):
    """How much of a tall screen to show: (shown height / width, share of the image that shows)."""
    ratio = screen_shape(s, base)[0]
    low = max([float(m["y"]) for m in s.get("marks", [])] + [0]) / 100 * ratio + 0.15
    show = min(ratio, max(MAX_RATIO, low))
    return show, show / ratio


def check(a):
    """Problems that would break the page or make it misleading."""
    comps, steps, finds = a.get("competitors") or [], a.get("steps") or [], a.get("findings") or []
    bad = [f"{k} is missing" for k in ("title", "competitors", "steps") if not a.get(k)]
    ids, refs = {c.get("id") for c in comps}, {f.get("ref") for f in finds}
    if len(comps) < 2: bad.append("a comparison needs at least two competitors")
    if len(ids) != len(comps): bad.append("two competitors share an id")
    if len(refs) != len(finds): bad.append("two findings share a ref")
    marked = {(m.get("ref"), s.get("competitor")) for s in a.get("screens") or [] for m in s.get("marks") or []}
    for f in finds:
        r = f.get("ref")
        if not re.fullmatch(r"[A-Z][0-9]{1,2}", str(r)): bad.append(f"{r}: ref must look like W1 or S1")
        if not f.get("title"): bad.append(f"{r}: no title")
        if f.get("kind") not in KIND: bad.append(f"{r}: kind must be weak or strong")
        if f.get("severity") not in (None, *LEVELS): bad.append(f"{r}: severity must be high, medium or low")
        if f.get("competitor") not in ids: bad.append(f'{r}: unknown competitor {f.get("competitor")}')
        if not f.get("evidence"): bad.append(f"{r}: no evidence")
        if any(x.get("type") == "screen" for x in f.get("evidence") or []) and (r, f.get("competitor")) not in marked:
            bad.append(f"{r}: screen evidence needs a mark on one of that competitor's screens")
        for x in f.get("evidence") or []:
            if x.get("type") not in EVIDENCE or not x.get("label"): bad.append(f"{r}: evidence needs a label and a type of screen, review or web")
            elif x["type"] != "screen" and not safe_url(x.get("url")): bad.append(f'{r}: {x["type"]} evidence needs a link')
    owner, cells, shot_ids = {f.get("ref"): f.get("competitor") for f in finds}, set(), set()
    for s in a.get("screens") or []:
        cell = (s.get("competitor"), s.get("step"))
        if cell[0] not in ids or not isinstance(cell[1], int) or not 0 <= cell[1] < len(steps): bad.append(f"screen {cell}: unknown competitor or step")
        if cell in cells: bad.append(f"screen {cell}: only one screen per competitor and step")
        cells.add(cell)
        sid = str(s.get("id") or f"{cell[0]}-{cell[1]}")
        if sid in shot_ids: bad.append(f"two screens share the id {sid}")
        shot_ids.add(sid)
        for m in s.get("marks") or []:
            if m.get("ref") not in refs: bad.append(f'unknown finding {m.get("ref")} on a screen')
            elif owner[m["ref"]] != cell[0]: bad.append(f'{m["ref"]}: marked on a screen of another competitor')
            if not all(isinstance(m.get(k), (int, float)) and 0 <= m[k] <= 100 for k in "xy"): bad.append(f'{m.get("ref")}: x and y must be 0 to 100')
    for p in a.get("patterns") or []:
        seen, v = p.get("seen") or {}, p.get("verdict", "standard")
        if v not in VERDICT: bad.append(f'{p.get("name")}: unknown verdict {v}')
        if set(seen) - ids or set(seen.values()) - set(SEEN): bad.append(f'{p.get("name")}: unknown competitor or value in seen')
        if v == "gap" and any(seen.get(i, "unknown") == "unknown" for i in ids):
            bad.append(f'{p.get("name")}: an open gap needs every competitor checked; use the verdict "check" while any is not seen')
        if v == "gap" and "yes" in seen.values(): bad.append(f'{p.get("name")}: not an open gap when a competitor already does it; use "edge" or "standard"')
    bad += [f"unknown finding {r} in an opportunity" for o in a.get("opportunities") or [] for r in o.get("from") or [] if r not in refs]
    bad += [f'{o.get("title")}: an opportunity needs at least one finding in "from"' for o in a.get("opportunities") or [] if not o.get("from")]
    return bad


def render(a, base):
    comps, steps = a.get("competitors", []), a.get("steps", [])
    names = {c["id"]: c["name"] for c in comps}
    finds = {f["ref"]: f for f in a.get("findings", [])}
    listed = {(s["competitor"], s["step"]) for s in a.get("screens", [])}
    shots = {(s["competitor"], s["step"]): s for s in a.get("screens", []) if local_image(s, base)}

    def ref(r):
        k = finds[r]["kind"]
        return f'<a class="ref {k}" href="#{e(r)}"><span aria-hidden="true">{KIND[k][1]}</span>{e(r)}</a>'

    def shot(s):
        show, keep = shown(s, base)
        marks = "".join(
            f'<a class="mark {finds[m["ref"]]["kind"]}" href="#{e(m["ref"])}" style="left:{float(m["x"])}%;top:{float(m["y"]) / keep:.2f}%" '
            f'aria-label="{e(m["ref"])}: {e(finds[m["ref"]]["title"])}">{KIND[finds[m["ref"]]["kind"]][1]}</a>' for m in s.get("marks", []))
        src = f'<a href="{e(safe_url(s["source_url"]))}" class="src" target="_blank" rel="noopener noreferrer">Source</a>' if safe_url(s.get("source_url")) else ""
        return (f'<div class="shot{" wide" if screen_shape(s, base)[1] else ""}" style="--show:{show:.4f}"><img src="{e(img_src(s, base, True))}" alt="{e(names[s["competitor"]])}: {e(steps[s["step"]])}">{marks}</div>{src}')

    rows = ""
    for c in comps:
        cells = "".join(f'<td>{shot(shots[(c["id"], i)])}</td>' if (c["id"], i) in shots
                        else f'<td><div class="none">{"The image is not downloaded" if (c["id"], i) in listed else "No screen found for this step"}</div></td>' for i in range(len(steps)))
        rows += f'<tr><th scope="row"><b>{e(c["name"])}</b><span>{e(c.get("note"))}</span></th>{cells}</tr>'
    journey = (f'<div class="scroll" tabindex="0" role="region" aria-label="Journey, side by side"><table class="journey"><thead><tr><td></td>'
               + "".join(f'<th scope="col"><i>{i + 1}</i>{e(s)}</th>' for i, s in enumerate(steps)) + f"</tr></thead><tbody>{rows}</tbody></table></div>")

    prow = ""
    for p in a.get("patterns", []):
        v = p.get("verdict", "standard")
        prow += f'<tr class="{e(v)}"><th scope="row"><b>{e(p["name"])}</b><span>{e(p.get("note"))}</span></th>'
        for c in comps:
            k = p.get("seen", {}).get(c["id"], "unknown")
            prow += f'<td class="s-{e(k)}"><i aria-hidden="true"></i>{SEEN[k]}</td>'
        prow += f'<td class="v"><span>{VERDICT[v]}</span></td></tr>'
    matrix = ('<div class="scroll" tabindex="0" role="region" aria-label="Patterns"><table class="matrix"><thead><tr><th scope="col">Pattern</th>'
              + "".join(f'<th scope="col">{e(c["name"])}</th>' for c in comps) + f'<th scope="col">What it means</th></tr></thead><tbody>{prow}</tbody></table></div>')

    def finding(f):
        crop = ""
        for s in shots.values():
            m = next((m for m in s.get("marks", []) if m["ref"] == f["ref"]), None)
            if m:
                ratio, wide = screen_shape(s, base)
                crop = (f'<div class="crop" role="img" aria-label="Close-up from {e(names[s["competitor"]])}, {e(steps[s["step"]])}">'
                        f'<span><img src="{e(img_src(s, base, True))}" alt="" style="--x:{float(m["x"])};--y:{float(m["y"])};--r:{ratio:.4f};--z:{3.4 if wide else 1}"></span></div>')
                break
        ev = "".join('<li>' + e(EVIDENCE.get(x["type"], x["type"])) + ": "
                     + (f'<a href="{e(safe_url(x["url"]))}" target="_blank" rel="noopener noreferrer">{e(x["label"])}</a>' if safe_url(x.get("url")) else e(x["label"]))
                     + "</li>" for x in f["evidence"])
        level = f' · {e(f["severity"])} impact' if f.get("severity") else ""
        return (f'<li class="find {f["kind"]}" id="{e(f["ref"])}" data-c="{e(f["competitor"])}">{crop}<div><p class="tag"><b>{KIND[f["kind"]][1]} {e(f["ref"])}</b> '
                f'{e(names[f["competitor"]])}{level}</p><h3>{e(f["title"])}</h3><p>{e(f.get("why"))}</p><ul class="ev">{ev}</ul></div></li>')

    def group(kind):
        fs = sorted((f for f in finds.values() if f["kind"] == kind), key=lambda f: LEVELS.get(f.get("severity"), 3))
        return "".join(map(finding, fs))

    opps = "".join(f'<li><h3>{e(o["title"])}</h3><p>{e(o.get("how"))}</p><p class="refs">Because of {" ".join(map(ref, o.get("from", [])))}</p></li>'
                   for o in a.get("opportunities", []))
    filt = '<button type="button" data-f="" aria-pressed="true">All</button>' + "".join(
        f'<button type="button" data-f="{e(c["id"])}" aria-pressed="false">{e(c["name"])}</button>' for c in comps)
    sample = '<p class="sample">Sample data. These apps and findings are made up to show the layout.</p>' if a.get("sample") else ""
    folder = f'moodboard/{a.get("slug", "")}'
    body = f"""<header class="top"><strong>Magpie</strong><nav><a href="#journey">Journey</a><a href="#patterns">Patterns</a><a href="#findings">Findings</a></nav>
<div class="acts"><button type="button" data-copy="Send the competitor analysis in {e(folder)} to FigJam">Send to FigJam</button><button type="button" data-copy="Send the competitor analysis in {e(folder)} to Miro">Send to Miro</button></div></header>
<main>{sample}<section class="hero"><h1>{e(a["title"])}</h1><p class="lede">{e(a.get("summary"))}</p>
<p class="meta">{e(", ".join(names.values()))} · {len(shots)} screens · {len(finds)} findings · {e(a.get("created"))}</p></section>
<section><h2>Where you can win</h2><ol class="opps">{opps}</ol></section>
<section id="journey"><h2>The journey, side by side</h2><p class="sub">Select a mark to read the finding. <span class="key strong">+</span> works well, <span class="key weak">−</span> gets in the way.</p>{journey}</section>
<section id="patterns"><h2>Shared patterns and gaps</h2>{matrix}</section>
<section id="findings"><div class="fh"><h2>Findings</h2><div class="seg" role="group" aria-label="Filter by competitor">{filt}</div></div>
<h3 class="gh">Weak points</h3><ul class="finds">{group("weak")}</ul><h3 class="gh">Strengths to match</h3><ul class="finds">{group("strong")}</ul></section>
<footer>Private working file. Screens belong to their owners, so share the findings and source links rather than the images.</footer></main><div class="toast" role="status"></div>"""
    return (f'<!doctype html><html lang="{e(a.get("lang", "en"))}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{e(a["title"])}</title><style>{CSS}</style></head><body>{body}<script>{SCRIPT}</script></body></html>')


CSS = r"""
:root{color-scheme:light dark;--bg:light-dark(#f4f5f4,#101211);--fg:light-dark(#151816,#edf0ee);--card:light-dark(#fff,#191c1a);--mut:light-dark(#566059,#a2aca5);--line:light-dark(#dde1de,#2b302d);
--good:light-dark(#0b7a45,#47e697);--goodbg:light-dark(#dff7ea,#12301f);--bad:light-dark(#b3341c,#ff9a80);--badbg:light-dark(#fde8e2,#3a1b13);--on:light-dark(#fff,#101211)}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:76px}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
a{color:inherit}button{font:inherit;color:inherit;cursor:pointer}:focus-visible{outline:2px solid var(--good);outline-offset:3px}
.top{position:sticky;top:0;z-index:9;display:flex;align-items:center;gap:28px;padding:10px 32px;background:var(--bg);border-bottom:1px solid var(--line)}
.top nav{display:flex;gap:20px;flex:1;font-size:15px}.top nav a{color:var(--mut);text-decoration:none;padding:10px 0}.top nav a:hover{color:var(--fg)}
.acts{display:flex;gap:8px}.acts button{height:40px;padding:0 14px;border-radius:10px;border:1px solid var(--line);background:var(--card);font-size:14px;font-weight:550;white-space:nowrap}
main{max-width:1280px;margin:0 auto;padding:0 32px 72px}section{padding-top:72px}
.sample{margin:20px 0 0;color:var(--mut);font-size:14px}
.hero{padding-top:52px}h1{font-size:clamp(2.1rem,4.6vw,3.5rem);line-height:1.06;letter-spacing:-.035em;font-weight:680;margin:0 0 20px;max-width:20ch;text-wrap:balance}
.lede{font-size:clamp(1.1rem,1.7vw,1.35rem);line-height:1.5;max-width:62ch;margin:0 0 16px;text-wrap:pretty}.meta{color:var(--mut);font-size:14px;margin:0}
h2{font-size:1.7rem;line-height:1.2;letter-spacing:-.022em;margin:0 0 8px;font-weight:650}.sub{color:var(--mut);margin:0 0 22px}h2+.scroll,h2+.opps{margin-top:22px}
.opps{list-style:none;counter-reset:o;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,1fr);gap:0 40px}
.opps li{counter-increment:o;border-top:2px solid var(--fg);padding-top:16px}.opps li::before{content:counter(o);font-size:15px;font-weight:650;color:var(--mut)}
.opps h3{font-size:1.2rem;line-height:1.3;margin:6px 0 8px;letter-spacing:-.01em}.opps p{margin:0 0 12px}.refs{color:var(--mut);font-size:14px}
.ref{display:inline-flex;gap:4px;padding:2px 8px;border-radius:7px;font-weight:600;text-decoration:none;font-size:13px}
.weak.ref{background:var(--badbg);color:var(--bad)}.strong.ref{background:var(--goodbg);color:var(--good)}
.scroll{overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:20px}table{border-collapse:collapse;width:100%}
.journey th,.journey td{padding:18px 14px;vertical-align:top;text-align:start}.journey thead th{font-weight:600;font-size:15px;padding-bottom:0}
.journey thead i{font-style:normal;color:var(--mut);margin-inline-end:8px}.journey tbody th{width:180px;min-width:150px;padding-inline-start:26px}
.journey tbody tr+tr>*{border-top:1px solid var(--line)}th b{display:block;font-size:16px;font-weight:650}th span{display:block;font-weight:400;font-size:14px;color:var(--mut);line-height:1.45;margin-top:4px}
.shot{position:relative;width:200px}.shot img{display:block;width:100%;aspect-ratio:1/var(--show);object-fit:cover;object-position:top;border-radius:20px;box-shadow:0 0 0 1px var(--line)}
.shot.wide{width:380px}.shot.wide img{border-radius:10px}.src{display:inline-block;padding:10px 0;font-size:14px;color:var(--mut)}
.none{width:200px;aspect-ratio:390/844;border:1.5px dashed var(--line);border-radius:20px;display:grid;place-items:center;text-align:center;padding:24px;color:var(--mut);font-size:14px}
.mark{position:absolute;width:44px;height:44px;translate:-50% -50%;display:grid;place-items:center;text-decoration:none;font-size:0}
.mark::before{content:"−";width:26px;height:26px;border-radius:50%;display:grid;place-items:center;font:700 17px/1 system-ui;color:#fff;background:#b3341c;box-shadow:0 0 0 3px #fff,0 3px 10px rgba(0,0,0,.35);transition:scale .15s}
.mark.strong::before{content:"+";background:#0b7a45}.mark:hover::before{scale:1.18}
.key{display:inline-grid;place-items:center;width:20px;height:20px;border-radius:50%;color:#fff;font-weight:700;line-height:1}.key.strong{background:#0b7a45}.key.weak{background:#b3341c}
.matrix th,.matrix td{padding:16px 18px;text-align:start;vertical-align:middle;font-size:15px}.matrix thead th{font-size:14px;color:var(--mut);font-weight:550}
.matrix tbody tr>*{border-top:1px solid var(--line)}.matrix th:first-child{padding-inline-start:26px;min-width:270px}.matrix td{white-space:nowrap}
.matrix td i{display:inline-block;width:12px;height:12px;border-radius:50%;margin-inline-end:9px;vertical-align:-1px;border:2px solid var(--good)}.s-yes i{background:var(--good)}.s-partial i{background:linear-gradient(90deg,var(--good) 50%,transparent 50%)}.s-no i{border-color:var(--bad)}.s-unknown{color:var(--mut)}.matrix .s-unknown i{border:0;height:2px;border-radius:0;background:var(--mut);vertical-align:4px}
.v{font-weight:600}.gap .v span{background:var(--goodbg);color:var(--good);padding:5px 11px;border-radius:8px}
.fh{display:flex;justify-content:space-between;align-items:end;gap:16px;flex-wrap:wrap}.seg{display:flex;gap:4px;flex-wrap:wrap}
.seg button{border:0;background:none;padding:0 14px;height:40px;border-radius:10px;color:var(--mut);font-size:15px}.seg button[aria-pressed=true]{background:var(--fg);color:var(--bg)}
.gh{font-size:1.05rem;margin:26px 0 14px}.finds{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;align-items:start}
.find{display:grid;grid-template-columns:190px minmax(0,1fr);background:var(--card);border:1px solid var(--line);border-radius:20px;overflow:hidden;align-self:stretch}.find[hidden]{display:none}
.find:target{outline:3px solid var(--good);outline-offset:2px}.find.weak:target{outline-color:var(--bad)}
.find>div:last-child{padding:20px 22px}.crop span{position:absolute;inset:0;container-type:size}.crop{position:relative;overflow:hidden;min-height:230px;background:var(--line)}
.crop img{--w:calc(100cqw*var(--z));--h:calc(var(--w)*var(--r));position:absolute;width:var(--w);max-width:none;left:clamp(100cqw - var(--w),50cqw - var(--w)*var(--x)/100,0px);top:min(0px,max(100cqh - var(--h),50cqh - var(--h)*var(--y)/100))}
.tag{margin:0;font-size:14px;color:var(--mut)}.weak .tag b{color:var(--bad)}.strong .tag b{color:var(--good)}
.find h3{font-size:1.1rem;line-height:1.3;margin:6px 0 6px}.find p{margin:0}.find h3+p{font-size:15px}.ev{margin:12px 0 0;padding:0;list-style:none;font-size:14px;color:var(--mut)}
footer{margin-top:64px;color:var(--mut);font-size:14px;max-width:70ch}
.toast{position:fixed;inset:auto 0 24px;margin:auto;width:max-content;max-width:90vw;padding:11px 18px;border-radius:12px;background:var(--fg);color:var(--bg);font-size:14px;opacity:0;pointer-events:none;transition:opacity .2s}.toast.on{opacity:1}
@media(max-width:1000px){.finds{grid-template-columns:1fr}.opps{grid-template-columns:1fr;gap:28px}}
@media(max-width:700px){.top{padding:8px 16px;gap:12px;flex-wrap:wrap}.top strong{display:none}.top nav{flex:1 1 100%;justify-content:space-between;order:2}.acts{flex:1}.acts button{flex:1;height:44px}
main{padding:0 16px 56px}section{padding-top:52px}html{scroll-padding-top:120px}.hero{padding-top:32px}
.journey tbody th{position:sticky;left:0;background:var(--card);z-index:2;width:104px;min-width:104px;padding:18px 8px 18px 14px}.journey tbody th span{display:none}.shot,.none{width:168px}.shot.wide{width:280px}
.matrix th:first-child{min-width:200px;padding-inline-start:16px}.matrix th,.matrix td{padding:14px 12px}.find{grid-template-columns:1fr}.crop{min-height:200px}.seg button{height:44px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}*{transition:none!important}}
"""

SCRIPT = r"""
(function(){var D=document,t=D.querySelector('.toast'),h;
function say(s){t.textContent=s;t.classList.add('on');clearTimeout(h);h=setTimeout(function(){t.classList.remove('on')},3200)}
function filter(id){D.querySelectorAll('.seg button').forEach(function(x){x.setAttribute('aria-pressed',x.dataset.f===id)});
 D.querySelectorAll('.find').forEach(function(f){f.hidden=!!id&&f.dataset.c!==id})}
D.addEventListener('click',function(ev){var b=ev.target.closest('button'),a=ev.target.closest('a[href^="#"]');
 if(a){filter('');return}
 if(!b)return;
 if(b.dataset.f!==undefined)filter(b.dataset.f);
 if(b.dataset.copy)(navigator.clipboard?navigator.clipboard.writeText(b.dataset.copy):Promise.reject()).then(function(){say('Copied. Paste it into Claude Code.')},function(){say('Paste into Claude Code: '+b.dataset.copy)})})})()
"""


def main(argv):
    if len(argv) < 2:
        print(__doc__); return 2
    with open(argv[1], encoding="utf-8") as f: a = json.load(f)
    bad = check(a)
    if bad:
        print("error: " + "; ".join(bad), file=sys.stderr); return 1
    out = argv[2] if len(argv) > 2 else os.path.splitext(argv[1])[0] + ".html"
    base = os.path.dirname(os.path.abspath(argv[1]))
    absent = [screen_id(s) for s in a.get("screens", []) if not local_image(s, base)]
    if absent: print("WARN no downloaded image for: " + ", ".join(absent) + ". Run fetch_images.py, or put the file inside the analysis folder.", file=sys.stderr)
    page = render(a, base)
    with open(out, "w", encoding="utf-8") as f: f.write(page)
    print(f"wrote {out} ({len(page) // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
