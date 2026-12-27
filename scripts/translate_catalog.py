#!/usr/bin/env python3
"""Incremental offline translations of short public repository metadata."""
import argparse
import datetime as dt
import json
from collections import OrderedDict
import re
import time
from pathlib import Path

TARGETS = ("ja", "en")
FIELDS = ("description", "excerpt")
SCHEMA = 1
ENGINE_REVISION = "argos-ctranslate2-short-text-v1"
REPO = re.compile(r"[a-z0-9-]+/[a-z0-9_.-]+", re.I | re.ASCII)
# Explicit language aliases; Argos generally uses two-letter codes.
ALIASES = {"zh-cn": "zh", "zh-tw": "zt", "zh": "zh", "pt-br": "pt"}


def source_lang(text, hint=""):
    from langdetect import DetectorFactory, detect_langs, LangDetectException
    DetectorFactory.seed = 0
    if re.search(r"[\u3040-\u30ff]", text):
        return "ja"
    if re.search(r"[\uac00-\ud7af]", text):
        return "ko"
    if len(re.findall(r"[^\W\d_]", text, re.UNICODE)) < 12:
        return hint or "und"
    try:
        best = detect_langs(text)[0]
        if best.prob < .70:
            return hint or "und"
        return ALIASES.get(best.lang, best.lang)
    except LangDetectException:
        return hint or "und"


class Argos:
    def __init__(self):
        from argostranslate import package
        self.package = package
        package.update_package_index()
        self.available = {(p.from_code, p.to_code): p for p in package.get_available_packages()}
        self.installed = {(p.from_code, p.to_code) for p in package.get_installed_packages()}
        self.failed = set()
        self.models = OrderedDict()
        self.packages = {}

    def route(self, source, target):
        if source == target:
            return []
        options = [[(source, target)], [(source, "en"), ("en", target)]]
        if source == "zt":
            options += [[("zt", "zh"), ("zh", "en"), ("en", target)]]
        for edges in options:
            edges = [(a, b) for a, b in edges if a != b]
            if all(e in self.available or e in self.installed for e in edges):
                return edges
        return None

    def prepare(self, routes):
        for edge in sorted({e for route in routes if route for e in route}):
            if edge in self.installed:
                continue
            try:
                self.package.install_from_path(self.available[edge].download())
                self.installed.add(edge)
                print("Installed model", *edge, flush=True)
            except Exception as error:
                self.failed.add(edge)
                print("Model unavailable", edge, type(error).__name__, flush=True)

        self.packages = {(p.from_code, p.to_code): p for p in self.package.get_installed_packages()}

    def translate(self, text, route):
        # Argos packages ship CTranslate2 models and their matching tokenizer.
        # Translate short metadata directly, avoiding the incompatible Stanza
        # sentence splitter while retaining model-specific target prefixes.
        from ctranslate2 import Translator
        for edge in route:
            if edge in self.failed or edge not in self.packages:
                raise RuntimeError("Model download failed")
            pkg = self.packages[edge]
            if edge not in self.models:
                if len(self.models) >= 3:
                    self.models.popitem(last=False)
                self.models[edge] = Translator(str(pkg.package_path / "model"), device="cpu", inter_threads=1, intra_threads=2)
            self.models.move_to_end(edge)
            prefix = getattr(pkg, "target_prefix", "")
            options = {"beam_size": 4, "replace_unknowns": True, "max_input_length": 512, "max_decoding_length": 512}
            if prefix:
                options["target_prefix"] = [[prefix]]
            ids = pkg.tokenizer.encode(text)
            result = self.models[edge].translate_batch([ids], **options)[0].hypotheses[0]
            if prefix and result and result[0] == prefix:
                result = result[1:]
            text = pkg.tokenizer.decode(result).strip()
            if not text:
                raise ValueError("Empty model output")
        return text


def read_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def pending(record):
    return any(target not in record.get("done", []) for target in TARGETS)


def update(catalog, prior, engine, detect=source_lang, limit=24, seconds=600):
    if catalog.get("schema") != 1 or not isinstance(catalog.get("apps"), list):
        raise ValueError("Invalid catalog")
    if prior.get("schema") != SCHEMA or prior.get("engine") != ENGINE_REVISION:
        prior = {"schema": SCHEMA, "apps": {}}
    old = prior.get("apps", {})
    out = {}
    queue = []
    for app in catalog["apps"]:
        repo = app.get("repo")
        if not isinstance(repo, str) or not REPO.fullmatch(repo):
            continue
        key = repo.lower()
        previous = old.get(key, {})
        fields = {}
        for field in FIELDS:
            raw = app.get(field)
            if not isinstance(raw, str) or not raw.strip() or raw == "説明なし" or len(raw) > 1000:
                continue
            record = previous.get(field, {})
            if record.get("original") != raw:
                hint = fields.get("description", {}).get("source", "")
                src = detect(raw, hint if hint != "und" else "")
                record = {"original": raw, "source": src, "done": []}
            else:
                record = dict(record)
            if record["source"] in TARGETS and record["source"] not in record["done"]:
                record["done"] = sorted(set(record["done"] + [record["source"]]))
            fields[field] = record
        if fields:
            out[key] = fields
            if any(pending(r) for r in fields.values()):
                # Never let a failing model starve unprocessed apps.
                priority = min(r.get("attempted", "") for r in fields.values() if pending(r))
                queue.append((priority, key))
    queue.sort(key=lambda item: item[0])
    selected = queue[:limit]
    work = []
    for _, key in selected:
        for field in FIELDS:
            r = out[key].get(field)
            if not r:
                continue
            for target in TARGETS:
                if target not in r["done"]:
                    work.append((key, field, target, engine.route(r["source"], target)))
    start = time.monotonic()
    engine.prepare([route for _, _, _, route in work])
    stamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    done_count = 0
    for key, field, target, route in work:
        if time.monotonic() - start > seconds:
            break
        record = out[key][field]
        record["attempted"] = stamp
        if route is None:
            # Unsupported model direction: keep original, do not retry unchanged text
            # until the cache schema is deliberately bumped.
            record["done"] = sorted(set(record["done"] + [target]))
            continue
        try:
            result = engine.translate(record["original"], route).strip()
            if not result or len(result) > 2400:
                raise ValueError("Invalid translated text")
            if result != record["original"]:
                record[target] = result
                done_count += 1
            record["done"] = sorted(set(record["done"] + [target]))
        except Exception as error:
            print("Translation failed", key, field, target, type(error).__name__, str(error)[:160], flush=True)
    # Don't rewrite timestamps solely because the workflow runs.
    print(f"Apps: {len(out)}, translated fields this run: {done_count}, "
          f"remaining apps: {sum(any(pending(r) for r in fs.values()) for fs in out.values())}", flush=True)
    return {"schema": SCHEMA, "engine": ENGINE_REVISION, "apps": out}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--catalog", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--limit", type=int, default=24)
    args = p.parse_args()
    old = read_json(args.output, {})
    catalog = read_json(args.catalog, {})
    result = update(catalog, old, Argos(), limit=max(0, min(100, args.limit)))
    if not any(r.get(target) for fields in result["apps"].values() for r in fields.values() for target in TARGETS):
        raise RuntimeError("No translations produced; retaining previous cache")
    if result != old:
        tmp = args.output.with_suffix(".tmp")
        tmp.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        tmp.replace(args.output)


if __name__ == "__main__":
    main()
