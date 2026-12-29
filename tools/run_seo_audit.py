#!/usr/bin/env python3
"""Deterministic structural SEO audit for csoh.org.

SEO is search engine optimization. This audit covers the part a script can
decide: whether each page carries the structure a search engine reads (title,
description, canonical URL, headings, social-card tags, JSON-LD, image
attributes, sitemap entry). It calls no API and no model.

Reads every page of the site (site_pages() in tools/site_pages.py) plus
robots.txt, sitemap.xml, manifest.json and feed.xml, writes a Markdown report
at seo-audits/YYYY-MM-DD.md (YYYY-MM-DD-auto-N.md when that day already has
one), and appends a row to the Internal SEO audit table in
seo-audits/SCORECARD.md. It also reads the latest PageSpeed rows of that
scorecard, which tools/check_pagespeed.py writes.

What it checks and how it scores are described in RUN_SEO_AUDIT_README.md.
Every run first plants one defect per check in a small synthetic site and
refuses to give a verdict if any check stays silent.

Who runs it: run-seo-audit.yml, every Monday, by hand, and on a push to main
that changes this script or that workflow. The workflow opens a pull request
with the report and the row, and opens an issue on exit code 1. The
`self-tests` job in lint.yml runs `--self-test`.

Exit code:
  0 - no regression, or no earlier row from this scoring method to compare with
  1 - the overall score dropped by 2 or more points, or the number of critical
      issues rose, against the previous row from this scoring method
  2 - the self-test failed, or the arguments were invalid

Usage:
    python3 tools/run_seo_audit.py             # write audit + scorecard row
    python3 tools/run_seo_audit.py --dry-run   # print summary, write nothing
    python3 tools/run_seo_audit.py --quiet     # just emit the markdown row
    python3 tools/run_seo_audit.py --self-test # planted cases only

--quiet changes what is printed, not what is written: add --dry-run to leave
seo-audits/ untouched.
"""

from __future__ import annotations

import argparse
import datetime as dt
import gzip
import json
import math
import posixpath
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_pages import site_pages  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
AUDITS_DIR = REPO_ROOT / "seo-audits"
SCORECARD = AUDITS_DIR / "SCORECARD.md"
SITE = "https://csoh.org"

# Pages that must stay out of search results. A noindex anywhere else is
# reported, because it silently removes the page from search.
NOINDEX_OK = {"403.html", "404.html", "chat-resources.html", "search.html"}

# Google's site-verification stub. It is not a page.
NOT_AUDITED = {"google66d489593949bd4c.html"}

# Indexable pages that no other page links to, and that the sitemap leaves
# out, on purpose.
UNLINKED_OK = {"countdown.html"}

# Images whose size CSS reserves with aspect-ratio, so they carry no
# width/height attributes by design (docs/agent-lessons.md, section 3).
SIZED_BY_CSS = {"resource-preview"}

TITLE_RANGE = (30, 65)
DESC_RANGE = (100, 165)
# Googlebot reads only the first 2 MB of a page. Warn at half of that, while
# there is still time to act.
MAX_HTML_BYTES = 1_000_000
# The first few images can be above the fold, where lazy loading delays LCP.
EAGER_IMAGES_OK = 3
GENERIC_ALTS = {"preview", "image", "img", "photo", "picture", "screenshot", "thumbnail"}
# check-pagespeed.yml runs weekly. Data older than this means a missed run.
PSI_MAX_AGE_DAYS = 8

# The most points a check can take from its category, reached when every page
# has the problem. See deduction().
MAX_DEDUCTION = {"critical": 60, "warning": 20, "opportunity": 0}

# The report link text names the scoring method. Rows are only compared with
# rows that carry the same label, so a change of method is never reported as a
# regression. Change it whenever the checks or the scoring change.
METHOD_LABEL = "report v3"

REGRESSION_THRESHOLD = 2


