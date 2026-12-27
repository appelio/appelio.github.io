"use strict";
const $=id=>document.getElementById(id);
const CATALOG_BASE="https://raw.githubusercontent.com/appelio/appelio.github.io/catalog/";
const LOCAL_CATALOG_BASE="./catalog-data/";
const STOP=new Set("a an the and or for to of in on at by with from is are was were be been it this that as if not you your we our they their i can will may would should has have had using use used".split(" "));
const ALIASES=[
 [/音声電卓|電卓|計算機|計算器|四則演算/g,"calculator"],[/バイク|二輪|オートバイ/g,"motorcycle"],[/画像編集|写真編集/g,"image editor"],[/画像|写真/g,"image"],[/ゲーム/g,"game"],[/技術|工学/g,"engineering"],[/単位換算|単位変換/g,"unit converter"],[/翻訳/g,"translator"],[/地図/g,"map"],[/ナビ/g,"navigation"],[/時計/g,"clock"],[/タイマー/g,"timer"],[/メモ帳|メモ/g,"notes"],[/天気/g,"weather"],[/お絵描き/g,"drawing"],[/音楽/g,"music"],[/動画/g,"video"],[/家計簿/g,"expense tracker"],[/トルク/g,"torque"],[/圧力/g,"pressure"],[/履歴/g,"history"],[/電圧/g,"voltage"],[/速度/g,"speed"],[/衣服|服/g,"clothing"],[/靴/g,"shoes"],[/音声/g,"voice"],[/バンク角/g,"lean angle"]
];
const normalized=s=>String(s??"").normalize("NFKC").toLowerCase().trim();
function words(s){
 const result=new Set();
 for(const t of normalized(s).match(/[\u3040-\u30ff\u3400-\u9fff々]+|[a-z0-9\u00c0-\u024f\u0370-\u052f\u0600-\u06ff\u0900-\u097f\uac00-\ud7af]+/g)||[]){
  if(/^[\u3040-\u30ff\u3400-\u9fff々]+$/.test(t)){if(t.length===1)result.add(t);else for(let i=0;i<t.length-1;i++)result.add(t.slice(i,i+2))}
  else if(t.length>=2&&t.length<=64&&!STOP.has(t)&&!/^\d+$/.test(t))result.add(t);
 }
 return [...result];
}
function translate(q){let s=q;for(const [re,value] of ALIASES)s=s.replace(re," "+value+" ");return s.replace(/\s+/g," ").trim()}
function shardNumber(word){let h=2166136261;for(const ch of word)h=Math.imul(h^ch.codePointAt(0),16777619)>>>0;return h%64}
function node(tag,cls,text){const n=document.createElement(tag);if(cls)n.className=cls;if(text!=null)n.textContent=text;return n}
// Curated exception: the official SolidCraft web app is deployed on GitHub Pages at a custom domain.
function safePages(value){try{const u=new URL(value);return u.protocol==="https:"&&!u.username&&!u.password&&!u.port&&(/^[a-z0-9-]+\.github\.io$/.test(u.hostname)||u.href==="https://app.solidcraft.io/")?u.href:null}catch{return null}}
// External sites are only listed from the editorially approved registry.
function approvedURL(value){
 if(typeof value!=="string"||/[\x00-\x20\\]/.test(value))return null;
 try{const u=new URL(value),host=u.hostname;if(u.protocol!=="https:"||u.username||u.password||u.port||host==="appelio.github.io"||!/^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{1,62}$/i.test(host)||/\.(?:local|localhost|test|invalid|internal|onion)$/i.test(host))return null;return u.href}catch{return null}
}
const CATEGORIES={
 "電卓":{label:"電卓・計算・単位換算",re:/\b(?:calculator|calculation|calculadora|calculatrice|rechner|unit[ -]converter|arithmetic)\b|電卓|計算機|計算器|単位換算|単位変換|계산기/iu},
 "バイク":{label:"バイク・二輪",re:/\b(?:motorcycle|motorbike|motorrad|motorbike|bikelogger)\b|バイク|二輪|オートバイ|motocicleta|moto\b/iu},
 "画像編集":{label:"画像・写真・描画",re:/\b(?:image[ -](?:editor|editing|processing|converter)|photo[ -](?:editor|editing)|drawing|painting|pixel[ -]art|graphics[ -]editor)\b|画像編集|写真編集|お絵描き|画像処理/iu},
 "ゲーム":{label:"ゲーム・パズル",re:/\b(?:games?|gaming|puzzle|arcade|juego|jeux|spiel|jogo)\b|ゲーム|パズル|게임/iu},
 "技術":{label:"CAD・工学・科学・開発ツール",re:/\b(?:cad|cae|cam|parametric|engineering|engenharia|ingénierie|3d[ -]model(?:ing|ling)?|geometric[ -]constraints|kinematics|mechanisms|science|scientific|physics|chemistry|electronics|circuit|simulation|simulator|developer[ -]tool|devtools|programming|code[ -]editor|data[ -]science|statistics|hydraulics|hidraulica|construction[ -]management)\b|工学|機械設計|技術|科学|物理|化学|回路|シミュレータ|開発ツール|공학/iu}
};
function appURL(a){
 if(!a?.registered)return safePages(a?.url);
 return a.reviewed===true&&/^external\/[a-z0-9][a-z0-9-]{0,79}$/.test(a.repo||"")?approvedURL(a.url):null
}
function categoryMatches(a,category){
 const def=CATEGORIES[category];if(!def)return false;
 return def.re.test(normalized([a.name,a.description,a.excerpt,(a.topics||[]).join(" ")].join(" ")).replace(/[_-]/g," "));
}
function link(text,url,cls){const a=node("a",cls,text);a.href=url;a.target="_blank";a.rel="noopener noreferrer";return a}
async function getJSON(url,ms=10000){
 const c=new AbortController(),timeout=setTimeout(()=>c.abort(),ms);
 try{const r=await fetch(url,{signal:c.signal,cache:"default",referrerPolicy:"no-referrer"});if(!r.ok)throw Error("HTTP "+r.status);return await r.json()}finally{clearTimeout(timeout)}
}
function validCatalog(c){return c&&c.schema===1&&Array.isArray(c.apps)&&typeof c.updated==="string"&&(c.index&&typeof c.index==="object"||c.shards===64)}
let initial=null,catalog=null,shards=new Map(),query="",serial=0,lastResults=[],offset=0,loading=true,warning="";
const PER_PAGE=24;
let translations=Object.create(null),translationsLoaded=false,translationsFailed=false;
const TRANSLATION_CHOICES=new Set(["auto","ja","en","original"]);
let translationLanguage="auto";
try{const saved=localStorage.getItem("appelio-translation-language");if(TRANSLATION_CHOICES.has(saved))translationLanguage=saved}catch{}
function targetLanguage(){return translationLanguage==="auto"?(navigator.language?.toLowerCase().startsWith("ja")?"ja":"en"):translationLanguage}
function recordFor(a,field){
 const key=String(a.repo||"").toLowerCase(),fields=Object.hasOwn(translations,key)?translations[key]:null;
 const r=fields&&Object.hasOwn(fields,field)?fields[field]:null;
 return r&&r.original===a[field]?r:null;
}
function fieldText(a,field,lang=targetLanguage()){
 const r=recordFor(a,field),raw=String(a[field]||"");
 const t=r&&["ja","en"].includes(lang)&&Object.hasOwn(r,lang)&&typeof r[lang]==="string"&&r[lang].length<=2400?r[lang]:null;
 return {value:t||raw,translated:!!t&&t!==raw,source:r?.source||(/[\u3040-\u30ff]/.test(raw)?"ja":/[\uac00-\ud7af]/.test(raw)?"ko":""),manual:r?.manual===true,lang:t&&t!==raw?lang:(r?.source||""),untranslated:raw&&raw!=="説明なし"&&["ja","en"].includes(lang)&&!t&&r?.source!==lang&&!(lang==="ja"&&/[\u3040-\u30ff]/.test(raw))};
}
function translatedSearchText(a){
 return ["description","excerpt"].flatMap(field=>["ja","en"].map(lang=>fieldText(a,field,lang))).filter(x=>x.translated).map(x=>x.value).join(" ");
}
function acceptTranslations(data){
 if(data?.schema!==1||!data.apps||typeof data.apps!=="object"||Array.isArray(data.apps))return false;
 translations=data.apps;translationsLoaded=true;return true;
}
function applyLanguage(nodeValue,info){
 if(/^[a-z]{2,3}(?:-[a-z]{2,4})?$/i.test(info.lang))nodeValue.lang=info.lang;
}
function languageName(code){
 if(!code||code==="und")return "言語不明";
 // Argos uses zt for Traditional Chinese.
 const tag=code==="zt"?"zh-Hant":code;
 try{return new Intl.DisplayNames(["ja"],{type:"language"}).of(tag)||"不明"}catch{return "不明"}
}
function sourceLanguageLine(info){
 return node("div","source-language",languageName(info.source));
}
function translationBlock(parent,info,original){
 if(!original||original==="説明なし")return;
 if(!info.translated){
  if(info.untranslated)parent.append(node("div","translation-label","未翻訳"));
  return;
 }
 const note=node("details","translation-label"),summary=node("summary",null,(info.manual?"翻訳":"自動翻訳")+" / 原文表示");
 const text=node("p",null,original);if(/^[a-z]{2,3}(?:-[a-z]{2,4})?$/i.test(info.source))text.lang=info.source;
 note.append(summary,text);parent.append(note);
}

