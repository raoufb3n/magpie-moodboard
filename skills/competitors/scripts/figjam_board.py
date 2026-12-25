#!/usr/bin/env python3
"""Turn a competitor analysis.json into FigJam scripts for the Figma MCP's `use_figma`, and upload its screens.

Usage:
  figjam_board.py plan   <analysis.json>                             summary: parts, images (prints JSON)
  figjam_board.py script <analysis.json> start                       JS: heading, opportunities, journey
  figjam_board.py script <analysis.json> patterns --after <nodeId>   JS: the pattern table
  figjam_board.py script <analysis.json> findings <n> --after <nodeId>  JS: sticky notes, part n (1-based)
  figjam_board.py script <analysis.json> finish --in <journeyId>     JS: top-crop tall screens, report missing ones
  figjam_board.py upload <analysis.json> <uploads.json>              POST each screen to its upload URL, then delete the file

Every script except finish returns `lastId`: pass it as --after to the next one, so each section lands below the last.
The `lastId` of the start script is the Journey section: pass that one to finish as --in.
uploads.json is a list of {"id": "<screen id>", "url": "<upload URL from upload_assets>"}.
Each script prints JavaScript to pass to `use_figma` exactly as printed. Stdlib only.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "moodboard", "scripts")]
from figma_board import MAX_SCRIPT, js, post_images
from render_analysis import EVIDENCE, KIND, SEEN, VERDICT, check, safe_url, screen_id, screen_shape, shown

PHONE_W, WEB_W = 300, 640
NOTES = 12       # sticky notes per script


def screens(a, base):
    """The screens with a size on the board. `keep` is the share of the image height that shows."""
    out = []
    for s in a.get("screens", []):
        show, keep = shown(s, base)
        w = WEB_W if screen_shape(s, base)[1] else PHONE_W
        path = os.path.join(base, s["local_path"]) if s.get("local_path") else ""
        out.append({"id": screen_id(s), "c": s["competitor"], "s": s["step"], "w": w, "h": round(w * show), "keep": round(keep, 4),
                    "file": path if os.path.isfile(path) else "", "url": safe_url(s.get("source_url")),
                    "marks": [[m["ref"], float(m["x"]), round(float(m["y"]) / keep, 2)] for m in s.get("marks", [])]})
    return out


def start_data(a, base):
    names = [c["name"] for c in a["competitors"]]
    return {"title": a["title"], "summary": a.get("summary") or "",
            "meta": " · ".join(x for x in (", ".join(names), a.get("created"), "Sample data, not real apps" if a.get("sample") else "") if x),
            "opps": [[o["title"], o.get("how") or "", ", ".join(o.get("from", []))] for o in a.get("opportunities", [])],
            "steps": a["steps"], "comps": [[c["id"], c["name"], c.get("note") or ""] for c in a["competitors"]],
            "screens": [{k: v for k, v in s.items() if k not in ("file", "keep")} | {"img": bool(s["file"])} for s in screens(a, base)],
            "kinds": {f["ref"]: f["kind"] for f in a.get("findings", [])}}


def pattern_data(a):
    return {"head": ["Pattern"] + [c["name"] for c in a["competitors"]] + ["What it means"],
            "rows": [{"name": p["name"], "note": p.get("note") or "", "verdict": VERDICT[p.get("verdict", "standard")],
                      "seen": [[k, SEEN[k]] for k in (p.get("seen", {}).get(c["id"], "unknown") for c in a["competitors"])]}
                     for p in a.get("patterns", [])]}


def finding_parts(a):
    rank = {"high": 0, "medium": 1, "low": 2}
    parts = []
    for c in a["competitors"]:
        fs = sorted((f for f in a.get("findings", []) if f["competitor"] == c["id"]),
                    key=lambda f: (f["kind"] != "weak", rank.get(f.get("severity"), 3)))
        for i in range(0, len(fs), NOTES):
            parts.append({"name": c["name"] + (" (continued)" if i else ""), "notes": [
                {"kind": f["kind"], "tag": f"{f['ref']} · {KIND[f['kind']][0]}" + (f", {f['severity']} impact" if f.get("severity") else ""),
                 "title": f["title"], "why": f.get("why") or "",
                 "ev": [[f"{EVIDENCE[x['type']]}: {x['label']}", safe_url(x.get("url"))] for x in f["evidence"]]}
                for f in fs[i:i + NOTES]]})
    return parts


LIB = r"""
const FS={m:'Medium',b:'Bold'};for(const k in FS)await figma.loadFontAsync({family:'Inter',style:FS[k]});
const C=h=>({r:parseInt(h.slice(1,3),16)/255,g:parseInt(h.slice(3,5),16)/255,b:parseInt(h.slice(5,7),16)/255});
const P=h=>[{type:'SOLID',color:C(h)}];const INK='#1E1E1E',PAD=80;const ids=[];
function link(t,a,b,url){t.setRangeHyperlink(a,b,{type:'URL',value:url});t.setRangeTextDecoration(a,b,'UNDERLINE');}
function T(p,s,x,y,o={}){const t=figma.createText();t.fontName={family:'Inter',style:FS[o.w||'m']};t.characters=String(s);t.fontSize=o.size||16;t.fills=P(INK);
 if(o.width){t.textAutoResize='HEIGHT';t.resize(o.width,Math.max(1,t.height));}p.appendChild(t);t.x=x;t.y=y;
 if(o.url)link(t,0,t.characters.length,o.url);if(p.type==='PAGE')ids.push(t.id);return t;}
