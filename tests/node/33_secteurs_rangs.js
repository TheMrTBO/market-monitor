// Onglet Secteurs, vue « Rangs » du bloc Rotation (26/12/2026) : rangs TI65 des groupes recalculés indépendamment, vues Top / Entrés /
// Sortis, fenêtres, courbe à la bonne hauteur, bascule vers la carte, recherche.
const fs=require('fs'),vm=require('vm');
require('./lib/fixtures');
const html=fs.readFileSync('stockbee_dashboard.html','utf8');
const main=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].pop()[1];
function boot(ls,opts={}){
  // antérieur à la refonte du 27/10/2026 : vue TradingView sur Secteurs, carte ouverte (défauts actuels : Leaders actifs, carte repliée ; test 23)
  if(!('mm.tvnav' in ls))ls['mm.tvnav']=JSON.stringify({lvl:'sec',sec:'all',ind:null});
  if(!('mm.rrgopen' in ls))ls['mm.rrgopen']='1';
  if(!('mm.rkmode' in ls))ls['mm.rkmode']='rk';
  const L={},els={},DL={};let fillC='',strokeC='';const R={},Sx={},M={};
  const mkCtx=id=>new Proxy({},{get:(t,k)=>k==='measureText'?()=>({width:10}):
    k==='fillRect'?(x,y,w,h)=>{(R[id]=R[id]||[]).push([fillC,x,y,w,h]);}:
    k==='moveTo'?(x,y)=>{(M[id]=M[id]||[]).push([x,y]);}:
    k==='stroke'?()=>{(Sx[id]=Sx[id]||{})[strokeC]=((Sx[id]||{})[strokeC]||0)+1;}:()=>{},
    set:(t,k,v)=>{if(k==='fillStyle')fillC=v;if(k==='strokeStyle')strokeC=v;return true;}});
  const mkEl=id=>({id,children:[],style:{},classList:{_s:new Set(),add(c){this._s.add(c);},remove(c){this._s.delete(c);},toggle(){}},className:'',_h:'',dataset:{},hidden:false,value:'',tagName:'DIV',
    set innerHTML(v){this._h=v;},get innerHTML(){return this._h;},appendChild(c){this.children.push(c);return c;},addEventListener(e,f){(L[id]=L[id]||{})[e]=f;},
    setAttribute(){},querySelector(){return mkEl('q');},querySelectorAll(){return [];},getContext(){return mkCtx(id);},setPointerCapture(){},contains:()=>false,
    parentElement:{getBoundingClientRect:()=>({left:0,top:0})},clientWidth:900,clientHeight:500,offsetWidth:100,scrollIntoView(){},
    getBoundingClientRect:()=>({left:0,top:0,right:900,bottom:500,width:900,height:500}),set textContent(v){this._t=v;},get textContent(){return this._t;},set onclick(f){this._c=f;}});
  const $=id=>els[id]||(els[id]=mkEl(id));
  let seq=0;
  const document={getElementById:$,createElement:()=>mkEl('n'+(++seq)),querySelector:()=>mkEl('w'),body:Object.assign(mkEl('body'),{dataset:{}}),documentElement:{scrollWidth:1200},querySelectorAll:()=>[],
    addEventListener(e,f){(DL[e]=DL[e]||[]).push(f);}};
  const sb={document,devicePixelRatio:1,matchMedia:()=>({addEventListener(){}}),ResizeObserver:class{observe(){}},localStorage:{getItem:k=>ls[k]??null,setItem:(k,v)=>{ls[k]=v;}},
    requestAnimationFrame:f=>{f();return 1;},cancelAnimationFrame(){},addEventListener(){},
    getComputedStyle:()=>({getPropertyValue:k=>({'--cup':'#f6e24b','--cdown':'#cf5148','--cbg':'#000000','--cgrid':'#1c1c1c','--ctext':'#9aa0a6','--ccross':'#d6d6d6'})[k]||'#000'}),setTimeout,clearTimeout,console};
  sb.window=sb;vm.createContext(sb);
  for(const f of (opts.files||["config_data.js","stockbee_data.js","prices_data.js","btc_data.js","vix_data.js","sectors_data.js","industries_data.js","tickers_data.js"].concat(fs.existsSync("short_data.js")?["short_data.js"]:[])))vm.runInContext(fs.readFileSync(f,'utf8'),sb);
  vm.runInContext('MM_CONFIG.sectors.rrg.shown=true;',sb);   // carte retirée de la page le 27/10/2026 (config shown = false) : testée réactivée
  if(!opts.rrgDefault)vm.runInContext('MM_CONFIG.sectors.rrg.default_level="sec";',sb);   // contrôles écrits pour la carte des secteurs ; défaut « ind » depuis le 06/12/2026 : opts.rrgDefault
  if(opts.after)vm.runInContext(opts.after,sb);
  vm.runInContext(main,sb);
  return {L,els,DL,R,Sx,M,sb,$,document};
}

