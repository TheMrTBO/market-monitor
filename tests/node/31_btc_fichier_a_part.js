// BTC dans son propre fichier (btc_data.js, 23/12/2026) : l'onglet MM et l'onglet SA fonctionnent quel que soit le mélange de
// fichiers (cache du navigateur, transition, panne) : nouveau format, btc_data.js absent, ancien prices_data.js avec BTC.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync('stockbee_dashboard.html','utf8');
const main=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].pop()[1];
assert(/'btc_data\.js'/.test(html),'btc_data.js non chargé par la page');
function boot(prep){
let fill='',stroke='';const fills={},strokes={},bg={};
const mkCtx=id=>new Proxy({},{get:(t,k)=>k==='measureText'?()=>({width:10}):
  k==='fillRect'?(x,y,w,h)=>{(fills[id]=fills[id]||{})[fill]=(fills[id][fill]||0)+1; if(x===0&&y===0&&w>100)bg[id]=fill;}:
  k==='stroke'?()=>{(strokes[id]=strokes[id]||{})[stroke]=(strokes[id][stroke]||0)+1;}:()=>{},
  set:(t,k,v)=>{if(k==='fillStyle')fill=v;if(k==='strokeStyle')stroke=v;return true;}});
const els={},L={};let seq=0;
const mkEl=id=>{const kids={};return {id,children:[],style:{},classList:{add(){},remove(){},toggle(){}},className:'',_h:'',dataset:{},hidden:false,value:'',
 set innerHTML(v){this._h=v;},get innerHTML(){return this._h;},appendChild(c){this.children.push(c);return c;},addEventListener(e,f){(L[id]=L[id]||{})[e]=f;},
 setAttribute(){},querySelector(sel){return kids[sel]||(kids[sel]=els[id+'>'+sel]=mkEl(id+'>'+sel));},
 querySelectorAll(){return [mkEl('a'),mkEl('b')];},getContext(){return mkCtx(id);},setPointerCapture(){},contains:()=>false,
 parentElement:{getBoundingClientRect:()=>({left:0,top:0})},clientWidth:900,clientHeight:300,offsetWidth:100,
 getBoundingClientRect:()=>({left:0,top:0,right:900,bottom:300,width:900,height:300}),set textContent(v){this._t=v;},get textContent(){return this._t;},set onclick(f){this._c=f;}};};
const $=id=>els[id]||(els[id]=mkEl(id));
const ls={};
const document={getElementById:$,createElement:()=>mkEl('card'+(++seq)),querySelector:()=>mkEl('w'),body:mkEl('body'),documentElement:{scrollWidth:1200},querySelectorAll:()=>[],addEventListener(){}};
const vars={'--cbg':'#000000','--cgrid':'#1c1c1c','--cref':'#444444','--ctext':'#9aa0a6','--ccross':'#d6d6d6','--cup':'#f6e24b','--cdown':'#cf5148','--up':'#2a78d6','--down':'#e34948','--panel':'#ffffff','--muted':'#667085','--grid':'#e6e9ef','--axis':'#c3c2b7','--t2108':'#d4537e'};
const sb={document,devicePixelRatio:1,matchMedia:()=>({addEventListener(){}}),ResizeObserver:class{observe(){}},localStorage:{getItem:k=>ls[k]??null,setItem:(k,v)=>{ls[k]=v;}},
  requestAnimationFrame:f=>{f();return 1;},cancelAnimationFrame(){},addEventListener(){},getComputedStyle:()=>({getPropertyValue:k=>vars[k]||'#000'}),setTimeout,clearTimeout,console};
sb.window=sb;vm.createContext(sb);
for(const f of ['config_data.js','stockbee_data.js','prices_data.js','btc_data.js','vix_data.js'])vm.runInContext(fs.readFileSync(f,'utf8'),sb);
prep(sb);vm.runInContext(main,sb);
L.tabs.click({target:{closest:()=>({dataset:{tab:'cmp'}})}});
L.cmpMode.click({target:{closest:()=>({dataset:{m:'b100'}})}});
return {sb,leg:$('b100leg')._h,menu:$};}
const last=a=>a[a.length-1][0];
const A=boot(sb=>{delete sb.PRICES.BTC;});
assert.deepStrictEqual(Object.keys(A.sb.PRICES),['QQQ','IWM','BTC'],'nouveau format : ordre QQQ, IWM, BTC');
assert(/QQQ/.test(A.leg)&&/IWM/.test(A.leg)&&/BTC/.test(A.leg),'nouveau format : 3 courbes');
const B=boot(sb=>{delete sb.PRICES.BTC;sb.BTC=undefined;});
assert(/QQQ/.test(B.leg)&&/IWM/.test(B.leg)&&!/BTC/.test(B.leg),'btc_data.js absent : QQQ et IWM restent affichés');
const C=boot(sb=>{sb.PRICES.BTC=sb.BTC;sb.BTC=undefined;});
assert(/BTC/.test(C.leg),'ancien prices_data.js avec BTC, sans btc_data.js : BTC affiché');
const D=boot(sb=>{sb.PRICES.BTC=sb.BTC.slice(0,-3);});
assert.strictEqual(last(D.sb.PRICES.BTC),last(D.sb.BTC),'les deux présents : btc_data.js l\'emporte');
console.log('ok : 4 mélanges de fichiers');
