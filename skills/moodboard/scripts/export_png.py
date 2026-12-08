#!/usr/bin/env python3
"""Export a board.json as one PNG image: a static poster of the whole board.

Usage: export_png.py <board.json> [out.png] [--scale 2] [--keep-html] [--view board|collage]

The poster has its own layout (the same system as the Figma board, not the interactive HTML page): a cover with
the thesis, keywords and contents, the palette, the type scale, cues, patterns and avoid, then one section per
cluster with numbered reference cards. It is rendered by a Chromium browser already on this machine (Chrome,
Edge, Chromium or Brave; set MAGPIE_BROWSER to a browser binary to choose one) in headless mode, driven over its
DevTools protocol, so the whole page is captured, not just one screen. Nothing is sent over the network.

With --view collage it exports the board's Collage view instead: every reference packed edge to edge, uncropped, on
one dark canvas (see collage.py), a footer with the title, palette and board details, and a numbered key so each
tile can be traced back to its source in board.html. The default output is then collage.png.

Default output: png next to board.json as board.png. Default scale 2 (sharp on retina screens); it is lowered
automatically for very tall boards, which browsers cannot capture above about 16,000 pixels. Stdlib only.
"""
import base64, html, json, os, shutil, socket, struct, subprocess, sys, tempfile, time, urllib.parse, urllib.request
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figma_board as fb  # shared board model: refs, chips, card widths, image boxes, direction data
import collage  # layout engine for the collage wall

MAX_PIXELS = 16000
PAD = 80


def e(x):
    return html.escape(str(x if x is not None else ""))


def host(u):
    try:
        p = urllib.parse.urlparse(u)
        return (p.hostname or "").removeprefix("www.")
    except ValueError:
        return ""


# ---------- poster HTML ----------
CSS = r"""
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:#E6E6E9}
body{width:__W__px;padding:__PAD__px;font:14px/1.5 Inter,"SF Pro Text",system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;color:#111113;
 -webkit-font-smoothing:antialiased;font-feature-settings:"cv11","ss01"}
.col{display:flex;flex-direction:column}.row{display:flex}.wrap{flex-wrap:wrap}
.sec{background:#F4F4F5;border-radius:28px;padding:56px;display:flex;flex-direction:column;gap:32px}
.sec+.sec{margin-top:48px}
.card{background:#fff;border:1px solid #E3E3E7;border-radius:20px;padding:32px;display:flex;flex-direction:column;gap:16px}
.label{font-size:11px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#86868F}
.chip{display:inline-flex;align-items:center;height:24px;padding:0 10px;border-radius:999px;font-size:12px;font-weight:500;white-space:nowrap}
.cover{display:grid;grid-template-columns:3fr 2fr;gap:64px;padding:56px;border-radius:24px}
h1{font-size:60px;line-height:1.05;letter-spacing:-.03em;font-weight:700}
.brief{font-size:18px;color:#55555D}
.thesis{background:#F5F5F7;border-radius:16px;padding:20px 24px;display:flex;flex-direction:column;gap:8px}
.thesis p{font-size:20px;line-height:1.45;font-weight:500}
.grp{display:flex;flex-direction:column;gap:10px}
.toc div{display:flex;gap:12px;font-size:14px}.toc b{color:#86868F;font-weight:600}.toc span{flex:1;font-weight:500}.toc i{font-style:normal;color:#86868F}
ul.b{list-style:none;display:flex;flex-direction:column;gap:10px}ul.b li{font-size:14px;color:#55555D;padding-left:18px;position:relative}
ul.b li::before{content:"\2022";position:absolute;left:2px}ul.x li::before{content:"\2715";font-size:11px;top:2px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:32px}.three{display:grid;grid-template-columns:1fr 1fr 1fr;gap:32px}
h3{font-size:20px;font-weight:600}
.sw{display:flex;flex-wrap:wrap;gap:20px 16px}.sw>div{width:150px;display:flex;flex-direction:column;gap:4px}
.sw .c{height:96px;border-radius:12px;box-shadow:inset 0 0 0 1px rgba(0,0,0,.08);margin-bottom:4px}
.sw b{font-size:13px}.sw span{font-size:12px;color:#55555D}.sw em{font-style:normal;font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:#86868F}
.kv{display:flex;flex-direction:column;gap:4px}
.scale{background:#F5F5F7;border-radius:16px;padding:20px 24px;display:flex;flex-direction:column;gap:10px}
.scale div{display:flex;align-items:baseline;gap:16px;white-space:nowrap;overflow:hidden}.scale i{font-style:normal;width:28px;flex:none;font-size:12px;color:#86868F}
.note{font-size:12px;color:#86868F}
.head{display:flex;flex-direction:column;gap:12px}
h2{font-size:44px;line-height:1.1;letter-spacing:-.02em;font-weight:700}
.why{font-size:17px;color:#55555D;max-width:880px}
.grid{display:flex;flex-wrap:wrap;gap:24px;align-items:flex-start}
.ref{background:#fff;border:1px solid #E3E3E7;border-radius:16px;padding:16px;display:flex;flex-direction:column;gap:12px}
.ref .img{border-radius:10px;background:#ECECEF;overflow:hidden}.ref .img img{display:block;width:100%;height:100%;object-fit:cover;object-position:top}
.meta{display:flex;align-items:center;gap:6px}.meta .n{margin-left:auto;font-size:12px;font-weight:600;color:#86868F}
.ref h4{font-size:17px;line-height:1.3;font-weight:600}
.take{background:#F5F5F7;border-radius:10px;padding:10px 12px;display:flex;flex-direction:column;gap:4px}.take p{font-size:14px;font-weight:500;line-height:1.45}
.cap{font-size:13px;color:#55555D}
.src{font-size:12px;color:#86868F;font-weight:500;word-break:break-all}
.foot{margin-top:40px;display:flex;justify-content:space-between;gap:40px;font-size:13px;color:#6E6E76}
"""


