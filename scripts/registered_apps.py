"""Editorial register. Pending/rejected submissions never become listings."""
import datetime
import json
import re
from urllib.parse import urlsplit

SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,79}")
REPO = re.compile(r"[a-z0-9-]+/[a-z0-9_.-]+", re.I | re.ASCII)
HOST = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{1,62}", re.I | re.ASCII)
CHECKS = ("url_reachable", "browser_function", "not_promotion", "reputation_check", "advertising", "other_abuse", "links_checked")

def external_url(value):
    if not isinstance(value, str) or any(ord(c) < 33 or c == "\\" for c in value):
        return False
    try:
        p = urlsplit(value)
        host = p.hostname or ""
        return (p.scheme == "https" and p.username is None and p.password is None and p.port is None
                and bool(HOST.fullmatch(host)) and host.rsplit(".", 1)[-1] not in {"local", "localhost", "test", "invalid", "internal", "onion"}
                and host != "appelio.github.io")
    except ValueError:
        return False

def registry_data(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != 2 or not isinstance(data.get("apps"), list) or not isinstance(data.get("blocked"), list):
        raise ValueError("Invalid review registry")
    return data

def load_blocked(path):
    repos, urls = set(), set()
    for item in registry_data(path)["blocked"]:
        r,u,reason = item.get("repo",""),item.get("url",""),item.get("reason","")
        if (not r and not u) or (r and not REPO.fullmatch(r)) or (u and not external_url(u)) or not isinstance(reason,str) or not reason.strip():
            raise ValueError("Invalid block record")
        if r: repos.add(r.lower())
        if u: urls.add(u.rstrip("/"))
    return repos,urls

# Editorial scope, not a judgment about a person, faith, or site safety.
# Match only focused app topics AND explicit practice-oriented features.
PRACTICE_TOPICS = {"prayer-times","prayer-app","adhan","azan","qibla","islamic-app","bible-app","devotional","rosary","worship-app","religious-practice","puja-app"}
PRACTICE_FEATURE = re.compile(r"\b(?:prayer times?|prayer (?:tracker|reminder|calendar|app)|adhan|azan|qibla|daily devotionals?|worship (?:planner|app|service)|rosary (?:prayer|app|tracker)|puja (?:reminder|app))\b|礼拝時刻|お祈りの時間|祈祷リマインダー|기도 시간", re.I)
EDUCATIONAL_CONTEXT = re.compile(r"\b(?:history|historical|museum|academic|research|comparative religion|architecture|art history|linguistic|language learning)\b|歴史|研究|博物館|建築|語学", re.I)

def religious_practice_app(app):
    topics = {t.lower().replace("_","-") for t in (app.get("topics") or []) if isinstance(t,str)}
    purpose = " ".join(str(app.get(f,"")) for f in ("name","description"))
    return bool(topics & PRACTICE_TOPICS and PRACTICE_FEATURE.search(purpose) and not EDUCATIONAL_CONTEXT.search(purpose))

def is_blocked(app, blocked):
    repos, urls = blocked
    return str(app.get("repo","")).lower() in repos or str(app.get("url","")).rstrip("/") in urls or religious_practice_app(app)

def load_registered(path):
    data = registry_data(path)
    blocked = load_blocked(path)
    out, urls, ids = {}, set(), set()
    for a in data["apps"]:
        slug, url = a.get("id", ""), a.get("url", "")
        status = a.get("status")
        if not isinstance(slug, str) or not SLUG.fullmatch(slug) or slug in ids or status not in {"pending","rejected","approved"}:
            raise ValueError("Invalid app id or review state")
        ids.add(slug)
        if status != "approved":
            continue
        if not external_url(url) or not external_url(a.get("homepage")) or (a.get("manual") and not external_url(a["manual"])):
            raise ValueError("Invalid approved app, homepage or manual URL")
        review = a.get("review", {})
        if not isinstance(review,dict) or any(review.get(k)!="pass" for k in CHECKS):
            raise ValueError("Approval requires every review check to pass")
        try: datetime.date.fromisoformat(review["date"])
        except (KeyError,ValueError,TypeError): raise ValueError("Approval requires a review date")
        if not isinstance(review.get("evidence"),str) or not review["evidence"].strip():
            raise ValueError("Approval requires review evidence")
        repo = "external/" + slug
        if url in urls: raise ValueError("Duplicate approved app")
        name, desc, topics = a.get("name"), a.get("description"), a.get("topics", [])
        if not isinstance(name, str) or not name.strip() or len(name) > 120 or not isinstance(desc, str) or not desc.strip() or len(desc) > 240:
            raise ValueError("Invalid approved app name or description")
        if not isinstance(topics, list) or len(topics) > 8 or any(not isinstance(t, str) or len(t) > 60 for t in topics):
            raise ValueError("Invalid approved app topics")
        record = dict(repo=repo, name=name, url=url, homepage=a["homepage"], manual=a.get("manual",""), description=desc, topics=topics,
                      icon="", excerpt="", known=True, registered=True, reviewed=True, review_date=review["date"])
        if not is_blocked(record,blocked): out[repo] = record
        urls.add(url)
    return out