class Page(HTMLParser):
    """The parts of one page that the audit reads."""

    def __init__(self, source: str) -> None:
        super().__init__(convert_charrefs=True)
        self.title: str | None = None
        self.meta: dict[str, str] = {}
        self.canonical: str | None = None
        self.lang = ""
        self.headings: list[int] = []
        self.images: list[dict[str, str]] = []
        self.links: list[str] = []
        self.json_ld: list[str] = []
        self.blocking: list[str] = []
        self._in_head = True
        self._capture = ""
        self.feed(source)
        self.close()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k: v or "" for k, v in attrs}
        if tag == "html":
            self.lang = a.get("lang", "")
        elif tag == "body":
            self._in_head = False
        elif tag == "title" and self._in_head and self.title is None:
            self.title = ""
            self._capture = "title"
        elif tag == "meta":
            name = (a.get("name") or a.get("property") or "").lower()
            if name:
                self.meta.setdefault(name, a.get("content", "").strip())
        elif tag == "link" and a.get("rel", "").lower() == "canonical":
            self.canonical = a.get("href", "")
        elif re.fullmatch(r"h[1-6]", tag):
            self.headings.append(int(tag[1]))
        elif tag == "img":
            self.images.append(a)
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"])
        elif tag == "script":
            if a.get("type", "").lower() == "application/ld+json":
                self.json_ld.append("")
                self._capture = "json-ld"
            elif (self._in_head and a.get("src") and "defer" not in a
                  and "async" not in a and a.get("type") != "module"):
                self.blocking.append(a["src"])

    def handle_endtag(self, tag: str) -> None:
        if tag in ("title", "script"):
            self._capture = ""

    def handle_data(self, data: str) -> None:
        if self._capture == "title":
            self.title = (self.title or "") + data
        elif self._capture == "json-ld":
            self.json_ld[-1] += data


def page_url(rel: str) -> str:
    return f"{SITE}/" if rel == "index.html" else f"{SITE}/{rel}"


def issue(severity: str, category: str, check: str, message: str) -> dict:
    return {"severity": severity, "category": category, "check": check, "message": message}