def poster_html(board, base, tokens):
    d = fb.setup_data(board, tokens)
    secs = fb.cards(board, base)
    acc = fb.accent(board)
    bw = d["BW"]
    width = bw + 2 * PAD + 2 * 56  # grid width plus section padding plus page padding
    out = [f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{e(d["title"])}</title>'
           f'<style>{CSS.replace("__W__", str(width)).replace("__PAD__", str(PAD))}</style></head><body>']

    # direction section
    right = []
    if d["sparse"]:
        right.append('<div class="grp" style="background:#FFF4E0;color:#8A4B00;border-radius:12px;padding:12px 16px"><b>Sparse coverage</b>'
                     '<span>Sources returned few on-topic references for part of this brief.</span></div>')
    if d["keywords"]:
        right.append('<div class="grp"><span class="label">Keywords</span><div class="row wrap" style="gap:8px">'
                     + "".join(f'<span class="chip" style="background:#EFEFF2">{e(k)}</span>' for k in d["keywords"]) + "</div></div>")
    right.append('<div class="grp toc"><span class="label">Contents</span>'
                 + "".join(f"<div><b>{e(a)}</b><span>{e(n)}</span><i>{e(c)}</i></div>" for a, n, c in d["toc"]) + "</div>")
    right.append('<div class="grp"><span class="label">Sources</span><div class="row wrap" style="gap:8px">'
                 + "".join(f'<span class="chip" style="background:{bg};color:{fg}">{e(s)}</span>' for s, bg, fg in d["sources"]) + "</div></div>")
    if d["assumptions"]:
        right.append('<div class="grp"><span class="label">Assumptions</span><ul class="b">' + "".join(f"<li>{e(a)}</li>" for a in d["assumptions"]) + "</ul></div>")
    left = [f'<span class="label">{e(d["kicker"])}</span><h1>{e(d["title"])}</h1>']
    if d["brief"]: left.append(f'<p class="brief">{e(d["brief"])}</p>')
    if d["thesis"]: left.append(f'<div class="thesis"><span class="label">Thesis</span><p>{e(d["thesis"])}</p></div>')
    out.append('<section class="sec"><span class="label">00 · Direction</span>')
    out.append(f'<div class="card cover"><div class="col" style="gap:20px">{"".join(left)}</div><div class="col" style="gap:24px">{"".join(right)}</div></div>')

    pal = ""
    if d["palette"]:
        pal = ('<div class="card"><h3>Palette</h3>' + ('<p class="note">Values marked ≈ are estimated from screenshots.</p>' if d["approx"] else "")
               + '<div class="sw">' + "".join(
                   f'<div><span class="c" style="background:{c["hex"]}"></span><b>{e(c["name"])}</b><span>{e(c["hex"])}{"  ≈" if c["approx"] else ""}</span><em>{e(c["role"])}</em></div>'
                   for c in d["palette"]) + "</div></div>")
    typ = ""
    if d["type"] or d["scale"]:
        typ = '<div class="card"><h3>Typography</h3>' + "".join(
            f'<div class="kv"><span class="label">{e(k)}</span><p>{e(v)}</p></div>' for k, v in d["type"])
        if d["scale"]:
            fam = d["specimenFont"]
            stack = (f'"{e(fam)}",' if fam else "") + 'Inter,system-ui,sans-serif'
            typ += ('<div class="scale"><span class="label">Scale</span>' + "".join(
                f'<div><i>{z}</i><span style="font-size:{z}px;font-family:{stack}">{e(d["specimen"])}</span></div>' for z in d["scale"])
                + (f'<p class="note">Specimen set in {e(fam)} where installed, otherwise the system font.</p>' if fam else "") + "</div>")
        typ += "</div>"
    if pal or typ:
        out.append(f'<div class="two">{pal}{typ}</div>')
    third = []
    if d["cues"]:
        third.append('<div class="card"><h3>Cues</h3>' + "".join(f'<div class="kv"><span class="label">{e(k)}</span><p>{e(v)}</p></div>' for k, v in d["cues"]) + "</div>")
    if d["patterns"]:
        third.append('<div class="card"><h3>Patterns seen</h3><ul class="b">' + "".join(f"<li>{e(p)}</li>" for p in d["patterns"]) + "</ul></div>")
    if d["avoid"]:
        third.append('<div class="card"><h3>Avoid</h3><ul class="b x">' + "".join(f"<li>{e(p)}</li>" for p in d["avoid"]) + "</ul></div>")
    if third:
        out.append(f'<div class="{"three" if len(third) == 3 else "two"}">{"".join(third)}</div>')
    out.append("</section>")

    # cluster sections
    for s in secs:
        cards = []
        for it in s["items"]:
            img = ""
            if it.get("img"):
                img = f'<div class="img" style="height:{it["ih"]}px"><img src="{e(Path(it["file"]).resolve().as_uri())}" alt=""></div>'
            meta = (f'<div class="meta"><span class="chip" style="background:{it["chip"][0]};color:{it["chip"][1]}">{e(it["src"])}</span>'
                    + (f'<span class="chip" style="background:#F1F1F3;color:#55555D">{e(it["type"])}</span>' if it["type"] else "")
                    + f'<span class="n">{e(it["ref"])}</span></div>')
            take = f'<div class="take"><span class="label" style="color:{acc}">Borrow</span><p>{e(it["take"])}</p></div>' if it["take"] else ""
            cap = f'<p class="cap">{e(it["cap"])}</p>' if it["cap"] else ""
            src = f'<p class="src">{e(host(it["url"]) or it["url"])}</p>' if it["url"] else ""
            cards.append(f'<div class="ref" style="width:{it["w"]}px">{img}{meta}<h4>{e(it["title"])}</h4>{take}{cap}{src}</div>')
        why = f'<p class="why">{e(s["why"])}</p>' if s["why"] else ""
        out.append(f'<section class="sec"><div class="head"><span class="label">{s["index"]:02d}</span><h2>{e(s["name"])}</h2>{why}</div>'
                   f'<div class="grid">{"".join(cards)}</div></section>')

    out.append(f'<div class="foot"><span>Private working board: references are third-party work for personal design research. '
               f'Do not publish or redistribute. Source pages are linked in board.html.</span><span>Generated by Magpie</span></div>')
    out.append("</body></html>")
    return "".join(out), width


