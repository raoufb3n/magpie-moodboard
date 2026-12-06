# Figma board

The Figma board has its own layout, built for a canvas rather than a scrolling page:

- **One page** named `Moodboard · <title>`, on a neutral grey canvas. In an existing file it is always a new page (a
  number is added if the name is taken); existing pages are never touched. In a new file the empty first page is used.
- **Section `00 · Direction`**: a cover (title, brief, thesis, keywords, contents, source counts, assumptions), a
  palette whose swatches are bound to local variables in a collection named `Moodboard / <title>` (the `color/<role>`
  colors plus radius, spacing and font-size numbers from `tokens.json`), typography with a scale specimen, then the
  cues, patterns and avoid lists.
- **One Section per cluster** (`01 · Onboarding`, ...): a heading and the "why" line above a wrapping grid of numbered
  reference cards (`R01`...). Each card holds the image, source and type chips, the title, a "Borrow" box with the
  take, the caption and a link back to the source. Phone screens are 320px cards and websites 560px cards; tall images
  are top-cropped.

## Requirements

- The official Figma connector, with the tools `use_figma` and `create_new_file`. Find them with ToolSearch
  (`use_figma`). The full tool names differ between the claude.ai connector, the Figma plugin and a user's own entry.
- A design file (`figma.com/design/...`). FigJam and Slides links are refused: ask for a design file instead.
- Before the first `use_figma` call, load the `figma-use` skill (or read the `skill://figma/figma-use/SKILL.md`
  resource) if it exists, and pass `skillNames: "figma-use"` on every `use_figma` call.

## How each script is put together

Every `use_figma` call sends one script made of four parts, in this order, each copied exactly:

1. **Data lines**, written fresh for each call (shown under each step below).
2. **Model**: the block under "Model" below.
3. **Library**: the block under "Library" below.
4. **The step's block**: "Direction" or "Cluster".

`BOARD` is the full contents of `board.json` and `TOKENS` the full contents of `tokens.json` (`{}` if there is none),
pasted as JSON. Do not edit, shorten or reformat the blocks, and do not hand-write other board code.

## Steps

1. **File.**
   - **New file:** load the `figma-create-new-file` skill if it exists, then call `whoami`. Use the only plan's `key`;
     if there are several, ask which team. Then call `create_new_file` with `fileName` "Moodboard · <title>" and
     `editorType` "design".
   - **Existing file:** take the file key from the link the user gave (`figma.com/design/<fileKey>/...`).

   If the connector has `create_session`, call it with the file key and a short description, and pass its
   `sessionId` on every later Figma call.
2. **Direction.** Data lines:
   `const BOARD=<board.json>;` and `const TOKENS=<tokens.json or {}>;`, then Model, Library and the Direction block.
   It returns `pageId` and `clusters`. If it reports `variableError`, carry on: the swatches still show, just not bound
   to variables. Mention this in the report.
3. **Clusters.** For each cluster `n` from 1 to `clusters`, one call with the data lines
   `const BOARD=<board.json>;`, `const PAGE_ID="<pageId>";` and `const CLUSTER=<n>;`, then Model, Library and the
   Cluster block. Each call returns `cards`, `withImage` and `missing`.
4. **Images.** Figma fetches each image from its `image_url` while the card is made. Items in `missing` keep a grey
   placeholder and their source link. If an image is missing because the link expired, say so; do not try other
   routes to the image.
5. **Check.** Take one `get_screenshot` of the direction section and one of the largest cluster section. If text is
   clipped or anything overlaps, fix only those nodes with a small `use_figma` script.
6. **Report.** The file link with `node-id` set to the page, whether it went into a new or an existing file, the
   number of cards and how many have images, and any `missing` items or `variableError`. Add one line saying the board
   is private working material, so the file should not be shared publicly.

If a `use_figma` call fails, obey its `safeToRetryWithoutCanvasRead`. If the Figma connector is unavailable or keeps
failing, say so, keep `board.html` as the deliverable, and offer to retry. Never claim a Figma board that was not built.

