/* MueblesIA - módulo de medidas 3D y planos de armado (se carga encima de la pantalla principal) */
(function(){
"use strict";
if(typeof TABS==="undefined"||typeof S==="undefined"||typeof go==="undefined")return;
S.medidas=(function(){try{return localStorage.medidas!=="0"}catch(e){return true}})();
S.plGap=100;S.plDeg=35;S.plGhost=true;

/* ---------- estilos ---------- */
const st=document.createElement("style");
st.textContent=`#t-planos svg text{font-family:system-ui,Segoe UI,Roboto,sans-serif}
#t-planos .pl-head{background:linear-gradient(120deg,#0f3d91,#0e7490);color:#fff;border-radius:12px;padding:10px 16px;display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;margin:14px 0 8px}
#t-planos .pl-head h2{margin:0;font-size:20px;color:#fff}
#t-planos .chip{display:inline-block;background:rgba(255,255,255,.2);border-radius:999px;padding:2px 10px;font-size:12px}
#t-planos .pl-card{background:#fff;border:1px solid #dbe3ee;border-radius:12px;box-shadow:0 1px 4px rgba(15,61,145,.08);padding:10px;break-inside:avoid;page-break-inside:avoid;min-width:0}
#t-planos .pl-card h3{margin:0 0 6px;font-size:14px;color:#0f3d91}
#t-planos .pl-top{display:grid;grid-template-columns:minmax(0,1.75fr) minmax(0,1fr);gap:10px;margin-bottom:10px}
#t-planos .pl-col{display:flex;flex-direction:column;gap:10px;min-width:0}
#t-planos .pl-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:10px}
#t-planos .v3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
#t-planos .pl-tbl{width:100%;font-size:11px;border-collapse:collapse;margin-top:4px}
#t-planos .pl-tbl th{background:#f1f5f9;color:#475569;font-size:10px;padding:2px 4px;text-align:left}
#t-planos .pl-tbl td{padding:1px 4px;border-bottom:1px solid #eef2f7;white-space:nowrap}
#t-planos .lg{display:flex;flex-wrap:wrap;gap:2px 10px;font-size:11px;color:#334155;margin-top:4px}
#t-planos .lg b{display:inline-block;min-width:17px;height:17px;line-height:17px;text-align:center;border-radius:50%;background:#0f3d91;color:#fff;font-size:10px;margin-right:3px}
#t-planos .pasos{display:flex;flex-direction:column;gap:3px;font-size:12px}
#t-planos .pasos div{display:flex;gap:6px;align-items:flex-start}
#t-planos .pasos b{flex:none;width:18px;height:18px;line-height:18px;text-align:center;border-radius:50%;background:#0e7490;color:#fff;font-size:11px}
#t-planos .hw{display:inline-block;border:1px solid #cbd5e1;border-radius:999px;padding:1px 9px;font-size:12px;margin:2px 4px 2px 0;background:#f8fafc}
#t-planos .hw i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:5px}
#t-planos .ctl{display:flex;flex-wrap:wrap;gap:8px 18px;align-items:center;font-size:13px}
@media(max-width:900px){#t-planos .pl-top{grid-template-columns:1fr}}
@media print{@page{size:A4 landscape;margin:7mm}
#t-planos .pl-grid{grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}#t-planos .pl-top{grid-template-columns:1.75fr 1fr}
#t-planos .pl-head{-webkit-print-color-adjust:exact;print-color-adjust:exact}#t-planos .pl-mueble{break-before:page}#t-planos .pl-mueble:first-of-type{break-before:auto}
#t-planos .pl-card{box-shadow:none;border:1px solid #cbd5e1;padding:6px}#t-planos svg{-webkit-print-color-adjust:exact;print-color-adjust:exact}}`;
document.head.appendChild(st);

/* ---------- pestaña 6. Planos ---------- */
if(!TABS.some(t=>t[0]==="planos")){TABS.splice(5,0,["planos","6. Planos"]);NEEDP.push("planos")}
let sec=document.getElementById("t-planos");
if(!sec){sec=document.createElement("section");sec.id="t-planos";sec.className="hide";document.querySelector("main").appendChild(sec)}
initNav();const nb=document.getElementById("nb-"+S.tab);if(nb)nb.classList.add("on");
const _go=window.go;
window.go=async function(t){await _go(t);if(t==="planos"&&S.proy)await vPlanos()};

/* ---------- medidas sobre el 3D ---------- */
const _vd=window.vDiseno;
window.vDiseno=async function(){await _vd.apply(this,arguments);montar()};
function montar(){const w=document.getElementById("cvw");if(!w||document.getElementById("cv2"))return;
 const o=document.createElement("canvas");o.id="cv2";o.style.cssText="position:absolute;left:0;top:0;width:100%;height:100%;background:transparent;border:0;pointer-events:none;cursor:default";w.appendChild(o);
 const l=document.createElement("label");l.className="ck";l.style.cssText="position:absolute;left:8px;top:8px;background:rgba(255,255,255,.92);padding:3px 8px;border-radius:6px;border:1px solid #cbd5e1;margin:0";
 l.innerHTML='<input type="checkbox" id="medchk"> Mostrar medidas';w.appendChild(l);
 const k=l.querySelector("input");k.checked=S.medidas;k.onchange=function(){S.medidas=k.checked;try{localStorage.medidas=k.checked?"1":"0"}catch(e){}window.draw()}}
const _draw=window.draw;
window.draw=function(){_draw.apply(this,arguments);try{medidas()}catch(e){console.error(e)}};
window.addEventListener("resize",function(){window.draw()});

function medidas(){const o=document.getElementById("cv2"),c=document.getElementById("cv");if(!o||!c)return;
 const dpr=window.devicePixelRatio||1,W=c.clientWidth,H=c.clientHeight;if(!W)return;
 o.width=Math.round(W*dpr);o.height=Math.round(H*dpr);const g=o.getContext("2d");g.setTransform(dpr,0,0,dpr,0,0);g.clearRect(0,0,W,H);
 if(!S.medidas||S.tab!=="diseno"||!S.proy||!VIEW||!VIEW.idx||!VIEW.idx.length)return;
 const V=VIEW,cam=look(V.eye,V.tgt,[0,1,0]),tf=1/Math.tan(V.fov/2);
 const P=p=>{const q=[p[0]-V.cen[0],p[1]-V.cen[1],p[2]-V.cen[2]];
  const x=cam[0]*q[0]+cam[4]*q[1]+cam[8]*q[2]+cam[12],y=cam[1]*q[0]+cam[5]*q[1]+cam[9]*q[2]+cam[13],z=cam[2]*q[0]+cam[6]*q[1]+cam[10]*q[2]+cam[14];
  if(z>=-1)return null;return[(x*tf/V.asp/(-z)+1)/2*V.W,(1-y*tf/(-z))/2*V.H]};
 const ad=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]];
 const union=ks=>({lo:[0,1,2].map(i=>Math.min(...ks.map(k=>V.bs[k].lo[i]))),hi:[0,1,2].map(i=>Math.max(...ks.map(k=>V.bs[k].hi[i])))});
 g.font="12px system-ui,Segoe UI,sans-serif";g.textAlign="center";g.textBaseline="middle";
 function dim(a,b,off,mm,color){const A=P(a),B=P(b),A2=P(ad(a,off)),B2=P(ad(b,off));if(!A||!B||!A2||!B2||mm<1)return;
  g.strokeStyle=color;g.fillStyle=color;g.lineWidth=1;g.beginPath();g.moveTo(A[0],A[1]);g.lineTo(A2[0],A2[1]);g.moveTo(B[0],B[1]);g.lineTo(B2[0],B2[1]);g.moveTo(A2[0],A2[1]);g.lineTo(B2[0],B2[1]);g.stroke();
  [A2,B2].forEach(p=>{g.beginPath();g.arc(p[0],p[1],2.6,0,6.3);g.fill()});
  const t=String(Math.round(mm*10)/10),mx=(A2[0]+B2[0])/2,my=(A2[1]+B2[1])/2,tw=g.measureText(t).width+8;
  g.fillStyle="rgba(255,255,255,.92)";g.fillRect(mx-tw/2,my-8,tw,16);g.fillStyle=color;g.fillText(t,mx,my)}
 const all=union(V.idx),diag=Math.hypot(...[0,1,2].map(i=>all.hi[i]-all.lo[i]))||1,o1=diag*0.07,col="#0f3d91";
 const {lo,hi}=all;
 dim([lo[0],lo[1],hi[2]],[hi[0],lo[1],hi[2]],[0,-o1,0],hi[0]-lo[0],col);
 dim([lo[0],lo[1],hi[2]],[lo[0],hi[1],hi[2]],[-o1,0,0],hi[1]-lo[1],col);
 dim([hi[0],lo[1],lo[2]],[hi[0],lo[1],hi[2]],[o1*0.6,-o1*0.6,0],hi[2]-lo[2],col);
 if(S.conj)return;
 const ids=typeof idsSel==="function"?idsSel():[];if(!ids.length)return;
 const ks=V.idx.filter(k=>V.IT[k].mi===S.mi&&ids.includes(V.IT[k].p.id));if(!ks.length)return;
 const sel=union(ks),o2=diag*0.035,c2="#c2410c",sl=sel.lo,sh=sel.hi;
 dim([sl[0],sh[1],sh[2]],[sh[0],sh[1],sh[2]],[0,o2,0],sh[0]-sl[0],c2);
 dim([sh[0],sl[1],sh[2]],[sh[0],sh[1],sh[2]],[o2,0,0],sh[1]-sl[1],c2);
 dim([sh[0],sh[1],sl[2]],[sh[0],sh[1],sh[2]],[o2,o2,0],sh[2]-sl[2],c2);
 const nm=S.selG?("Grupo "+S.selG):(ks.length===1?V.IT[ks[0]].p.name:ks.length+" piezas");
 const txt=nm+": "+[0,1,2].map(i=>Math.round((sh[i]-sl[i])*10)/10).join(" × ")+" mm (ancho × alto × prof.)";
 g.textAlign="left";g.fillStyle="rgba(255,255,255,.92)";g.fillRect(8,V.H-26,g.measureText(txt).width+12,20);g.fillStyle=c2;g.fillText(txt,14,V.H-16)}