# ---------- collage poster ----------
COLLAGE_CSS = r"""
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:#0B0B0C}
body{width:__W__px;padding:__PAD__px;font:14px/1.45 Inter,"SF Pro Text",system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;color:#F2F2F3;
 -webkit-font-smoothing:antialiased}
.canvas{position:relative;width:__CW__px;height:__CH__px}
.cell{position:absolute;overflow:hidden;border-radius:6px;background:#1C1C1F}
.cell img{display:block;width:100%;height:100%;object-fit:cover;object-position:top left}
.cell b{position:absolute;left:10px;top:10px;font-size:13px;font-weight:600;padding:3px 8px;border-radius:7px;background:rgba(11,11,12,.8);font-variant-numeric:tabular-nums}
.cell .ph{display:grid;place-items:center;height:100%;padding:16px;text-align:center;color:#9A9AA2;font-size:15px}
.foot{display:flex;align-items:center;gap:32px;padding:36px 4px 0}
.foot h1{font-size:40px;line-height:1.1;font-weight:700;letter-spacing:-.02em;flex:none;max-width:55%}
.dots{display:flex;gap:8px;flex:1;justify-content:center}.dots i{width:20px;height:20px;border-radius:50%;box-shadow:inset 0 0 0 1px rgba(255,255,255,.2)}
.sub{font-size:17px;color:#9A9AA2;white-space:nowrap}
.key{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px 32px;margin-top:28px;padding-top:24px;border-top:1px solid #26262A}
.key div{display:flex;gap:10px;font-size:13px;color:#C8C8CE;min-width:0}.key b{color:#86868F;font-weight:600;flex:none;font-variant-numeric:tabular-nums}
.key span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.legal{margin-top:24px;font-size:12px;color:#6E6E76}
"""


