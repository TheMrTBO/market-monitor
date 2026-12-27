// Onglet Secteurs, refonte du 27/10/2026 : bloc « Groupes actifs » (phase du jour, alerte, groupes neufs et chauds, 9M par groupe, Réveil ; pionniers retirés le 31/10/2026),
// case « Thèmes chauds », niveau « Leaders actifs » de la vue TradingView (leaders des groupes neufs ou chauds, triés par gain sur
// 21 séances, limite et « + N autres », filtre par groupe, graphique), carte de rotation repliée par défaut, ancien fichier sans
// groupes actifs. États recalculés indépendamment depuis les champs du robot (industries[].g / l, themes[], leaders.days).
const fs=require('fs'),vm=require('vm');
require('./lib/fixtures');   // industries_data.js, tickers_data.js, industries/ : copie figée (tests/fixtures/)
const html=fs.readFileSync('stockbee_dashboard.html','utf8');
const main=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].pop()[1];
function boot(ls,opts={}){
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
    requestAnimationFrame:f=>{f();return 1;},cancelAnimationFrame(){},addEventListener(){},innerHeight:800,
    getComputedStyle:()=>({getPropertyValue:k=>({'--cup':'#f6e24b','--cdown':'#cf5148','--cbg':'#000000','--cgrid':'#1c1c1c','--ctext':'#9aa0a6','--ccross':'#d6d6d6'})[k]||'#000'}),setTimeout,console};
  sb.window=sb;vm.createContext(sb);
  for(const f of (opts.files||["config_data.js","stockbee_data.js","prices_data.js","btc_data.js","vix_data.js","sectors_data.js","industries_data.js","tickers_data.js"]))vm.runInContext(fs.readFileSync(f,'utf8'),sb);
  // cases d'avant l'audit du 31/10/2026 (code toujours là, réactivable par la config) : ce test les vérifie ; défaut actuel : opts.tiles=false
  if(opts.tiles!==false)vm.runInContext('MM_CONFIG.sectors.kpis.tiles=["sec","ind","rot","rr","stk","th"];',sb);
  if(!opts.rrgDefault)vm.runInContext('MM_CONFIG.sectors.rrg.default_level="sec";',sb);   // contrôles écrits pour la carte des secteurs ; défaut « ind » depuis le 06/12/2026 : opts.rrgDefault
  if(opts.after)vm.runInContext(opts.after,sb);
  vm.runInContext('MM_CONFIG.sectors.rrg.ranks.map_shown=true;',sb);   // carte mise de côté le 26/12/2026 : testée réactivée
  vm.runInContext(main,sb);
  return {L,els,DL,R,Sx,M,sb,$,document};
}
const strip=h=>String(h||'').replace(/<[^>]+>/g,' ').replace(/\s+/g,' ').trim();
let bad=0; const ok=(label,cond,extra)=>{ if(!cond)bad++; console.log((cond?'ok    ':'Error ')+label+(extra!==undefined?' : '+extra:'')); };
const heads=A=>[...A.$('secHead')._h.matchAll(/<th[^>]*data-c="([^"]+)"[^>]*>/g)].map(m=>m[1]);
const rows=A=>[...A.$('secRows')._h.matchAll(/<tr data-s="([^"]+)"[^>]*>(.*?)<\/tr>/g)].map(m=>({s:m[1].replace(/&amp;/g,'&'),h:m[2],cells:[...m[2].matchAll(/<td[^>]*>(.*?)<\/td>/g)].map(x=>strip(x[1]))}));
const tab=A=>A.L.tabs.click({target:{closest:()=>({dataset:{tab:'sec'}})}});
const view=(A,v)=>A.L.secView.click({target:{closest:()=>({dataset:{v},disabled:false})}});
const kp=A=>[...A.$('secKpis')._h.matchAll(/<div class="kpi([^"]*)" data-sk="([^"]+)"[^>]*>([\s\S]*?)(?=<div class="kpi|$)/g)].map(m=>({k:m[2],t:strip(m[3]),h:m[3]}));
const val=c=>strip((c.h.match(/<div class="val">([\s\S]*?)<\/div>/)||[])[1]);
const actClick=(A,ds)=>A.L.secAct.click({target:{closest:()=>({dataset:ds})}});
const tip=(A,id)=>{A.DL.click.forEach(f=>f({target:{closest:sel=>sel==='.tipbtn'?{dataset:{tip:id},setAttribute(){},getBoundingClientRect:()=>({left:0,bottom:0})}:null},stopPropagation(){},preventDefault(){}}));return strip(A.$('pop')._h);};
const sc=(c,e)=>{if(e<64)return null;let s7=0,s65=0;for(let i=e-64;i<=e;i++){if(c[i]==null)return null;s65+=c[i];if(i>e-7)s7+=c[i];}return s7/7/(s65/65);};

// --- fichiers d'actions des industries des leaders de la dernière séance (les fixtures n'en ont que 4) : cours fabriqués
const IND0=JSON.parse(fs.readFileSync('industries_data.js','utf8').replace(/^window\.INDUSTRIES = /,'').replace(/;\s*$/,''));
const D0=IND0.leaders.days[IND0.leaders.days.length-1], need=new Map();
D0.forEach(([s,ii])=>{const f=IND0.industries[ii].f;if(!need.has(f))need.set(f,[]);need.get(f).push(s);});
const NB=120, fdates=IND0.dates.slice(-NB);
const mkFile=syms=>({asof:IND0.asof,dates:fdates,vu:1000,rows:syms.map((s,j)=>{const c=fdates.map((_,i)=>+(10+j+i*0.1).toFixed(2));
  return [s,s+' Inc.',1e9*(j+1),c,c.map(()=>500),c.map(v=>v*0.99),c.map(v=>v*1.02),c.map(v=>v*0.98)];})});
const files=`window.TV_STOCKS=window.TV_STOCKS||{};`+[...need].map(([f,syms])=>`window.TV_STOCKS[${JSON.stringify(f)}]=${JSON.stringify(mkFile(syms))};`).join('');

// 02/11/2026 : Leaders actifs replié par défaut hors Expansion (open_phases) ; ouvert ici pour tester son contenu
const ls={'mm.secview':'tv','mm.fold.act@def':'0','mm.fold.act@exp':'0'}, A=boot(ls,{after:files});
const IND=A.sb.INDUSTRIES, CFG=A.sb.MM_CONFIG, AC=CFG.sectors.actifs, N=IND.dates.length, e=N-1, min=CFG.industries.min_members;
{ const D0=boot({'mm.secview':'tv'},{after:files}); tab(D0); const h0=D0.$('secAct')._h;
  ok('Leaders actifs dans le Classement : replié par défaut hors Expansion, avec la raison (config)',D0.$('secAct').hidden===false&&/data-actfold="1" aria-expanded="(true|false)"/.test(h0)
     &&(h0.includes('aria-expanded="false"')===!AC.open_phases.includes((CFG.phases.phase.find(p=>strip(D0.$('frisePh')._h).includes(p.name))||{}).key))&&!/data-drag="act"/.test(h0)&&!/data-actgo/.test(h0)); }
tab(A);

// --- recalcul indépendant : chaud, neuf, leaders actifs à la dernière séance
const G=IND.industries.map((x,i)=>({key:'i:'+x.k,k:x.k,kind:'ind',i,n:x.n,c:x.c,b:x.b,sig:x.g,l:x.l})).concat(IND.themes.map(t=>({key:'t:'+t.k,k:t.k,kind:'th',n:t.n,c:t.c,b:t.b,sig:t.h,l:t.l,m:new Set(t.m)}))).filter(g=>g.n>=min);
const hotMemo=new Map();
const hotAt=k=>{if(hotMemo.has(k))return hotMemo.get(k);const s=G.filter(g=>g.kind==='ind').map(g=>sc(g.c,k)).filter(v=>v!=null).sort((a,b)=>b-a);
  const thr=s.length?s[Math.max(1,Math.ceil(s.length*CFG.tickers.hot_top_pct/100))-1]:Infinity;
  const set=new Set(G.filter(g=>{const v=sc(g.c,k);return v!=null&&v>1&&v>=thr&&g.b&&g.b[k]!=null&&g.b[k]>=CFG.tickers.hot_min_breadth;}).map(g=>g.key));hotMemo.set(k,set);return set;};
const neufAt=(g,k)=>{if(g.sig[k]!=='1')return false;let s0=k;while(s0>0&&g.sig[s0-1]==='1')s0--;if(k-s0>AC.neuf_window||s0-AC.fresh_sessions<0)return false;
  for(let j=s0-AC.fresh_sessions;j<s0;j++)if(g.sig[j]==='1'||hotAt(j).has(g.key))return false;return true;};
const act=G.filter(g=>hotAt(e).has(g.key)||neufAt(g,e)), actKeys=new Set(act.map(g=>g.key)), neufs=G.filter(g=>neufAt(g,e));
const day=IND.leaders.days[e-IND.leaders.start];
const exp=day.filter(([s,ii])=>actKeys.has('i:'+IND.industries[ii].k)||act.some(g=>g.kind==='th'&&g.m.has(s))).sort((a,b)=>b[2]-a[2]||(a[0]<b[0]?-1:1));
ok('fixture : au moins un groupe actif et des leaders actifs à la dernière séance',act.length>0&&exp.length>0,act.length+' groupes, '+exp.length+' leaders');

// --- niveau par défaut : Leaders actifs (première visite de la vue TradingView)
ok('vue TradingView sans navigation mémorisée : Leaders actifs',/data-act="1" class="on"/.test(A.$('secFilt')._h)&&/leaders actifs/.test(A.$('secMeta')._t||''),strip(A.$('secFilt')._h).slice(0,80));
const H=heads(A), iG=H.indexOf('g21');
ok('colonnes du niveau : symbole, groupe, capitalisation, ADR, TI65 3 mois, gain 21 j, écart au plus haut',['rank','sym','grp','cap','adr','spark','g21','hi20'].every(c=>H.includes(c)),H.join(','));
const R0=rows(A), lim=AC.list_limit;
ok('lignes = leaders des groupes neufs ou chauds (recalcul), dans la limite de la config',R0.length===Math.min(lim,exp.length)&&R0.every(r=>exp.some(x=>x[0]===r.s)),R0.length+' / '+exp.length);
ok('tri par gain sur 21 séances, du plus fort au plus faible',R0.map(r=>r.s).join(',')===exp.slice(0,lim).map(x=>x[0]).join(',')&&R0[0].cells[iG]===(exp[0][2]>0?'+':'')+exp[0][2]+' %',R0.slice(0,3).map(r=>r.s+' '+r.cells[iG]).join(' · '));
ok('colonne groupe : état (neuf / chaud) et nom du groupe',R0.every(r=>/^(Neuf|Chaud) /.test(r.cells[H.indexOf('grp')])),R0[0].cells[H.indexOf('grp')]);
ok('graphique : l\'action choisie, son état et son industrie',A.$('secTitle')._t.startsWith(R0[0].s+' · ')&&/(Neuf|Chaud)/.test(strip(A.$('secInfo')._h)),A.$('secTitle')._t);

// --- limite et « + N autres » (limite réduite à 3 pour le test)
const lsL={'mm.secview':'tv'}, B=boot(lsL,{after:files+'MM_CONFIG.sectors.actifs.list_limit=3;'});tab(B);
if(exp.length>3){
  ok('limite : 3 lignes puis « + N autres »',rows(B).length===3&&new RegExp('\\+ '+(exp.length-3)+' autres').test(B.$('secRows')._h));
  B.L.secRows.click({target:{closest:sel=>sel==='[data-actall]'?{dataset:{actall:'1'}}:null}});
  ok('« + N autres » : toute la liste, puis retour possible',rows(B).length===exp.length&&/Revenir aux 3 premiers/.test(B.$('secRows')._h));
}

// --- bloc Groupes actifs : phase, neufs et chauds, filtre par groupe
const box=A.$('secAct');
// 27/10/2026 : la phase du jour et ses setups sont le titre de la frise (séparateur sous les cases), plus dans le bloc
const phaseName=(A.$('frisePh')._h.match(/<i[^>]*><\/i><b>([^<]+)<\/b>/)||[])[1];
ok('titre de la frise : phase du jour et ses setups ; bloc Groupes actifs affiché',box.hidden===false&&!!phaseName&&new RegExp(CFG.phases.setups_label.replace(/[()]/g,'.')).test(strip(A.$('frisePh')._h)),strip(A.$('frisePh')._h).slice(0,120));
const nNeufHtml=(box._h.match(/<span class="etat neuf">Neufs (\d+)<\/span>/)||[])[1];
ok('groupes neufs = recalcul',(nNeufHtml?+nNeufHtml:0)===neufs.length,(nNeufHtml||0)+' / '+neufs.length+' ('+neufs.map(g=>g.k).join(', ')+')');
const nLead=act.filter(g=>(g.l[e]||0)>0).length, nZero=act.length-nLead;
// retour UX du 27/10/2026 : tous les neufs, puis les chauds_shown chauds qui ont le plus de leaders ; le reste derrière « + N autres »
const nNeufs=neufs.length, chW=act.filter(g=>!neufAt(g,e)&&(g.l[e]||0)>0).length, nShown=nNeufs+Math.min(AC.chauds_shown,chW), nRest=act.length-nShown;
// 02/11/2026 : bloc « Leaders actifs » ; chauds repliés par défaut (« chaud » seul : pas d'avance mesurée)
ok('cartes : tous les neufs ; chauds repliés derrière « Chauds N »',(box._h.match(/data-actg="[^"]*" class="acard/g)||[]).length===nNeufs&&(!chW||/data-acthot="1" aria-expanded="false"/.test(box._h))&&box._h.includes(AC.hot_note.slice(0,30)),(box._h.match(/data-actg="[^"]*" class="acard/g)||[]).length+' / '+nNeufs);
if(chW){actClick(A,{acthot:'1'});
  ok('déplier les chauds : les '+AC.chauds_shown+' qui ont le plus de leaders (« + N autres » pour le reste), choix mémorisé',(A.$('secAct')._h.match(/data-actg="[^"]*" class="acard/g)||[]).length===nShown&&(!nRest||new RegExp('data-actzero="1"[^>]*>\\+ '+nRest+' autre').test(A.$('secAct')._h))&&ls['mm.acthot']==='1');
  if(nRest){actClick(A,{actzero:'1'});ok('« + N autres » : tous les groupes actifs',(A.$('secAct')._h.match(/data-actg="[^"]*" class="acard/g)||[]).length===act.length);actClick(A,{actzero:'1'});}
  actClick(A,{acthot:'1'});}
