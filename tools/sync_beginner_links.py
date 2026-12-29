#!/usr/bin/env python3
"""
Point the breach hub pages at each kill chain's beginner version.

A kill chain (one breach told step by step) has a technical page,
breaches/<slug>.html, and once someone writes it a beginner page,
breaches/beginner/<slug>.html, the same chain retold for newcomers. The
beginner page is the default: wherever a hub page links a kill chain that has
one, the link opens the beginner page, and the technical page is one click
away from its "Reading level" switch. The hub pages are:

    breach-timeline.html
    breach-lessons.html
    threat-research.html
    breach-kill-chain-decks.html (outside its generated deck list)
    cloud-breach-year-in-review-*.html (every year page)

On each, every <a> whose href is breaches/<slug>.html or
breaches/beginner/<slug>.html is rewritten to the beginner page when that page
exists and to the technical page when it does not, so a link written before
the beginner page existed moves over once it does. Two kinds of link are left
as they are:

    an <a> carrying `data-technical`, which always opens the technical page
        (the hook for a link that means the technical page on purpose)
    a link with a fragment or query (`#step-3`): the two versions do not share
        their anchors

On the timeline, each card whose chain has a beginner version gets a line
under its link that opens the technical page. It goes before any deck strip
(the `data-breach-hub-deck` lines that tools/build_breach_decks.py and
tools/build_beginner_decks.py write at the end of a card):

    <p class="breach-card-alt"><a href="breaches/<slug>.html" data-technical>Technical version →</a></p>

A card for a chain with no beginner version has no such line. Every timeline
card therefore still carries exactly one href="breaches/<slug>.html", which
is how register_kill_chain.py, build_breach_decks.py and
sync_breach_deck_index.py read a card's chain.

The deck list between the <!--breach-decks:start--> and :end markers on
breach-kill-chain-decks.html belongs to sync_breach_deck_index.py, which
writes the same links itself; this tool does not touch it. The kill chain
index on the timeline (between the breach-index markers) belongs to
sync_breach_timeline_index.py and is not skipped: its links already follow
the rule above (each "Technical" link carries `data-technical`), so this tool
changes nothing in an index that is current.

When to run: after adding or removing a beginner page, and after writing a
kill chain link on a hub page. A new beginner page also changes what other
tools write, so run these as well, in any order:
sync_breach_timeline_index.py and sync_breach_deck_index.py (the chain's
index entries gain their "Technical" link), sync_attack_maps.py (the
technical page gains the beginner page's map), and sync_page_finder.py
followed by update_sri.py (the new page gets its "Find on this page" field).
`--self-test` and `--check` run in validate-html.yml.

Usage:
    python3 tools/sync_beginner_links.py              # rewrite the hub pages
    python3 tools/sync_beginner_links.py --check      # report drift, exit 1
    python3 tools/sync_beginner_links.py --self-test  # planted controls

--check runs in validate-html.yml. It also fails when a hub page links no
kill chain at all, because a parse that sees no links reports no drift.

Standard library only. Idempotent: a second run changes nothing.
"""

from __future__ import annotations

import argparse
import re
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TIMELINE = "breach-timeline.html"
HUB_PAGES = (TIMELINE, "breach-lessons.html", "threat-research.html", "breach-kill-chain-decks.html")
REVIEW_GLOB = "cloud-breach-year-in-review-*.html"  # the year pages; the hub has no year suffix
SKIP_START = "<!--breach-decks:start-->"
SKIP_END = "<!--breach-decks:end-->"

A_TAG_RE = re.compile(r"<a\b[^>]*>", re.I)
# The lookbehind keeps a `data-href` attribute from matching.
HREF_RE = re.compile(r'(?<![\w-])href="([^"]*)"')
TECHNICAL_RE = re.compile(r"\sdata-technical(?=[\s>=/])")
CHAIN_RE = re.compile(r"breaches/(?:beginner/)?([a-z0-9][a-z0-9-]*)\.html")