/* ---------- planos ---------- */
const COL={confirmat:"#2563eb",tornillo_fondo:"#2563eb",tarugo:"#16a34a",minifix:"#7c3aed",perno_anclaje:"#9333ea",tornillo_oculto:"#0891b2",bisagra:"#dc2626"};
const TLBL={confirmat:"Confirmat",tornillo_fondo:"Tornillo directo",tarugo:"Tarugo",minifix:"Minifix",perno_anclaje:"Perno de anclaje",tornillo_oculto:"Tornillo oculto",bisagra:"Cazoleta de bisagra"};
const fx=x=>Math.round(x*10)/10;
function shade(hex,k){const n=parseInt(hex.slice(1),16);const c=s=>Math.min(255,Math.round(((n>>s)&255)*k));return `rgb(${c(16)},${c(8)},${c(0)})`}
function cota(x1,y1,x2,y2,txt,vert,fs){const mx=(x1+x2)/2,my=(y1+y2)/2;fs=fs||10;
 return `<g stroke="#0f3d91" fill="#0f3d91"><line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke-width=".9"/><circle cx="${x1}" cy="${y1}" r="1.9"/><circle cx="${x2}" cy="${y2}" r="1.9"/></g>`+
  (txt===""?"":`<text x="${mx}" y="${my}" font-size="${fs}" fill="#0f3d91" text-anchor="middle" ${vert?`transform="rotate(-90 ${mx} ${my})" dy="-3"`:'dy="-3"'}>${txt}</text>`)}
