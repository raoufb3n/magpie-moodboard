#!/usr/bin/env python3
"""Turn a board.json into Figma Plugin API scripts for the Figma MCP's `use_figma`, and upload its images.

The Figma board has its own layout (not the HTML board's): a page with one Figma Section for the direction
(cover, palette bound to local variables, type, cues, patterns, avoid) and one Section per cluster, each with
numbered reference cards on a wrapping grid. Images go in through the Figma MCP's `upload_assets`.

Usage:
  figma_board.py plan   <board.json>                       summary: parts, cards, images (prints JSON)
  figma_board.py script <board.json> setup                 JS: page, variables, Direction section
  figma_board.py script <board.json> cards <n> --page-id <id>   JS: cluster sections, part n (1-based)
  figma_board.py script <board.json> collage [--page-id <id>]  JS: the collage view as one Section (a new page
                                                           without --page-id, else on the board's page)
  figma_board.py script <board.json> finish --page-id <id> JS: top-crop tall images, report missing ones
  figma_board.py upload <board.json> <uploads.json>        POST each image to its upload URL, then delete the file

uploads.json is a list of {"id": "<board item id>", "url": "<upload URL from upload_assets>"}.
Each script prints JavaScript to pass to `use_figma` exactly as printed. Stdlib only.
"""
import json, os, re, struct, sys, urllib.error, urllib.request

MAX_SCRIPT = 24000  # keep each script under Claude Code's Bash output cap
SECTION_GAP = 200
SOURCES = {"mobbin": "Mobbin", "refero": "Refero", "lazyweb": "Lazyweb", "awwwards": "Awwwards", "user": "Your find"}
SOURCE_CHIP = {  # background, text
    "mobbin": ("#ECEEFF", "#3A3FD4"), "refero": ("#FFF0E3", "#A9500C"), "lazyweb": ("#E5F6EC", "#13774A"),
    "awwwards": ("#EDEDED", "#1F1F1F"), "user": ("#F3ECFF", "#6A2FBE"),
}
TYPES = {"screen": "Screen", "flow": "Flow", "section": "Section", "style": "Style"}
PLATFORMS = {"ios": "iOS", "web": "Web", "android": "Android"}
# card width, max columns, min columns, max image height / width, default ratio when size is unknown
LAYOUT = {"ios": (320, 6, 3, 2.3, 2.1667), "web": (560, 3, 2, 0.8, 0.625)}
GAP = 24
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


# ---------- image size (PNG, JPEG, GIF, WebP) ----------
def image_size(path):
    try:
        with open(path, "rb") as f:
            head = f.read(64)
            if head[:8] == b"\x89PNG\r\n\x1a\n":
                return struct.unpack(">II", head[16:24])
            if head[:6] in (b"GIF87a", b"GIF89a"):
                return struct.unpack("<HH", head[6:10])
            if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
                kind = head[12:16]
                if kind == b"VP8 ":
                    w, h = struct.unpack("<HH", head[26:30]); return w & 0x3FFF, h & 0x3FFF
                if kind == b"VP8L":
                    b = head[21:25]
                    return 1 + (((b[1] & 0x3F) << 8) | b[0]), 1 + (((b[3] & 0xF) << 10) | (b[2] << 2) | ((b[1] & 0xC0) >> 6))
                if kind == b"VP8X":
                    return 1 + int.from_bytes(head[24:27], "little"), 1 + int.from_bytes(head[27:30], "little")
            if head[:2] == b"\xff\xd8":
                f.seek(2)
                while True:
                    m = f.read(2)
                    if len(m) < 2 or m[0] != 0xFF: return None
                    if m[1] in (0xD8, 0x01) or 0xD0 <= m[1] <= 0xD7: continue
                    seg = struct.unpack(">H", f.read(2))[0]
                    if 0xC0 <= m[1] <= 0xCF and m[1] not in (0xC4, 0xC8, 0xCC):
                        h, w = struct.unpack(">xHH", f.read(5)); return w, h
                    f.seek(seg - 2, 1)
    except (OSError, struct.error, ValueError):
        return None
    return None


def mime(path):
    """The image type, read from the file itself: a file name can have no extension, or a wrong one."""
    try:
        with open(path, "rb") as f: head = f.read(12)
    except OSError:
        return None
    if head[:8] == b"\x89PNG\r\n\x1a\n": return "image/png"
    if head[:3] == b"\xff\xd8\xff": return "image/jpeg"
    if head[:6] in (b"GIF87a", b"GIF89a"): return "image/gif"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP": return "image/webp"
    return None


