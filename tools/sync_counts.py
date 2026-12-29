#!/usr/bin/env python3
"""Keep every count on the site in sync with reality.

The site repeats the same counts in many places (prose, JSON-LD
`numberOfItems`, Open Graph card subtitles, ...), so they drift as content is
added. This script recomputes the counts from the single source of truth, the
actual cards and files on disk (canonical_counts() below), and rewrites them.

What it manages
---------------
1. Structured-data lists that are regenerated whole (the pages in MANAGED).
   JSON-LD is the machine-readable block search engines read, and an ItemList
   in it enumerates a page's entries. resources.html is a hub that holds no
   resource cards, so its CollectionPage block lists the category pages. Each
   resources-<category>.html page and cloud-security-reading-list.html get an
   ItemList of their own cards. numberOfItems follows automatically.
2. Every other ItemList on the site: enforces the invariant
   numberOfItems == number of enumerated ListItems, so no count can lie.
3. Numbers in prose, wrapped in <!--count:KEY-->...<!--/count--> markers, on
   every page and in the Markdown docs at the repo root and in tools/. The
   keys are the ones display_values() returns.
4. Numbers where a marker cannot go (a <title>, a content="..." attribute,
   JSON-LD, a code fence or heading in a doc, llms.txt): narrow regex rules,
   each tied to the words around one number. See HTML_PROSE_RULES,
   HTML_PAGE_PROSE_RULES, MD_PROSE_RULES and sync_llms().
5. generate_og_images.py: updates the count-bearing OG-card text (meetings,
   breaches and news sources = exact; resources and vendors = a "N+" floor
   rounded down to the nearest ten). update-counts.yml then regenerates
   those images.

Who runs it
-----------
update-counts.yml runs the fixer weekly, on demand, and on a push to main
that touches a count source, and commits the result. tools/rebuild_recaps.py
runs it for the recap workflows, and tools/submit_resource.py after it adds a
card. No workflow runs `--check`; CI runs the fixer. The local site editor
(tools/edit_site.py) runs `--check` after a save.
tools/SYNC_COUNTS_README.md has the table of counts and marker keys.

Usage
-----
    python3 tools/sync_counts.py            # apply fixes, print what changed
    python3 tools/sync_counts.py --check    # exit 1 if anything is out of sync
                                            # (no writes)
"""
from __future__ import annotations

import argparse
import html as html_lib
import functools
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from jsonld_safe import json_for_script  # noqa: E402
from site_pages import site_pages  # noqa: E402

REPO = Path(__file__).resolve().parent.parent

# The resource categories, in the order resources.html lists them in its
# structured data. Each key is the <id> of a resources-<id>.html page, which
# holds that category's cards. name + description feed the
# CollectionPage.mainEntity list on resources.html and the ItemList on the
# category's own page.
CATEGORY_META = {
    "ctf-challenges": ("CTF Challenges & Vulnerable Environments",
                       "Hands-on vulnerable environments and CTF labs for AWS, Azure, GCP, and Kubernetes"),
    "labs-training": ("Hands-On Labs & Training Platforms",
                      "Interactive labs and training providers for cloud security skill building"),
    "security-tools": ("Security Tools & Platforms",
                       "CNAPP, CSPM, KSPM, SIEM, and other cloud security tools"),
    "certifications": ("Certifications & Professional Development",
                       "Certification paths and professional development resources"),
    "ai-security": ("AI Security & LLM Protection",
                    "Securing AI/ML systems and LLM applications, prompt-injection defenses, and AI governance"),
    "job-search": ("Job Search & Career Development",
                   "Job boards, hiring platforms, and career resources for cloud security roles"),
    "newsletters": ("Cloud Security Newsletters",
                    "Weekly newsletters that curate cloud security research, tools, detection engineering and industry news"),
    "github-projects": ("Cloud Security GitHub Projects",
                    "Open-source cloud security projects on GitHub, from CSPM and IaC scanning to Kubernetes, supply chain, IAM and detection, plus CSOH's own repositories"),
}

# Short display-key aliases for the resource categories, so a marker reads
# <!--count:cat_ai_floor--> rather than repeating the section id.
CATEGORY_ALIASES = {
    "ctf-challenges": "ctf",
    "labs-training": "labs",
    "security-tools": "tools",
    "certifications": "certs",
    "ai-security": "ai",
    "job-search": "jobs",
    "newsletters": "news",
    "github-projects": "github",
}

CARD_RE = re.compile(
    r'<a\s+[^>]*?href="([^"]+)"[^>]*>\s*<div class="resource-card"[^>]*>.*?<h3>(.*?)</h3>',
    re.DOTALL,
)
LDJSON_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.DOTALL)


