#!/usr/bin/env python3
"""
Keep the breach cards on breach-timeline.html in date order, and the card
finder above them in step with the cards.

The timeline's cards are written by hand, one `<li class="breach-card">` per
kill chain (one breach told step by step, on its own page under breaches/).
This tool reads them, puts them in order (see "Order" below) and renders a
card finder (tools/card_finder.py, card-finder.js) between the page's two
marker comments: a search field and an index of every kill chain by the year
it was first reported.
Each entry opens the kill chain itself, not its card: the name links the
beginner version, breaches/beginner/<slug>.html (the same chain retold for
newcomers), with a "Technical" link to breaches/<slug>.html beside it. A
chain with no beginner version has one link, to the technical page.
tools/sync_beginner_links.py applies the same rule to the rest of the page.
Adding a beginner page therefore puts the index out of step until this tool
runs.

    <!--breach-index:start-->
    ...generated...
    <!--breach-index:end-->

An entry's name is the card title up to its first " - ", the part before the
chain of stages.

Order: every card carries `data-reported="YYYY-MM-DD"`, the day the attack was
first made public by anyone: the victim, a researcher, a vendor or the press.
For a campaign it is the first report of the campaign, not of one victim's
part in it. An outage notice that does not mention an attack does not count.
This tool sorts the cards by that date, latest first, and the index follows
them; cards that share a date keep the order they are in. It can be years
after the attack, so it is separate from the `inc-year` badge, which is the
incident's own year.

When to run: after adding or renaming a card, changing its data-reported date
or its industries line, or adding a beginner page.
tools/register_kill_chain.py (`--fix`) and tools/sync_breach_deck_index.py
take their order from the cards, so run them after this tool.

Each card may carry an "Industries hit" line (tools/breach_industries.py,
which has the vocabulary and the line's exact markup). The finder offers one
button per industry that at least one card carries, alphabetical, so no
button finds nothing, and the synonym map that lets "bank" find Finance. A
card with no line is reported as a note, not a finding: a chain whose page
names no victim industry has none.

A card that the index leaves out is one that searching cannot find, so
`--check` (in validate-html.yml, after this tool's `--self-test` and that of
tools/breach_industries.py) fails when the finder is out of step with the
cards (including its buttons), and also when a card has no id, no title or no
kill chain link, has no valid data-reported date or is out of date order, two
cards share an id, a card's industries line names an unknown industry,
repeats one, or is not in its exact form, or no cards can be read at all.

The generated text sits in links and `no-glossary` spans, where
tools/crosslink_pages.py does not link glossary terms, so a cross-linking run
never edits it and `--check` stays green after one. `--self-test` asserts that
against the real glossary.

Usage:
    python3 tools/sync_breach_timeline_index.py              # rewrite the finder
    python3 tools/sync_breach_timeline_index.py --check      # exit 1 if out of step
    python3 tools/sync_breach_timeline_index.py --self-test  # planted controls

Standard library only. Idempotent: a second run changes nothing.
"""

from __future__ import annotations

import argparse
import html as htmllib
import io
import re
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from breach_industries import INDUSTRIES, read_line, render_line, synonym_map  # noqa: E402
from card_finder import Entry, group_by_year, render_finder, reported_date, splice  # noqa: E402
from sync_beginner_links import fix_links, has_beginner  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
PAGE = "breach-timeline.html"

START = "<!--breach-index:start-->"
END = "<!--breach-index:end-->"

# A breach card. Attributes are matched loosely so a card that gains one is
# still read rather than silently dropped.
CARD_RE = re.compile(r'<li\b([^>]*\bclass="breach-card"[^>]*)>(.*?)</li>', re.S)
ID_RE = re.compile(r'\bid="([^"]+)"')
TITLE_RE = re.compile(r'<h2\b[^>]*\bclass="breach-card-title"[^>]*>(.*?)</h2>', re.S)
CHAIN_HREF_RE = re.compile(r'\bhref="breaches/(?:beginner/)?([a-z0-9][a-z0-9-]*)\.html"')

# The incident's own year. register_kill_chain.py reads it; the index does not.
YEAR_RE = re.compile(r'<span\b[^>]*\bclass="inc-year"[^>]*>\s*(\d{4})\s*</span>')


def plain(fragment: str) -> str:
    """Tags stripped, entities decoded, whitespace collapsed."""
    return " ".join(htmllib.unescape(re.sub(r"<[^>]+>", "", fragment)).split())


