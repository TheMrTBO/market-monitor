// Onglet Secteurs, bloc « Breakouts 9M +4 % » (scan TC2000 de l'utilisateur, exception au gel du 27/10/2026) : listes du
// relevé TradingView (tv_breadth_data.js, clé breakouts). Dernier relevé sans séance choisie (le soir, avant Polygon), séance
// choisie sinon (absente : message), ★ des leaders actifs, limite et « + N autres », repli mémorisé, copie et envoi vers
// Tickers (liste, fiche d'un titre), bulle ⓘ (règle lue dans la config), bloc absent sans liste.
const fs=require('fs'),vm=require('vm');
require('./lib/fixtures');   // industries_data.js, tickers_data.js, industries/ : copie figée (tests/fixtures/)
const html=fs.readFileSync('stockbee_dashboard.html','utf8');
const main=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].pop()[1];
function boot(ls,opts={}){
  const L={},els={},DL={};
  const mkCtx=()=>new Proxy({},{get:(t,k)=>k==='measureText'?()=>({width:10}):()=>{},set:()=>true});
  const mkEl=id=>({id,children:[],style:{},classList:{_s:new Set(),add(c){this._s.add(c);},remove(c){this._s.delete(c);},toggle(c,on){if(on)this._s.add(c);else this._s.delete(c);},contains(c){return this._s.has(c);}},className:'',_h:'',dataset:{},hidden:false,value:'',tagName:'DIV',
    set innerHTML(v){this._h=v;},get innerHTML(){return this._h;},appendChild(c){this.children.push(c);return c;},addEventListener(e,f){(L[id]=L[id]||{})[e]=f;},
    setAttribute(){},querySelector(){return mkEl('q');},querySelectorAll(){return [];},getContext(){return mkCtx(id);},setPointerCapture(){},contains:()=>false,
    parentElement:{getBoundingClientRect:()=>({left:0,top:0})},clientWidth:900,clientHeight:500,offsetWidth:100,scrollIntoView(){},
    getBoundingClientRect:()=>({left:0,top:0,right:900,bottom:500,width:900,height:500}),set textContent(v){this._t=v;},get textContent(){return this._t;},set onclick(f){this._c=f;}});
  const $=id=>els[id]||(els[id]=mkEl(id));
  let seq=0;
  const document={getElementById:$,createElement:()=>mkEl('n'+(++seq)),querySelector:()=>mkEl('w'),body:Object.assign(mkEl('body'),{dataset:{}}),documentElement:{scrollWidth:1200},querySelectorAll:()=>[],
    addEventListener(e,f){(DL[e]=DL[e]||[]).push(f);}};
  const sb={document,devicePixelRatio:1,matchMedia:()=>({addEventListener(){}}),ResizeObserver:class{observe(){}},localStorage:{getItem:k=>ls[k]??null,setItem:(k,v)=>{ls[k]=v;}},
    requestAnimationFrame:f=>{f();return 1;},cancelAnimationFrame(){},addEventListener(){},innerHeight:800,innerWidth:opts.width||1200,
    getComputedStyle:()=>({getPropertyValue:()=>'#000'}),setTimeout,clearTimeout,console};
  sb.window=sb;vm.createContext(sb);
  for(const f of ["config_data.js","stockbee_data.js","prices_data.js","btc_data.js","vix_data.js","sectors_data.js","industries_data.js","tickers_data.js"])vm.runInContext(fs.readFileSync(f,'utf8'),sb);
  vm.runInContext('MM_CONFIG.sectors.kpis.tiles=["ind","rot","bo9","t9"];',sb);   // cases 9M retirées le 06/12/2026, code réactivable : testé ici
  if(opts.after)vm.runInContext(opts.after,sb);
  vm.runInContext(main,sb);
  return {L,els,DL,sb,$};
}
const strip=h=>String(h||'').replace(/<[^>]+>/g,' ').replace(/\s+/g,' ').trim();
let bad=0; const ok=(label,cond,extra)=>{ if(!cond)bad++; console.log((cond?'ok    ':'Error ')+label+(extra!==undefined?' : '+extra:'')); };
const tab=A=>A.L.tabs.click({target:{closest:()=>({dataset:{tab:'sec'}})}});
const chips=A=>[...A.$('secBo')._h.matchAll(/data-bos="([^"]+)"/g)].map(m=>m[1]);
const boClick=(A,ds)=>A.L.secBo.click({target:{closest:()=>({dataset:ds,querySelector:()=>({set textContent(v){}}),classList:{toggle(){}}})}});
const tip=(A,id)=>{A.DL.click.forEach(f=>f({target:{closest:sel=>sel==='.tipbtn'?{dataset:{tip:id},setAttribute(){},getBoundingClientRect:()=>({left:0,bottom:0})}:null},stopPropagation(){},preventDefault(){}}));return strip(A.$('pop')._h);};

