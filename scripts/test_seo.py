#!/usr/bin/env python3
"""Validate the published artifact without network access."""
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

BASE = "https://appelio.github.io"
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9", "h": "http://www.w3.org/1999/xhtml"}


class Page(HTMLParser):
    def __init__(self, file):
        super().__init__()
        self.canonical = []
        self.alts = {}
        self.links = []
        self.noindex = False
        self.feed(file.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical.append(a.get("href"))
        if tag == "link" and a.get("rel") == "alternate":
            self.alts[a["hreflang"]] = a["href"]
        if tag == "a" and a.get("href", "").startswith("/"):
            self.links.append(a["href"])
        if tag == "meta" and a.get("name") == "robots":
            self.noindex = "noindex" in a.get("content", "")


def main(site):
    def local(url):
        assert url.startswith(BASE + "/"), url
        path = urlsplit(url).path
        return site / path.lstrip("/") / "index.html" if path.endswith("/") else site / path.lstrip("/")
    pages = {BASE + "/" + f.relative_to(site).as_posix().removesuffix("index.html"): Page(f)
             for f in site.rglob("index.html")}
    root = ET.parse(site / "sitemap.xml").getroot()
    roots = [root] if root.tag.endswith("urlset") else [ET.parse(local(e.text)).getroot() for e in root.findall("s:sitemap/s:loc", NS)]
    urls = {}
    for r in roots:
        for entry in r.findall("s:url", NS):
            url = entry.find("s:loc", NS).text
            assert url not in urls, url
            urls[url] = {e.attrib["hreflang"]: e.attrib["href"] for e in entry.findall("h:link", NS)}
    for url, page in pages.items():
        assert page.canonical == [url], (url, page.canonical)
        assert (url in urls) != page.noindex, url
        assert page.alts == urls.get(url, {}), url
        for target in page.links:
            assert local(BASE + target).is_file(), (url, target)
        for alt in page.alts.values():
            assert alt in pages and pages[alt].alts == page.alts, (url, alt)
    assert set(urls).issubset(pages), "sitemap has nonexistent pages"
    assert BASE + "/sitemap.xml" in (site / "robots.txt").read_text()
    assert (site / "search.js").is_file() and (site / "seed-catalog.json").is_file()
    print(f"Validated {len(pages)} HTML pages, {len(urls)} sitemap URLs, all canonical, alternate and internal links")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
