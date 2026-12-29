#!/usr/bin/env python3
"""
Write what's new on the site: the list on whats-new.html, the short list on
the home page, and the feed whats-new.xml.

Every page that carries a publication date is an entry, so a new page is
listed by being published. There is nothing to add by hand, except a change to
the site that is not a page (a new filter, a new feed), which goes in NOTES.

    python3 tools/sync_whats_new.py              # write
    python3 tools/sync_whats_new.py --check      # exit 1 if a file differs
    python3 tools/sync_whats_new.py --self-test  # planted controls

What counts as an entry:
    breaches/<slug>.html             a kill chain. Its beginner page joins the
                                     same entry when both carry the same date,
                                     and is an entry of its own otherwise.
    howto/, homelab/, portfolio/     one entry each
    pages at the repo root           one entry each, when "datePublished" is in
                                     the page's structured data
Session recaps are left out: they have their own page and their own feed, and
the workflow that publishes one does not run this tool. news.html is left out
because its date is the date of its newest story.

Dates come from "datePublished". The name is the page's <h1>, or for a kill
chain the short name on breach-lessons.html; LABELS overrides a heading that
holds a count or reads badly in a list. No clock is read: the output depends
only on the pages, so --check fails when a page was added and this was not
run, and at no other time.

--check and --self-test run in validate-html.yml. Standard library only.
"""

from __future__ import annotations

import argparse
import html
import re
import sys
from collections import defaultdict
from datetime import date, datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sync_kill_chain_index import LESSON_ROW_RE  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
SITE = "https://csoh.org/"
PAGE, HOME, FEED = "whats-new.html", "index.html", "whats-new.xml"
ON_HOME, IN_FEED = 6, 40

# Changes to the site that are not a page of their own: (date, link, text).
# Newest first. The text is HTML-free and says what a reader can now do.
NOTES: tuple[tuple[str, str, str], ...] = (
    ("2026-12-29", "topics.html", "Topic pages now list the real breaches and the hands-on guides that go with them"),
)

# Pages whose datePublished is not the day a new page appeared.
EXCLUDE = {"news.html", PAGE}

LABELS = {
    "breach-lessons.html": "Lessons from the breaches",
    "breach-kill-chain-decks.html": "Slide decks for the breach kill chains",
}

# Pages about the site itself. Listed on the page and in the feed, and left out
# of the home page's short list.
ABOUT = {"accessibility.html", "how-we-research.html"}

KINDS = {  # key -> (heading on the page, label in the feed and on the home page)
    "note": ("Site changes", "Site"),
    "chain": ("Kill chains", "Kill chain"),
    "page": ("Guides and reference pages", "Guide"),
    "howto": ("How-to guides", "How-to"),
    "homelab": ("Home labs", "Lab"),
    "portfolio": ("Portfolio projects", "Project"),
    "beginner": ("Plain-language versions of kill chains", "Kill chain"),
    "about": ("About this site", "Site"),
}

DATE_RE = re.compile(r'"datePublished":\s*"(\d{4}-\d\d-\d\d)')
H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.DOTALL)
DESC_RE = re.compile(r'<meta name="description"\s+content="([^"]*)"')
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]")


class Entry(NamedTuple):
    day: str
    kind: str
    href: str
    label: str        # plain text
    description: str  # plain text
    technical: str = ""  # a kill chain's technical page, when href is the beginner one


class Problem(Exception):
    pass


