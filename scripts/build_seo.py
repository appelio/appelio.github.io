#!/usr/bin/env python3
"""Build static, crawlable Appelio pages from the existing public catalog."""
import argparse
import html
import json
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit
from registered_apps import external_url, load_registered, load_blocked, is_blocked

BASE = "https://appelio.github.io"
ROOT = Path(__file__).resolve().parents[1]
REPO = re.compile(r"[a-z0-9-]+/[a-z0-9_.-]+", re.I | re.ASCII)
EN = {
    "bikelogger/bikelogger.github.io": "Motorcycle lean angle, speed, acceleration and GPS logging, navigation and ride log viewing.",
    "escalc/escalc.github.io": "Multilingual speaking calculator with arithmetic, editable history, unit conversion, binary and hexadecimal, motorcycle calculations, clothing sizes and animal names.",
    "tangency-labs/solidcraft": "Open-source parametric 3D CAD in the browser, with part design, assemblies, drawings and STEP and FreeCAD file import.",
}
UI = {
    "ja": dict(directory="Webアプリ一覧", intro="ブラウザで使えるWebアプリを探す。電卓、CAD、ゲームなど、公開アプリの紹介と提供元へのリンクを掲載しています。", search="Webアプリ検索", launch="アプリを開く", source="ソース・README", original="提供元の説明（原文）", excerpt="README（原文抜粋）", topics="関連トピック", note="掲載は現時点の動作・安全性を保証するものではありません。費用や利用条件は提供元でご確認ください。", none="説明なし"),
    "en": dict(directory="Web app directory", intro="Discover browser-based web apps, including calculators, CAD and games, with descriptions and links to their publishers.", search="Search web apps (Japanese)", launch="Open web app", source="Source and README", original="Publisher description (original language)", excerpt="README excerpt (original language)", topics="Topics", note="Listings do not guarantee current availability or safety. Check pricing and terms with the publisher.", none="No description provided"),
}
CSS = """html{color-scheme:light;background:#fff}body{margin:0;color:#202124;font:16px/1.6 system-ui,sans-serif;background:#fff;min-height:100vh}main,header,footer{max-width:880px;margin:auto;padding:16px 20px}header{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}a{color:#6043a0}a:focus-visible{outline:2px solid #7756b3;outline-offset:3px}h1{color:#302843;line-height:1.2;overflow-wrap:anywhere}h2{font-size:1.15rem}p,li{overflow-wrap:anywhere}ul{padding:0;list-style:none;display:grid;gap:10px}li,article{background:#fff;border:1px solid #e3e0e8;border-radius:14px;padding:16px}li p{margin:5px 0}small,footer{color:#62636c}.launch{display:inline-block;background:#f1ebfa;color:#6043a0;border:1px solid #e1d8ef;padding:10px 16px;border-radius:25px;font-weight:bold;text-decoration:none}.brand{display:flex;align-items:center;gap:8px;font-weight:bold;text-decoration:none;color:#202124}.brand img{border-radius:8px}.links{display:flex;gap:14px;flex-wrap:wrap;align-items:center}"""
SITEMAP = "http://www.sitemaps.org/schemas/sitemap/0.9"
XHTML = "http://www.w3.org/1999/xhtml"


def esc(value):
    return html.escape(str(value), quote=True)


def clean(value, limit=500):
    return " ".join(value.split())[:limit] if isinstance(value, str) else ""


def safe_url(value):
    if not isinstance(value, str) or any(ord(c) < 33 for c in value):
        return False
    try:
        p = urlsplit(value)
        return (p.scheme == "https" and p.username is None and p.password is None
                and p.port is None and (bool(re.fullmatch(r"[a-z0-9-]+\.github\.io", p.hostname or ""))
                                        or value == "https://app.solidcraft.io/"))
    except ValueError:
        return False


def app_path(repo, lang=None):
    owner, name = repo.lower().split("/")
    # Owner/repository paths avoid slug collisions. Dot-only names cannot escape output.
    return ("/en" if lang == "en" else "") + f"/apps/{owner}/{name}/"