# ---------- colour ----------
def norm_hex(h):
    m = re.fullmatch(r"#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})", str(h or "").strip())
    if not m: return None
    v = m.group(1)
    if len(v) == 3: v = "".join(c * 2 for c in v)
    return "#" + v[:6].upper()

def contrast_white(h):
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 1.05 / (0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b) + 0.05)


# ---------- board model ----------
def load(board_path):
    with open(board_path, encoding="utf-8") as f:
        board = json.load(f)
    base = os.path.dirname(os.path.abspath(board_path))
    tokens = {}
    tp = os.path.join(base, "tokens.json")
    if os.path.exists(tp):
        try:
            with open(tp, encoding="utf-8") as f: tokens = json.load(f)
        except (OSError, ValueError):
            tokens = {}
    return board, base, tokens

def board_platform(board):
    return "web" if board.get("platform") == "web" else "ios"

def item_platform(board, it):
    if it.get("source") == "awwwards": return "web"
    p = it.get("platform") or board.get("platform")
    return "web" if p == "web" else "ios"

def grid(board):
    bp = board_platform(board)
    cw, cmax, cmin, _, _ = LAYOUT[bp]
    most = max([len(s.get("items", [])) for s in board.get("sections", [])] or [1])
    cols = max(cmin, min(cmax, most))
    return bp, cw, cols * cw + (cols - 1) * GAP

def card_width(board, it):
    bp, cw, _ = grid(board)
    ip = item_platform(board, it)
    if ip == bp: return cw
    if bp == "ios": return 2 * cw + GAP          # a website inside a phone board spans two columns
    return (cw - GAP) // 2                       # a phone screen inside a web board takes half a column

def date_label(s):
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", str(s or ""))
    return f"{int(m.group(3))} {MONTHS[int(m.group(2)) - 1]} {m.group(1)}" if m else str(s or "")

def cards(board, base):
    """Every item as a card payload, numbered R01.. across the board, with image box sizes."""
    out, n = [], 0
    for si, sec in enumerate(board.get("sections", [])):
        rows = []
        for it in sec.get("items", []):
            n += 1
            w = card_width(board, it)
            ip = item_platform(board, it)
            _, _, _, cap, default = LAYOUT[ip]
            iw = w - 32
            c = {"id": str(it.get("id") or f"item-{n}"), "ref": f"R{n:02d}", "w": w,
                 "title": it.get("title") or "Untitled", "take": it.get("take") or "", "cap": it.get("caption") or "",
                 "src": SOURCES.get(it.get("source"), (it.get("source") or "Source").title()),
                 "chip": SOURCE_CHIP.get(it.get("source"), SOURCE_CHIP["user"]),
                 "type": TYPES.get(it.get("type"), (it.get("type") or "").title()), "url": it.get("source_url") or ""}
            c["link"] = f"Open on {c['src']} ↗" if it.get("source") in SOURCES and it.get("source") != "user" else "Open source ↗"
            lp = it.get("local_path")
            path = os.path.join(base, lp) if lp else None
            if path and os.path.exists(path) and mime(path):
                size = image_size(path)
                ratio = (size[1] / size[0]) if size and size[0] else default
                full = round(iw * ratio)
                h = min(full, round(iw * cap))
                c.update(img=True, ih=h, crop=round(h / full, 4) if h < full else None, file=path)
            rows.append(c)
        out.append({"index": si + 1, "name": sec.get("name") or f"Cluster {si + 1}", "why": sec.get("why") or "", "items": rows})
    return out