function S(name,fill,x,y){const s=figma.createSection();figma.currentPage.appendChild(s);s.name=name;s.fills=P(fill);s.x=x;s.y=y;ids.push(s.id);return s;}
function fit(s,min){let w=0,h=0;for(const n of s.children){w=Math.max(w,n.x+n.width);h=Math.max(h,n.y+n.height);}s.resize(Math.max(w+PAD,min||0),h+PAD);return s;}
async function below(id){const n=await figma.getNodeByIdAsync(id);if(!n||n.type!=='SECTION')throw new Error('Section '+id+' not found');return{x:n.x,y:n.y+n.height+120,w:n.width};}
"""

START = r"""
const old=figma.currentPage.children;let X=0,Y=0;if(old.length){X=Math.max(...old.map(n=>n.x+n.width))+400;Y=Math.min(...old.map(n=>n.y));}
const colW=D.steps.map((_,i)=>Math.max(__PHONE__,...D.screens.filter(s=>s.s===i).map(s=>s.w)));
const nameW=280,gap=64,W=Math.max(1500,PAD*2+nameW+colW.reduce((a,w)=>a+w+gap,0));
let y=Y;const h1=T(figma.currentPage,D.title,X,y,{size:64,w:'b',width:Math.min(W,1400)});y+=h1.height+24;
if(D.summary){const t=T(figma.currentPage,D.summary,X,y,{size:24,width:Math.min(W,1100)});y+=t.height+24;}
const m=T(figma.currentPage,D.meta,X,y);y+=m.height+80;
if(D.opps.length){const s=S('Where you can win','#EBFFEE',X,y);T(s,'Where you can win',PAD,PAD,{size:40,w:'b'});
 const n=Math.min(D.opps.length,3),w=(W-PAD*2-gap*(n-1))/n;let oy=PAD+88,row=0;
 D.opps.forEach((o,i)=>{const x=PAD+(i%n)*(w+gap);if(i&&i%n===0){oy+=row+56;row=0;}
  const a=T(s,(i+1)+'. '+o[0],x,oy,{size:24,w:'b',width:w}),b=T(s,o[1]||' ',x,oy+a.height+12,{size:24,width:w});let h=a.height+12+b.height;
  if(o[2]){const c=T(s,'Because of '+o[2],x,oy+h+16,{width:w});h+=16+c.height;}row=Math.max(row,h);});
 fit(s,W);y+=s.height+120;}
