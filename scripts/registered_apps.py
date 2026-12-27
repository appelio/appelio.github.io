"""Load manually approved external web apps. No network requests are made."""
import json
import re
from urllib.parse import urlsplit

SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,79}")
HOST = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{1,62}", re.I | re.ASCII)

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

def load_registered(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != 1 or not isinstance(data.get("apps"), list):
        raise ValueError("Invalid approved registry")
    out, urls = {}, set()
    for a in data["apps"]:
        slug, url = a.get("id", ""), a.get("url", "")
        if not isinstance(slug, str) or not SLUG.fullmatch(slug) or not external_url(url):
            raise ValueError("Invalid approved app id or public URL")
        repo = "external/" + slug
        if repo in out or url in urls:
            raise ValueError("Duplicate approved app")
        name, desc, topics = a.get("name"), a.get("description"), a.get("topics", [])
        if not isinstance(name, str) or not name.strip() or len(name) > 120 or not isinstance(desc, str) or not desc.strip() or len(desc) > 240:
            raise ValueError("Invalid approved app name or description")
        if not isinstance(topics, list) or len(topics) > 8 or any(not isinstance(t, str) or len(t) > 60 for t in topics):
            raise ValueError("Invalid approved app topics")
        out[repo] = dict(repo=repo, name=name, url=url, description=desc, topics=topics, icon="", excerpt="", known=True, registered=True)
        urls.add(url)
    return out
