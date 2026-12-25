#!/usr/bin/env python3
"""Download each item's image_url in a board.json (or each screen's in an analysis.json) into an assets/ folder next to it.

Usage: fetch_images.py path/to/board.json|analysis.json [--force]
Stdlib only. Sets each "local_path" (relative to the JSON file) and rewrites the file.
Mobbin image URLs expire after 30 days, so run this right after curation.
"""
import json, mimetypes, os, re, ssl, sys, urllib.request, urllib.error

def ssl_context():
    """Default TLS context, plus a CA bundle when this Python ships without one.

    python.org builds on macOS have no CA certificates until "Install Certificates.command" runs, so every
    HTTPS download fails with CERTIFICATE_VERIFY_FAILED. Fall back to certifi or the OS bundle in that case.
    """
    ctx = ssl.create_default_context()
    if os.environ.get("SSL_CERT_FILE") or os.environ.get("SSL_CERT_DIR"):
        return ctx
    paths = ssl.get_default_verify_paths()
    has_file = bool(paths.cafile) and os.path.isfile(paths.cafile)
    has_dir = bool(paths.capath) and os.path.isdir(paths.capath) and bool(os.listdir(paths.capath))
    if has_file or has_dir:
        return ctx
    candidates = []
    try:
        import certifi  # optional
        candidates.append(certifi.where())
    except ImportError:
        pass
    candidates += ["/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt"]
    for p in candidates:
        if os.path.isfile(p):
            ctx.load_verify_locations(cafile=p)
            break
    return ctx

def main(argv):
    if len(argv) < 2:
        print(__doc__); return 2
    path = argv[1]; force = "--force" in argv
    base = os.path.dirname(os.path.abspath(path))
    assets = os.path.join(base, "assets"); os.makedirs(assets, exist_ok=True)
    with open(path, encoding="utf-8") as f: board = json.load(f)
    ok = fail = skipped = 0
    ctx = ssl_context()
    items = [it for sec in board.get("sections", []) for it in sec.get("items", [])]
    for s in board.get("screens", []):  # a competitor analysis.json
        s["id"] = s.get("id") or f'{s.get("competitor")}-{s.get("step")}'
        items.append(s)
    for it in items:
        url = it.get("image_url")
        if not url or not url.startswith("http"):
            continue
        if it.get("local_path") and not force and os.path.exists(os.path.join(base, it["local_path"])):
            skipped += 1; continue
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "magpie-moodboard/0.4"})
            with urllib.request.urlopen(req, timeout=30, context=ctx) as r:
                data = r.read(); ctype = r.headers.get_content_type()
            ext = mimetypes.guess_extension(ctype) or os.path.splitext(url.split("?")[0])[1] or ".img"
            if ext == ".jpe": ext = ".jpg"
            name = re.sub(r"[^A-Za-z0-9_-]+", "-", str(it.get("id") or len(data)))[:80] + ext
            with open(os.path.join(assets, name), "wb") as out: out.write(data)
            it["local_path"] = "assets/" + name; ok += 1
        except (urllib.error.URLError, OSError, ValueError) as e:
            print(f"WARN could not fetch {it.get('title') or it.get('id')}: {e}", file=sys.stderr); fail += 1
    with open(path, "w", encoding="utf-8") as f: json.dump(board, f, ensure_ascii=False, indent=2)
    print(f"images: {ok} downloaded, {skipped} already present, {fail} failed")
    return 0 if fail == 0 else 1

if __name__ == "__main__":
    sys.exit(main(sys.argv))
