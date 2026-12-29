"""
Markup for a card finder: one box holding a search field and an index of a
page's cards, grouped by year, each entry linking its card or the page the
card is about.
card-finder.js reveals the field (it ships hidden) and filters the index and
the cards together, so a reader without scripts gets a working index and no
dead search box.

This file is imported, not run. tools/sync_breach_deck_index.py
(breach-kill-chain-decks.html) and tools/sync_breach_timeline_index.py
(breach-timeline.html) call `render_finder` and write the result into their
page with `splice`, which replaces what sits between two marker comments;
`reported_date` reads a timeline card's `data-reported` date for both. The
script needs no per-page code; it reads everything from the markup rendered
here:

    data-finder-card      on each index entry: the id of its card. The cards are
                          found through these, so an entry's links can go
                          anywhere
    data-finder-text      selector for the parts of a card that are searched
    data-finder-skip      on anything inside a card that must not be searched
    data-finder-noun(s)   words for the status line ("Showing 3 of 40 decks.")
    data-finder-query     on a filter button: what it puts in the search field
    data-finder-filter    selector for the part of a card a button filters on;
                          while the field holds exactly a button's query, only
                          that part is matched, as a whole word
    data-finder-synonyms  "word=term" pairs: typing the word also finds the term

Filter buttons sit inside the search bar, so like the field they stay hidden
for a reader without scripts, who could not use them.

Every visible word in the box sits in a link, a button or a `no-glossary`
span, so tools/crosslink_pages.py (which turns glossary terms in page text
into links) never links one inside it; each tool's --self-test runs the real
cross-linker over its region to prove it.

After changing the markup here, re-run both tools, and run
tools/check_card_finder_js.py, which drives card-finder.js in a browser
against this markup.

Standard library only.
"""

from __future__ import annotations

import datetime
import html as htmllib
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Entry:
    target: str  # id of the card the entry stands for (data-finder-card)
    title: str   # plain text, unescaped
    year: str    # the year to list it under: four digits, or "" for none
    href: str = ""      # where the entry goes; "" links the card itself
    alt_href: str = ""  # the technical page, linked beside the entry's name


REPORTED_RE = re.compile(r'\bdata-reported="([^"]*)"')


def reported_date(attrs: str) -> str:
    """The card's `data-reported` date as YYYY-MM-DD, or "" when the tag has
    none or it is not a real date in that form. `attrs` is the card's opening
    tag, or the attributes in it."""
    m = REPORTED_RE.search(attrs)
    if not m or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", m.group(1)):
        return ""
    try:
        datetime.date.fromisoformat(m.group(1))
    except ValueError:
        return ""
    return m.group(1)


def _text(s: str) -> str:
    return htmllib.escape(s, quote=False)


def _attr(s: str) -> str:
    return htmllib.escape(s, quote=True)


def group_by_year(entries: list[Entry], min_group: int = 3) -> list[tuple[str, list[Entry]]]:
    """(label, entries) pairs, newest year first, entries in page order.

    Walking down from the newest year, the first year with fewer than
    `min_group` entries opens one closing group that also takes every older
    year ("2020 and earlier"), so a tail of one-entry years does not become
    a stack of one-line groups. A closing group of one year keeps that year as
    its label. Cards with no year come last, as "Undated"."""
    by_year: dict[str, list[Entry]] = {}
    for e in entries:
        by_year.setdefault(e.year, []).append(e)
    years = sorted((y for y in by_year if y), reverse=True)
    groups: list[tuple[str, list[Entry]]] = []
    for i, y in enumerate(years):
        if len(by_year[y]) < min_group:
            tail = years[i:]
            members = [e for e in entries if e.year in tail]
            groups.append((y if len(tail) == 1 else f"{y} and earlier", members))
            break
        groups.append((y, by_year[y]))
    if "" in by_year:
        groups.append(("Undated", by_year[""]))
    return groups


def _item(e: Entry) -> str:
    """One index entry. The second link carries `data-technical`, which keeps
    tools/sync_beginner_links.py from pointing it at the beginner page, and
    its accessible name says which entry it belongs to."""
    href = e.href or f"#{e.target}"
    alt = (f' <a class="card-finder-alt" href="{_attr(e.alt_href)}" data-technical'
           f' aria-label="Technical version: {_attr(e.title)}">Technical</a>') if e.alt_href else ""
    return f'<li data-finder-card="{_attr(e.target)}"><a href="{_attr(href)}">{_text(e.title)}</a>{alt}</li>'