ok('ligne « Sur N s » : groupes chauds comparés à '+AC.trend_sessions+' séances avant',new RegExp('Sur '+AC.trend_sessions+' s').test(strip(box._h))&&/chauds \d+ → \d+/.test(strip(box._h)),strip(box._h).match(/Sur \d+ s.{0,80}/)?.[0]);
// repli du bloc mémorisé ; replié, le titre garde le nombre de neufs et de chauds
actClick(A,{actfold:'1'});
ok('replier « Leaders actifs » : titre seul avec son résumé, choix mémorisé',!/data-actg="[^"]*" class="acard/.test(A.$('secAct')._h)&&new RegExp(nNeufs+' neufs? · ').test(strip(A.$('secAct')._h))&&ls['mm.fold.act@def']==='1',strip(A.$('secAct')._h).slice(0,120));
actClick(A,{actfold:'1'});
// 21/12/2026 : répartition des Leaders actifs par groupe (chacun une fois : son industrie si active, sinon son premier thème actif)
{ const dayR=exp, cR={}; dayR.forEach(([sy,ii])=>{const ik='i:'+IND.industries[ii].k, th=act.find(g=>g.kind==='th'&&g.m.has(sy)), k=actKeys.has(ik)?IND.industries[ii].k:th.k; cR[k]=(cR[k]||0)+1;});
  const wantR=Object.entries(cR).sort((a,b)=>b[1]-a[1]||(a[0]<b[0]?-1:1)), hR=A.$('secRep')._h, un=x=>x.replace(/&amp;/g,'&').replace(/&#39;/g,"'").replace(/&quot;/g,'"');
  ok('barres : une pastille Neuf ou Chaud par groupe',(hR.match(/<span class="rn"><span class="etat (neuf|chaud)">(Neuf|Chaud)<\/span>/g)||[]).length===Math.min(AC.rep_top,wantR.length));
  const gotR=[...hR.matchAll(/<span class="rn">(?:<span class="etat[^"]*">[^<]*<\/span>)?([^<]*)<\/span><span class="rt"><span class="rb"[^>]*><\/span><\/span>(?:<span class="rvo[^"]*">[^<]*<\/span>)<span class="rv">(\d+)</g)].map(m=>[un(m[1]),+m[2]]);
  const restR=wantR.slice(AC.rep_top);
  ok('répartition des leaders actifs (pastille Neuf / Chaud sur chaque barre) : les '+AC.rep_top+' groupes les plus fournis, nombres = recalcul, le reste en une ligne',dayR.length>0&&gotR.length===Math.min(AC.rep_top,wantR.length)&&gotR.every((r,i)=>r[0]===wantR[i][0]&&r[1]===wantR[i][1])
    &&(!restR.length||strip(hR).includes(restR.length+' autres groupes · '+restR.reduce((s,r)=>s+r[1],0)+' leaders actifs'))&&strip(hR).includes(dayR.length+' leaders actifs · '+wantR.length+' groupes'),gotR.slice(0,3).join(' | ')+' · '+dayR.length+' leaders actifs'); }
// 22/12/2026 : bloc à part « Répartition » : barres, puis « Évolution » pleine largeur ; sélecteur (défaut : tous les groupes chauds et
// neufs de la séance, classés par leaders actifs) ; légende = nom et trait de couleur (masquer) + › (le groupe dans le Classement)
const repClick=(A,ds)=>A.L.secRep.click({target:{closest:()=>({dataset:ds})}});
const unH=x=>x.replace(/&amp;/g,'&').replace(/&#39;/g,"'").replace(/&quot;/g,'"'), noTh=x=>x.replace(/ \(thème\)$/,'');
const legOf=h=>[...(h.split('class="repch"')[1]||'').matchAll(/<i style="background:([^"]+)"><\/i><span class="rlb">([^<]*?) <b class="rlv">(\d*)<\/b>/g)].map(m=>({k:noTh(unH(m[2])),c:m[1],n:m[3]===''?null:+m[3]}));
// volume en dollars relatif à côté de chaque barre (23/12/2026) : rv du groupe ÷ marché, en gras dès rep_vol_hot, « — » pour un thème
{ const h=A.$('secRep')._h, v=[...h.matchAll(/class="rrow [^"]*" data-actg="([^"]+)".*?<span class="rvo( hot)?">([^<]*)<\/span>/g)].map(m=>[unH(m[1]),!!m[2],m[3]]), e=IND.dates.length-1;
  const want=k=>{ const g=k.startsWith('i:')&&IND.industries.find(x=>'i:'+x.k===k), a=g&&g.rv&&g.rv[e], m=IND.stocks.rv[e]; return a!=null&&a!==false&&m?Math.round(10*a/m)/10:null; };
  ok('barres : volume en dollars relatif du groupe (÷ marché), gras dès ×'+AC.rep_vol_hot,v.length>0&&v.every(([k,hot,t])=>{const w=want(k);return w==null?t==='—'&&!hot:t===AC.rep_vol_label.replace('{x}',w.toFixed(1).replace('.',','))&&hot===(w>=AC.rep_vol_hot);}),v.slice(0,3).map(x=>x[0]+' '+x[2]).join(' | ')); }
const barsOf=h=>[...h.matchAll(/<span class="rn">(?:<span class="etat[^"]*">[^<]*<\/span>)?([^<]*)<\/span><span class="rt"><span class="rb" style="([^"]*)"><\/span><\/span>(?:<span class="rvo[^"]*">[^<]*<\/span>)<span class="rv">(\d+)</g)].map(m=>({k:noTh(unH(m[1])),c:(m[2].match(/background:([^;]+)/)||[])[1]||null,n:+m[3]}));
{ const hC=A.$('secRep')._h, chC=(hC.split('class="repch"')[1]||''), paths=(chC.match(/<path data-i="\d+" d="M/g)||[]).length, legC=legOf(hC), barsC=barsOf(hC);
  ok('bloc Répartition à part : barres puis « Évolution », poignée de déplacement, Leaders actifs sans barres',A.$('secRep').hidden===false&&/data-drag="rep"/.test(hC)&&hC.indexOf('class="rgrid"')<hC.indexOf('class="repch"')&&!/class="rgrid"/.test(A.$('secAct')._h));
  ok('évolution, « Chauds + neufs » : une courbe par groupe chaud ou neuf de la séance ('+actKeys.size+'), classées par leaders actifs',legC.length===actKeys.size&&paths===legC.length
    &&legC.every((l,i)=>i===0||(l.n||0)<=(legC[i-1].n||0))&&barsC.every(b=>legC.some(l=>l.k===b.k&&l.n===b.n))&&new RegExp(IND.leaders.days.length+' séances').test(strip(chC))
    &&new RegExp('data-repfil="all" aria-pressed="true"[^>]*>[^<]* '+actKeys.size+'<').test(chC),paths+' courbes · '+legC.slice(0,3).map(l=>l.k+' '+l.n).join(' | '));
  { const ph=(chC.match(/<div class="rph"[^>]*><svg viewBox="0 0 (\d+) 1"[^>]*>(.*?)<\/svg><\/div>/)||[]), cols=new Set(CFG.phases.phase.map(p=>p.color.toLowerCase())),
      rc=[...(ph[2]||'').matchAll(/<rect x="[^"]+" y="0" width="(\d+)" height="1" fill="([^"]+)"\/>/g)], dt=strip((chC.match(/<span class="rdt">(.*?)<\/span><span>/)||[])[1]||'');
    ok('frise des phases sous « Évolution » : mêmes séances que les courbes, couleurs des phases, phase de la séance sous le graphique',
      !!ph[0]&&+ph[1]===IND.leaders.days.length-1&&rc.length>0&&rc.every(m=>cols.has(m[2].toLowerCase()))&&rc.reduce((s,m)=>s+ +m[1],0)<=IND.leaders.days.length
      &&/class="pmk"/.test(ph[2])&&CFG.phases.phase.some(p=>dt.endsWith(p.name)),rc.length+' bandes · '+dt); }
  ok('couleurs : les '+AC.rep_chart_groups+' premières courbes en couleur, les autres en gris ; barre = couleur de sa courbe',legC.length>0&&barsC.every(b=>{const i=legC.findIndex(l=>l.k===b.k);return b.c?legC[i].c===b.c&&i<AC.rep_chart_groups:i>=AC.rep_chart_groups;})&&barsC.some(b=>b.c)
    &&new Set(legC.slice(0,AC.rep_chart_groups).map(l=>l.c)).size===Math.min(AC.rep_chart_groups,legC.length),barsC.slice(0,3).map(b=>b.k+' '+b.c).join(' | ')); }
// sélecteur : neufs, chauds, top N (choix mémorisé)
{ const nN=act.filter(g=>neufs.includes(g)).length, nB=Math.min(AC.rep_filter_top,barsOf(A.$('secRep')._h).length+Math.max(0,(strip(A.$('secRep')._h).match(/(\d+) autres groupes/)||[0,0])[1]*1));
  repClick(A,{repfil:'neuf'}); const ln=legOf(A.$('secRep')._h); repClick(A,{repfil:'chaud'}); const lc=legOf(A.$('secRep')._h); repClick(A,{repfil:'top'}); const lt=legOf(A.$('secRep')._h);
  ok('sélecteur : Neufs ('+nN+'), Chauds ('+(actKeys.size-nN)+'), Top '+AC.rep_filter_top+' (les premières barres) ; choix mémorisé',ln.length===nN&&lc.length===actKeys.size-nN&&lt.length===nB&&ls['mm.repfil']==='top',ln.length+' · '+lc.length+' · '+lt.length);
  repClick(A,{repfil:'all'}); }
// clic sur une courbe (23/12/2026) : son groupe dans le Classement ; en haut du graphique, loin des courbes, ou sur la frise : la séance seule
{ const at=(y,ph)=>{ const v={getBoundingClientRect:()=>({left:0,top:0,width:600,height:120}),dataset:{}}; A.L.secRep.click({clientX:600,clientY:y,target:{closest:s=>s==='button'?null:s.includes('.rheat')?null:s==='.repch .rcv'?(ph?null:v):s.includes('.repch')?v:null}}); return (A.$('secRep')._h.match(/class="rlg[^"]* on"><button type="button" class="rmu" data-repmute="([^"]+)"/)||[])[1]||null; };
  const fr=at(60,true), hit=[]; for(let y=117;y>=8&&!hit.length;y-=3){ const k=at(y); if(k)hit.push(k); }
  const RG=rows(A);
  ok('clic sur une courbe : toutes les actions de son groupe dans le Classement ; frise : la séance seule',fr===null&&hit.length===1&&RG.length>0&&/toutes ses actions ✕/.test(A.$('secChips')._h),fr+' · '+hit[0]+' : '+RG.length+' actions');
  A.L.secChips.click({target:{closest:()=>({dataset:{actg:''}})}}); }
// masquer une courbe : clic sur son nom ou son trait → courbe retirée, nom barré, « Tout réafficher »
{ const k0=(A.$('secRep')._h.match(/data-repmute="([^"]+)"/)||[])[1], p0=(A.$('secRep')._h.match(/<path data-i=/g)||[]).length; repClick(A,{repmute:k0}); const h1=A.$('secRep')._h;
  ok('clic sur le nom dans la légende : courbe masquée (mémorisé), nom toujours là, « Tout réafficher »',/data-repmute="[^"]+"[^>]*><i [^>]*><\/i><span class="rlb">/.test(h1)&&(h1.match(/<path data-i=/g)||[]).length===p0-1&&/class="rlg[^"]* mu"/.test(h1)&&/data-repunmute="1"/.test(h1)&&(ls['mm.repmute']||'').split('\n').includes(k0),k0);
  repClick(A,{repunmute:'1'}); ok('« Tout réafficher » : toutes les courbes',(A.$('secRep')._h.match(/<path data-i=/g)||[]).length===p0&&!ls['mm.repmute']); }
// famille masquable d'un clic (rep_mute_families, 22/12/2026) : ici les deux premières courbes forment une famille de test
{ const lg=legOf(A.$('secRep')._h).slice(0,2), rx='^('+lg.map(l=>l.k.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')).join('|')+')( \\(thème\\))?$', lsM={'mm.secview':'tv','mm.repfil':ls['mm.repfil']||'all'};
  const MF=boot(lsM,{after:files+'MM_CONFIG.sectors.actifs.rep_mute_families=[{label:"Famille test",match:'+JSON.stringify(rx)+'}];'});tab(MF);
  const h0=MF.$('secRep')._h, p0=(h0.match(/<path data-i=/g)||[]).length, btn=(h0.match(/<button type="button" class="rfam[^"]*" data-repfam="0"[^>]*>([^<]*)</)||[])[1];
  MF.L.secRep.click({target:{closest:()=>({dataset:{repfam:'0'}})}}); const m1=lsM['mm.repfam']||'', h1=MF.$('secRep')._h, p1=(h1.match(/<path data-i=/g)||[]).length;
  MF.L.secRep.click({target:{closest:()=>({dataset:{repfam:'0'}})}}); const h2=MF.$('secRep')._h;
  const bars=h=>h.slice(h.indexOf('class="rgrid"'),h.indexOf('class="repch"')), inB=h=>lg.filter(l=>bars(h).includes('</span>'+l.k+'</span>')).length;
  ok('« Masquer Famille test » : bouton en tête du bloc ; un clic masque barres et courbes (mémorisé), un second les réaffiche',lg.length===2&&btn==='Masquer Famille test'&&h0.indexOf('data-repfam')<h0.indexOf('class="rgrid"')&&p1===p0-2&&m1==='Famille test'&&inB(h0)>0&&inB(h1)===0&&/Famille test masqué · \d+ groupes?/.test(h1)&&inB(h2)===inB(h0)
    &&/data-repfam="0" aria-pressed="true"[^>]*>Afficher Famille test</.test(h1)&&(h2.match(/<path data-i=/g)||[]).length===p0&&!lsM['mm.repfam'],(btn||'aucun bouton')+' · '+p0+' → '+p1+' courbes'); }
// carte de chaleur : repliée par défaut ; dépliée : une ligne par groupe qui a eu au moins un leader actif sur la fenêtre
{ const h0=A.$('secRep')._h; repClick(A,{heatfold:'1'}); const h1=A.$('secRep')._h, nR=(h1.match(/class="hrow/g)||[]).length;
  ok('carte « Tous les groupes » repliée par défaut, dépliée : une ligne par groupe, la séance marquée',/data-heatfold="1" aria-expanded="false"/.test(h0)&&!/class="hrow/.test(h0)&&nR>=barsOf(h1).length&&/class="hmk"/.test(h1)&&ls['mm.fold.heat']==='0',nR+' lignes');
  repClick(A,{heatfold:'1'}); }
// 22/12/2026 : « Évolution » et Neufs repliables d'un clic sur leur titre (comme les histogrammes)
{ ok('replis : titres « Évolution » et Neufs cliquables',/data-repchfold="1" aria-expanded="true"/.test(A.$('secRep')._h)&&(!/etat neuf/.test(A.$('secAct')._h)||/data-neuffold="1" aria-expanded="true"/.test(A.$('secAct')._h)),''); }
ok('déplier : cartes revenues',(A.$('secAct')._h.match(/data-actg="[^"]*" class="acard/g)||[]).length===nNeufs&&ls['mm.fold.act@def']==='0');
actClick(A,{acthot:'1'});
const g0=act.find(g=>exp.some(([s,ii])=>g.kind==='ind'?IND.industries[ii].k===g.k:g.m.has(s)));
actClick(A,{actg:g0.key});
const expG=exp.filter(([s,ii])=>g0.kind==='ind'?IND.industries[ii].k===g0.k:g0.m.has(s));
// 22/12/2026 : toucher un groupe (carte ou barre) = toutes ses actions, ses leaders marqués ★ ; pastille « toutes ses actions ✕ » pour revenir
{ const RG=rows(A), st=RG.filter(r=>/class="ldstar"/.test(r.h)).map(r=>r.s);
  ok('toucher un groupe : toutes ses actions, ses leaders actifs marqués ★, pastille pour revenir',RG.length>=Math.min(lim,expG.length)&&expG.slice(0,lim).every(x=>!RG.some(r=>r.s===x[0])||st.includes(x[0]))&&st.length>0
    &&/toutes ses actions ✕/.test(A.$('secChips')._h)&&/actions de /.test(A.$('secMeta')._t||''),g0.k+' : '+RG.length+' actions · ★ '+st.length); }
A.L.secChips.click({target:{closest:()=>({dataset:{actg:''}})}});
{ const k1=(A.$('secRep')._h.match(/class="rgo" data-actg="([^"]+)"/)||[])[1]; repClick(A,{actg:k1}); const RG=rows(A), hS=A.$('secRep')._h;
  ok('légende : toucher › = toutes les actions du groupe dans le Classement (★), sa courbe en avant',RG.length>0&&/toutes ses actions ✕/.test(A.$('secChips')._h)&&hS.includes('class="rlg on"><button type="button" class="rmu" data-repmute="'+k1+'"'),k1+' : '+RG.length+' actions');
  repClick(A,{actg:k1}); ok('légende : second toucher, retour aux leaders actifs',!/toutes ses actions/.test(A.$('secChips')._h)); }
// 22/12/2026 : surbrillance = tickers de la barre de recherche (seulement) ; nom de groupe dans la liste = toutes ses actions, ★ = leaders, ✕ = retour
ok('sans recherche : aucune surbrillance',!/lknote/.test(A.$('secRep')._h)&&!/ lk"/.test(A.$('secRep')._h));
{ const sy=exp[0][0], S=boot({...ls,'mm.srch':sy},{after:files}); tab(S); const h=S.$('secRep')._h;
  ok('recherche « '+sy+' » : ses groupes en surbrillance',h.includes(sy+' (recherche)')&&/class="rrow [a-z]+[^"]* lk"/.test(h),strip((h.match(/<span class="lknote">.*?<\/span>/)||[''])[0]));
  { const chS=(h.split('class="repch"')[1]||''); ok('recherche : le groupe du ticker a sa courbe en couleur (légende en orange), filtre « Recherche » proposé',/<span class="rlg lk[^"]*"><button[^>]*><i style="background:#[0-9a-f]{6}"><\/i>/.test(chS)&&/data-repfil="lk"/.test(chS),strip((chS.match(/<span class="rlg lk.*?<\/span><\/button><\/span>/)||[''])[0])); }
  const k=(S.$('secRows')._h.match(/data-grpall="([^"]+)"/)||[])[1];
  ok('liste : noms de groupe cliquables',!!k,k);
  if(k){ S.L.secRows.click({target:{closest:sel=>sel==='[data-grpall]'?{dataset:{grpall:k}}:null}});
    const R=rows(S), ld=new Set(day.map(d=>d[0])), star=R.filter(r=>/class="ldstar"/.test(r.h)).map(r=>r.s), meta=S.$('secMeta')._t||'';
    ok('groupe : toutes ses actions, ★ sur les leaders seulement',/actions de .+\(★ \d+ leaders\)/.test(meta)&&R.length>0&&star.length>0&&star.every(x=>ld.has(x))&&R.filter(r=>ld.has(r.s)).every(r=>star.includes(r.s))&&/toutes ses actions ✕/.test(S.$('secChips')._h),meta+' · ★ '+star.join(','));
    S.L.secChips.click({target:{closest:()=>({dataset:{actg:''}})}});
    ok('✕ : retour aux leaders actifs',/leaders actifs/.test(S.$('secMeta')._t||'')&&!/toutes ses actions/.test(S.$('secChips')._h),S.$('secMeta')._t); } }
ok('pastille ✕ : retour à tous les leaders actifs',rows(A).length===Math.min(lim,exp.length));
actClick(A,{acthot:'1'});
// alerte « phase avec groupes chauds » retirée le 02/11/2026 (réfutée hors dépôt : −0,2 % sur 65 épisodes)
ok('alerte « phase avec groupes chauds » retirée',!/class="alrt"/.test(A.$('secAct')._h)&&!('alert_phases' in AC));

// --- case Thèmes chauds
const th=kp(A).find(x=>x.k==='th'), thN=G.filter(g=>g.kind==='th').length, thHot=G.filter(g=>g.kind==='th'&&hotAt(e).has(g.key)).length;
ok('case « Thèmes chauds » : valeur = recalcul, après les cases existantes',!!th&&val(th)===thHot+' / '+thN&&kp(A).map(x=>x.k).pop()==='th',th&&val(th));
ok('bulles d\'aide : groupes actifs, thèmes chauds, Leaders actifs',/Neuf/.test(tip(A,'act:neuf'))&&/thèmes suivis/i.test(tip(A,'skpi:th'))&&/triés par gain/.test(tip(A,'lvl:act')));

// --- carte de rotation : affichée selon la config (retirée le 27/10/2026, remise le 03/11/2026) ; réactivée, repliée par défaut et reliée aux groupes actifs
ok('carte de rotation : affichée ou non selon la config ([sectors.rrg] shown)',A.$('secRrg').hidden===!CFG.sectors.rrg.shown);
const lsR={'mm.secview':'tv','mm.rkmode':'map'}, RR=boot(lsR,{after:files+'MM_CONFIG.sectors.rrg.shown=true;'});tab(RR);
ok('réactivée : repliée par défaut',RR.$('secRrg').hidden===false&&RR.$('rrgBody').hidden===true);
RR.L.rrgHead.click({});
ok('toucher le titre : carte ouverte, choix mémorisé',RR.$('rrgBody').hidden===false&&lsR['mm.rrgopen']==='1');
ok('carte reliée aux groupes actifs : légende des pastilles sous la carte',/pastille = groupes actifs du secteur/.test(RR.$('rrgInfo')._h),strip(RR.$('rrgInfo')._h).slice(-120));
{ const trs=[...RR.$('rrgTab')._h.matchAll(/<tr data-mv="([^"]+)"[^>]*>([\s\S]*?)<\/tr>/g)].map(m=>({k:m[1].replace(/&amp;/g,'&'),h:m[2]}));
  const actInd=new Set(act.filter(g=>g.kind==='ind').map(g=>g.k));
  ok('tableau « Depuis la veille » : état Neuf / Chaud devant les industries actives, et seulement elles',trs.length>0&&trs.every(t=>/class="etat (neuf|chaud)"/.test(t.h)===actInd.has(t.k)),trs.map(t=>t.k+(actInd.has(t.k)?'*':'')).join(', ')); }
// les cases ne se replient pas (point d'ancrage) ; le classement se replie, choix mémorisé
ok('cases sans repli : pas de bouton de repli du contexte',!/id="ctxFold"/.test(html));
A.L.listFold.click({});
ok('replier « Classement » : choix mémorisé',ls['mm.fold.list']==='1');
A.L.listFold.click({});

// --- pionniers retirés le 31/10/2026 (audit : pas d'avance mesurée, test 8) ; ⚑ s'essouffle et ◆ refuge : au survol seulement
ok('pionniers, ⚑ et ◆ absents du bloc (information au survol)',!/Pionniers/.test(A.$('secAct')._h)&&!/class="old">⚑|class="ref">◆/.test(A.$('secAct')._h));

// --- 9M par groupe et section Réveil (31/10/2026) : listes 9M fabriquées pour une industrie ni chaude ni neuve
{ const T0=A.sb.TICKERS, ci=T0.cols.indexOf('ind'), ck=T0.cols.indexOf('kept'), cs=T0.cols.indexOf('s');
  const hotK=hotAt(e), neufK=new Set(neufs.map(g=>g.key));
  const cand=G.filter(g=>g.kind==='ind'&&!hotK.has(g.key)&&!neufK.has(g.key)).map(g=>({g,t:T0.rows.filter(r=>r[ck]&&T0.inds[r[ci]][0]===g.k).map(r=>r[cs])}))
    .filter(x=>x.t.length>=AC.nine_min&&100*AC.nine_min/x.g.n>=AC.nine_share).sort((a,b)=>a.g.n-b.g.n)[0];
  ok('industrie froide avec assez d\'actions retenues pour le test',!!cand,cand&&cand.g.k);
  const pick=cand.t.slice(0,AC.nine_min), d=IND.dates[e], prev=IND.dates[e-1];
  const tv=`window.TV_BREADTH={columns:['date','t2108','n','up4','down4'],rows:[['${d}',50,5100,100,90]],asof:'${d}',bo_columns:['ticker','pct','volume','vol_ratio'],`+
    `breakouts:${JSON.stringify({[prev]:[[pick[0],5,1e7,1.2]],[d]:pick.slice(1).map(s=>[s,5,1e7,1.2])})}};`;
  const lsR={'mm.secview':'tv','mm.zoneview':'map'}, R9=boot(lsR,{after:files+tv}); tab(R9);
  const h=R9.$('secAct')._h, share=Math.round(100*AC.nine_min/cand.g.n);
  ok('Réveil : plus dans « Leaders actifs » (en double), dans Convergence des 9M',!new RegExp(AC.reveil_label+' \\d+').test(strip(h))&&!h.includes(`data-actind="${cand.g.k.replace(/&/g,'&amp;')}"`)
     &&R9.$('secMap')._h.includes(`data-mapsel="i:${cand.g.k.replace(/&/g,'&amp;')}"`),strip(h).slice(0,160));
  ok('résumé : nombre de leaders, de neufs et de chauds',new RegExp('\\d+ leaders? · \\d+ neufs? · \\d+ chauds?').test(strip(h)),strip(h).slice(0,100));
  ok('Groupes actifs : bouton Copier des leaders actifs (01/11/2026)',/data-actcopy="1"/.test(R9.$('secAct')._h));
  ok('bulle : 9M et Réveil expliqués (config)',tip(R9,'act:neuf').includes(AC.reveil_label)&&tip(R9,'act:neuf').includes(AC.nine_tip.slice(0,30)));
  // --- carte des thèmes (31/10/2026) : même séance, points = industries classées, l'industrie Réveil en vert
  const MP=CFG.sectors.map, m=R9.$('secMap')._h, nInd=G.filter(g=>g.kind==='ind'&&sc(g.c,e)!=null).length;
  ok('carte des thèmes : bloc affiché, un point par industrie classée',R9.$('secMap').hidden===false&&(m.match(/<circle class="mp /g)||[]).length===nInd,(m.match(/<circle class="mp /g)||[]).length+' / '+nInd);
  const kE=cand.g.k.replace(/&/g,'&amp;');
  ok('carte : l\'industrie Réveil en vert, nommée, avec sa traînée (point important)',new RegExp(`<g class="pt rev imp"><g class="trl"><polyline[^>]*/>[\\s\\S]*?<circle class="mp rev"[^>]*data-mapsel="i:${kE}"`).test(m)&&m.includes(`>${kE}</text>`));
  ok('carte : zones dans le graphique, leurs notes dans la légende (config)',m.includes(`>${MP.zones.reveil}</text>`)&&m.includes(MP.zone_notes.reveil.replace(/&/g,'&amp;'))&&/class="aleg mznotes"/.test(m)&&m.includes(MP.zones.calm));
  ok('carte : points sans 9M fort sans traînée permanente (au survol seulement)',/<g class="pt (hot|calm)"><g class="trl">/.test(m)&&!/<g class="pt (hot|calm) imp"/.test(m));
  R9.L.secMap.click({target:{closest:()=>({dataset:{mapsel:'i:'+cand.g.k}})}});
  let mi=R9.$('secMap')._h;
  ok('toucher un point : sélection (traînée appuyée, barre avec rang, 9M, leaders et bouton « Ses actions »)',/<g class="pt rev imp sel">/.test(mi)&&/class="mapinfo"/.test(mi)&&new RegExp(`data-actind="${kE}">Ses actions ›`).test(mi)&&/rang TI65/.test(strip(mi)),strip((mi.match(/<div class="mapinfo">[\s\S]*?<\/div>/)||[''])[0]));
  R9.L.secMap.click({target:{closest:()=>({dataset:{actind:cand.g.k}})}});
  ok('bouton « Ses actions » : les actions de l\'industrie',JSON.parse(lsR['mm.tvnav']).ind===cand.g.k);
  const hotK1=G.find(g=>g.kind==='ind'&&hotAt(e).has(g.key));
  R9.L.secMap.click({target:{closest:()=>({dataset:{mapsel:hotK1.key}})}});
  ok('point d\'un groupe chaud : bouton « Ses leaders »',new RegExp(`data-actg="${hotK1.key.replace(/&/g,'&amp;')}">Ses leaders ›`).test(R9.$('secMap')._h));
  R9.L.secMap.click({target:{closest:()=>({dataset:{mapsel:''}})}});
  ok('✕ : sélection retirée',!/class="mapinfo"/.test(R9.$('secMap')._h));
  ok('carte = vue du bloc Convergence des 9M : pas de titre ni de repli propres, résumé gardé',!/data-mapfold/.test(R9.$('secMap')._h)&&!/data-drag/.test(R9.$('secMap')._h)&&/1 réveil/.test(strip(R9.$('secMap')._h)),strip(R9.$('secMap')._h).slice(0,80));
  ok('bulle de la carte : zones et notes (config)',tip(R9,'map').includes(MP.zones.lasting)&&tip(R9,'map').includes(MP.zone_notes.lasting));
  // --- historique du robot (industries_data.js, clé nine, cache Polygon) : même résultat sans aucune liste TradingView
  const ii=IND.industries.findIndex(x=>x.k===cand.g.k), days=Array.from({length:N},()=>[]);
  days[e-1]=[[pick[0],ii]]; days[e]=pick.slice(1).map(s=>[s,ii]);
  const P9=boot({'mm.secview':'tv','mm.zoneview':'map'},{after:files+`INDUSTRIES.nine=${JSON.stringify({start:0,days})};`}); tab(P9);
  const hp=P9.$('secAct')._h;
  ok('9M depuis l\'historique du robot (sans liste TradingView) : même Réveil, sur la carte de Convergence des 9M (plus dans Leaders actifs)',!hp.includes(`data-actind="${kE}"`)
     &&P9.$('secMap')._h.includes(`data-mapsel="i:${kE}"`)&&P9.$('secMap').hidden===false);
  const P0=boot({'mm.secview':'tv','mm.zoneview':'map'},{after:files+`INDUSTRIES.nine=${JSON.stringify({start:0,days:Array.from({length:N},()=>[])})};`}); tab(P0);
  ok('historique sans aucun 9M : pas de Réveil, carte affichée',!new RegExp(AC.reveil_label+' \\d').test(strip(P0.$('secAct')._h))&&P0.$('secMap').hidden===false);
  // --- lecture de la carte (01/11/2026) : titres d'axes, ligne de lecture, flèche de sens, axe des 9M (log par défaut)
  const mp9=P9.$('secMap')._h;
  ok('carte : titres d\'axes et ligne de lecture (config)',mp9.includes(MP.x_title)&&mp9.includes(MP.y_title)&&strip(mp9).includes(MP.read_hint.slice(0,40)));
  ok('carte : flèche au bout de la traînée du point Réveil (sens du mouvement)',new RegExp(`<g class="pt rev imp"><g class="trl">[\\s\\S]*?<polygon class="tra"[\\s\\S]*?data-mapsel="i:${kE}"`).test(mp9));
  const yOf=v=>{const m2=mp9.match(new RegExp(`<text class="mx" x="[^"]+" y="([\\d.]+)" text-anchor="end">${v} %</text>`));return m2?+m2[1]:null;};
  const y0=yOf(0), y5=yOf(5), y50=yOf(MP.y_max);
  const want5=MP.y_scale==='log'?Math.log1p(5/MP.y_log_k)/Math.log1p(MP.y_max/MP.y_log_k):MP.y_scale==='sqrt'?Math.sqrt(5/MP.y_max):5/MP.y_max;
  ok('axe des 9M ('+MP.y_scale+', jusqu\'à '+MP.y_max+' %) : 5 % placé à '+want5.toFixed(2)+' de la hauteur',Math.abs((y0-y5)/(y0-y50)-want5)<0.02,[y0,y5,y50].join(' '));
  // --- grille de convergence (tableau par zone, 01/11 puis 02/11/2026) : composant à part (#secZone), à côté de la carte dans #secMapRow ;
  // une ligne de tableau par groupe (zone en clair, rang, n / m en 9M, cases par séance) ; toucher une ligne : son détail sous la grille
  const BD=MP.board, TV9=boot({'mm.secview':'tv'},{after:files+`INDUSTRIES.nine=${JSON.stringify({start:0,days})};`}); tab(TV9);
  const hb=TV9.$('secZone')._h, nm=cand.g.n, rowRe=new RegExp(`<tr class="zr rev[^"]*" role="button" tabindex="0" data-mapsel="i:${kE}"[\\s\\S]*?</tr>`), row=(hb.match(rowRe)||[''])[0];
  const zc=(B,ds)=>B.L.secZone.click({target:{closest:()=>({dataset:ds,classList:{toggle(){},remove(){}},querySelector:()=>({}),timer:0})}});
  const det=B=>{zc(B,{mapsel:'i:'+cand.g.k}); const h=B.$('secZone')._h, i=h.indexOf('<tr class="zd">'), j=h.indexOf('</td></tr>',i); return i<0?'':h.slice(i,j<0?undefined:j);};
  const bootN=(d,x)=>{const B=boot({'mm.secview':'tv'},{after:files+`INDUSTRIES.nine=${JSON.stringify({start:0,days:d})};`+(x||'')}); tab(B); return B;};
  // 06/12/2026 : thème suivi contenu dans un groupe affiché → pas de ligne à part, étiquette dans la ligne du groupe ; thème qui
  // déborde du groupe (un membre d'un autre groupe) → garde sa ligne. Aucun ticker perdu : les 9M du thème sont dans la ligne du groupe.
  { const I0=IND.industries.find(x=>x.k===cand.g.k), T0=TV9.sb.TICKERS, ci=T0.cols.indexOf('ind'), ck=T0.cols.indexOf('kept'), cs=T0.cols.indexOf('s');
    const other=T0.rows.find(r=>r[ck]&&T0.inds[r[ci]][0]!==cand.g.k)[cs];
    const th=(k,m)=>({k,etf:null,m,n:m.length,c:I0.c,b:I0.b,l:I0.l,h:I0.g});
    const D=bootN(days,`INDUSTRIES.themes=INDUSTRIES.themes.concat(${JSON.stringify([th('TestDedans',pick),th('TestDebord',pick.concat([other]))])});`);
    const hz=D.$('secZone')._h, rowG=(hz.match(rowRe)||[''])[0], lab=BD.theme_in.replace('{k}','TestDedans').replace('{n}',pick.length).replace('{m}',pick.length);
    ok('thème contenu dans un groupe en zone : pas de ligne à part, étiquette « '+lab+' » dans la ligne du groupe',!hz.includes('data-mapsel="t:TestDedans"')&&rowG.includes(lab)&&rowG.includes('Thème suivi TestDedans'),strip(rowG).slice(0,160));
    ok('aucun ticker perdu : les 9M du thème sont dans la ligne du groupe',pick.every(x=>rowG.includes(`data-pop="${x}"`)));
    ok('thème qui déborde du groupe (un membre ailleurs) : garde sa propre ligne',hz.includes('data-mapsel="t:TestDebord"')); }
  // 06/12/2026 : « Ouvrir le groupe » dans le détail d'une ligne → ses actions une par une dans le Classement (déplié)
  { const O=bootN(days), dh=det(O), kq=cand.g.k.replace(/&/g,'&amp;');
    ok('détail d\'une ligne : bouton « '+BD.open_group+' »',dh.includes(`data-actind="${kq}"`)&&dh.includes(BD.open_group));
    zc(O,{actind:cand.g.k});
    ok('« Ouvrir le groupe » : Classement au niveau des actions du groupe',new RegExp(`data-lvl="2"[^>]*aria-current="page"[^>]*>${kq.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')}`).test(O.$('secFilt')._h),strip(O.$('secFilt')._h).slice(0,120)); }
  // 06/12/2026 : case « Thèmes qui durent » = zone Thème qui dure de la Convergence (nombre, trois premiers noms) ; toucher = filtre.
  // Cas fabriqué : un groupe chaud à la séance, ses actions retenues en 9M → zone Thème qui dure
  { const T0=TV9.sb.TICKERS, ci=T0.cols.indexOf('ind'), ck=T0.cols.indexOf('kept'), cs=T0.cols.indexOf('s');
    const hot=G.filter(g=>g.kind==='ind'&&hotAt(e).has(g.key)).map(g=>({g,t:T0.rows.filter(r=>r[ck]&&T0.inds[r[ci]][0]===g.k).map(r=>r[cs])}))
      .filter(x=>x.t.length>=AC.nine_min&&100*x.t.length/x.g.n>=AC.nine_share).sort((a,b)=>a.g.n-b.g.n)[0];
    ok('groupe chaud avec assez d\'actions retenues pour le test',!!hot,hot&&hot.g.k);
    const hi=IND.industries.findIndex(x=>x.k===hot.g.k), dq=days.map(x=>x.slice()); dq[e]=dq[e].concat(hot.t.map(x=>[x,hi]));
    const Q=bootN(dq,'MM_CONFIG.sectors.kpis.tiles=["ind","rot","tq"];'), kh=(Q.$('secKpis')._h.split('data-sk="tq"')[1]||'').split('<div class="kpi')[0], zh=Q.$('secZone')._h;
    const n=(zh.match(/data-zfilter="both"[^>]*>[\s\S]*?<b>(\d+)<\/b>/)||[,'0'])[1], val=(kh.match(/<div class="val">(\d+)</)||[])[1];
    ok('case Thèmes qui durent : même nombre que la zone du bloc, le groupe chaud en 9M nommé avec son nombre de 9M',n!=='0'&&val===n&&kh.includes(`<i></i><b>${hot.g.k.replace(/&/g,'&amp;')}</b><span class="tqc">${hot.t.length}</span>`)&&kh.includes(TV9.sb.MM_CONFIG.sectors.kpis.tiles_text.tq_unit[0]),val+' / '+n+' · '+hot.g.k);
    Q.L.secKpis.click({target:{closest:()=>({dataset:{sk:'tq'}})}});
    ok('toucher la case : Convergence filtrée sur Thème qui dure',/data-zfilter="both" aria-pressed="true"/.test(Q.$('secZone')._h)); }
  ok('grille : composant à part (titre, Copier, poignée du bloc), une ligne pour l\'industrie sous l\'en-tête de sa zone (couleur, bulle ⓘ, « '+BD.first_label+' »)',TV9.$('secZone').hidden===false&&hb.includes(`<b>${BD.label}</b>`)
     &&/data-zcopy="all"/.test(hb)&&/data-drag="map"/.test(hb)&&!!row&&/^<tr class="zr rev z-(rev|lo)"/.test(row)
     &&new RegExp(`<tr class="zh z-(rev|lo)"><td colspan="\\d+"><span class="zhl"><i></i><b>${MP.zones.reveil}[^<]*</b><span class="zhn">\\d+</span><span class="zh1">${BD.first_label}</span><span class="tipbtn mini"[^>]*data-tip="conv_(rev|lo)"`).test(hb)
     &&!/class="mboard"/.test(TV9.$('secMap')._h));
  ok('filtres par zone : « '+BD.filter_all+' » choisi, une pastille par zone présente avec son nombre',hb.includes(`data-zfilter="all" aria-pressed="true"`)&&/data-zfilter="(rev|lo)" aria-pressed="false"/.test(hb));
  { const SB=TV9.sb, ids=['conv','conv_phase','conv_moves','conv_lo','conv_rev','conv_both','conv_neuf','conv_gone','conv_cells','conv_rank','conv_detail'];
    ok('bulles ⓘ : une par calcul (bloc, phase, entrées, chaque zone, cases, rang, détail), textes de la config',ids.every(id=>hb.includes(`data-tip="${id}"`)||['conv_both','conv_neuf','conv_gone','conv_detail','conv_lo','conv_rev'].includes(id))
       &&hb.includes('data-tip="conv_cells"')&&hb.includes('data-tip="conv_rank"')&&hb.includes('data-tip="conv_moves"')&&Object.keys(BD.tips).length>=9); }
  ok('ligne : nom, '+AC.nine_min+' / '+nm+' '+BD.in9+', ses titres touchables',row.includes(`<b>${kE}</b>`)&&strip(row).includes(`${AC.nine_min} / ${nm} ${BD.in9}`)&&pick.every(t=>row.includes(`data-pop="${t}"`)),strip(row).slice(0,120));
  ok('préambule réduit : plus de phrase de lecture dans le bloc (« Ce matin » et la bulle ⓘ la portent)',!hb.includes('class="mbh"'));
  { const NW=TV9.sb.MM_CONFIG.sectors.now, hn=TV9.$('secNow')._h;
    ok('« Ce matin » sous la frise : groupes de la première zone de la phase (couleur de zone), bulle ⓘ',TV9.$('secNow').hidden===false&&hn.includes(`<b>${NW.label}</b>`)&&hn.includes('data-tip="now"')
       &&/class="nowg z-(lo|rev|both|neuf)" data-nowg="/.test(hn),strip(hn).slice(0,140)); }
  { const dt=det(bootN(days));
    ok('détail au toucher : une pastille par membre, courbe 12 mois avec la ligne des '+AC.nine_share+' %, tous les titres, note de la zone',
       (nm>BD.dots_max||(dt.match(/<i class="(y)?"><\/i>/g)||[]).length===nm)&&(dt.match(/<i class="y"><\/i>/g)||[]).length===(nm>BD.dots_max?0:AC.nine_min)
       &&/class="mm-t"/.test(dt)&&/<g class="mm-l"><polyline/.test(dt)&&pick.every(t=>dt.includes(`data-pop="${t}"`))&&dt.includes(MP.zone_notes.reveil.replace(/&/g,'&amp;')),strip(dt).slice(0,120));
    ok('âge de la grappe (détail) : '+AC.nine_min+' titres depuis cette séance seulement → « '+BD.age_label.replace('{n}',1)+' », tranche et tests dans la bulle',dt.includes(BD.age_label.replace('{n}',1))
       &&dt.includes(BD.age_notes[0].replace(/&/g,'&amp;'))&&!dt.includes('≥ 1'));
    const tot=IND.industries.reduce((a,x)=>a+x.n,0), L=(AC.nine_min/nm)/(AC.nine_min/tot), lx=L.toLocaleString('fr-FR',{minimumFractionDigits:1,maximumFractionDigits:1});
    ok('concentration (détail) : « '+BD.lift_label.replace('{x}',lx)+' », mise en avant dès '+BD.lift_hi+'×, bulle',
       dt.includes(BD.lift_label.replace('{x}',lx))&&dt.includes(`class="mb-l${L>=BD.lift_hi?' hi':''}"`)&&dt.includes(BD.lift_tip.slice(0,BD.lift_tip.indexOf('{'))));
    ok('titres partis sur deux séances : pas d\'alerte « le même jour »',!dt.includes(BD.same_day.replace('{n}',AC.nine_min)));
    ok('légende du détail (config)',strip(dt).includes(BD.legend.replace('{w}',AC.nine_window).replace('{s}',AC.nine_share).slice(0,40))); }
  // cases par séance, barre du rang, entrés / sortis, EP probable (repère 4), sortis grisés
  { const cl=n=>n>=3?'c3':n===2?'c2':n===1?'c1':'c0', cs=row.match(/<td class="c [^"]*"/g)||[];
    ok('grille : '+BD.grid_sessions+' cases, titres en 9M de chaque séance (veille 1, jour '+(AC.nine_min-1)+')',cs.length===Math.min(BD.grid_sessions,N)
       &&cs[cs.length-2]===`<td class="c ${cl(1)}"`&&cs[cs.length-1]===`<td class="c ${cl(AC.nine_min-1)}"`,cs.slice(-3).join(' '));
    ok('rang TI65 : barre avec la zone délaissée (sous '+BD.low_rank+')',row.includes('class="mb-rk"')&&row.includes(`--low:${BD.low_rank}%`));
    ok('ligne « '+BD.moves_label.replace('{n}',BD.moves_sessions)+' » : l\'industrie entrée',hb.includes(BD.moves_label.replace('{n}',BD.moves_sessions))
       &&new RegExp(BD.moves_in.replace('{n}','\\d+')+'</b> [^<]*'+kE.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')).test(hb));
    ok('légende de la grille (config)',strip(hb).includes(BD.grid_legend.replace('{n}',BD.grid_sessions).slice(0,40)));
    const dE=days.map(x=>x.slice()); dE[e]=dE[e].map((r,j)=>j===0?[r[0],r[1],4]:r);
    const re=(bootN(dE).$('secZone')._h.match(rowRe)||[''])[0];
    ok('EP probable (repère 4) : point sur la case du jour, titre dans la bulle',new RegExp(`<td class="c ${cl(AC.nine_min-1)} ep"[^>]*title="[^"]*${BD.cell_ep.replace('{s}',pick[1])}`).test(re));
    const dG=Array.from({length:N},()=>[]); for(let k=e-AC.nine_window-4;k<=e-AC.nine_window-1;k++)dG[k]=pick.map(s=>[s,ii]);   // hors de la fenêtre 9M depuis 2 séances
    const hg=bootN(dG).$('secZone')._h;
    ok('groupe sorti des zones depuis peu : ligne grisée « '+BD.gone_label.replace('{n}',2)+' »',new RegExp(`<tr class="zr [a-z]+ z-gone gone" role="button" tabindex="0" data-mapsel="i:${kE}"`).test(hg)&&hg.includes(`<b>${BD.gone_title}</b>`)&&hg.includes(BD.gone_label.replace('{n}',2))); }
  // toucher une case : la liste des titres du jour, même pastille que le bloc Breakouts 9M (relevé TradingView gardé)
  { const d=IND.dates[e], cols=['ticker','pct','volume','vol_ratio','dvol','pos','rr','rp','w'];
    const TVB={bo_columns:cols,breakouts:{[d]:pick.slice(1).map((s,j)=>[s,6.5+j,12e6,1.4,9e8-j,88,1.4,1.6,5])}};
    const DB=bootN(days,`window.TV_BREADTH=Object.assign(window.TV_BREADTH||{},${JSON.stringify(TVB)});`), h0=DB.$('secZone')._h, zk='i:'+cand.g.k+'|'+e;
    ok('case du jour touchable (bulle « '+BD.cell_touch+' »)',h0.includes(`data-zday="${zk.replace(/&/g,'&amp;')}"`)&&h0.includes(BD.cell_touch));
    zc(DB,{zday:zk}); const hd=DB.$('secZone')._h, pn=(hd.match(/<tr class="zd"><td[^>]*><div class="zdi secbo">[\s\S]*?<\/td><\/tr>/)||[''])[0];
    ok('liste du jour : titre « '+BD.day_title.replace('{g}',kE).split('{d}')[0]+'… », une pastille 9M par titre (mini-bougie, hausse, volume en $), toucher = graphique',
       pn.includes(BD.day_title.replace('{g}',kE).split('{d}')[0])&&(pn.match(/class="bochip[^"]*"/g)||[]).length===pick.length-1&&/class="cdl ok"/.test(pn)
       &&pick.slice(1).every(t=>pn.includes(`data-pop="${t}"`))&&pn.includes('+6,5 %'),strip(pn).slice(0,120));
    zc(DB,{zday:''}); ok('✕ de la liste du jour : refermée',!DB.$('secZone')._h.includes('class="zdi secbo"')); }
  { const days2=Array.from({length:N},()=>[]); for(let k=e-7;k<=e;k++)days2[k]=pick.map(s=>[s,ii]);
    const dt=det(bootN(days2));
    ok('grappe tenue 8 séances : « '+BD.age_label.replace('{n}',8)+' », tranche 6-20',dt.includes(BD.age_label.replace('{n}',8))&&dt.includes(BD.age_notes[1].replace(/&/g,'&amp;'))); }
  { const ETS={themes:['Cloud','IA'],stocks:{[pick[0]]:[[0,2]],[pick[1]]:[[0,1],[1,1]]}};
    const TH=bootN(days,`window.ETF_THEMES=${JSON.stringify(ETS)};`), ET=TH.sb.MM_CONFIG.etf_themes, rw=det(TH);
    ok('thèmes ETF (détail) : ligne « '+ET.row_label.replace('{t}','Cloud 2 · IA 1')+' » et thèmes dans l\'infobulle des titres',
       rw.includes(ET.row_label.replace('{t}','Cloud 2 · IA 1'))&&new RegExp(`data-pop="${pick[1]}" title="[^"]*Cloud, IA`).test(rw));
    ok('sans fichier de thèmes : pas de ligne de thèmes',!det(bootN(days)).includes(ET.row_label.split('{t}')[0].trim())); }
  { const rk=+((strip(row).match(/rang TI65 (\d+)/)||[])[1]), lo=BD.low_label, has=r=>/^<tr class="zr rev z-lo"/.test(r);
    ok('Réveil au rang '+rk+' : section « '+MP.zones.reveil+' '+lo+' » seulement sous le rang '+BD.low_rank+', avec sa bulle',has(row)===(rk<BD.low_rank)
       &&(!has(row)||hb.includes('data-tip="conv_lo"')));
    const LO=v=>(bootN(days,`MM_CONFIG.sectors.map.board.low_rank=${v};`).$('secZone')._h.match(rowRe)||[''])[0];
    ok('seuil lu dans la config : étiquette à 100, aucune à 0',has(LO(100))&&!has(LO(0)));
    // ordre des zones selon la phase de la séance (phase_rule) : ligne de tête, première zone, étiquette coupée si low = false
    const PHS=CFG.phases.phase, keys=JSON.stringify(PHS.map(p=>p.key));
    const RU=(order,low)=>bootN(days,`MM_CONFIG.sectors.map.board.low_rank=100;MM_CONFIG.sectors.map.board.phase_rule=[{phases:${keys},order:${JSON.stringify(order)},low:${low},tip:'bulle de phase'}];`).$('secZone')._h;
    const pn=PHS.map(p=>p.name).find(n=>hb.includes(BD.phase_label.replace('{p}',n).split('{z}')[0])), rule=BD.phase_rule.find(r=>r.phases.some(k=>PHS.find(p=>p.key===k).name===pn));
    ok('phase de la séance ('+pn+') : ligne « '+(rule&&BD.phase_label.replace('{p}',pn).replace('{z}',{rev:MP.zones.reveil,both:MP.zones.lasting,neuf:BD.neuf_label}[rule.order[0]]))+' » et bulle des tests',
       !!rule&&hb.includes(`class="mbp" title="${rule.tip.replace(/&/g,'&amp;').slice(0,40)}`));
    const h1=RU(['neuf','both','rev'],false), h2=RU(['rev','both','neuf'],true);
    ok('règle de phase lue dans la config : zone de tête annoncée, étiquette « délaissée » coupée si low = false, gardée sinon',
       h1.includes(BD.phase_label.replace('{p}',pn).replace('{z}',BD.neuf_label))&&!has((h1.match(rowRe)||[''])[0])&&has((h2.match(rowRe)||[''])[0])&&h2.includes('title="bulle de phase"')); }
  ok('bascule Grille / Carte dans le titre du bloc ; grille par défaut, carte masquée',hb.includes(`data-zview="grid" class="on"`)&&hb.includes(`data-zview="map" class=""`)
     &&hb.includes(`>${BD.view_map}</button>`)&&TV9.$('secMap').hidden===true&&/<table class="g">/.test(hb));
  const zClick=ds=>zc(TV9,ds);
  { let copied=null; TV9.sb.navigator={clipboard:{writeText:t=>{copied=t;return Promise.resolve();}}}; TV9.sb.isSecureContext=true; TV9.sb.clearTimeout=TV9.sb.clearTimeout||(()=>{}); TV9.sb.setTimeout=TV9.sb.setTimeout||(()=>0); zClick({zcopy:'all'});
    ok('Copier (grille) : tous ses titres en 9M',copied!=null&&pick.every(t=>copied.split(', ').includes(t)),String(copied));
    ok('Copier (zone) : un bouton par zone présente',hb.includes(`data-zcopy="${[...pick].sort().join(',')}"`)&&hb.includes(BD.copy_zone.replace('{z}',MP.zones.reveil)));
    zClick({zcopy:pick.join(',')}); ok('Copier (zone) : les titres de la zone',copied===pick.join(', '),String(copied)); }
  zClick({pop:pick[0]});
  ok('toucher un titre : sa fenêtre graphique',TV9.$('tkPop').hidden===false&&String(TV9.$('popTitle').textContent)===pick[0]);
  ok('sans jour choisi : pas de pointillé dans la légende',!String(TV9.$('popLeg')._h||'').includes('kmk'));
  TV9.L.popX.click({});
  { const dm=IND.dates[e-1], TPC=TV9.sb.MM_CONFIG.ticker_popup; zClick({pop:pick[0],popd:dm});
    ok('titre touché dans la liste d\'un jour : fenêtre graphique avec le jour en pointillé (légende « '+TPC.mark.split('{d}')[0]+'… »)',
       TV9.$('tkPop').hidden===false&&String(TV9.$('popLeg')._h).includes('class="kmk"')&&String(TV9.$('popLeg')._h).includes(TPC.mark.split('{d}')[0]));
    TV9.L.popX.click({}); }
  { const zk='i:'+cand.g.k+'|'+e; zClick({mapsel:'i:'+cand.g.k}); zClick({zday:'i:zzz|'+e});
    ok('un seul groupe ouvert : toucher le jour d\'un autre groupe ferme le détail ouvert',!/<div class="zdi"><div class="zdh">/.test(TV9.$('secZone')._h));
    zClick({zday:zk}); zClick({mapsel:'i:zzz'});
    ok('un seul groupe ouvert : toucher un autre groupe ferme la liste du jour ouverte',!TV9.$('secZone')._h.includes('class="zdi secbo"'));
    zClick({mapsel:'i:zzz'});
    zClick({zfilter:'neuf'}); ok('filtre « '+BD.neuf_label+' » : sa pastille choisie, la zone Réveil masquée',TV9.$('secZone')._h.includes(`data-zfilter="neuf" aria-pressed="true"`)===TV9.$('secZone')._h.includes('data-zfilter="neuf"')&&!new RegExp(`data-mapsel="i:${kE}"`).test((TV9.$('secZone')._h.match(/<table class="g">[\s\S]*?<\/table>/)||[''])[0]));
    zClick({zfilter:'all'}); }
  zClick({mapsel:'i:'+cand.g.k});
  ok('toucher une ligne : ligne choisie, détail juste sous elle',new RegExp(`class="zr rev[^"]* on" role="button" tabindex="0" data-mapsel="i:${kE}"`).test(TV9.$('secZone')._h)
     &&new RegExp(`data-mapsel="i:${kE}"[^>]*>[\\s\\S]*?</tr><tr class="zd">`).test(TV9.$('secZone')._h));
  zClick({zview:'map'});
  ok('vue Carte : carte dans le bloc (un seul titre), grille masquée, point choisi et barre d\'information',TV9.$('secMap').hidden===false&&!/<table class="g">/.test(TV9.$('secZone')._h)
     &&TV9.$('secZone')._h.includes(`data-zview="map" class="on"`)&&/<g class="pt rev imp sel">/.test(TV9.$('secMap')._h)&&/class="mapinfo"/.test(TV9.$('secMap')._h)&&!/data-mapfold/.test(TV9.$('secMap')._h));
  zClick({zview:'grid'});
  ok('retour à la Grille : carte masquée',TV9.$('secMap').hidden===true&&/<table class="g">/.test(TV9.$('secZone')._h));
  zClick({mapsel:''});
  ok('✕ du détail : ligne et détail refermés',!TV9.$('secZone')._h.includes('<tr class="zd">'));
  zClick({zonefold:'1'});
  ok('replier le bloc : titre seul, choix mémorisé, carte masquée',!/class="mboard"/.test(TV9.$('secZone')._h)&&TV9.$('secMap').hidden===true);
  const days1=Array.from({length:N},()=>[]); days1[e]=pick.map(s=>[s,ii]);
  const sd=det(bootN(days1));
  ok('tous les titres partis la même séance : alerte « '+BD.same_day.replace('{n}',AC.nine_min)+' » avec sa bulle (détail)',sd.includes(BD.same_day.replace('{n}',AC.nine_min))&&sd.includes(BD.same_day_tip.slice(0,30))); }

// --- ancien fichier sans groupes actifs ; vue ETF
const O=boot({'mm.secview':'tv'},{after:'delete INDUSTRIES.leaders;delete INDUSTRIES.themes;'});tab(O);
ok('ancien fichier : niveau Secteurs, pas de case Thèmes ni de bloc Groupes actifs',!/data-act=/.test(O.$('secFilt')._h)&&!kp(O).some(x=>x.k==='th')&&O.$('secAct').hidden===true&&rows(O).length>0);
// ETF : plus de bascule (27/10/2026) ; un niveau au bout du fil, retour par « ‹ Leaders actifs » ; le haut de page reste
const fil=(A,ds)=>A.L.secFilt.click({target:{closest:()=>({dataset:ds})}});
ok('fil : niveau ETF au bout, bascule ETF / TradingView masquée',/data-etf="1"/.test(A.$('secFilt')._h)&&/<span class="viewbox" hidden>/.test(html));
fil(A,{etf:'1'});
ok('niveau ETF : liste des ETF, retour « ‹ Leaders actifs », cases toujours là, Leaders actifs masqué (niveau Leaders actifs seulement)',ls['mm.secview']==='etf'&&/data-tvback="1"/.test(A.$('secFilt')._h)&&A.$('secAct').hidden===true&&A.$('secKpis').hidden===false);
fil(A,{tvback:'1'});
ok('« ‹ » : retour au classement TradingView',ls['mm.secview']==='tv'&&/data-etf="1"/.test(A.$('secFilt')._h));

// --- bascule unique après la mise à jour : vue TradingView, niveau Leaders actifs ; le choix suivant (ETF) est respecté
const lsF={}, F=boot(lsF,{after:files});tab(F);
ok('première visite : vue TradingView, Leaders actifs, bascule notée',lsF['mm.secview']==='tv'&&JSON.parse(lsF['mm.tvnav']).lvl==='act'&&lsF['mm.secrefonte']==='1'&&/data-act="1" class="on"/.test(F.$('secFilt')._h));
const lsE={'mm.secview':'etf','mm.tvnav':JSON.stringify({lvl:'ind',sec:'all',ind:null})}, E=boot(lsE,{after:files});tab(E);
ok('ancien choix ETF : remplacé une fois par TradingView / Leaders actifs',lsE['mm.secview']==='tv'&&E.$('secAct').hidden===false);
const lsE2={'mm.secview':'etf','mm.secrefonte':'1'}, E2=boot(lsE2,{after:files});tab(E2);
ok('choix ETF fait après la bascule : respecté (haut de page commun)',lsE2['mm.secview']==='etf'&&E2.$('secKpis').hidden===false);

if(bad)console.log('Error : '+bad+' contrôle(s) en échec');