# A timeline card, its main link, and the technical line this tool writes.
CARD_RE = re.compile(r'<li\b[^>]*\bclass="breach-card"[^>]*>.*?</li>', re.S)
CARD_LINK_RE = re.compile(r'^([ \t]*)<a\b[^>]*\bclass="breach-card-link"[^>]*>', re.M)
ALT_LINE_RE = re.compile(r'^[ \t]*<p\b[^>]*\bclass="breach-card-alt"[^>]*>.*?</p>[ \t]*\n', re.M)
ALT_TEXT = "Technical version \u2192"


def hub_pages(root: Path) -> list[Path]:
    return [root / p for p in HUB_PAGES] + sorted(root.glob(REVIEW_GLOB))


def has_beginner(root: Path, slug: str) -> bool:
    return (root / "breaches" / "beginner" / f"{slug}.html").is_file()


def alt_line(ind: str, slug: str) -> str:
    return f'{ind}<p class="breach-card-alt"><a href="breaches/{slug}.html" data-technical>{ALT_TEXT}</a></p>\n'


def fix_card(card: str, root: Path) -> str:
    """The card with its technical line present when its chain has a beginner
    version and absent when it has none. The card's links are rewritten later
    with the rest of the page."""
    card = ALT_LINE_RE.sub("", card)
    link = CARD_LINK_RE.search(card)
    if not link:
        return card
    href = HREF_RE.search(link.group(0))
    chain = CHAIN_RE.fullmatch(href.group(1)) if href else None
    if not chain or not has_beginner(root, chain.group(1)):
        return card
    close = card.find("</a>", link.end())
    eol = card.find("\n", close)
    if close < 0 or eol < 0:
        return card
    return card[: eol + 1] + alt_line(link.group(1), chain.group(1)) + card[eol + 1:]


def fix_tag(tag: str, root: Path) -> str:
    """One <a> tag with its href pointing where it should."""
    href = HREF_RE.search(tag)
    chain = CHAIN_RE.fullmatch(href.group(1)) if href else None
    if not chain:
        return tag
    slug = chain.group(1)
    technical = f"breaches/{slug}.html"
    if not TECHNICAL_RE.search(tag) and has_beginner(root, slug):
        want = f"breaches/beginner/{slug}.html"
    else:
        want = technical
    return tag[: href.start(1)] + want + tag[href.end(1):]


def fix_links(text: str, root: Path) -> str:
    return A_TAG_RE.sub(lambda m: fix_tag(m.group(0), root), text)


def fix_page(html: str, root: Path, timeline: bool) -> str:
    """The page as it should read. The deck list between the markers is left
    exactly as it is."""
    if timeline:
        html = CARD_RE.sub(lambda m: fix_card(m.group(0), root), html)
    start = html.find(SKIP_START)
    end = html.find(SKIP_END, start) if start >= 0 else -1
    if start >= 0 and end >= 0:
        return fix_links(html[:start], root) + html[start:end] + fix_links(html[end:], root)
    return fix_links(html, root)


def chain_links(html: str) -> list[str]:
    """The slug of every kill chain link on the page, in order."""
    out = []
    for m in A_TAG_RE.finditer(html):
        href = HREF_RE.search(m.group(0))
        chain = CHAIN_RE.fullmatch(href.group(1)) if href else None
        if chain:
            out.append(chain.group(1))
    return out


def moved(old: str, new: str) -> list[str]:
    """The chains whose links differ between two versions of a page."""
    a = [m.group(0) for m in A_TAG_RE.finditer(old)]
    b = [m.group(0) for m in A_TAG_RE.finditer(new)]
    slugs = {s for t in set(a) ^ set(b) for s in chain_links(t)}
    return sorted(slugs)