# ---------- JavaScript ----------
LIB = r"""
const FS={r:'Regular',m:'Medium',s:'Semi Bold',b:'Bold'};let FAM='Inter';
try{for(const k in FS)await figma.loadFontAsync({family:FAM,style:FS[k]});}
catch(e){FAM='Roboto';FS.s='Medium';for(const k in FS)await figma.loadFontAsync({family:FAM,style:FS[k]});}
const C=h=>({r:parseInt(h.slice(1,3),16)/255,g:parseInt(h.slice(3,5),16)/255,b:parseInt(h.slice(5,7),16)/255});
const P=h=>({type:'SOLID',color:C(h)});
const K={canvas:'#E6E6E9',sec:'#F4F4F5',card:'#FFFFFF',line:'#E3E3E7',ink:'#111113',muted:'#55555D',faint:'#86868F',soft:'#F5F5F7',link:'#2346D8'};
function box(dir,o={}){const f=figma.createAutoLayout(dir);f.fills=o.fill?[P(o.fill)]:[];if(o.name)f.name=o.name;
 f.itemSpacing=o.gap||0;if(o.pad!=null){const[a,b]=Array.isArray(o.pad)?o.pad:[o.pad,o.pad];f.paddingTop=f.paddingBottom=a;f.paddingLeft=f.paddingRight=b;}
 if(o.r)f.cornerRadius=o.r;if(o.stroke){f.strokes=[P(o.stroke)];f.strokeWeight=1;}
 if(o.w){f.resize(o.w,Math.max(1,f.height));if(dir==='VERTICAL')f.primaryAxisSizingMode='AUTO';else f.counterAxisSizingMode='AUTO';}
 if(o.wrap){f.layoutWrap='WRAP';f.counterAxisSpacing=o.wrap;}return f;}
function kid(p,n){p.appendChild(n);n.layoutSizingHorizontal='FILL';return n;}
function T(p,s,o={}){const t=figma.createText();t.fontName=o.font||{family:FAM,style:FS[o.w||'r']};t.characters=String(s);
 t.fontSize=o.size||14;t.fills=[P(o.color||K.ink)];if(o.lh)t.lineHeight={unit:'PERCENT',value:o.lh};
 if(o.ls)t.letterSpacing={unit:'PERCENT',value:o.ls};if(o.upper)t.textCase='UPPER';if(o.name)t.name=o.name;p.appendChild(t);
 if(o.width){t.resize(o.width,Math.max(1,t.height));t.textAutoResize='HEIGHT';}
 else if(o.fill!==false&&p.layoutMode==='VERTICAL'){t.layoutSizingHorizontal='FILL';t.textAutoResize='HEIGHT';}
 if(o.url){t.setRangeHyperlink(0,t.characters.length,{type:'URL',value:o.url});t.textDecoration='UNDERLINE';}return t;}
function L(p,s,c){return T(p,s,{size:11,w:'s',color:c||K.faint,ls:8,upper:true,fill:false});}
function chip(p,s,bg,fg){const c=box('HORIZONTAL',{fill:bg,pad:[4,10],r:999,name:'Chip'});c.counterAxisAlignItems='CENTER';p.appendChild(c);T(c,s,{size:12,w:'m',color:fg});return c;}
function card(p,title,o={}){const c=box('VERTICAL',{name:title,fill:K.card,pad:o.pad||32,r:20,stroke:K.line,gap:o.gap||16});p.appendChild(c);
 c.layoutSizingHorizontal='FILL';if(p.layoutMode==='HORIZONTAL')c.layoutSizingVertical='FILL';if(title)T(c,title,{size:20,w:'s'});return c;}
function bullets(p,list,mark){const b=box('VERTICAL',{gap:10});kid(p,b);for(const s of list)T(b,(mark||'•')+'  '+s,{size:14,color:K.muted,lh:150});return b;}
async function pageGet(id){const p=await figma.getNodeByIdAsync(id);if(!p||p.type!=='PAGE')throw new Error('Moodboard page '+id+' not found');await figma.setCurrentPageAsync(p);return p;}
function place(pg,name,content){let y=null;for(const n of pg.children){const e=n.y+n.height;if(y===null||e>y)y=e;}
 const s=figma.createSection();s.name=name;pg.appendChild(s);s.x=0;s.y=y===null?0:y+%(gap)d;s.appendChild(content);content.x=80;content.y=80;
 s.resizeWithoutConstraints(content.width+160,content.height+160);s.fills=[P(K.sec)];return s;}
""".replace("%(gap)d", str(SECTION_GAP))

