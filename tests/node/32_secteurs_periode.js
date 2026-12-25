// Onglet Secteurs, menu « Période » de la frise (23/12/2026) : 12 derniers mois, année en cours, années archivées
// (archives/<année>.js) ; toute la page suit ; la période suit la date choisie ; les autres onglets gardent les données du jour.
const fs=require('fs'),vm=require('vm');
require('./lib/fixtures');   // industries_data.js, tickers_data.js, industries/ : copie figée (tests/fixtures/)
const html=fs.readFileSync('stockbee_dashboard.html','utf8');
const main=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].pop()[1];
function boot(ls,opts={}){
  // antérieur à la refonte du 27/10/2026 : vue ETF par défaut, bascule unique vers TradingView déjà faite (nouveau comportement : test 23)
  if(!('mm.secrefonte' in ls))ls['mm.secrefonte']='1';
  if(!('mm.secview' in ls))ls['mm.secview']='etf';
  // antérieur à la refonte du 27/10/2026 : vue TradingView ouverte sur Secteurs (défaut actuel : Leaders actifs, test 23)
  if(!('mm.tvnav' in ls))ls['mm.tvnav']=JSON.stringify({lvl:'sec',sec:'all',ind:null});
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
  // cases d'avant l'audit du 31/10/2026 (code toujours là, réactivable par la config) : ce test les vérifie ; défaut actuel : opts.tiles=false
  if(opts.tiles!==false)vm.runInContext('MM_CONFIG.sectors.kpis.tiles=["sec","ind","rot","rr","stk","th"];',sb);
  if(opts.after)vm.runInContext(opts.after,sb);
  vm.runInContext(main,sb);
  return {L,els,DL,R,Sx,M,sb,$,document,html:vm};
}

const strip=h=>String(h||'').replace(/<[^>]+>/g,' ').replace(/\s+/g,' ').trim();
let bad=0; const ok=(label,cond,extra)=>{ if(!cond)bad++; console.log((cond?'ok    ':'Error ')+label+(extra!==undefined?' : '+extra:'')); };