def run(root: Path, check: bool) -> int:
    problems: list[str] = []
    changed: list[str] = []
    for path in hub_pages(root):
        rel = path.relative_to(root).as_posix()
        if not path.is_file():
            problems.append(f"{rel}: missing; a hub page that links kill chains is gone")
            continue
        html = path.read_text(encoding="utf-8")
        if not chain_links(html):
            problems.append(f"{rel}: links no kill chain; the markup changed or the page lost its links")
            continue
        new = fix_page(html, root, path.name == TIMELINE)
        if new == html:
            continue
        if check:
            slugs = moved(html, new)
            named = ", ".join(slugs[:6]) + (f" and {len(slugs) - 6} more" if len(slugs) > 6 else "")
            problems.append(f"{rel}: links out of step with the beginner pages ({named or 'card lines'}); "
                            "run python3 tools/sync_beginner_links.py")
        else:
            path.write_text(new, encoding="utf-8")
            changed.append(rel)
    for p in problems:
        print(f"ERROR {p}")
    if not check:
        for c in changed:
            print(f"updated {c}")
    if problems:
        return 1
    if check:
        print(f"OK: {len(hub_pages(root))} hub pages link the beginner version wherever one exists")
    elif not changed:
        print("no change")
    return 0


# --- self-test -------------------------------------------------------------

def _card(slug: str, extra: str = "", strip: bool = False) -> str:
    body = (f'        <li class="breach-card" id="{slug}">\n'
            f'            <a class="breach-card-link" href="breaches/{slug}.html">\n'
            f'                <h2 class="breach-card-title">{slug.title()} - x</h2>\n'
            f'                <span class="breach-card-cta">Read kill chain \u2192</span>\n'
            f'            </a>\n{extra}')
    if strip:
        body += ('            <p class="deck-actions" data-breach-hub-deck><strong>Slides:</strong> PDF</p>\n'
                 '            <details class="deck-preview" data-breach-hub-deck><summary>x</summary></details>\n')
    return body + "        </li>\n"