## Model

```js
const SOURCES={mobbin:'Mobbin',refero:'Refero',lazyweb:'Lazyweb',awwwards:'Awwwards',user:'Your find'};
const CHIPS={mobbin:['#ECEEFF','#3A3FD4'],refero:['#FFF0E3','#A9500C'],lazyweb:['#E5F6EC','#13774A'],awwwards:['#EDEDED','#1F1F1F'],user:['#F3ECFF','#6A2FBE']};
const TYPES={screen:'Screen',flow:'Flow',section:'Section',style:'Style'};
const PLATS={ios:'iOS',web:'Web',android:'Android'};
const LAY={ios:[320,6,3,2.3,2.1667],web:[560,3,2,0.8,0.625]};const GAP=24;
const arr=x=>Array.isArray(x)?x:[];const obj=x=>x&&typeof x==='object'&&!Array.isArray(x)?x:{};
const SECS=arr(BOARD.sections).map(obj);
const BP=BOARD.platform==='web'?'web':'ios';
const itemPlat=it=>it.source==='awwwards'?'web':((it.platform||BOARD.platform)==='web'?'web':'ios');
const COLS=Math.max(LAY[BP][2],Math.min(LAY[BP][1],Math.max(1,...SECS.map(s=>arr(s.items).length))));
const BW=COLS*LAY[BP][0]+(COLS-1)*GAP;
const cardW=it=>{const ip=itemPlat(it);if(ip===BP)return LAY[BP][0];return BP==='ios'?2*LAY.ios[0]+GAP:Math.floor((LAY.web[0]-GAP)/2);};
const normHex=h=>{const m=/^#?([0-9a-f]{3}|[0-9a-f]{6}|[0-9a-f]{8})$/i.exec(String(h||'').trim());if(!m)return null;let v=m[1];if(v.length===3)v=v.replace(/./g,'$&$&');return '#'+v.slice(0,6).toUpperCase();};
const varName=s=>String(s).replace(/[^A-Za-z0-9 _-]+/g,'').trim().replace(/ /g,'-').toLowerCase()||'color';
const safeUrl=u=>typeof u==='string'&&/^https:\/\//.test(u)?u:'';
```

## Library

```js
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
 const s=figma.createSection();s.name=name;pg.appendChild(s);s.x=0;s.y=y===null?0:y+200;s.appendChild(content);content.x=80;content.y=80;
 s.resizeWithoutConstraints(content.width+160,content.height+160);s.fills=[P(K.sec)];return s;}
```

## Direction