def collage_html(board, base, tokens):
    """The collage poster: one wide wall of every reference, then title, palette, board details and a numbered key."""
    d = fb.setup_data(board, tokens)
    rects, W, H = collage.board_layout(board, base, "wide")
    k = 1.2  # poster canvas is 1920 x 1152 for the default wide canvas
    cw, ch = round(W * k), round(H * k)
    width = cw + 2 * PAD
    items = {}
    for sec in fb.cards(board, base):
        for it in sec["items"]:
            items[it["ref"]] = it
    cells = []
    for r in rects:
        it = items.get(f"R{r['n']:02d}", {})
        face = (f'<img src="{e(Path(it["file"]).resolve().as_uri())}" alt="">' if it.get("img")
                else f'<span class="ph">{e(it.get("title") or "Reference")}</span>')
        cells.append(f'<div class="cell" style="left:{r["x"] * k:.1f}px;top:{r["y"] * k:.1f}px;width:{r["w"] * k:.1f}px;height:{r["h"] * k:.1f}px">'
                     f'{face}<b>R{r["n"]:02d}</b></div>')
    total = len(rects)
    sub = " · ".join(x for x in [fb.PLATFORMS.get(board.get("platform"), board.get("platform") or ""), f"{total} references",
                                 fb.date_label(board.get("created"))] if x)
    dots = "".join(f'<i style="background:{c["hex"]}"></i>' for c in d["palette"])
    key = "".join(f'<div><b>{ref}</b><span>{e(it["title"])} · {e(it["src"])}</span></div>' for ref, it in items.items())
    css = COLLAGE_CSS.replace("__W__", str(width)).replace("__PAD__", str(PAD)).replace("__CW__", str(cw)).replace("__CH__", str(ch))
    page = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{e(d["title"])}</title><style>{css}</style></head><body>'
            f'<div class="canvas">{"".join(cells)}</div>'
            f'<div class="foot"><h1>{e(d["title"])}</h1><span class="dots">{dots}</span><span class="sub">{e(sub)}</span></div>'
            f'<div class="key">{key}</div>'
            f'<p class="legal">Private working board: references are third-party work for personal design research. Do not publish or redistribute. '
            f'Source pages are linked in board.html. Generated by Magpie.</p></body></html>')
    return page, width