const esCajon=p=>p.role==="drawer_front"||p.role==="drawer_box"||/cajon|cajón/i.test(p.name);

/* geometría 2D: casco convexo, recorte de polígonos convexos y área */
function hull2(P){P=P.slice().sort((a,b)=>a[0]-b[0]||a[1]-b[1]);const cr=(o,a,b)=>(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0]);
 const lo=[];for(const p of P){while(lo.length>=2&&cr(lo[lo.length-2],lo[lo.length-1],p)<=0)lo.pop();lo.push(p)}
 const up=[];for(let i=P.length-1;i>=0;i--){const p=P[i];while(up.length>=2&&cr(up[up.length-2],up[up.length-1],p)<=0)up.pop();up.push(p)}
 up.pop();lo.pop();return lo.concat(up)}
function parea(q){let s=0;for(let i=0;i<q.length;i++){const a=q[i],b=q[(i+1)%q.length];s+=a[0]*b[1]-b[0]*a[1]}return s/2}
function clip2(Sp,C){const sg=parea(C)>=0?1:-1;let out=Sp;
 for(let i=0;i<C.length&&out.length;i++){const a=C[i],b=C[(i+1)%C.length],inn=p=>sg*((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]))>=0,inp=out;out=[];
  for(let j=0;j<inp.length;j++){const p=inp[j],q=inp[(j+1)%inp.length],pi=inn(p),qi=inn(q);if(pi)out.push(p);
   if(pi!==qi){const d1=[q[0]-p[0],q[1]-p[1]],d2=[b[0]-a[0],b[1]-a[1]],den=d1[0]*d2[1]-d1[1]*d2[0];
    if(Math.abs(den)>1e-12){const t=((a[0]-p[0])*d2[1]-(a[1]-p[1])*d2[0])/den;out.push([p[0]+t*d1[0],p[1]+t*d1[1]])}}}}
 return out}
let _uid=0;

/* vista isométrica de esquina; gap > 0 = vista explotada (cada pieza separada en el aire).
   Orden de dibujo por oclusión real y, en la explotada, las piezas que quedan TAPADAS por otra
   se muestran difuminadas (fantasma con borde punteado) para saber que están detrás. */