SETUP = r"""
const created=[];let page=null;const root=figma.root;
if(root.children.length===1&&figma.currentPage.children.length===0)page=figma.currentPage;else page=figma.createPage();
const taken=new Set(root.children.filter(p=>p!==page).map(p=>p.name));let pn=D.pageName,i=2;while(taken.has(pn))pn=D.pageName+' ('+(i++)+')';
page.name=pn;await figma.setCurrentPageAsync(page);page.backgrounds=[P(K.canvas)];
// local variables: palette colours plus numeric tokens
const vars={};let collection=null,varError=null;
try{const have=new Set((await figma.variables.getLocalVariableCollectionsAsync()).map(c=>c.name));let cn=D.collection,j=2;while(have.has(cn))cn=D.collection+' '+(j++);
 const col=figma.variables.createVariableCollection(cn);const m=col.modes[0].modeId;col.renameMode(m,'Value');collection=col.id;
 for(const c of D.palette){const v=figma.variables.createVariable(c.var,col,'COLOR');v.setValueForMode(m,C(c.hex));v.scopes=['ALL_FILLS','STROKE_COLOR'];vars[c.var]=v;}
 for(const[n,val,sc]of D.numbers){const v=figma.variables.createVariable(n,col,'FLOAT');v.setValueForMode(m,val);v.scopes=[sc];}}
catch(e){varError=String(e&&e.message||e);}
const W=D.BW,body=box('VERTICAL',{name:'Direction',gap:32,w:W});
// cover
const cover=box('HORIZONTAL',{name:'Cover',fill:K.card,pad:56,r:24,stroke:K.line,gap:64});kid(body,cover);
const left=box('VERTICAL',{gap:20,w:Math.round((W-112-64)*0.6)});cover.appendChild(left);
L(left,D.kicker);T(left,D.title,{size:60,w:'b',lh:105,ls:-3});if(D.brief)T(left,D.brief,{size:18,color:K.muted,lh:150});
if(D.thesis){const th=box('VERTICAL',{gap:8,pad:[20,24],r:16,fill:K.soft});kid(left,th);L(th,'Thesis');T(th,D.thesis,{size:20,w:'m',lh:145});}
const right=box('VERTICAL',{gap:24});cover.appendChild(right);right.layoutSizingHorizontal='FILL';
if(D.sparse){const s=box('VERTICAL',{gap:4,pad:[12,16],r:12,fill:'#FFF4E0'});kid(right,s);T(s,'Sparse coverage',{size:14,w:'s',color:'#8A4B00'});T(s,'Sources returned few on-topic references for part of this brief.',{size:13,color:'#8A4B00',lh:145});}
function group(t){const g=box('VERTICAL',{gap:10});kid(right,g);L(g,t);return g;}
if(D.keywords.length){const g=group('Keywords');const r=box('HORIZONTAL',{gap:8,wrap:8});kid(g,r);for(const k of D.keywords)chip(r,k,'#EFEFF2',K.ink);}
{const g=group('Contents');for(const s of D.toc){const r=box('HORIZONTAL',{gap:12});kid(g,r);T(r,s[0],{size:14,w:'s',color:K.faint});const n=T(r,s[1],{size:14,w:'m'});n.layoutGrow=1;T(r,s[2],{size:14,color:K.faint});}}
{const g=group('Sources');const r=box('HORIZONTAL',{gap:8,wrap:8});kid(g,r);for(const s of D.sources)chip(r,s[0],s[1],s[2]);}
if(D.assumptions.length){const g=group('Assumptions');bullets(g,D.assumptions);}
// palette + type
const row2=box('HORIZONTAL',{gap:32});kid(body,row2);
const pal=card(row2,'Palette');if(D.approx)T(pal,'Values marked ≈ are estimated from screenshots.',{size:13,color:K.faint});
const sw=box('HORIZONTAL',{gap:16,wrap:20});kid(pal,sw);
for(const c of D.palette){const s=box('VERTICAL',{gap:4,w:150,name:c.var});sw.appendChild(s);const r=figma.createRectangle();r.name='Swatch';r.resize(150,96);r.cornerRadius=12;
 let paint=P(c.hex);if(vars[c.var])paint=figma.variables.setBoundVariableForPaint(paint,'color',vars[c.var]);r.fills=[paint];r.strokes=[{type:'SOLID',color:{r:0,g:0,b:0},opacity:0.08}];s.appendChild(r);
 T(s,c.name,{size:13,w:'s'});T(s,c.hex+(c.approx?'  ≈':''),{size:12,color:K.muted});T(s,c.role,{size:11,color:K.faint,ls:6,upper:true});}
const ty=card(row2,'Typography');
for(const[k,v]of D.type){const r=box('VERTICAL',{gap:4});kid(ty,r);L(r,k);T(r,v,{size:14,lh:150});}
if(D.scale.length){let sf={family:FAM,style:FS.r},note='Specimen set in '+FAM+'.';
 if(D.specimenFont){try{await figma.loadFontAsync({family:D.specimenFont,style:'Regular'});sf={family:D.specimenFont,style:'Regular'};note='Specimen set in '+D.specimenFont+'.';}catch(e){note=D.specimenFont+' is not available in Figma here, so the specimen uses '+FAM+'.';}}
 const sp=box('VERTICAL',{gap:10,pad:[20,24],r:16,fill:K.soft});kid(ty,sp);L(sp,'Scale');
 for(const z of D.scale){const r=box('HORIZONTAL',{gap:16});kid(sp,r);r.counterAxisAlignItems='BASELINE';const lab=T(r,String(z),{size:12,color:K.faint});lab.resize(28,lab.height);
  const t=T(r,D.specimen,{size:z,font:sf});t.layoutGrow=1;t.textAutoResize='TRUNCATE';}
 T(sp,note,{size:12,color:K.faint});}
// cues, patterns, avoid
const row3=box('HORIZONTAL',{gap:32});kid(body,row3);
if(D.cues.length){const c=card(row3,'Cues');for(const[k,v]of D.cues){const r=box('VERTICAL',{gap:4});kid(c,r);L(r,k);T(r,v,{size:14,lh:150});}}
if(D.patterns.length){const c=card(row3,'Patterns seen');bullets(c,D.patterns);}
if(D.avoid.length){const c=card(row3,'Avoid');bullets(c,D.avoid,'✕');}
if(!row3.children.length)row3.remove();
const sec=place(page,'00 · Direction',body);
return{pageId:page.id,pageName:page.name,directionSectionId:sec.id,variableCollectionId:collection,variables:Object.keys(vars).length+D.numbers.length,variableError:varError};
"""

