#!/usr/bin/env python3
"""Validate every translated page, local link, language route, image, and AgentReady manifest."""

import argparse
import hashlib
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

import build_site


ROOT = Path(__file__).resolve().parent


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []
        self.canonical = []
        self.alternates = {}
        self.markdown_alternates = []
        self.discovery_rels = {}
        self.title = False
        self.description = False
        self.viewport = False
        self.csp = None
        self.h1 = 0
        self.lang = None
        self.images = []
        self.unexpected_embeds = []
        self.webmcp_scripts = []
        self.json_ld_blocks = []
        self._in_json_ld = False
        self._json_ld_buf = []

    def handle_starttag(self, tag, pairs):
        attrs = dict(pairs)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "html":
            self.lang = attrs.get("lang")
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])
        if tag == "link":
            rel = attrs.get("rel")
            href = attrs.get("href", "")
            if rel == "canonical":
                self.canonical.append(href)
            elif rel == "alternate" and attrs.get("hreflang"):
                self.alternates[attrs.get("hreflang")] = href
            elif rel == "alternate" and attrs.get("type") == "text/markdown":
                self.markdown_alternates.append(href)
                self.links.append(href)
            elif rel in ("describedby", "api-catalog", "ai-catalog"):
                self.discovery_rels[rel] = href
                self.links.append(href)
            elif rel == "stylesheet":
                self.links.append(href)
        if tag == "script":
            if attrs.get("type") == "application/ld+json" and not attrs.get("src"):
                self._in_json_ld = True
                self._json_ld_buf = []
            elif attrs.get("src") and attrs.get("src").endswith("webmcp.js") and "defer" in attrs:
                self.webmcp_scripts.append(attrs["src"])
                self.links.append(attrs["src"])
            else:
                self.unexpected_embeds.append(tag)
        elif tag in ("form", "iframe", "video", "audio", "source"):
            self.unexpected_embeds.append(tag)
        if tag == "img":
            self.images.append(attrs)
            self.links.append(attrs.get("src", ""))
        if tag == "title":
            self.title = True
        if tag == "h1":
            self.h1 += 1
        if tag == "meta":
            if attrs.get("name") == "description":
                self.description = bool(attrs.get("content"))
            if attrs.get("name") == "viewport":
                self.viewport = bool(attrs.get("content"))
            if attrs.get("http-equiv", "").lower() == "content-security-policy":
                self.csp = attrs.get("content")

    def handle_data(self, data):
        if self._in_json_ld:
            self._json_ld_buf.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._in_json_ld:
            self.json_ld_blocks.append("".join(self._json_ld_buf))
            self._in_json_ld = False
            self._json_ld_buf = []


def local_target(name, value):
    parts = urlsplit(value)
    if parts.scheme == "mailto":
        if parts.path != build_site.EMAIL:
            raise ValueError(f"unexpected mail recipient: {value}")
        return None, None
    if parts.scheme or parts.netloc:
        if parts.scheme != "https" or parts.netloc != urlsplit(build_site.DOMAIN).netloc:
            raise ValueError(f"unexpected external destination: {value}")
        target = ROOT / unquote(parts.path).lstrip("/")
    elif value.startswith("/"):
        target = ROOT / unquote(parts.path).lstrip("/")
    else:
        target = ROOT / name.parent / unquote(parts.path) if parts.path else ROOT / name
    target = target.resolve()
    if not target.is_relative_to(ROOT):
        raise ValueError(f"path escapes the site: {value}")
    if target.is_dir():
        target = target / "index.html"
    return target, parts.fragment


