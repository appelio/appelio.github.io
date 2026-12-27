#!/usr/bin/env python3
"""Bounded, incremental GitHub Pages discovery; never executes site code."""
import argparse, base64, collections, datetime as dt, json, os, re, sys, time, unicodedata
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlencode, urlsplit, urljoin, quote
from urllib.request import Request, urlopen, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from registered_apps import load_registered, load_blocked, is_blocked

UTC = dt.timezone.utc
API = "https://api.github.com"
STOP = set("a an the and or for to of in on at by with from is are was were be been it this that as if not you your we our they their i can will may would should has have had using use used".split())
TOKEN = re.compile(r"[\u3040-\u30ff\u3400-\u9fff々]+|[a-z0-9\u00c0-\u024f\u0370-\u052f\u0600-\u06ff\u0900-\u097f\uac00-\ud7af]+")
CJK = re.compile(r"^[\u3040-\u30ff\u3400-\u9fff々]+$")
BASE_QUERIES = ["topic:pwa","topic:web-app","topic:webapp","topic:progressive-web-app","topic:browser-game",
                "topic:web-tool","topic:calculator","topic:unit-converter","topic:image-editor","topic:javascript-game"]
SEEDS = {
 "escalc/escalc.github.io": dict(name="EsCalc", url="https://escalc.github.io/", icon="https://escalc.github.io/icon-web-bottom-192.png",
   description="多言語音声電卓。四則演算、履歴の再編集、単位換算、BIN/HEX、バイク計算、衣服サイズ換算、動物の読み上げ。",
   topics=["calculator","pwa","unit-converter"], keywords="電卓 計算機 音声電卓 escalc calculator math speaking multilingual 単位換算 converter バイク motorcycle 靴サイズ ASCII トルク 圧力"),
 "bikelogger/bikelogger.github.io": dict(name="BikeLogger", url="https://bikelogger.github.io/", icon="https://bikelogger.github.io/icon-web-192-v2.png",
   description="バイクのバンク角、速度、加速度、GPSの計測・記録、ナビゲーションと走行ログの確認。",
   topics=["motorcycle","gps","pwa"], keywords="バイク バンク角 速度 加速度 GPS ナビ 走行ログ motorcycle bike logger bikelogger navigation 車 car"),
 "tangency-labs/solidcraft": dict(name="SolidCraft", url="https://app.solidcraft.io/", icon="",
   description="ブラウザで使えるオープンソースのパラメトリック3D CAD。部品設計、アセンブリ、図面、STEP・FreeCADファイルの読み込みに対応。",
   topics=["cad","3d-modeling","engineering"], keywords="solidcraft ソリッドクラフト ソリッド クラフト CAD 3D 3D CAD 三次元 CAD 3次元 機械設計 立体 3Dモデル モデリング パラメトリック CAD 設計 部品 アセンブリ 図面 STEP FreeCAD STL glTF 3Dプリンター browser web engineering parametric modeling mechanical design assembly drawing")
}
def now():
    return dt.datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00","Z")
def normalize(s):
    return unicodedata.normalize("NFKC", str(s)).lower()
def plain(s):
    s = re.sub(r"<!--[\s\S]*?-->|" + chr(96)*3 + r"[\s\S]*?" + chr(96)*3, " ", s or "")
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    return re.sub(r"https?://\S+|<[^>]+>", " ", s)
def terms(s):
    out=set()
    for t in TOKEN.findall(normalize(plain(s))):
        if CJK.fullmatch(t):
            if len(t)==1: out.add(t)
            else: out.update(t[i:i+2] for i in range(len(t)-1))
        elif len(t)>=2 and len(t)<=64 and t not in STOP and not t.isdigit():
            out.add(t)
    return sorted(out)
def snippet(readme):
    for line in plain(readme).splitlines():
        line=re.sub(r"[*_~"+chr(96)+"]", "", line).strip()
        if len(line)>=25 and not re.match(r"^(#|[-*|>!]|[0-9]+\.)",line) and not re.search(r"npm install|git clone|license badge",line,re.I):
            return line[:177]+("…" if len(line)>177 else "")
    return ""
def make_entry(repo, name, url, description, topics, readme, icon="", keywords="", known=False):
    title=(name or repo.split("/")[-1])[:120]
    desc=(description or snippet(readme) or "説明なし")[:240]
    words=terms(" ".join([repo,title,desc," ".join(topics),keywords,readme]))
    # Keep searchable words from the whole bounded README, not just the display excerpt.
    return dict(repo=repo,name=title,url=url,description=desc,topics=topics[:8],icon=icon,
                excerpt=snippet(readme),words=words,known=known,checked=now())