# ---------- browser ----------
def find_browser():
    env = os.environ.get("MAGPIE_BROWSER")
    if env:
        return env if os.path.exists(env) else shutil.which(env)
    home = os.path.expanduser("~")
    cands = []
    if sys.platform == "darwin":
        for app, binary in (("Google Chrome", "Google Chrome"), ("Chromium", "Chromium"), ("Microsoft Edge", "Microsoft Edge"),
                            ("Brave Browser", "Brave Browser"), ("Google Chrome Canary", "Google Chrome Canary")):
            for root in ("/Applications", os.path.join(home, "Applications")):
                cands.append(os.path.join(root, app + ".app", "Contents", "MacOS", binary))
    elif os.name == "nt":
        for root in (os.environ.get("PROGRAMFILES", ""), os.environ.get("PROGRAMFILES(X86)", ""), os.environ.get("LOCALAPPDATA", "")):
            if root:
                cands += [os.path.join(root, "Google", "Chrome", "Application", "chrome.exe"),
                          os.path.join(root, "Microsoft", "Edge", "Application", "msedge.exe"),
                          os.path.join(root, "BraveSoftware", "Brave-Browser", "Application", "brave.exe")]
    for c in cands:
        if os.path.exists(c):
            return c
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "microsoft-edge-stable", "brave-browser", "chrome", "msedge"):
        p = shutil.which(name)
        if p:
            return p
    return None