const IND0=JSON.parse(fs.readFileSync('industries_data.js','utf8').replace(/^window\.INDUSTRIES = /,'').replace(/;\s*$/,''));
const CFG0=JSON.parse(fs.readFileSync('config_data.js','utf8').replace(/^[\s\S]*?window\.MM_CONFIG = /,'').replace(/;\s*$/,'')), BOC=CFG0.sectors.breakouts;
const last=IND0.dates[IND0.dates.length-1], prev=IND0.dates[IND0.dates.length-2];
const D0=IND0.leaders.days[IND0.leaders.days.length-1], leader=D0[0][0];
const evening='2099-01-02';                          // relevé du soir, plus récent que la dernière séance Polygon
const big=Array.from({length:BOC.list_limit+5},(_,i)=>['T'+i,40-i/2,9e6+i,1.5]);
const tvb=lists=>`window.TV_BREADTH={columns:['date','t2108','n','up4','down4'],rows:[['${last}',50,5100,100,90]],asof:'${last}',bo_columns:['ticker','pct','volume','vol_ratio'],breakouts:${JSON.stringify(lists)}};`;

// --- sans liste : bloc absent
let A=boot({'mm.secview':'tv'},{after:tvb({})}); tab(A);
ok('sans liste (fichier d\'avant le 27/10/2026) : bloc masqué',A.$('secBo').hidden===true);

// --- dernier relevé (soir) sans séance choisie ; séance choisie ; séance sans relevé
const ls={'mm.secview':'tv'};
A=boot(ls,{after:tvb({[last]:[[leader,12.5,20e6,2.0],['ZZZ',4.1,9e6,1.1]],[evening]:big})}); tab(A);
let h=strip(A.$('secBo')._h);
ok('sans séance choisie : dernier relevé (soir), avant la séance des cases',A.$('secBo').hidden===false&&h.includes(`${big.length} titres`)&&h.includes('Relevé TradingView du soir'),h.slice(0,160));
ok(`limite : ${BOC.list_limit} titres puis « + 5 autres »`,chips(A).length===BOC.list_limit&&h.includes('+ 5 autres'));
boClick(A,{boall:'1'});
ok('« + 5 autres » : liste complète',chips(A).length===big.length);
A.L.dPick.change({target:{value:last}});
h=strip(A.$('secBo')._h);
ok('séance choisie : sa liste, de la plus forte hausse à la plus faible',JSON.stringify(chips(A))===JSON.stringify([leader,'ZZZ'])&&!h.includes('Relevé TradingView du soir'),chips(A).join(','));
ok('★ absent pour un titre qui n\'est pas leader',!/class="bochip lead" data-bos="ZZZ"/.test(A.$('secBo')._h));
ok('titre : % du jour, volume en millions, multiple de la veille',h.includes('+12,5 %')&&h.includes('20,0 M · ×2,0')&&!h.includes('×2,0 veille'));
A.L.dPick.change({target:{value:prev}});
ok('séance sans relevé : message (pas d\'historique TradingView)',strip(A.$('secBo')._h).includes('Pas de relevé pour cette séance'));
A.L.dPick.change({target:{value:last}});

// --- ★ : tous les leaders de la séance dans la liste → autant d'étoiles que de « Leaders actifs (N) » (groupes neufs ou chauds)
const C=boot({'mm.secview':'tv'},{after:tvb({[last]:D0.map(([s],i)=>[s,30-i/100,9e6,1.2])})}); tab(C); boClick(C,{boall:'1'});
const nAct=+((strip(C.$('secAct')._h).match(/(\d+) leaders? ·/)||[])[1]);
const nStar=(C.$('secBo')._h.match(/class="bochip lead"/g)||[]).length;
ok('★ = leaders actifs de la séance (même compte que le bloc Leaders actifs)',nAct>0&&nStar===nAct&&strip(C.$('secBo')._h).includes(`★ ${nAct} leader`),`${nStar} / ${nAct}`);