def sort_cards(page_html: str) -> str:
    """page_html with its cards in order of data-reported, latest first. Cards
    that share a date keep their order, and whatever sits between two cards
    stays where it is. Unchanged when any card has no valid date, which
    `collect` reports."""
    cards = list(CARD_RE.finditer(page_html))
    if not all(reported_date(m.group(1)) for m in cards):
        return page_html
    ordered = sorted(cards, key=lambda m: reported_date(m.group(1)), reverse=True)
    out, pos = [], 0
    for slot, card in zip(cards, ordered):
        out += [page_html[pos:slot.start()], card.group(0)]
        pos = slot.end()
    return "".join(out) + page_html[pos:]


def collect(page_html: str, root: Path) -> tuple[list[Entry], list[str], list[str], list[str]]:
    """One entry per card, in page order; a finding for each card that cannot
    be indexed or whose industries line is wrong; every industry the cards
    carry, alphabetical; and the ids of cards with no industries line."""
    entries: list[Entry] = []
    findings: list[str] = []
    industries: set[str] = set()
    untagged: list[str] = []
    seen: set[str] = set()
    for n, m in enumerate(CARD_RE.finditer(page_html), 1):
        attrs, body = m.group(1), m.group(2)
        cid = ID_RE.search(attrs)
        title = TITLE_RE.search(body)
        where = f"card {n}" + (f" ({cid.group(1)})" if cid else "")
        if not cid:
            findings.append(f"{where}: has no id, so the index cannot link it")
            continue
        if cid.group(1) in seen:
            findings.append(f"{where}: shares its id with an earlier card")
            continue
        seen.add(cid.group(1))
        if not title or not plain(title.group(1)):
            findings.append(f"{where}: has no breach-card-title")
            continue
        name = plain(title.group(1)).split(" - ", 1)[0].strip()
        reported = reported_date(attrs)
        if not reported:
            findings.append(f'{where}: has no valid data-reported="YYYY-MM-DD", the day the attack was first '
                            "made public, so it cannot be put in order")
        chain = CHAIN_HREF_RE.search(body)
        if not chain:
            findings.append(f"{where}: links no kill chain page, so the index has nowhere to send a reader")
            continue
        technical = f"breaches/{chain.group(1)}.html"
        beginner = f"breaches/beginner/{chain.group(1)}.html" if has_beginner(root, chain.group(1)) else ""
        entries.append(Entry(cid.group(1), name, reported[:4],
                             beginner or technical, technical if beginner else ""))
        labels, line_findings = read_line(body)
        findings += [f"{where}: {f}" for f in line_findings]
        industries.update(labels)
        if not labels and not line_findings:
            untagged.append(cid.group(1))
    if not entries and not findings:
        # A parse that sees no cards would otherwise render an empty index
        # and pass.
        findings.append(f"{PAGE}: no breach cards found; the card markup changed")
    return entries, findings, sorted(industries), untagged


def render_region(entries: list[Entry], industries: list[str]) -> list[str]:
    """The lines between the markers, before indentation. `industries` are
    the ones the cards carry, so no button finds nothing."""
    return render_finder(
        entries,
        input_id="breachSearch",
        id_prefix="breach-index",
        label="Search the kill chains",
        placeholder="Search by company, actor, technique or industry",
        index_label="Kill chain index",
        order_note="Newest first, by the date each attack was first reported.",
        noun="kill chain",
        nouns="kill chains",
        text_selector=".breach-card-meta, .breach-card-title, .breach-card-summary, .industries-hit",
        filters=industries,
        filter_label="Industries",
        filter_selector=".industries-hit",
        synonyms=synonym_map(),
    )


def sync(root: Path, check: bool) -> int:
    page_path = root / PAGE
    try:
        raw = page_path.read_text(encoding="utf-8")
    except OSError as e:
        print(f"FINDING: {e}")
        return 1
    ordered = sort_cards(raw)
    entries, findings, industries, untagged = collect(ordered, root)
    for f in findings:
        print(f"FINDING: {f}")
    if untagged:
        # Not a finding: a chain whose page names no victim industry has no line.
        print(f"note: {len(untagged)} card(s) have no industries line: {', '.join(untagged)}")
    try:
        new = splice(ordered, START, END, render_region(entries, industries), PAGE)
    except ValueError as e:
        print(f"FINDING: {e}")
        return 1
    if new == raw:
        print(f"{PAGE}: kill chain index up to date ({len(entries)} listed)")
    elif check:
        if ordered != raw:
            print(f"FINDING: {PAGE}: the cards are not in order of data-reported, latest first")
        print(f"FINDING: {PAGE}: the kill chain index is out of step with the cards; "
              "run python3 tools/sync_breach_timeline_index.py")
        findings.append("stale")
    else:
        page_path.write_text(new, encoding="utf-8")
        print(f"{PAGE}: kill chain index rewritten ({len(entries)} listed)")
    return 1 if findings else 0


