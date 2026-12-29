#!/usr/bin/env python3
"""
Build the site-wide full-text search index used by /search.html.

    python3 tools/build_search_index.py     # no options; writes both files

It reads every root *.html page, the pages in the directories SUBDIR_TYPES
names, and search-synonyms.json. It writes two files at the repo root and
changes no page.

Output, two files:

  /search-index.json    read by /search.html. Beside a version number and a
      doc count it holds two fields:
      "synonyms": {term: [aliases...]} loaded from search-synonyms.json
      "docs": [{id, url, page, section, heading, title, text, type}, ...]
  /resources-index.json read by /resources-hub.js. One row per resource card:
      the hub page's search box filters these rows, and a
      /resources.html#card-<slug> link is forwarded to the category page
      that holds the card.

Each section of every content page becomes one document. The frontend
(see /search-init.js) feeds the docs into MiniSearch, expands tokens
through the synonyms map at both index and query time, and renders
results that link directly to the relevant #section anchor instead of
the top of a long page.

Design notes:
  - One doc per <section id="..."> when available; one fallback "page"
    doc per file otherwise. This gives "NHI" a hit on iam.html#nhi
    instead of just iam.html.
  - Glossary terms (<dt id="term-...">) each become their own doc so
    direct definition lookups work.
  - Resource cards on the CARD_PAGES each become their own doc, linked
    to the card's own `#card-<slug>` id (stamped by stamp_card_ids.py and
    read back from the HTML here), so searching a resource by name
    ("Tumeryk") lands on that card. A page-level doc alone cannot do
    this: it is capped at 2400 chars, a small fraction of a category
    page. A card with no id falls back to its category anchor.
  - News, meetings, presentations, etc. that have their own search
    UX get a single page-level entry (their detail content is indexed
    elsewhere or isn't useful at the section grain).
  - A page in a subdirectory (a breach kill chain, a meeting recap, a
    how-to guide, a walkthrough) gets one page-level doc, typed by the
    directory it is in. The directories are listed by name in
    SUBDIR_TYPES, so a new one is not searchable until it has a line there.
  - Pages excluded from the index (EXCLUDE_FILES): search itself, the
    error pages, the Google verification token file, rss.html (a wrapper
    around feed.xml) and the countdown clock.

Idempotent: re-running with no content changes produces the same JSON.

Where it runs: each workflow that builds the site runs it before staging
the files or building the image, so the index that is published is built
from the pages published with it. Those are deploy.yml (in its build job and
again in the job that builds the GCP image), deploy-qa.yml and
pr-preview.yml. Both output files are also committed. Run it by hand to
check a change; CLAUDE.md ("Meeting recaps") says when to commit what it
wrote.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Iterable

# ----- Configuration -----------------------------------------------------

REPO = Path(__file__).resolve().parent.parent
OUT_PATH = REPO / "search-index.json"
SYNONYMS_PATH = REPO / "search-synonyms.json"

# Files that should not appear in search results at all.
EXCLUDE_FILES: set[str] = {
    "search.html",          # the search page itself
    "403.html",
    "404.html",
    "google66d489593949bd4c.html",  # search-console verification token
    "rss.html",             # wrapper around feed.xml; not content
    "countdown.html",       # stand-alone clock, no prose, not linked from the site
}

# Card-list pages: every entry is an <a class="card-link"> wrapping a
# <div class="resource-card">. These pages get a page-level doc *plus* one
# doc per card, because a page-level doc is cut at 2400 characters, a small
# fraction of a card page, and would leave most cards unsearchable by name.
#
# chat-resources.html is deliberately excluded despite having the same
# markup: its cards are links pasted in chat, auto-titled from their
# URL slug ("theregister.com - 2017 - 09 - 19 - Viacom Exposure In Aws3
# Bucket Blunder"). Indexed one by one they would be the bulk of the index's
# weight and the least useful thing to match on.
CARD_PAGES: set[str] = {
    # resources.html is a hub of category pages; its category cards are
    # navigation rather than resources, so it is not a card page.
    "resources-ctf-challenges.html",
    "resources-labs-training.html",
    "resources-security-tools.html",
    "resources-certifications.html",
    "resources-ai-security.html",
    "resources-job-search.html",
    "resources-newsletters.html",
    "resources-github-projects.html",
    "ctfs.html",
    "conferences.html",
    "threat-research.html",
}

# Pages where we want a single page-level entry rather than per-section docs
# (their content is dynamic, paginated, or already has its own search UI).
# Card pages are listed here too: the page-level doc is still emitted, and
# emit_card_docs() adds the per-card entries on top of it.
PAGE_LEVEL_ONLY: set[str] = {
    "news.html",
    "news-archive.html",
    "whats-new.html",
    "meetings.html",
    "presentations.html",
    "chat-resources.html",
    "breach-timeline.html",
    "threat-research.html",
    "conferences.html",
    "ctfs.html",
    "resources.html",
    "resources-ctf-challenges.html",
    "resources-labs-training.html",
    "resources-security-tools.html",
    "resources-certifications.html",
    "resources-ai-security.html",
    "resources-job-search.html",
    "resources-newsletters.html",
    "resources-github-projects.html",
    "contribute-resources.html",
    "sessions.html",
    "calendar.html",
}

# Coarse "type" tags to power result filtering. Defaults to "guide".
TYPE_TAGS: dict[str, str] = {
    "glossary.html": "glossary",
    "faq.html": "faq",
    "about.html": "site",
    "about-shawn-nunley.html": "site",
    "privacy.html": "site",
    "code-of-conduct.html": "site",
    "security-policy.html": "site",
    "accessibility.html": "site",
    "how-we-research.html": "site",
    "whats-new.html": "site",
    "contribute.html": "site",
    "github-actions.html": "site",
    "cloud-deployment.html": "site",
    "news.html": "feed",
    "meetings.html": "feed",
    "presentations.html": "feed",
    "chat-resources.html": "feed",
    "breach-timeline.html": "feed",
    "threat-research.html": "feed",
    "conferences.html": "feed",
    "ctfs.html": "feed",
    "resources.html": "feed",
    "sessions.html": "feed",
    "calendar.html": "feed",
}

# Subdirectory content that lives outside the root glob, as (directory,
# result type). Each page is indexed as a single page-level doc so
# /search.html can surface a specific breach kill chain or meeting recap by
# title, description, or body term. (meetings.html also ships a dedicated
# full-body search; this adds the recaps to the global index with their own
# filter chip.) main() reads only the directories named here, so a new page
# directory needs a line.
SUBDIR_TYPES: list[tuple[str, str]] = [
    ("breaches", "breach"),
    # Beginner versions of kill chains. Same filter chip as the chain each
    # one retells, so a search for an incident returns both reading levels.
    ("breaches/beginner", "breach"),
    ("meetings", "meeting"),
    ("howto", "guide"),
    # Walkthroughs. The root hubs (cloud-security-home-lab.html,
    # cloud-security-portfolio-projects.html) are indexed by the root glob.
    # Without these two lines the individual write-ups under these
    # directories are not, and a search for the thing someone built returns
    # nothing.
    ("homelab", "guide"),
    ("portfolio", "guide"),
]

# ----- HTML parsing ------------------------------------------------------

# Pull <main>...</main> if present, else <body>...</body>.
MAIN_RE = re.compile(r"<main\b[^>]*>(.*?)</main>", re.DOTALL | re.IGNORECASE)
BODY_RE = re.compile(r"<body\b[^>]*>(.*?)</body>", re.DOTALL | re.IGNORECASE)
TITLE_RE = re.compile(r"<title\b[^>]*>(.*?)</title>", re.DOTALL | re.IGNORECASE)
# Prose attribute values end at the quote that opened them, never at the
# other kind: a double-quoted description or tooltip may contain apostrophes
# ("it's", "AWS's"), and a character class excluding both quotes would cut
# the value there.
META_DESC_RE = re.compile(
    r'<meta\s+name=["\']description["\']\s+content=(?P<q>["\'])(?P<v>.*?)(?P=q)',
    re.IGNORECASE | re.DOTALL,
)

# Blocks to strip entirely (chrome, scripts, hidden machinery).
DROP_BLOCKS = [
    re.compile(r"<script\b[^>]*>.*?</script>", re.DOTALL | re.IGNORECASE),
    re.compile(r"<style\b[^>]*>.*?</style>", re.DOTALL | re.IGNORECASE),
    re.compile(r"<noscript\b[^>]*>.*?</noscript>", re.DOTALL | re.IGNORECASE),
    re.compile(r"<svg\b[^>]*>.*?</svg>", re.DOTALL | re.IGNORECASE),
    re.compile(r"<header\b[^>]*>.*?</header>", re.DOTALL | re.IGNORECASE),
    re.compile(r"<footer\b[^>]*>.*?</footer>", re.DOTALL | re.IGNORECASE),
    re.compile(
        r'<nav\b[^>]*class=["\'][^"\']*breadcrumb-nav[^"\']*["\'][^>]*>.*?</nav>',
        re.DOTALL | re.IGNORECASE,
    ),
    # The "Find on this page" field (tools/sync_page_finder.py), by its marker
    # comments. It goes before the contents box's pattern, which ends at the
    # first </div>: inside a box, the field's own divs would otherwise end
    # that match early and leave the box's list of sections in the text.
    re.compile(r"<!-- page-finder -->.*?<!-- /page-finder -->", re.DOTALL),
    # The kill chain block on topic pages (tools/sync_kill_chain_index.py). It
    # names five companies on each page it is stamped on, and a search for one
    # of them should find that breach, not thirty topic pages.
    re.compile(r"<!-- kill-chains:start -->.*?<!-- kill-chains:end -->", re.DOTALL),
    re.compile(
        r'<div\b[^>]*class=["\'][^"\']*\btoc\b[^"\']*["\'][^>]*>.*?</div>',
        re.DOTALL | re.IGNORECASE,
    ),
]
TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")

# Section extraction: matches <section id="..."> ... </section>. We use a
# non-greedy match on the body and rely on the site's HTML being well-
# formed (sections aren't nested in this codebase).
SECTION_RE = re.compile(
    r'<section\b[^>]*\bid=["\']([^"\']+)["\'][^>]*>(.*?)</section>',
    re.DOTALL | re.IGNORECASE,
)
H2_RE = re.compile(r"<h2\b[^>]*>(.*?)</h2>", re.DOTALL | re.IGNORECASE)
H3_RE = re.compile(r"<h3\b[^>]*>(.*?)</h3>", re.DOTALL | re.IGNORECASE)

# Card shape on the CARD_PAGES:
#   <a href="..." class="card-link">
#     <div class="resource-card" data-tooltip="longer blurb">
#       <h3>Name</h3><p>description</p>
#       <div class="resource-tags"><span class="tag">Tag</span>...</div>
# The tooltip lives in an attribute, so strip_html() would drop it; it is
# pulled out separately and appended to the card's indexed text.
CARD_RE = re.compile(
    r'<a\b[^>]*\bhref=["\']([^"\']+)["\'][^>]*\bclass=["\'][^"\']*\bcard-link\b[^"\']*["\']'
    r'[^>]*>(.*?)</a>',
    re.DOTALL | re.IGNORECASE,
)
# Same quote rule as META_DESC_RE.
TOOLTIP_RE = re.compile(
    r'\bdata-tooltip=(?P<q>["\'])(?P<v>.*?)(?P=q)', re.IGNORECASE | re.DOTALL
)
# The card's own opening <a> tag, so its id="" can be read back out. Sliced
# from the start of a CARD_RE match rather than matched independently: the
# two values have to come from the same element or they describe different
# cards.
CARD_OPEN_TAG_RE = re.compile(r"<a\b[^>]*>", re.IGNORECASE)

# Anchor candidates that a card can be attributed to, so a result can name
# the card's group and, when the card has no id of its own, deep link to that
# group instead of the top of a long page. The card pages each group
# differently:
#   ctfs / threat-research    <section class="section" id="aws-ctfs">
#   conferences.html          <h2 id="cloud"> (cards are siblings, not nested)
#   resources-<category>      one <section class="category-section" id="...">
#                             for the whole page. card_anchors() does not
#                             count it (a <section> needs the class
#                             "section"), so these cards carry no group.
# card_anchors() also accepts a `category-section` written as a <div> or a
# <details> (a collapsible one). A tag or class it does not accept is not an
# error anyone sees: every card under it loses its section attribution, and
# the index still builds.
ANCHOR_TAG_RE = re.compile(r"<(section|div|details|h2)\b([^>]*)>", re.IGNORECASE)
ID_ATTR_RE = re.compile(r'\bid=["\']([^"\']+)["\']', re.IGNORECASE)
CLASS_ATTR_RE = re.compile(r'\bclass=["\']([^"\']*)["\']', re.IGNORECASE)

# Glossary term shape: <dt id="term-..."><term text></dt> ... <dd>def</dd>.
# The glossary page is dense enough that we extract each <dt>/<dd> pair as
# its own indexable doc - search for "NHI" should land directly on the
# glossary's NHI entry, not just the page.
GLOSSARY_TERM_RE = re.compile(
    r'<dt\b[^>]*\bid=["\'](term-[^"\']+)["\'][^>]*>(.*?)</dt>\s*<dd\b[^>]*>(.*?)</dd>',
    re.DOTALL | re.IGNORECASE,
)


def strip_html(s: str) -> str:
    for pat in DROP_BLOCKS:
        s = pat.sub(" ", s)
    s = TAG_RE.sub(" ", s)
    s = html.unescape(s)
    return WS_RE.sub(" ", s).strip()


def page_title(raw: str) -> str:
    m = TITLE_RE.search(raw)
    if not m:
        return ""
    return html.unescape(WS_RE.sub(" ", m.group(1).strip()))


def page_description(raw: str) -> str:
    m = META_DESC_RE.search(raw)
    if not m:
        return ""
    return html.unescape(m.group("v").strip())


def body(raw: str) -> str:
    m = MAIN_RE.search(raw) or BODY_RE.search(raw)
    return m.group(1) if m else raw


# ----- Doc emission ------------------------------------------------------

def short_page_title(full_title: str) -> str:
    """Trim "Foo - CSOH" / "Foo | CSOH" suffixes for clean display."""
    for sep in (" - ", " - ", " | "):
        if sep in full_title:
            base, tail = full_title.rsplit(sep, 1)
            if tail.strip().lower() in {"csoh", "cloud security office hours"}:
                return base.strip()
    return full_title


def emit_page_level(rel_url: str, raw: str, ptype: str) -> dict | None:
    """Build one page-level doc for a subdirectory content page (a breach,
    meeting recap, how-to guide or walkthrough) that the root glob does not
    reach."""
    title = short_page_title(page_title(raw)) or rel_url
    description = page_description(raw)
    text = (description + " " + strip_html(body(raw))).strip()[:2400]
    if not text:
        return None
    return {
        "id": rel_url.lstrip("/"),
        "url": rel_url,
        "page": title,
        "section": "",
        "heading": title,
        "title": title,
        "text": text,
        "type": ptype,
    }


def card_slug(name: str) -> str:
    """Stable per-card anchor id, derived from the card's <h3> text.

    Both this file and tools/stamp_card_ids.py go through here, so the id
    stamped into the HTML and the id the index links to cannot drift: a
    retitled card re-slugs in both places at once.
    """
    ascii_name = (
        unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    )
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")
    slug = slug[:60].rstrip("-")
    return f"card-{slug}" if slug else ""


def card_slots(main: str) -> list[tuple["re.Match[str]", str, str]]:
    """Every card on a page as (match, wanted_id, current_id).

    `wanted_id` is what the card should carry; `current_id` is what its <a>
    carries today (empty when unstamped). Duplicate titles - the same tool
    listed under two categories - get a -2, -3 suffix in document order, so
    the ids stay unique per page without anyone hand-picking them.
    """
    used: set[str] = set()
    out: list[tuple["re.Match[str]", str, str]] = []
    for m in CARD_RE.finditer(main):
        h3 = H3_RE.search(m.group(2))
        wanted = card_slug(strip_html(h3.group(1))) if h3 else ""
        if wanted:
            # Suffix against what has actually been handed out, not against a
            # per-base counter: a page holding "Foo", "Foo" and "Foo 2" would
            # give the third card the same id the second one just took.
            base, n = wanted, 1
            while wanted in used:
                n += 1
                wanted = f"{base}-{n}"
            used.add(wanted)
        open_tag = CARD_OPEN_TAG_RE.match(main, m.start())
        current = ""
        if open_tag:
            id_m = ID_ATTR_RE.search(open_tag.group(0))
            current = id_m.group(1) if id_m else ""
        out.append((m, wanted, current))
    return out


def card_anchors(main: str) -> list[tuple[int, str, str]]:
    """Offsets of the anchors a card can be attributed to, as
    (offset, id, heading), sorted by offset so a card can scan for the
    nearest preceding one."""
    out: list[tuple[int, str, str]] = []
    for m in ANCHOR_TAG_RE.finditer(main):
        tag = m.group(1).lower()
        attrs = m.group(2)
        id_m = ID_ATTR_RE.search(attrs)
        if not id_m:
            continue
        classes = CLASS_ATTR_RE.search(attrs)
        classes = classes.group(1).split() if classes else []
        if tag == "h2":
            # The h2's own text is the heading.
            h2 = H2_RE.match(main, m.start())
            heading = strip_html(h2.group(1)) if h2 else id_m.group(1)
        elif (tag == "section" and "section" in classes) or (
            tag in ("div", "details") and "category-section" in classes
        ):
            # Heading is the first h2 inside the container.
            h2 = H2_RE.search(main, m.end())
            heading = strip_html(h2.group(1)) if h2 else id_m.group(1)
        else:
            # An element that carries an id and is not a card grouping:
            # each card's own <div id="card-...">, or a <section> without
            # the class "section".
            continue
        out.append((m.start(), id_m.group(1), heading))
    out.sort(key=lambda t: t[0])
    return out


def emit_card_docs(filename: str, main: str, page_title_: str) -> Iterable[dict]:
    """One doc per resource card. Without these, a card page's only entry
    is a page-level doc truncated to 2400 chars, so a search for a
    resource by name (e.g. "Tumeryk") finds nothing at all."""
    anchors = card_anchors(main)
    for n, (m, _wanted_id, card_id) in enumerate(card_slots(main)):
        href = html.unescape(m.group(1).strip())
        card_html = m.group(2)
        h3 = H3_RE.search(card_html)
        if not h3:
            # Not a titled card (e.g. a bare "see also" link styled as one).
            continue
        name = strip_html(h3.group(1))
        if not name:
            continue
        tooltip = TOOLTIP_RE.search(card_html)
        tooltip = html.unescape(tooltip.group("v").strip()) if tooltip else ""
        body_text = strip_html(card_html)
        # The card's own text, its tooltip blurb, and the destination host
        # all describe the resource; index them together so "tumeryk.com"
        # and the tooltip's wording both hit.
        text = " ".join(x for x in (body_text, tooltip, href) if x)[:2400]

        anchor = ""
        section = ""
        for offset, aid, heading in anchors:
            if offset > m.start():
                break
            anchor, section = aid, heading

        # Prefer the card's own id. The category anchor is a fallback that
        # is correct and nearly useless: a category can hold dozens of cards,
        # landing the reader screens away from the one they clicked. Read the
        # id off the HTML rather than recomputing it, so an unstamped card
        # degrades to the category link (or to the page, where there is no
        # category anchor) instead of to an anchor that does not exist.
        url = f"/{filename}#{card_id or anchor}" if (card_id or anchor) else f"/{filename}"
        yield {
            "id": f"{filename}#card-{n}",
            "url": url,
            "page": page_title_,
            "section": section,
            "heading": name,
            "title": f"{name} - {page_title_}",
            "text": text,
            "type": "resource",
        }


def emit_docs(filename: str, raw: str) -> Iterable[dict]:
    title = short_page_title(page_title(raw)) or filename
    description = page_description(raw)
    ptype = TYPE_TAGS.get(filename, "guide")
    main = body(raw)

    if filename in PAGE_LEVEL_ONLY:
        text = description + " " + strip_html(main)
        yield {
            "id": filename,
            "url": "/" + filename,
            "page": title,
            "section": "",
            "heading": title,
            "title": title,
            "text": text[:2400],
            "type": ptype,
        }
        if filename in CARD_PAGES:
            yield from emit_card_docs(filename, main, title)
        return

    if filename == "glossary.html":
        # One doc per glossary term so direct lookups work.
        # Also keep a page-level doc so glossary-wide queries surface.
        yield {
            "id": "glossary.html",
            "url": "/glossary.html",
            "page": title,
            "section": "",
            "heading": title,
            "title": title,
            "text": description,
            "type": "glossary",
        }
        for m in GLOSSARY_TERM_RE.finditer(main):
            term_id = m.group(1)
            term_text = strip_html(m.group(2))
            def_text = strip_html(m.group(3))
            yield {
                "id": f"glossary.html#{term_id}",
                "url": f"/glossary.html#{term_id}",
                "page": "Glossary",
                "section": term_text,
                "heading": term_text,
                "title": f"{term_text} (Glossary)",
                "text": def_text,
                "type": "glossary",
            }
        return

    sections = list(SECTION_RE.finditer(main))
    if not sections:
        # No <section id="..."> structure - emit one page-level doc.
        text = (description + " " + strip_html(main))[:2400]
        yield {
            "id": filename,
            "url": "/" + filename,
            "page": title,
            "section": "",
            "heading": title,
            "title": title,
            "text": text,
            "type": ptype,
        }
        return

    # Always include a page-level entry so generic queries surface the
    # page itself before any of its sections.
    yield {
        "id": filename,
        "url": "/" + filename,
        "page": title,
        "section": "",
        "heading": title,
        "title": title,
        "text": (description or strip_html(main)[:600]),
        "type": ptype,
    }

    for m in sections:
        section_id = m.group(1)
        section_body = m.group(2)
        h2_match = H2_RE.search(section_body)
        heading = strip_html(h2_match.group(1)) if h2_match else section_id
        # Concatenate the section's text. Subheadings (h3) are weighted
        # by sheer repetition: their text already appears in the body
        # extract. No need to over-engineer field weights at index time;
        # MiniSearch handles per-field boosts on the frontend.
        text = strip_html(section_body)
        # Truncate very long sections to keep the index tractable.
        # 2400 chars is roughly 350-400 words - plenty for snippet hits.
        text = text[:2400]
        yield {
            "id": f"{filename}#{section_id}",
            "url": f"/{filename}#{section_id}",
            "page": title,
            "section": heading,
            "heading": heading,
            "title": f"{heading} - {title}",
            "text": text,
            "type": ptype,
        }


# ----- Driver ------------------------------------------------------------

def load_synonyms() -> dict[str, list[str]]:
    if not SYNONYMS_PATH.exists():
        return {}
    with SYNONYMS_PATH.open(encoding="utf-8") as fh:
        data = json.load(fh)
    # Lowercase keys and values for case-insensitive matching at runtime.
    norm: dict[str, list[str]] = {}
    for term, aliases in data.items():
        # "_comment" (any "_" key) is documentation, not a group. Iterating its
        # string value would ship every character as an alias of "_comment".
        if term.startswith("_"):
            continue
        # Refuse rather than skip any other malformed group: skipping would
        # silently drop the aliases someone meant to add.
        if not isinstance(aliases, list) or not all(isinstance(a, str) for a in aliases):
            raise SystemExit(
                f"{SYNONYMS_PATH.name}: {term!r} must map to a list of strings, "
                f"got {json.dumps(aliases)[:80]}")
        norm[term.lower()] = [a.lower() for a in aliases]
    return norm


# resources.html is a hub of category pages, and needs two things the big
# index cannot cheaply give it: a slug -> page lookup, so a
# /resources.html#card-<slug> link can be forwarded to whichever page holds
# that card, and something small enough to fetch for in-page search. Reusing
# search-index.json for either would mean pulling several megabytes to answer
# a redirect. One compact file serves both, so there is a single thing to
# keep in sync.
RESOURCES_INDEX_PATH = REPO / "resources-index.json"


def write_resources_index(docs: list[dict]) -> None:
    rows = []
    for d in docs:
        url = d.get("url", "")
        if d.get("type") != "resource" or not url.startswith("/resources-"):
            continue
        page, _, frag = url.partition("#")
        if not frag.startswith("card-"):
            continue
        # The doc text is card body + tooltip + host, and the body starts with
        # the card's own <h3>. Left alone, every hub result reads "Amazon EKS
        # Workshop Amazon EKS Workshop Hands-on workshop for..." - the name
        # twice, because the heading is rendered above the blurb as well.
        name = d.get("heading", "")
        text = d.get("text", "")
        if name and text.startswith(name):
            text = text[len(name):].lstrip(" -:\u2013\u2014")
        rows.append({
            "s": frag[len("card-"):],          # slug, for the hash shim
            "p": page.lstrip("/"),             # page that now holds it
            "n": name,                         # display name
            "t": text[:240],                   # searchable blurb
        })
    rows.sort(key=lambda r: r["s"])
    RESOURCES_INDEX_PATH.write_text(
        json.dumps({"version": 1, "cards": rows}, ensure_ascii=False,
                   separators=(",", ":")),
        encoding="utf-8")
    print(f"resources-index.json: {len(rows)} cards, "
          f"{RESOURCES_INDEX_PATH.stat().st_size / 1024:.1f} KB")


def main() -> int:
    # This tool takes no options. Parsing anyway makes --help print what it
    # does instead of doing it, and turns a mistyped flag into an error.
    argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    ).parse_args()
    docs: list[dict] = []
    for path in sorted(REPO.glob("*.html")):
        if path.name in EXCLUDE_FILES:
            continue
        raw = path.read_text(encoding="utf-8", errors="replace")
        for doc in emit_docs(path.name, raw):
            # Skip empty entries (defensive - should not happen).
            if not doc.get("text") and not doc.get("heading"):
                continue
            docs.append(doc)

    # Subdirectory content pages (each directory in SUBDIR_TYPES): one doc
    # each.
    for subdir, ptype in SUBDIR_TYPES:
        for path in sorted((REPO / subdir).glob("*.html")):
            raw = path.read_text(encoding="utf-8", errors="replace")
            doc = emit_page_level(f"/{subdir}/{path.name}", raw, ptype)
            if doc:
                docs.append(doc)

    synonyms = load_synonyms()
    out = {
        "version": 1,
        "generatedDocCount": len(docs),
        "synonyms": synonyms,
        "docs": docs,
    }
    # Compact separators keep the file small. Pages are read in sorted
    # order, so an unchanged site writes the same bytes and the file diffs
    # cleanly day-to-day.
    OUT_PATH.write_text(
        json.dumps(out, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    write_resources_index(docs)

    size_kb = OUT_PATH.stat().st_size / 1024
    print(
        f"search-index.json: {len(docs)} docs, "
        f"{len(synonyms)} synonym groups, "
        f"{size_kb:.1f} KB"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