def audit_page(rel: str, source: str, page: Page) -> list[dict]:
    """Issues that can be seen by reading one page on its own."""
    issues: list[dict] = []

    def add(severity: str, category: str, check: str, detail: str) -> None:
        issues.append(issue(severity, category, check, f"{rel}: {detail}"))

    title = " ".join((page.title or "").split())
    if not title:
        add("critical", "on-page", "title-missing", "missing or empty <title>")
    elif not TITLE_RANGE[0] <= len(title) <= TITLE_RANGE[1]:
        add("warning", "on-page", "title-length",
            f'title is {len(title)} characters (want {TITLE_RANGE[0]} to {TITLE_RANGE[1]}): "{title}"')

    desc = page.meta.get("description", "")
    if not desc:
        add("critical", "on-page", "description-missing", "missing or empty meta description")
    elif not DESC_RANGE[0] <= len(desc) <= DESC_RANGE[1]:
        add("warning", "on-page", "description-length",
            f"meta description is {len(desc)} characters (want {DESC_RANGE[0]} to {DESC_RANGE[1]})")

    if not page.canonical:
        add("critical", "technical", "canonical-missing", "missing canonical")
    elif page.canonical != page_url(rel):
        add("critical", "technical", "canonical-mismatch",
            f"canonical is {page.canonical}, expected {page_url(rel)}")
    if "robots" not in page.meta:
        add("warning", "technical", "robots-meta-missing", "missing robots meta")

    og_image = page.meta.get("og:image", "")
    if not og_image:
        add("critical", "on-page", "og-image-missing", "missing og:image")
    elif og_image.endswith("/banner.png"):
        add("warning", "on-page", "og-image-generic", "og:image is the generic banner.png")
    for name in ("og:title", "og:description", "og:url",
                 "twitter:card", "twitter:title", "twitter:description", "twitter:image"):
        if not page.meta.get(name):
            add("warning", "on-page", f"{name}-missing", f"missing {name}")

    h1s = page.headings.count(1)
    if h1s != 1:
        add("critical", "content", "h1-count", f"{h1s} <h1> tags (want exactly 1)")
    skip = next(((a, b) for a, b in zip(page.headings, page.headings[1:]) if b > a + 1), None)
    if skip:
        add("warning", "content", "heading-skip", f"heading level jumps from H{skip[0]} to H{skip[1]}")

    if not page.json_ld:
        add("opportunity", "content", "json-ld-missing", "no JSON-LD")
    for block in page.json_ld:
        try:
            json.loads(block)
        except ValueError as e:
            add("critical", "content", "json-ld-invalid", f"JSON-LD does not parse: {e}")

    images = page.images
    unsized = [i for i in images if not (i.get("width") and i.get("height"))
               and not SIZED_BY_CSS & set(i.get("class", "").split())]
    if unsized:
        add("warning", "performance", "image-dimensions",
            f"{len(unsized)}/{len(images)} images have no width/height "
            f"(first: {unsized[0].get('src', '?')})")
    eager = [i for i in images[EAGER_IMAGES_OK:] if i.get("loading", "").lower() != "lazy"]
    if eager:
        add("warning", "performance", "image-not-lazy",
            f"{len(eager)} images after the first {EAGER_IMAGES_OK} are not lazy-loaded")
    if page.blocking:
        add("warning", "performance", "blocking-script",
            f"render-blocking script in <head>: {', '.join(page.blocking)}")
    raw = source.encode("utf-8")
    if len(raw) > MAX_HTML_BYTES:
        add("warning", "performance", "page-weight",
            f"HTML is {len(raw) // 1000:,} KB ({len(gzip.compress(raw)) // 1000:,} KB gzipped), "
            f"over {MAX_HTML_BYTES // 1000} KB")

    if not page.lang:
        add("warning", "a11y", "lang-missing", "<html> has no lang attribute")
    if "width=device-width" not in page.meta.get("viewport", ""):
        add("critical", "a11y", "viewport-missing", "no responsive viewport meta")
    generic = [i for i in images if i.get("alt", "").strip().lower() in GENERIC_ALTS]
    if generic:
        add("warning", "a11y", "alt-generic",
            f'{len(generic)} images have a generic alt (first: "{generic[0]["alt"]}")')
    no_alt = [i for i in images if not i.get("alt", "").strip()]
    if images and len(no_alt) / len(images) > 0.05:
        add("opportunity", "a11y", "alt-empty",
            f"{len(no_alt)}/{len(images)} images have a missing or empty alt")
    return issues


def link_target(rel: str, href: str) -> str | None:
    """The repo path an href on page `rel` points at, or None if off-site."""
    parts = urlsplit(href)
    if parts.netloc not in ("", "csoh.org") or parts.scheme not in ("", "http", "https"):
        return None
    if not parts.path:
        return "index.html" if parts.netloc else rel
    path = posixpath.normpath(posixpath.join("/", posixpath.dirname(rel), unquote(parts.path)))
    path = path.lstrip("/")
    return posixpath.join(path, "index.html") if not path or parts.path.endswith("/") else path