const tab=(A,t)=>A.L.tabs.click({target:{closest:()=>({dataset:{tab:t}})}});
const pick=(A,v)=>A.L.secPer.change({target:{value:v}});
const opts=A=>[...A.$('secPer')._h.matchAll(/<option value="([^"]+)"/g)].map(m=>m[1]);
const date=(A,d)=>A.L.dPick.change({target:{value:d}});
const scripts=A=>A.document.body.children.filter(x=>x.src);
const arrive=(A,re)=>{const el=scripts(A).filter(x=>re.test(x.src)).pop();if(!el)return null;const f=decodeURIComponent(el.src.split('?')[0]);vm.runInContext(fs.readFileSync(f,'utf8'),A.sb);el.onload();return f;};
const strips=A=>{const r=A.R.friseCv||[];let i=r.length-1;while(i>0&&r[i][1]!==4)i--;return r.slice(i+1);};   // bandes du dernier dessin (après le fond, x = 4)
const A=boot({'mm.secview':'tv','mm.secrefonte':'1','mm.tvnav':JSON.stringify({lvl:'ind',sec:'all',ind:null})},{tiles:false});
const CFG=A.sb.MM_CONFIG, P=CFG.sectors.period, LIVE=A.sb.INDUSTRIES, Y=String(P.archives[0]), Y2=String(P.archives[P.archives.length-1]);
tab(A,'sec');
const cur=LIVE.asof.slice(0,4);
ok('menu : 12 derniers mois d\'abord, puis les années de la plus récente à la plus ancienne',opts(A)[0]==='12m'&&opts(A).slice(1).join()===opts(A).slice(1).sort().reverse().join()&&opts(A).includes(cur)&&P.archives.every(y=>opts(A).includes(String(y))),opts(A).join(', '));
ok('par défaut : 12 derniers mois, aucune archive chargée',A.$('secPer').value==='12m'&&!scripts(A).some(x=>/\/\d{4}(\.js|\/)/.test(x.src)));
A.R.friseCv=[];pick(A,cur);
ok('année en cours : données du jour, sans chargement ; séance inchangée',A.$('secPer').value===cur&&!scripts(A).some(x=>/\/\d{4}(\.js|\/)/.test(x.src))&&A.$('dPick').value===A.$('dPick').max);
const nCur=LIVE.dates.filter(d=>d.startsWith(cur)).length;
ok('frise : une bande par séance de l\'année en cours',Math.abs(strips(A).length-nCur)<=2,strips(A).length+' / '+nCur);
// année archivée
A.R.friseCv=[];pick(A,Y);
ok('année passée : chargement demandé et annoncé',scripts(A).some(x=>x.src.startsWith(P.folder+'/'+Y+'.js'))&&A.$('secWarn').hidden===false&&A.$('secWarn')._h.includes(Y),A.$('secWarn')._h);
ok('la séance choisie devient la dernière de l\'année',A.$('dPick').value.startsWith(Y+'-12'),A.$('dPick').value);
A.R.friseCv=[];arrive(A,new RegExp('^'+P.folder+'/'+Y+'\\.js'));
const D=A.sb.SECTEURS_ANNEES[Y], nY=D.dates.filter(d=>d.startsWith(Y)).length;
ok('chargée : bandeau retiré, menu sur l\'année',A.$('secWarn').hidden===true&&A.$('secPer').value===Y);
ok('frise : toutes les séances de l\'année, et elles seules',strips(A).length===nY,strips(A).length+' / '+nY);
ok('note de la frise : date avec l\'année',A.$('secKpiNote')._t.includes(Y),A.$('secKpiNote')._t);
// classement recalculé à part : TI65 des groupes à la dernière séance de l'année
const sc=(c,e)=>{let a=0,b=0;for(let i=e-64;i<=e;i++){b+=c[i];if(i>e-7)a+=c[i];}return a/7/(b/65);};
const top=D.industries.filter(x=>x.n>=CFG.industries.min_members).map(x=>[x.k,sc(x.c,D.dates.length-1)]).sort((a,b)=>b[1]-a[1])[0][0];
const first=(A.$('secRows')._h.match(/<tr data-s="([^"]+)"/)||[])[1].replace(/&amp;/g,'&');
ok('Classement de l\'année : premier groupe = recalcul du TI65',first===top,first+' / '+top);
ok('répartition des leaders de l\'année affichée',A.$('secRep').hidden===false&&/leaders actifs/.test(A.$('secRep')._h));
const nd=D.nine.days[D.nine.days.length-1].filter(x=>(x[2]&1)&&!(x[2]&2)).map(x=>x[0]);
ok('« Ce matin » : 9M à bougie forte de l\'historique maison (pas de liste TradingView cette année-là)',nd.length?nd.some(x=>A.$('secNow')._h.includes('data-pop="'+x+'"')):/calcul maison/.test(A.$('secNow')._h),nd.join(', ')||'aucun');
// « Ce matin » : titres d'un même groupe réunis sous son nom (24/12/2026), sur la première séance de l'année qui en a
{ const NW=CFG.sectors.now, S=D.nine.start; let hit=null;
  for(let e=D.dates.length-1;e>=S&&!hit;e--){ if(!D.dates[e].startsWith(Y)) continue; const g=new Map(), t=(D.nine.days[e-S]||[]).filter(x=>(x[2]&1)&&!(x[2]&2)); if(t.length>NW.max) continue;
    t.forEach(x=>g.set(x[1],[...(g.get(x[1])||[]),x[0]])); const o=[...g].find(([,v])=>v.length>=NW.group_min); if(o) hit={d:D.dates[e],k:D.industries[o[0]].k,t:o[1],all:t.map(x=>x[0])}; }
  if(hit){ const back=A.$('dPick').value; A.$('dPick').value=hit.d; A.L.dPick.change({target:A.$('dPick')});
    const h=A.$('secNow')._h, p=(h.match(/<span class="nowp".*?<\/button><\/span>/g)||[]).find(x=>x.includes('aria-label="'+hit.k.replace(/&/g,'&amp;')+'"'))||'';
    ok('« Ce matin » : titres d\'un même groupe côte à côte sous son nom, chaque titre une seule fois',hit.t.every(x=>p.includes('data-pop="'+x+'"'))&&hit.all.every(x=>h.split('data-pop="'+x+'"').length===2),JSON.stringify(hit));
    A.$('dPick').value=back; A.L.dPick.change({target:A.$('dPick')}); }
  else ok('« Ce matin » : aucune séance à regrouper dans les données de test',false); }