# --- self-test -------------------------------------------------------------

def _card(cid: str | None, year: str, title: str, industries: str | list[str] | None = None,
          reported: str | None = None) -> str:
    """A card as the timeline writes it, first reported on January 1 of
    `year` unless `reported` gives a date. `industries` is a list for a
    canonical line, or a string of raw markup for a planted bad one."""
    id_attr = f' id="{cid}"' if cid else ""
    line = render_line(industries) + "\n" if isinstance(industries, list) else (industries or "")
    return (f'<li class="breach-card"{id_attr} data-reported="{reported or year + "-01-01"}">\n<a class="breach-card-link" href="breaches/{cid}.html">\n'
            f'<div class="breach-card-meta"><span class="inc-year">{year}</span></div>\n'
            f'<h2 class="breach-card-title">{title}</h2>\n<p class="breach-card-summary">x</p>\n'
            f'{line}</a>\n</li>\n')


def _page(cards: str) -> str:
    return (f"<main>\n<p>Before.</p>\n        {START}\n        <p>stale</p>\n        {END}\n"
            f'<ul class="breach-list" role="list">\n{cards}</ul>\n</main>\n')


def self_test() -> int:
    failures: list[str] = []

    def expect(cond: bool, what: str) -> None:
        print(("ok   " if cond else "FAIL ") + what)
        if not cond:
            failures.append(what)

    cards = (_card("new", "2026", "A &amp; &lt;B&gt; - Stage One → Stage Two")
             + _card("mid", "2025", "Mid - Stage")
             + _card("old", "2019", "No Stages Here")
             + _card("x", "2026", "Second 2026 - Stage"))

    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        (root / "breaches" / "beginner").mkdir(parents=True)
        (root / "breaches" / "beginner" / "new.html").write_text("x", encoding="utf-8")
        (root / PAGE).write_text(_page(cards), encoding="utf-8")
        expect(sync(root, check=True) == 1, "a stale index fails --check")
        expect(sync(root, check=False) == 0, "a rewrite succeeds")
        first = (root / PAGE).read_text(encoding="utf-8")
        expect(sync(root, check=False) == 0 and (root / PAGE).read_text(encoding="utf-8") == first,
               "a second run changes nothing")
        expect(sync(root, check=True) == 0, "--check passes after a rewrite")
        expect("<p>Before.</p>" in first and "stale" not in first and first.count('class="breach-card"') == 4,
               "only the region between the markers is replaced")
        expect("\n        <div class=\"card-finder\"" in first, "the region takes the start marker's indent")
        expect('<li data-finder-card="new"><a href="breaches/beginner/new.html">A &amp; &lt;B&gt;</a> '
               '<a class="card-finder-alt" href="breaches/new.html" data-technical '
               'aria-label="Technical version: A &amp; &lt;B&gt;">Technical</a></li>' in first,
               "an entry opens the beginner page, with the technical page beside it; the name stops at "
               "the first ' - ' and is escaped once")
        expect('<li data-finder-card="old"><a href="breaches/old.html">No Stages Here</a></li>' in first,
               "a chain with no beginner page has one link, to the technical page; a title with no stages is used whole")
        expect('href="#' not in first, "no entry links a card on the page")
        expect(fix_links(first, root).count("card-finder-alt") == 1
               and re.findall(r"<li data-finder.*", fix_links(first, root)) == re.findall(r"<li data-finder.*", first),
               "sync_beginner_links.py leaves the index as this tool writes it")

        (root / "breaches" / "beginner" / "old.html").write_text("x", encoding="utf-8")
        expect(sync(root, check=True) == 1, "a new beginner page fails --check until the tool runs")
        (root / "breaches" / "beginner" / "old.html").unlink()
        expect('<div class="card-finder-filter is-hidden"' in first and 'id="breachSearch"' in first
               and 'data-finder-text=".breach-card-meta, .breach-card-title, .breach-card-summary, .industries-hit"'
               in first,
               "the finder ships its field hidden and tells the script what to search")

        # Adding a card makes the index stale until the tool runs again.
        (root / PAGE).write_text(first.replace("</ul>\n</main>", _card("added", "2026", "Added - S") + "</ul>\n</main>"),
                                 encoding="utf-8")
        expect(sync(root, check=True) == 1, "a card added by hand fails --check until the tool runs")
        sync(root, check=False)
        expect('<a href="breaches/added.html">Added</a>' in (root / PAGE).read_text(encoding="utf-8"),
               "a rewrite picks up the added card")

        # Each way a card can fail to be indexed is a finding.
        (root / PAGE).write_text(_page(_card(None, "2026", "No Id - S")), encoding="utf-8")
        expect(sync(root, check=False) == 1, "a card with no id is a finding")
        (root / PAGE).write_text(_page(_card("a", "2026", "A - S") + _card("a", "2025", "B - S")), encoding="utf-8")
        expect(sync(root, check=False) == 1, "two cards sharing an id is a finding")
        (root / PAGE).write_text(_page(_card("a", "2026", "")), encoding="utf-8")
        expect(sync(root, check=False) == 1, "a card with no title is a finding")
        (root / PAGE).write_text(_page(_card("a", "2026", "A - S").replace('href="breaches/a.html"', 'href="x.html"')),
                                 encoding="utf-8")
        expect(sync(root, check=False) == 1, "a card that links no kill chain page is a finding")
        (root / PAGE).write_text(_page('<li class="other">x</li>\n'), encoding="utf-8")
        expect(sync(root, check=False) == 1, "a page with no readable cards is a finding")
        (root / PAGE).write_text("<main></main>\n", encoding="utf-8")
        expect(sync(root, check=False) == 1, "a page without the markers is a finding")

    # Order: the cards are sorted by data-reported, and a card whose attack
    # was reported in a later year than it happened is listed under the later.
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        divider = '<li class="breach-divider">photo</li>\n'
        page = _page(_card("late", "2023", "Late - S", reported="2024-02-01") + divider
                     + _card("tie1", "2024", "T1 - S", reported="2024-06-05")
                     + _card("tie2", "2024", "T2 - S", reported="2024-06-05")
                     + _card("top", "2024", "Top - S", reported="2024-12-05"))
        (root / PAGE).write_text(page, encoding="utf-8")
        out = io.StringIO()
        with redirect_stdout(out):
            code = sync(root, check=True)
        expect(code == 1 and "not in order of data-reported" in out.getvalue(), "cards out of date order fail --check")
        expect(sync(root, check=False) == 0, "a rewrite sorts the cards")
        done = (root / PAGE).read_text(encoding="utf-8")
        want = ["top", "tie1", "tie2", "late"]
        expect(re.findall(r'class="breach-card" id="(\w+)"', done) == want
               and re.findall(r'data-finder-card="(\w+)"', done) == want,
               "cards and index run latest report first, and cards sharing a date keep their order")
        expect(done.index('id="top"') < done.index("breach-divider") < done.index('id="tie1"'),
               "what sits between two cards stays in its place")
        expect(sorted(CARD_RE.findall(done)) == sorted(CARD_RE.findall(page)), "sorting changes no card")
        expect("2023</span></p>" not in done, "the index year is the report's, not the incident's")
        expect(sync(root, check=True) == 0, "--check passes once sorted")
        for bad in ("", "2024-13-01", "June 2024", "2024-6-5"):
            (root / PAGE).write_text(page.replace('data-reported="2024-12-05"', f'data-reported="{bad}"'),
                                     encoding="utf-8")
            expect(sync(root, check=False) == 1, f"data-reported={bad!r} is a finding")
        (root / PAGE).write_text(page.replace(' data-reported="2024-12-05"', ""), encoding="utf-8")
        expect(sync(root, check=False) == 1, "a card with no data-reported is a finding")

    # Industries: read from each card's line, offered as buttons, and
    # validated. Cards here: Finance on one, Crypto and Finance on another,
    # none on a third.
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        cards = (_card("a", "2026", "A - S", ["Finance"]) + _card("b", "2026", "B - S", ["Crypto", "Finance"])
                 + _card("c", "2025", "C - S"))
        (root / PAGE).write_text(_page(cards), encoding="utf-8")
        expect(sync(root, check=False) == 0, "cards with industries lines, and one without, rewrite cleanly")
        page = (root / PAGE).read_text(encoding="utf-8")
        queries = re.findall(r'data-finder-query="([^"]+)"', page)
        expect(queries == ["Crypto", "Finance"], "one button per industry a card carries, alphabetical")
        expect('data-finder-query="Legal"' not in page, "no button for an industry no card carries")
        expect('data-finder-synonyms="' in page and "bank=finance" in page, "the synonym map is rendered")
        expect('data-finder-filter=".industries-hit"' in page,
               "a pressed industry matches only the cards' industries lines")
        expect('placeholder="Search by company, actor, technique or industry"' in page,
               "the placeholder names industries")
        expect('data-finder-text=".breach-card-meta, .breach-card-title, .breach-card-summary, .industries-hit"'
               in page, "the industries line is searched")
        expect(sync(root, check=False) == 0 and (root / PAGE).read_text(encoding="utf-8") == page,
               "a second run changes nothing")
        (root / PAGE).write_text(page.replace(render_line(["Finance"]), render_line(["Finance", "Retail"])),
                                 encoding="utf-8")
        expect(sync(root, check=True) == 1, "a card that gains an industry fails --check until the tool runs")
        sync(root, check=False)
        expect(re.findall(r'data-finder-query="([^"]+)"', (root / PAGE).read_text(encoding="utf-8"))
               == ["Crypto", "Finance", "Retail"], "a rewrite adds the new industry's button")

        bad_name = render_line(["Finance"]).replace("Finance", "Fintech")
        (root / PAGE).write_text(_page(_card("u", "2026", "U - S", bad_name)), encoding="utf-8")
        out = io.StringIO()
        with redirect_stdout(out):
            code = sync(root, check=False)
        expect(code == 1 and "card 1 (u)" in out.getvalue() and '"Fintech" is not an industry' in out.getvalue(),
               "an unknown industry is a finding that names the card")
        unsorted = render_line(["Finance", "Retail"]).replace("Finance, Retail", "Retail, Finance")
        (root / PAGE).write_text(_page(_card("o", "2026", "O - S", unsorted)), encoding="utf-8")
        out = io.StringIO()
        with redirect_stdout(out):
            code = sync(root, check=False)
        expect(code == 1 and "card 1 (o)" in out.getvalue() and "should read" in out.getvalue(),
               "an out-of-order line is a finding that names the card")

    # A card with other attributes, in another order, is still read.
    entries, _, _, _ = collect('<li data-x="1" id="q" data-reported="2023-05-01" class="breach-card">'
                               '<h2 data-y="2" class="breach-card-title">Q - S</h2>'
                               '<a href="breaches/beginner/q1.html">x</a></li>', Path("/nonexistent"))
    expect(entries == [Entry("q", "Q", "2023", "breaches/q1.html")], "cards with other attributes are still read")

    # Grouping (tools/card_finder.py), shared with the deck list page.
    def e(i: str, y: str) -> Entry:
        return Entry(i, i, y)
    groups = group_by_year([e("a", "2026"), e("b", "2025"), e("c", "2026"), e("d", "2026"),
                            e("f", "2025"), e("g", "2025"), e("h", "2024"), e("i", "2019"), e("u", "")])
    expect([(label, [x.target for x in m]) for label, m in groups]
           == [("2026", ["a", "c", "d"]), ("2025", ["b", "f", "g"]),
               ("2024 and earlier", ["h", "i"]), ("Undated", ["u"])],
           "years run newest first, and the first thin year opens one closing group")
    groups = group_by_year([e("a", "2026"), e("b", "2026"), e("c", "2026"), e("d", "2021")])
    expect([label for label, _ in groups] == ["2026", "2021"], "a closing group of one year keeps the year")
    groups = group_by_year([e("a", "2026"), e("b", "2025"), e("c", "2025"), e("d", "2025")])
    expect([label for label, _ in groups] == ["2026 and earlier"],
           "a thin newest year folds everything, rather than splitting years out of order")

    # The cross-linker must leave the generated text alone, judged with the
    # real glossary: an index whose names are every glossary key would be
    # linked somewhere if any generated text were outside a skip zone.
    try:
        import crosslink_pages as cl
        keys_to_slug, keys = cl.load_glossary_terms()
        patterns = cl.build_term_regexes(keys)
        words = " ".join(keys)
        region = "\n".join(render_region([Entry("p", words, words, "a.html", "b.html"), Entry("q", words, "")], list(INDUSTRIES)))
        expect(region.count("data-finder-query=") == len(INDUSTRIES),
               "the probe region includes a button for every industry")
        masked, _ = cl.mask_skip_zones(region)
        _, linked_words = cl.link_text_segments(masked, patterns, keys_to_slug, "")
        expect(not linked_words, "no glossary key is linked inside the generated finder")
        masked, _ = cl.mask_skip_zones(f"<p>{htmllib.escape(words, quote=False)}</p>")
        _, control_words = cl.link_text_segments(masked, patterns, keys_to_slug, "")
        expect(bool(control_words), "control: the same words in a plain paragraph are linked")
    except Exception as exc:  # noqa: BLE001 - report, never pass silently
        expect(False, f"cross-linker check could not run: {exc!r}")

    print(f"\nself-test: {len(failures)} failure(s)")
    return 1 if failures else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[1].strip())
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="exit 1 if the finder is out of step")
    mode.add_argument("--self-test", action="store_true", help="run the planted controls")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    return sync(REPO, check=args.check)


if __name__ == "__main__":
    sys.exit(main())