def audit_site(root: Path, pages: dict[str, Page]) -> list[dict]:
    """Issues that need the whole site: duplicates, links, and the crawl files."""
    issues: list[dict] = []
    noindexed = {r for r, p in pages.items() if "noindex" in p.meta.get("robots", "").lower()}
    indexable = {r: p for r, p in pages.items() if r not in noindexed}

    for rel in sorted(noindexed - NOINDEX_OK):
        issues.append(issue("critical", "technical", "unexpected-noindex",
                            f"{rel}: noindex, but not listed in NOINDEX_OK"))

    for label, values in (
        ("title", {r: " ".join((p.title or "").split()) for r, p in indexable.items()}),
        ("description", {r: p.meta.get("description", "") for r, p in indexable.items()}),
    ):
        groups = defaultdict(list)
        for rel, value in values.items():
            if value:
                groups[value].append(rel)
        for value, rels in groups.items():
            for rel in rels if len(rels) > 1 else []:
                others = ", ".join(r for r in rels if r != rel)
                issues.append(issue("warning", "on-page", f"{label}-duplicate",
                                    f"{rel}: same {label} as {others}"))

    linked = {link_target(r, h) for r, p in pages.items() for h in p.links
              if link_target(r, h) != r}
    for rel in sorted(set(indexable) - linked - UNLINKED_OK - {"index.html"}):
        issues.append(issue("warning", "technical", "orphan-page",
                            f"{rel}: no other page links to it"))

    def read(name: str) -> str:
        try:
            return (root / name).read_text(encoding="utf-8")
        except OSError as e:
            issues.append(issue("critical", "technical", f"{name}-unreadable",
                                f"{name}: {e.strerror}"))
            return ""

    robots = read("robots.txt")
    if robots:
        if not re.search(rf"^Sitemap:\s*{SITE}/sitemap\.xml\s*$", robots, re.I | re.M):
            issues.append(issue("critical", "technical", "robots-sitemap",
                                "robots.txt: does not name the sitemap"))
        if re.search(r"^Disallow:\s*/\s*$", robots, re.I | re.M):
            issues.append(issue("critical", "technical", "robots-disallow-all",
                                "robots.txt: blocks a crawler from the whole site"))

    for name, parse in (("manifest.json", json.loads), ("feed.xml", ET.fromstring)):
        text = read(name)
        if text:
            try:
                parse(text)
            except (ValueError, ET.ParseError) as e:
                issues.append(issue("critical", "technical", f"{name}-invalid", f"{name}: {e}"))

    sitemap = read("sitemap.xml")
    if sitemap:
        try:
            ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
            listed = {(e.text or "").strip()
                      for e in ET.fromstring(sitemap).iterfind(f"{ns}url/{ns}loc")}
        except ET.ParseError as e:
            issues.append(issue("critical", "technical", "sitemap-invalid", f"sitemap.xml: {e}"))
        else:
            wanted = {page_url(r): r for r in indexable}
            for url in sorted(listed - set(wanted)):
                issues.append(issue("critical", "technical", "sitemap-bad-url",
                                    f"sitemap.xml: {url} is not an indexable page"))
            for url in sorted(set(wanted) - listed):
                if wanted[url] not in UNLINKED_OK:
                    issues.append(issue("warning", "technical", "sitemap-missing-page",
                                        f"{wanted[url]}: not in sitemap.xml"))
    return issues


def run_audit(root: Path, files: list[Path]) -> tuple[int, list[dict]]:
    """Return (number of pages scored, every issue)."""
    sources = {}
    for f in files:
        rel = f.relative_to(root).as_posix()
        if rel not in NOT_AUDITED:
            sources[rel] = f.read_text(encoding="utf-8", errors="replace")
    pages = {rel: Page(src) for rel, src in sources.items()}
    issues = audit_site(root, pages)
    scored = 0
    for rel, page in pages.items():
        # A NOINDEX_OK page that carries noindex never appears in search, so
        # it gets no page checks and is not counted. A page that is noindexed
        # by mistake is still audited.
        if rel in NOINDEX_OK and "noindex" in page.meta.get("robots", "").lower():
            continue
        scored += 1
        issues.extend(audit_page(rel, sources[rel], page))
    return scored, issues


def deduction(severity: str, affected: int, total: int) -> float:
    """Points one check takes from its category.

    It grows with the square root of the share of pages affected: a problem on
    a handful of pages still shows, and one on every page costs the maximum
    instead of driving the category to zero.
    """
    return MAX_DEDUCTION[severity] * math.sqrt(min(1.0, affected / total))


