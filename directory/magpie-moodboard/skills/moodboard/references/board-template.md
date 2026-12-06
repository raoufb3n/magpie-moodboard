# board.html template

`board.html` is this template with the board's data pasted in. The page draws everything itself from that data: the
theme from the palette, the palette band, the direction tabs, one grid per section, search, source filters,
favourites, the detail view and the RTL mirror. So every board looks the same, and the template is never edited.

## How to write board.html

1. Take the template below, from `<!doctype html>` to `</html>`, exactly as it is.
2. Replace `__BOARD_JSON__` (it appears once) with the full contents of `board.json`, as compact or indented JSON.
3. Inside that JSON, write every `<` as `\u003c`. This keeps a title or caption from closing the data block early.
   It is still valid JSON and the page reads it back as `<`.
4. Write the result to `moodboard/<slug>/board.html` with the Write tool. Change nothing else.

If the board shows "This board could not be read", the pasted data is not valid JSON: fix it in `board.json` and
write the page again.

Images load from each item's `image_url` (or `local_path`, for an image the user saved next to the board). A tile
whose image fails to load shows its source link instead, so expired Mobbin links do not break the board.

## Template

```html
<!doctype html>
<html lang="en" dir="ltr" data-theme="light">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Moodboard</title>
<style>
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
}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}*,*::before,*::after{animation:none!important;transition:none!important}}
</style></head>
<body>
<script type="application/json" id="board-data">__BOARD_JSON__</script>
<script>
(function(){
var D=document,R=D.documentElement,B={};
try{B=JSON.parse(D.getElementById('board-data').textContent)||{}}catch(e){D.body.textContent='This board could not be read: board-data is not valid JSON. '+e.message;return}
var SOURCES={mobbin:'Mobbin',refero:'Refero',lazyweb:'Lazyweb',awwwards:'Awwwards',user:'Your find'};
var TYPES={screen:'Screen',flow:'Flow',section:'Section',style:'Style'};
var PLATFORMS={ios:'iOS',web:'Web',android:'Android'};
var I={
 search:'<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
 heart:'<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/>',
 note:'<path d="M5 5h14v11H10l-5 4z"/>',
 mirror:'<path d="M12 3v18M8 7l-5 5 5 5zM16 7l5 5-5 5z"/>',
 theme:'<circle cx="12" cy="12" r="8"/><path d="M12 4a8 8 0 0 1 0 16z" fill="currentColor"/>',
 close:'<path d="M6 6l12 12M18 6 6 18"/>',
 prev:'<path d="m15 5-7 7 7 7"/>',
 next:'<path d="m9 5 7 7-7 7"/>',
 ext:'<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
 copy:'<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 0 1 2-2h8"/>'};
function icon(n,c){return '<svg class="i '+(c||'')+'" viewBox="0 0 24 24" aria-hidden="true">'+I[n]+'</svg>'}
function e(x){return String(x==null?'':x).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function arr(x){return Array.isArray(x)?x:[]}
function obj(x){return x&&typeof x==='object'&&!Array.isArray(x)?x:{}}
function sentence(k){k=String(k).replace(/[_-]/g,' ').trim();return k.charAt(0).toUpperCase()+k.slice(1)}
function slug(s){return String(s).toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'')||'color'}
function safeUrl(u){return typeof u==='string'&&/^https?:\/\//.test(u)?u:''}
function safePath(p){return typeof p==='string'&&/^[\w./-]+$/.test(p)&&p.indexOf('..')<0&&p.charAt(0)!=='/'?p:''}

/* colour */
function normHex(h){var m=/^#([0-9a-f]{3}|[0-9a-f]{6}|[0-9a-f]{8})$/i.exec(String(h||'').trim());if(!m)return null;var v=m[1];if(v.length===3)v=v.replace(/./g,'$&$&');return '#'+v.slice(0,6).toLowerCase()}
function lum(h){var f=function(c){c=parseInt(h.substr(c,2),16)/255;return c<=0.03928?c/12.92:Math.pow((c+0.055)/1.055,2.4)};return 0.2126*f(1)+0.7152*f(3)+0.0722*f(5)}
function contrast(a,b){var x=lum(a),y=lum(b);return (Math.max(x,y)+0.05)/(Math.min(x,y)+0.05)}
var INK='#101214',PAPER='#f5f6f7';
function onColor(bg){return contrast(bg,PAPER)>=contrast(bg,INK)?PAPER:INK}
var pal=arr(B.palette),M={};
pal.forEach(function(c){var hx=normHex(c&&c.hex);if(!hx)return;[c.role,c.name].forEach(function(k){if(k){k=String(k).toLowerCase().trim();if(!(k in M))M[k]=hx}})});
function pickAccent(bg,fg){var ks=['primary','accent','primary-alt','brand','secondary'];for(var i=0;i<ks.length;i++){if(M[ks[i]]&&contrast(M[ks[i]],bg)>=3)return M[ks[i]]}return fg}
function vars(bg,fg,s,a){return '--bg:'+bg+';--fg:'+fg+';--surface:'+s+';--acc:'+a+';--on-acc:'+onColor(a)}
var THEMES=[],css='',bg=M.background||M.bg;
if(bg){var fg=M.text||M.foreground;if(!fg||contrast(bg,fg)<4.5)fg=lum(bg)>0.4?INK:PAPER;
 css+=':root[data-theme=board]{'+vars(bg,fg,M.surface||M.card||bg,pickAccent(bg,fg))+';color-scheme:'+(lum(bg)>0.4?'light':'dark')+'}';THEMES.push('board')}
[['light','#f3f4f6','#14171a','#ffffff'],['dark','#0e1012','#eceef0','#17191c']].forEach(function(t){css+=':root[data-theme='+t[0]+']{'+vars(t[1],t[2],t[3],pickAccent(t[1],t[2]))+';color-scheme:'+t[0]+'}';THEMES.push(t[0])});
var st0=D.createElement('style');st0.textContent=css;D.head.appendChild(st0);

/* page pieces */
var dir=obj(B.direction),title=B.title||'Moodboard',sections=arr(B.sections);
var KEY='moodboard:'+(B.slug||title);
var t0=null;try{t0=(JSON.parse(localStorage.getItem(KEY))||{}).theme}catch(x){}
if(THEMES.indexOf(t0)<0){t0=THEMES[0];if(THEMES.indexOf('board')<0&&matchMedia('(prefers-color-scheme:dark)').matches)t0='dark'}
R.setAttribute('data-theme',t0);D.title=title;

function tile(it){it=obj(it);
 var src=safePath(it.local_path)||safeUrl(it.image_url),fb=safePath(it.local_path)?safeUrl(it.image_url):'';
 var tt=it.title||'Untitled',source=it.source||'ref',typ=it.type||'';
 var q=[tt,it.take,it.caption,SOURCES[source]||source,typ].filter(Boolean).join(' ').toLowerCase();
 var data='data-id="'+e(it.id||tt)+'" data-title="'+e(tt)+'" data-take="'+e(it.take)+'" data-cap="'+e(it.caption)+'" data-url="'+e(safeUrl(it.source_url))+'" data-source="'+e(source)+'" data-type="'+e(TYPES[typ]||typ)+'" data-platform="'+e(PLATFORMS[it.platform]||it.platform||'')+'" data-q="'+e(q)+'"';
 var face=src?'<img src="'+e(src)+'"'+(fb?' data-fb="'+e(fb)+'"':'')+' alt="'+e(tt)+'" loading="lazy" decoding="async" referrerpolicy="no-referrer">':'<span class="ph">'+e(TYPES[typ]||'Reference')+'</span>';
 return '<li class="tile" '+data+'><button class="shot" type="button" aria-label="Open '+e(tt)+'">'+face+'</button><button class="fav" type="button" aria-pressed="false" aria-label="Save: '+e(tt)+'">'+icon('heart')+'</button><h3>'+e(tt)+'</h3>'+(it.take?'<p class="note">'+e(it.take)+'</p>':'')+'</li>'}
function paletteHtml(){var cols=[];pal.forEach(function(c,n){c=obj(c);var hx=normHex(c.hex);if(!hx)return;var label=c.role||c.name||hx,extra='';
  if(c.name&&c.role)extra+='<span class="nm">'+e(c.name)+'</span>';var s=c.source||'';
  if(c.approximate)s=/^estimat/i.test(s)?s.charAt(0).toUpperCase()+s.slice(1):('Estimated. '+s).trim();if(s)extra+='<span class="sr">'+e(s)+'</span>';
  cols.push('<button type="button" class="col" style="--c:'+hx+';--t:'+onColor(hx)+';--i:'+n+'" data-hex="'+hx+'" data-var="'+e(slug(label))+'" aria-label="Copy '+e(label)+' '+hx+'"><span class="role">'+e(label)+'</span><span class="more">'+extra+'</span><span class="hex">'+hx+'</span></button>')});
 if(!cols.length)return '';
 return '<section class="blk" id="palette"><div class="sh"><h2>Palette</h2><p>Click a colour to copy its hex. Hover one to see where the value came from and whether it is an estimate.</p></div><div class="band">'+cols.join('')+'</div><p class="after"><button type="button" class="ghost" id="cssvars">'+icon('copy')+'<span>Copy as CSS variables</span></button></p></section>'}
function dl(d){return '<dl>'+Object.keys(d).filter(function(k){return d[k]}).map(function(k){return '<div><dt>'+e(sentence(k))+'</dt><dd>'+e(d[k])+'</dd></div>'}).join('')+'</dl>'}
function ul(l,c){return '<ul'+(c?' class="'+c+'"':'')+'>'+l.map(function(p){return '<li>'+e(p)+'</li>'}).join('')+'</ul>'}
function directionHtml(){var tabs=[],ty=obj(B.typography),cu=obj(B.cues);
 if(Object.keys(ty).length)tabs.push(['type','Type',dl(ty)]);
 if(Object.keys(cu).length)tabs.push(['feel','Shape and feel',dl(cu)]);
 if(arr(B.patterns).length)tabs.push(['patterns','Patterns seen',ul(B.patterns)]);
 if(arr(dir.avoid).length)tabs.push(['avoid','Avoid',ul(dir.avoid,'no')]);
 if(arr(B.assumptions).length)tabs.push(['assumptions','Assumptions',ul(B.assumptions)]);
 if(!tabs.length)return '';
 return '<section class="blk" id="direction"><div class="sh"><h2>Direction</h2><p>The details behind the thesis, kept out of the way until you want them.</p></div><div class="tabs" role="tablist" aria-label="Direction details">'
  +tabs.map(function(t,i){return '<button type="button" role="tab" id="t-'+t[0]+'" aria-controls="p-'+t[0]+'" aria-selected="'+(i?'false':'true')+'" tabindex="'+(i?-1:0)+'">'+e(t[1])+'</button>'}).join('')+'</div>'
  +tabs.map(function(t,i){return '<div class="panel" role="tabpanel" id="p-'+t[0]+'" aria-labelledby="t-'+t[0]+'"'+(i?' hidden':'')+'>'+t[2]+'</div>'}).join('')+'</section>'}

var TOTAL=0,srcs=[];sections.forEach(function(s){arr(obj(s).items).forEach(function(i){TOTAL++;var k=obj(i).source||'ref';if(srcs.indexOf(k)<0)srcs.push(k)})});
var rtlHint=/\b(rtl|arabic)\b|[؀-ۿ]/i.test([B.brief||''].concat(arr(B.assumptions)).join(' '));
var dirHtml=directionHtml(),palHtml=paletteHtml(),toc=[];
if(palHtml)toc.push(['palette','Palette',null]);if(dirHtml)toc.push(['direction','Direction',null]);
sections.forEach(function(s,n){s=obj(s);toc.push(['s'+n,s.name||('Section '+(n+1)),arr(s.items).length])});
var side=toc.map(function(t){return '<a href="#'+t[0]+'" data-s="'+t[0]+'"><span>'+e(t[1])+'</span>'+(t[2]!=null?'<span class="count" data-c="'+t[0]+'">'+t[2]+'</span>':'')+'</a>'}).join('');
var meta=[PLATFORMS[B.platform]||B.platform,B.created,TOTAL+' references'].filter(Boolean).map(function(x){return '<span>'+e(x)+'</span>'}).join('');
var kw=arr(dir.keywords).length?ul(dir.keywords,'kw'):'';
var notice=B.sparse_coverage?'<p class="notice" role="note"><strong>Sparse coverage.</strong> The sources had few close matches for this brief, so some sections borrow from adjacent products. '+(arr(B.assumptions).length?'<button type="button" class="linkish" data-tab="assumptions">See the assumptions</button>':'')+'</p>':'';
var seg=srcs.length>1?'<div class="seg" role="group" aria-label="Filter by source"><button type="button" data-src="all" aria-pressed="true">All</button>'+srcs.map(function(s){return '<button type="button" data-src="'+e(s)+'" aria-pressed="false">'+e(SOURCES[s]||s)+'</button>'}).join('')+'</div>':'';
var secs=sections.map(function(s,n){s=obj(s);var items=arr(s.items);return '<section class="sec" id="s'+n+'"><div class="sh"><h2>'+e(s.name)+'<span class="count" data-c="s'+n+'">'+items.length+'</span></h2>'+(s.why?'<p>'+e(s.why)+'</p>':'<span></span>')+'</div><ul class="grid">'+items.map(tile).join('')+'</ul></section>'}).join('');

D.body.innerHTML='<header class="tb" id="top"><div class="tb-in">'
 +'<label class="search"><span class="sr-only">Search references</span>'+icon('search')+'<input id="q" type="search" placeholder="Search references" autocomplete="off"><kbd>/</kbd></label>'+seg+'<span class="spacer"></span>'
 +'<button type="button" class="tg" id="onlysaved" aria-pressed="false" title="Show only saved references">'+icon('heart')+'<span class="lbl">Saved</span><span class="n" id="savedN">0</span></button>'
 +'<button type="button" class="tg" id="notes" aria-pressed="false" title="Show the &quot;what to borrow&quot; note under each reference">'+icon('note')+'<span class="lbl">Notes</span></button>'
 +(rtlHint?'<button type="button" class="tg" id="mirror" aria-pressed="false" title="Preview the layout mirrored for right-to-left">'+icon('mirror')+'<span class="lbl">Mirror</span></button>':'')
 +'<button type="button" class="tg" id="theme" title="Switch colour theme">'+icon('theme')+'<span class="lbl" id="themeLbl">Theme</span></button></div><nav class="mtoc" aria-label="Sections">'+side+'</nav></header>'
 +'<div class="shell"><aside class="side"><strong>'+e(title)+'</strong><nav aria-label="Sections">'+side+'</nav></aside><main>'
 +'<section class="hero"><div class="meta">'+meta+'</div><h1>'+e(title)+'</h1>'+(dir.thesis?'<p class="thesis">'+e(dir.thesis)+'</p>':'')+(B.brief?'<p class="brief">'+e(B.brief)+'</p>':'')+kw+notice+'</section>'
 +palHtml+dirHtml+'<p class="status" id="status" aria-live="polite"></p><div class="empty" id="empty" hidden><p id="emptyMsg"></p><button type="button" class="ghost" id="clear">Clear filters</button></div>'
 +'<div id="secs" class="notes-off">'+secs+'</div><footer>Private working board. References are third-party work shown for personal design research with source links; do not publish or redistribute. Generated by Magpie.</footer></main></div>'
 +'<dialog id="lb" aria-label="Reference detail"><div class="lb"><div class="lb-img"><img alt="" referrerpolicy="no-referrer"></div><div class="lb-side"><div class="lb-top"><span class="lb-count"></span><button type="button" class="iconbtn" id="lbclose" aria-label="Close">'+icon('close')+'</button></div>'
 +'<h2 class="lb-title"></h2><ul class="lb-tags"></ul><p class="lb-take"></p><p class="lb-cap"></p><div class="lb-act"><a class="btn" id="lbsrc" target="_blank" rel="noopener noreferrer">'+icon('ext')+'<span>Open source</span></a>'
 +'<button type="button" class="lbsave" id="lbsave" aria-pressed="false">'+icon('heart')+'<span>Save</span></button></div><div class="lb-nav"><button type="button" class="iconbtn" id="lbprev" aria-label="Previous reference">'+icon('prev','flip')+'</button><button type="button" class="iconbtn" id="lbnext" aria-label="Next reference">'+icon('next','flip')+'</button></div>'
 +'<p class="kbd">Arrow keys move between references. F saves. Esc closes.</p></div></div></dialog><div class="toast" id="toast" role="status"></div>';

/* broken or expired image: try the remote copy, then show a text tile */
Array.prototype.forEach.call(D.querySelectorAll('.shot img'),function(im){im.addEventListener('error',function(){
 if(im.dataset.fb){var u=im.dataset.fb;delete im.dataset.fb;im.src=u;return}
 var sp=D.createElement('span');sp.className='ph';sp.textContent='Image unavailable. Open the source to see it.';im.replaceWith(sp)})});

/* interaction */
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
  var SRC={mobbin:'Mobbin',refero:'Refero',lazyweb:'Lazyweb',awwwards:'Awwwards',user:'Your find'};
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
</script>
</body></html>
```