```js
const DIR=obj(BOARD.direction),TY=obj(BOARD.typography),TK=obj(TOKENS);const title=BOARD.title||'Moodboard';
const MONTHS='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
const dm=/^(\d{4})-(\d{2})-(\d{2})$/.exec(String(BOARD.created||''));const date=dm?(+dm[3])+' '+MONTHS[+dm[2]-1]+' '+dm[1]:String(BOARD.created||'');
const nItems=SECS.reduce((a,s)=>a+arr(s.items).length,0);
const PAL=[],seenV=new Set();
for(const c0 of arr(BOARD.palette)){const c=obj(c0),h=normHex(c.hex);if(!h)continue;let v='color/'+varName(c.role||c.name),b=v,k=2;while(seenV.has(v))v=b+'-'+(k++);seenV.add(v);
 PAL.push({var:v,hex:h,name:c.name||c.role||h,role:c.role||'',approx:!!c.approximate});}
const NUMS=[];for(const[g,sc]of[['radius','CORNER_RADIUS'],['space','GAP'],['fontSize','FONT_SIZE']])for(const[k,v]of Object.entries(obj(TK[g])))if(typeof v==='number'&&v>=0&&v<10000)NUMS.push([g+'/'+varName(k),v,sc]);
let SCALE=(String(TY.scale||'').match(/\d+/g)||[]).map(Number);if(!SCALE.length)SCALE=Object.values(obj(TK.fontSize)).filter(v=>typeof v==='number');
SCALE=[...new Set(SCALE.filter(z=>z>=8&&z<=72))].sort((a,b)=>b-a).slice(0,7);
const hf=obj(TK.font).heading;const SPEC_FONT=typeof hf==='string'&&/^[A-Za-z0-9 ]{2,40}$/.test(hf)&&!/\b(serif|sans|choose|grotesk|mono)\b/i.test(hf)?hf:null;
const COUNTS={};for(const s of SECS)for(const it0 of arr(s.items)){const it=obj(it0),k=SOURCES[it.source]?it.source:'user';COUNTS[k]=(COUNTS[k]||0)+1;}
const created=[];let page=null;const root=figma.root;
if(root.children.length===1&&figma.currentPage.children.length===0)page=figma.currentPage;else page=figma.createPage();
const pageName='Moodboard · '+title;const taken=new Set(root.children.filter(p=>p!==page).map(p=>p.name));let pn=pageName,i=2;while(taken.has(pn))pn=pageName+' ('+(i++)+')';
page.name=pn;await figma.setCurrentPageAsync(page);page.backgrounds=[P(K.canvas)];
const vars={};let collection=null,varError=null;
try{const colName='Moodboard / '+title;const have=new Set((await figma.variables.getLocalVariableCollectionsAsync()).map(c=>c.name));let cn=colName,j=2;while(have.has(cn))cn=colName+' '+(j++);
 const col=figma.variables.createVariableCollection(cn);const m=col.modes[0].modeId;col.renameMode(m,'Value');collection=col.id;
 for(const c of PAL){const v=figma.variables.createVariable(c.var,col,'COLOR');v.setValueForMode(m,C(c.hex));v.scopes=['ALL_FILLS','STROKE_COLOR'];vars[c.var]=v;}
 for(const[n,val,sc]of NUMS){const v=figma.variables.createVariable(n,col,'FLOAT');v.setValueForMode(m,val);v.scopes=[sc];}}
catch(e){varError=String(e&&e.message||e);}
const W=BW,body=box('VERTICAL',{name:'Direction',gap:32,w:W});
const cover=box('HORIZONTAL',{name:'Cover',fill:K.card,pad:56,r:24,stroke:K.line,gap:64});kid(body,cover);
const left=box('VERTICAL',{gap:20,w:Math.round((W-112-64)*0.6)});cover.appendChild(left);
L(left,['Moodboard',PLATS[BOARD.platform]||BOARD.platform||'',nItems+' references',date].filter(Boolean).join('  ·  '));
T(left,title,{size:60,w:'b',lh:105,ls:-3});if(BOARD.brief)T(left,BOARD.brief,{size:18,color:K.muted,lh:150});
if(DIR.thesis){const th=box('VERTICAL',{gap:8,pad:[20,24],r:16,fill:K.soft});kid(left,th);L(th,'Thesis');T(th,DIR.thesis,{size:20,w:'m',lh:145});}
const right=box('VERTICAL',{gap:24});cover.appendChild(right);right.layoutSizingHorizontal='FILL';
if(BOARD.sparse_coverage){const s=box('VERTICAL',{gap:4,pad:[12,16],r:12,fill:'#FFF4E0'});kid(right,s);T(s,'Sparse coverage',{size:14,w:'s',color:'#8A4B00'});T(s,'Sources returned few on-topic references for part of this brief.',{size:13,color:'#8A4B00',lh:145});}
function group(t){const g=box('VERTICAL',{gap:10});kid(right,g);L(g,t);return g;}
if(arr(DIR.keywords).length){const g=group('Keywords');const r=box('HORIZONTAL',{gap:8,wrap:8});kid(g,r);for(const k of DIR.keywords)chip(r,String(k),'#EFEFF2',K.ink);}
{const g=group('Contents');SECS.forEach((s,n)=>{const r=box('HORIZONTAL',{gap:12});kid(g,r);T(r,String(n+1).padStart(2,'0'),{size:14,w:'s',color:K.faint});const t=T(r,s.name||('Cluster '+(n+1)),{size:14,w:'m'});t.layoutGrow=1;T(r,arr(s.items).length+' refs',{size:14,color:K.faint});});}
{const g=group('Sources');const r=box('HORIZONTAL',{gap:8,wrap:8});kid(g,r);for(const[k,n]of Object.entries(COUNTS))chip(r,SOURCES[k]+' · '+n,CHIPS[k][0],CHIPS[k][1]);}
if(arr(BOARD.assumptions).length){const g=group('Assumptions');bullets(g,BOARD.assumptions.map(String));}
const row2=box('HORIZONTAL',{gap:32});kid(body,row2);
const pal=card(row2,'Palette');if(PAL.some(c=>c.approx))T(pal,'Values marked ≈ are estimated from screenshots.',{size:13,color:K.faint});
const sw=box('HORIZONTAL',{gap:16,wrap:20});kid(pal,sw);
for(const c of PAL){const s=box('VERTICAL',{gap:4,w:150,name:c.var});sw.appendChild(s);const r=figma.createRectangle();r.name='Swatch';r.resize(150,96);r.cornerRadius=12;
 let paint=P(c.hex);if(vars[c.var])paint=figma.variables.setBoundVariableForPaint(paint,'color',vars[c.var]);r.fills=[paint];r.strokes=[{type:'SOLID',color:{r:0,g:0,b:0},opacity:0.08}];s.appendChild(r);
 T(s,c.name,{size:13,w:'s'});T(s,c.hex+(c.approx?'  ≈':''),{size:12,color:K.muted});if(c.role)T(s,c.role,{size:11,color:K.faint,ls:6,upper:true});}
const ty=card(row2,'Typography');
for(const k of['heading','body','notes'])if(TY[k]){const r=box('VERTICAL',{gap:4});kid(ty,r);L(r,k.charAt(0).toUpperCase()+k.slice(1));T(r,String(TY[k]),{size:14,lh:150});}
if(SCALE.length){let sf={family:FAM,style:FS.r},note='Specimen set in '+FAM+'.';
 if(SPEC_FONT){try{await figma.loadFontAsync({family:SPEC_FONT,style:'Regular'});sf={family:SPEC_FONT,style:'Regular'};note='Specimen set in '+SPEC_FONT+'.';}catch(e){note=SPEC_FONT+' is not available in Figma here, so the specimen uses '+FAM+'.';}}
 const sp=box('VERTICAL',{gap:10,pad:[20,24],r:16,fill:K.soft});kid(ty,sp);L(sp,'Scale');
 for(const z of SCALE){const r=box('HORIZONTAL',{gap:16});kid(sp,r);r.counterAxisAlignItems='BASELINE';const lab=T(r,String(z),{size:12,color:K.faint});lab.resize(28,lab.height);
  const t=T(r,'Quiet, trustworthy, clear',{size:z,font:sf});t.layoutGrow=1;t.textAutoResize='TRUNCATE';}
 T(sp,note,{size:12,color:K.faint});}
const row3=box('HORIZONTAL',{gap:32});kid(body,row3);
const CUES=Object.entries(obj(BOARD.cues)).filter(([k,v])=>v);
if(CUES.length){const c=card(row3,'Cues');for(const[k,v]of CUES){const r=box('VERTICAL',{gap:4});kid(c,r);L(r,k.charAt(0).toUpperCase()+k.slice(1));T(r,String(v),{size:14,lh:150});}}
if(arr(BOARD.patterns).length){const c=card(row3,'Patterns seen');bullets(c,BOARD.patterns.map(String));}
if(arr(DIR.avoid).length){const c=card(row3,'Avoid');bullets(c,DIR.avoid.map(String),'✕');}
if(!row3.children.length)row3.remove();
const sec=place(page,'00 · Direction',body);
return{pageId:page.id,pageName:page.name,clusters:SECS.length,directionSectionId:sec.id,variableCollectionId:collection,variables:Object.keys(vars).length+NUMS.length,variableError:varError};
```