CARDS = r"""
const page=await pageGet(D.pageId);const out={pageId:page.id,sectionIds:[],images:[]};
for(const S of D.sections){
 const wrap=box('VERTICAL',{name:S.name,gap:40,w:D.BW});const head=box('VERTICAL',{gap:12});kid(wrap,head);
 L(head,S.kicker);T(head,S.name,{size:44,w:'b',ls:-2,lh:110});if(S.why)T(head,S.why,{size:17,color:K.muted,lh:150,width:Math.min(880,D.BW)});
 const grid=box('HORIZONTAL',{gap:D.gap,wrap:D.gap,name:'References'});kid(wrap,grid);
 for(const it of S.items){const c=box('VERTICAL',{name:it.ref+' · '+it.title,fill:K.card,pad:16,r:16,stroke:K.line,gap:12,w:it.w});grid.appendChild(c);
  if(it.img){const r=figma.createRectangle();r.name='img:'+it.id;r.resize(it.w-32,it.ih);r.cornerRadius=10;r.fills=[P('#ECECEF')];c.appendChild(r);out.images.push([it.id,r.id]);}
  const meta=box('HORIZONTAL',{gap:6});kid(c,meta);meta.counterAxisAlignItems='CENTER';chip(meta,it.src,it.chip[0],it.chip[1]);if(it.type)chip(meta,it.type,'#F1F1F3',K.muted);
  const ref=T(meta,it.ref,{size:12,w:'s',color:K.faint});ref.layoutGrow=1;ref.textAlignHorizontal='RIGHT';
  T(c,it.title,{size:17,w:'s',lh:130});
  if(it.take){const tk=box('VERTICAL',{gap:4,pad:[10,12],r:10,fill:K.soft});kid(c,tk);L(tk,'Borrow',D.accent);T(tk,it.take,{size:14,w:'m',lh:145});}
  if(it.cap)T(c,it.cap,{size:13,color:K.muted,lh:150});
  if(it.url)T(c,it.link,{size:13,w:'m',color:K.link,url:it.url});}
 const s=place(page,S.kicker+' · '+S.name,wrap);out.sectionIds.push(s.id);}
return out;
"""