// Append curated seeds missing from the generated catalog until the next scheduled crawl.
// Preserve all existing indices and remap only the appended seed postings.
function mergeSeeds(c,seed){
 if(!seed||!seed.index)return c;
 const apps=c.apps.slice(),existing=new Set(apps.map(a=>a.repo)),remap=new Map();
 seed.apps.forEach((a,i)=>{if(a.known&&!existing.has(a.repo)&&appURL(a)){remap.set(i,apps.length);apps.push(a);existing.add(a.repo)}});
 if(!remap.size)return c;
 const seedPostings=Object.create(null);
 for(const [term,ids] of Object.entries(seed.index)){const added=ids.filter(i=>remap.has(i)).map(i=>remap.get(i));if(added.length)seedPostings[term]=added}
 return {...c,apps,seedPostings};
}
async function postings(c,term){
 const extra=c.seedPostings?.[term]||[];
 if(c.index)return [...(Object.hasOwn(c.index,term)?c.index[term]:[]),...extra];
 const part=shardNumber(term),key=c.updated+":"+part;
 if(!shards.has(key)){const file="terms-"+String(part).padStart(2,"0")+".json?v="+encodeURIComponent(c.updated);
  const p=getJSON((c.dataBase||CATALOG_BASE)+file).then(d=>{if(d.updated!==c.updated||!d.terms)throw Error("Index changing");return d.terms});
  shards.set(key,p);p.catch(()=>shards.delete(key));
 }
 const map=await shards.get(key);return [...(Object.hasOwn(map,term)?map[term]:[]),...extra];
}
async function ranked(c,q){
 const n=normalized(q);if(!n)return c.apps.map((_,i)=>({i,score:c.apps[i].known?1000:0})).sort((a,b)=>b.score-a.score||a.i-b.i);
 if(Object.hasOwn(CATEGORIES,n))return c.apps.map((a,i)=>({a,i})).filter(({a})=>categoryMatches(a,n)).map(({i})=>({i,score:c.apps[i].known?1000:0}));
 const variants=[...new Set([n,normalized(translate(n))])],scores=new Map();
 for(const variant of variants){
  const tokens=words(variant).slice(0,36);if(!tokens.length)continue;
  const lists=await Promise.all(tokens.map(t=>postings(c,t)));
  if(lists.some(list=>!Array.isArray(list)||!list.length))continue;
  const sorted=lists.slice().sort((a,b)=>a.length-b.length),others=sorted.slice(1).map(a=>new Set(a));
  for(const i of sorted[0])if(Number.isInteger(i)&&i>=0&&i<c.apps.length&&others.every(s=>s.has(i)))scores.set(i,Math.max(scores.get(i)||0,15+tokens.length*2));
 }
 // Name and description matches also find partial app names without a full token match.
 c.apps.forEach((a,i)=>{
  const name=normalized(a.name),repo=normalized(a.repo),desc=normalized(a.description),translated=normalized(translatedSearchText(a)),hay=[name,repo,desc,normalized((a.topics||[]).join(" ")),translated].join(" ");
  const translatedWords=translated?new Set(words(translated)):null;
  let s=scores.get(i)||0;
  for(const v of variants){
   if(!v)continue;
   if(name===v||repo===v||repo.split("/")[0]===v)s=Math.max(s,150);
   else if(name.includes(v)||repo.includes(v))s=Math.max(s,75);
   else if(hay.includes(v))s=Math.max(s,35);
   else if(translatedWords){const tokens=words(v);if(tokens.length&&tokens.every(t=>translatedWords.has(t)))s=Math.max(s,15+tokens.length*2)}
  }
  if(s)scores.set(i,s+(a.known?4:0));
 });
 return [...scores].map(([i,score])=>({i,score})).sort((a,b)=>b.score-a.score||a.i-b.i);
}