// survol : première séance de l'année au bord gauche de la frise
A.$('friseCv').getBoundingClientRect=()=>({left:0,top:0,width:900,height:48});
A.L.friseCv.click({pointerType:'mouse',clientX:4,clientY:10});
ok('frise : clic au bord gauche = première séance de l\'année',A.$('dPick').value===D.dates.find(d=>d.startsWith(Y))&&A.$('secPer').value===Y,A.$('dPick').value);
// cours des actions : dossier de l'année
A.L.secRows.click({target:{closest:sel=>sel==='[data-open]'?{dataset:{open:top}}:null}});
const f=arrive(A,new RegExp('^'+P.folder+'/'+Y+'/'));
ok('actions d\'un groupe : fichier de l\'année, lignes affichées',!!f&&/<tr data-s=/.test(A.$('secRows')._h),f);
// résumé d'un titre (barre de recherche, fenêtre graphique) : à la séance choisie, pas à la dernière. L'index Tickers de la copie
// figée a d'autres noms de groupes : le titre y est rangé, pour ce contrôle, dans le premier groupe de l'archive
{ const I=D.industries.find(x=>x.k===top), F=A.sb.TV_STOCKS[I.f], T=A.sb.TICKERS, cs=T.cols.indexOf('s'), ci=T.cols.indexOf('ind'), ck=T.cols.indexOf('kept');
  const d0=D.dates.find(d=>d.startsWith(Y+'-06')), row=F.rows.find(r=>T.rows.some(q=>q[cs]===r[0])&&r[3].every(v=>v!=null));
  const t=T.rows.find(q=>q[cs]===row[0]), was=[t[ci],t[ck]]; T.inds.push([top,T.inds[t[ci]][1]]); t[ci]=T.inds.length-1; t[ck]=1;
  date(A,d0); A.$('secFindIn').value=row[0]; A.L.secFind.submit({preventDefault(){}});
  const k=F.dates.indexOf(d0), v=(sc(row[3],k)-1)*100, h=strip(A.$('secSrch')._h), txt=Math.abs(v).toFixed(2).replace('.',',');
  const rk=1+F.rows.filter(q=>sc(q[3],k)>sc(row[3],k)&&q[3].slice(k-64,k+1).every(x=>x!=null)).length;
  ok('résumé d\'un ticker : TI65 et rang à la séance choisie',h.includes(txt)&&h.includes(rk+' /'),row[0]+' '+txt+', '+rk+'e | '+h.slice(0,170));
  [t[ci],t[ck]]=was; T.inds.pop(); }
// pas de vue sur la suite : la fiche du titre choisi donne la clôture de la séance, pas celle de fin d'année
{ const d0=D.dates.find(d=>d.startsWith(Y+'-06')), F=A.sb.TV_STOCKS[D.industries.find(x=>x.k===top).f], k=F.dates.indexOf(d0); date(A,d0);
  const f=strip(A.$('secFacts')._h), hit=F.rows.find(r=>(A.$('secTitle').textContent||'').startsWith(r[0]+' ·'));
  ok('fiche : clôture de la séance choisie',!!hit&&f.includes(hit[3][k].toFixed(2).replace('.',',')),(hit&&hit[0]+' '+hit[3][k])+' | '+f.slice(0,60)); }