def load_apps(catalog, seed):
    sources = [json.loads(p.read_text(encoding="utf-8")) for p in (catalog, seed)]
    for data in sources:
        if data.get("schema") != 1 or not isinstance(data.get("apps"), list):
            raise ValueError("Invalid catalog schema")
    seen = set()
    apps = []
    urls = set()
    registered = load_registered(ROOT / "registered-apps.json")
    blocked = load_blocked(ROOT / "registered-apps.json")
    for a in [a for a in sources[0]["apps"] if not a.get("registered")] + [a for a in sources[1]["apps"] if a.get("known") and not a.get("registered")] + list(registered.values()):
        repo = a.get("repo", "")
        if not isinstance(repo, str) or not REPO.fullmatch(repo) or repo.split("/")[-1] in (".", ".."):
            continue
        key = repo.lower()
        url = a.get("url", "")
        if is_blocked(a,blocked) or key == "appelio/appelio.github.io" or key in seen or not (external_url(url) if a.get("registered") and key in registered else safe_url(url)) or url in urls:
            continue
        seen.add(key)
        urls.add(url)
        topics = a.get("topics") if isinstance(a.get("topics"), list) else []
        apps.append(dict(repo=repo, name=clean(a.get("name"), 120) or repo, url=url,
                         description=clean(a.get("description"), 240), excerpt=clean(a.get("excerpt"), 180),
                         topics=[clean(t, 60) for t in topics[:8] if isinstance(t, str)],
                         translated=EN.get(key), registered=bool(a.get("registered")), homepage=a.get("homepage",""), manual=a.get("manual","")))
    if not apps:
        raise ValueError("No valid apps in catalog")
    return sorted(apps, key=lambda a: (a["name"].casefold(), a["repo"].lower()))


def alternates(paths):
    return "".join(f'<link rel="alternate" hreflang="{lang}" href="{BASE}{path}">\n'
                   for lang, path in paths.items())


def document(lang, path, title, description, body, alternatives=None, index=True):
    u = UI[lang]
    other = alternatives or {}
    nav = "".join(f'<a href="{esc(p)}" hreflang="{l}">{ "English" if l == "en" else "日本語" }</a> '
                  for l, p in other.items() if l in UI and l != lang)
    return f'''<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} | Appelio</title><meta name="description" content="{esc(description)}">
<link rel="canonical" href="{BASE}{path}">{alternates(other)}
{"" if index else '<meta name="robots" content="noindex,follow">'}
<meta property="og:type" content="website"><meta property="og:site_name" content="Appelio">
<meta property="og:title" content="{esc(title)} | Appelio"><meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{BASE}{path}"><meta property="og:image" content="{BASE}/appelio-icon-512.png">
<meta name="theme-color" content="#ffffff"><meta name="color-scheme" content="light">
<link rel="icon" href="/appelio-icon-192.png"><link rel="stylesheet" href="/seo.css"></head>
<body><header><a class="brand" href="/"><img src="/appelio-icon-192.png" width="30" height="30" alt="">Appelio</a>
<nav><a href="/">{u["search"]}</a> {nav}</nav></header><main>{body}</main>
<footer>{u["note"]} · <a href="https://github.com/appelio/appelio.github.io/issues">GitHub Issues</a></footer></body></html>'''


def put(out, path, content):
    target = out / path.strip("/") / "index.html" if path.endswith("/") else out / path.lstrip("/")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def original_lang(text):
    if re.search(r"[\u3040-\u30ff]", text):
        return "ja"
    if re.search(r"[\uac00-\ud7af]", text):
        return "ko"
    # Do not guess a language from Latin or Han script alone.
    return "und"


def localized_desc(a, lang):
    return a["translated"] if lang == "en" and a["translated"] else a["description"]


def indexable(a):
    text = a["description"] if a["description"] != "説明なし" else ""
    return len(set(re.findall(r"\w", text + a["excerpt"], re.UNICODE))) >= 12 and len(text + a["excerpt"]) >= 40


def detail(a, lang, path, alts):
    u = UI[lang]
    desc = localized_desc(a, lang)
    body = f'<p><a href="{"/en" if lang == "en" else ""}/apps/">{u["directory"]}</a></p><article><h1>{esc(a["name"])}</h1><small>{esc(urlsplit(a["url"]).hostname if a["registered"] else a["repo"])}</small>'
    if desc and desc != "説明なし":
        body += f'<h2>{u["original"] if not a["translated"] else ("About" if lang == "en" else "概要")}</h2><p lang="{lang if a["translated"] else original_lang(desc)}">{esc(desc)}</p>'
    if a["excerpt"] and a["excerpt"] != desc:
        body += f'<h2>{u["excerpt"]}</h2><p lang="{original_lang(a["excerpt"])}">{esc(a["excerpt"])}</p>'
    if a["topics"]:
        body += f'<p><small>{u["topics"]}: {esc(" · ".join(a["topics"]))}</small></p>'
    source_link = "" if a["registered"] else f'<a href="https://github.com/{esc(a["repo"])}">{u["source"]}</a>'
    if a["registered"]:
        for field, label in (("homepage", "トップページ" if lang=="ja" else "Homepage"), ("manual", "使い方・マニュアル" if lang=="ja" else "Manual")):
            value=a[field]
            if external_url(value) and value!=a["url"] and (field!="manual" or value!=a["homepage"]):
                source_link += f'<a href="{esc(value)}" rel="nofollow noopener">{label}</a>' 
    body += f'<div class="links"><a class="launch" href="{esc(a["url"])}" rel="nofollow noopener">{u["launch"]} ↗</a>{source_link}</div></article>' 
    title = a["name"] + (" – Webアプリ" if lang == "ja" else " – web app")
    return document(lang, path, title, desc or a["excerpt"] or a["name"], body, alts, indexable(a))