# ---------------------------------------------------------------- source of truth
def floor10(n: int) -> int:
    return (n // 10) * 10


def floor5(n: int) -> int:
    """Floor to a multiple of 5, for figures too small for a floor of 10.

    Used for the schema-type count, which is a few dozen. At that size
    floor10 can give away up to nine: 39 becomes "30+". A floor of five still
    absorbs the churn of one page adding a nested type, at a lower cost.
    """
    return (n // 5) * 5


def unique_resources(html: str) -> list[tuple[str, str]]:
    """Ordered (url, name) for every resource card, deduped by URL (first wins)."""
    seen: set[str] = set()
    out: list[tuple[str, str]] = []
    for url, raw in CARD_RE.findall(html):
        name = html_lib.unescape(re.sub(r"<[^>]+>", "", raw).strip())
        if url not in seen:
            seen.add(url)
            out.append((url, name))
    return out


def present_categories(html: str) -> list[str]:
    """Category-section ids that actually exist on the page, in page order."""
    positions = []
    for cid in CATEGORY_META:
        m = re.search(r'id="%s"' % re.escape(cid), html)
        if m:
            positions.append((m.start(), cid))
    return [cid for _, cid in sorted(positions)]


# ------------------------------------------------------------- resources.html gen
def _resource_itemlist_block(resources: list[tuple[str, str]]) -> str:
    items = ",\n".join(
        "    {\n"
        '      "@type": "ListItem",\n'
        f'      "position": {i},\n'
        f"      \"url\": {json_for_script(u, ensure_ascii=False)},\n"
        f"      \"name\": {json_for_script(n, ensure_ascii=False)}\n"
        "    }"
        for i, (u, n) in enumerate(resources, start=1)
    )
    return (
        '<script type="application/ld+json">\n'
        "{\n"
        '  "@context": "https://schema.org",\n'
        '  "@type": "ItemList",\n'
        '  "name": "Cloud Security Resources",\n'
        '  "description": "Curated cloud security resources - CTFs, labs, tools, '
        'certifications, and AI security materials.",\n'
        f'  "numberOfItems": {len(resources)},\n'
        '  "itemListElement": [\n'
        f"{items}\n"
        "  ]\n"
        "}\n"
        "    </script>"
    )


def _collectionpage_block(categories: list[str], floor: int) -> str:
    cats = ",\n".join(
        "          {\n"
        '            "@type": "ListItem",\n'
        f'            "position": {i},\n'
        '            "item": {\n'
        '              "@type": "WebPage",\n'
        f"              \"name\": {json_for_script(CATEGORY_META[cid][0], ensure_ascii=False)},\n"
        f"              \"description\": {json_for_script(CATEGORY_META[cid][1], ensure_ascii=False)},\n"
        f'              "url": "https://csoh.org/resources-{cid}.html"\n'
        "            }\n"
        "          }"
        for i, cid in enumerate(categories, start=1)
    )
    return (
        '<script type="application/ld+json">\n'
        "    {\n"
        '      "@context": "https://schema.org",\n'
        '      "@type": "CollectionPage",\n'
        '      "name": "Cloud Security Resources",\n'
        f'      "description": "Comprehensive collection of {floor}+ curated cloud '
        'security resources including CTF challenges, labs, tools, and certifications",\n'
        '      "url": "https://csoh.org/resources.html",\n'
        '      "about": {\n'
        '        "@type": "Thing",\n'
        '        "name": "Cloud Security",\n'
        '        "description": "Cloud security resources for AWS, Azure, GCP, and Kubernetes"\n'
        "      },\n"
        '      "mainEntity": {\n'
        '        "@type": "ItemList",\n'
        '        "name": "Cloud Security Resources",\n'
        '        "description": "Curated collection of cloud security resources",\n'
        f'        "numberOfItems": {len(categories)},\n'
        '        "itemListElement": [\n'
        f"{cats}\n"
        "        ]\n"
        "      }\n"
        "    }\n"
        "    </script>"
    )


def rebuild_resources(html: str) -> str:
    """resources.html is a hub: its CollectionPage enumerates the category
    pages and nothing else. Each category page carries an ItemList of its
    own, written by rebuild_category_page()."""
    floor = floor10(len(unique_resources(all_category_html())))
    categories = present_category_pages()
    for m in LDJSON_RE.finditer(html):
        try:
            obj = json.loads(m.group(1))
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and obj.get("@type") == "CollectionPage":
            html = html.replace(m.group(0), _collectionpage_block(categories, floor), 1)
    return html


def rebuild_category_page(cid: str, html: str) -> str:
    """One category page's ItemList, enumerating its own cards in page order.

    Deliberately NOT deduped: unique_resources() drops a URL filed under two
    categories, which is right for the site-wide total and wrong here, where
    the list has to match what this page actually shows or numberOfItems
    contradicts the markup beneath it."""
    items = []
    for m in re.finditer(r'id="(card-[^"]+)"(?:.*?)<h3>(.*?)</h3>', html, re.S):
        name = html_lib.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()
        if name:
            items.append((f"https://csoh.org/resources-{cid}.html#{m.group(1)}", name))
    name, desc = CATEGORY_META[cid]
    block = (
        '<script type="application/ld+json">\n'
        "{\n"
        '  "@context": "https://schema.org",\n'
        '  "@type": "ItemList",\n'
        f"  \"name\": {json_for_script(name, ensure_ascii=False)},\n"
        f"  \"description\": {json_for_script(desc, ensure_ascii=False)},\n"
        f'  "numberOfItems": {len(items)},\n'
        '  "itemListElement": [\n'
        + ",\n".join(
            "    {\n"
            '      "@type": "ListItem",\n'
            f'      "position": {i},\n'
            f"      \"url\": {json_for_script(u, ensure_ascii=False)},\n"
            f"      \"name\": {json_for_script(n, ensure_ascii=False)}\n"
            "    }"
            for i, (u, n) in enumerate(items, start=1))
        + "\n  ]\n}\n    </script>"
    )
    for m in LDJSON_RE.finditer(html):
        try:
            obj = json.loads(m.group(1))
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and obj.get("@type") == "ItemList":
            return html.replace(m.group(0), block, 1)
    return html


# --------------------------------------------------- generic numberOfItems invariant
def enforce_itemlist_invariant(html: str) -> tuple[str, list[str]]:
    """For every ld+json block, set each ItemList numberOfItems to its real
    enumerated length. Returns (new_html, notes)."""
    notes: list[str] = []

    def fix_block(block: str) -> str:
        try:
            obj = json.loads(block)
        except json.JSONDecodeError:
            return block

        # Only the first ItemList found in a block is counted here, which
        # fits a block that holds one. The pages in MANAGED never reach this
        # function: their blocks are regenerated whole.
        def count_for(o):
            if isinstance(o, dict):
                if o.get("@type") == "ItemList":
                    return len(o.get("itemListElement", []))
                for v in o.values():
                    r = count_for(v)
                    if r is not None:
                        return r
            elif isinstance(o, list):
                for v in o:
                    r = count_for(v)
                    if r is not None:
                        return r
            return None

        real = count_for(obj)
        if real is None:
            return block
        m = re.search(r'"numberOfItems":\s*(\d+)', block)
        if m and int(m.group(1)) != real:
            notes.append(f'numberOfItems {m.group(1)} -> {real}')
            return re.sub(r'"numberOfItems":\s*\d+', f'"numberOfItems": {real}', block, count=1)
        return block

    def repl(mo):
        return '<script type="application/ld+json">' + fix_block(mo.group(1)) + '</script>'

    return LDJSON_RE.sub(repl, html), notes


# ------------------------------------------------------------------- OG subtitles
def og_rules(counts: dict) -> list[tuple[str, str]]:
    """(regex, replacement) pairs for count-bearing OG-card strings."""
    meetings = counts["meetings"]
    res_floor = floor10(counts["resources"])
    breaches = counts["breaches"]
    feeds = counts["feeds"]
    vendors_floor = floor10(counts["vendors"])
    vendor_categories = counts["vendor_categories"]
    # A rule here rewrites a card's text, not its image. update-counts.yml
    # re-renders only the pages named in its `--pages` list, so every page
    # whose card a rule can change must be in that list, or the text moves
    # and the published image keeps the old number.
    #
    # Glossary "N+ terms" OG-card strings are deliberately NOT managed here.
    # glossary_terms_floor is honest (the markers on glossary.html and
    # about.html use it), and the card's "300+" is still true as a floor.
    return [
        (r'(\d+)\+ resources', f'{res_floor}+ resources'),
        (r'"(\d+)\+ Cloud Security Resources"', f'"{res_floor}+ Cloud Security Resources"'),
        (r'(\d+) Weekly Cloud Security Recaps', f'{meetings} Weekly Cloud Security Recaps'),
        (r'(\d+) meetings searchable', f'{meetings} meetings searchable'),
        # breach-lessons.html
        (r'Lessons From \d+ Cloud Breaches', f'Lessons From {breaches} Cloud Breaches'),
        (r'\d+ cloud breach kill chains, boiled down', f'{breaches} cloud breach kill chains, boiled down'),
        # news.html and rss.html
        (r'from \d+ independent sources', f'from {feeds} independent sources'),
        # vendor-landscape.html
        (r'\d+\+ vendors across \d+ categories',
         f'{vendors_floor}+ vendors across {vendor_categories} categories'),
    ]


def sync_og(counts: dict, apply: bool) -> tuple[bool, list[str]]:
    path = REPO / "tools" / "generate_og_images.py"
    text = path.read_text(encoding="utf-8")
    changed = []
    for pat, rep in og_rules(counts):
        new = re.sub(pat, rep, text)
        if new != text:
            changed.append(rep)
            text = new
    if changed and apply:
        path.write_text(text, encoding="utf-8")
    return bool(changed), changed


# ---------------------------------------------------- cloud-security-reading-list
# `[^>]*` after the class is load-bearing: a card may carry data-icon,
# data-tooltip or data-no-preview, and pinning the pattern to the bare
# `<div class="resource-card">` silently drops those cards from the ItemList
# below rather than failing. A shrinking count is not an error anyone sees.
READING_ITEM_RE = re.compile(r'<div class="resource-card"[^>]*>\s*<h3>\s*<a\s+[^>]*?href="([^"]+)"[^>]*>(.*?)</a>',
                             re.DOTALL)


def reading_list_items(html: str) -> list[tuple[str, str]]:
    """Ordered (url, name) for every reading-list card, deduped by URL."""
    seen: set[str] = set()
    out: list[tuple[str, str]] = []
    for url, raw in READING_ITEM_RE.findall(html):
        name = html_lib.unescape(re.sub(r"<[^>]+>", "", raw).strip())
        if url not in seen:
            seen.add(url)
            out.append((url, name))
    return out


def rebuild_reading_list(html: str) -> str:
    """Regenerate the reading-list ItemList so it enumerates every item card."""
    items = reading_list_items(html)
    entries = ",\n".join(
        f'        {{ "@type": "ListItem", "position": {i}, '
        f"\"name\": {json_for_script(n, ensure_ascii=False)}, "
        f"\"url\": {json_for_script(u, ensure_ascii=False)} }}"
        for i, (u, n) in enumerate(items, start=1)
    )
    block = (
        '<script type="application/ld+json">\n'
        "    {\n"
        '      "@context": "https://schema.org",\n'
        '      "@type": "ItemList",\n'
        '      "name": "Cloud Security Reading List",\n'
        '      "description": "Books, newsletters, blogs, podcasts, and people to follow that CSOH members read.",\n'
        '      "itemListOrder": "https://schema.org/ItemListOrderAscending",\n'
        f'      "numberOfItems": {len(items)},\n'
        '      "itemListElement": [\n'
        f"{entries}\n"
        "      ]\n"
        "    }\n"
        "    </script>"
    )
    for m in LDJSON_RE.finditer(html):
        try:
            obj = json.loads(m.group(1))
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and obj.get("@type") == "ItemList":
            return html.replace(m.group(0), block, 1)
    return html


# ------------------------------------------------------- prose counts via markers
# Prose counts are wrapped in HTML-comment sentinels so the tool can rewrite the
# number without touching surrounding text, e.g.
#     <!--count:resources_floor-->380+<!--/count--> curated resources
# The comment is invisible in rendered HTML and on GitHub-rendered Markdown.
MARKER_RE = re.compile(r"<!--count:([a-z0-9_]+)-->(.*?)<!--/count-->", re.DOTALL)


def display_values(counts: dict) -> dict:
    return {
        "resources_floor": f"{floor10(counts['resources'])}+",
        "resources": str(counts["resources"]),
        "meetings": str(counts["meetings"]),
        "meetings_floor": f"{floor10(counts['meetings'])}+",
        "breaches": str(counts["breaches"]),
        **{f"review_chains_{key}": str(n) for key, n in counts["review_chains"].items()},
        "howto_guides": str(counts["howto_guides"]),
        "decks": str(counts["decks"]),
        "feeds": str(counts["feeds"]),
        "ctfs": str(counts["ctfs"]),
        "ctfs_floor": f"{floor10(counts['ctfs'])}+",
        "conferences": str(counts["conferences"]),
        "chat_links_floor": f"{floor10(counts['chat_links'])}+",
        "glossary_terms": str(counts["glossary_terms"]),
        "glossary_terms_floor": f"{floor10(counts['glossary_terms'])}+",
        "long_form_floor": f"{floor10(counts['long_form'])}+",
        "vendors": str(counts["vendors"]),
        "vendors_floor": f"{floor10(counts['vendors'])}+",
        "vendor_categories": str(counts["vendor_categories"]),
        "og_images": str(counts["og_images"]),
        "resource_categories": str(counts["resource_categories"]),
        **{f"cat_{alias}_floor": f"{floor10(counts['cards_per_category'].get(cid, 0))}+"
           for cid, alias in CATEGORY_ALIASES.items()},
        # Exact counts too: a category card on the hub says "81 resources", where
        # a floored "80+" would be oddly coy about a number we know precisely.
        **{f"cat_{alias}": str(counts['cards_per_category'].get(cid, 0))
           for cid, alias in CATEGORY_ALIASES.items()},
        "workflows": str(counts["workflows"]),
        "session_digests": str(counts["session_digests"]),
        "sitemap_urls": str(counts["sitemap_urls"]),
        "news_banners": str(counts["news_banners"]),
        "faq_pages": str(counts["faq_pages"]),
        "author_card_pages": str(counts["author_card_pages"]),
        "schema_types": str(counts["schema_types"]),
        "schema_types_floor": f"{floor5(counts['schema_types'])}+",
    }


def sync_markers(text: str, disp: dict) -> str:
    def repl(m):
        key = m.group(1)
        if key not in disp:
            return m.group(0)
        return f"<!--count:{key}-->{disp[key]}<!--/count-->"
    return MARKER_RE.sub(repl, text)


# Count phrases that live where a marker comment cannot: inside `content="..."`
# attributes (meta / Open Graph) and inside JSON-LD, where an HTML comment would
# render as literal text or break the JSON. Same idea as the llms.txt rules, but
# applied to HTML. Patterns are deliberately narrow so they only ever rewrite a
# resource count that is already spelled out as "<number>+ <phrase>".
HTML_PROSE_RULES = [
    (r"\d+\+ curated resources", "{resources_floor} curated resources"),
    (r"\d+\+ curated cloud security resources", "{resources_floor} curated cloud security resources"),
    (r"\d+\+ entry Resources Directory", "{resources_floor} entry Resources Directory"),
    (r"broad catalog \(\d+\+\)", "broad catalog ({resources_floor})"),
    (r"\d+\+ links, no affiliate codes", "{resources_floor} links, no affiliate codes"),
    # faq.html mirrors its visible answers into an FAQPage JSON-LD block, where an
    # HTML comment would be literal text inside the JSON string. The visible copy
    # of this sentence carries a <!--count:feeds--> marker; this rule keeps the
    # schema copy in step with it.
    (r"\d+ trusted RSS feeds", "{feeds} trusted RSS feeds"),
    (r"aggregated from our \d+ sources", "aggregated from our {feeds} sources"),
    # rss.html's <title> names the source count; its visible copy carries a
    # <!--count:feeds--> marker, which cannot sit inside <title>.
    (r"RSS Feed - \d+ Curated Sources", "RSS Feed - {feeds} Curated Sources"),
    # glossary.html states its own size where a marker cannot sit: the <title>,
    # three content="..." descriptions, the search box's placeholder attribute,
    # and the no-JS starting value of its "N terms shown" counter. The chart on
    # the same page carries a <!--count:glossary_terms_floor--> marker. Without
    # these rules the body and the snippet a search engine shows would state
    # different sizes. Each pattern is pinned to its neighbouring words so it
    # cannot rewrite another page's "N+ terms".
    (r"Cloud Security Glossary: \d+\+ Terms in Plain English",
     "Cloud Security Glossary: {glossary_terms_floor} Terms in Plain English"),
    (r"zero trust, SBOM and \d+\+ more terms, searchable",
     "zero trust, SBOM and {glossary_terms_floor} more terms, searchable"),
    (r"glossary of cloud security terms - \d+\+ definitions covering",
     "glossary of cloud security terms - {glossary_terms_floor} definitions covering"),
    (r'placeholder="Search \d+\+ terms - try', 'placeholder="Search {glossary_terms_floor} terms - try'),
    (r'<span id="visibleTerms">\d+</span>', '<span id="visibleTerms">{glossary_terms}</span>'),
    # breach-lessons.html names the breach count in five places that share one
    # phrase: its <title>, og:title, twitter:title, the JSON-LD headline and its
    # <h1>. A marker comment cannot sit in <title> (RCDATA renders it as literal
    # text) and would break the JSON, so one narrow rule owns all five at once.
    (r"Lessons From \d+ Cloud Breaches", "Lessons From {breaches} Cloud Breaches"),
    # The same page states the count in six more places a marker cannot reach:
    # three content="..." descriptions, the JSON-LD Article description, and the
    # two FAQPage answer strings. Its *visible* uses carry ordinary markers
    # instead, which is why these patterns cannot match them: a marker splits
    # the text with comments, so "Across these <!--...-->46<!--/...--> kill
    # chains" is not "Across these 46 kill chains". Keep it that way: one site,
    # one owner. check_faq_jsonld_parity strips comments before comparing, so
    # the marker in a visible answer stays invisible to that gate.
    (r"\d+ cloud breach kill chains, boiled down", "{breaches} cloud breach kill chains, boiled down"),
    (r"Across these \d+ kill chains", "Across these {breaches} kill chains"),
    (r"turns \d+ stories into a short", "turns {breaches} stories into a short"),
]


# The rules above are global: each pattern is pinned to wording unique enough
# that it can only match the page it was written for. The eight
# resources-<category>.html pages break that assumption. Every one of them
# states its own card count in a sentence that is word-for-word identical
# across all eight, three times over (meta description, og:description,
# twitter:description), inside content="..." attributes where a marker cannot
# sit. No global pattern can tell which category it is looking at, so these
# rules are keyed by filename.
#
# Without them the descriptions drift while the hub stays right, because
# resources.html states the same eight numbers in ordinary markers. The stale
# number is then the one a searcher reads in a result snippet, and nothing
# else reports it: the SEO audit checks a description's length and whether
# another page repeats it, never the numbers in it, and --check only knows
# the counts it has a rule for.
#
# Built from CATEGORY_ALIASES rather than written out, so a new category cannot
# be added without its description coming along. Entries whose description
# carries no count (github-projects, newsletters today) simply never match,
# and start being owned the day someone adds one.
HTML_PAGE_PROSE_RULES = {
    f"resources-{cid}.html": [
        (r"\d+ curated resources",
         f"{{cat_{alias}}} curated resources"),
    ]
    for cid, alias in CATEGORY_ALIASES.items()
}


def sync_html_prose(text: str, disp: dict, name: str = "") -> str:
    for pat, rep in HTML_PROSE_RULES:
        text = re.sub(pat, rep.format(**disp), text)
    for pat, rep in HTML_PAGE_PROSE_RULES.get(name, []):
        text = re.sub(pat, rep.format(**disp), text)
    return text


# A count marker cannot go where an HTML comment would show or change
# something: inside a code fence, which renders its contents verbatim, or in a
# heading, where it would change the anchor GitHub derives. Numbers in those
# places are owned from here by narrow regexes anchored to the words around
# them. Prefer a marker everywhere else.
MD_PROSE_RULES = [
    # A heading, where a marker would change GitHub's anchor for it.
    (r"## News Sources \(\d+ feeds\)", "## News Sources ({feeds} feeds)"),
    # The project tree in README.md is a code fence, which shows a marker as
    # literal text. Each pattern is anchored to the words of one tree comment,
    # so rewording that comment means rewording its rule.
    (r"# \d+\+ cloud-security vendors across \d+ categories",
     "# {vendors_floor} cloud-security vendors across {vendor_categories} categories"),
    (r"# \d+ cloud security terms with live search",
     "# {glossary_terms} cloud security terms with live search"),
    (r"cloud CTF directory \(\d+ challenges\)",
     "cloud CTF directory ({ctfs} challenges)"),
    (r"root causes across the \d+ chains",
     "root causes across the {breaches} chains"),
    (r"recaps \(\d+ entries, topic-by-topic\)",
     "recaps ({meetings} entries, topic-by-topic)"),
    (r"# \d+ per-breach kill chain pages",
     "# {breaches} per-breach kill chain pages"),
    (r"# \d+ per-meeting recap pages",
     "# {meetings} per-meeting recap pages"),
    (r"# \d+ how-to guides", "# {howto_guides} how-to guides"),
    (r"\(\d+ RSS feeds, runs every 3 hours\)",
     "({feeds} RSS feeds, runs every 3 hours)"),
    (r"# \d+ CI/CD workflows", "# {workflows} CI/CD workflows"),
]


def sync_md_prose(text: str, disp: dict) -> str:
    for pat, rep in MD_PROSE_RULES:
        text = re.sub(pat, rep.format(**disp), text)
    return text


def sync_llms(disp: dict, apply: bool) -> tuple[bool, list[str]]:
    """llms.txt is plain text (HTML comments would show), so update its known
    count phrases with targeted regexes instead of markers."""
    path = REPO / "llms.txt"
    text = path.read_text(encoding="utf-8")
    rules = [
        (r"\d+\+ curated resources", f"{disp['resources_floor']} curated resources"),
        (r"\d+\+ curated tools", f"{disp['resources_floor']} curated tools"),
        (r"\d+\+ weekly sessions", f"{disp['meetings_floor']} weekly sessions"),
        (r"\d+ independent sources", f"{disp['feeds']} independent sources"),
        (r"\d+\+ terms in plain English", f"{disp['glossary_terms_floor']} terms in plain English"),
        (r"Lessons From \d+ Cloud Breaches", f"Lessons From {disp['breaches']} Cloud Breaches"),
    ]
    changed = []
    for pat, rep in rules:
        new = re.sub(pat, rep, text)
        if new != text:
            changed.append(rep)
            text = new
    if changed and apply:
        path.write_text(text, encoding="utf-8")
    return bool(changed), changed


# ------------------------------------------------------------------------- counts
def feeds_count() -> int:
    """Number of FEEDS entries in update_news.py (the news source list)."""
    text = (REPO / "update_news.py").read_text(encoding="utf-8")
    m = re.search(r"FEEDS\s*=\s*\[(.*?)\n\]", text, re.DOTALL)
    if not m:
        return 0
    return len(re.findall(r'"url"\s*:', m.group(1)))


def card_count(page: str) -> int:
    """Number of entry cards on a directory page.

    ctfs.html and conferences.html are flat lists of `.resource-card` entries,
    and each page's JSON-LD numberOfItems already tracks that same figure, so
    counting the cards keeps the prose and the structured data on one source.
    """
    text = (REPO / page).read_text(encoding="utf-8")
    return len(re.findall(r'class="resource-card"', text))


def chat_links() -> int:
    """Number of distinct URLs the cards on chat-resources.html link to.

    A link shared in two sessions has a card for each and counts once, and a
    card that has no link counts for nothing. The figure is how many different
    places the page sends a reader, which is what "links shared" promises.
    """
    text = (REPO / "chat-resources.html").read_text(encoding="utf-8")
    hrefs = set()
    for tag in re.findall(r'<a\b[^>]*\bclass="[^"]*\bcard-link\b[^"]*"[^>]*>', text):
        href = re.search(r'\bhref="([^"]+)"', tag)
        if href:
            hrefs.add(href.group(1))
    return len(hrefs)


def long_form_count() -> int:
    """Root-level guide pages substantial enough to call long-form.

    "Long-form" is defined here rather than asserted in prose: a root page that
    is not a utility page and carries at least 1,500 words of body copy. Nav,
    footer, script, and style blocks are stripped first so chrome does not
    inflate the count.
    """
    utility = {
        "403.html", "404.html", "search.html", "rss.html", "present.html",
        "google66d489593949bd4c.html",
    }
    total = 0
    for path in REPO.glob("*.html"):
        if path.name in utility:
            continue
        text = path.read_text(encoding="utf-8")
        body = re.sub(r"(?s)<(script|style|head|nav|footer).*?</\1>", "", text)
        if len(re.sub(r"<[^>]+>", " ", body).split()) >= 1500:
            total += 1
    return total


def category_page(cid: str) -> Path:
    """The page that holds one category's cards.

    resources.html is a hub, so anything counting cards must read the
    category pages - counting <h2> on the hub would return its two layout
    headings.
    """
    return REPO / f"resources-{cid}.html"


def present_category_pages() -> list[str]:
    """Category ids whose page exists, in CATEGORY_META order."""
    return [cid for cid in CATEGORY_META if category_page(cid).exists()]


def all_category_html() -> str:
    """Every category page concatenated, for site-wide dedupe by URL."""
    return "\n".join(category_page(cid).read_text(encoding="utf-8")
                     for cid in present_category_pages())


def resource_categories() -> int:
    """How many resource categories the site publishes."""
    return len(present_category_pages())


def cards_per_category() -> dict:
    """Resource cards on each category page (resources-<category>.html).

    Counted per page rather than deduped site-wide: these figures describe
    what a reader sees on one page, and a number of entries are filed under
    two categories, so the per-category totals sum to more than `resources`.
    Both are correct: they answer different questions.
    """
    out = {}
    for cid in present_category_pages():
        text = category_page(cid).read_text(encoding="utf-8")
        out[cid] = len(re.findall(r'"resource-card"', text))
    return out


# Breach year reviews, keyed by the suffix of their count marker
# (<!--count:review_chains_2026-->). The key is a name, not a slug, so the
# markers survive a review page being renamed; only the path here changes.
YEAR_REVIEWS = {
    "2026": "cloud-breach-year-in-review-2026.html",
    "2025": "cloud-breach-year-in-review-2025.html",
    "2024": "cloud-breach-year-in-review-2024.html",
    "2023": "cloud-breach-year-in-review-2023.html",
    "2021_2022": "cloud-breach-year-in-review-2021-2022.html",
}


def review_chains() -> dict:
    """Kill chains each year review covers: distinct breaches/ pages its table links.

    Every review lists its chains in one table. Counting that table's distinct
    breach links, rather than its rows or every breach link on the page, lets
    two pages that share a row both count, and keeps out an earlier-year
    incident the prose cites for comparison. A review with no table, or more
    than one, raises rather than guessing which one holds the chains.
    """
    out = {}
    for key, page in YEAR_REVIEWS.items():
        text = (REPO / page).read_text(encoding="utf-8")
        tables = re.findall(r"<table\b.*?</table>", text, re.DOTALL)
        if len(tables) != 1:
            raise SystemExit(f"{page}: expected one chain table, found {len(tables)}")
        # A chain counts once whether the table links its technical page or
        # its beginner version (tools/sync_beginner_links.py), or both.
        out[key] = len(set(re.findall(r'href="(?:\.\./)?breaches/(?:beginner/)?([^"#?/]+)', tables[0])))
    return out


def session_digests() -> int:
    """Per-topic session digests: what-practitioners-think-about-*.html.

    The hub page `what-practitioners-think.html` is the index, not a digest,
    so the `-about-` infix is what distinguishes them.
    """
    return len(list(REPO.glob("what-practitioners-think-about-*.html")))


def deck_count() -> int:
    """Published slide decks we build: how-to, breach, topic and beginner decks.

    Each family records its published decks in a `published.json` keyed by
    slug, written by that family's `build_*_decks.py --record`. An outline
    with no entry there has no deck a reader can open, so it is not counted.
    Speaker decks embedded on presentations.html are someone else's work and
    are not counted either.
    """
    decks = REPO / "tools" / "decks"
    return sum(len(json.loads((decks / sub / "published.json").read_text(encoding="utf-8")))
               for sub in ("", "breaches", "topics", "beginner"))


def workflow_count() -> int:
    """GitHub Actions workflow files.

    `.github/workflows/` also holds `*_README.md` docs, so glob the extension
    rather than the directory.
    """
    return len(list((REPO / ".github" / "workflows").glob("*.yml")))


def sitemap_urls() -> int:
    """Number of <loc> entries in sitemap.xml."""
    text = (REPO / "sitemap.xml").read_text(encoding="utf-8")
    return len(re.findall(r"<loc>", text))


def news_banners() -> int:
    """Source banners under img/news-banners/.

    Counts the JPGs only. Every banner also ships a `.webp` sibling served via
    `<picture>`, so counting both would double the figure.
    """
    return len(list((REPO / "img" / "news-banners").glob("*.jpg")))


def pages_matching(pattern: str) -> int:
    """Published pages whose source matches `pattern`.

    Uses the same page set as the marker sync itself (html_files(), which is
    every page site_pages() returns), so a count and the pages it describes
    can never disagree about what "a page on the site" means.
    """
    rx = re.compile(pattern)
    return sum(1 for f in html_files() if rx.search(f.read_text(encoding="utf-8")))


def schema_types() -> int:
    """Distinct schema.org @type values used across the site.

    Counts types, not occurrences: `Organization` appearing on 200 pages is one
    type. Nested types inside a graph (ImageObject, ListItem, Person...) count,
    because they are what a consumer actually parses.
    """
    seen: set[str] = set()
    for f in html_files():
        text = f.read_text(encoding="utf-8")
        seen.update(re.findall(r'"@type"\s*:\s*"([A-Za-z]+)"', text))
    return len(seen)


# Sections of vendor-landscape.html that are front or back matter rather than a
# vendor category. Everything else between the first and last category is one.
VENDOR_NON_CATEGORIES = {
    "On this page", "How to use this page", "The category map",
    "Acquisition watch", "How to evaluate a vendor", "Caveats", "Where next",
}


def vendor_landscape() -> tuple[int, int]:
    """(unique vendors, categories) on vendor-landscape.html.

    Unlike every other directory page here, the vendor landscape has no card
    markup to count - it is `<h2>` category sections holding
    `<li><strong>Name</strong> - blurb</li>` entries, counted here.

    Two subtleties, both of which inflate the number if ignored:

      * Some vendors are listed under more than one category (Wiz, Aqua,
        Chainguard, GitHub Advanced Security...). "N vendors" means companies,
        so the unique count is what we report.
      * Each category also opens with sentence-shaped `<li><strong>...</strong>`
        caveats ("The categories aren't clean."). They are excluded by the
        trailing period, which a vendor name never has.
    """
    text = (REPO / "vendor-landscape.html").read_text(encoding="utf-8")
    body = re.sub(r"(?s)<(script|style|head|nav|footer).*?</\1>", "", text)
    chunks = re.split(r"(<h2[^>]*>.*?</h2>)", body, flags=re.DOTALL)
    names: set[str] = set()
    categories = 0
    for i in range(1, len(chunks), 2):
        title = re.sub(r"<[^>]+>", "", chunks[i]).strip()
        title = title.replace("&amp;", "&")
        if any(title.startswith(n.replace("&amp;", "&")) for n in VENDOR_NON_CATEGORIES):
            continue
        categories += 1
        section = chunks[i + 1] if i + 1 < len(chunks) else ""
        for raw in re.findall(r"<li>\s*<strong>(.*?)</strong>", section, re.DOTALL):
            name = re.sub(r"<[^>]+>", "", raw).strip()
            if name and not name.endswith("."):
                names.add(name)
    return len(names), categories


def canonical_counts() -> dict:
    gloss = (REPO / "glossary.html").read_text(encoding="utf-8")
    return {
        "resources": len(unique_resources(all_category_html())),
        "meetings": len(list((REPO / "meetings").glob("*.html"))),
        "breaches": len(list((REPO / "breaches").glob("*.html"))),
        "review_chains": review_chains(),
        "howto_guides": len(list((REPO / "howto").glob("*.html"))),
        "decks": deck_count(),
        "feeds": feeds_count(),
        "glossary_terms": len(re.findall(r'id="term-[a-z0-9-]+"', gloss)),
        "ctfs": card_count("ctfs.html"),
        "conferences": card_count("conferences.html"),
        "chat_links": chat_links(),
        "long_form": long_form_count(),
        "vendors": vendor_landscape()[0],
        "vendor_categories": vendor_landscape()[1],
        "og_images": len(list((REPO / "img" / "og").rglob("*.jpg"))),
        "resource_categories": resource_categories(),
        "cards_per_category": cards_per_category(),
        "workflows": workflow_count(),
        "session_digests": session_digests(),
        "sitemap_urls": sitemap_urls(),
        "news_banners": news_banners(),
        "faq_pages": pages_matching(r'"@type"\s*:\s*"FAQPage"'),
        "author_card_pages": pages_matching(r"About the author"),
        "schema_types": schema_types(),
    }


def html_files() -> list[Path]:
    # Every page, from the shared list. A list of directory names kept here
    # would leave a new directory's pages uncounted, and a count marker
    # placed on one of them would never be synced.
    return site_pages()


def md_files() -> list[Path]:
    return sorted(list(REPO.glob("*.md")) + list((REPO / "tools").glob("*.md")))


# Pages whose ItemList structured data is regenerated wholesale from the cards.
MANAGED = {
    "resources.html": rebuild_resources,
    "cloud-security-reading-list.html": rebuild_reading_list,
    # Each category page's ItemList is generated from its own cards. functools
    # .partial rather than a lambda in the loop, so each entry binds its own cid
    # instead of every entry closing over the last one.
    **{f"resources-{cid}.html": functools.partial(rebuild_category_page, cid)
       for cid in CATEGORY_META},
}


def main() -> int:
    ap = argparse.ArgumentParser(description="Keep site counts in sync with reality.")
    ap.add_argument("--check", action="store_true",
                    help="report drift and exit 1 without writing (for CI)")
    args = ap.parse_args()
    apply = not args.check

    counts = canonical_counts()
    disp = display_values(counts)
    print("Canonical counts:", ", ".join(f"{k}={v}" for k, v in counts.items()))

    drift = []

    # 1. HTML pages: regenerate managed ItemLists (or enforce the count
    #    invariant elsewhere), then refresh any <!--count:...--> prose markers.
    for f in html_files():
        txt = f.read_text(encoding="utf-8")
        new_txt = MANAGED[f.name](txt) if f.name in MANAGED else enforce_itemlist_invariant(txt)[0]
        new_txt = sync_markers(new_txt, disp)
        new_txt = sync_html_prose(new_txt, disp, f.name)
        if new_txt != txt:
            drift.append(str(f.relative_to(REPO)))
            if apply:
                f.write_text(new_txt, encoding="utf-8")

    # 2. Markdown docs: markers, plus regex rules for counts that sit inside a
    #    fenced code block, where a marker would render as literal text, or in
    #    a heading, where it would change the anchor.
    for f in md_files():
        txt = f.read_text(encoding="utf-8")
        new_txt = sync_markers(txt, disp)
        new_txt = sync_md_prose(new_txt, disp)
        if new_txt != txt:
            drift.append(str(f.relative_to(REPO)))
            if apply:
                f.write_text(new_txt, encoding="utf-8")

    # 3. llms.txt (plain text: regex, not markers).
    llms_changed, _ = sync_llms(disp, apply)
    if llms_changed:
        drift.append("llms.txt")

    # 4. OG-card subtitles.
    og_changed, og_notes = sync_og(counts, apply)
    if og_changed:
        drift.append("generate_og_images.py OG subtitles: " + "; ".join(og_notes))

    if not drift:
        print("All counts already in sync.")
        return 0

    verb = "Would update" if args.check else "Updated"
    print(f"\n{verb} {len(drift)} location(s):")
    for d in drift:
        print(f"  - {d}")
    if args.check:
        print("\nRun `python3 tools/sync_counts.py` to fix.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