// autres onglets : données du jour ; retour : la période est gardée
let seen=null;tab(A,'tk');
ok('onglet Tickers : aucun fichier d\'archive demandé ensuite',(()=>{const n=scripts(A).filter(x=>x.src.startsWith(P.folder+'/')).length;A.$('tkInput').value='AAPL';if(A.L.tkGo&&A.L.tkGo.click)A.L.tkGo.click();return scripts(A).filter(x=>x.src.startsWith(P.folder+'/')).length===n;})());
tab(A,'sec');ok('retour dans Secteurs : même période',A.$('secPer').value===Y);
// la période suit la date
date(A,LIVE.asof);ok('date du jour choisie : retour aux 12 derniers mois',A.$('secPer').value==='12m',A.$('secPer').value);
date(A,Y2+'-06-14');ok('date d\'une autre année : la période suit',A.$('secPer').value===Y2&&A.$('dPick').value.startsWith(Y2+'-06'),A.$('secPer').value+' '+A.$('dPick').value);
const el=scripts(A).filter(x=>x.src.startsWith(P.folder+'/'+Y2+'.js')).pop();el.onerror();
ok('archive introuvable : dit clairement',A.$('secWarn').hidden===false&&/introuvables/.test(A.$('secWarn')._h),A.$('secWarn')._h);
{ const n=scripts(A).length; pick(A,Y2); ok('archive introuvable : rechoisir l\'année relance le chargement',scripts(A).length===n+1&&scripts(A).pop().src.startsWith(P.folder+'/'+Y2+'.js')); }
pick(A,'12m');ok('12 derniers mois : dernière séance, bandeau retiré',A.$('dPick').value===A.$('dPick').max&&A.$('secPer').value==='12m'&&!/introuvables/.test(A.$('secWarn').hidden?'':A.$('secWarn')._h));
// 12 derniers mois, séance passée : graphique cadré sur elle, fiche à sa clôture
{ const N=A.sb.INDUSTRIES, d0=N.dates[N.dates.length-60], I=N.industries.filter(x=>x.n>=3).find(x=>fs.existsSync('industries/'+x.f+'.js'));
  vm.runInContext(fs.readFileSync('industries/'+I.f+'.js','utf8'),A.sb); A.L.secRows.click({target:{closest:sel=>sel==='[data-open]'?{dataset:{open:I.k}}:null}}); date(A,d0);
  const t=(A.$('secTitle').textContent||'').split(' ·')[0], F=A.sb.TV_STOCKS[I.f], x=F.rows.find(q=>q[0]===t), k=F.dates.indexOf(d0);
  const f=strip(A.$('secFacts')._h).replace(/\s/g,''), v=x?x[3][k].toFixed(2).replace('.',','):null;
  ok('12 derniers mois, séance passée : clôture de cette séance dans la fiche',v!=null&&x[3][k]!==x[3][x[3].length-1]&&f.includes('Clôture'+v),t+' '+v+' | '+f.slice(0,40)); }
// la suite après la séance choisie : dernière séance de l'archive la plus ancienne, prolongée par l'année d'après sans saut
{ const C=boot({'mm.secview':'tv','mm.secrefonte':'1','mm.tvnav':JSON.stringify({lvl:'ind',sec:'all',ind:null})},{tiles:false});
  tab(C,'sec'); pick(C,Y2); arrive(C,new RegExp('^'+P.folder+'/'+Y2+'\\.js')); const ny=String(+Y2+1), O=C.sb.SECTEURS_ANNEES[Y2];
  const g=O.industries.filter(x=>x.n>=CFG.industries.min_members)[0].k; C.L.secRows.click({target:{closest:sel=>sel==='[data-open]'?{dataset:{open:g}}:null}});
  arrive(C,new RegExp('^'+P.folder+'/'+Y2+'/')); const want=scripts(C).filter(x=>x.src.startsWith(P.folder+'/'+ny+'/')).pop();
  ok('dernière séance de l\'année : fichier de l\'année suivante demandé',C.$('dPick').value===O.asof&&!!want,want&&want.src);
  const right=()=>(C.R.secCanvas||[]).filter(r=>r[1]>900*(P.chart_at+3)/100&&r[1]<840&&r[3]<30).length;   // bougies et volumes à droite de la séance choisie
  C.R.secCanvas=[]; date(C,O.dates[O.dates.length-2]); date(C,O.asof); C.R.secCanvas=[]; C.L.secRows.click({target:{closest:()=>null}}); const n0=right();
  C.R.secCanvas=[]; arrive(C,new RegExp('^'+P.folder+'/'+ny+'/')); const n1=right();
  ok('suite reçue : bougies dessinées après la séance choisie, qui ne change pas',C.$('dPick').value===O.asof&&n1>=20&&n0===0,n0+' puis '+n1); }