function isoSVG(P,gap,deg,etiq,VW,VH,fantasma){
 const B=P.map(p=>({p,...boxOf(p,0)}));if(!B.length)return{svg:"",leyenda:[]};
 const AN=b=>AXI[b.p.normal],cen=b=>[0,1,2].map(i=>(b.lo[i]+b.hi[i])/2);
 const main=B.filter(b=>!esCajon(b.p));
 const layers=[0,1,2].map(a=>{const cs=main.filter(b=>AN(b)===a).map(b=>cen(b)[a]).sort((x,y)=>x-y),L=[];
  cs.forEach(c=>{const l=L[L.length-1];if(l&&c-l.max<=25){l.max=c;l.sum+=c;l.n++}else L.push({max:c,sum:c,n:1})});return L.map(l=>l.sum/l.n)});
 const KZ=[1,1,1.8];
 const disp=(b,own)=>{const c=cen(b);return[0,1,2].map(a=>{const L=layers[a],m=L.length;if(!m)return 0;let idx;
  if(own&&AN(b)===a){idx=0;let bd=1e9;L.forEach((x,i)=>{const d=Math.abs(x-c[a]);if(d<bd){bd=d;idx=i}})}else idx=L.filter(x=>x<c[a]-1).length-0.5;
  return(idx-(m-1)/2)*gap*KZ[a]})};
 const gC={};B.filter(b=>esCajon(b.p)).forEach(b=>{(gC[b.p.grupo||"_"]??=[]).push(cen(b))});
 const gc=g=>{const r=gC[g||"_"];return[0,1,2].map(a=>r.reduce((s,c)=>s+c[a],0)/r.length)};
 B.forEach(b=>{if(!esCajon(b.p)){b.off=disp(b,true);return}
  const o=disp(b,false),c=cen(b),g=gc(b.p.grupo),a=AN(b),d=c[a]-g[a];o[2]+=gap*0.9*KZ[2];if(Math.abs(d)>1)o[a]+=Math.sign(d)*0.3*gap*KZ[a];b.off=o});
 B.forEach(b=>{b.l=b.lo.map((v,i)=>v+b.off[i]);b.h=b.hi.map((v,i)=>v+b.off[i])});
 const th=deg*Math.PI/180,ph=28*Math.PI/180,r=[Math.cos(th),0,-Math.sin(th)],up=[-Math.sin(th)*Math.sin(ph),Math.cos(ph),-Math.cos(th)*Math.sin(ph)],dc=[Math.sin(th)*Math.cos(ph),Math.sin(ph),Math.cos(th)*Math.cos(ph)];
 const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],pj=p=>[dot(p,r),-dot(p,up)],xs=th>=0?1:0;
 const corners=b=>{const o=[];for(let i=0;i<8;i++)o.push([i&1?b.h[0]:b.l[0],i&2?b.h[1]:b.l[1],i&4?b.h[2]:b.l[2]]);return o};
 const faces=b=>{const l=b.l,h=b.h,X=xs?h[0]:l[0];
  return[["top",[[l[0],h[1],l[2]],[h[0],h[1],l[2]],[h[0],h[1],h[2]],[l[0],h[1],h[2]]],1],["front",[[l[0],l[1],h[2]],[h[0],l[1],h[2]],[h[0],h[1],h[2]],[l[0],h[1],h[2]]],.86],
   ["side",[[X,l[1],l[2]],[X,l[1],h[2]],[X,h[1],h[2]],[X,h[1],l[2]]],.7]]};
 /* encuadre */
 const pts=[];B.forEach(b=>corners(b).forEach(p=>pts.push(pj(p))));
 const minX=Math.min(...pts.map(p=>p[0])),maxX=Math.max(...pts.map(p=>p[0])),minY=Math.min(...pts.map(p=>p[1])),maxY=Math.max(...pts.map(p=>p[1]));
 const pad=24,s=Math.min((VW-2*pad)/(maxX-minX||1),(VH-2*pad)/(maxY-minY||1)),ox=pad+(VW-2*pad-(maxX-minX)*s)/2,oy=pad+(VH-2*pad-(maxY-minY)*s)/2;
 const T=p=>{const q=pj(p);return[ox+(q[0]-minX)*s,oy+(q[1]-minY)*s]};
 B.forEach(b=>{b.hull=hull2(corners(b).map(T));b.dep=dot(cen(b).map((v,i)=>v+b.off[i]),dc)});
 /* quién está detrás de quién (solo si sus siluetas se cruzan en pantalla) */
 const detras=(A,C)=>{for(let k=0;k<3;k++){const aL=A.h[k]<=C.l[k]+0.5,cL=C.h[k]<=A.l[k]+0.5;
   if(aL&&dc[k]>1e-9)return true;if(aL&&dc[k]<-1e-9)return false;if(cL&&dc[k]>1e-9)return false;if(cL&&dc[k]<-1e-9)return true}
  return A.dep<C.dep};
 const n=B.length,out=B.map(()=>[]),indeg=B.map(()=>0),pares=[];
 for(let i=0;i<n;i++)for(let j=i+1;j<n;j++){const A=B[i],C=B[j];
  if(A.hull.length<3||C.hull.length<3)continue;
  const reg=clip2(A.hull,C.hull);if(reg.length<3||Math.abs(parea(reg))<2.5)continue;
  const aDet=detras(A,C),back=aDet?i:j,front=aDet?j:i;out[back].push(front);indeg[front]++;pares.push({back,front,reg})}
 const done=new Array(n).fill(false),order=[];
 for(let c=0;c<n;c++){let pick=-1;for(let i=0;i<n;i++)if(!done[i]&&indeg[i]===0&&(pick<0||B[i].dep<B[pick].dep))pick=i;
  if(pick<0){for(let i=0;i<n;i++)if(!done[i]&&(pick<0||B[i].dep<B[pick].dep))pick=i}
  done[pick]=true;order.push(B[pick]);out[pick].forEach(f=>{indeg[f]--})}
 const uid="bl"+(++_uid);
 let svg=`<svg viewBox="0 0 ${VW} ${VH}" style="width:100%;background:linear-gradient(#f8fafc,#eef2f7);border-radius:8px"><defs><filter id="${uid}" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="0.9"/></filter></defs>`;
 const leyenda=[];let k=0;
 if(etiq&&gap>0)order.forEach(b=>{if(esCajon(b.p)&&b.p.role!=="drawer_front")return;const c=cen(b),a=T(c),e=T(c.map((v,i)=>v+b.off[i]));
  svg+=`<line x1="${a[0]}" y1="${a[1]}" x2="${e[0]}" y2="${e[1]}" stroke="#64748b" stroke-width=".8" stroke-dasharray="3 3" opacity=".5"/><circle cx="${a[0]}" cy="${a[1]}" r="1.8" fill="#64748b" opacity=".6"/>`});
 order.forEach(b=>{const fill=ROLCOL[b.p.role]||"#d6b98c";faces(b).forEach(([nm,poly,kk])=>{
  svg+=`<polygon points="${poly.map(p=>T(p).map(v=>fx(v)).join(",")).join(" ")}" fill="${shade(fill,kk)}" stroke="#4b3b2a" stroke-width=".6" stroke-linejoin="round"/>`})});
 let tapadas=0;
 if(fantasma&&gap>0){const vistos=new Set();pares.forEach(q=>{const A=B[q.back],fill=ROLCOL[A.p.role]||"#d6b98c";vistos.add(q.back);
   svg+=`<polygon points="${q.reg.map(p=>p.map(v=>fx(v)).join(",")).join(" ")}" fill="${shade(fill,1.05)}" fill-opacity=".34" stroke="${shade(fill,.5)}" stroke-width="1" stroke-dasharray="3 2" filter="url(#${uid})"/>`});tapadas=vistos.size}
 if(etiq){const num=new Map();main.forEach(b=>{k++;num.set(b,k);leyenda.push({n:k,name:b.p.name})});
  order.forEach(b=>{const c=T(cen(b).map((v,i)=>v+b.off[i]));
   if(num.has(b)){svg+=`<circle cx="${c[0]}" cy="${c[1]}" r="8.5" fill="#0f3d91" stroke="#fff" stroke-width="1.2"/><text x="${c[0]}" y="${c[1]+3.5}" font-size="10" fill="#fff" text-anchor="middle" font-weight="700">${num.get(b)}</text>`}
   else if(b.p.role==="drawer_front"){const t=esc(b.p.grupo||"Cajón"),w=t.length*6.2+10;svg+=`<rect x="${c[0]-w/2}" y="${c[1]-9}" width="${w}" height="18" rx="9" fill="#16a34a" stroke="#fff" stroke-width="1.2"/><text x="${c[0]}" y="${c[1]+3.5}" font-size="10" fill="#fff" text-anchor="middle" font-weight="700">${t}</text>`}})}
 return{svg:svg+"</svg>",leyenda,tapadas,dbg:{order,B,dc,r,up,pj,T,inv:(x,y)=>[(x-ox)/s+minX,(y-oy)/s+minY]}}}