def score_category(issues: list[dict], category: str, total: int) -> int:
    counts: dict[tuple[str, str], int] = defaultdict(int)
    for i in issues:
        if i["category"] == category:
            counts[(i["severity"], i["check"])] += 1
    lost = sum(deduction(sev, n, total) for (sev, _), n in counts.items())
    # Round down, so that 100 always means nothing was found.
    return max(0, math.floor(100 - lost))


GOOD_PAGE = """<!DOCTYPE html><html lang="en"><head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="index, follow">
<title>{title}</title><meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="t"><meta property="og:description" content="d">
<meta property="og:url" content="{url}"><meta property="og:image" content="https://csoh.org/img/og/a.jpg">
<meta name="twitter:card" content="c"><meta name="twitter:title" content="t">
<meta name="twitter:description" content="d"><meta name="twitter:image" content="i">
<script defer src="/x.js"></script>
<script type="application/ld+json">{{"@type": "WebPage"}}</script>
</head><body><!-- <h1>commented out</h1> <h4>also commented out</h4> -->
<h1>One</h1><h2>Two</h2><h3>Three</h3><h2>Four</h2>
<img src="a.png" alt="A diagram" width="1" height="1">
<img src="p.png" alt="Vendor home page" class="resource-preview" loading="lazy">
<a href="/">Home</a><a href="{other}">Other</a></body></html>"""