// première séance d'une nouvelle année (dernière séance renommée) : menu à jour, frise d'une bande, rien ne casse
{ const ny=String(+cur+1), d=ny+'-01-04', B=boot({'mm.secview':'tv','mm.secrefonte':'1','mm.tvnav':JSON.stringify({lvl:'ind',sec:'all',ind:null})},{tiles:false,
    after:`{const D='${d}',I=INDUSTRIES,R=STOCKBEE.rows,o=I.asof,i=R.findIndex(r=>r[0]===o||r.date===o);I.dates[I.dates.length-1]=D;I.asof=D;if(i>=0){if(Array.isArray(R[i]))R[i][0]=D;else R[i].date=D;}}`});
  tab(B,'sec'); const O=opts(B); B.R.friseCv=[]; pick(B,ny);
  ok('nouvelle année : '+ny+' au menu, frise d\'une séance dessinée, classement affiché',O[1]===ny&&strips(B).length===1&&B.$('secPer').value===ny&&/<tr data-s=/.test(B.$('secRows')._h),O.join(' ')+' | bandes '+strips(B).length); }
// suite des cases (24/12/2026) : en début d'année, courbes et jauges 12 mois prolongées par archives/suite.js
// la copie figée n'a que ~190 séances : fenêtres raccourcies pour vérifier qu'un recul suffisant ne charge rien
for(const [w,want] of [[60,false],[252,true]]){ const B=boot({'mm.secview':'tv'},{tiles:false,after:`MM_CONFIG.sectors.kpis.record_sessions=${w};MM_CONFIG.ti65.spark=${w};`}); tab(B,'sec');
  ok('suite : '+(want?'demandée quand le recul manque':'pas chargée tant que le recul suffit')+' (fenêtre '+w+')',scripts(B).some(x=>x.src.includes(P.suite+'.js'))===want); }
for(const y of P.archives.map(String)){
  const B=boot({'mm.secview':'tv','mm.secrefonte':'1','mm.tvnav':JSON.stringify({lvl:'ind',sec:'all',ind:null})},{tiles:false}); tab(B,'sec');
  pick(B,y); arrive(B,new RegExp('^'+P.folder+'/'+y+'\\.js')); const D=B.sb.SECTEURS_ANNEES[y], d=D.dates.filter(x=>x.startsWith(y+'-01'))[14]; date(B,d);
  const tile=id=>B.$('secKpis')._h.split('<div class="kpi ').find(x=>x.includes('data-sk="'+id+'"'))||'', before=tile('ind');
  arrive(B,new RegExp('^'+P.folder+'/'+P.suite+'\\.js')); const S=B.sb.SECTEURS_SUITE.rows, at=S.findIndex(r=>r[0]===d), after=tile('ind');
  // attendu, recalculé à part : valeurs de l'archive quand elles existent, sinon celles de la suite, sur 252 séances avant la séance choisie
  const G=D.industries.filter(x=>x.n>=CFG.industries.min_members), own=x=>{const e=D.dates.indexOf(x);if(e<64)return null;const v=G.map(g=>g.c.slice(e-64,e+1).every(c=>c!=null)?sc(g.c,e):null).filter(v=>v!=null);return v.length?100*v.filter(z=>z>1).length/v.length:null;};
  const W=CFG.sectors.kpis.record_sessions, prev=S.slice(at-W,at).map(r=>{const o=own(r[0]);return o!=null?o:100*r[1]/r[2];}), v=own(d);
  const want=[Math.min(...prev,v),Math.max(...prev,v)].map(x=>Math.round(x)+' %'), got=strip((after.match(/<div class="g3"[\s\S]*$/)||[''])[0]).replace(/\u202f|\u00a0/g,' ');
  ok('suite '+y+' : jauge 12 mois absente avant, juste après chargement',!/class="g3"/.test(before)&&prev.length===W&&got.includes(want[0])&&got.includes(want[1]),got+' / '+want.join(' - '));
  const n=h=>Math.max(...[...h.matchAll(/(?:points|d)="([^"]*)"/g)].map(m=>(m[1].match(/[\d.]+[ ,][\d.]+/g)||[]).length),0);
  ok('suite '+y+' : courbe nettement plus longue, chiffre du jour inchangé',n(after)>200&&n(before)<120&&strip(before).split('%')[0]===strip(after).split('%')[0],n(before)+' -> '+n(after)+' points');
  ok('suite '+y+' : demandée une seule fois',scripts(B).filter(x=>x.src.includes(P.suite+'.js')).length===1);
}
process.exit(bad?1:0);