const j=S('Journey','#FFFFFF',X,y);T(j,'The journey, side by side',PAD,PAD,{size:40,w:'b'});
let x=PAD+nameW;const xs=colW.map(w=>{const v=x;x+=w+gap;return v;});let ry=PAD+88;
const hs=D.steps.map((st,i)=>T(j,(i+1)+'. '+st,xs[i],ry,{size:24,w:'b',width:colW[i]}).height);ry+=Math.max(...hs)+32;
const images=[];
for(const c of D.comps){let rh=0;const a=T(j,c[1],PAD,ry,{size:24,w:'b',width:nameW-40});if(c[2])T(j,c[2],PAD,ry+a.height+8,{width:nameW-40});rh=a.height+60;
 D.steps.forEach((_,i)=>{const s=D.screens.find(q=>q.c===c[0]&&q.s===i);
  if(!s){T(j,'No screen found for this step',xs[i],ry,{width:colW[i]});return;}
  const r=figma.createRectangle();j.appendChild(r);r.name='img:'+s.id;r.resize(s.w,s.h);r.x=xs[i];r.y=ry;r.cornerRadius=s.w<400?24:12;r.fills=P('#D9D9D9');r.strokes=P('#B3B3B3');r.strokeWeight=1;
  if(s.img)images.push([s.id,r.id]);let h=s.h;
  if(s.url){const l=T(j,'See the source',xs[i],ry+h+12,{url:s.url});h+=12+l.height;}rh=Math.max(rh,h);
  for(const[ref,mx,my]of s.marks){const weak=D.kinds[ref]==='weak',e=figma.createShapeWithText();e.shapeType='ELLIPSE';e.text.characters=ref;e.resize(48,48);e.text.fontSize=16;
   e.fills=P(weak?'#F24822':'#66D575');e.strokes=P('#FFFFFF');e.text.fills=P(weak?'#FFFFFF':INK);j.appendChild(e);
   e.x=xs[i]+s.w*mx/100-24;e.y=ry+Math.min(s.h-48,Math.max(0,s.h*my/100-24));}});
 ry+=rh+72;}
fit(j,W);
return{lastId:j.id,pageId:figma.currentPage.id,images,createdNodeIds:ids};
""".replace("__PHONE__", str(PHONE_W))

PATTERNS = r"""
const at=await below(D.after),s=S('Patterns','#F5FBFF',at.x,at.y);T(s,'Shared patterns and gaps',PAD,PAD,{size:40,w:'b'});
const t=figma.createTable(D.rows.length+1,D.head.length);s.appendChild(t);t.x=PAD;t.y=PAD+88;t.name='Patterns';
await figma.loadFontAsync(t.cellAt(0,0).text.fontName);
const n=D.head.length-2,end=240,room=at.w-PAD*2-end,mid=Math.min(320,Math.max(180,(room-560)/n)),first=Math.max(420,room-mid*n);
D.head.forEach((h,c)=>{t.resizeColumn(c,c===0?first:c===D.head.length-1?end:mid);put(0,c,h,'#1E1E1E','#FFFFFF');});
function put(r,c,v,bg,fg){const k=t.cellAt(r,c);if(bg)k.fills=P(bg);k.text.characters=v;k.text.fills=P(fg||INK);}
const tint={yes:'#CDF4D3',partial:'#FFECBD',no:'#FFC7C2'};
D.rows.forEach((p,i)=>{put(i+1,0,p.name+(p.note?'\n'+p.note:''));t.cellAt(i+1,0).text.setRangeFontName(0,p.name.length,{family:'Inter',style:'Bold'});p.seen.forEach((q,c)=>put(i+1,c+1,q[1],tint[q[0]]));put(i+1,D.head.length-1,p.verdict);});
fit(s,at.w);return{lastId:s.id,createdNodeIds:ids};
"""

FINDINGS = r"""
const at=await below(D.after),s=S('Findings: '+D.name,'#F9F9F9',at.x,at.y);T(s,D.name,PAD,PAD,{size:40,w:'b'});
let x=PAD,y=PAD+88,row=0;
for(const f of D.notes){const n=figma.createSticky();s.appendChild(n);n.isWideWidth=true;n.authorVisible=false;await figma.loadFontAsync(n.text.fontName);
 let txt=f.tag+'\n'+f.title+(f.why?'\n\n'+f.why:'')+'\n';const links=[];for(const[l,u]of f.ev){txt+='\n';if(u)links.push([txt.length,txt.length+l.length,u]);txt+=l;}
 n.text.characters=txt;n.text.fontSize=16;const a=f.tag.length+1;n.text.setRangeFontName(a,a+f.title.length,{family:'Inter',style:'Bold'});
 for(const[p,q,u]of links)link(n.text,p,q,u);
 n.fills=P(f.kind==='weak'?'#FFB8A8':'#B3EFBD');
 if(x>PAD&&x+n.width>at.w-PAD){x=PAD;y+=row+48;row=0;}n.x=x;n.y=y;x+=n.width+48;row=Math.max(row,n.height);}