def _slug(label: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")


def render_finder(
    entries: list[Entry],
    *,
    input_id: str,
    id_prefix: str,
    label: str,
    placeholder: str,
    index_label: str,
    noun: str,
    nouns: str,
    text_selector: str,
    min_group: int = 3,
    filters: Sequence[str] = (),
    filter_label: str = "",
    synonyms: Mapping[str, str] | None = None,
    filter_selector: str = "",
    order_note: str = "",
) -> list[str]:
    """The finder's lines, before indentation.

    `filters` become buttons under the field, in the order given, each
    putting its own text in the field; `filter_label` names the row.
    `filter_selector` names the part of a card the buttons filter on, so a
    pressed "Crypto" finds the cards tagged Crypto and not a card whose
    summary says "cryptographically".
    `synonyms` maps a folded word a reader might type to the folded term it
    should also find.

    `order_note` is a sentence above the groups saying how they are ordered.

    The index is a <div> with the navigation role rather than a <nav>:
    style.css styles bare `nav ul` and `nav a` for the site header, and those
    rules would lay the index out as a header menu. Being a <div>, it is not a
    cross-linker skip zone either, which is why the labels carry
    `no-glossary`."""
    syn_attr = ""
    if synonyms:
        pairs = " ".join(f"{w}={t}" for w, t in sorted(synonyms.items()))
        syn_attr = f' data-finder-synonyms="{_attr(pairs)}"'
    if filter_selector:
        syn_attr = f' data-finder-filter="{_attr(filter_selector)}"' + syn_attr
    lines = [
        f'<div class="card-finder" data-finder-text="{_attr(text_selector)}"'
        f' data-finder-noun="{_attr(noun)}" data-finder-nouns="{_attr(nouns)}"{syn_attr}>',
        '    <div class="card-finder-filter is-hidden" role="search">',
        f'        <label for="{input_id}" class="visually-hidden"><span class="no-glossary">{_text(label)}</span></label>',
        '        <div class="search-wrapper">',
        f'            <input type="text" class="card-finder-input" id="{input_id}" placeholder="{_attr(placeholder)}"'
        ' autocomplete="off" spellcheck="false">',
        "        </div>",
    ]
    if filters:
        label_id = f"{id_prefix}-filter-label"
        lines += [
            f'        <div class="card-finder-buttons" role="group" aria-labelledby="{label_id}">',
            f'            <span class="card-finder-buttons-label" id="{label_id}"><span class="no-glossary">'
            f"{_text(filter_label)}</span></span>",
            *[f'            <button type="button" class="filter-btn card-finder-btn" data-finder-query="{_attr(f)}"'
              f' aria-pressed="false"><span class="no-glossary">{_text(f)}</span></button>' for f in filters],
            "        </div>",
        ]
    lines += [
        '        <p class="card-finder-status"><span class="card-finder-count" role="status"></span>'
        ' <button class="clear-search-btn card-finder-clear is-hidden" type="button">Clear the search</button></p>',
        "    </div>",
        f'    <div class="card-finder-index" role="navigation" aria-label="{_attr(index_label)}">',
    ]
    if order_note:
        lines.append(f'        <p class="card-finder-order"><span class="no-glossary">{_text(order_note)}</span></p>')
    for group_label, members in group_by_year(entries, min_group):
        gid = f"{id_prefix}-{_slug(group_label)}"
        lines += [
            '        <div class="card-finder-group">',
            f'            <p class="card-finder-year" id="{gid}"><span class="no-glossary">{_text(group_label)}</span></p>',
            f'            <ul class="card-finder-list" aria-labelledby="{gid}">',
            *[f"                {_item(e)}" for e in members],
            "            </ul>",
            "        </div>",
        ]
    lines += ["    </div>", "</div>"]
    return lines


def splice(page_html: str, start: str, end: str, region: list[str], page: str) -> str:
    """page_html with everything between the two marker lines replaced by
    region, indented to match the start marker. Raises ValueError on bad
    markers."""
    starts = page_html.count(start)
    ends = page_html.count(end)
    if starts != 1 or ends != 1:
        raise ValueError(f"{page} needs exactly one {start} and one {end} (found {starts} and {ends})")
    m = re.search(r"^([ \t]*)" + re.escape(start) + r"[ \t]*\n(.*?)^[ \t]*" + re.escape(end), page_html, re.S | re.M)
    if not m:
        raise ValueError(f"{page}: {start} and {end} must each sit on a line of their own, start first")
    indent = m.group(1)
    body = "".join(f"{indent}{ln}\n" if ln else "\n" for ln in region)
    return page_html[: m.start(2)] + body + page_html[m.start(2) + len(m.group(2)):]