def build(out, catalog, seed):
    out.mkdir(parents=True, exist_ok=True)
    apps = load_apps(catalog, seed)
    entries = {"/": {}}
    submit_body = """<h1>Webアプリ掲載申請</h1><p>掲載は無料。GitHub Pages以外のWebアプリも申請できます。アプリ直リンク、トップページ、説明、任意のマニュアルURLを用意してください。同じURLでも構いません。</p>
<article><h2>掲載基準</h2><ul>
<li><strong>実在・動作</strong>：公開HTTPSでブラウザ内の機能が使えること。</li>
<li><strong>目的</strong>：単なる宣伝、リンク集、ダウンロード誘導ではないこと。</li>
<li><strong>掲載範囲</strong>：ゲーム、学習、技術、生活など、ブラウザで楽しめる・役立つアプリを中心に掲載。礼拝・宗教活動・布教を主目的とするアプリは掲載対象外です。文化・歴史・学術・一般用途は宗教に触れていても対象外とはしません。</li>
<li><strong>危険性</strong>：不正ソフト、フィッシング、強制ダウンロード、悪質な誘導や警告がないこと。</li>
<li><strong>広告</strong>：過剰な広告や操作を妨げる広告がないこと。</li>
<li><strong>その他</strong>：権利侵害や詐欺など悪質な問題がないこと。すべての登録URLを確認します。</li>
</ul><p>申請後、運営が独立して確認します。確認困難な場合は保留、基準を満たさない場合は不掲載。掲載後に問題が判明した場合は除外します。審査は安全性を保証するものではありません。</p>
<a class="launch" href="https://github.com/appelio/appelio.github.io/issues/new?template=app-registration.yml">掲載申請へ / Submit a web app</a><p><small>申請にはGitHubアカウントが必要です。閲覧・掲載は無料です。</small></p></article>"""
    put(out,"/submit/",document("ja","/submit/","Webアプリ掲載申請","Appelioの掲載基準と無料掲載申請。",submit_body))
    entries["/submit/"]={}
    directories = {"ja": "/apps/", "en": "/en/apps/", "x-default": "/apps/"}
    for lang in UI:
        u = UI[lang]
        path = directories[lang]
        cards = []
        for a in apps:
            # Untranslated apps have ONE canonical page, not duplicated translations.
            app_lang = lang if a["translated"] else ("ja" if original_lang(a["description"]) == "ja" else "en")
            app_url = app_path(a["repo"], "en" if app_lang == "en" and a["translated"] else None)
            desc = localized_desc(a, lang)
            cards.append(f'<li><a href="{app_url}"><strong>{esc(a["name"])}</strong></a><p lang="{lang if a["translated"] else original_lang(desc)}">{esc(desc or u["none"])}</p></li>')
        body = f'<h1>{u["directory"]}</h1><p>{u["intro"]}</p><p><small>{len(apps)} apps</small></p><ul>{"".join(cards)}</ul>'
        put(out, path, document(lang, path, u["directory"], u["intro"], body, directories))
        entries[path] = directories
    for a in apps:
        primary = app_path(a["repo"])
        if a["translated"]:
            variants = {"ja": primary, "en": app_path(a["repo"], "en"), "x-default": primary}
            for lang in UI:
                path = variants[lang]
                put(out, path, detail(a, lang, path, variants))
                if indexable(a):
                    entries[path] = variants
        else:
            lang = "ja" if original_lang(a["description"]) == "ja" else "en"
            put(out, primary, detail(a, lang, primary, {}))
            if indexable(a):
                entries[primary] = {}
    # Copy the existing interactive application without changing its search code.
    for name in ("index.html", "search.js", "seed-catalog.json", "manifest.webmanifest",
                 "appelio-icon-192.png", "appelio-icon-512.png", "appelio-maskable-512.png"):
        shutil.copyfile(ROOT / name, out / name)
    registry=ROOT / "registered-apps.json"
    approved=load_registered(registry)
    blocked=load_blocked(registry)
    def filter_snapshot(data):
        kept, remap=[],{}
        for i,a in enumerate(data["apps"]):
            if is_blocked(a,blocked): continue
            if a.get("registered"):
                current=approved.get(a.get("repo","").lower())
                if not current or a.get("url")!=current["url"] or a.get("description")!=current["description"]: continue
                a={**a,**current}
            remap[i]=len(kept);kept.append(a)
        def postings(index):
            return {term: mapped for term,ids in index.items() if (mapped := [remap[i] for i in ids if i in remap])}
        data={**data,"apps":kept}
        if isinstance(data.get("index"),dict):data["index"]=postings(data["index"])
        return data,postings
    def dump(data): return json.dumps(data,ensure_ascii=False,separators=(",",":"))
    seed_data,_=filter_snapshot(json.loads(seed.read_text(encoding="utf-8")))
    put(out,"/seed-catalog.json",dump(seed_data))
    # Serve a consistent snapshot from Pages itself, without depending on
    # raw.githubusercontent.com during a visitor's search.
    snapshot, remap_postings = filter_snapshot(json.loads(catalog.read_text(encoding="utf-8")))
    if snapshot.get("shards") == 64:
        files = [catalog.parent / f"terms-{i:02d}.json" for i in range(64)]
        # A production catalog must have all matching shards. Allow the local
        # SEO-only fixture to omit them when it is not named catalog.json.
        if all(f.is_file() for f in files):
            for f in files:
                shard = json.loads(f.read_text(encoding="utf-8"))
                if shard.get("updated") != snapshot.get("updated") or not isinstance(shard.get("terms"), dict):
                    raise ValueError(f"Mismatched search shard: {f.name}")
                shard["terms"]=remap_postings(shard["terms"])
                put(out, "/catalog-data/" + f.name, dump(shard))
            put(out, "/catalog-data/catalog.json", dump(snapshot))
        elif catalog.name == "catalog.json":
            raise ValueError("Production search catalog is missing index shards")
    elif isinstance(snapshot.get("index"), dict):
        put(out, "/catalog-data/catalog.json", dump(snapshot))
    cache = catalog.parent / "translations.json"
    if cache.is_file():
        translations=json.loads(cache.read_text(encoding="utf-8"))
        overrides=json.loads((ROOT/"translation-overrides.json").read_text(encoding="utf-8"))
        for a in snapshot["apps"]:
            key=a["repo"].lower()
            for field,record in overrides.get("apps",{}).get(key,{}).items():
                if record.get("original")==a.get(field):
                    translations["apps"].setdefault(key,{})[field]={**translations["apps"].get(key,{}).get(field,{}),**record}
        listing_keys={a["repo"].lower() for a in snapshot["apps"]}
        translations["apps"]={key:record for key,record in translations["apps"].items() if key in listing_keys}
        put(out, "/catalog-data/translations.json",dump(translations))
    # Preserve Google Search Console HTML verification files if added later.
    for verification in ROOT.glob("google*.html"):
        if re.fullmatch(r"google[a-f0-9]+\.html", verification.name):
            shutil.copyfile(verification, out / verification.name)
    put(out, "/seo.css", CSS)
    put(out, "/robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
    put(out, "/.nojekyll", "")
    ET.register_namespace("", SITEMAP)
    ET.register_namespace("xhtml", XHTML)
    # Sitemap indexes keep each child file below the 50,000 URL limit.
    items = sorted(entries.items())
    chunks = [items[i:i+45000] for i in range(0, len(items), 45000)]
    def xml(path, node):
        ET.ElementTree(node).write(out / path, encoding="utf-8", xml_declaration=True)
    for i, chunk in enumerate(chunks, 1):
        root = ET.Element(f"{{{SITEMAP}}}urlset")
        for path, variants in chunk:
            url = ET.SubElement(root, f"{{{SITEMAP}}}url")
            ET.SubElement(url, f"{{{SITEMAP}}}loc").text = BASE + path
            for lang, alternate in variants.items():
                ET.SubElement(url, f"{{{XHTML}}}link", rel="alternate", hreflang=lang, href=BASE+alternate)
        xml("sitemap.xml" if len(chunks) == 1 else f"sitemap-{i}.xml", root)
    if len(chunks) > 1:
        root = ET.Element(f"{{{SITEMAP}}}sitemapindex")
        for i in range(1, len(chunks)+1):
            ET.SubElement(ET.SubElement(root, f"{{{SITEMAP}}}sitemap"), f"{{{SITEMAP}}}loc").text = f"{BASE}/sitemap-{i}.xml"
        xml("sitemap.xml", root)
    print(f"Generated {len(apps)} app listings, {len(entries)} indexable URLs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists() and any(args.out.iterdir()):
        parser.error("--out must be a new or empty directory")
    build(args.out, args.catalog, ROOT / "seed-catalog.json")