let bad=0; const ok=(label,cond,extra)=>{ if(!cond)bad++; console.log((cond?'ok    ':'Error ')+label+(extra!==undefined?' : '+extra:'')); };
const un=s=>s.replace(/&#39;/g,"'").replace(/&quot;/g,'"').replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&amp;/g,'&');
// historique 9M fabriqué (absent de la copie figée), régulier : un groupe sur quatre a des 9M ; un sur huit n'en a plus depuis 5 séances
const NINE=`{const c=Object.fromEntries(TICKERS.cols.map((x,i)=>[x,i])),K=new Map(INDUSTRIES.industries.map((g,i)=>[g.k,i])),N=INDUSTRIES.dates.length,days=INDUSTRIES.dates.map(()=>[]);
  TICKERS.rows.forEach((r,i)=>{if(!r[c.kept])return;const g=K.get(TICKERS.inds[r[c.ind]][0]);if(g==null||g%4)return;
    for(let k=N-30;k<N;k++)if((i*7+k*5)%23===0&&!(g%8===0&&k>=N-5))days[k].push([r[c.s],g,i%3?0:1]);});
  INDUSTRIES.nine={start:0,days};}`;
const ls={'mm.secview':'tv'},A=boot(ls,{rrgDefault:true,after:NINE}); A.L.tabs.click({target:{closest:()=>({dataset:{tab:'sec'}})}});
const IND=A.sb.INDUSTRIES,CFG=A.sb.MM_CONFIG,RK=CFG.sectors.rrg.ranks,e=IND.dates.length-1,G=IND.industries.filter(x=>x.n>=CFG.industries.min_members);
const mean=(c,k,n)=>{const w=c.slice(k-n+1,k+1);return w.length<n||w.some(v=>v==null)?null:w.reduce((a,b)=>a+b,0)/n;};
const ranks=k=>{const o=G.map(g=>{const a=mean(g.c,k,CFG.ti65.short),b=mean(g.c,k,CFG.ti65.long);return [g.k,a==null||b==null?null:a/b];}).filter(x=>x[1]!=null).sort((x,y)=>y[1]-x[1]);return new Map(o.map((x,i)=>[x[0],i+1]));};
const drawn=()=>[...A.$('rkCh')._h.matchAll(/data-rk="([^"]+)"/g)].map(m=>un(m[1])), press=d=>A.L.rkBar.click({target:{closest:()=>({dataset:d})}});
const now=ranks(e),b21=ranks(e-21),b7=ranks(e-7),T=RK.threshold;
ok('vue Rangs par défaut, carte masquée',!A.$('rkBox').hidden&&A.$('rrgMap').hidden===true&&/rang TI65 des groupes/.test(A.$('rrgWhat')._t),A.$('rrgWhat')._t);
ok('Top '+RK.top_n+' : les premiers du jour, dans l\'ordre',JSON.stringify(drawn())===JSON.stringify([...now].slice(0,RK.top_n).map(x=>x[0])),drawn().slice(0,3).join(', '));
{ const H=A.$('rkCh')._h.split('data-rk="').slice(1), R=Array.from({length:22},(_,i)=>ranks(e-21+i)), y0=r=>10+(r-1)*RK.row_px;
  const bad1=H.filter(h=>{const k=un(h.match(/^[^"]+/)[0]),P=h.match(/<path d="([^"]+)"/)[1].split(/[ML]/).slice(1).map(p=>+p.split(' ')[1]),want=R.map(m=>m.get(k)).filter(v=>v!=null);
    return P.length!==want.length||P.some((y,i)=>want[i]>RK.max_rank?!(y>y0(RK.max_rank)):Math.abs(y-y0(want[i]))>.06);});
  ok('chaque courbe : une hauteur par séance = son rang recalculé (bande compressée après '+RK.max_rank+')',H.length>=RK.top_n&&!bad1.length,H.length+' courbes, 22 séances'); }
const inn=(p)=>[...now].filter(([k,r])=>p.has(k)&&r<=T&&p.get(k)>T), out=(p)=>[...now].filter(([k,r])=>p.has(k)&&r>T&&p.get(k)<=T);
const same=(L,p,s)=>{const D=drawn(),S=new Set(L.map(x=>x[0])),mv=D.map(k=>s*(p.get(k)-now.get(k)));return D.length===Math.min(RK.max_lines,L.length)&&D.every(k=>S.has(k))&&mv.every((v,i)=>!i||mv[i-1]>=v);};
press({rkview:'in'}); ok('Entrés sur 21 séances, plus gros gains d\'abord',same(inn(b21),b21,1),drawn().length+' / '+inn(b21).length);
press({rkview:'out'}); ok('Sortis sur 21 séances, plus grosses pertes d\'abord',same(out(b21),b21,-1),drawn().length+' / '+out(b21).length);
press({rkwin:'7'}); ok('Sortis sur 7 séances (choix mémorisés)',same(out(b7),b7,-1)&&ls['mm.rkwin']==='7'&&ls['mm.rkview']==='out',drawn().length+' / '+out(b7).length);
ok('carte mise de côté : pas de bouton Carte, ancien choix « map » ignoré',!/data-rkmode="map"/.test(A.$('rkBar')._h)&&(()=>{const M=boot({'mm.secview':'tv','mm.rkmode':'map'},{rrgDefault:true});M.L.tabs.click({target:{closest:()=>({dataset:{tab:'sec'}})}});return !M.$('rkBox').hidden&&M.$('rrgMap').hidden===true;})());
{ const Z=boot({'mm.secview':'tv','mm.rkmode':'tab','mm.rkfilt':'constructor','mm.rkview':'toString','mm.rktsort':'zz:9','mm.rktcols':'{bad','mm.tvnav':JSON.stringify({lvl:'stk',sec:'all',ind:'Groupe supprimé'})},{rrgDefault:true,after:NINE});
  Z.L.tabs.click({target:{closest:()=>({dataset:{tab:'sec'}})}}); const h=Z.$('rkTab')._h;
  ok('choix mémorisés illisibles ou groupe supprimé : valeurs par défaut',new RegExp('data-rkf="'+RK.table.default_filter+'" aria-pressed="true"').test(h)&&/data-rks="n9" class="on"/.test(h)); }
// vue Tableau (recentrée sur les 9M le 27/12/2026)
{ press({rkmode:'tab'}); const RT=RK.table, AC=CFG.sectors.actifs, NI=IND.nine, W=AC.nine_window;
  const cells=()=>[...A.$('rkTab')._h.matchAll(/<tr class="rkr[^"]*"[^>]*data-rko="([^"]+)"[^>]*>([\s\S]*?)<\/tr>/g)].map(m=>{const c=m[2].split('<td ').slice(1),t=c.map(x=>x.replace(/^[^>]*>/,'').replace(/<i class="car">[^<]*<\/i>/,'').replace(/<[^>]+>/g,' ').replace(/\s+/g,' ').trim());return {k:un(m[1]),v:t.slice(1),cl:c.slice(1).map(x=>x.match(/class="([^"]*)"/)[1]),z:(m[2].match(/rkz z-(\w+)/)||[])[1]||null};});
  const hit=(a,L=A.L)=>L.rkTab.click({target:{closest:s=>a[s]?{dataset:a[s]}:null}}), sortBy=c=>hit({'[data-rks]':{rks:c}});
  // recalcul indépendant : titres distincts en 9M par groupe sur W séances, et dernière séance de chacun
  const last=new Map(); for(let k=e-W+1;k<=e;k++)for(const [s,ii] of NI.days[k-NI.start]||[]){const g=IND.industries[ii].k;if(!last.has(g))last.set(g,new Map());last.get(g).set(s,k);}
  const n9=g=>(last.get(g.k)||new Map()).size, r9=g=>[...(last.get(g.k)||new Map()).values()].filter(k=>k>e-RT.recent_sessions).length;
  const act=G.filter(g=>now.has(g.k)&&n9(g)>=AC.nine_min&&100*n9(g)/g.n>=AC.nine_share&&r9(g)>=RT.recent_min).sort((x,y)=>n9(y)-n9(x)||r9(y)-r9(x)||now.get(x.k)-now.get(y.k));
  ok('Tableau : 9M actifs par défaut, triés par nombre de 9M',A.$('rkBox').hidden===true&&!A.$('rkTab').hidden&&act.length>1&&G.some(g=>n9(g)>=AC.nine_min&&!r9(g))&&JSON.stringify(cells().map(r=>r.k))===JSON.stringify(act.map(g=>g.k)),act.length+' groupes');
  ok('chaque groupe actif porte une zone',cells().every(r=>['rev','both','neuf'].includes(r.z)));
  hit({'[data-rkf]':{rkf:'all'}}); ok('Tous : '+RT.rows+' lignes, choix mémorisé',cells().length===RT.rows&&ls['mm.rkfilt']==='all');
  hit({'[data-rka]':{rka:'1'}}); const all=cells(), N=now.size, X=Math.round(N*RT.extreme_pct/100), by=new Map(G.map(g=>[g.k,g]));
  const pr=RT.horizons.map(h=>e<h.sessions?null:new Map(G.filter(g=>now.has(g.k)&&g.c[e-h.sessions]).map(g=>[g.k,g.c[e]/g.c[e-h.sessions]]).sort((a,b)=>b[1]-a[1]).map((x,i)=>[x[0],i+1])));
  const t9=g=>{const n=n9(g),r=r9(g);return n?`${n} /${g.n} ${r} ${RT.recent[r>1?1:0]}`:`0/${g.n}`;};
  ok('tous les groupes : 9M, récents, rang TI65 et rang de chaque horizon recalculés',all.length===N&&all.every(r=>r.v[0]===t9(by.get(r.k))&&+r.v[1]===now.get(r.k)&&pr.every((m,i)=>r.v[2+i]===(m?String(m.get(r.k)):'—'))),N+' groupes');
  ok('couleur : les '+X+' premiers et les '+X+' derniers seulement',all.every(r=>{const v=+r.v[2],c=r.cl[2];return /pos/.test(c)===(v<=X)&&/neg/.test(c)===(v>N-X);}));
  sortBy('h0'); const s1=cells().map(r=>+r.v[2]); sortBy('h0'); const s2=cells().map(r=>+r.v[2]);
  ok('tri par 1 semaine, puis sens inverse (mémorisé)',s1[0]===1&&s2[0]===N&&s1.every((v,i)=>!i||s1[i-1]<=v)&&ls['mm.rktsort']==='h0:-1');
  const k=act[0].k, TK=A.sb.TICKERS, cs=TK.cols.indexOf('s'), cc=TK.cols.indexOf('cap'), cap=s=>(TK.rows.find(r=>r[cs]===s)||[])[cc]||0;
  hit({'[data-rk9]':{rk9:k},'[data-rko]':{rko:k}}); const P=[...A.$('rkTab')._h.matchAll(/class="rkp( old)?"[^>]*data-pop="([^"]+)" data-popd="([^"]+)"/g)];
  ok('toucher la case 9M : ses titres en 9M, par capitalisation, les anciens grisés',(P.length===n9(act[0])&&P.every((m,i)=>(!i||cap(un(P[i-1][2]))>=cap(un(m[2])))&&IND.dates.indexOf(m[3])===last.get(k).get(un(m[2]))&&!!m[1]===(last.get(k).get(un(m[2]))<=e-RT.recent_sessions))&&/data-rkcopy/.test(A.$('rkTab')._h)),k+' : '+P.length+' titres');
  hit({'[data-rk9]':{rk9:k},'[data-rko]':{rko:k}}); ok('retoucher la case : replié',!/class="rkd"/.test(A.$('rkTab')._h));
  { const o=['h1','ti','n9','h0'],B=boot({'mm.secview':'tv','mm.rkmode':'tab','mm.rktcols':JSON.stringify(o)},{rrgDefault:true,after:NINE}); B.L.tabs.click({target:{closest:()=>({dataset:{tab:'sec'}})}});
    const h=B.$('rkTab')._h, r=h.match(/<tr class="rkr[^>]*data-rko="([^"]+)"[^>]*>([\s\S]*?)<\/tr>/), v=r[2].split('<td ').slice(1).map(x=>x.replace(/^[^>]*>/,'').replace(/<[^>]+>/g,' ').trim());
    ok('ordre des colonnes mémorisé : en-têtes et cellules',JSON.stringify([...h.matchAll(/data-rks="(\w+)"/g)].map(m=>m[1]))===JSON.stringify(o)&&+v[2]===now.get(un(r[1]))&&/^\d+/.test(v[3])&&/récent/.test(v[3])); }
  ls['mm.tvnav']='{}'; hit({'[data-rko]':{rko:k}}); ok('toucher le groupe : ses actions dans le Classement',JSON.parse(ls['mm.tvnav']).ind===k,k);
  const O=boot({'mm.secview':'tv','mm.rkmode':'tab'},{rrgDefault:true}); O.L.tabs.click({target:{closest:()=>({dataset:{tab:'sec'}})}});
  ok('sans historique 9M : tous les groupes, dit en clair',O.$('rkTab')._h.includes(RT.no_nine.replace(/'/g,'&#39;'))||O.$('rkTab')._h.includes(RT.no_nine)); }
{ const TK=A.sb.TICKERS,c=Object.fromEntries(TK.cols.map((x,i)=>[x,i])),top=new Set([...now].slice(0,RK.top_n).map(x=>x[0]));
  const r=TK.rows.find(r=>r[c.kept]&&now.has(TK.inds[r[c.ind]][0])&&!top.has(TK.inds[r[c.ind]][0])),g=TK.inds[r[c.ind]][0];
  const B=boot({'mm.secview':'tv','mm.srch':r[c.s]},{rrgDefault:true}); B.L.tabs.click({target:{closest:()=>({dataset:{tab:'sec'}})}});
  const H=un(B.$('rkCh')._h); ok('recherche : le groupe du ticker tracé en plus du Top',H.includes('class="rkl lk" data-rk="'+g+'"'),r[c.s]+' → '+g); }
if(bad) console.log('Error : '+bad+' contrôle(s) en échec');