def self_test() -> list[str]:
    """Plant one defect per check. Return a description of each failure."""
    names = ("index.html", "a.html", "sub/b.html")

    def build(root: Path) -> None:
        (root / "sub").mkdir()
        for n, name in enumerate(names):
            (root / name).write_text(GOOD_PAGE.format(
                title=f"A page title long enough to pass, number {n}",
                desc=f"Description number {n}. " + "x" * 100,
                url=page_url(name), other=f"/{names[(n + 1) % len(names)]}"), encoding="utf-8")
        locs = "".join(f"<url><loc>{page_url(n)}</loc></url>" for n in names)
        (root / "sitemap.xml").write_text(
            f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{locs}</urlset>')
        (root / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
        (root / "manifest.json").write_text("{}")
        (root / "feed.xml").write_text("<rss/>")

    def checks_fired(file: str = "", old: str = "", new: str = "") -> set[str]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build(root)
            if file:
                text = (root / file).read_text(encoding="utf-8")
                if old not in text:
                    raise SystemExit(f"self-test: {old!r} is not in {file}, so the plant did nothing")
                (root / file).write_text(text.replace(old, new), encoding="utf-8")
            return {i["check"] for i in run_audit(root, [root / n for n in names])[1]}

    page = "sub/b.html"
    title = "A page title long enough to pass, number 2"
    desc = "Description number 2. " + "x" * 100
    lazy_images = '<img src="z" alt="Chart" width="1" height="1">' * 4
    plants = [
        ("title-missing", page, f"<title>{title}</title>", ""),
        ("title-length", page, title, "Short"),
        ("title-duplicate", page, title, "A page title long enough to pass, number 1"),
        ("description-missing", page, desc, ""),
        ("description-length", page, desc, "Short"),
        ("description-duplicate", page, "Description number 2", "Description number 1"),
        ("canonical-missing", page, '<link rel="canonical"', '<link rel="other"'),
        ("canonical-mismatch", page, 'rel="canonical" href="https://csoh.org/sub/',
         'rel="canonical" href="https://csoh.org/'),
        ("robots-meta-missing", page, '<meta name="robots" content="index, follow">', ""),
        ("unexpected-noindex", page, "index, follow", "noindex"),
        ("og-image-missing", page, 'property="og:image"', 'property="x"'),
        ("og-image-generic", page, "/img/og/a.jpg", "/banner.png"),
        ("h1-count", page, "<h1>One</h1>", "<h1>One</h1><h1>Two</h1>"),
        ("heading-skip", page, "<h2>Two</h2>", ""),
        ("json-ld-missing", page, 'type="application/ld+json"', 'type="text/plain"'),
        ("json-ld-invalid", page, '"WebPage"}', '"WebPage",}'),
        ("image-dimensions", page, ' width="1" height="1"', ""),
        ("image-not-lazy", page, "</body>", lazy_images + "</body>"),
        ("blocking-script", page, "<script defer", "<script"),
        ("page-weight", page, "</body>", "x" * (MAX_HTML_BYTES + 1) + "</body>"),
        ("lang-missing", page, ' lang="en"', ""),
        ("viewport-missing", page, 'name="viewport"', 'name="x"'),
        ("alt-generic", page, 'alt="A diagram"', 'alt="Preview"'),
        ("alt-empty", page, 'alt="A diagram"', ""),
        ("orphan-page", "a.html", 'href="/sub/b.html"', 'href="/"'),
        ("robots-sitemap", "robots.txt", "Sitemap:", "#"),
        ("robots-disallow-all", "robots.txt", "Allow: /", "Disallow: /"),
        ("manifest.json-invalid", "manifest.json", "{}", "{"),
        ("feed.xml-invalid", "feed.xml", "<rss/>", "<rss>"),
        ("sitemap-invalid", "sitemap.xml", "</urlset>", ""),
        ("sitemap-bad-url", "sitemap.xml", "/sub/b.html", "/gone.html"),
        ("sitemap-missing-page", "sitemap.xml", f"<url><loc>{page_url(page)}</loc></url>", ""),
    ]
    plants += [(f"{n}-missing", page, f'="{n}"', '="x"') for n in (
        "og:title", "og:description", "og:url",
        "twitter:card", "twitter:title", "twitter:description", "twitter:image")]

    failures = []
    clean = checks_fired()
    if clean:
        failures.append(f"a clean site was reported for {sorted(clean)}")
    failures += [f"{check} stayed silent on a planted defect"
                 for check, *plant in plants if check not in checks_fired(*plant)]

    one = [issue("critical", "content", "x", "")]
    if not (score_category([], "content", 441) == 100
            and score_category(one, "content", 441) < 100
            and score_category(one * 441, "content", 441) == 100 - MAX_DEDUCTION["critical"]):
        failures.append("scoring: want 100 when clean, less for one page, the maximum for all")
    return failures


def build_report(total: int, all_issues: list[dict], today: str) -> tuple[str, dict]:
    """Return (markdown_body, scores_dict)."""
    crit = [i for i in all_issues if i["severity"] == "critical"]
    warn = [i for i in all_issues if i["severity"] == "warning"]
    opp = [i for i in all_issues if i["severity"] == "opportunity"]

    technical, on_page, content, static_perf, static_a11y = (
        score_category(all_issues, c, total)
        for c in ("technical", "on-page", "content", "performance", "a11y"))

    # PageSpeed measures the home page only, so it can lower Performance and
    # Mobile/A11y but cannot vouch for the other pages.
    performance, mobile = static_perf, static_a11y
    psi = latest_psi_mobile_scores()
    if psi:
        psi_date, psi_perf, psi_a11y = psi
        performance = min(static_perf, psi_perf)
        mobile = min(static_a11y, psi_a11y)
        age = (dt.date.fromisoformat(today) - dt.date.fromisoformat(psi_date)).days
        psi_note = (f"PageSpeed (home page, mobile) scored {psi_perf} for performance and "
                    f"{psi_a11y} for accessibility on {psi_date}, {age} days before this audit.")
        if age > PSI_MAX_AGE_DAYS:
            psi_note += " **That is stale: check that `check-pagespeed.yml` is still running.**"
    else:
        psi_note = "SCORECARD.md has no PageSpeed row, so no lab measurement is included."
    overall = (technical + on_page + content + performance + mobile) // 5

    scores = {
        "overall": overall,
        "technical": technical,
        "on_page": on_page,
        "content": content,
        "performance": performance,
        "mobile": mobile,
        "critical": len(crit),
        "warnings": len(warn),
        "opportunities": len(opp),
    }

    def issue_list(issues: list[dict], cap: int = 10) -> str:
        """Issues grouped by check, so a common one cannot hide a rare one."""
        groups: dict[tuple[str, str], list[str]] = defaultdict(list)
        for i in issues:
            groups[(i["category"], i["check"])].append(i["message"])
        out = []
        for (category, check), messages in groups.items():
            out.append(f"- **[{category}] {check}** ({len(messages)})")
            out += [f"  - {m}" for m in messages[:cap]]
            if len(messages) > cap:
                out.append(f"  - _and {len(messages) - cap} more_")
        return ("\n".join(out) or "None.") + "\n"

    body = f"""# SEO Audit - {today}

**Site**: csoh.org
**Pages Analyzed**: {total} indexable
**Overall Score**: **{overall}/100**

_Generated by `tools/run_seo_audit.py` (deterministic structural audit)._

## Score Breakdown

| Category | Score |
|---|---|
| Technical SEO | {technical}/100 |
| On-Page SEO | {on_page}/100 |
| Content & Structure | {content}/100 |
| Performance | {performance}/100 |
| Mobile & Accessibility | {mobile}/100 |

## Critical Issues ({len(crit)})

{issue_list(crit)}

## Warnings ({len(warn)})

{issue_list(warn)}

## Opportunities ({len(opp)})

{issue_list(opp)}

## Notes

This audit is generated and covers structure only. It cannot judge whether a
page answers what people search for, or how it ranks.

Performance and Mobile & Accessibility are the lower of two numbers: this
audit's own checks across every page, and PageSpeed. {psi_note}

Each check costs its category more as the share of affected pages grows, and
scores round down, so 100 means nothing was found. See
[`tools/RUN_SEO_AUDIT_README.md`](../tools/RUN_SEO_AUDIT_README.md).
"""
    return body, scores


def latest_psi_mobile_scores() -> tuple[str, int, int] | None:
    """Return (date, perf, a11y) from the most recent mobile PSI row(s) in
    SCORECARD.md, taking the median across same-day runs.

    PSI lab tests bounce on noisy infra. Median across same-day runs is
    more robust than `latest` while still reflecting recent state. Returns
    None when no PSI rows exist.
    """
    if not SCORECARD.exists():
        return None
    rows: list[tuple[str, int, int]] = []
    for line in SCORECARD.read_text(encoding="utf-8").splitlines():
        # PSI rows look like `| YYYY-MM-DD | P / A / BP / SEO | ... | ... |`
        # so the second cell starts with two slash-separated ints.
        m = re.match(
            r"^\|\s*(\d{4}-\d{2}-\d{2})\s*\|\s*(\d+)\s*/\s*(\d+)\s*/\s*\d+\s*/\s*\d+\s*\|",
            line,
        )
        if m:
            rows.append((m.group(1), int(m.group(2)), int(m.group(3))))
    if not rows:
        return None
    latest_date = rows[-1][0]
    same_day = [r for r in rows if r[0] == latest_date]
    perfs = sorted(r[1] for r in same_day)
    a11ys = sorted(r[2] for r in same_day)
    return latest_date, perfs[len(perfs) // 2], a11ys[len(a11ys) // 2]


def scorecard_row(today: str, scores: dict, report_filename: str) -> str:
    return (
        f"| {today} | **{scores['overall']}** | "
        f"{scores['technical']} | {scores['on_page']} | {scores['content']} | "
        f"{scores['performance']} | {scores['mobile']} | "
        f"{scores['critical']} | {scores['warnings']} | "
        f"[{METHOD_LABEL}]({report_filename}) |"
    )


def previous_scores() -> tuple[int, int] | None:
    """(overall, critical count) from the last row scored by this method."""
    rows = [line for line in SCORECARD.read_text(encoding="utf-8").splitlines()
            if f"| [{METHOD_LABEL}](" in line]
    if not rows:
        return None
    # cells: date, **overall**, five categories, critical, warnings, report
    cells = [c.strip(" *") for c in rows[-1].strip("|").split("|")]
    return int(cells[1]), int(cells[7])


def is_regression(prev: tuple[int, int] | None, scores: dict) -> bool:
    # One point is usually a single new warning. A new critical issue counts
    # whatever it does to the average.
    return bool(prev) and (prev[0] - scores["overall"] >= REGRESSION_THRESHOLD
                           or scores["critical"] > prev[1])


def append_scorecard_row(today: str, scores: dict, report_filename: str) -> None:
    text = SCORECARD.read_text(encoding="utf-8")
    lines = text.splitlines()

    # Find the Internal SEO audit table. Insert after the last existing row.
    table_header_idx = None
    for i, line in enumerate(lines):
        if "| Overall " in line and "| Technical " in line:
            table_header_idx = i
            break
    if table_header_idx is None:
        raise SystemExit("Could not locate the Internal SEO audit table in SCORECARD.md")

    insert_at = table_header_idx + 2  # header + separator
    while insert_at < len(lines) and lines[insert_at].startswith("|"):
        insert_at += 1

    new_row = scorecard_row(today, scores, report_filename)
    lines.insert(insert_at, new_row)
    SCORECARD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true",
                        help="Print summary, don't write files")
    parser.add_argument("--quiet", action="store_true",
                        help="Just emit the markdown scorecard row")
    parser.add_argument("--self-test", action="store_true",
                        help="Run the planted cases and exit")
    args = parser.parse_args()

    failures = self_test()
    if failures:
        print("Self-test failed, so there is no verdict:", file=sys.stderr)
        for failure in failures:
            print(f"  {failure}", file=sys.stderr)
        return 2
    if args.self_test:
        print("Self-test OK")
        return 0

    total, issues = run_audit(REPO_ROOT, site_pages())
    if not args.quiet:
        print(f"Audited {total} pages")
    today = dt.date.today().isoformat()
    body, scores = build_report(total, issues, today)

    # Pick a unique filename if today's audit was already saved.
    report_path = AUDITS_DIR / f"{today}.md"
    suffix = 1
    while report_path.exists():
        report_path = AUDITS_DIR / f"{today}-auto-{suffix}.md"
        suffix += 1
    report_filename = report_path.name

    new_row = scorecard_row(today, scores, report_filename)

    prev = previous_scores()
    regressed = is_regression(prev, scores)

    if args.quiet:
        print(new_row)
    else:
        print(f"\nOverall: {scores['overall']}/100")
        print(f"  Technical: {scores['technical']}  On-Page: {scores['on_page']}  "
              f"Content: {scores['content']}  Perf: {scores['performance']}  "
              f"Mobile/A11y: {scores['mobile']}")
        print(f"Critical: {scores['critical']}  Warnings: {scores['warnings']}  "
              f"Opportunities: {scores['opportunities']}")
        if prev:
            delta = scores["overall"] - prev[0]
            arrow = "↑" if delta > 0 else ("↓" if delta < 0 else "→")
            print(f"Delta vs previous: {prev[0]} {arrow} {scores['overall']} ({delta:+d})")
        print(f"\nScorecard row:\n  {new_row}")

    if not args.dry_run:
        report_path.write_text(body, encoding="utf-8")
        append_scorecard_row(today, scores, report_filename)
        if not args.quiet:
            print(f"\n✓ Wrote {report_path.relative_to(REPO_ROOT)}")
            print(f"✓ Appended row to {SCORECARD.relative_to(REPO_ROOT)}")

    if regressed:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