const motionMedia=window.matchMedia("(prefers-reduced-motion: reduce)");
let motionEnabled=true;
try{motionEnabled=localStorage.getItem("appelio-magic")!=="off"}catch{}
function canAnimate(){return motionEnabled&&!motionMedia.matches}
function updateMotion(){
 document.body.classList.toggle("magic-on",canAnimate());
 const b=$("motion-toggle");b.setAttribute("aria-pressed",String(motionEnabled));b.title=motionEnabled?"魔法の演出をオフ":"魔法の演出をオン";
 if(!canAnimate()){$("magic-layer").replaceChildren();$("hero").classList.remove("casting")}
}
function burst(x,y,strength=10){
 if(!canAnimate()||!Number.isFinite(x)||!Number.isFinite(y))return;
 const layer=$("magic-layer");
 while(layer.children.length>65)layer.firstElementChild.remove();
 const colors=["#bc862b","#dfbb66","#9169c6","#b3a0d2"],symbols=["✦","✧","·","✦"];
 for(let i=0;i<strength;i++){
  const p=node("span","magic-particle",symbols[i%symbols.length]),angle=(i/strength)*Math.PI*2+Math.random()*.4,d=24+Math.random()*54;
  p.style.setProperty("--x",x+"px");p.style.setProperty("--y",y+"px");
  p.style.setProperty("--dx",Math.cos(angle)*d+"px");p.style.setProperty("--dy",Math.sin(angle)*d+"px");
  p.style.setProperty("--rot",(Math.random()*150-75)+"deg");p.style.setProperty("--spark",colors[i%colors.length]);p.style.setProperty("--size",(8+Math.random()*12)+"px");
  layer.append(p);setTimeout(()=>p.remove(),850);
 }
}
function centerBurst(el,n=10){if(!el||!canAnimate())return;const r=el.getBoundingClientRect();burst(r.left+r.width/2,r.top+r.height/2,n)}
function castEffect(){
 if(!canAnimate())return;
 const hero=$("hero");hero.classList.remove("casting");void hero.offsetWidth;hero.classList.add("casting");
 centerBurst(hero.querySelector(".hero-emblem"),15);
 setTimeout(()=>hero.classList.remove("casting"),700);
}
function countGlow(){if(!canAnimate())return;const el=$("count");el.classList.remove("flash");void el.offsetWidth;el.classList.add("flash")}
function activeChip(q,surprise=false){
 for(const b of $("chips").querySelectorAll("button[data-q]"))b.setAttribute("aria-pressed",String(!surprise&&normalized(b.dataset.q)===normalized(q)));
 $("surprise").setAttribute("aria-pressed",String(surprise));
}
let lastRandomRepo="";
function randomDiscover(){
 if(loading||!catalog||!catalog.apps.length)return;
 const candidates=catalog.apps.map((a,i)=>({a,i})).filter(({a})=>appURL(a)&&/^[a-z0-9-]+\/[a-z0-9_.-]+$/i.test(a.repo||""));
 if(!candidates.length){status("発見できるアプリがまだありません。");return}
 const pool=candidates.length>1?candidates.filter(({a})=>a.repo!==lastRandomRepo):candidates;
 const {a,i}=(pool.length?pool:candidates)[Math.floor(Math.random()*(pool.length||candidates.length))];
 lastRandomRepo=a.repo;++serial;query="";$("query").value="";activeChip("",true);
 $("heading").textContent="おまかせ発見";$("cards").replaceChildren();lastResults=[{i,score:0}];offset=0;
 $("count").textContent="1 件 / 全 "+catalog.apps.length.toLocaleString("ja-JP")+" 件";
 renderMore(catalog);status("気になるアプリを開いてみよう。");countGlow();castEffect();
 const card=$("cards").firstElementChild;if(card){card.classList.add("chosen");card.scrollIntoView({behavior:canAnimate()?"smooth":"auto",block:"nearest"});if(canAnimate())setTimeout(()=>centerBurst(card,15),220)}
}
function markCard(card){
 for(const c of $("cards").querySelectorAll(".chosen"))if(c!==card)c.classList.remove("chosen");
 card.classList.add("chosen");
}
function addCard(a,delay=0){
 const url=appURL(a);if(!url||!/^[a-z0-9-]+\/[a-z0-9_.-]+$/i.test(a.repo||""))return;
 const card=node("article","app"),icon=link(String(a.name||"?").slice(0,2).toUpperCase(),url,"monogram app-icon-link"),body=node("div");
 icon.setAttribute("aria-label",String(a.name||"アプリ")+"を開く");icon.tabIndex=-1;
 const iconURL=safePages(a.icon);if(iconURL&&new URL(iconURL).hostname===new URL(url).hostname){const img=node("img");img.src=iconURL;img.alt="";img.loading="lazy";img.referrerPolicy="no-referrer";img.onerror=()=>{icon.textContent=String(a.name||"?").slice(0,2).toUpperCase()};icon.replaceChildren(img)}
 const descInfo=fieldText(a,"description"),excerptInfo=fieldText(a,"excerpt");
 const title=node("h3",null,a.name),owner=node("div","owner",a.registered?new URL(url).hostname:a.repo),desc=node("p","desc",descInfo.value||"説明なし"),tags=node("div","tags");applyLanguage(desc,descInfo);
 tags.append(node("span","tag confirmed",a.registered?"掲載審査済み":a.known?"公開アプリ":"自動確認・安全性未審査"));for(const t of (a.topics||[]).slice(0,3))tags.append(node("span","tag",t));
 const mainLink=link(null,url,"result-main");mainLink.setAttribute("aria-label",String(a.name||"アプリ")+"を開く");mainLink.append(title,owner);if(a.description&&a.description!=="説明なし")mainLink.append(sourceLanguageLine(descInfo));mainLink.append(desc);
 const links=node("div","links");
 if(a.registered&&a.reviewed){const top=approvedURL(a.homepage),manual=approvedURL(a.manual);if(top&&top!==url)links.append(link("トップページ",top));if(manual&&manual!==url&&manual!==top)links.append(link("使い方・マニュアル",manual));}
 if(!a.registered)links.append(link("ソース・README","https://github.com/"+a.repo));
 body.append(mainLink);translationBlock(body,descInfo,a.description);body.append(tags);if(links.children.length)body.append(links);
 if(a.excerpt){const details=node("div","readme"),excerpt=node("p",null,excerptInfo.value);applyLanguage(excerpt,excerptInfo);const excerptLink=link(null,url,"result-excerpt");excerptLink.tabIndex=-1;excerptLink.append(sourceLanguageLine(excerptInfo),excerpt);details.append(node("div","muted",excerptInfo.translated?"README":"README（原文抜粋）"),excerptLink);translationBlock(details,excerptInfo,a.excerpt);body.append(details)}
 card.append(icon,body);if(canAnimate()){card.classList.add("arrival");card.style.setProperty("--arrival",Math.min(delay,6)*35+"ms")}$("cards").append(card);
}
function renderMore(c){
 const begin=offset,end=Math.min(offset+PER_PAGE,lastResults.length);for(;offset<end;offset++)addCard(c.apps[lastResults[offset].i],offset-begin);
 $("more").hidden=offset>=lastResults.length;$("more").textContent="さらに表示";
}
function status(message){$("status").textContent=message}
function catalogInfo(c){
 const time=new Date(c.updated);const date=Number.isNaN(time.getTime())?"":time.toLocaleString("ja-JP",{dateStyle:"short",timeStyle:"short"});
 $("catalog-info").textContent="収集済み "+c.apps.length.toLocaleString("ja-JP")+" 件"+(date?" · 更新 "+date:"")+(c.scanned?" · "+c.scanned.toLocaleString("ja-JP")+" リポジトリ確認":"");
 const lang=targetLanguage(),info=$("translation-info");
 if(lang==="original"){info.textContent="";return}
 if(!translationsLoaded){info.textContent=translationsFailed?"翻訳データの取得に失敗しました。原文を表示しています。":"翻訳データを確認中…";return}
 let total=0,available=0;
 for(const a of c.apps)if(a.description&&a.description!=="説明なし"){total++;if(!fieldText(a,"description",lang).untranslated)available++}
 info.textContent=(lang==="ja"?"日本語":"英語")+"の説明文："+available+" / "+total+" 件（残りは原文）";
}
async function search(q){
 query=q;activeChip(q);const id=++serial;const c=catalog;$("heading").textContent=Object.hasOwn(CATEGORIES,q)?q+"： "+CATEGORIES[q].label:q?"検索結果："+q:"Webアプリ";$("more").hidden=true;
 if(!c){status("検索データを読み込み中…");return}
 status("索引を検索中…");
 try{
  const results=await ranked(c,q);if(id!==serial)return;
  lastResults=results;offset=0;$("cards").replaceChildren();$("count").textContent=results.length.toLocaleString("ja-JP")+" 件 / 全 "+c.apps.length.toLocaleString("ja-JP")+" 件";
  renderMore(c);countGlow();status(results.length?(loading?"新しい収集データを確認中…":warning):"収集済みアプリには該当するものがありません。"+(warning?" "+warning:""));
 }catch(e){
  if(id!==serial)return;
  if(initial&&c!==initial){catalog=initial;warning="索引の更新中です。初期データを表示しています。";catalogInfo(initial);search(q)}
  else status("検索データを読み込めませんでした。時間をおいて再読み込みしてください。");
 }
}
async function init(){
 const translationLoad=getJSON(LOCAL_CATALOG_BASE+"translations.json",8000).catch(()=>getJSON(CATALOG_BASE+"translations.json",8000)).then(acceptTranslations).catch(()=>false);
 try{const seed=await getJSON("./seed-catalog.json");if(!validCatalog(seed))throw Error("seed");initial=seed;catalog=seed;catalogInfo(seed);search(query)}catch{status("検索データを取得中…")}
 try{let data;try{data=await getJSON(LOCAL_CATALOG_BASE+"catalog.json",8000);if(!validCatalog(data))throw Error("catalog");data.dataBase=LOCAL_CATALOG_BASE}catch{throw Error("Published catalog unavailable")}const merged=mergeSeeds(data,initial);if(!initial||merged.apps.length>=initial.apps.length){catalog=merged;catalogInfo(merged)}}catch{warning="初期データを表示中です。自動収集データの取得を次回再試行します。"}
 loading=false;$("surprise").disabled=!catalog||!catalog.apps.length;search(query);
 translationLoad.then(loaded=>{if(!catalog)return;if(!loaded){translationsFailed=true;$("translation-info").textContent=targetLanguage()==="original"?"":"翻訳データの取得に失敗しました。原文を表示しています。";return;}catalogInfo(catalog);if($("surprise").getAttribute("aria-pressed")==="true"&&lastResults.length){$("cards").replaceChildren();offset=0;renderMore(catalog)}else search(query)});
}
$("translation-language").value=translationLanguage;
$("translation-language").addEventListener("change",()=>{
 const value=$("translation-language").value;if(!TRANSLATION_CHOICES.has(value))return;
 translationLanguage=value;try{localStorage.setItem("appelio-translation-language",value)}catch{}if(catalog)catalogInfo(catalog);
 if(catalog&&$("surprise").getAttribute("aria-pressed")==="true"&&lastResults.length){$("cards").replaceChildren();offset=0;renderMore(catalog)}else search(query);
});
$("search").addEventListener("submit",e=>{e.preventDefault();castEffect();search($("query").value.trim())});
$("chips").addEventListener("click",e=>{const b=e.target.closest("button[data-q]");if(b){$("query").value=b.dataset.q;castEffect();search(b.dataset.q)}});
$("more").addEventListener("click",()=>{if(catalog)renderMore(catalog)});
$("surprise").addEventListener("click",randomDiscover);
$("motion-toggle").addEventListener("click",()=>{motionEnabled=!motionEnabled;try{localStorage.setItem("appelio-magic",motionEnabled?"on":"off")}catch{}updateMotion()});
motionMedia.addEventListener?.("change",updateMotion);
document.addEventListener("click",e=>{
 const target=e.target.closest?.("button:not(:disabled),a,input,.app");if(!target)return;
 const card=target.closest(".app");if(card)markCard(card);
 if(!canAnimate())return;
 if(e.detail===0)centerBurst(target,9);else burst(e.clientX,e.clientY,target.id==="surprise"?16:9);
});
updateMotion();init();


