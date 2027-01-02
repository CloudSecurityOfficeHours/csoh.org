#!/usr/bin/env python3
"""Cross-link glossary terms across content pages.

For each content page, finds the first occurrence of each glossary term
and wraps it in <a class="glossary-link" href="glossary.html#term-...">.
A glossary term is a <dt> headword in glossary.html. The strings that link
to it (its keys) are worked out by tools/glossary_terms.py.

Which pages: the root pages named in TARGET_PAGES, plus every page that
SUBDIR_PATTERNS matches (breaches/, meetings/, howto/). The root pages in
DELIBERATELY_UNLINKED and the directories breaches/beginner/, homelab/ and
portfolio/ are left out on purpose; the comments beside those two lists say
why.

Run it by hand from the repo root. No workflow runs it:

    python3 tools/crosslink_pages.py

It takes no options and writes pages in place. A run rebuilds the links on
every target page and writes each page whose result differs, so after a
glossary edit its diff can reach pages that have nothing to do with the
change. To relink only some pages, call crosslink_page() on them (step 5 of
tools/CROSSLINK_GLOSSARY_README.md has the snippet). Afterwards run
tools/sync_glossary_usage.py: it rebuilds the glossary's "Used on N pages"
lists from the links written here, and validate-html.yml fails while the
two disagree.

Skip zones (no linking inside any of these):
  - existing <a>...</a> elements
  - <head>, <title>, <button>, <summary>
  - <code>, <pre>, <script>, <style>
  - <h1>-<h6>
  - <header>, <footer>, <nav>
  - <div>/<span>/<tspan> with class code-block, tag-example or no-glossary
  - deck lines: a <p>, or the <details> slide preview of a how-to or topic
    deck, carrying data-breach-deck, data-howto-deck or data-topic-deck, or
    the -hub-deck form of one (the deck strip on a hub page's card)
  - the attack map between the attack-map markers on a breach page
  - the kill chain lists that tools/sync_kill_chain_index.py writes, between
    the chain-index-* and kill-chains markers
  - HTML comments
  - HTML attribute values
  - JSON-LD blocks

Idempotent: existing <a class="glossary-link" href="glossary.html#..."> links
are stripped and rebuilt on every run, so changing the rules or adding
glossary terms is safe. A link added by hand in that shape does not survive
a run.

Per-page rules:
  - Only the first occurrence per page (across the whole body) is linked,
    to keep prose readable.
  - Keys in PAGE_DENYLIST (words that overlap with ordinary English) never
    link. crosslink_glossary.py uses the shorter BASE_DENYLIST;
    tools/glossary_terms.py holds both and says why they differ.
  - Acronyms and lowercase-led stylings (flAWS, eBPF) match only in their
    own case. Every other key matches in any case.
  - The glossary page itself is not processed (crosslink_glossary.py owns
    it).

tools/CROSSLINK_PAGES_README.md has the full rules and two checks to run
after editing glossary headwords.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from glossary_terms import (  # noqa: E402
    PAGE_DENYLIST as DENYLIST,
    derive_keys as _derive_keys,
    is_case_sensitive,
    slugify,
    key_regex,
    match_key,
)


def derive_keys(dt_inner_html: str) -> list[str]:
    """Page-prose keys for a <dt>: the shared parser, page denylist applied."""
    return _derive_keys(dt_inner_html, DENYLIST)


REPO_ROOT = Path(__file__).resolve().parent.parent
GLOSSARY_FILE = REPO_ROOT / "glossary.html"

# The root-level pages to cross-link. Root pages left out on purpose are in
# DELIBERATELY_UNLINKED below, each with its reason.
TARGET_PAGES = [
    "index.html",
    "resources.html",
    "resources-ctf-challenges.html",
    "resources-labs-training.html",
    "resources-security-tools.html",
    "resources-certifications.html",
    "resources-ai-security.html",
    "resources-job-search.html",
    "resources-newsletters.html",
    "resources-github-projects.html",
    "ctfs.html",
    "threat-research.html",
    "breach-timeline.html",
    "conferences.html",
    "meetings.html",
    "presentations.html",
    "sessions.html",
    "faq.html",
    "rss.html",
    "chat-resources.html",
    "what-is-cloud-security.html",
    "learning-path.html",
    "cloud-security-for-solo-builders.html",
    "cloud-security-best-practices.html",
    "shared-responsibility-model.html",
    "cspm-vs-cnapp.html",
    "cloud-security-certifications.html",
    "github-actions.html",
    "terraform.html",
    "version-control.html",
    "kevin-mitnick.html",
    "contribute.html",
    "contribute-resources.html",
    "code-of-conduct.html",
    "privacy.html",
    "security-policy.html",
    "about-shawn-nunley.html",
    # Discipline and topic reference pages
    "iam.html",
    "cloud-logging.html",
    "working-a-finding.html",
    "zero-trust.html",
    "network-security.html",
    "data-security.html",
    "vulnerability-management.html",
    "api-security.html",
    "saas-security.html",
    "backup-dr.html",
    "threat-modeling.html",
    "service-mesh-security.html",
    "detection-engineering.html",
    "incident-response.html",
    "cloud-pentesting.html",
    "grc.html",
    "compliance-frameworks.html",
    "ai-ml-security.html",
    "ai-learning.html",
    "landing-zones.html",
    "containers.html",
    "kubernetes.html",
    "serverless.html",
    "ci-cd.html",
    "cloud-soc.html",
    # Per-cloud SEO hubs
    "aws-security.html",
    "azure-security.html",
    "gcp-security.html",
    "cloud-security-comparison.html",
    # Vendor directory
    "vendor-landscape.html",
    # Behind-the-scenes
    "cloud-deployment.html",
    # Cloud security career and role pages
    "cloud-security-careers.html",
    "cloud-security-engineer.html",
    "cloud-security-architect.html",
    "cloud-security-appsec-engineer.html",
    "cloud-security-cnapp-analyst.html",
    "cloud-security-detection-engineer.html",
    "cloud-security-grc-engineer.html",
    "cloud-security-iam-architect.html",
    "cloud-security-incident-responder.html",
    "cloud-security-penetration-tester.html",
    "cloud-security-platform-engineer.html",
    "cloud-security-sales-engineer.html",
    "cloud-security-customer-success-engineer.html",
    # This script does not report a page that is missing from this list: the
    # page is never visited. The gate is tools/check_crosslink_coverage.py
    # (see the comment above DELIBERATELY_UNLINKED), so add each new
    # top-level page here or there.
    "mcp-security.html",
    "non-human-identity.html",
    "human-risk.html",
    "what-practitioners-think.html",
    "what-practitioners-think-about-ai-security.html",
    "what-practitioners-think-about-security-conferences.html",
    "what-practitioners-think-about-security-regulation.html",
    "what-practitioners-think-about-supply-chain-security.html",
    "what-practitioners-think-about-vulnerability-management.html",
    "what-practitioners-think-about-human-risk.html",
    "what-practitioners-think-about-identity.html",
    "about.html",
    "breach-lessons.html",
    "breaking-into-cloud-security.html",
    "what-breaking-into-cloud-security-really-takes.html",
    "cloud-breach-year-in-review.html",
    "cloud-breach-year-in-review-2021-2022.html",
    "cloud-breach-year-in-review-2023.html",
    "cloud-breach-year-in-review-2024.html",
    "cloud-breach-year-in-review-2025.html",
    "cloud-breach-year-in-review-2026.html",
    "cloud-security-degree-programs.html",
    "cloud-security-home-lab.html",
    "cloud-security-how-to.html",
    "cloud-security-interview-questions.html",
    "cloud-security-portfolio-projects.html",
    "cloud-security-reading-list.html",
    "cloud-security-resume-guide.html",
    "cnapp-to-ai-app.html",
    "cnapp-vs-xdr.html",
    "cspm-vs-cwpp.html",
    "community.html",
    "how-csoh-org-is-secured.html",
    "mentorship.html",
    "present.html",
    "breach-kill-chain-decks.html",
    "breach-kill-chain-index.html",
    "breach-kill-chain-data.html",
    "software-supply-chain.html",
    "cloud-security-metrics.html",
    "cloud-security-soc-analyst.html",
    "cloud-security-ai-security-engineer.html",
    "cloud-security-leader.html",
    "study-guide-ccsk.html",
    "study-guide-ccsp.html",
    "study-guide-aws-security-specialty.html",
    "study-guide-azure-security-engineer.html",
    "study-guide-google-cloud-security-engineer.html",
    "study-guide-cks.html",
    "speakers.html",
]

# Every other root-level page is out on purpose, so that a page missing from
# TARGET_PAGES is a decision rather than an oversight. To keep it that way,
# tools/check_crosslink_coverage.py fails if a root page is in neither list,
# or if either list names a page that is not at the repo root.
# validate-html.yml runs it on every pull request.
#
#   glossary.html                 crosslink_glossary.py owns it (intra-page links)
#   news.html                     rebuilt by update_news.py every 3h; links would be wiped
#   search.html                   a JS search UI, ~40 words of prose
#   403.html / 404.html           error pages, no prose worth linking
#   google66d489593949bd4c.html   Search Console verification stub
#   countdown.html                stand-alone countdown clock, no prose
DELIBERATELY_UNLINKED = {
    # Navigational index, not a destination prose would name. The Learn menu
    # links to it in place of listing every subject page; it is reached from
    # that menu's "Browse every topic" row, from search, and from the "where
    # next" blocks on the pages it indexes. There is no natural sentence on
    # any page that wants an inline link to "topics", and inserting one would
    # compete with the specific topic link that sentence should carry.
    "topics.html",
    # Rendered from the Google Calendar feed by tools/sync_calendar.py on
    # every refresh. Links stamped into the cards would be overwritten by
    # the next run, and the hand-written prose is about subscribing, not
    # about a term.
    "calendar.html",
    # A stand-alone countdown clock with no prose and no links in or out, by
    # design: it is meant to be opened on its own (a screen in a room, a
    # browser tab before the session), not reached from the site.
    "countdown.html",
    "glossary.html",
    "news.html",
    # About the site itself, in plain words that need no glossary.
    "how-we-research.html",
    "accessibility.html",
    # Lists written by tools/sync_whats_new.py and tools/sync_news_archive.py,
    # with a paragraph of prose about how to use each.
    "whats-new.html",
    "news-archive.html",
    "search.html",
    "403.html",
    "404.html",
    "google66d489593949bd4c.html",
}

# Subdirectory pages (per-breach, per-meeting) are auto-discovered rather
# than listed individually - there are ~100 meeting pages and the set
# grows as new sessions get added. The how-to guides in howto/ are found the
# same way. Each pattern is a glob from the repo root, and `*` does not cross
# a `/`, so "breaches/*.html" does not reach breaches/beginner/. A page in a
# subdirectory needs a "../" prefix to reach glossary.html;
# _glossary_prefix_for() below works it out from the page's depth.
#
# breaches/beginner/ is left out on purpose. A beginner page links each term
# by hand at the place it defines the term (its idea cards and "New words in
# this step" boxes). This script strips every glossary link on a page it
# visits and re-links first occurrences, which would move those links off
# the definitions and into the surrounding prose.
#
# homelab/ and portfolio/ are left out on purpose too (CLAUDE.md, "A new
# page subdirectory has to be registered in several places"), so their pages
# carry no generated glossary links. A new page directory is cross-linked
# only once a pattern for it is added here: nothing reports a directory this
# list does not name.
SUBDIR_PATTERNS = [
    "breaches/*.html",
    "meetings/*.html",
    "howto/*.html",
]

SKIP_BLOCK_TAGS = (
    # Skip the entire <head> - <title>, <meta>, JSON-LD <script>, OG tags etc.
    # never contain user-visible prose and must not have <a> tags inserted.
    # (Without this, text inside <title> and <meta description> gets linked.)
    "head",
    "header",
    "footer",
    "nav",
    "script",
    "style",
    "code",
    "pre",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    # An <a> inside a <button> is invalid HTML; skip button content entirely.
    "button",
    # A <summary> is itself a control, so it cannot hold a link.
    "summary",
    # <title> belongs to <head>, but defensive - in case <head> is malformed
    # or the linker is run on a fragment without <head>, still skip <title>.
    "title",
)

# The href prefix a root-level page uses. Nothing reads this constant:
# _glossary_prefix_for() below works out the prefix for every page, root or
# subdirectory (e.g. "../glossary.html#" under breaches/), from its depth.
GLOSSARY_LINK_HREF_PREFIX = "glossary.html#"


def _glossary_prefix_for(rel_path: str) -> str:
    """Return the right href prefix for glossary cross-links, given the page's
    path relative to the repo root. A page at root uses 'glossary.html#...';
    a page in a one-level subdir like 'breaches/foo.html' needs
    '../glossary.html#...' so the link works from there."""
    depth = rel_path.count("/")
    return ("../" * depth) + "glossary.html#"


def _existing_link_pattern_for(prefix: str) -> re.Pattern[str]:
    """A pattern matching the glossary links that carry one given href
    prefix. Nothing in the repo calls it: unwrap_existing_links() strips
    links at any depth with a single pattern."""
    return re.compile(
        rf'<a\s+class="glossary-link"\s+href="{re.escape(prefix)}[^"]+">([^<]+)</a>',
        re.IGNORECASE,
    )


def load_glossary_terms() -> tuple[dict[str, str], list[str]]:
    """Parse glossary.html and return:
      - key_to_slug:   lowercased-key -> slug
      - original_keys: original-case spellings (for is_case_sensitive checks)

    A slug is the entry's anchor id (term-iam). A key that two entries derive
    goes to the <dt> that comes first in the file.
    """
    content = GLOSSARY_FILE.read_text(encoding="utf-8")
    key_to_slug: dict[str, str] = {}
    original_keys: list[str] = []
    pattern = re.compile(r"<dt(\s[^>]*)?>(.*?)</dt>", re.DOTALL)
    for m in pattern.finditer(content):
        attrs = m.group(1) or ""
        inner = m.group(2)
        keys = derive_keys(inner)
        if not keys:
            continue
        existing_id = re.search(r"\bid\s*=\s*[\"']([^\"']+)[\"']", attrs)
        slug = existing_id.group(1) if existing_id else slugify(keys[0])
        for k in keys:
            kl = k.lower()
            if kl and kl not in key_to_slug:
                key_to_slug[kl] = slug
                original_keys.append(k)
    return key_to_slug, original_keys


def build_term_regexes(keys: list[str]) -> list[tuple[re.Pattern[str], bool]]:
    """Returns (pattern, case_sensitive) pairs.

    Acronyms and lowercase-led stylings are matched case-sensitively, so 'cd'
    does not link to CD, 'Kev' to KEV, or 'flaws' to flAWS. Everything else is
    case-insensitive.
    """
    case_sensitive_keys = [k for k in keys if is_case_sensitive(k)]
    case_insensitive_keys = [k for k in keys if not is_case_sensitive(k)]

    patterns: list[tuple[re.Pattern[str], bool]] = []
    if case_sensitive_keys:
        sorted_keys = sorted(case_sensitive_keys, key=lambda k: -len(k))
        pieces = [key_regex(k) for k in sorted_keys]
        patterns.append((
            re.compile(r"(?<![A-Za-z0-9])(" + "|".join(pieces) + r")(?![A-Za-z0-9])"),
            True,
        ))
    if case_insensitive_keys:
        sorted_keys = sorted(case_insensitive_keys, key=lambda k: -len(k))
        pieces = [key_regex(k) for k in sorted_keys]
        patterns.append((
            re.compile(
                r"(?<![A-Za-z0-9])(" + "|".join(pieces) + r")(?![A-Za-z0-9])",
                flags=re.IGNORECASE,
            ),
            False,
        ))
    return patterns


def unwrap_existing_links(content: str) -> tuple[str, int]:
    """Strip every existing <a class="glossary-link"> so we can rebuild fresh.
    Matches any href ending in glossary.html#... (root-relative OR ../-relative
    for pages in subdirectories)."""
    pattern = re.compile(
        r'<a\s+class="glossary-link"\s+href="(?:\.\./)*glossary\.html#[^"]+">([^<]+)</a>',
        re.IGNORECASE,
    )
    removed = 0

    def replace(m: re.Match) -> str:
        nonlocal removed
        removed += 1
        return m.group(1)

    return pattern.sub(replace, content), removed


def mask_skip_zones(content: str) -> tuple[str, list[str]]:
    """Replace every protected region with a placeholder so the linker
    never touches it. Returns (masked, placeholders)."""
    placeholders: list[str] = []

    def stash(m: re.Match) -> str:
        placeholders.append(m.group(0))
        return f"\x00P{len(placeholders) - 1}\x00"

    # 1. HTML comments
    content = re.sub(r"<!--.*?-->", stash, content, flags=re.DOTALL)

    # 2. Every tag in SKIP_BLOCK_TAGS, with its contents (head, script,
    #    style, code, pre, headings, header, footer, nav, button,
    #    summary). DOTALL
    #    across multiple lines.
    for tag in SKIP_BLOCK_TAGS:
        content = re.sub(
            rf"<{tag}(\s[^>]*)?>.*?</{tag}>",
            stash,
            content,
            flags=re.DOTALL | re.IGNORECASE,
        )

    # 2b. Class-based skip zones. Copy-paste examples and code samples that
    #     are marked up as <div>/<span> (not <code>/<pre>) must never receive
    #     injected <a> markup, or contributors paste anchor tags into PRs.
    #     no-glossary marks a phrase whose words spell a glossary key in
    #     another sense ("IRS-CI", "a separate cloud run by ..."). A denylist
    #     entry would drop every page's link to that key; this drops one.
    #     <tspan> is the same mark inside an SVG <text>, where a <span>
    #     would end the SVG.
    for tag in ("div", "span", "tspan"):
        content = re.sub(
            rf'<{tag}\b[^>]*\bclass="[^"]*\b(?:code-block|tag-example|no-glossary)\b[^"]*"[^>]*>.*?</{tag}>',
            stash,
            content,
            flags=re.DOTALL | re.IGNORECASE,
        )

    # 2c. Deck lines: the line on a page that links to its slide deck.
    #     tools/build_breach_decks.py, build_howto_decks.py and
    #     build_topic_decks.py --stamp write each one whole, and their
    #     --check fails a page whose deck line is not exactly that text, so a
    #     glossary link inside one would fail CI. A deck line opens and closes
    #     on one line, so the match stops at the line's end: a line missing
    #     its </p> is left for --check to report rather than masking prose
    #     below it. The slide preview panel of a how-to or topic deck is a
    #     <details> deck line, and the deck strips on the topics.html,
    #     cloud-security-careers.html, cloud-security-how-to.html and
    #     breach-timeline.html cards are deck lines marked
    #     data-topic-hub-deck, data-howto-hub-deck and data-breach-hub-deck.
    #     (A beginner deck's own line, data-beginner-deck, sits on a
    #     breaches/beginner/ page, which this script never visits.)
    content = re.sub(
        r"<(p|details)\b[^>\n]*\bdata-(?:breach|howto|topic)(?:-hub)?-deck\b[^>\n]*>[^\n]*?</\1>",
        stash,
        content,
        flags=re.IGNORECASE,
    )

    # 3. Existing anchors anywhere
    content = re.sub(
        r"<a\b[^>]*>.*?</a>",
        stash,
        content,
        flags=re.DOTALL | re.IGNORECASE,
    )

    # 4. Any remaining HTML tag needs no mask. link_text_segments() copies
    #    every tag through unchanged and links only the text between tags,
    #    so attribute values are never touched.

    return content, placeholders


def unmask(content: str, placeholders: list[str]) -> str:
    """Restore placeholders. Must loop because masked regions can nest:
    a `<h3>` stashed first, then the `<a>` that wraps it stashed second,
    means the inner placeholder lives inside the outer placeholder's text
    and only surfaces after the outer one is restored. `re.sub` does one
    pass, so loop until no more substitutions happen."""

    def restore(m: re.Match) -> str:
        return placeholders[int(m.group(1))]

    pattern = re.compile(r"\x00P(\d+)\x00")
    while True:
        new_content = pattern.sub(restore, content)
        if new_content == content:
            return new_content
        content = new_content


def link_text_segments(
    content: str,
    patterns: list[tuple[re.Pattern[str], bool]],
    key_to_slug: dict[str, str],
    href_prefix: str = "glossary.html#",
) -> tuple[str, list[str]]:
    """Walk masked content, only inserting links in text-between-tags.
    Records which slugs got linked (one per slug max - first per page)."""
    out: list[str] = []
    cursor = 0
    linked_slugs: set[str] = set()
    linked_words: list[str] = []

    tag_re = re.compile(r"<[^>]+>")
    for tm in tag_re.finditer(content):
        if tm.start() > cursor:
            text_chunk = content[cursor : tm.start()]
            new_chunk = _link_chunk(
                text_chunk, patterns, key_to_slug, linked_slugs, linked_words, href_prefix
            )
            out.append(new_chunk)
        out.append(tm.group(0))
        cursor = tm.end()
    if cursor < len(content):
        out.append(
            _link_chunk(
                content[cursor:], patterns, key_to_slug, linked_slugs, linked_words, href_prefix
            )
        )
    return "".join(out), linked_words


def _link_chunk(
    text: str,
    patterns: list[tuple[re.Pattern[str], bool]],
    key_to_slug: dict[str, str],
    linked_slugs: set[str],
    linked_words: list[str],
    href_prefix: str = "glossary.html#",
) -> str:
    """Walk left-to-right. At each step take the EARLIEST match across all
    patterns and, among matches starting there, the LONGEST. Link it when its
    slug is unlinked; otherwise emit the whole matched span unchanged and skip
    past it. Claiming the full longest span (even when its slug is already
    linked) stops a shorter acronym from grabbing the leftover of a longer
    term: linking "SOC" out of an already-linked "SOC 2", or "IAM" out of
    "IAM Access Analyzer"."""
    if not text:
        return text
    out: list[str] = []
    cursor = 0
    while cursor < len(text):
        # 1) Earliest position any pattern matches at/after the cursor.
        earliest: int | None = None
        for pat, _case_sensitive in patterns:
            m = pat.search(text, cursor)
            if m and (earliest is None or m.start() < earliest):
                earliest = m.start()
        if earliest is None:
            out.append(text[cursor:])
            break

        # 2) Among matches anchored at `earliest`, take the longest.
        best: tuple[int, str] | None = None  # (end, word)
        for pat, _case_sensitive in patterns:
            m = pat.match(text, earliest)
            if m and (best is None or m.end() > best[0]):
                best = (m.end(), m.group(1))
        if best is None:
            out.append(text[cursor : earliest + 1])
            cursor = earliest + 1
            continue

        end, word = best
        # match_key: a span captured as "MITRE ATT&amp;CK" has to be
        # unescaped before it will find its slug. The link text keeps the
        # original spelling; only the lookup is normalised.
        slug = key_to_slug.get(match_key(word).lower())
        out.append(text[cursor:earliest])
        if slug and slug not in linked_slugs:
            out.append(
                f'<a class="glossary-link" href="{href_prefix}{slug}">{word}</a>'
            )
            linked_slugs.add(slug)
            linked_words.append(word)
        else:
            out.append(text[earliest:end])
        cursor = end
    return "".join(out)


# The attack map on a technical breach page. tools/sync_attack_maps.py copies
# it from the beginner page, which this script never visits, and its --check
# fails when the copy differs. So the region is held out whole before any
# link is stripped: neither a new glossary link nor the removal of one the
# beginner page wrote reaches it.
#
# The kill chain lists that tools/sync_kill_chain_index.py writes are held out
# the same way: its --check compares the page with what it would write, and a
# glossary link added inside would make every run differ.
HELD_RE = re.compile(
    r"<!-- attack-map -->.*?<!-- /attack-map -->"
    r"|<!-- (kill-chains|chain-index-[a-z]+):start -->.*?<!-- \1:end -->",
    re.DOTALL,
)


def crosslink_text(
    raw: str,
    rel_path: str,
    patterns: list[tuple[re.Pattern[str], bool]],
    key_to_slug: dict[str, str],
) -> tuple[str, int, list[str]]:
    """The page with its glossary links rebuilt, the number of links
    stripped, and the words linked. rel_path is the page's path from the
    repo root, which sets the glossary href prefix."""
    held: list[str] = []

    def hold(m: re.Match) -> str:
        held.append(m.group(0))
        return f"\x00M{len(held) - 1}\x00"

    # Compute the right glossary href prefix for this page based on how many
    # directories deep it sits relative to the repo root. A subdir page like
    # breaches/capital-one.html needs "../glossary.html#..." so the link
    # actually resolves.
    href_prefix = _glossary_prefix_for(rel_path)
    cleaned, removed = unwrap_existing_links(HELD_RE.sub(hold, raw))
    masked, placeholders = mask_skip_zones(cleaned)
    linked, linked_words = link_text_segments(masked, patterns, key_to_slug, href_prefix)
    final = re.sub(r"\x00M(\d+)\x00", lambda m: held[int(m.group(1))], unmask(linked, placeholders))
    return final, removed, linked_words


# Rebuild the glossary links on one page, writing the file only when the
# result differs. `path` is an absolute path under REPO_ROOT; `patterns` and
# `key_to_slug` come from build_term_regexes() and load_glossary_terms().
# Every glossary link on the page is rebuilt, not only the link to one term.
# Returns the file name, the number of links stripped and written, the words
# linked, and whether the file changed. main() calls this for every target
# page; call it directly to relink a few pages and leave the rest of the
# site alone.
def crosslink_page(
    path: Path,
    patterns: list[tuple[re.Pattern[str], bool]],
    key_to_slug: dict[str, str],
) -> dict:
    raw = path.read_text(encoding="utf-8")
    rel_path = str(path.relative_to(REPO_ROOT))
    final, removed, linked_words = crosslink_text(raw, rel_path, patterns, key_to_slug)
    if final != raw:
        path.write_text(final, encoding="utf-8")
    return {
        "file": path.name,
        "stripped": removed,
        "linked": len(linked_words),
        "words": linked_words,
        "changed": final != raw,
    }


def main(argv: list[str] | None = None) -> int:
    # It takes no options, so any argument (a typo, --self-test, --dry-run)
    # is a usage error before a page is read, and --help prints usage.
    argparse.ArgumentParser(
        description="Rebuild glossary links on every target page. Takes no options: run it bare, "
        "then review the diff, which touches every target page.",
    ).parse_args(argv)
    if not GLOSSARY_FILE.exists():
        print(f"glossary not found: {GLOSSARY_FILE}", file=sys.stderr)
        return 1

    key_to_slug, original_keys = load_glossary_terms()
    if not key_to_slug:
        print("No glossary terms found.", file=sys.stderr)
        return 1
    print(
        f"Loaded {len({v for v in key_to_slug.values()})} unique glossary terms "
        f"({len(key_to_slug)} aliases)."
    )

    patterns = build_term_regexes(original_keys)

    # Combine the explicit TARGET_PAGES list with the subdirectory pages
    # that SUBDIR_PATTERNS discovers. Sort discovered pages for stable
    # ordering across runs.
    import glob as _glob
    all_targets = list(TARGET_PAGES)
    for pattern in SUBDIR_PATTERNS:
        for path in sorted(_glob.glob(str(REPO_ROOT / pattern))):
            rel = str(Path(path).relative_to(REPO_ROOT))
            all_targets.append(rel)

    total_linked = 0
    total_pages_changed = 0
    for name in all_targets:
        page = REPO_ROOT / name
        if not page.exists():
            print(f"  - skip (missing): {name}")
            continue
        result = crosslink_page(page, patterns, key_to_slug)
        marker = "✓" if result["changed"] else " "
        print(
            f"  {marker} {result['file']}: stripped {result['stripped']}, "
            f"linked {result['linked']}"
            + (f" ({', '.join(result['words'])})" if result["words"] else "")
        )
        total_linked += result["linked"]
        if result["changed"]:
            total_pages_changed += 1

    print(
        f"\nDone. Linked {total_linked} term mentions across "
        f"{total_pages_changed} pages."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