COLLAGE = r"""
let page;
if(D.pageId){page=await pageGet(D.pageId);}
else{const root=figma.root;
 if(root.children.length===1&&figma.currentPage.children.length===0)page=figma.currentPage;else page=figma.createPage();
 const taken=new Set(root.children.filter(p=>p!==page).map(p=>p.name));let pn=D.pageName,i=2;while(taken.has(pn))pn=D.pageName+' ('+(i++)+')';
 page.name=pn;await figma.setCurrentPageAsync(page);page.backgrounds=[P(K.canvas)];}
const out={pageId:page.id,sectionIds:[],images:[]};
const poster=box('VERTICAL',{name:'Collage · '+D.title,fill:'#0B0B0C',pad:40,gap:32,r:24,w:D.W+80});
const wall=figma.createFrame();wall.name='Wall';wall.resize(D.W,D.H);wall.fills=[];wall.clipsContent=true;poster.appendChild(wall);
for(const t of D.tiles){
 const g=figma.createFrame();g.name=t.ref+' · '+t.title;g.resize(t.w,t.h);g.x=t.x;g.y=t.y;g.cornerRadius=6;g.clipsContent=true;g.fills=[P('#1C1C1F')];wall.appendChild(g);
 if(t.img){const r=figma.createRectangle();r.name='cimg:'+t.id;r.resize(t.w,t.h);r.fills=[P('#1C1C1F')];g.appendChild(r);out.images.push([t.id,r.id]);}
 else{const tx=T(g,t.title,{size:15,color:'#9A9AA2',width:Math.max(40,t.w-32),fill:false});tx.textAlignHorizontal='CENTER';tx.x=16;tx.y=Math.max(8,(t.h-tx.height)/2);}
 const b=box('HORIZONTAL',{fill:'#0B0B0C',pad:[3,8],r:7,name:'Number'});b.opacity=0.85;g.appendChild(b);T(b,t.ref,{size:13,w:'s',color:'#F2F2F3',fill:false});b.x=10;b.y=10;
 if(t.url){g.setPluginData('source',t.url);}}
const foot=box('HORIZONTAL',{name:'Footer',gap:32});kid(poster,foot);foot.counterAxisAlignItems='CENTER';
const ti=T(foot,D.title,{size:40,w:'b',color:'#F2F2F3',ls:-2,fill:false});
const dots=box('HORIZONTAL',{gap:8,name:'Palette'});foot.appendChild(dots);dots.layoutGrow=1;dots.primaryAxisAlignItems='CENTER';
const lv=await figma.variables.getLocalVariablesAsync('COLOR');
for(const c of D.palette){const e=figma.createEllipse();e.resize(20,20);e.name=c.var;
 const v=lv.find(x=>x.name===c.var);
 e.fills=[v?figma.variables.setBoundVariableForPaint(P(c.hex),'color',v):P(c.hex)];dots.appendChild(e);}
T(foot,D.sub,{size:17,color:'#9A9AA2',fill:false});
const key=box('VERTICAL',{name:'Key',gap:8});kid(poster,key);
for(const t of D.key){const row=T(key,'',{size:13,color:'#C8C8CE'});row.characters=t[0]+'   '+t[1];row.setRangeFills(0,t[0].length,[P('#86868F')]);
 if(t[2]){row.setRangeHyperlink(t[0].length+3,row.characters.length,{type:'URL',value:t[2]});}}
T(poster,'Private working board: references are third-party work for personal design research. Do not publish or redistribute.',{size:12,color:'#6E6E76'});
const s=place(page,'Collage · '+D.title,poster);s.fills=[P('#E6E6E9')];out.sectionIds.push(s.id);
figma.viewport.scrollAndZoomIntoView([s]);
return out;
"""

FINISH = r"""
const page=await figma.getNodeByIdAsync(D.pageId);if(!page||page.type!=='PAGE')throw new Error('Moodboard page '+D.pageId+' not found');await figma.setCurrentPageAsync(page);
const crop=new Map(D.crops);let withImage=0;const missing=[],mutated=[];
for(const r of page.findAllWithCriteria({types:['RECTANGLE']})){const coll=r.name.startsWith('cimg:');if(!coll&&!r.name.startsWith('img:'))continue;const id=r.name.slice(coll?5:4);
 const img=Array.isArray(r.fills)?r.fills.find(p=>p.type==='IMAGE'):null;if(!img){missing.push(id);continue;}withImage++;
 const k=coll?null:crop.get(id);if(k){r.fills=[Object.assign({},img,{scaleMode:'CROP',imageTransform:[[1,0,0],[0,k,0]]})];mutated.push(r.id);}}
return{pageId:page.id,withImage,missing,croppedToTop:mutated};
"""


def js(data, main, lib=True):
    return "const D=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n" + (LIB if lib else "") + main


def specimen_font(tokens):
    f = (tokens.get("font") or {}).get("heading") if isinstance(tokens.get("font"), dict) else None
    # only a plain family name, not a direction such as "editorial serif (to choose)"
    if isinstance(f, str) and re.fullmatch(r"[A-Za-z0-9 ]{2,40}", f) and not re.search(r"\b(serif|sans|choose|grotesk|mono)\b", f, re.I):
        return f
    return None

def var_name(s):
    s = re.sub(r"[^A-Za-z0-9 _-]+", "", str(s)).strip().replace(" ", "-").lower()
    return s or "color"