function vista(P,tipo,titulo){
 const B=P.map(p=>({p,...boxOf(p,0)}));if(!B.length)return"";
 const Hh=tipo==="l"?2:0,Vv=tipo==="t"?2:1,Dd=tipo==="f"?2:tipo==="l"?0:1;
 const lo=[0,1,2].map(i=>Math.min(...B.map(b=>b.lo[i]))),hi=[0,1,2].map(i=>Math.max(...B.map(b=>b.hi[i])));
 const sw=hi[Hh]-lo[Hh],sh=hi[Vv]-lo[Vv],m=34,s=Math.min(230/sw,170/sh),w=sw*s,h=sh*s;
 const ord=B.slice().sort((a,b)=>a.lo[Dd]-b.lo[Dd]);
 const rect=b=>{const x=m+(b.lo[Hh]-lo[Hh])*s,ww=(b.hi[Hh]-b.lo[Hh])*s;const y=tipo==="t"?m+(b.lo[Vv]-lo[Vv])*s:m+(hi[Vv]-b.hi[Vv])*s,hh=(b.hi[Vv]-b.lo[Vv])*s;return[x,y,ww,hh]};
 let svg=`<svg viewBox="0 0 ${w+2*m} ${h+2*m-6}" style="width:100%;background:#fff;border:1px solid #e5e7eb;border-radius:8px"><text x="${m}" y="16" font-size="11" font-weight="600" fill="#0f3d91">${titulo}</text>`;
 ord.forEach(b=>{const[x,y,ww,hh]=rect(b);svg+=`<rect x="${x}" y="${y}" width="${Math.max(ww,0.7)}" height="${Math.max(hh,0.7)}" fill="${ROLCOL[b.p.role]||"#ddd"}" fill-opacity=".8" stroke="#333" stroke-width=".7"/>`});
 const vistos=new Set();ord.forEach(b=>{const g=b.p.grupo;if(!g||vistos.has(g)||(b.p.role!=="door"&&b.p.role!=="drawer_front"))return;vistos.add(g);const[x,y,ww,hh]=rect(b);
  if(ww>30&&hh>12)svg+=`<text x="${x+ww/2}" y="${y+hh/2}" font-size="8.5" text-anchor="middle" dominant-baseline="middle" fill="#111">${esc(g)}</text>`});
 return svg+cota(m,m+h+16,m+w,m+h+16,fx(sw),false,9.5)+cota(m+w+16,m,m+w+16,m+h,fx(sh),true,9.5)+"</svg>"}