## Cluster

```js
const page=await pageGet(PAGE_ID);const S=SECS[CLUSTER-1];if(!S)throw new Error('CLUSTER must be 1..'+SECS.length);
let n=0;for(let k=0;k<CLUSTER-1;k++)n+=arr(SECS[k].items).length;
let acc='#55555D';for(const c0 of arr(BOARD.palette)){const c=obj(c0),h=normHex(c.hex);if(!h||!['primary','accent'].includes(String(c.role||'').toLowerCase()))continue;
 const f=x=>{x=parseInt(h.substr(x,2),16)/255;return x<=0.03928?x/12.92:Math.pow((x+0.055)/1.055,2.4);};if(1.05/(0.2126*f(1)+0.7152*f(3)+0.0722*f(5)+0.05)>=4.5){acc=h;break;}}
const kicker=String(CLUSTER).padStart(2,'0'),name=S.name||('Cluster '+CLUSTER);
const wrap=box('VERTICAL',{name:name,gap:40,w:BW});const head=box('VERTICAL',{gap:12});kid(wrap,head);
L(head,kicker);T(head,name,{size:44,w:'b',ls:-2,lh:110});if(S.why)T(head,String(S.why),{size:17,color:K.muted,lh:150,width:Math.min(880,BW)});
const grid=box('HORIZONTAL',{gap:GAP,wrap:GAP,name:'References'});kid(wrap,grid);
const missing=[];let withImage=0;
for(const it0 of arr(S.items)){const it=obj(it0);n++;const ref='R'+String(n).padStart(2,'0'),w=cardW(it),iw=w-32,lay=LAY[itemPlat(it)];
 const src=SOURCES[it.source]?it.source:'user',tt=it.title||'Untitled',typ=TYPES[it.type]||'';
 const c=box('VERTICAL',{name:ref+' · '+tt,fill:K.card,pad:16,r:16,stroke:K.line,gap:12,w:w});grid.appendChild(c);
 const url=safeUrl(it.image_url);
 if(url){const r=figma.createRectangle();r.name='img:'+(it.id||ref);r.cornerRadius=10;r.fills=[P('#ECECEF')];c.appendChild(r);
  let h=Math.round(iw*lay[4]);
  try{const im=await figma.createImageAsync(url);const sz=await im.getSizeAsync();const full=Math.round(iw*sz.height/sz.width);h=Math.min(full,Math.round(iw*lay[3]));
   const fill={type:'IMAGE',imageHash:im.hash,scaleMode:'FILL'};
   if(h<full)Object.assign(fill,{scaleMode:'CROP',imageTransform:[[1,0,0],[0,+(h/full).toFixed(4),0]]});r.fills=[fill];withImage++;}
  catch(e){missing.push({id:it.id||ref,error:String(e&&e.message||e).slice(0,120)});}
  r.resize(iw,h);}
 const meta=box('HORIZONTAL',{gap:6});kid(c,meta);meta.counterAxisAlignItems='CENTER';chip(meta,SOURCES[src],CHIPS[src][0],CHIPS[src][1]);if(typ)chip(meta,typ,'#F1F1F3',K.muted);
 const rt=T(meta,ref,{size:12,w:'s',color:K.faint});rt.layoutGrow=1;rt.textAlignHorizontal='RIGHT';
 T(c,tt,{size:17,w:'s',lh:130});
 if(it.take){const tk=box('VERTICAL',{gap:4,pad:[10,12],r:10,fill:K.soft});kid(c,tk);L(tk,'Borrow',acc);T(tk,String(it.take),{size:14,w:'m',lh:145});}
 if(it.caption)T(c,String(it.caption),{size:13,color:K.muted,lh:150});
 const su=safeUrl(it.source_url);if(su)T(c,(src!=='user'?'Open on '+SOURCES[src]:'Open source')+' ↗',{size:13,w:'m',color:K.link,url:su});}
const s=place(page,kicker+' · '+name,wrap);
return{pageId:page.id,cluster:CLUSTER,of:SECS.length,sectionId:s.id,cards:arr(S.items).length,withImage,missing};
```