def self_test() -> int:
    failures: list[str] = []

    def expect(ok: bool, what: str) -> None:
        print(("  ok   " if ok else "  FAIL ") + what)
        if not ok:
            failures.append(what)

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "breaches" / "beginner").mkdir(parents=True)
        for slug in ("aa", "bb", "cc"):
            (root / "breaches" / f"{slug}.html").write_text("x", encoding="utf-8")
        (root / "breaches" / "beginner" / "aa.html").write_text("x", encoding="utf-8")
        (root / "breaches" / "beginner" / "cc.html").write_text("x", encoding="utf-8")

        timeline = ("<ul>\n" + _card("aa", strip=True) + _card("bb", alt_line("            ", "bb"))
                    + _card("cc") + "</ul>\n")
        lessons = ('<li><a href="breaches/aa.html">Aa</a>: lesson</li>\n'
                   '<li><a href="breaches/beginner/bb.html">Bb</a>: a beginner page that does not exist</li>\n'
                   '<li><a class="x" href="breaches/cc.html" data-technical>Cc</a>: on purpose</li>\n'
                   '<li><a href="breaches/beginner/cc.html" data-technical>Cc</a>: on purpose, wrong href</li>\n'
                   '<li><a href="breaches/aa.html#step-3">Aa</a>: a fragment</li>\n'
                   '<li><a data-href="breaches/aa.html" href="glossary.html">term</a></li>\n')
        decks = ('<p><a href="breaches/aa.html">Aa</a></p>\n' + SKIP_START
                 + '\n<a class="card-action" href="breaches/aa.html">Read</a>\n' + SKIP_END + "\n")
        pages = {TIMELINE: timeline, "breach-lessons.html": lessons, "threat-research.html":
                 '<a id="card-aa" href="breaches/aa.html" class="card-link">', "breach-kill-chain-decks.html": decks,
                 "cloud-breach-year-in-review-2025.html": '<tr><td><a href="breaches/aa.html">Aa</a></td></tr>'}
        for name, text in pages.items():
            (root / name).write_text(text, encoding="utf-8")

        expect(run(root, check=True) == 1, "--check fails on planted drift")
        expect(run(root, check=False) == 0, "the fixer runs")
        out = {name: (root / name).read_text(encoding="utf-8") for name in pages}
        tl, ls = out[TIMELINE], out["breach-lessons.html"]

        expect('class="breach-card-link" href="breaches/beginner/aa.html"' in tl,
               "a card whose chain has a beginner page opens it")
        expect('class="breach-card-link" href="breaches/bb.html"' in tl,
               "a card whose chain has none keeps the technical page")
        expect(tl.count('class="breach-card-alt"') == 2 and alt_line("            ", "bb") not in tl,
               "the technical line is added where a beginner page exists and removed where none does")
        inner = CARD_RE.findall(tl)[0].splitlines()[1:-1]  # the lines between <li> and </li>
        expect(inner[-3].lstrip().startswith('<p class="breach-card-alt">')
               and inner[-2].lstrip().startswith('<p class="deck-actions"')
               and inner[-1].lstrip().startswith('<details class="deck-preview"'),
               "the technical line sits above the deck strip, which stays last")
        expect([re.search(r'\bhref="breaches/([a-z0-9-]+)\.html"', c).group(1) for c in CARD_RE.findall(tl)]
               == ["aa", "bb", "cc"], "each card still carries its chain's technical href")
        expect('href="breaches/aa.html">Aa' not in ls and 'href="breaches/beginner/aa.html">Aa</a>: lesson' in ls,
               "a prose link moves to the beginner page")
        expect('href="breaches/bb.html">Bb' in ls, "a link to a beginner page that does not exist goes back")
        expect('href="breaches/cc.html" data-technical>Cc</a>: on purpose</li>' in ls
               and 'href="breaches/cc.html" data-technical>Cc</a>: on purpose, wrong' in ls,
               "data-technical keeps (or puts) a link on the technical page")
        expect('href="breaches/aa.html#step-3"' in ls, "a link with a fragment is left alone")
        expect('data-href="breaches/aa.html" href="glossary.html"' in ls, "data-href is not read as href")
        expect('<p><a href="breaches/beginner/aa.html">' in out["breach-kill-chain-decks.html"]
               and '<a class="card-action" href="breaches/aa.html">' in out["breach-kill-chain-decks.html"],
               "the deck list between the markers is left to its own tool")
        expect('href="breaches/beginner/aa.html"' in out["threat-research.html"]
               and 'href="breaches/beginner/aa.html"' in out["cloud-breach-year-in-review-2025.html"],
               "threat-research and the year pages are covered")

        expect(run(root, check=True) == 0, "--check passes after the fix")
        expect(run(root, check=False) == 0 and all(
            (root / n).read_text(encoding="utf-8") == out[n] for n in pages), "a second run changes nothing")

        (root / "breaches" / "beginner" / "aa.html").unlink()
        expect(run(root, check=True) == 1, "--check fails when a beginner page goes away")
        run(root, check=False)
        expect(fix_page(out[TIMELINE], root, True).count("breach-card-alt") == 1
               and 'href="breaches/beginner/aa.html"' not in (root / TIMELINE).read_text(encoding="utf-8"),
               "a removed beginner page takes its links and its card line with it")

        (root / "threat-research.html").write_text("<p>no chains</p>", encoding="utf-8")
        expect(run(root, check=True) == 1, "--check fails on a hub page that links no kill chain")

    print("self-test: " + ("FAILED" if failures else "all controls behaved"))
    return 1 if failures else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--check", action="store_true", help="report drift without writing; exit 1 if out of step")
    ap.add_argument("--self-test", action="store_true", help="plant known defects and confirm each is caught")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    return run(REPO, args.check)


if __name__ == "__main__":
    sys.exit(main())
