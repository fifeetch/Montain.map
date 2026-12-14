/* Montain.map – plan illustré d'un domaine (vue de face depuis la vallée).
   Image fabriquée par outils/plan_illustre.py : plans/<id>-illustre.jpg + plans/<id>-illustre.js (window.ILLU_DATA[id]).
   Pistes, remontées et noms dessinés par-dessus (SVG + étiquettes HTML qui ne se chevauchent pas).
   Utilisation : Illu.open(id, {nom, sous, etat, onBack, on2d, on3d, vers}) (vers : indices des pistes à cadrer au départ) ; Illu.close(). */
(function(){
const CSS=`
#illu{position:fixed;left:0;right:0;top:0;bottom:calc(62px + max(8px,env(safe-area-inset-bottom)));z-index:240;display:flex;flex-direction:column;background:#171d33;color:#fbf7f4;
 --nuit:#171d33;--nuit2:#222a48;--mauve:#c9b3c4;--neige:#fbf7f4;--or:#ffc46b;--v:#1e9a45;--b:#1f6fd1;--r:#d8322b;--n:#15181f;--h:#ee8a1c;
 font:15px/1.4 Archivo,system-ui,-apple-system,"Segoe UI",sans-serif;-webkit-tap-highlight-color:transparent}
#illu[hidden]{display:none}
#illu button{font:inherit;color:inherit;cursor:pointer}
#illu .ih{flex:none;display:flex;align-items:center;gap:10px;padding:10px 12px;padding-top:max(10px,env(safe-area-inset-top));background:var(--nuit);border-bottom:1px solid rgba(251,247,244,.1);z-index:5}
#illu .back{display:flex;align-items:center;gap:4px;border:0;background:var(--nuit2);border-radius:20px;height:40px;padding:0 14px 0 10px;font-weight:600;color:var(--neige)}
#illu .back svg{width:18px;height:18px}
#illu .tt{flex:1;min-width:0}#illu .tt b{display:block;font-weight:800;font-stretch:112%;font-size:18px;line-height:1.1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}#illu .tt small{display:block;color:var(--mauve);font-size:12.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#illu .seg{display:flex;background:var(--nuit2);border-radius:20px;padding:3px;gap:2px;flex:none}
#illu .seg button{border:0;background:none;border-radius:17px;height:34px;padding:0 11px;font-size:13px;font-weight:600;color:var(--mauve)}
#illu .seg button[aria-pressed=true]{background:var(--or);color:var(--nuit)}
#illu .iv{position:relative;flex:1;overflow:hidden;background:#cfdcea;touch-action:none;cursor:grab}
#illu .iv.drag{cursor:grabbing}
#illu .monde{position:absolute;left:0;top:0;transform-origin:0 0;will-change:transform}
#illu .monde img{display:block;width:var(--iw);height:var(--ih);user-select:none;-webkit-user-drag:none;pointer-events:none}
#illu .monde svg{position:absolute;left:0;top:0;width:var(--iw);height:var(--ih);overflow:visible}
#illu .pc{fill:none;stroke:#fff;stroke-width:5.4;stroke-linecap:round;stroke-linejoin:round;vector-effect:non-scaling-stroke;opacity:.95}
#illu .pl{fill:none;stroke-width:2.8;stroke-linecap:round;stroke-linejoin:round;vector-effect:non-scaling-stroke}
#illu .pl.v{stroke:var(--v)}#illu .pl.b{stroke:var(--b)}#illu .pl.r{stroke:var(--r)}#illu .pl.n{stroke:var(--n)}#illu .pl.h{stroke:var(--h);stroke-dasharray:6 5}
#illu .ph{fill:none;stroke:transparent;stroke-width:18;vector-effect:non-scaling-stroke;pointer-events:stroke;cursor:pointer}
#illu .lc{stroke:#fff;stroke-width:4.6;vector-effect:non-scaling-stroke;stroke-linecap:round;opacity:.9}
#illu .ll{stroke:#1b2033;stroke-width:2.2;vector-effect:non-scaling-stroke;stroke-linecap:round}
#illu .ll.tc,#illu .ll.tp{stroke-width:2.8}
#illu .sel .pc,#illu .sel .lc{stroke:var(--or);stroke-width:8;opacity:1}
#illu .lab{position:absolute;left:0;top:0;width:0;height:0;pointer-events:none}
#illu .lb{position:absolute;left:0;top:0;white-space:nowrap;will-change:transform;pointer-events:none;z-index:1}
#illu .lb.off{visibility:hidden}
#illu .lb.vil.pin{pointer-events:auto;cursor:pointer;opacity:.92}#illu .lb.vil.pin.g::before{content:"← "}#illu .lb.vil.pin.d::after{content:" →"}
#illu .som{font-stretch:75%;font-weight:700;font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;color:#1b2440;text-align:center;text-shadow:0 0 3px #fff,0 0 3px #fff,0 0 6px rgba(255,255,255,.9)}
#illu .som i{display:block;font-style:normal;font-weight:500;letter-spacing:0;text-transform:none;font-size:11px;color:#3a4566}
#illu .som::after{content:"";display:block;margin:2px auto 0;width:1px;height:9px;background:#1b2440;opacity:.7}
#illu .vil{font-weight:800;font-stretch:108%;font-size:12.5px;background:var(--or);color:var(--nuit);border-radius:8px;padding:3px 8px;box-shadow:0 2px 6px rgba(10,15,30,.35);letter-spacing:.02em;text-transform:uppercase}
#illu .vil i{font-style:normal;font-weight:600;opacity:.75;text-transform:none;margin-left:4px}
#illu .vil.cache{background:rgba(23,29,51,.88);color:var(--or);border:1px dashed var(--or)}
#illu .lac{font-style:italic;font-weight:600;font-size:11.5px;color:#1f4f8f;text-shadow:0 0 3px #fff,0 0 3px #fff,0 0 5px #fff}
#illu .pn{font-weight:700;font-size:11px;color:#fff;border-radius:6px;padding:1px 6px;box-shadow:0 1px 3px rgba(0,0,0,.35)}
#illu .pn.v{background:var(--v)}#illu .pn.b{background:var(--b)}#illu .pn.r{background:var(--r)}#illu .pn.n{background:var(--n)}#illu .pn.h{background:var(--h)}
#illu .rm{font-weight:700;font-size:10.5px;color:#fff;background:#1b2033;border-radius:5px;padding:1px 5px;box-shadow:0 0 0 1.5px #fff}
#illu .tm{position:absolute;width:8px;height:8px;margin:-4px 0 0 -4px;z-index:0;border-radius:50%;background:#1b2033;border:2px solid #fff;left:0;top:0;will-change:transform}
#illu .ctl{position:absolute;right:12px;bottom:14px;display:flex;flex-direction:column;gap:8px;z-index:3}
#illu .ctl button{width:44px;height:44px;border-radius:50%;border:1px solid rgba(251,247,244,.16);background:var(--nuit2);font-size:22px;font-weight:600;box-shadow:0 4px 14px rgba(5,10,25,.35)}
#illu .ichips{position:absolute;left:12px;top:12px;right:12px;display:flex;flex-wrap:wrap;gap:8px;z-index:3;pointer-events:none}
#illu .ichip{pointer-events:auto;white-space:nowrap;display:flex;align-items:center;gap:7px;height:36px;padding:0 13px;border-radius:18px;border:1px solid rgba(251,247,244,.16);background:rgba(34,42,72,.94);color:var(--neige);font-size:13px;font-weight:600;box-shadow:0 4px 14px rgba(5,10,25,.3)}
#illu .ichip[hidden]{display:none}
#illu .ichip .idot{width:9px;height:9px;border-radius:50%;background:#5fd38a}
#illu .leg{position:absolute;left:12px;bottom:14px;z-index:3;background:rgba(34,42,72,.96);border:1px solid rgba(251,247,244,.16);border-radius:16px;padding:10px 14px;font-size:13px;box-shadow:0 6px 20px rgba(5,10,25,.4)}
#illu .leg[hidden]{display:none}
#illu .leg div{display:flex;align-items:center;gap:9px;height:24px}#illu .leg span{display:inline-block;width:26px;height:4px;border-radius:2px}
#illu .iattr{position:absolute;left:8px;bottom:2px;right:70px;font-size:10px;color:#24304e;text-shadow:0 0 3px #fff;z-index:2;pointer-events:none;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#illu .isheet{position:absolute;left:0;right:0;bottom:0;z-index:6;background:var(--nuit2);border-radius:20px 20px 0 0;padding:14px 18px 18px;box-shadow:0 -8px 30px rgba(5,10,25,.45);transform:translateY(105%);transition:transform .22s ease}
#illu .isheet.on{transform:none}
#illu .isheet h3{margin:0;font-size:22px;font-weight:800;font-stretch:110%;display:flex;align-items:center;gap:10px;padding-right:40px}
#illu .isheet .isw{width:14px;height:14px;border-radius:50%;flex:none;border:2px solid #fff}
#illu .isheet p{margin:4px 0 10px;color:var(--mauve)}
#illu .ikv{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}#illu .ikv div{background:var(--nuit);border-radius:12px;padding:8px 10px}#illu .ikv span{display:block;color:var(--mauve);font-size:12px}#illu .ikv b{font-size:17px}
#illu .isheet .ix{position:absolute;right:12px;top:10px;width:36px;height:36px;border-radius:50%;border:0;background:var(--nuit);font-size:20px}
#illu .attente{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:var(--nuit);font-weight:700;z-index:4;background:#cfdcea}
#illu .attente[hidden]{display:none}
@media(max-width:520px){#illu .tt small{display:none}#illu .seg button{padding:0 9px}}`;
const HTML=`<header class="ih"><button class="back" data-k="back" aria-label="Retour au menu du domaine"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 18l-6-6 6-6"/></svg>Retour</button>
 <div class="tt"><b data-k="nom"></b><small data-k="sous"></small></div>
 <div class="seg" role="group" aria-label="Type de plan"><button aria-pressed="true">Illustré</button><button data-k="b2d" aria-pressed="false" title="Vue du dessus">2D</button><button data-k="b3d" aria-pressed="false" title="Relief 3D">3D</button></div></header>
<div class="iv" data-k="vue">
 <div class="monde" data-k="monde"><img data-k="img" alt=""><svg data-k="svg" xmlns="http://www.w3.org/2000/svg"></svg></div>
 <div class="lab" data-k="lab"></div>
 <div class="ichips"><button class="ichip" data-k="bLeg" aria-expanded="false">Légende</button><span class="ichip" data-k="etat" hidden><i class="idot"></i><span></span></span></div>
 <div class="leg" data-k="leg" hidden>
  <div><span style="background:var(--v)"></span>Piste verte</div><div><span style="background:var(--b)"></span>Piste bleue</div>
  <div><span style="background:var(--r)"></span>Piste rouge</div><div><span style="background:var(--n)"></span>Piste noire</div>
  <div><span style="background:repeating-linear-gradient(90deg,var(--h) 0 6px,transparent 6px 10px)"></span>Itinéraire, hors-piste balisé</div>
  <div><span style="background:#1b2033;height:2px"></span>Remontée mécanique</div></div>
 <div class="ctl"><button data-k="zi" aria-label="Zoomer">+</button><button data-k="zo" aria-label="Dézoomer">−</button></div>
 <div class="iattr" data-k="attr"></div>
 <section class="isheet" data-k="sheet" aria-live="polite"><button class="ix" data-k="sx" aria-label="Fermer">×</button><h3 data-k="sh"></h3><p data-k="sp"></p><div class="ikv" data-k="sk"></div></section>
 <div class="attente" data-k="att">Chargement du plan…</div>
</div>`;
const COUL={v:"Verte",b:"Bleue",r:"Rouge",n:"Noire",h:"Itinéraire"},TYP={ts:"Télésiège",tc:"Télécabine",tp:"Téléphérique",tk:"Téléski",tapis:"Tapis",fn:"Funiculaire"};
const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
let root=null,K={},opts={},J=null,L=[],s=1,tx=0,ty=0,minS=.2,maxS=3.2,tri=0,selEl=null,curId=null;
const VW=()=>K.vue.clientWidth,VH=()=>K.vue.clientHeight;
function build(){
 const st=document.createElement("style");st.textContent=CSS;document.head.appendChild(st);
 root=document.createElement("section");root.id="illu";root.hidden=true;root.setAttribute("aria-label","Plan des pistes illustré");root.innerHTML=HTML;document.body.appendChild(root);
 root.querySelectorAll("[data-k]").forEach(e=>K[e.dataset.k]=e);
 K.back.onclick=()=>opts.onBack&&opts.onBack();K.b2d.onclick=()=>opts.on2d&&opts.on2d();K.b3d.onclick=()=>opts.on3d&&opts.on3d();
 K.zi.onclick=()=>zoomA(s*1.5,VW()/2,VH()/2);K.zo.onclick=()=>zoomA(s/1.5,VW()/2,VH()/2);
 K.sx.onclick=fermeFiche;
 K.bLeg.onclick=()=>{const h=!K.leg.hidden;K.leg.hidden=h;K.bLeg.setAttribute("aria-expanded",!h)};
 K.lab.addEventListener("click",e=>{const el=e.target.closest(".lb.pin");if(!el)return;const o=L.find(o=>o.e===el);if(!o)return;tx=VW()/2-o.x*s;ty=VH()/2-o.y*s;K.monde.style.transition="transform .45s ease";maj(1);setTimeout(()=>K.monde.style.transition="",480)});
 const pts=new Map();let moved=0,start=null,pinch=null;const vue=K.vue;
 vue.addEventListener("pointerdown",e=>{if(!J||e.target.closest(".ichip,.ctl,.leg,.isheet,.lb.pin"))return;try{vue.setPointerCapture(e.pointerId)}catch(_){}pts.set(e.pointerId,[e.clientX,e.clientY]);moved=0;start=[e.clientX,e.clientY,tx,ty];
  if(pts.size===2){const[a,b]=[...pts.values()];pinch={d:Math.hypot(a[0]-b[0],a[1]-b[1]),s,cx:(a[0]+b[0])/2,cy:(a[1]+b[1])/2,tx,ty}}vue.classList.add("drag")});
 vue.addEventListener("pointermove",e=>{if(!pts.has(e.pointerId))return;pts.set(e.pointerId,[e.clientX,e.clientY]);const r=vue.getBoundingClientRect();
  if(pts.size===2&&pinch){const[a,b]=[...pts.values()],dd=Math.hypot(a[0]-b[0],a[1]-b[1]),cx=(a[0]+b[0])/2,cy=(a[1]+b[1])/2;
   const ns=Math.max(minS,Math.min(maxS,pinch.s*dd/pinch.d));tx=cx-r.left-(pinch.cx-r.left-pinch.tx)*ns/pinch.s;ty=cy-r.top-(pinch.cy-r.top-pinch.ty)*ns/pinch.s;s=ns;moved=9;maj();return}
  const dx=e.clientX-start[0],dy=e.clientY-start[1];if(Math.hypot(dx,dy)>5)moved=Math.max(moved,1);if(moved){tx=start[2]+dx;ty=start[3]+dy;maj()}});
 const fin=e=>{pts.delete(e.pointerId);if(pts.size<2)pinch=null;if(!pts.size)vue.classList.remove("drag");if(pts.size===1){const[p]=[...pts.values()];start=[p[0],p[1],tx,ty]}};
 vue.addEventListener("pointerup",e=>{const tap=!moved&&pts.size===1;fin(e);if(tap)toucher(e)});vue.addEventListener("pointercancel",fin);
 vue.addEventListener("wheel",e=>{if(!J)return;e.preventDefault();const r=vue.getBoundingClientRect();zoomA(s*Math.exp(-e.deltaY*.0018),e.clientX-r.left,e.clientY-r.top)},{passive:false});
 vue.addEventListener("dblclick",e=>{if(!J)return;const r=vue.getBoundingClientRect();zoomA(s*1.8,e.clientX-r.left,e.clientY-r.top)});
 addEventListener("resize",()=>{if(!J||root.hidden)return;minS=Math.max(VW()/J.w,VH()/J.h);s=Math.max(s,minS);maj(1)});
}
function dessine(){
 const W=J.w,H=J.h;K.monde.style.setProperty("--iw",W+"px");K.monde.style.setProperty("--ih",H+"px");
 const d=s=>s.map(seg=>"M"+seg.map(p=>p.join(",")).join("L")).join("");let svg="";
 J.remontees.forEach((l,i)=>{const[a,b]=l.p,c=`x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}"`;svg+=`<g data-l="${i}"><line class="lc" ${c}/><line class="ll ${l.t}" ${c}/><line class="ph" ${c}/></g>`});
 const ordre={h:0,v:1,b:2,r:3,n:4};
 J.pistes.map((p,i)=>[p,i]).sort((a,b)=>ordre[a[0].c]-ordre[b[0].c]).forEach(([p,i])=>{const D=d(p.s);svg+=`<g data-p="${i}"><path class="pc" d="${D}"/><path class="pl ${p.c}" d="${D}"/><path class="ph" d="${D}"/></g>`});
 K.svg.setAttribute("viewBox",`0 0 ${W} ${H}`);K.svg.innerHTML=svg;
 K.lab.innerHTML="";L=[];
 const add=(cls,html,x,y,pri,ax,ay,mn)=>{const e=document.createElement("div");e.className="lb "+cls;e.innerHTML=html;K.lab.appendChild(e);L.push({e,x,y,pri,ax,ay,minS:mn||0})};
 const dot=(x,y)=>{const e=document.createElement("div");e.className="tm";K.lab.appendChild(e);L.push({e,x,y,pri:900,dot:1})};
 J.lieux.filter(l=>l.station).forEach(l=>add("vil"+(l.cache?" cache":""),(l.cache?"↓ ":"")+esc(l.n)+`<i>${l.alt} m</i>`,l.x,l.y,1000,.5,1.25));
 J.remontees.forEach(l=>{dot(l.p[0][0],l.p[0][1]);dot(l.p[1][0],l.p[1][1])});
 J.sommets.forEach(t=>{const near=t.d<12500;if(!near&&t.alt<2700)return;add("som",`${esc(t.n)}<i>${t.alt.toLocaleString("fr-FR")} m</i>`,t.x,t.y,(near?600:300)+t.alt/10,.5,1)});
 J.lacs.forEach(l=>add("lac",esc(l.n),l.x,l.y,250,.5,.5,.55));
 const best=new Map();J.pistes.forEach(p=>{if(!p.n)return;const sg=p.s.reduce((a,b)=>b.length>a.length?b:a),k=p.n+"|"+p.c;if(!best.has(k)||best.get(k)[1].length<sg.length)best.set(k,[p,sg])});
 best.forEach(([p,sg])=>{const m=sg[Math.floor(sg.length/2)];add("pn "+p.c,esc(p.n),m[0],m[1],200+Math.min(p.len,3000)/30,.5,.5,1.15)});
 J.remontees.forEach(l=>{if(!l.n)return;const[a,b]=l.p;add("rm",esc(l.n),(a[0]+b[0])/2,(a[1]+b[1])/2,150,.5,.5,1.35)});
 mesure();L.sort((a,b)=>b.pri-a.pri);
 K.attr.textContent=J.source||"";
}
function mesure(){L.forEach(o=>{if(!o.dot){o.w=o.e.offsetWidth;o.h=o.e.offsetHeight}})}
function borne(){const w=J.w*s,h=J.h*s;tx=w<=VW()?(VW()-w)/2:Math.min(0,Math.max(VW()-w,tx));ty=h<=VH()?(VH()-h)/2:Math.min(0,Math.max(VH()-h,ty))}
function maj(placer){borne();K.monde.style.transform=`translate(${tx}px,${ty}px) scale(${s})`;if(placer)place();else pos()}
function pos(){for(const o of L){if(o.e.classList.contains("off")&&!o.dot)continue;const X=tx+o.x*s,Y=ty+o.y*s;o.e.style.transform=o.dot?`translate(${X}px,${Y}px)`:`translate(${X-o.w*o.ax}px,${Y-o.h*o.ay}px)`}clearTimeout(tri);tri=setTimeout(place,120)}
function place(){const vw=VW(),vh=VH(),boxes=[[0,0,1e5,54]],hit=a=>boxes.some(b=>a[0]<b[2]&&a[2]>b[0]&&a[1]<b[3]&&a[3]>b[1]);
 const hors=o=>{const X=tx+o.x*s;return o.pri>=1000&&(X<0||X>vw)};
 for(const o of [...L.filter(o=>!hors(o)),...L.filter(hors)]){const X=tx+o.x*s,Y=ty+o.y*s;
  if(o.dot){o.e.style.transform=`translate(${X}px,${Y}px)`;o.e.classList.toggle("off",s<.5);continue}
  let x0=X-o.w*o.ax,y0=Y-o.h*o.ay,w=o.w,bas=60;
  if(o.pri>=1000){const g=X<0,dr=X>vw;o.e.classList.toggle("pin",g||dr);o.e.classList.toggle("g",g);o.e.classList.toggle("d",dr);if(g||dr)w=o.w+16;if(dr)bas=190;x0=Math.max(6,Math.min(vw-w-6,x0));y0=Math.max(56,Math.min(vh-o.h-bas,y0))}
  let bx=[x0-3,y0-2,x0+w+3,y0+o.h+2];
  if(o.e.classList.contains("pin"))for(const dy of [o.h+8,-(o.h+8),2*(o.h+8),-2*(o.h+8)]){if(!hit(bx))break;const y=Math.max(56,Math.min(vh-o.h-bas,y0+dy));bx=[x0-3,y-2,x0+w+3,y+o.h+2]}
  y0=bx[1]+2;
  const ok=s>=o.minS&&bx[0]>=2&&bx[2]<=vw-2&&bx[1]>=2&&bx[3]<=vh-2&&!hit(bx);
  o.e.classList.toggle("off",!ok);if(ok){boxes.push(bx);o.e.style.transform=`translate(${x0}px,${y0}px)`}}}
function zoomA(ns,cx,cy){if(!J)return;ns=Math.max(minS,Math.min(maxS,ns));tx=cx-(cx-tx)*ns/s;ty=cy-(cy-ty)*ns/s;s=ns;maj()}
function depart(){minS=Math.max(VW()/J.w,VH()/J.h);
 const xs=[],ys=[],vs=opts.vers&&new Set(opts.vers),P=vs&&J.pistes.some(p=>vs.has(p.i))?J.pistes.filter(p=>vs.has(p.i)):J.pistes;   // opts.vers : pistes de la station d'où l'on vient
 P.forEach(p=>p.s.forEach(sg=>sg.forEach(q=>{xs.push(q[0]);ys.push(q[1])})));
 const x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys);
 s=Math.max(minS,Math.min(VW()/(x1-x0)*.9,VH()/(y1-y0)*.9));tx=VW()/2-(x0+x1)/2*s;ty=VH()/2-((y0+y1)/2+20)*s;maj(1)}
function fermeFiche(){K.sheet.classList.remove("on");if(selEl){selEl.classList.remove("sel");selEl=null}}
function toucher(e){const el=document.elementsFromPoint(e.clientX,e.clientY).find(x=>x.classList&&x.classList.contains("ph")&&root.contains(x));
 if(selEl)selEl.classList.remove("sel");if(!el){fermeFiche();return}
 const g=el.parentNode;selEl=g;g.classList.add("sel");
 if(g.dataset.p!=null){const p=J.pistes[+g.dataset.p];K.sh.innerHTML=`<span class="isw" style="background:var(--${p.c})"></span>${esc(p.n||"Piste sans nom")}`;K.sp.textContent=`Piste ${COUL[p.c].toLowerCase()}${p.num?" · n° "+p.num:""}`;
  K.sk.innerHTML=`<div><span>Longueur</span><b>${p.len.toLocaleString("fr-FR")} m</b></div><div><span>Dénivelé</span><b>${p.den} m</b></div><div><span>Couleur</span><b>${COUL[p.c]}</b></div>`}
 else{const l=J.remontees[+g.dataset.l];K.sh.innerHTML=`<span class="isw" style="background:#1b2033"></span>${esc(l.n||"Remontée")}`;K.sp.textContent=TYP[l.t]||"Remontée mécanique";
  K.sk.innerHTML=`<div><span>Départ</span><b>${l.a0} m</b></div><div><span>Arrivée</span><b>${l.a1} m</b></div><div><span>Longueur</span><b>${l.len.toLocaleString("fr-FR")} m</b></div>`}
 K.sheet.classList.add("on")}
function etat(t){K.etat.hidden=!t;if(t)K.etat.lastElementChild.textContent=t}
async function open(id,o){if(!root)build();opts=o||{};root.hidden=false;K.nom.textContent=opts.nom||"";K.sous.textContent=opts.sous||"";etat(opts.etat);fermeFiche();K.leg.hidden=true;K.bLeg.setAttribute("aria-expanded","false");
 if(curId===id&&J){requestAnimationFrame(()=>{if(opts.vers){depart();return}minS=Math.max(VW()/J.w,VH()/J.h);s=Math.max(s,minS);maj(1)});return}
 curId=id;J=null;K.att.hidden=false;K.att.textContent="Chargement du plan…";K.svg.innerHTML="";K.lab.innerHTML="";K.img.removeAttribute("src");
 const base=opts.base||"plans/",v=opts.v?"?v="+opts.v:"";
 try{if(!(window.ILLU_DATA&&ILLU_DATA[id]))await new Promise((ok,ko)=>{const sc=document.createElement("script");sc.src=`${base}${id}-illustre.js${v}`;sc.onload=ok;sc.onerror=ko;document.head.appendChild(sc)});
  const data=ILLU_DATA[id];K.img.alt=`Plan illustré : ${data.nom}`;K.img.src=base+data.image+v;try{await K.img.decode()}catch(_){await new Promise(r=>{if(K.img.complete)r();else{K.img.onload=r;K.img.onerror=r}})}
  if(curId!==id)return;J=data;dessine();K.att.hidden=true;depart();if(document.fonts)document.fonts.ready.then(()=>{if(J===data){mesure();place()}})}
 catch(err){K.att.textContent="Le plan n'a pas pu être chargé. Vérifie ta connexion.";curId=null}}
function close(){if(root)root.hidden=true}
function setEtat(t){if(root)etat(t)}
window.Illu={open,close,setEtat,get ouvert(){return !!root&&!root.hidden}};
})();