// --- envoi vers Tickers (fiche d'un titre), repli mémorisé, bulle
boClick(A,{bos:'ZZZ'});
ok('toucher un titre : sa fenêtre graphique s\'ouvre (01/11/2026)',A.$('tkPop').hidden===false&&String(A.$('popTitle').textContent)==='ZZZ');
A.L.popX.click({}); ok('✕ : la fenêtre se ferme',A.$('tkPop').hidden===true);
boClick(A,{bogo:'1'});
ok('bouton du bloc : la liste 9M s\'ouvre dans le Classement (tableau, graphique, fiche)',JSON.parse(ls['mm.tvnav']).lvl==='bo');
boClick(A,{botk:'1'});
ok('« Tickers » : la liste part dans Tickers',A.$('tkInput').value===`${leader}, ZZZ`&&ls['mm.tklist']===`${leader}, ZZZ`);
tab(A); A.L.dPick.change({target:{value:last}});
boClick(A,{bofold:'1'});
h=strip(A.$('secBo')._h);
ok('repli mémorisé, résumé avec les premiers tickers',ls['mm.fold.bo']==='1'&&A.$('secBo')._h.includes('aria-expanded="false"')&&h.includes(`${leader}, ZZZ`)&&!/data-bos=/.test(A.$('secBo')._h));
const t=tip(A,'bo');
ok('bulle : règle lue dans la config (seuil de volume, +4 %)',t.includes(BOC.label)&&t.includes('8 900 000')&&t.includes('1,04'),t.slice(0,140));
const B2=boot({...ls},{after:tvb({[last]:[['ZZZ',4.1,9e6,1.1]]})}); tab(B2);
ok('repli relu au chargement suivant',B2.$('secBo')._h.includes('aria-expanded="false"'));

// --- repères (31/10/2026) : couloirs bougie forte / étendue / faible, mini-bougie, « 9M ×n » ; seuils lus dans la config
const cols9=['ticker','pct','volume','vol_ratio','dvol','pos','rr','rp','w'];
const tvb9=lists=>`window.TV_BREADTH={columns:['date','t2108','n','up4','down4'],rows:[['${last}',50,5100,100,90]],asof:'${last}',bo_columns:${JSON.stringify(cols9)},breakouts:${JSON.stringify(lists)}};`;
const P=BOC.candle_close_pct, X=BOC.extended_pct;
const L9={[evening]:[['AAA',6,2e7,1.5,4e8,P,BOC.candle_range_adr,BOC.candle_range_prev+0.1,X-1],   // seuils pile : bougie forte, pas étendu
                     ['BBB',9,2e7,1.5,3e8,95,2,2,X],                                               // bougie forte, étendu (seuil inclus)
                     ['CCC',5,2e7,1.5,2e8,P-1,2,2,1],                                              // clôture juste sous le seuil : faible
                     ['DDD',5,2e7,1.5,1e8,90,2,BOC.candle_range_prev,1]]};                          // range = veille (pas strictement au-dessus)
for(let i=1;i<=BOC.repeat_min;i++)L9[`2098-12-${String(20+i).padStart(2,'0')}`]=[['AAA',5,1e7,1.2]];
L9[last]=L9[evening];                                // même liste à la séance des cases : case « 9M à regarder »
const M=boot({'mm.secview':'tv'},{after:tvb9(L9)}); tab(M);
h=M.$('secBo')._h;
const lane=i=>(h.split(`class="bolane l${i}`)[1]||'').split('class="bolane')[0];   // l2 déplié : « bolane l2 open »
ok('couloirs : bougie forte pas étendue / étendue / faible (seuils de la config, bornes incluses ou strictes)',
  /data-bos="AAA"/.test(lane(0))&&/data-bos="BBB"/.test(lane(1))&&!/data-bos="(CCC|DDD)"/.test(h)&&/CCC, DDD/.test(strip(lane(2))));