function planoPieza(p){
 const L=p.largo,W=p.ancho,m=36,s=Math.min(250/L,165/W),w=L*s,h=W*s,X=u=>m+u*s,Y=v=>m+(W-v)*s;
 let svg=`<svg viewBox="0 0 ${w+2*m} ${h+2*m}" style="width:100%;background:#fff;border:1px solid #e5e7eb;border-radius:8px">`;
 svg+=`<rect x="${m}" y="${m}" width="${w}" height="${h}" fill="#faf5ea" stroke="#333" stroke-width="1.2"/>`;
 const us=[0,L],vs=[0,W];p.huecos.forEach(q=>{if(!us.some(x=>Math.abs(x-q.u)<0.6))us.push(q.u);if(!vs.some(x=>Math.abs(x-q.v)<0.6))vs.push(q.v)});
 us.sort((a,b)=>a-b);vs.sort((a,b)=>a-b);
 p.huecos.forEach(q=>{svg+=`<line x1="${X(q.u)}" y1="${m}" x2="${X(q.u)}" y2="${m+h}" stroke="#94a3b8" stroke-width=".4" stroke-dasharray="2 3"/><line x1="${m}" y1="${Y(q.v)}" x2="${m+w}" y2="${Y(q.v)}" stroke="#94a3b8" stroke-width=".4" stroke-dasharray="2 3"/>`});
 p.huecos.forEach(q=>{const c=COL[q.tipo]||"#475569",r=Math.max(3.2,((q.diam||8)*s)/2);
  svg+=`<circle cx="${X(q.u)}" cy="${Y(q.v)}" r="${r}" fill="${q.lugar==="canto"?c:"#fff"}" fill-opacity="${q.lugar==="canto"?.4:.92}" stroke="${c}" stroke-width="1.4"/><text x="${X(q.u)+r+2}" y="${Y(q.v)-r}" font-size="8.5" fill="${c}" font-weight="700">${q.n}</text>`});
 for(let i=0;i<us.length-1;i++){const d=us[i+1]-us[i];svg+=cota(X(us[i]),m+h+16,X(us[i+1]),m+h+16,d*s>22?fx(d):"",false,9)}
 for(let i=0;i<vs.length-1;i++){const d=vs[i+1]-vs[i];svg+=cota(m-16,Y(vs[i]),m-16,Y(vs[i+1]),d*s>22?fx(d):"",true,9)}
 return svg+"</svg>"}