def setup_data(board, tokens):
    bp, cw, bw = grid(board)
    secs = cards(board, ".")
    n_items = sum(len(s["items"]) for s in secs)
    palette, seen = [], set()
    for c in board.get("palette", []):
        h = norm_hex(c.get("hex"))
        if not h: continue
        v = "color/" + var_name(c.get("role") or c.get("name"))
        base, k = v, 2
        while v in seen: v, k = f"{base}-{k}", k + 1
        seen.add(v)
        palette.append({"var": v, "hex": h, "name": c.get("name") or c.get("role") or h, "role": c.get("role") or "", "approx": bool(c.get("approximate"))})
    numbers = []
    for group, scope in (("radius", "CORNER_RADIUS"), ("space", "GAP"), ("fontSize", "FONT_SIZE")):
        for k, v in (tokens.get(group) or {}).items():
            if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v < 10000:
                numbers.append([f"{group}/{var_name(k)}", v, scope])
    typo = board.get("typography") or {}
    scale = [int(x) for x in re.findall(r"\d+", str(typo.get("scale") or ""))]
    if not scale:
        scale = sorted({int(v) for v in (tokens.get("fontSize") or {}).values() if isinstance(v, (int, float))})
    scale = sorted({z for z in scale if 8 <= z <= 72}, reverse=True)[:7]
    counts = {}
    for s in secs:
        for it in s["items"]:
            counts[it["src"]] = counts.get(it["src"], [0, it["chip"]])
            counts[it["src"]][0] += 1
    d = board.get("direction") or {}
    meta = ["Moodboard", PLATFORMS.get(board.get("platform"), board.get("platform") or ""), f"{n_items} references", date_label(board.get("created"))]
    title = board.get("title") or "Moodboard"
    return {
        "BW": bw, "pageName": f"Moodboard · {title}", "collection": f"Moodboard / {title}",
        "kicker": "  ·  ".join(m for m in meta if m), "title": title, "brief": board.get("brief") or "",
        "thesis": d.get("thesis") or "", "keywords": d.get("keywords") or [], "avoid": d.get("avoid") or [],
        "patterns": board.get("patterns") or [], "assumptions": board.get("assumptions") or [],
        "sparse": bool(board.get("sparse_coverage")),
        "toc": [[f"{s['index']:02d}", s["name"], f"{len(s['items'])} refs"] for s in secs],
        "sources": [[f"{k} · {v[0]}", v[1][0], v[1][1]] for k, v in counts.items()],
        "palette": palette, "approx": any(c["approx"] for c in palette), "numbers": numbers,
        "type": [[k.title(), str(typo[k])] for k in ("heading", "body", "notes") if typo.get(k)],
        "scale": scale, "specimen": "Quiet, trustworthy, clear", "specimenFont": specimen_font(tokens),
        "cues": [[k.title(), str(v)] for k, v in (board.get("cues") or {}).items() if v],
    }

def accent(board):
    for c in board.get("palette", []):
        h = norm_hex(c.get("hex"))
        if h and (c.get("role") or "").lower() in ("primary", "accent") and contrast_white(h) >= 4.5:
            return h
    return "#55555D"

def card_parts(board, base, page_id):
    _, _, bw = grid(board)
    common = {"pageId": page_id, "BW": bw, "gap": GAP, "accent": accent(board)}
    parts, cur = [], []
    def size(secs): return len(js(dict(common, sections=secs), CARDS))
    for s in cards(board, base):
        payload = {"kicker": f"{s['index']:02d}", "name": s["name"], "why": s["why"],
                   "items": [{k: v for k, v in it.items() if k not in ("file", "crop")} for it in s["items"]]}
        if cur and size(cur + [payload]) > MAX_SCRIPT:
            parts.append(cur); cur = []
        cur.append(payload)
    if cur: parts.append(cur)
    return [dict(common, sections=p) for p in parts]


def collage_data(board, base, tokens, page_id=None):
    """Payload for the COLLAGE script: the wide collage layout at poster scale, plus footer and key."""
    import collage  # imported here: collage.py imports this module
    rects, W, H = collage.board_layout(board, base, "wide")
    k = 1.2
    items = {it["ref"]: it for s in cards(board, base) for it in s["items"]}
    tiles = []
    for r in rects:
        it = items.get(f"R{r['n']:02d}", {})
        tiles.append({"id": it.get("id", r["id"]), "ref": f"R{r['n']:02d}", "title": it.get("title", ""), "url": it.get("url", ""),
                      "img": bool(it.get("img")), "x": round(r["x"] * k, 1), "y": round(r["y"] * k, 1),
                      "w": round(r["w"] * k, 1), "h": round(r["h"] * k, 1)})
    d = setup_data(board, tokens)
    sub = " · ".join(x for x in [PLATFORMS.get(board.get("platform"), board.get("platform") or ""), f"{len(rects)} references",
                                 date_label(board.get("created"))] if x)
    return {"pageId": page_id, "pageName": "Collage · " + (board.get("title") or "Moodboard"), "title": board.get("title") or "Moodboard",
            "W": round(W * k), "H": round(H * k), "tiles": tiles, "sub": sub,
            "palette": [{"hex": c["hex"], "var": c["var"]} for c in d["palette"]],
            "key": [[ref, f'{it["title"]} · {it["src"]}', it["url"]] for ref, it in items.items()]}