def text_of(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", EMOJI_RE.sub("", fragment)))).strip()


def esc(text: str) -> str:
    return html.escape(text, quote=False)


def read(root: Path, rel: str) -> tuple[str, str, str]:
    """(date, heading, description) of a page; the date is "" when it has none."""
    page = (root / rel).read_text("utf-8")
    day, h1, desc = DATE_RE.search(page), H1_RE.search(page), DESC_RE.search(page)
    if not day:
        return "", "", ""
    if not h1 or not desc:
        raise Problem(f"{rel}: carries datePublished and has no <h1> or no description")
    label = LABELS.get(rel) or text_of(h1.group(1)).replace(" - ", ": ")
    return day.group(1), label, html.unescape(desc.group(1)).strip()


def collect(root: Path, notes: tuple[tuple[str, str, str], ...] = NOTES) -> list[Entry]:
    """Every entry, newest first. Within a day: by kind, then by name."""
    out = [Entry(day, "note", href, text, text) for day, href, text in notes]
    names = {m[0]: text_of(m[1]) for m in LESSON_ROW_RE.findall((root / "breach-lessons.html").read_text("utf-8"))}
    for path in sorted((root / "breaches").glob("*.html")):
        slug, rel, easy = path.stem, f"breaches/{path.name}", f"breaches/beginner/{path.name}"
        if slug not in names:
            raise Problem(f"{rel}: has no row in the table on breach-lessons.html, which is where its short name comes from")
        day, _, desc = read(root, rel)
        if not day:
            raise Problem(f"{rel}: has no datePublished")
        easy_day = read(root, easy)[0] if (root / easy).exists() else ""
        if easy_day:
            out.append(Entry(day, "chain", easy, names[slug], desc, rel))
            if easy_day != day:
                out.append(Entry(easy_day, "beginner", easy, names[slug], desc))
        else:
            out.append(Entry(day, "chain", rel, names[slug], desc))
    for folder in ("howto", "homelab", "portfolio"):
        for path in sorted((root / folder).glob("*.html")):
            rel = f"{folder}/{path.name}"
            day, label, desc = read(root, rel)
            if not day:
                raise Problem(f"{rel}: has no datePublished")
            out.append(Entry(day, folder, rel, label, desc))
    for path in sorted(root.glob("*.html")):
        if path.name not in EXCLUDE:
            day, label, desc = read(root, path.name)
            if day:
                out.append(Entry(day, "about" if path.name in ABOUT else "page", path.name, label, desc))
    for e in out:
        date.fromisoformat(e.day)
    order = list(KINDS)
    return sorted(out, key=lambda e: (-date.fromisoformat(e.day).toordinal(), order.index(e.kind), e.label.lower()))


def nice(day: str, year: bool = True) -> str:
    d = date.fromisoformat(day)
    return f"{d:%B} {d.day}" + (f", {d.year}" if year else "")


def link(e: Entry) -> str:
    more = (f' <span class="chain-meta">(<a href="{e.technical}" data-technical aria-label="{html.escape(e.label)}, '
            f'technical version">technical</a>)</span>') if e.technical else ""
    return f'<a href="{e.href}">{esc(e.label)}</a>{more}'


def page_html(entries: list[Entry]) -> str:
    pad, out = "        ", []
    months: dict[str, dict[str, dict[str, list[Entry]]]] = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for e in entries:
        months[e.day[:7]][e.day][e.kind].append(e)
    for month, days in months.items():
        first = date.fromisoformat(month + "-01")
        out += [f'{pad}<section id="m-{month}">', f"{pad}    <h2>{first:%B %Y}</h2>"]
        for day, kinds in days.items():
            out.append(f'{pad}    <h3><time datetime="{day}">{nice(day, year=False)}</time></h3>')
            for kind, found in kinds.items():
                out += [f'{pad}    <p class="whats-new-kind">{KINDS[kind][0]}</p>', f'{pad}    <ul class="chain-list">']
                out += [f"{pad}        <li>{link(e)}</li>" for e in found]
                out.append(f"{pad}    </ul>")
        out.append(f"{pad}</section>")
    return "\n".join(out)


def contents_html(entries: list[Entry]) -> str:
    months = list(dict.fromkeys(e.day[:7] for e in entries))
    return "\n".join(f'                <li><a href="#m-{m}">{date.fromisoformat(m + "-01"):%B %Y}</a></li>' for m in months)


def for_home(entries: list[Entry]) -> list[Entry]:
    """The newest ON_HOME entries. Within a day, one of each kind in turn, so a
    day with many pages of one kind still shows the others."""
    turn: dict[tuple[str, str], int] = defaultdict(int)
    ranked = []
    for e in entries:
        if e.kind != "about":
            ranked.append((-date.fromisoformat(e.day).toordinal(), turn[e.day, e.kind], len(ranked), e))
            turn[e.day, e.kind] += 1
    return [r[3] for r in sorted(ranked)[:ON_HOME]]


def home_html(entries: list[Entry]) -> str:
    pad = "      "
    out = [f'{pad}<ul class="whats-new-list">']
    for e in for_home(entries):
        out += [f"{pad}  <li><span class=\"practice-kind\">{KINDS[e.kind][1]}</span> {link(e)} "
                f'<time class="chain-meta" datetime="{e.day}">{nice(e.day)}</time></li>']
    return "\n".join(out + [f"{pad}</ul>"])


def feed_xml(entries: list[Entry]) -> str:
    def stamp(day: str) -> str:
        return format_datetime(datetime.fromisoformat(day + "T12:00:00").replace(tzinfo=timezone.utc))

    # A page's later plain-language version is on the page and not in the feed:
    # the feed already carried the kill chain once.
    shown = [e for e in entries if e.kind != "beginner"][:IN_FEED]
    out = ['<?xml version="1.0" encoding="UTF-8"?>', '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">', "  <channel>",
           "    <title>What's new on csoh.org</title>", f"    <link>{SITE}{PAGE}</link>",
           "    <description>New kill chains, guides, how-tos and labs from Cloud Security Office Hours.</description>",
           "    <language>en-us</language>", f"    <lastBuildDate>{stamp(shown[0].day)}</lastBuildDate>", "    <ttl>1440</ttl>",
           f'    <atom:link href="{SITE}{FEED}" rel="self" type="application/rss+xml"/>']
    for e in shown:
        url = SITE + e.href
        # Two notes can point at one page, so a note's id carries its date.
        guid = f'<guid isPermaLink="false">{esc(url)}#note-{e.day}</guid>' if e.kind == "note" else f'<guid isPermaLink="true">{esc(url)}</guid>'
        title = e.label if e.kind == "note" else f"{KINDS[e.kind][1]}: {e.label}"
        out += ["    <item>", f"      <title>{esc(title)}</title>", f"      <link>{esc(url)}</link>",
                f"      <description>{esc(e.description)}</description>", f"      {guid}",
                f"      <pubDate>{stamp(e.day)}</pubDate>", f"      <category>{esc(KINDS[e.kind][1])}</category>", "    </item>"]
    return "\n".join(out + ["  </channel>", "</rss>"]) + "\n"


def splice(page: str, name: str, body: str, where: str) -> str:
    rx = re.compile(rf"([ \t]*<!-- {name}:start -->\n).*?([ \t]*<!-- {name}:end -->)", re.DOTALL)
    if len(rx.findall(page)) != 1:
        raise Problem(f"{where}: needs exactly one pair of {name} markers")
    return rx.sub(lambda m: f"{m.group(1)}{body}\n{m.group(2)}", page)


def plan(root: Path = REPO, notes: tuple[tuple[str, str, str], ...] = NOTES) -> dict[str, tuple[str, str]]:
    entries = collect(root, notes)
    if not entries:
        raise Problem("no page carries a publication date")
    gone = [f"{e.href}: a note links to it and it is not on disk" for e in entries
            if e.kind == "note" and not (root / e.href.split("#")[0]).exists()]
    if gone:
        raise Problem("\n".join(gone))
    page, home = (root / PAGE).read_text("utf-8"), (root / HOME).read_text("utf-8")
    want = splice(splice(page, "whats-new", page_html(entries), PAGE), "whats-new-months", contents_html(entries), PAGE)
    feed = root / FEED
    return {PAGE: (page, want), HOME: (home, splice(home, "whats-new", home_html(entries), HOME)),
            FEED: (feed.read_text("utf-8") if feed.exists() else "", feed_xml(entries))}


def self_test() -> int:
    import tempfile
    import xml.etree.ElementTree as ET
    failures: list[str] = []

    def expect(ok: bool, what: str) -> None:
        if not ok:
            failures.append(what)

    def page(day: str, h1: str) -> str:
        return f'<meta name="description"\n content="About {h1}">{{"datePublished": "{day}"}}<h1>{h1}</h1>' if day else f"<h1>{h1}</h1>"

    marks = "  <!-- {0}:start -->\n  old\n  <!-- {0}:end -->\n"
    base = {
        "breaches/a-b.html": page("2026-01-02", "Long title"), "breaches/beginner/a-b.html": page("2026-01-02", "x"),
        "breaches/c.html": page("2025-03-04", "Long"), "breaches/beginner/c.html": page("2026-01-02", "x"),
        "breach-lessons.html": "<table>" + "".join(f'<tr><td><a href="breaches/beginner/{s}.html">{n}</a></td><td>v</td></tr>'
                                                   for s, n in (("a-b", "A &amp; B"), ("c", "Sea"))) + "</table>",
        "howto/x.html": page("2026-01-05", "\U0001F52C Do - it"), "homelab/l.html": page("2025-03-04", "Lab"),
        "portfolio/p.html": page("2025-03-04", "Proj"), "guide.html": page("2026-01-05", "Guide"), "hub.html": page("", "Hub"),
        "news.html": page("2027-01-01", "News"), PAGE: marks.format("whats-new-months") + marks.format("whats-new"),
        HOME: marks.format("whats-new"),
    }
    notes = (("2026-01-06", "hub.html", "Filter < added"),)

    def build(change: dict[str, str | None] | None = None, notes: tuple = notes) -> dict[str, tuple[str, str]]:
        with tempfile.TemporaryDirectory() as d:
            for rel, text in (base | (change or {})).items():
                if text is not None:
                    (Path(d) / rel).parent.mkdir(parents=True, exist_ok=True)
                    (Path(d) / rel).write_text(text, "utf-8")
            return plan(Path(d), notes)

    def refused(what: str, needle: str, change: dict[str, str | None], **kw: tuple) -> None:
        try:
            build(change, **kw)
        except (Problem, ValueError) as e:
            expect(needle in str(e), f"{what}: refused for another reason: {e}")
        else:
            failures.append(f"{what}: accepted")

    out = build()
    new, home, feed = (out[k][1] for k in (PAGE, HOME, FEED))
    expect(new.index("m-2026-01") < new.index("m-2025-03") and "old" not in new, "the months are out of order or the old list stays")
    expect(new.index("Filter &lt; added") < new.index(">Guide<") < new.index("Do: it"), "a day's entries are out of order")
    expect("\U0001F52C" not in new, "an emoji from a heading reaches the list")
    expect(new.count("breaches/beginner/a-b.html") == 1 and 'href="breaches/a-b.html" data-technical' in new, "two pages of one date are not one entry")
    expect(new.count("breaches/beginner/c.html") == 2 and "Plain-language versions" in new, "a later beginner page is not its own entry")
    expect("News" not in new and "Hub<" not in new, "a page with no date, or news.html, is listed")
    expect(home.count("<li>") == ON_HOME and "Lab<" not in home, f"the home page does not show the {ON_HOME} newest")
    day = [Entry("2026-01-05", k, f"{k}{n}.html", f"{k}{n}", "d") for k in ("page", "howto") for n in range(ON_HOME)]
    shown = [e.kind for e in for_home([*day, Entry("2026-01-05", "about", "a.html", "a", "d")])]
    expect(shown == ["page", "howto"] * (ON_HOME // 2), f"one kind fills the home page's list: {shown}")
    items = ET.fromstring(feed).findall("./channel/item")
    expect(len(items) == 7, f"the feed has {len(items)} items, want 7")
    expect(items[0].findtext("title") == "Filter < added" and "A & B" in feed.replace("&amp;", "&"), "the feed's text is not escaped once")
    expect(len({i.findtext("guid") for i in items}) == len(items), "two feed items share an id")
    again = build({PAGE: new, HOME: home, FEED: feed})
    expect(all(a == b for a, b in again.values()), "a second run changes the files")
    expect(build({PAGE: new, HOME: home, FEED: feed, "fresh.html": page("2026-02-01", "Fresh")})[PAGE][1] != new, "a new page does not make the list stale")
    refused("a kill chain with no short name", "no row in the table", {"breaches/zz.html": page("2026-01-01", "z")})
    refused("a how-to with no date", "howto/y.html: has no datePublished", {"howto/y.html": page("", "Y")})
    refused("an impossible date", "", {"howto/y.html": page("2026-02-30", "Y")})
    refused("a page with no markers", "whats-new markers", {HOME: "<main></main>"})
    refused("a note to a page that is gone", "not on disk", {"hub.html": None})
    for f in failures:
        print(f"SELF-TEST FAILED: {f}", file=sys.stderr)
    if not failures:
        print("self-test OK")
    return 1 if failures else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].strip())
    ap.add_argument("--check", action="store_true", help="report files that differ and exit 1; write nothing")
    ap.add_argument("--self-test", action="store_true", help="run planted controls")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    try:
        files = plan()
    except (Problem, ValueError) as e:
        print(f"ERROR: what's new cannot be built:\n{e}", file=sys.stderr)
        return 1
    changed = [name for name, (have, want) in files.items() if have != want]
    if args.check:
        for name in changed:
            print(f"STALE: {name}", file=sys.stderr)
        if changed:
            print("Run: python3 tools/sync_whats_new.py", file=sys.stderr)
            return 1
        print(f"OK: {len(files)} files match")
        return 0
    for name in changed:
        (REPO / name).write_text(files[name][1], "utf-8")
    print(f"{len(changed)} of {len(files)} files written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