fit(s,at.w);return{lastId:s.id,createdNodeIds:ids};
"""

FINISH = r"""
const sec=await figma.getNodeByIdAsync(D.journey);if(!sec||sec.type!=='SECTION')throw new Error('Section '+D.journey+' not found');
const crop=new Map(D.crops),want=new Set(D.ids),missing=[],mutatedNodeIds=[];let withImage=0;
for(const r of sec.findAllWithCriteria({types:['RECTANGLE']})){if(!r.name.startsWith('img:'))continue;const id=r.name.slice(4);if(!want.has(id))continue;
 const img=Array.isArray(r.fills)?r.fills.find(p=>p.type==='IMAGE'):null;if(!img){missing.push(id);continue;}withImage++;
 const k=crop.get(id);if(k){r.fills=[Object.assign({},img,{scaleMode:'CROP',imageTransform:[[1,0,0],[0,k,0]]})];mutatedNodeIds.push(r.id);}}
return{withImage,missing,mutatedNodeIds};
"""


def main(argv):
    args, after = argv[1:], None
    for flag in ("--after", "--in"):
        if flag in args:
            i = args.index(flag); after = args[i + 1] if i + 1 < len(args) else ""; del args[i:i + 2]
            if not re.fullmatch(r"\d+:\d+", after):
                print(f"error: {flag} must look like 12:34 (a lastId returned by an earlier script)", file=sys.stderr); return 2
    if len(args) < 2 or args[0] not in ("plan", "script", "upload") or (args[0] != "plan" and len(args) < 3):
        print(__doc__, file=sys.stderr); return 2
    with open(args[1], encoding="utf-8") as f: a = json.load(f)
    base = os.path.dirname(os.path.abspath(args[1]))
    bad = check(a)
    if bad:
        print("error: " + "; ".join(bad), file=sys.stderr); return 1
    shots, parts = screens(a, base), finding_parts(a)
    if args[0] == "upload":
        return post_images({s["id"]: s["file"] for s in shots if s["file"]}, args[2])
    if args[0] == "plan":
        print(json.dumps({"fileName": "Competitor analysis · " + a["title"], "images": sum(1 for s in shots if s["file"]),
                          "noImage": [s["id"] for s in shots if not s["file"]], "patterns": len(a.get("patterns", [])),
                          "findingParts": len(parts)}, ensure_ascii=False, indent=1)); return 0
    what = args[2]
    if what in ("patterns", "findings", "finish") and not after:
        print(f"error: {what} needs {'--in' if what == 'finish' else '--after'} <lastId>", file=sys.stderr); return 2
    if what == "start": code = js(start_data(a, base), LIB + START, lib=False)
    elif what == "patterns": code = js(pattern_data(a) | {"after": after}, LIB + PATTERNS, lib=False)
    elif what == "findings":
        n = int(args[3]) if len(args) > 3 and args[3].isdigit() else 0
        if not 1 <= n <= len(parts):
            print(f"error: part must be 1..{len(parts)}", file=sys.stderr); return 2
        code = js(parts[n - 1] | {"after": after}, LIB + FINDINGS, lib=False)
    elif what == "finish":
        code = js({"journey": after, "ids": [s["id"] for s in shots if s["file"]], "crops": [[s["id"], s["keep"]] for s in shots if s["keep"] < 1]}, FINISH, lib=False)
    else:
        print(__doc__, file=sys.stderr); return 2
    if len(code) > MAX_SCRIPT:
        print(f"error: the {what} script is {len(code)} characters, over the {MAX_SCRIPT} limit. Shorten the texts or split the analysis.", file=sys.stderr); return 1
    print(code); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