def check_agentready(locales, errors):
    # robots.txt
    robots_path = ROOT / "robots.txt"
    if not robots_path.is_file():
        errors.append("robots.txt is missing")
    else:
        robots = robots_path.read_text(encoding="utf-8")
        for needle in (
            "Content-Signal: ai-train=no, search=yes, ai-input=yes",
            "User-agent: OAI-SearchBot",
            "User-agent: GPTBot",
            f"Sitemap: {build_site.DOMAIN}/sitemap.xml",
        ):
            if needle not in robots:
                errors.append(f"robots.txt missing `{needle}`")

    # sitemap.xml
    sitemap_path = ROOT / "sitemap.xml"
    if not sitemap_path.is_file():
        errors.append("sitemap.xml is missing")
    else:
        try:
            tree = ET.fromstring(sitemap_path.read_text(encoding="utf-8"))
            ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
            locs = {el.text.strip() for el in tree.findall("sm:url/sm:loc", ns) if el.text}
            for locale in locales:
                for page in build_site.PAGE_FILES:
                    expected = build_site.public_url(locale, page)
                    if expected not in locs:
                        errors.append(f"sitemap.xml missing {expected}")
            for loc in locs:
                target, _ = local_target(Path("sitemap.xml"), loc)
                if target and not target.is_file():
                    errors.append(f"sitemap.xml broken target {loc}")
        except ET.ParseError as exc:
            errors.append(f"sitemap.xml invalid XML: {exc}")

    # Markdown mirrors + llms.txt + llms-full.txt
    for md in ("llms.txt", "llms-full.txt", "index.md", "privacy.md", "terms.md", "support.md"):
        p = ROOT / md
        if not p.is_file() or len(p.read_text(encoding="utf-8").strip()) < 100:
            errors.append(f"missing or empty {md}")

    # /.well-known/api-catalog
    catalog_path = ROOT / ".well-known/api-catalog"
    try:
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        linkset = catalog.get("linkset")
        if not isinstance(linkset, list) or not linkset:
            errors.append("api-catalog missing non-empty linkset")
        else:
            for rel, items in linkset[0].items():
                if rel == "anchor":
                    continue
                for item in items:
                    target, _ = local_target(Path(".well-known/api-catalog"), item["href"])
                    if target and not target.is_file():
                        errors.append(f"api-catalog broken link {item['href']}")
    except Exception as exc:
        errors.append(f"api-catalog invalid: {exc}")

    # /.well-known/agent-skills/index.json + SHA-256
    skills_path = ROOT / ".well-known/agent-skills/index.json"
    try:
        skills_doc = json.loads(skills_path.read_text(encoding="utf-8"))
        for skill in skills_doc.get("skills", []):
            target, _ = local_target(Path(".well-known/agent-skills/index.json"), skill["url"])
            if not target or not target.is_file():
                errors.append(f"agent-skills missing skill file {skill['url']}")
                continue
            digest = "sha256:" + hashlib.sha256(target.read_bytes()).hexdigest()
            if skill.get("digest") != digest:
                errors.append(f"agent-skills digest mismatch: declared {skill.get('digest')}, actual {digest}")
    except Exception as exc:
        errors.append(f"agent-skills invalid: {exc}")

    # /.well-known/agent-card.json (A2A 1.0)
    card_path = ROOT / ".well-known/agent-card.json"
    try:
        card = json.loads(card_path.read_text(encoding="utf-8"))
        for key in ("name", "description", "version", "supportedInterfaces", "capabilities", "skills"):
            if not card.get(key):
                errors.append(f"agent-card.json missing `{key}`")
        for iface in card.get("supportedInterfaces", []):
            for k in ("url", "protocolBinding", "protocolVersion"):
                if not iface.get(k):
                    errors.append(f"agent-card.json supportedInterfaces missing `{k}`")
    except Exception as exc:
        errors.append(f"agent-card.json invalid: {exc}")

    # /.well-known/ai-catalog.json & /.well-known/ard.json (ARD 0.9)
    for rel_path in (".well-known/ai-catalog.json", ".well-known/ard.json"):
        try:
            doc = json.loads((ROOT / rel_path).read_text(encoding="utf-8"))
            entries = doc.get("entries")
            if not isinstance(entries, list) or not entries:
                errors.append(f"{rel_path} missing non-empty `entries`")
            else:
                for entry in entries:
                    for k in ("identifier", "type", "url"):
                        if not entry.get(k):
                            errors.append(f"{rel_path} entry missing `{k}`")
                    if "data" in entry:
                        errors.append(f"{rel_path} entry must not set both `url` and `data`")
                    target, _ = local_target(Path(rel_path), entry["url"])
                    if target and not target.is_file():
                        errors.append(f"{rel_path} broken entry URL {entry['url']}")
        except Exception as exc:
            errors.append(f"{rel_path} invalid: {exc}")

    # JS syntax + WebMCP registration test
    for js_file in ("webmcp.js", "cloudflare/agentready-edge-worker.js"):
        res = subprocess.run(["node", "--check", str(ROOT / js_file)], capture_output=True, text=True)
        if res.returncode != 0:
            errors.append(f"{js_file} syntax error: {res.stderr.strip()}")
    webmcp_test = (
        "const tools = [];"
        "Object.defineProperty(globalThis, 'navigator', { value: { modelContext: { registerTool: (t) => tools.push(t.name) } }, configurable: true });"
        "require('./webmcp.js');"
        "if (tools.length !== 3) process.exit(1);"
    )
    res = subprocess.run(["node", "-e", webmcp_test], cwd=ROOT, capture_output=True, text=True)
    if res.returncode != 0:
        errors.append(f"webmcp.js mock registration failed: {res.stderr.strip()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--locales", help="Comma-separated locale subset for development")
    parser.add_argument("--require-localized-assets", action="store_true", help="Reject fallback images; use for release verification")
    args = parser.parse_args()
    locales = args.locales.split(",") if args.locales else list(build_site.LANGUAGES)
    errors = []
    if (ROOT / "CNAME").read_text().strip() != urlsplit(build_site.DOMAIN).netloc:
        errors.append("CNAME must contain the exact domain")
    if not (ROOT / ".nojekyll").is_file():
        errors.append(".nojekyll is missing")
    try:
        build_site.dictionaries(locales)
    except (ValueError, KeyError) as error:
        errors.append(str(error))
    command = [sys.executable, str(ROOT / "build_site.py"), "--check"]
    if args.locales:
        command.extend(["--locales", args.locales])
    result = subprocess.run(command, text=True, capture_output=True)
    if result.returncode:
        errors.append(result.stderr.strip() or result.stdout.strip())
    pages = {}
    for locale in locales:
        for page in build_site.PAGE_FILES:
            name = build_site.route(locale, page)
            path = ROOT / name
            if not path.is_file():
                errors.append(f"missing {name}")
                continue
            parsed = PageParser()
            parsed.feed(path.read_text(encoding="utf-8"))
            pages[path.resolve()] = parsed
            if parsed.lang != locale:
                errors.append(f"{name}: expected html lang={locale}")
            if parsed.canonical != [build_site.public_url(locale, page)]:
                errors.append(f"{name}: incorrect canonical")
            expected_alternates = {key: build_site.public_url(key, page) for key in locales}
            expected_alternates["x-default"] = build_site.public_url("en", page)
            if parsed.alternates != expected_alternates:
                errors.append(f"{name}: incomplete or incorrect hreflang alternates")
            if not (parsed.title and parsed.description and parsed.viewport and parsed.h1 == 1):
                errors.append(f"{name}: missing title, description, viewport, or one h1")
            if parsed.csp != build_site.CSP_POLICY:
                errors.append(f"{name}: content security policy changed")
            if parsed.unexpected_embeds:
                errors.append(f"{name}: unexpected script, form, or embedded media")
            if len(parsed.webmcp_scripts) != 1:
                errors.append(f"{name}: missing deferred webmcp.js script")
            if len(parsed.json_ld_blocks) != 1:
                errors.append(f"{name}: missing JSON-LD block")
            else:
                try:
                    json.loads(parsed.json_ld_blocks[0])
                except json.JSONDecodeError as exc:
                    errors.append(f"{name}: invalid JSON-LD: {exc}")
            for rel in ("describedby", "api-catalog", "ai-catalog"):
                if rel not in parsed.discovery_rels:
                    errors.append(f"{name}: missing <link rel=\"{rel}\">")
            if not parsed.markdown_alternates:
                errors.append(f"{name}: missing text/markdown alternate link")
            for other in build_site.PAGE_FILES:
                expected = build_site.relative(name, build_site.route(locale, other))
                if expected not in parsed.links:
                    errors.append(f"{name}: navigation lacks {other}")
            for other in locales:
                expected = build_site.relative(name, build_site.route(other, page))
                if expected not in parsed.links:
                    errors.append(f"{name}: language picker lacks {other}")
            if f"mailto:{build_site.EMAIL}" not in parsed.links:
                errors.append(f"{name}: contact email missing")
            if page == "home":
                expected_image, fallback = build_site.image_for(locale)
                if args.require_localized_assets and fallback:
                    errors.append(f"{name}: localized hero image missing")
                if len(parsed.images) != 1:
                    errors.append(f"{name}: expected one product image")
                for image in parsed.images:
                    expected_src = build_site.relative(name, expected_image)
                    if image.get("src") != expected_src or not image.get("alt"):
                        errors.append(f"{name}: image source or alt text incorrect")
                    if image.get("width") != "1920" or image.get("height") != "1280":
                        errors.append(f"{name}: image needs exact 1920×1280 dimensions")
            elif parsed.images:
                errors.append(f"{name}: unexpected product image")
    for path, parsed in pages.items():
        name = path.relative_to(ROOT)
        for link in parsed.links + list(parsed.alternates.values()) + parsed.canonical:
            try:
                target, fragment = local_target(name, link)
            except ValueError as error:
                errors.append(f"{name}: {error}")
                continue
            if target is None:
                continue
            if not target.is_file():
                errors.append(f"{name}: broken link {link}")
            if fragment and target in pages and fragment not in pages[target].ids:
                errors.append(f"{name}: missing anchor {link}")
    check_agentready(locales, errors)
    if errors:
        for error in errors:
            print("FAIL", error)
        raise SystemExit(1)
    mode = "localized images" if args.require_localized_assets else "development image fallbacks permitted"
    print(f"PASS {len(pages)} pages, {len(locales)} languages, complete dictionaries/placeholders, links, hreflang, canonical URLs, CSP, AgentReady manifests, {mode}")


if __name__ == "__main__":
    main()