def post_images(files, uploads_path, method="POST", limit=10 * 1024 * 1024):
    """Send each {id: image path, or (type, function that returns the bytes)} to its upload URL from uploads_path, then delete that file.

    When some fail, the file keeps only those: upload URLs are single-use, so they need new ones."""
    with open(uploads_path, encoding="utf-8") as f:
        pairs = json.load(f)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from fetch_images import ssl_context
    ctx, ok, failed, left = ssl_context(), 0, [], []
    for p in pairs:
        pid, path = str(p.get("id")), files.get(str(p.get("id")))
        url = str(p.get("url") or "")
        if not path or not url.startswith("https://"):
            failed.append(f"{pid}: no local image or bad URL"); left.append(p); continue
        if isinstance(path, tuple): kind, data = path[0], path[1]()
        else:
            kind = mime(path)
            with open(path, "rb") as f: data = f.read()
        if len(data) > limit:
            failed.append(f"{pid}: over the {limit // 1000000} MB limit"); left.append(p); continue
        req = urllib.request.Request(url, data=data, method=method,
                                     headers={"Content-Type": kind or "application/octet-stream", "User-Agent": "magpie-moodboard/0.4"})
        try:
            with urllib.request.urlopen(req, timeout=60, context=ctx) as r:
                r.read(); ok += 1
        except (urllib.error.URLError, OSError) as e:
            failed.append(f"{pid}: {e}"); left.append(p)
    if not failed:
        os.remove(uploads_path)  # upload URLs are single-use; do not leave them on disk
    else:
        with open(uploads_path, "w", encoding="utf-8") as f: json.dump(left, f)
    print(json.dumps({"uploaded": ok, "failed": failed}, ensure_ascii=False))
    return 0 if not failed else 1


def upload(board_path, uploads_path):
    board, base, _ = load(board_path)
    return post_images({c["id"]: c["file"] for s in cards(board, base) for c in s["items"] if c.get("img")}, uploads_path)


def main(argv):
    args = argv[1:]
    page_id = None
    if "--page-id" in args:
        i = args.index("--page-id"); page_id = args[i + 1] if i + 1 < len(args) else ""; del args[i:i + 2]
        if not re.fullmatch(r"\d+:\d+", page_id or ""):
            print("error: --page-id must look like 12:34 (the pageId returned by the setup script)", file=sys.stderr); return 2
    if len(args) < 2 or args[0] not in ("plan", "script", "upload"):
        print(__doc__, file=sys.stderr); return 2
    cmd, board_path = args[0], args[1]
    if cmd == "upload":
        if len(args) < 3: print(__doc__, file=sys.stderr); return 2
        return upload(board_path, args[2])
    board, base, tokens = load(board_path)
    if cmd == "plan":
        secs = cards(board, base)
        items = [c for s in secs for c in s["items"]]
        bp, cw, bw = grid(board)
        print(json.dumps({
            "pageName": setup_data(board, tokens)["pageName"], "platform": bp, "boardWidth": bw,
            "clusters": len(secs), "cards": len(items), "images": sum(1 for c in items if c.get("img")),
            "noImage": [c["id"] for c in items if not c.get("img")],
            "cardParts": len(card_parts(board, base, "0:0")),
            "collageImages": sum(1 for t in collage_data(board, base, tokens)["tiles"] if t["img"]),
        }, ensure_ascii=False, indent=1))
        return 0
    what = args[2] if len(args) > 2 else ""
    if what == "setup":
        print(js(setup_data(board, tokens), SETUP)); return 0
    if what == "collage":
        print(js(collage_data(board, base, tokens, page_id), COLLAGE)); return 0
    if not page_id:
        print("error: --page-id is required for cards and finish", file=sys.stderr); return 2
    if what == "cards":
        parts = card_parts(board, base, page_id)
        try:
            n = int(args[3])
            assert 1 <= n <= len(parts)
        except (IndexError, ValueError, AssertionError):
            print(f"error: part must be 1..{len(parts)}", file=sys.stderr); return 2
        print(js(parts[n - 1], CARDS)); return 0
    if what == "finish":
        crops = [[c["id"], c["crop"]] for s in cards(board, base) for c in s["items"] if c.get("crop")]
        print(js({"pageId": page_id, "crops": crops}, FINISH, lib=False)); return 0
    print(__doc__, file=sys.stderr); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
