"use strict";
const $=id=>document.getElementById(id);
const CATALOG_BASE="https://raw.githubusercontent.com/appelio/appelio.github.io/catalog/";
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
function safePages(value){try{const u=new URL(value);return u.protocol==="https:"&&/^[a-z0-9-]+\.github\.io$/.test(u.hostname)&&!u.username&&!u.password&&!u.port?u.href:null}catch{return null}}
function link(text,url,cls){const a=node("a",cls,text);a.href=url;a.target="_blank";a.rel="noopener noreferrer";return a}
async function getJSON(url,ms=10000){
 const c=new AbortController(),timeout=setTimeout(()=>c.abort(),ms);
 try{const r=await fetch(url,{signal:c.signal,cache:"default",referrerPolicy:"no-referrer"});if(!r.ok)throw Error("HTTP "+r.status);return await r.json()}finally{clearTimeout(timeout)}
}
function validCatalog(c){return c&&c.schema===1&&Array.isArray(c.apps)&&typeof c.updated==="string"&&(c.index&&typeof c.index==="object"||c.shards===64)}
let initial=null,catalog=null,shards=new Map(),query="",serial=0,lastResults=[],offset=0,loading=true,warning="";
const PER_PAGE=24;
async function postings(c,term){
 if(c.index)return Object.hasOwn(c.index,term)?c.index[term]:[];
 const part=shardNumber(term),key=c.updated+":"+part;
 if(!shards.has(key)){const file="terms-"+String(part).padStart(2,"0")+".json?v="+encodeURIComponent(c.updated);
  const p=getJSON(CATALOG_BASE+file).then(d=>{if(d.updated!==c.updated||!d.terms)throw Error("Index changing");return d.terms});
  shards.set(key,p);p.catch(()=>shards.delete(key));
 }
 const map=await shards.get(key);return Object.hasOwn(map,term)?map[term]:[];
}
async function ranked(c,q){
 const n=normalized(q);if(!n)return c.apps.map((_,i)=>({i,score:c.apps[i].known?1000:0})).sort((a,b)=>b.score-a.score||a.i-b.i);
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
  const name=normalized(a.name),repo=normalized(a.repo),desc=normalized(a.description),hay=[name,repo,desc,normalized((a.topics||[]).join(" "))].join(" ");
  let s=scores.get(i)||0;
  for(const v of variants){
   if(!v)continue;
   if(name===v||repo===v||repo.split("/")[0]===v)s=Math.max(s,150);
   else if(name.includes(v)||repo.includes(v))s=Math.max(s,75);
   else if(hay.includes(v))s=Math.max(s,35);
  }
  if(s)scores.set(i,s+(a.known?4:0));
 });
 return [...scores].map(([i,score])=>({i,score})).sort((a,b)=>b.score-a.score||a.i-b.i);
}
function addCard(a){
 const url=safePages(a.url);if(!url||!/^[a-z0-9-]+\/[a-z0-9_.-]+$/i.test(a.repo||""))return;
 const card=node("article","app"),icon=node("div","monogram",String(a.name||"?").slice(0,2).toUpperCase()),body=node("div");
 const iconURL=safePages(a.icon);if(iconURL&&new URL(iconURL).hostname===new URL(url).hostname){const img=node("img");img.src=iconURL;img.alt="";img.loading="lazy";img.referrerPolicy="no-referrer";img.onerror=()=>{icon.textContent=String(a.name||"?").slice(0,2).toUpperCase()};icon.replaceChildren(img)}
 const title=node("h3",null,a.name),owner=node("div","owner",a.repo),desc=node("p","desc",a.description||"説明なし"),tags=node("div","tags");
 tags.append(node("span","tag confirmed",a.known?"公開アプリ":"公開画面確認済み"));for(const t of (a.topics||[]).slice(0,3))tags.append(node("span","tag",t));
 const links=node("div","links");links.append(link("アプリを開く ↗",url,"launch"),link("ソース・README","https://github.com/"+a.repo));
 body.append(title,owner,desc,tags,links);
 if(a.excerpt){const details=node("div","readme");details.append(node("div","muted","README（原文抜粋）"),node("p",null,a.excerpt));body.append(details)}
 card.append(icon,body);$("cards").append(card);
}
function renderMore(c){
 const end=Math.min(offset+PER_PAGE,lastResults.length);for(;offset<end;offset++)addCard(c.apps[lastResults[offset].i]);
 $("more").hidden=offset>=lastResults.length;$("more").textContent="さらに表示";
}
function status(message){$("status").textContent=message}
function catalogInfo(c){
 const time=new Date(c.updated);const date=Number.isNaN(time.getTime())?"":time.toLocaleString("ja-JP",{dateStyle:"short",timeStyle:"short"});
 $("catalog-info").textContent="収集済み "+c.apps.length.toLocaleString("ja-JP")+" 件"+(date?" · 更新 "+date:"")+(c.scanned?" · "+c.scanned.toLocaleString("ja-JP")+" リポジトリ確認":"");
}
async function search(q){
 query=q;const id=++serial;const c=catalog;$("heading").textContent=q?"検索結果："+q:"Webアプリ";$("more").hidden=true;
 if(!c){status("検索データを読み込み中…");return}
 status("索引を検索中…");
 try{
  const results=await ranked(c,q);if(id!==serial)return;
  lastResults=results;offset=0;$("cards").replaceChildren();$("count").textContent=results.length.toLocaleString("ja-JP")+" 件 / 全 "+c.apps.length.toLocaleString("ja-JP")+" 件";
  renderMore(c);status(results.length?(loading?"新しい収集データを確認中…":warning):"収集済みアプリには該当するものがありません。"+(warning?" "+warning:""));
 }catch(e){
  if(id!==serial)return;
  if(initial&&c!==initial){catalog=initial;warning="索引の更新中です。初期データを表示しています。";catalogInfo(initial);search(q)}
  else status("検索データを読み込めませんでした。時間をおいて再読み込みしてください。");
 }
}
async function init(){
 try{const seed=await getJSON("./seed-catalog.json");if(!validCatalog(seed))throw Error("seed");initial=seed;catalog=seed;catalogInfo(seed);search(query)}catch{status("検索データを取得中…")}
 try{const data=await getJSON(CATALOG_BASE+"catalog.json",8000);if(!validCatalog(data))throw Error("catalog");if(!initial||data.apps.length>=initial.apps.length){catalog=data;catalogInfo(data)}}catch{warning="初期データを表示中です。自動収集データの取得を次回再試行します。"}
 loading=false;search(query);
}
$("search").addEventListener("submit",e=>{e.preventDefault();search($("query").value.trim())});
$("chips").addEventListener("click",e=>{const b=e.target.closest("button[data-q]");if(b){$("query").value=b.dataset.q;search(b.dataset.q)}});
$("more").addEventListener("click",()=>{if(catalog)renderMore(catalog)});
init();