ok('résumé : nombre à regarder et étendus',strip(h).includes('4 titres · 1 à regarder · 1 étendu'),strip(h).slice(0,120));
ok('mini-bougie verte sur les bougies fortes seulement',(h.match(/class="cdl ok"/g)||[]).length===2+1&&h.includes('class="cdl"'));
ok('étiquettes : « +X % sem. » sur l\'étendu, « 9M ×n » après repeat_min listes',
  /data-bos="BBB"[\s\S]*?botg w">\+20 % sem\./.test(h)&&new RegExp(`data-bos="AAA"[\\s\\S]*?botg m">9M ×${BOC.repeat_min}`).test(h));
boClick(M,{boweak:'1'}); h=M.$('secBo')._h;
ok('« Voir les 2 » : le couloir faible se déplie, sur toute la largeur',/data-bos="CCC"/.test(lane(2))&&/data-bos="DDD"/.test(lane(2))&&strip(lane(2)).includes('Replier')&&h.includes('class="bolane l2 open"'));
const kpi=strip((M.$('secKpis')._h.match(/data-sk="bo9"[\s\S]*?(?=<div class="kpi|$)/)||[''])[0]);
ok('case « 9M à regarder » : bougies fortes pas étendues / liste de la séance, étendues dessous',kpi.includes('9M à regarder')&&kpi.includes('1 / 4')&&kpi.includes('1 étendu'),kpi.slice(0,90));
// 02/11/2026 : type du titre (kind : s, d, e) et EP du soir (ep) publiés par le robot ; ETF et ADR à part dans le couloir faible
{ const c11=[...cols9,'kind','ep'], L11={[evening]:[['EPS',12,3e7,2,4e8,P,BOC.candle_range_adr,BOC.candle_range_prev+0.1,1,'s',1],
                                                 ['STK',5,2e7,1.5,2e8,P-1,2,2,1,'s',0],['ETX',5,2e7,1.5,1e8,P-1,2,2,1,'e',0],['DRX',5,2e7,1.5,9e7,P-1,2,2,1,'d',0]]};
  L11[last]=L11[evening];
  const K=boot({'mm.secview':'tv'},{after:`window.TV_BREADTH={columns:['date','t2108','n','up4','down4'],rows:[['${last}',50,5100,100,90]],asof:'${last}',bo_columns:${JSON.stringify(c11)},breakouts:${JSON.stringify(L11)}};`}); tab(K);
  const hk=K.$('secBo')._h, l2=(hk.split('class="bolane l2')[1]||'').split('class="bolane')[0];
  ok('EP du soir (colonne ep du relevé TradingView) : étiquette EP sans attendre le lendemain matin',new RegExp(`data-bos="EPS"[\\s\\S]*?botg ep">${BOC.marks_text.ep_tag}<`).test(hk));
  ok('couloir faible : actions d\'abord, puis « '+BOC.etf_label+' » à part (rien de retiré)',/STK/.test(strip(l2))&&new RegExp(BOC.etf_label+'</b> : ETX, DRX').test(l2)&&strip(l2).indexOf('STK')<strip(l2).indexOf('ETX'),strip(l2).slice(0,120)); }
// historique maison (01/11/2026) : industries_data.js nine, repères 1 = bougie forte, 2 = étendu ; séance sans liste TradingView
{ const TT=M.sb.MM_CONFIG.sectors.kpis.tiles_text, nD=M.sb.INDUSTRIES.dates.length, dd=Array.from({length:nD},()=>[]);
  dd[nD-2]=[['AAA',0,1],['BBB',0,3],['CCC',0],['DDD',0,1]];
  const H9=boot({'mm.secview':'tv'},{after:tvb({})+`INDUSTRIES.nine=${JSON.stringify({start:0,days:dd})};`}); tab(H9);
  H9.L.dPick.change({target:{value:H9.sb.INDUSTRIES.dates[nD-2]}});
  const kh=strip((H9.$('secKpis')._h.match(/data-sk="bo9"[\s\S]*?(?=<div class="kpi|$)/)||[''])[0]);
  ok('case « 9M à regarder » sans liste TradingView : calcul maison (2 bougies fortes pas étendues / 4, 1 étendue), mention',
     kh.includes('2 / 4')&&kh.includes('1 étendu')&&kh.includes(TT.bo9_own),kh.slice(0,120)); }
const t9=tip(M,'bo');
ok('bulle : couloirs et seuils lus dans la config',t9.includes('Couloirs')&&t9.includes(`${P} %`)&&t9.includes(`+${X} %`)&&t9.includes(BOC.edge_note.slice(0,30)),t9.slice(0,80));
// --- courbe du score TI65 repliée par défaut (audit du 31/10/2026), choix mémorisé
{ const lsS={'mm.secview':'tv'}, S=boot(lsS,{after:tvb({})}); tab(S);
  ok('Score TI65 : courbe repliée par défaut',S.$('secScoreCard').classList.contains('folded'));
  S.L.secScoreFold.click({});
  ok('toucher le titre : courbe affichée, choix mémorisé',!S.$('secScoreCard').classList.contains('folded')&&lsS['mm.fold.score']==='0'); }
process.exit(bad?1:0);