def build(entries):
    apps=[]; postings=collections.defaultdict(list)
    for i, r in enumerate(sorted(entries.values(), key=lambda x:(not x.get("known"),x["name"].lower(),x["repo"]))):
        apps.append({k:v for k,v in r.items() if k!="words"})
        for t in set(r.get("words",[])): postings[t].append(i)
    return dict(schema=1,updated=now(),apps=apps,index=dict(sorted(postings.items())))
def shard_number(word):
    value=2166136261
    for char in word:
        value=((value ^ ord(char))*16777619)&0xffffffff
    return value % 64
def read_json(file, default):
    try: return json.loads(file.read_text(encoding="utf-8"))
    except FileNotFoundError: return default
def write_json(file,val):
    file.parent.mkdir(parents=True,exist_ok=True)
    tmp=file.with_suffix(file.suffix+".tmp")
    tmp.write_text(json.dumps(val,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    tmp.replace(file)
def safe_pages(url, owner=None):
    try:
        p=urlsplit(url); host=p.hostname or ""
        return p.scheme=="https" and not p.username and not p.password and not p.port and bool(re.fullmatch(r"[a-z0-9-]+\.github\.io",host)) and (owner is None or host==owner.lower()+".github.io")
    except ValueError: return False
def page_url(r):
    owner=r["owner"]["login"].lower(); name=r["name"]
    if not re.fullmatch(r"[a-z0-9-]+",owner) or not re.fullmatch(r"[a-zA-Z0-9_.-]+",name):return None
    home=r.get("homepage") or ""
    if home and "://" not in home: home="https://"+home
    if safe_pages(home,owner) and not re.search(r"/(?:docs?|documentation|api-reference)(?:/|$)",urlsplit(home).path,re.I):return home
    if r.get("has_pages") or name.lower()==owner+".github.io":
        return "https://"+owner+".github.io/"+("" if name.lower()==owner+".github.io" else quote(name)+"/")
    return None
def non_app(r):
    name=normalize(r.get("name","")); desc=normalize(r.get("description") or "")
    topics=set(r.get("topics") or [])
    if re.search(r"(?:^|[-_.])(?:docs?|documentation|api-reference|awesome|boilerplate|starter|template|sdk|library|framework|tutorial|course|curriculum|cheatsheet)(?:$|[-_.])",name):return True
    if topics & {"documentation","boilerplate","template","sdk","framework","tutorial","awesome-list"} and not topics & {"pwa","web-app","webapp","progressive-web-app","browser-game"}:return True
    return bool(re.match(r"^(?:an? |the )?(?:(?:javascript|typescript|python|java|react|vue) )?(?:library|framework|sdk|documentation|api reference|collection of|curated list|starter template|boilerplate|tutorial|plugin|package)\b",desc))
def app_meta(r):
    return bool(re.search(r"\b(?:pwa|web[- ]?app(?:lication)?|progressive web app|browser[- ](?:app|game|tool)|online[- ](?:tool|calculator|editor|game)|calculator|converter|editor|game|timer|tracker|logger|simulator|dashboard|generator|viewer|planner|map|player|drawing|translator|quiz|clock|notepad|interactive)\b|電卓|ゲーム|アプリ|計算|変換",normalize(" ".join([r.get("name",""),r.get("description") or ""," ".join(r.get("topics") or [])]))))
class Page(HTMLParser):
    def __init__(self):
        super().__init__();self.js=False;self.controls=set();self.root=False;self.manifest="";self.icon="";self.title="";self.in_title=False;self.ad_slots=0;self.ad_network=False;self.refresh=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="title":self.in_title=True
        if tag=="script":self.js=True
        if tag in {"script","iframe"} and re.search(r"(?:googlesyndication\.com|doubleclick\.net|adservice\.google\.com|adnxs\.com)",a.get("src") or "",re.I):self.ad_network=True
        if (tag=="ins" and "adsbygoogle" in (a.get("class") or "").split()) or "data-ad-slot" in a:self.ad_slots+=1
        if tag=="meta" and (a.get("http-equiv") or "").lower()=="refresh" and re.search(r"\burl\s*=",a.get("content") or "",re.I):self.refresh=True
        if tag in {"button","input","textarea","select","canvas"}:self.controls.add(tag)
        if tag in {"div","main"} and a.get("id") in {"app","root","game","calculator","editor","canvas"}:self.root=True
        if tag=="link":
            rel=(a.get("rel") or "").lower().split()
            if "manifest" in rel:self.manifest=a.get("href") or ""
            if "icon" in rel or "apple-touch-icon" in rel:self.icon=a.get("href") or ""
    def handle_endtag(self,tag):
        if tag=="title":self.in_title=False
    def handle_data(self,data):
        if self.in_title:self.title=(self.title+data)[:120]
def classify(html,r):
    if not html or not re.search(r"<(?:!doctype\s+html|html\b|head\b|body\b|main\b)",html,re.I):return None
    if re.search(r"(?:docusaurus|mkdocs|sphinxdoc|sphinx_rtd_theme|gitbook|docsify|vuepress|jekyll-theme|just-the-docs|vitepress)",html[:60000],re.I):return None
    p=Page()
    try:p.feed(html)
    except Exception:return None
    meta=app_meta(r)
    if p.refresh or (p.ad_network and p.ad_slots>=4):return None
    if not p.js:return None
    if (p.manifest and (p.controls or p.root or meta)) or (meta and (p.controls or p.root)) or (p.root and p.controls & {"canvas","input","textarea","select"}):return p
    return None
class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not safe_pages(newurl, urlsplit(req.full_url).hostname.split(".")[0]):raise HTTPError(newurl,403,"external redirect",headers,fp)
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def get_public(url, limit=320000):
    if not safe_pages(url):return None,None
    try:
        with build_opener(SafeRedirect()).open(Request(url,headers={"User-Agent":"AppelioDiscovery/0.3 (public web app index)","Accept":"text/html,application/json"}),timeout=6) as response:
            if not safe_pages(response.url):return None,None
            return response.read(limit).decode("utf-8","replace"),response.url
    except (HTTPError,URLError,TimeoutError,OSError):return None,None
class RateLimit(Exception):pass
def api(path, token):
    headers={"Accept":"application/vnd.github+json","User-Agent":"AppelioDiscovery/0.3"}
    if token:headers["Authorization"]="Bearer "+token
    try:
        with urlopen(Request(API+path,headers=headers),timeout=20) as r:return json.load(r)
    except HTTPError as e:
        if e.code in (403,429):raise RateLimit("GitHub API limit; preserving previous index") from e
        if e.code==404:return None
        raise
def get_readme(repo,token):
    data=api("/repos/"+repo+"/readme",token)
    if not data or data.get("encoding")!="base64":return ""
    try:return base64.b64decode(data["content"]).decode("utf-8","replace")[:524288]
    except (ValueError,KeyError):return ""
def verify(r,token):
    repo=r["full_name"]; url=page_url(r)
    if not url or non_app(r):return None
    html,actual=get_public(url); p=classify(html,r)
    if not p:return None
    owner=r["owner"]["login"];icon=urljoin(actual,p.icon) if p.icon else ""
    if not safe_pages(icon,owner):icon=""
    if not icon and p.manifest:
        m=urljoin(actual,p.manifest)
        if safe_pages(m,owner):
            raw,final=get_public(m,64000)
            try:
                icons=json.loads(raw or "{}").get("icons",[])
                for item in icons:
                    candidate=urljoin(final or m,item.get("src",""))
                    if item.get("src") and safe_pages(candidate,owner):icon=candidate;break
            except (ValueError,TypeError,AttributeError):pass
    readme=get_readme(repo,token)
    name=p.title.strip() or r["name"].replace("-"," ").replace("_"," ")
    return make_entry(repo,name,actual,r.get("description") or "",r.get("topics") or [],readme,icon)
def fresh_jobs():
    today=dt.date.today()
    # Recent partitions first, followed by each historical year; split crowded periods.
    ranges=[(today-dt.timedelta(days=90),today)]
    ranges += [(dt.date(y,1,1),min(dt.date(y,12,31),today)) for y in range(today.year,2007,-1)]
    return [dict(q=q,start=a.isoformat(),end=b.isoformat(),page=1) for a,b in ranges for q in BASE_QUERIES]
def split_job(job):
    a=dt.date.fromisoformat(job["start"]);b=dt.date.fromisoformat(job["end"])
    if a>=b:return []
    mid=a+(b-a)//2
    return [dict(q=job["q"],start=a.isoformat(),end=mid.isoformat(),page=1),dict(q=job["q"],start=(mid+dt.timedelta(days=1)).isoformat(),end=b.isoformat(),page=1)]
def crawl(entries,state,token,max_pages=4,max_checks=25,max_seconds=300):
    jobs=state.get("jobs") or fresh_jobs(); pending=state.get("pending",[]); page_count=0; checked=0
    started=time.monotonic(); rejected=state.get("rejected",{}); skipped=0
    try:
        while checked<max_checks and time.monotonic()-started<max_seconds:
            if pending:
                r=pending.pop(0);repo=r["full_name"]
                old=entries.get(repo)
                if old and old.get("known"):continue
                # Refresh changed repositories; retry failed candidates after seven days.
                if old and old.get("source_updated")==r.get("updated_at") and (dt.datetime.now(UTC)-dt.datetime.fromisoformat(old["checked"].replace("Z","+00:00"))).days<30:continue
                if repo in rejected and dt.datetime.now(UTC).timestamp()-rejected[repo]<7*86400:continue
                checked+=1
                try:entry=verify(r,token)
                except RateLimit:pending.insert(0,r);raise
                except (OSError,ValueError,HTTPError,URLError) as e:print("Candidate unavailable",repo,type(e).__name__,flush=True);pending.append(r);continue
                if entry:
                    entry["source_updated"]=r.get("updated_at");entries[repo]=entry;rejected.pop(repo,None);print("Accepted",repo,flush=True)
                else:
                    rejected[repo]=dt.datetime.now(UTC).timestamp();skipped+=1
                time.sleep(.3)
                continue
            if page_count>=max_pages or not jobs:break
            job=jobs[0];query=job["q"]+" is:public archived:false fork:false created:"+job["start"]+".."+job["end"]
            data=api("/search/repositories?"+urlencode(dict(q=query,sort="updated",order="desc",per_page=100,page=job["page"])),token)
            jobs.pop(0);page_count+=1
            items=(data or {}).get("items",[]);total=(data or {}).get("total_count",0)
            state["scanned"]=state.get("scanned",0)+len(items)
            if total>1000 and job["page"]==1 and (parts:=split_job(job)):
                jobs[0:0]=parts
            elif len(items)==100 and job["page"]<10 and job["page"]*100<min(total,1000):
                jobs.insert(0,dict(job,page=job["page"]+1))
            for r in items:
                if r.get("full_name")!="appelio/appelio.github.io" and not r.get("archived") and not r.get("fork") and page_url(r) and not non_app(r):
                    pending.append({k:r.get(k) for k in ["full_name","name","owner","description","homepage","has_pages","topics","updated_at"]})
            time.sleep(2.1)
    except RateLimit as e:print(e,flush=True)
    except (OSError,ValueError,HTTPError,URLError) as e:print("Crawl interrupted:",type(e).__name__,flush=True)
    state.update(jobs=jobs,pending=pending,rejected={k:v for k,v in rejected.items() if dt.datetime.now(UTC).timestamp()-v<7*86400},checked=state.get("checked",0)+checked,last_run=now())
    print("Catalog:",len(entries),"checks:",checked,"pages:",page_count,"rejected:",skipped,flush=True)
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--data",type=Path,required=True);parser.add_argument("--seed-readmes",type=Path);parser.add_argument("--seed-only",action="store_true");args=parser.parse_args()
    directory=args.data;entries=read_json(directory/"entries.json",{});state=read_json(directory/"crawl-state.json",{})
    seeds=read_json(args.seed_readmes,{}) if args.seed_readmes else {}
    token=os.environ.get("GITHUB_TOKEN","")
    for repo,meta in SEEDS.items():
        if repo not in entries or repo in seeds:
            readme=seeds.get(repo,"")
            if not readme and not args.seed_only:
                try:readme=get_readme(repo,token)
                except (RateLimit,OSError,HTTPError,URLError):pass
            entries[repo]=make_entry(repo,meta["name"],meta["url"],meta["description"],meta["topics"],readme,meta["icon"],meta["keywords"],True)
    if not args.seed_only:crawl(entries,state,token)
    # Approved listings are editorial, not fetched or executed by the crawler.
    registry=Path(__file__).resolve().parents[1] / "registered-apps.json"
    blocked=load_blocked(registry)
    for key in list(entries):
        if (key.startswith("external/") and entries[key].get("registered")) or is_blocked(entries[key],blocked):
            del entries[key]
    for key, a in load_registered(registry).items():
        if any(row.get("url") == a["url"] for row in entries.values()):
            continue
        entries[key] = {**a, "words":terms(" ".join([a["name"],a["description"]," ".join(a["topics"])])), "checked":now()}
    out=build(entries);out["scanned"]=state.get("scanned",0);out["checked"]=state.get("checked",0);out["last_run"]=state.get("last_run")
    if not args.seed_only:
        postings=out.pop("index"); shards=[{} for _ in range(64)]
        for word,ids in postings.items():shards[shard_number(word)][word]=ids
        out["shards"]=64
        for i,part in enumerate(shards):write_json(directory/f"terms-{i:02d}.json",dict(updated=out["updated"],terms=part))
    write_json(directory/"entries.json",entries);write_json(directory/"crawl-state.json",state);write_json(directory/"catalog.json",out)
if __name__=="__main__":main()