function tablaHuecos(p){return `<table class="pl-tbl"><tr><th>N°</th><th>←</th><th>↑</th><th>Qué</th><th>Ø</th><th>Prof.</th></tr>
 ${p.huecos.map(q=>`<tr title="${esc(q.union)}"><td><b style="color:${COL[q.tipo]||"#475569"}">${q.n}</b></td><td>${fx(q.u)}</td><td>${fx(q.v)}</td><td>${TLBL[q.tipo]||q.tipo} · ${q.lugar==="canto"?"canto "+({izq:"izq.",der:"der.",inf:"inf.",sup:"sup."})[q.canto]:"cara"}</td><td>${q.diam??"ficha"}</td><td>${q.prof??"ficha"}</td></tr>`).join("")}</table>`}

const base=n=>n.replace(/\s*(copia)?\s*\d*$/i,"").trim()||n;
function agrupar(piezas){const m=new Map();piezas.filter(p=>p.huecos.length).forEach(p=>{
 const k=[p.largo,p.ancho,p.espesor,p.huecos.map(h=>[h.lugar,h.canto||"",h.u,h.v,h.tipo,h.diam||""].join(":")).join(",")].join("|");
 if(!m.has(k))m.set(k,{p,n:0,nombres:{}});const o=m.get(k);o.n++;const b=base(p.nombre);o.nombres[b]=(o.nombres[b]||0)+1});return[...m.values()]}

const PASOS=["Corta las piezas (paso 5) y pega los tapacantos.","Perfora cada pieza con su plano; prueba antes en un retazo.","Arma cada cajón por separado (grupos “Cajón N”).","Arma el cuerpo: laterales + base, luego divisiones y por último la tapa. Revisa la escuadra.","Coloca fondo y correderas; monta los cajones.","Instala placas y bisagras, cuelga las puertas y pon los tiradores."];

function cuerpoPlanos(){const r=S.planos;if(!r)return"";let h="";
 r.muebles.forEach(mu=>{const real=S.proy.muebles.find(x=>x.id===mu.id);const P=(real?real.panels:[]).filter(p=>!p.exclude_from_cutlist);if(!P.length)return;
  const B=P.map(p=>boxOf(p,0)),lo=[0,1,2].map(i=>Math.min(...B.map(b=>b.lo[i]))),hi=[0,1,2].map(i=>Math.max(...B.map(b=>b.hi[i])));
  const mats=[...new Set(P.map(p=>p.material_id))];
  const gap=Math.min(S.plGap,Math.max(...[0,1,2].map(i=>hi[i]-lo[i]))*0.2);
  const ex=isoSVG(P,gap,S.plDeg,true,780,470,S.plGhost),as=isoSVG(P,0,S.plDeg,false,320,210,false);
  const cnt={};mu.piezas.forEach(p=>p.huecos.forEach(q=>{if(q.lugar==="cara")cnt[q.tipo]=(cnt[q.tipo]||0)+1}));
  const grp=agrupar(mu.piezas),sin=mu.piezas.filter(p=>!p.huecos.length);
  h+=`<div class="pl-mueble"><div class="pl-head"><h2>${esc(mu.nombre)}</h2><span class="chip">${fx(hi[0]-lo[0])} × ${fx(hi[1]-lo[1])} × ${fx(hi[2]-lo[2])} mm (ancho × alto × prof.)</span><span class="chip">${P.length} piezas</span>${mu.copias>1?`<span class="chip">× ${mu.copias} copias iguales</span>`:""}<span class="chip">${mats.map(esc).join(" · ")}</span></div>
  <div class="pl-top"><div class="pl-card"><h3>Vista explotada: cada pieza separada ~${Math.round(gap/10)} cm</h3>${ex.svg}
   <div class="lg">${ex.leyenda.map(l=>`<span><b>${l.n}</b>${esc(l.name)}</span>`).join("")}</div>
   <div class="help" style="margin:4px 0 0;font-size:11px">Las líneas punteadas van de cada pieza a su lugar en el mueble armado. ${S.plGhost&&ex.tapadas?`Lo que queda <b>detrás</b> de otra pieza se ve difuminado con borde punteado (${ex.tapadas} pieza${ex.tapadas===1?"":"s"} parcialmente tapada${ex.tapadas===1?"":"s"}). `:""}Cajones y puertas llevan su etiqueta verde.</div></div>
  <div class="pl-col"><div class="pl-card"><h3>Mueble armado</h3>${as.svg}</div>
   <div class="pl-card"><h3>Orden de armado</h3><div class="pasos">${PASOS.map((t,i)=>`<div><b>${i+1}</b><span>${t}</span></div>`).join("")}</div></div>
   <div class="pl-card"><h3>Perforaciones de este mueble</h3>${Object.entries(cnt).map(([k,v])=>`<span class="hw"><i style="background:${COL[k]||"#475569"}"></i>${TLBL[k]||k}: <b>${v}</b></span>`).join("")||'<span class="help">Sin perforaciones calculadas.</span>'}<div class="help" style="margin:4px 0 0;font-size:11px">Cantidades por cada copia del mueble.</div></div></div></div>
  <div class="pl-card" style="margin-bottom:10px"><h3>Vistas con medidas (mm)</h3><div class="v3">${vista(P,"f","Frontal")}${vista(P,"l","Lateral")}${vista(P,"t","Planta")}</div></div>
  <h3 style="margin:6px 2px;color:#0f3d91">Planos de perforado <span class="help" style="font-weight:400">· las piezas iguales van juntas · ← medida desde el borde izquierdo, ↑ desde el borde inferior · hueco = cara, relleno = canto</span></h3>
  <div class="pl-grid">${grp.map(g=>{const p=g.p,nom=Object.entries(g.nombres).map(([k,v])=>v>1?`${esc(k)} ×${v}`:esc(k)).join(", ");
   return `<div class="pl-card"><h3>${nom}${g.n>1?` <span class="badge o">${g.n} piezas iguales</span>`:""}</h3><div class="help" style="margin:0 0 4px;font-size:11px">${fx(p.largo)} × ${fx(p.ancho)} × ${fx(p.espesor)} mm · ${esc(p.material)}</div>${planoPieza(p)}${tablaHuecos(p)}</div>`}).join("")}</div>
  ${sin.length?`<p class="help" style="margin:8px 2px"><b>Sin perforaciones en este plano:</b> ${[...new Set(sin.map(p=>base(p.nombre)))].map(esc).join(", ")}. (Fondos, correderas y soportes de repisa: sigue las instrucciones de su fabricante.)</p>`:""}</div>`});
 return h}

function pintarPlanos(){const b=document.getElementById("pl-body");if(b)b.innerHTML=cuerpoPlanos()}
async function vPlanos(){
 sec.innerHTML='<div class="card"><p class="help">Preparando planos…</p></div>';await guardarYa();
 const r=await run(()=>api("POST",`/api/projects/${S.pid}/planos`));if(!r){sec.innerHTML='<div class="card">No se pudieron generar los planos.</div>';return}
 S.planos=r;
 sec.innerHTML=`<div class="card noprint"><h2 style="margin-top:0">Paso 6 · Planos para fabricar y armar</h2>
 <p class="help" style="margin:0 0 8px">Cada mueble tiene: <b>vista explotada</b> (cada pieza separada en el aire para ver dónde va), el mueble armado, el orden de armado, vistas con medidas y un <b>plano de perforado</b> por tipo de pieza (distancias de tornillos, tarugos y cazoletas desde los bordes). El diámetro y la profundidad salen de tu lista de Herrajes; si no los cargaste dice “ficha”. Los detalles finos mandan en la ficha del fabricante.</p>
 <div class="ctl"><label class="ck" style="margin:0">Separación en el aire: <input type="range" id="pl-gap" min="30" max="250" step="10" value="${S.plGap}" style="width:160px"> <b id="pl-gapv">${S.plGap} mm</b></label>
 <label class="ck" style="margin:0">Ángulo: <select id="pl-deg" style="width:auto"><option value="35">esquina derecha</option><option value="-35">esquina izquierda</option></select></label>
 <label class="ck" style="margin:0"><input type="checkbox" id="pl-gh" ${S.plGhost?"checked":""}> Ver difuminado lo que queda detrás</label>
 <button class="b" onclick="window.print()">🖨 Imprimir / guardar PDF</button><button class="b g" onclick="go('resultados')">← Resultados</button></div>
 <div class="help" style="margin:8px 0 0;font-size:12px"><b>Colores:</b> <span class="hw"><i style="background:#2563eb"></i>Confirmat / tornillo</span><span class="hw"><i style="background:#16a34a"></i>Tarugo</span><span class="hw"><i style="background:#7c3aed"></i>Minifix</span><span class="hw"><i style="background:#9333ea"></i>Perno de anclaje</span><span class="hw"><i style="background:#0891b2"></i>Tornillo oculto</span><span class="hw"><i style="background:#dc2626"></i>Cazoleta de bisagra</span></div>
 ${(r.avisos||[]).map(a=>`<div class="al aviso">${esc(a)}</div>`).join("")}</div><div id="pl-body"></div>`;
 const gp=document.getElementById("pl-gap"),dg=document.getElementById("pl-deg"),gh=document.getElementById("pl-gh");dg.value=String(S.plDeg);
 gp.oninput=function(){S.plGap=Number(gp.value);document.getElementById("pl-gapv").textContent=S.plGap+" mm";pintarPlanos()};
 dg.onchange=function(){S.plDeg=Number(dg.value);pintarPlanos()};
 gh.onchange=function(){S.plGhost=gh.checked;pintarPlanos()};
 pintarPlanos()}
window.vPlanos=vPlanos;window.__isoSVG=isoSVG;
if(S.pid&&S.tab==="diseno"&&document.getElementById("cvw"))montar();
})();