class WS:
    """Minimal WebSocket client (RFC 6455), enough for the DevTools protocol on localhost."""

    def __init__(self, url):
        u = urllib.parse.urlparse(url)
        self.s = socket.create_connection((u.hostname, u.port), timeout=120)
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall((f"GET {u.path} HTTP/1.1\r\nHost: {u.hostname}:{u.port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                        f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.s.recv(4096)
            if not chunk:
                raise ConnectionError("browser closed the DevTools connection")
            buf += chunk
        head, self.buf = buf.split(b"\r\n\r\n", 1)
        if b" 101" not in head.split(b"\r\n")[0]:
            raise ConnectionError("DevTools handshake failed: " + head.split(b"\r\n")[0].decode(errors="replace"))

    def _read(self, n):
        while len(self.buf) < n:
            chunk = self.s.recv(max(65536, n - len(self.buf)))
            if not chunk:
                raise ConnectionError("browser closed the DevTools connection")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def send(self, text):
        data = text.encode()
        n = len(data)
        head = bytes([0x81])
        if n < 126: head += bytes([0x80 | n])
        elif n < 65536: head += bytes([0x80 | 126]) + struct.pack(">H", n)
        else: head += bytes([0x80 | 127]) + struct.pack(">Q", n)
        mask = os.urandom(4)
        self.s.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def recv(self):
        parts = []
        while True:
            b1, b2 = self._read(2)
            op, n = b1 & 0x0F, b2 & 0x7F
            if n == 126: n = struct.unpack(">H", self._read(2))[0]
            elif n == 127: n = struct.unpack(">Q", self._read(8))[0]
            mask = self._read(4) if b2 & 0x80 else None
            data = self._read(n)
            if mask: data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            if op == 8: raise ConnectionError("browser closed the DevTools connection")
            if op == 9: continue  # ping; Chrome does not require a pong on this short-lived link
            if op in (0, 1, 2): parts.append(data)
            if b1 & 0x80 and op != 9: return b"".join(parts).decode()


class CDP:
    def __init__(self, ws):
        self.ws, self.n, self.events = ws, 0, []

    def call(self, method, **params):
        self.n += 1
        self.ws.send(json.dumps({"id": self.n, "method": method, "params": params}))
        while True:
            m = json.loads(self.ws.recv())
            if m.get("id") == self.n:
                if "error" in m:
                    raise RuntimeError(f"{method}: {m['error'].get('message')}")
                return m.get("result", {})
            self.events.append(m.get("method"))

    def wait(self, event, timeout=60):
        end = time.time() + timeout
        while event not in self.events:
            if time.time() > end:
                raise TimeoutError(f"timed out waiting for {event}")
            m = json.loads(self.ws.recv())
            self.events.append(m.get("method"))


def capture(browser, page_path, width, scale, out_path):
    prof = tempfile.mkdtemp(prefix="magpie-chrome-")
    proc = subprocess.Popen([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                             "--no-default-browser-check", "--disable-extensions", "--mute-audio", "--allow-file-access-from-files",
                             f"--user-data-dir={prof}", "--remote-debugging-port=0", "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        port_file, port = os.path.join(prof, "DevToolsActivePort"), None
        end = time.time() + 30
        while time.time() < end and port is None:
            if proc.poll() is not None:
                raise RuntimeError(f"the browser exited at start (code {proc.returncode})")
            try:
                with open(port_file) as f:
                    port = int(f.readline().strip())
            except (OSError, ValueError):
                time.sleep(0.2)
        if not port:
            raise RuntimeError("the browser did not open its DevTools port")
        targets = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=10).read())
        page = next(t for t in targets if t.get("type") == "page")
        cdp = CDP(WS(page["webSocketDebuggerUrl"]))
        cdp.call("Page.enable")
        cdp.call("Emulation.setDeviceMetricsOverride", width=width, height=1000, deviceScaleFactor=1, mobile=False)
        cdp.call("Page.navigate", url=Path(page_path).resolve().as_uri())
        cdp.wait("Page.loadEventFired", timeout=120)
        r = cdp.call("Runtime.evaluate", awaitPromise=True, returnByValue=True, expression=(
            "document.fonts.ready.then(()=>Promise.all([...document.images].map(i=>i.decode().catch(()=>0))))"
            ".then(()=>({h:Math.ceil(document.documentElement.scrollHeight),broken:[...document.images].filter(i=>!i.naturalWidth).length}))"))
        v = r.get("result", {}).get("value") or {}
        height = int(v.get("h") or 1000)
        s = scale
        if height * s > MAX_PIXELS:
            s = max(1.0, int(MAX_PIXELS / height * 100) / 100)  # round down, so height * s stays under the cap
        if height * s > MAX_PIXELS:
            raise RuntimeError(f"the board is {height}px tall, over the {MAX_PIXELS}px a browser can capture; split it into fewer references")
        cdp.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=s, mobile=False)
        shot = cdp.call("Page.captureScreenshot", format="png", fromSurface=True, captureBeyondViewport=False)
        with open(out_path, "wb") as f:
            f.write(base64.b64decode(shot["data"]))
        return {"width": int(width * s), "height": int(height * s), "scale": s, "brokenImages": v.get("broken", 0)}
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
        shutil.rmtree(prof, ignore_errors=True)


def main(argv):
    args = argv[1:]
    scale, keep = 2.0, "--keep-html" in args
    if keep: args.remove("--keep-html")
    view = "board"
    if "--view" in args:
        i = args.index("--view")
        view = args[i + 1] if i + 1 < len(args) else ""
        if view not in ("board", "collage"):
            print("error: --view takes board or collage", file=sys.stderr); return 2
        del args[i:i + 2]
    if "--scale" in args:
        i = args.index("--scale")
        try:
            scale = float(args[i + 1]); assert 1 <= scale <= 3
        except (IndexError, ValueError, AssertionError):
            print("error: --scale takes a number from 1 to 3", file=sys.stderr); return 2
        del args[i:i + 2]
    if not args:
        print(__doc__, file=sys.stderr); return 2
    board_path = args[0]
    board, base, tokens = fb.load(board_path)
    out = args[1] if len(args) > 1 else os.path.join(base, "collage.png" if view == "collage" else "board.png")
    browser = find_browser()
    if not browser:
        print("error: no Chromium browser found (Chrome, Edge, Chromium or Brave). Install one, or set MAGPIE_BROWSER "
              "to a browser binary, then run this again.", file=sys.stderr)
        return 3
    use_collage = view == "collage"
    if use_collage and not any(s.get("items") for s in board.get("sections", []) or []):
        print("error: the collage layout needs at least one reference", file=sys.stderr); return 2
    page, width = collage_html(board, base, tokens) if use_collage else poster_html(board, base, tokens)
    html_path = os.path.join(base, "board-poster.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(page)
    try:
        info = capture(browser, html_path, width, scale, out)
    except (RuntimeError, TimeoutError, ConnectionError, OSError, StopIteration) as err:
        print(f"error: PNG capture failed: {err}", file=sys.stderr)
        return 1
    finally:
        if not keep and os.path.exists(html_path):
            os.remove(html_path)
    size = os.path.getsize(out)
    print(json.dumps(dict(info, png=out, kb=size // 1024, browser=os.path.basename(browser)), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
