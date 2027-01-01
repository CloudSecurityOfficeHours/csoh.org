#!/usr/bin/env python3
"""
Beginner kill chain slide decks: the beginner kind of the shared deck builder.

A beginner page (breaches/beginner/<slug>.html) is the plain-language
version of the kill chain page breaches/<slug>.html: the same breach, told
step by step with each new word explained. Each beginner page can have a
slide deck, written as an outline in tools/decks/beginner/<slug>.deck and
built with tools/beginner_deck_render.py. The parser, style limits, mapping,
stamping, staleness and build loop are build_breach_decks.py's, run with the
BEGINNER DeckKind; this module adds the beginner page model and the page
gate. tools/DECKS_README.md describes the whole deck system, including the
upload and review steps no tool does.

Usage, in the order a deck goes through the modes:

    python3 tools/build_beginner_decks.py --extract SLUG
        Print the beginner page's parts in page order (summary, stats,
        ideas, route, steps, defenses, sources): the text an outline is
        written from. Writes nothing.
    python3 tools/build_beginner_decks.py --check
        The gate described below, on every outline, every beginner page's
        deck line and the breach-timeline.html strips. Exits 1 on any
        finding. Writes nothing.
    python3 tools/build_beginner_decks.py --build SLUG [SLUG ...]
        Render the named outlines to tools/decks/beginner/build/<slug>.pptx
        (git-ignored) and verify each saved file. An outline with any
        --check finding is refused. Needs python-pptx and Pillow, and
        Playwright's Chromium to render the page's map when its picture
        is not already cached.
    python3 tools/build_beginner_decks.py --record SLUG PRES_ID
        Once the deck is public on Google Slides: write its presentation
        id, the outline and page hashes and today's date into the mapping
        (tools/decks/beginner/published.json), then stamp as --stamp does.
        An outline with any --check finding is refused and nothing is
        written.
    python3 tools/build_beginner_decks.py --stamp
        Rewrite the deck links from the mapping: the deck line on each
        beginner page and the strips on breach-timeline.html. It plans
        every file first and writes none when one cannot be stamped.
    python3 tools/build_beginner_decks.py --stale [--published-only]
        List each published deck whose outline or page changed since
        --record, and each outline never published (--published-only
        leaves those out). Exits 0 whether or not a deck is stale.
    python3 tools/build_beginner_decks.py --status
        List each beginner page with whether it has an outline and a
        published deck.
    python3 tools/build_beginner_decks.py --self-test
    python3 tools/build_beginner_decks.py --self-test-render
        Run the built-in cases, which plant defects and assert that each is
        reported. --self-test-render runs beginner_deck_render.py's cases
        and needs what --build needs.

--self-test, --check and --extract use the standard library only.
.github/workflows/validate-html.yml runs --self-test and --check and fails
on either. It also runs --stale --published-only, as a step that reports each
stale deck as a warning and never fails.

After --record, run tools/build_deck_notes.py --build, which makes the PDF
with speaker notes under slides/ and lists it in tools/decks/notes.json;
then --stamp, since the deck links name that PDF only once notes.json lists
it under the deck's presentation id; then tools/sync_breach_deck_index.py,
which rewrites the deck list on breach-kill-chain-decks.html from this
mapping and the technical decks'; and --check last.

Outline format (what differs from a breach outline):

    title: <the incident's short name>
    page: breaches/beginner/<slug>.html
    as-of: YYYY-MM-DD
    promise: <one plain sentence>

    == <slide heading>
    layout: step
    stage: 01                    (the page's two-digit step number)
    phase: Getting a Password    (the step's label after "Step 1: ")
    What happened, in prose.
    picture: <the "Picture it like this" analogy>
    why: <the "Why it worked" line>             (optional)
    word: <term> | <what it means>              (none to three)
    notes:
    The script, ending with the page's own line for the step.

- Layouts: text, stats, step, ideas, route, words, defenses, figure,
  compare, question, answer and links. Control lines: layout, stage, phase,
  figure and caption.
- ideas: "idea: <name> | <one plain line>", two to five a slide.
  route: "point: <text>", three to eight. words: "word: <term> | <meaning>",
  three to eight. defenses: "defense: <step label> | <what> | <how>", two
  to four, the label exactly as the page's def-step reads ("Step 1",
  "Steps 2 and 3", "Steps 2 to 4").
- figure: the page's map, "figure: pl-map-title" and "caption: none" (the
  route slide carries the legend).

The gate (--check) holds a deck to its beginner page: every number in
digits and every quoted phrase of two or more words (straight or curly
double quotes) is on the page; no ATT&CK ID shows on a slide except as the
label of one of the page's Primary Sources on the row linking it, and the
notes give only IDs the page gives (a step slide's notes, only that step's);
there is one step slide per page step, in the page's order, each phase:
the step's label; the ideas and defense labels are the page's, all of
them, in order, and where the page gives one label to several defenses,
each line pairs with a different one of them, in order, by the words they
share (a writer shortens a defense, so not word for word); the route has as
many points as the map legend; every word is one the page defines or a
glossary.html term; the one figure slide shows the map with no caption;
every link is a Primary Source, the technical page or a csoh.org page in
the tree, and one links the technical page; there is a question slide and
an answer slide; slide text and, separately, notes read at Flesch-Kincaid
grade GRADE_LIMIT or lower with no sentence over SENTENCE_LIMIT words,
measured as the add-beginner-kill-chain skill's check_page.py measures the
page; and the Wiz disclosure rule of the topic decks.

--stamp writes the deck line (a <p> carrying data-beginner-deck) on its own
line at the end of the page's inc-header, the header block at the top of the
page, after the stats. It also rewrites the breach-timeline.html strips (the
two lines carrying data-breach-hub-deck on a card) through
build_breach_decks.timeline_plan, which reads both mappings: a chain's
beginner deck leads its strip and the technical deck's PDF follows.
build_breach_decks.py writes the strips through the same function, so either
tool's --stamp or --record leaves them the same.

published.json maps each slug to its id, outline_sha256, page_sha256 and
the publish date. The page hash covers the page's visible main text
without its deck line, reading-level switch, page finder, pager or glossary
link markup, so a cross-linking run never marks a deck stale.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from itertools import permutations
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_breach_decks as bbd  # noqa: E402
import build_topic_decks as btd  # noqa: E402
from build_breach_decks import OutlineError, _capture, _plant, _rooted, _run_cases  # noqa: E402

BEGINNER_DECK_ATTR = "data-beginner-deck"
# Every beginner page's map: the id of its SVG's <title>, which keys the
# figure (the figure element itself has no id).
MAP_FIGURE = "pl-map-title"
# The reading level the skill holds the page to, and so the slides.
GRADE_LIMIT = 9.5
SENTENCE_LIMIT = 38
TECHNICAL_URL = "https://csoh.org/breaches/{slug}.html"


@dataclass
class BStep:
    num: str
    # The phase label's text after "Step N: ", its icon dropped.
    label: str
    title: str
    # The visible text of the whole step: every paragraph, any comparison
    # figure, the analogy, the reason, its new words and its closing line.
    text: str
    # The IDs on its closing "On the technical page" line.
    techniques: set[str] = field(default_factory=set)
    # Its "New words" (term, definition), in page order.
    words: list[tuple[str, str]] = field(default_factory=list)
    # The label on its plain-why paragraph ("Why it worked"), or "" when the
    # step has none. A deck's why panel always reads "Why it worked".
    why_label: str = ""


@dataclass
class BeginnerPage:
    path: str
    # Keyed by two-digit step number, in page order.
    steps: dict[str, BStep]
    # The "ideas to know first" names, icon dropped, in page order.
    ideas: list[str]
    # Every New words term and idea name, lower-cased, each also without
    # its parenthesis.
    words: set[str]
    # The map's numbered route.
    legend: list[str]
    # The def-step labels, in page order.
    defenses: list[str]
    # Normalized Primary Source href -> its label.
    sources: dict[str, str]
    numbers: set[str]
    techniques: set[str]
    links: set[str]
    # The visible main text, whitespace collapsed, quotes straightened.
    text: str
    # Each defense's def-step label and its text after the label, in page
    # order (what defenses lists the labels of).
    defense_items: list[tuple[str, str]] = field(default_factory=list)


# ---------------------------------------------------------------------------
# The page model.
# ---------------------------------------------------------------------------

# Curly quotes and apostrophes read as straight ones, on the page and in an
# outline alike, so a phrase quoted either way matches the other.
STRAIGHTEN = str.maketrans({"\u201c": '"', "\u201d": '"', "\u2018": "'", "\u2019": "'"})
BEGINNER_DECK_LINE_RE = bbd.deck_line_re(BEGINNER_DECK_ATTR)
PRIMER_ICON_RE = re.compile(r"<span\b[^>]*" + btd._class_re("primer-icon") + r"[^>]*>.*?</span\s*>", re.S | re.I)
LABEL_SPAN_RE = re.compile(r"<span\b[^>]*" + btd._class_re("plain-label") + r"[^>]*>(.*?)</span\s*>", re.S | re.I)
# The one label a deck's why panel can carry.
WHY_WORKED = "Why it worked"
# "Step 3: Looking Around Inside", once its icon is dropped.
STEP_LABEL_RE = re.compile(r"Step\s+(\d+)\s*:\s*(.+)")
LI_RE = re.compile(r"<li\b[^>]*>(.*?)</li\s*>", re.S | re.I)
DT_DD_RE = re.compile(r"<dt\b[^>]*>(.*?)</dt\s*>\s*<dd\b[^>]*>(.*?)</dd\s*>", re.S | re.I)
H4_RE = re.compile(r"<h4\b[^>]*>(.*?)</h4\s*>", re.S | re.I)
A_RE = re.compile(r"<a\b([^>]*)>(.*?)</a\s*>", re.S | re.I)
HREF_RE = re.compile(r'\bhref="([^"]*)"')
PRIMARY_SOURCES = "Primary Sources"
# A parenthesis in a term, "SaaS (software as a service)".
PAREN_RE = re.compile(r"\s*\([^()]*\)")
# Tags that end a line in --extract.
BLOCK_TAG_RE = re.compile(
    r"</?(?:p|div|li|ol|ul|dl|dt|dd|figcaption|h[1-6]|section|table|tr|br)\b[^>]*>", re.I)
FIGURE_OPEN_RE = re.compile(r"<figure\b[^>]*>", re.I)
FIGURE_CLOSE_RE = re.compile(r"</figure\s*>", re.I)


def _open_re(tag: str, cls: str) -> re.Pattern[str]:
    """The opening tag of a <tag> holding cls as one whole class; group 1
    is the tag name, as btd._element_end and btd._drop want it."""
    return re.compile(rf"<({tag})\b[^>]*" + btd._class_re(cls) + r"[^>]*>", re.I)


def _inner(html: str, tag: str, cls: str) -> list[str]:
    """The inner HTML of every <tag class="cls"> in html, in page order,
    counting nested elements of the same tag; one found inside another is
    part of it, not listed again."""
    rx = _open_re(tag, cls)
    out: list[str] = []
    pos = 0
    while (m := rx.search(html, pos)) is not None:
        end = btd._element_end(html, m)
        close = html.rfind("<", m.end(), end)
        out.append(html[m.end(): close if close >= m.end() else end])
        pos = end
    return out


def _plain(fragment: str) -> str:
    """Visible text of fragment on one line, quotes straightened."""
    return bbd._strip_tags(fragment).translate(STRAIGHTEN)


def _norm(text: str) -> str:
    """An outline value as the gate compares it with the page."""
    return " ".join(text.translate(STRAIGHTEN).split())


def _term_keys(term: str) -> set[str]:
    """A term lower-cased, and also without its parenthesis."""
    key = _norm(term).lower().rstrip(":").strip()
    bare = " ".join(PAREN_RE.sub("", key).split())
    return {k for k in (key, bare) if k}


def _visible_html(html: str) -> str:
    """The page without what a deck never restates and other tools
    rewrite: its beginner deck line, reading-level switch and pager.
    bbd._main_html drops the page finder."""
    return BEGINNER_DECK_LINE_RE.sub("", bbd.READING_LEVEL_RE.sub("", bbd.PAGER_RE.sub("", html)))


def _steps(main: str, path: str) -> list[tuple[str, str]]:
    """Each step's phase label and its kc-step HTML, in page order: the
    steps of the kill chain, before its defenses. Raises OutlineError when
    there is no kill chain, it has no step, or a step has no phase label of
    its own."""
    chains = _inner(main, "div", "kill-chain")
    if not chains:
        raise OutlineError(f"{path}: has no kill chain (<div class=\"kill-chain\">)")
    region = chains[0]
    stop = _open_re("div", "def-box").search(region)
    region = region[: stop.start() if stop else len(region)]
    labels = [(m.start(), m.group(1)) for m in bbd.PHASE_LBL_RE.finditer(region)]
    out: list[tuple[str, str]] = []
    last = -1
    for m in bbd.STEP_OPEN_RE.finditer(region):
        nxt = bbd.STEP_END_RE.search(region, m.start() + 1)
        chunk = region[m.start(): nxt.start() if nxt else len(region)]
        label = next((t for pos, t in reversed(labels) if last < pos < m.start()), None)
        if label is None:
            raise OutlineError(f"{path}: a step has no phase label of its own above it")
        out.append((label, chunk))
        last = m.start()
    if not out:
        raise OutlineError(f"{path}: its kill chain has no steps")
    return out


def _step(label_html: str, chunk: str, path: str) -> BStep:
    """One step, read from its phase label and kc-step HTML. Raises
    OutlineError when it has no step-num, or its label is not
    "Step N: <label>" for its own number."""
    num = bbd.STEP_NUM_RE.search(chunk)
    if num is None:
        raise OutlineError(f"{path}: a step has no step-num")
    lbl = _plain(label_html)
    lbl = lbl[next((i for i, ch in enumerate(lbl) if ch.isalnum()), len(lbl)):]
    m = STEP_LABEL_RE.fullmatch(lbl)
    if m is None or int(m.group(1)) != int(num.group(1)):
        raise OutlineError(
            f"{path}: step {num.group(1)}'s phase label {lbl!r} is not 'Step {int(num.group(1))}: <label>'")
    title = bbd.STEP_TITLE_RE.search(chunk)
    pro = _inner(chunk, "p", "plain-pro")
    words = [
        (_plain(dt).rstrip(":").strip(), _plain(dd))
        for box in _inner(chunk, "div", "plain-words")
        for dt, dd in DT_DD_RE.findall(box)
    ]
    why = _inner(chunk, "p", "plain-why")
    why_label = ""
    if why and (lm := LABEL_SPAN_RE.search(why[0])) is not None:
        why_label = _plain(lm.group(0))
    return BStep(
        num=num.group(1),
        label=m.group(2).strip(),
        title=_plain(title.group(1)) if title else "",
        text=_plain(chunk),
        techniques=bbd.technique_ids(" ".join(_plain(p) for p in pro)),
        words=words,
        why_label=why_label,
    )


def _idea_rows(main: str) -> list[tuple[str, str, str]]:
    """Each idea's name (icon dropped), definition and glossary line."""
    rows = []
    for box in _inner(main, "ul", "plain-primer"):
        for li in LI_RE.findall(box):
            name = _inner(li, "p", "primer-name")
            if not name:
                continue
            definition, aka = _inner(li, "p", "primer-def"), _inner(li, "p", "primer-aka")
            rows.append((
                _plain(PRIMER_ICON_RE.sub("", name[0])),
                _plain(definition[0]) if definition else "",
                _plain(aka[0]) if aka else "",
            ))
    return rows


def _defense_rows(main: str) -> list[tuple[str, str]]:
    """Each defense's def-step label and the rest of its text."""
    rows = []
    for item in _inner(main, "div", "def-item"):
        label = _inner(item, "span", "def-step")
        rest = btd._drop(item, _open_re("span", "def-step"))
        rows.append((_plain(label[0]) if label else "", _plain(rest)))
    return rows


def _source_rows(main: str) -> list[tuple[str, str]]:
    """The Primary Sources box's (href, label) pairs, as the page writes
    them."""
    for box in _inner(main, "div", "src-box"):
        head = H4_RE.search(box)
        if head and _plain(head.group(1)) == PRIMARY_SOURCES:
            return [
                (HREF_RE.search(attrs).group(1), _plain(label))
                for attrs, label in A_RE.findall(box)
                if HREF_RE.search(attrs)
            ]
    return []


def parse_beginner_page(html: str, path: str) -> BeginnerPage:
    """Read a beginner page's <main>: its steps, ideas, map legend,
    defenses, Primary Sources, numbers, technique IDs, links and text.
    Raises OutlineError when it has no <main> or no kill chain, or a step
    cannot be read."""
    main = bbd._main_html(_visible_html(html))
    steps = {s.num: s for s in (_step(lbl, chunk, path) for lbl, chunk in _steps(main, path))}
    ideas = [name for name, _d, _a in _idea_rows(main)]
    words: set[str] = set()
    for term in ideas + [t for s in steps.values() for t, _d in s.words]:
        words |= _term_keys(term)
    legend = [_plain(li) for box in _inner(main, "ol", "plain-legend") for li in LI_RE.findall(box)]
    base = bbd.SITE + path
    text = _plain(main)
    defense_items = _defense_rows(main)
    return BeginnerPage(
        path=path,
        steps=steps,
        ideas=ideas,
        words=words,
        legend=legend,
        defenses=[label for label, _rest in defense_items],
        sources={bbd.normalize_url(href, base): label for href, label in _source_rows(main)},
        numbers=bbd.number_tokens(text),
        techniques=bbd.technique_ids(text),
        links={
            bbd.normalize_url(h, base) for h in bbd.HREF_RE.findall(main)
            if h.strip() and not h.strip().startswith(("#", "mailto:", "javascript:"))
        },
        text=text,
        defense_items=defense_items,
    )


GLOSSARY_DT_RE = re.compile(r'<dt\b[^>]*\bid="term-[^"]*"[^>]*>(.*?)</dt\s*>', re.S | re.I)


def glossary_terms(root: Path) -> set[str]:
    """Every glossary.html term under root, lower-cased, each also without
    its parenthesis ("iaas (infrastructure as a service)" and "iaas").
    Empty when there is no glossary."""
    path = root / "glossary.html"
    if not path.is_file():
        return set()
    out: set[str] = set()
    for dt in GLOSSARY_DT_RE.findall(path.read_text(encoding="utf-8")):
        out |= _term_keys(bbd._strip_tags(dt))
    return out


# ---------------------------------------------------------------------------
# Reading level. syllables and sentences are copied from
# ~/.claude/skills/add-beginner-kill-chain/scripts/check_page.py, which
# measures the page; WORD_RE and grade are the word pattern and the formula
# of its running_grade. They must stay the same measure, so the slides are
# held to the reading level the page is. The skill's folder is in no
# repository, so CI cannot import it.
# ---------------------------------------------------------------------------

WORD_RE = re.compile(r"[A-Za-z][A-Za-z'’-]*")


def syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and not w.endswith(("le", "ee")) and n > 1:
        n -= 1
    return max(n, 1)


def sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])[\"')\]]*\s+(?=[\"'(\[]*[A-Z0-9])", text) if re.search(r"[A-Za-z]", s)]


def grade(sents: list[str]) -> float:
    """Flesch-Kincaid grade over sents."""
    words = [w for s in sents for w in WORD_RE.findall(s)]
    if not sents or not words:
        return 0.0
    return 0.39 * len(words) / len(sents) + 11.8 * sum(syllables(w) for w in words) / len(words) - 15.59


def reading_findings(where: str, texts: list[str]) -> list[str]:
    """A finding when texts, read as one body, score above GRADE_LIMIT, and
    one per sentence over SENTENCE_LIMIT words."""
    sents = [s for t in texts for s in sentences(t)]
    out: list[str] = []
    score = grade(sents)
    if score > GRADE_LIMIT:
        out.append(f"{where}: scores grade {score:.1f}; the limit is {GRADE_LIMIT}. "
                   "Shorten sentences and swap long words")
    for s in sents:
        n = len(s.split())
        if n > SENTENCE_LIMIT:
            out.append(f"{where}: a {n}-word sentence (limit {SENTENCE_LIMIT}): {s[:80]!r}")
    return out


# The typed fields read as running text, by key: what check_page.py reads
# on the page (definitions, analogies, reasons, defenses), never a name, a
# term, a step label, a stat or a link. A route point is a sentence the
# slide shows in place of the map's caption, so it counts too.
RUNNING_FIELDS: dict[str, slice] = {
    "picture": slice(0, 1),
    "why": slice(0, 1),
    "word": slice(1, 2),
    "idea": slice(1, 2),
    "point": slice(0, 1),
    "defense": slice(1, 3),
}


def _running_text(s: bbd.BSlide) -> list[str]:
    out = [*s.paragraphs, *s.bullets]
    for key, cols in RUNNING_FIELDS.items():
        for row in s.items.get(key, []):
            out += row[cols]
    return out


# ---------------------------------------------------------------------------
# The gate.
# ---------------------------------------------------------------------------

# A phrase in double quotes, once curly quotes are straightened. Single
# quotes are never read as quote marks, so an apostrophe ("Uber's") is
# never a quote.
QUOTE_RE = re.compile(r'"([^"]+)"')


def quote_findings(where: str, texts: list[str], page: BeginnerPage) -> list[str]:
    """Each phrase of two or more words in double quotes (straight or
    curly) that is not on the page word for word, starting and ending on
    whole words. A comma, period, colon or semicolon closing the phrase
    inside its quotes is not compared."""
    out: list[str] = []
    seen: set[str] = set()
    for text in texts:
        for m in QUOTE_RE.finditer(text.translate(STRAIGHTEN)):
            quoted = " ".join(m.group(1).split())
            core = quoted.rstrip(",.;:")
            on_page = re.search(r"(?<!\w)" + re.escape(core) + r"(?!\w)", page.text)
            if len(core.split()) < 2 or on_page or quoted in seen:
                continue
            seen.add(quoted)
            out.append(f'{where}: quoted words "{quoted}" are not on the page word for word')
    return out


def _number_findings(where: str, texts: list[str], page: BeginnerPage) -> list[str]:
    """Each number in digits in texts that the page does not carry, by the
    breach gate's normalization."""
    out: list[str] = []
    seen: set[str] = set()
    for text in texts:
        for m in bbd.NUMBER_RE.finditer(text):
            raw = m.group(0)
            if bbd._normalize_number(raw) not in page.numbers and raw not in seen:
                seen.add(raw)
                out.append(f"{where}: number {raw} is not on the page")
    return out


def _shown_ids(s: bbd.BSlide, page: BeginnerPage) -> list[str]:
    """Technique IDs the slide shows, less the label of a Primary Source on
    the links row that links that source."""
    texts = [s.heading, *s.paragraphs, *s.bullets]
    for key, rows in s.items.items():
        for row in rows:
            if key == "link":
                if page.sources.get(bbd.normalize_url(row[1])) != _norm(row[0]):
                    texts.append(row[0])
            else:
                texts += row
    return sorted({tid for t in texts for tid in bbd.TECHNIQUE_RE.findall(t)})


def _technique_on_slide(where: str, tid: str) -> str:
    return (f"{where}: technique {tid} is on the slide; an ATT&CK ID goes in the notes, or labels one of "
            "the page's Primary Sources on the row linking it")


def _csoh_page_exists(url: str) -> bool:
    """Whether url is a csoh.org page in the tree (a .html file, a clean URL
    for one, or a folder's index.html)."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or (parts.hostname or "").lower() not in ("csoh.org", "www.csoh.org"):
        return False
    rel = parts.path.lstrip("/")
    if not rel or rel.endswith("/"):
        rel += "index.html"
    root = bbd.ROOT.resolve()
    for cand in (rel, rel + ".html"):
        path = (root / cand).resolve()
        if path.suffix == ".html" and path.is_relative_to(root) and path.is_file():
            return True
    return False


def _and(names: list[str]) -> str:
    """"a", "a and b", "a, b and c"."""
    return names[0] if len(names) < 2 else ", ".join(names[:-1]) + " and " + names[-1]


def _sequence_findings(where: str, what: str, got: list[str], want: list[str], line: str,
                       show=repr) -> list[str]:
    """The deck's entries that are on the page (got, in deck order) against
    the page's (want): each one the deck lacks, each it repeats, and the
    order, once both hold the same entries. An entry not on the page is the
    slide's own finding. line names what carries one entry on a slide, and
    show writes an entry in a message."""
    if got == want:
        return []
    out: list[str] = []
    missing = Counter(want) - Counter(got)
    extra = Counter(got) - Counter(want)
    absent = [show(x) for x in dict.fromkeys(want) if x in missing and x not in got]
    short = [show(x) for x in dict.fromkeys(want) if x in missing and x in got]
    if absent:
        many = len(absent) > 1
        out.append(f"{where}: the page's {what}{'s' if many else ''} {_and(absent)} "
                   f"{'have' if many else 'has'} no {line}")
    if short:
        out.append(f"{where}: {what} {_and(short)} {'have' if len(short) > 1 else 'has'} fewer {line}s "
                   "than the page has entries for it")
    if extra:
        names = [show(x) for x in dict.fromkeys(got) if x in extra]
        out.append(f"{where}: {what} {_and(names)} {'have' if len(names) > 1 else 'has'} more {line}s "
                   "than the page has entries for it")
    if not missing and not extra:
        out.append(f"{where}: the {line}s run {', '.join(map(show, got))}; the page's order is "
                   f"{', '.join(map(show, want))}")
    return out


# Words that say nothing about which defense a line is.
STOPWORDS = frozenset("""
about after also and any are because been before being both but can cannot could did does doing each
even every for from had has have how into its just may might more most must not now off once only other
our out over own same should since some still such than that the their them then there these they this
those too under until very was way were what when where which while who why will with would you your
""".split())


def _content_words(text: str) -> set[str]:
    """text's words that carry meaning: lower-cased, three letters or more,
    stopwords dropped."""
    return {w for w in re.findall(r"[a-z0-9]+", text.translate(STRAIGHTEN).lower())
            if len(w) > 2 and w not in STOPWORDS}


def _lead(text: str) -> str:
    """A defense's first sentence, its "what", to name it in a message."""
    first = sentences(text)
    return (first[0] if first else text)[:80]


def _defense_pairing_findings(slides: list[bbd.BSlide], page: BeginnerPage) -> list[str]:
    """For each def-step label the page gives to two or more defenses, and
    the deck to as many lines: pair each line (its what and how) with the
    page defense sharing the most content words, one for one. A writer
    shortens and rewords a defense, so the words decide, never the exact
    text. One finding per label when two lines pair with the same page
    defense or a line pairs with none (a defense shown twice or dropped),
    and one when the pairs run out of the page's order."""
    rows = [(s, _norm(r[0]), " ".join(r[1:3])) for s in slides for r in s.items.get("defense", [])]
    out: list[str] = []
    for label in dict.fromkeys(page.defenses):
        items = [text for lbl, text in page.defense_items if lbl == label]
        mine = [(s, text) for s, lbl, text in rows if lbl == label]
        if len(items) < 2 or len(mine) != len(items):
            continue
        item_words = [_content_words(t) for t in items]
        cands: list[set[int]] = []
        for _s, text in mine:
            scores = [len(_content_words(text) & w) for w in item_words]
            best = max(scores)
            cands.append({j for j, n in enumerate(scores) if n == best} if best else set())
        pairings = [perm for perm in permutations(range(len(items)))
                    if all(perm[i] in cands[i] for i in range(len(items)))]
        if tuple(range(len(items))) in pairings:
            continue
        if pairings:
            perm = pairings[0]
            i = next(i for i, j in enumerate(perm) if j != i)
            out.append(f"{mine[i][0].where}: the {label!r} defense lines run out of the page's order: "
                       f"{_lead(mine[i][1])!r} is its {label!r} defense {perm[i] + 1} of {len(items)}; the "
                       f"page's order is {', '.join(repr(_lead(t)) for t in items)}")
            continue
        parts: list[str] = []
        first_bad = None
        taken: dict[int, int] = {}
        for i, cand in enumerate(cands):
            if not cand:
                parts.append(f"{_lead(mine[i][1])!r} shares no words with any of them")
                first_bad = first_bad if first_bad is not None else i
            elif len(cand) == 1:
                j = next(iter(cand))
                if j in taken:
                    a, b = _lead(mine[taken[j]][1]), _lead(mine[i][1])
                    who = "two lines" if a == b else f"{a!r} and {b!r}"
                    parts.append(f"{who} both match {_lead(items[j])!r}")
                    first_bad = first_bad if first_bad is not None else i
                else:
                    taken[j] = i
        matched = set().union(*cands)
        parts += [f"the page's {_lead(items[j])!r} has no line" for j in range(len(items)) if j not in matched]
        s = mine[first_bad if first_bad is not None else 0][0]
        out.append(f"{s.where}: the {label!r} defense lines do not pair one for one with the page's {label!r} "
                   f"defenses: {'; '.join(parts) or 'several lines match the same defenses equally'}")
    return out


def _slide_findings(s: bbd.BSlide, page: BeginnerPage, glossary: set[str], technical: str) -> list[str]:
    out: list[str] = []
    texts = bbd._slide_text_fields(s)
    out += _number_findings(s.where, texts, page)
    out += quote_findings(s.where, texts, page)
    out += [_technique_on_slide(s.where, tid) for tid in _shown_ids(s, page)]

    step = page.steps.get(s.stage) if s.layout == "step" and s.stage else None
    allowed = step.techniques if step is not None else page.techniques
    for tid in sorted({tid for n in s.notes for tid in bbd.TECHNIQUE_RE.findall(n)}):
        if tid not in allowed:
            on = f"on step {s.stage} of the page" if step is not None else "on the page"
            out.append(f"{s.where}: the notes name technique {tid}, which is not {on}")

    if s.layout == "step" and s.stage:
        if step is None:
            out.append(f"{s.where}: step {s.stage} is not a step on {page.path}; its steps are "
                       f"{', '.join(page.steps)}")
        elif s.phase and _norm(s.phase) != step.label:
            out.append(f"{s.where}: phase {_norm(s.phase)!r} is not step {s.stage}'s label on the page, "
                       f"{step.label!r}")
    if step is not None and s.items.get("why") and step.why_label != WHY_WORKED:
        out.append(f"{s.where}: step {s.stage} has a why: line, but the page labels that reason "
                   f"{step.why_label!r}; the why panel reads {WHY_WORKED!r}, so keep a different reason in the notes")
    for row in s.items.get("idea", []):
        if _norm(row[0]) not in page.ideas:
            out.append(f"{s.where}: idea {_norm(row[0])!r} is not one of the page's ideas to know first")
    for row in s.items.get("word", []):
        key = _norm(row[0]).lower()
        if key not in page.words and key not in glossary:
            out.append(f"{s.where}: word {_norm(row[0])!r} is neither one the page defines (its ideas and "
                       "New words) nor a glossary.html term")
    for row in s.items.get("defense", []):
        if _norm(row[0]) not in page.defenses:
            out.append(f"{s.where}: defense label {_norm(row[0])!r} is not a def-step label on the page")
    if s.layout == "figure":
        if s.figure != MAP_FIGURE:
            out.append(f"{s.where}: figure {s.figure!r} is not the map; a beginner deck's figure slide shows "
                       f"{MAP_FIGURE}")
        if s.caption is None or _norm(s.caption) != btd.NO_CAPTION:
            out.append(f"{s.where}: the map slide takes caption: {btd.NO_CAPTION}; the route slide carries "
                       "the legend")
    for row in s.items.get("link", []):
        url = bbd.normalize_url(row[1])
        if url not in page.sources and url != technical and not _csoh_page_exists(url):
            out.append(f"{s.where}: link {row[1]} is not one of the page's Primary Sources, the technical "
                       "page or a csoh.org page in the tree")
    return out


def beginner_page_findings(deck: bbd.BDeck, html: str, today: date | None = None) -> list[str]:
    """Every way the deck says something its beginner page does not, or
    breaks a beginner deck rule (see the module docstring). Raises
    OutlineError when the page cannot be read."""
    where = f"{deck.slug}.deck"
    out: list[str] = []
    want_page = bbd.page_rel(deck.slug, BEGINNER)
    if deck.page != want_page:
        out.append(f"{where}: page must be {want_page}, got {deck.page}")
    if date.fromisoformat(deck.as_of) > (today or date.today()):
        out.append(f"{where}: as-of {deck.as_of} is in the future")
    page = parse_beginner_page(html, deck.page)
    topic = btd.parse_topic_page(html, deck.page)
    technical = bbd.normalize_url(TECHNICAL_URL.format(slug=deck.slug))

    # The generated cover shows the title and promise.
    for name, value in (("title", deck.title), ("promise", deck.promise)):
        out += _number_findings(f"{where}: {name}", [value], page)
        out += quote_findings(f"{where}: {name}", [value], page)
        out += [_technique_on_slide(f"{where}: {name}", t) for t in sorted(set(bbd.TECHNIQUE_RE.findall(value)))]

    glossary = glossary_terms(bbd.ROOT)
    for s in deck.slides:
        out += _slide_findings(s, page, glossary, technical)

    by = {lay: [s for s in deck.slides if s.layout == lay] for lay in BEGINNER.layouts}
    stages = [s.stage for s in by["step"] if s.stage in page.steps]
    out += _sequence_findings(where, "step", stages, list(page.steps), "step slide", show=str)
    ideas = [_norm(r[0]) for s in by["ideas"] for r in s.items.get("idea", [])]
    out += _sequence_findings(where, "idea", [i for i in ideas if i in page.ideas], page.ideas, "idea line")
    labels = [_norm(r[0]) for s in by["defenses"] for r in s.items.get("defense", [])]
    out += _sequence_findings(where, "defense", [x for x in labels if x in page.defenses], page.defenses,
                              "defense line")
    out += _defense_pairing_findings(by["defenses"], page)

    points = sum(len(s.items.get("point", [])) for s in by["route"])
    if points != len(page.legend):
        out.append(f"{where}: the route slides have {points} point lines; the page's map legend has "
                   f"{len(page.legend)}")
    if len(by["figure"]) != 1:
        out.append(f"{where}: {len(by['figure'])} figure slides; a beginner deck has one map slide")
    if MAP_FIGURE not in topic.figures:
        out.append(f"{where}: {deck.page} has no figure titled {MAP_FIGURE}, so there is no map to show")
    links = {bbd.normalize_url(r[1]) for s in by["links"] for r in s.items.get("link", [])}
    if technical not in links:
        out.append(f"{where}: no links slide links the technical page, {TECHNICAL_URL.format(slug=deck.slug)}")
    for lay in ("question", "answer"):
        if not by[lay]:
            out.append(f"{where}: no {lay} slide; a beginner deck has a question slide and an answer slide")

    out += reading_findings(f"{where}: slide text", [deck.promise] + [t for s in deck.slides for t in _running_text(s)])
    out += reading_findings(f"{where}: notes", [n for s in deck.slides for n in s.notes])
    return out + btd._wiz_findings(deck, topic)


# ---------------------------------------------------------------------------
# What --record writes about the page, and how --stale reads it.
# ---------------------------------------------------------------------------


def beginner_page_sha256(html: str) -> str:
    """Hash of the page's visible <main> text, without its deck line,
    reading-level switch, page finder or pager. Glossary links are inline
    tags, which the text drops without a space, so a cross-linking run
    leaves the hash alone."""
    return hashlib.sha256(bbd.main_text(_visible_html(html)).encode("utf-8")).hexdigest()


def _page_changes(entry: dict, html: str) -> list[str]:
    """A beginner deck's page moved when its page hash did."""
    if entry.get("page_sha256") == beginner_page_sha256(html):
        return []
    when = entry.get("published")
    return [f"page changed since it was published on {when}; review the deck against the page"]


# ---------------------------------------------------------------------------
# --extract: the page's parts in page order, for drafting and review.
# ---------------------------------------------------------------------------


def _lines(fragment: str) -> list[str]:
    """fragment's visible text, one line per block, a plain-label span
    followed by a colon, a comparison figure bracketed."""
    fragment = LABEL_SPAN_RE.sub(lambda m: f"{m.group(1).strip()}: ", fragment)
    fragment = FIGURE_OPEN_RE.sub("\n[comparison]\n", fragment)
    fragment = FIGURE_CLOSE_RE.sub("\n[end of comparison]\n", fragment)
    return [line for line in (_plain(x) for x in BLOCK_TAG_RE.sub("\n", fragment).split("\n")) if line]


def extract_text(html: str, path: str) -> str:
    """What --extract prints: the summary, the stats, each idea, the map's
    route numbered, each step (number, label, title, all its text, its new
    words, its IDs), each defense with its label, the "Ready for the
    technical version?" box and the Primary Sources with their labels."""
    page = parse_beginner_page(html, path)
    main = bbd._main_html(_visible_html(html))
    slug = Path(path).stem
    title = re.search(r"<h2\b[^>]*" + btd._class_re("inc-title") + r"[^>]*>(.*?)</h2\s*>", main, re.S)
    out = [f"# {_plain(title.group(1)) if title else slug}", f"page: {path}",
           f"technical page: {TECHNICAL_URL.format(slug=slug)}"]
    out += ["", "## Summary", *(_plain(x) for x in _inner(main, "p", "inc-summary"))]
    out += ["", "## At a glance", *(f"- {_plain(x)}" for x in _inner(main, "div", "inc-stat"))]
    out += ["", "## Ideas to know first"]
    out += [f"- {name}: {definition}" + (f" ({aka})" if aka else "") for name, definition, aka in _idea_rows(main)]
    out += ["", f"## The map ({MAP_FIGURE}), its numbered route"]
    out += [f"{i}. {x}" for i, x in enumerate(page.legend, 1)]
    drop = [_open_re("div", "step-num"), _open_re("div", "step-hdr"), _open_re("div", "plain-words"),
            _open_re("p", "plain-pro")]
    for label_html, chunk in _steps(main, path):
        step = page.steps[bbd.STEP_NUM_RE.search(chunk).group(1)]
        body = chunk
        for rx in drop:
            body = btd._drop(body, rx)
        out += ["", f"## Step {step.num}: {step.label}", f"title: {step.title}", *_lines(body)]
        out += ["new words:", *(f"- {term}: {meaning}" for term, meaning in step.words)]
        out += [f"closing line: {_plain(p)}" for p in _inner(chunk, "p", "plain-pro")]
        out.append(f"IDs: {', '.join(sorted(step.techniques)) or 'none'}")
    out += ["", "## How it could have been stopped", *(f"- {label}: {rest}" for label, rest in _defense_rows(main))]
    for box in _inner(main, "div", "plain-next"):
        out += ["", *(f"## {x}" if i == 0 else x for i, x in enumerate(_lines(box)))]
    out += ["", f"## {PRIMARY_SOURCES}", *(f"- {label}: {href}" for href, label in _source_rows(main))]
    return "\n".join(out) + "\n"


def extract(slug: str) -> str:
    """The beginner page for slug, as extract_text prints it."""
    if not bbd.SLUG_RE.fullmatch(slug):
        raise ValueError(f"{slug!r} is not a slug (lowercase letters, digits, hyphens)")
    rel = bbd.page_rel(slug, BEGINNER)
    path = bbd.ROOT / rel
    if not path.is_file():
        raise ValueError(f"no beginner page {rel}")
    return extract_text(path.read_text(encoding="utf-8"), rel)


# ---------------------------------------------------------------------------
# The deck line, the timeline strip, and --check before any outline exists.
# ---------------------------------------------------------------------------

STATS_OPEN_RE = re.compile(r"^([ \t]*)<div\b[^>\n]*" + btd._class_re("inc-stats") + r"[^>\n]*>", re.M)


def insert_deck_line(html: str, pres_id: str) -> str:
    """The page with the deck line at the end of inc-header, after the
    stats: on its own line just before the line that closes inc-header,
    indented as the inc-stats line is. inc-header must open on a line of its
    own and close on a line starting with its own indentation and </div>,
    and hold an inc-stats; otherwise this raises ValueError."""
    head = bbd.HEADER_OPEN_RE.search(html)
    if head is None:
        raise ValueError('no <div class="inc-header"> opening on its own line to put the deck line in')
    close = re.compile(r"^" + re.escape(head.group(1)) + r"</div>", re.M).search(html, head.end())
    if close is None:
        raise ValueError("inc-header has no closing </div> line at its own indentation")
    stats = STATS_OPEN_RE.search(html, head.end(), close.start())
    if stats is None:
        raise ValueError('no <div class="inc-stats"> inside inc-header to put the deck line after')
    line = bbd.deck_line_html(pres_id, stats.group(1), BEGINNER)
    return html[: close.start()] + line + "\n" + html[close.start():]


def _timeline_plan(beginner: dict) -> tuple[dict[Path, str], list[str]]:
    """The timeline as both deck tools write it. An unreadable technical
    mapping stops --stamp, because stamping without it would drop every
    technical deck from the timeline."""
    technical, problem = bbd.read_mapping(bbd.BREACH)
    return ({}, [problem]) if problem else bbd.timeline_plan(technical, beginner)


def _timeline_findings(beginner: dict) -> list[str]:
    """Where the timeline differs from what both deck tools write; an
    unreadable technical mapping is reported in its place."""
    technical, problem = bbd.read_mapping(bbd.BREACH)
    return [problem] if problem else bbd.timeline_findings(technical, beginner)


def check_all() -> int:
    """--check. While no outline is written and nothing is published, the
    pages' deck markup is all there is to gate: it is checked, and the run
    says no outline was read. Any other state is bbd.check_all's, which
    fails when it finds no outline or no page."""
    mapping, problem = bbd.read_mapping(BEGINNER)
    if bbd.outline_paths(BEGINNER) or mapping or problem:
        return bbd.check_all(BEGINNER)
    pages = bbd.breach_pages(BEGINNER)
    if not pages:
        print(f"beginner decks: no beginner pages found in {bbd.ROOT / BEGINNER.page_dir}; nothing was checked")
        return 1
    findings = [f for p in pages for f in bbd.link_findings(p.stem, p.read_text(encoding="utf-8"), {}, BEGINNER)]
    if BEGINNER.extra_findings:
        findings += BEGINNER.extra_findings({})
    for f in findings:
        print(f)
    print(f"beginner decks: 0 outlines checked (none written yet), {len(pages)} beginner pages checked, "
          f"{len(findings)} findings")
    return 1 if findings else 0


BEGINNER = bbd.DeckKind(
    name="beginner",
    outline_dir=Path("tools") / "decks" / "beginner",
    mapping_path=bbd.BEGINNER_MAPPING,
    deck_attr=BEGINNER_DECK_ATTR,
    header_keys=("title", "page", "as-of", "promise"),
    page_re=re.compile(r"breaches/beginner/[a-z0-9][a-z0-9-]*\.html"),
    layouts=frozenset({
        "text", "stats", "step", "ideas", "route", "words", "defenses", "figure", "compare", "question",
        "answer", "links",
    }),
    control_keys=frozenset({"layout", "stage", "phase", "figure", "caption"}),
    min_slides=16,
    max_slides=28,
    max_notes_words=220,
    pictures=True,
    insert_deck_line=insert_deck_line,
    page_findings=beginner_page_findings,
    page_dir=Path("breaches") / "beginner",
    pages=lambda: sorted((bbd.ROOT / BEGINNER.page_dir).glob("*.html")),
    renderer="beginner_deck_render",
    deck_line_class="u-mt-075",
    deck_line_place="at the end of inc-header, after the stats",
    entry_keys=("id", "outline_sha256", "page_sha256", "published"),
    page_state=lambda deck, html: {"page_sha256": beginner_page_sha256(html)},
    page_changes=lambda deck, entry, html: _page_changes(entry, html),
    extra_plan=_timeline_plan,
    extra_findings=_timeline_findings,
)


# ---------------------------------------------------------------------------
# Self-test. CASES holds (name, fn) pairs; each fn takes a scratch directory
# and asserts.
# ---------------------------------------------------------------------------

BPATH = "breaches/beginner/test-chain.html"
TODAY = date(2026, 12, 19)
ID_A = "1" + "A" * 43
# What every beginner page measures, across all of them. A page outside a
# range is reported by parse_real_pages, never absorbed by widening it.
PAGE_RANGES = {"steps": (4, 8), "ideas": (4, 7), "legend": (3, 8), "defenses": (5, 7)}

STEP2_DESC_1 = (
    "The attacker tried to log in again and again, and every try sent a prompt to the worker's phone."
)
STEP2_DESC_2 = "After about an hour the worker approved one, and the attacker was in."

BPAGE = f"""<!DOCTYPE html>
<html lang="en"><head><title>Test Chain: beginner kill chain | CSOH</title></head><body>
    <main class="kc-main kc-page" id="main-content">
        <div class="incident-panel active kc-plain" role="article" id="test-chain-beginner">

  <div class="inc-header">
    <div class="inc-meta">
      <span class="inc-year">March 2024</span>
      <span class="sev-badge sev-critical">Critical</span>
    </div>
    <nav class="reading-level" aria-label="Reading level">
      <span class="reading-level-label">Reading level</span>
      <span class="reading-level-opts">
        <a class="reading-level-opt" href="test-chain.html" aria-current="page">Beginner</a>
        <a class="reading-level-opt" href="../test-chain.html">Technical</a>
      </span>
      <span class="reading-level-hint">Already work in cloud? The technical version has the full technical detail and ATT&amp;CK mapping.</span>
    </nav>
    <h2 class="inc-title">Test Chain: Stolen Password &rarr; Flood of Prompts &rarr; Vault Opened</h2>
    <p class="inc-summary">In March 2024 an attacker reportedly took over a company's cloud account in 3 days. The attacker likely bought a worker's stolen password, then wore the worker down with login prompts. Wiz researchers later wrote up the case (disclosure: the site's author works at Wiz).</p>
    <div class="inc-stats">
      <div class="inc-stat"><strong>3 days</strong> from first login to the reported takeover</div>
      <div class="inc-stat"><strong>40 servers</strong> reached, as one firm reported</div>
    </div>
  </div>

  <section class="plain-section" aria-labelledby="plain-primer">
    <h2 class="plain-h" id="plain-primer">Four ideas to know first</h2>
    <ul class="plain-primer" role="list">
      <li>
        <p class="primer-name"><span class="primer-icon" aria-hidden="true">\N{KEY}</span>Password and login</p>
        <p class="primer-def">The secret details that prove who you are to a computer system. Whoever has them can log in.</p>
        <p class="primer-aka">Glossary: <a class="glossary-link" href="../../glossary.html#term-credentials">credentials</a></p>
      </li>
      <li>
        <p class="primer-name"><span class="primer-icon" aria-hidden="true">\N{MOBILE PHONE}</span>Second login check</p>
        <p class="primer-def">A check after the password, often a prompt on your phone asking whether this login is you.</p>
        <p class="primer-aka">Short name: <a class="glossary-link" href="../../glossary.html#term-mfa">MFA</a></p>
      </li>
      <li>
        <p class="primer-name"><span class="primer-icon" aria-hidden="true">\N{DOOR}</span>VPN</p>
        <p class="primer-def">A secure connection that puts an outside computer onto the company's private network.</p>
        <p class="primer-aka">Glossary: <a class="glossary-link" href="../../glossary.html#term-vpn">VPN</a></p>
      </li>
      <li>
        <p class="primer-name"><span class="primer-icon" aria-hidden="true">\N{FILE CABINET}\ufe0f</span>Password vault</p>
        <p class="primer-def">A store that keeps the company's most powerful passwords and controls who may take them out.</p>
        <p class="primer-aka">The practice is <a class="glossary-link" href="../../glossary.html#term-pam">PAM</a></p>
      </li>
    </ul>
  </section>

  <section class="plain-section" aria-labelledby="plain-map">
    <h2 class="plain-h" id="plain-map">The whole attack on one map</h2>
    <figure class="plain-figure plain-figure--map">
      <svg viewBox="0 0 200 100" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="pl-map-title pl-map-desc">
        <title id="pl-map-title">Map of the test attack</title>
        <desc id="pl-map-desc">Five numbered moves from a stolen password to the vault.</desc>
        <text x="10" y="20">1</text><text x="30" y="20">2</text><text x="50" y="20">3</text>
        <text x="70" y="20">4</text><text x="90" y="20">5</text>
      </svg>
      <figcaption>
        <ol class="plain-legend">
          <li>The attacker logs in with the stolen password.</li>
          <li>Each try sends a prompt to the worker's phone.</li>
          <li>The worker approves one prompt.</li>
          <li>The attacker searches the shared folders.</li>
          <li>The attacker opens the password vault.</li>
        </ol>
      </figcaption>
    </figure>
  </section>

  <!-- page-finder -->
  <div class="page-finder" role="search">
      <input type="search" class="page-finder-input" id="page-finder-input" placeholder="Find on this page">
      <p class="page-finder-status"><span class="page-finder-count" role="status"></span></p>
  </div>
  <!-- /page-finder -->
  <div class="kill-chain">

    <div class="phase-lbl ph-init">\N{SHOPPING TROLLEY} Step 1: Getting a Password</div>
    <div class="kc-step step-r">
      <div class="step-num">01</div>
      <div class="step-body">
        <div class="step-hdr">
          <div class="step-title">The attacker likely bought a stolen password</div>
        </div>
        <p class="step-desc">A worker's laptop had harmful software that copied saved passwords. The attacker likely bought the worker's password online.</p>
        <p class="plain-analogy"><span class="plain-label">Picture it like this</span>Picture a door code copied and put up for sale.</p>
        <p class="plain-why"><span class="plain-label">Why it worked</span>A password works for whoever types it.</p>
        <div class="plain-words">
          <span class="plain-label">New words in this step</span>
          <dl>
            <div><dt><a class="glossary-link" href="../../glossary.html#term-infostealer">Infostealer</a>:</dt> <dd>harmful software that copies saved passwords and sends them to criminals.</dd></div>
          </dl>
        </div>
        <p class="plain-pro">On the technical page this step is <strong>Initial Access</strong>. <a class="mt mt-ca" href="https://attack.mitre.org/techniques/T1078/" target="_blank" rel="noopener">T1078 Valid Accounts</a></p>
      </div>
    </div>

    <div class="phase-lbl ph-exec">\N{MOBILE PHONE} Step 2: Wearing Down the Worker</div>
    <div class="kc-step step-o">
      <div class="step-num">02</div>
      <div class="step-body">
        <div class="step-hdr">
          <div class="step-title">The attacker sent login prompts until one was approved</div>
        </div>
        <p class="step-desc">{STEP2_DESC_1}</p>
        <p class="step-desc">{STEP2_DESC_2}</p>
        <figure class="plain-figure">
          <p class="plain-figure-title">The same login check, two ways</p>
          <div class="trick">
            <div class="trick-lane trick-lane--ok">
              <p class="trick-lane-title">A normal login</p>
              <ol class="trick-flow" role="list">
                <li class="trick-node">Worker</li>
                <li class="trick-msg">types the password</li>
                <li class="trick-end">The worker approves and connects.</li>
              </ol>
            </div>
            <div class="trick-lane trick-lane--bad">
              <p class="trick-lane-title">The attacker's login</p>
              <ol class="trick-flow" role="list">
                <li class="trick-node trick-node--bad">Attacker</li>
                <li class="trick-msg">types the stolen password again and again</li>
                <li class="trick-end">The worker gives in and approves.</li>
              </ol>
            </div>
          </div>
        </figure>
        <p class="plain-analogy"><span class="plain-label">Picture it like this</span>Picture a phone that buzzes to ask \u201cIs this you?\u201d over and over, until a tired person presses yes.</p>
        <p class="plain-why"><span class="plain-label">Why it worked</span>Nothing limited how many prompts could be sent.</p>
        <div class="plain-words">
          <span class="plain-label">New words in this step</span>
          <dl>
            <div><dt><a class="glossary-link" href="../../glossary.html#term-mfa-fatigue">MFA fatigue</a>:</dt> <dd>sending login prompts again and again until a worn-out person approves one.</dd></div>
          </dl>
        </div>
        <p class="plain-pro">On the technical page this step is <strong>MFA Bypass</strong>. <a class="mt mt-ca" href="https://attack.mitre.org/techniques/T1621/" target="_blank" rel="noopener">T1621 MFA Request Generation</a></p>
      </div>
    </div>

    <div class="phase-lbl ph-disco">\N{ELECTRIC PLUG} Step 3: Looking Around Inside</div>
    <div class="kc-step step-o">
      <div class="step-num">03</div>
      <div class="step-body">
        <div class="step-hdr">
          <div class="step-title">The attacker searched the shared folders</div>
        </div>
        <p class="step-desc">Once connected, the attacker could open every shared folder. One file held the vault's admin password.</p>
        <p class="plain-analogy"><span class="plain-label">Picture it like this</span>Picture a building where no inner door is locked.</p>
        <p class="plain-why"><span class="plain-label">Why it worked</span>The network was not divided into zones.</p>
        <div class="plain-words">
          <span class="plain-label">New words in this step</span>
          <dl>
            <div><dt><a class="glossary-link" href="../../glossary.html#term-admin">Admin account</a> (administrator):</dt> <dd>an account that can change settings and see everything in its system.</dd></div>
          </dl>
        </div>
        <p class="plain-pro">On the technical page this step is <strong>Discovery</strong>. <a class="mt mt-di" href="https://attack.mitre.org/techniques/T1083/" target="_blank" rel="noopener">T1083 File and Directory Discovery</a></p>
      </div>
    </div>

    <div class="phase-lbl ph-priv">\N{CROWN} Step 4: Opening the Vault</div>
    <div class="kc-step step-p">
      <div class="step-num">04</div>
      <div class="step-body">
        <div class="step-hdr">
          <div class="step-title">The attacker opened the password vault</div>
        </div>
        <p class="step-desc">With the admin password, the attacker logged in to the vault and took the logins it held.</p>
        <p class="plain-analogy"><span class="plain-label">Picture it like this</span>Picture a key cabinet opened with a code found on a note.</p>
        <div class="plain-words">
          <span class="plain-label">New words in this step</span>
          <dl>
            <div><dt>Login:</dt> <dd>the name and password that open an account.</dd></div>
          </dl>
        </div>
        <p class="plain-pro">On the technical page this step is <strong>Privilege Escalation</strong>. It has no ATT&amp;CK code here.</p>
      </div>
    </div>

    <div class="def-box">
      <h3>\N{SHIELD} How This Could Have Been Stopped</h3>
      <p class="def-intro">The attacker needed every step to work. Each defense below blocks, limits or catches one of them.</p>
      <div class="def-items">
        <div class="def-item"><span class="def-step">Step 1</span><strong>Check workers' devices before they connect.</strong> A health check can spot password-stealing software.</div>
        <div class="def-item"><span class="def-step">Steps 2 and 3</span><strong>Use a login check that cannot be worn down.</strong> Matching a number on the screen stops a flood of prompts.</div>
        <div class="def-item"><span class="def-step">Step 3</span><strong>Divide the network.</strong> A worker's login should reach only what the role needs.</div>
        <div class="def-item"><span class="def-step">Step 4</span><strong>Never write passwords into files.</strong> Programs should ask the vault for a short-lived login.</div>
        <div class="def-item"><span class="def-step">Steps 1 to 4</span><strong>Watch for odd logins.</strong> An alarm on a new device can catch each step early.</div>
      </div>
    </div>

    <div class="plain-next">
      <h3>Ready for the technical version?</h3>
      <p>It covers the same four steps with the details this page leaves out, and a slide deck you can download.</p>
      <p><a href="../test-chain.html">Read the technical kill chain for Test Chain 2024</a></p>
    </div>

    <div class="src-box">
      <h4>Primary Sources</h4>
      <div class="src-links">
        <a class="src-link" href="https://example.com/report" target="_blank" rel="noopener">Example Report</a>
        <a class="src-link" href="https://attack.mitre.org/techniques/T1078/" target="_blank" rel="noopener">MITRE T1078</a>
      </div>
    </div>
  </div>
        </div>

    <div class="src-box defense-topics-box">
      <h4>Keep learning</h4>
      <div class="src-links">
        <a class="src-link" href="../../glossary.html">Glossary</a>
      </div>
    </div>
        <nav class="incident-pager" aria-label="Other versions and breach kill chains">
            <a class="pager-link pager-prev" href="../test-chain.html">\N{LEFTWARDS ARROW} Technical version</a>
            <a class="pager-link pager-index" href="../../breach-timeline.html">All breaches</a>
        </nav>
    </main>
</body></html>
"""

BHEADER = (
    "title: Test Chain\n"
    "page: breaches/beginner/test-chain.html\n"
    "as-of: 2026-12-01\n"
    "promise: How one stolen password opened a company's cloud in 3 days.\n"
    "\n"
)

FIGURE_SLIDE = """== The whole attack on one map
layout: figure
figure: pl-map-title
caption: none
Follow the numbers from the stolen password to the vault.
notes:
The map shows five moves.

"""

STEP2_SLIDE = """== The phone kept asking \u201cIs this you?\u201d
layout: step
stage: 02
phase: Wearing Down the Worker
The attacker tried to log in again and again. After about an hour the worker approved one prompt.
picture: Picture a phone that buzzes over and over until a tired person presses yes.
why: Nothing limited how many prompts could be sent.
word: MFA fatigue | sending login prompts again and again until a worn-out person approves one.
notes:
Every try sent a prompt to the phone. On the technical page this step is MFA Bypass. T1621 MFA Request Generation.

"""

STEP3_SLIDE = """== The attacker searched the shared folders
layout: step
stage: 03
phase: Looking Around Inside
Once connected, the attacker could open every shared folder. One file held the vault's admin password.
picture: Picture a building where no inner door is locked.
why: The network was not divided into zones.
word: Admin account | an account that can change settings and see everything in its system.
notes:
One folder held the key to the rest. On the technical page this step is Discovery. T1083 File and Directory Discovery.

"""

STEP4_SLIDE = """== The attacker opened the password vault
layout: step
stage: 04
phase: Opening the Vault
With the admin password, the attacker logged in to the vault and took the logins it held.
picture: Picture a key cabinet opened with a code found on a note.
notes:
On the technical page this step is Privilege Escalation. It has no ATT&CK code here.

"""

QUESTION_SLIDE = """== Talk it over
layout: question
Why did one approved prompt matter so much?
notes:
Let the group answer.

"""

BOUTLINE = BHEADER + """== At a glance
layout: stats
stat: 3 days | from first login | to the reported takeover
stat: 40 servers | reached | as one firm reported
notes:
Two numbers from the page. The takeover is reported, so we say reported.

== What happened
An attacker reportedly took over a company's cloud account in 3 days. It likely began with one stolen password.
notes:
The attacker likely bought a worker's stolen password, then wore the worker down with login prompts.

== Ideas to know first
layout: ideas
idea: Password and login | The secret details that prove who you are. Whoever has them can log in.
idea: Second login check | A check after the password, often a prompt on your phone.
notes:
Two ideas first.

== Two more ideas
layout: ideas
idea: VPN | A secure connection that puts an outside computer on the company network.
idea: Password vault | A store that keeps the most powerful passwords.
notes:
Two more ideas.

""" + FIGURE_SLIDE + """== The route, number by number
layout: route
point: The attacker logs in with the stolen password.
point: Each try sends a prompt to the worker's phone.
point: The worker approves one prompt.
point: The attacker searches the shared folders.
point: The attacker opens the password vault.
notes:
Read the numbers in order.

== The attacker likely bought a stolen password
layout: step
stage: 01
phase: Getting a Password
A worker's laptop had harmful software that copied saved passwords. The attacker likely bought the password online.
picture: Picture a door code copied and put up for sale.
why: A password works for whoever types it.
word: Infostealer | harmful software that copies saved passwords and sends them to criminals.
notes:
No clever hacking was needed. On the technical page this step is Initial Access. T1078 Valid Accounts.

""" + STEP2_SLIDE + STEP3_SLIDE + STEP4_SLIDE + """== Words to know
layout: words
word: Infostealer | harmful software that copies saved passwords.
word: MFA fatigue | sending prompts until a worn-out person approves one.
word: Admin account | an account that can change settings and see everything.
notes:
These are the page's new words.

== How it could have been stopped
layout: defenses
defense: Step 1 | Check workers' devices before they connect. | A health check can spot password-stealing software.
defense: Steps 2 and 3 | Use a login check that cannot be worn down. | Matching a number on the screen stops a flood of prompts.
defense: Step 3 | Divide the network. | A worker's login should reach only what the role needs.
notes:
Each defense blocks one step.

== More ways to stop it
layout: defenses
defense: Step 4 | Never write passwords into files. | Programs should ask the vault for a short-lived login.
defense: Steps 1 to 4 | Watch for odd logins. | An alarm on a new device can catch each step early.
notes:
Two more defenses.

""" + QUESTION_SLIDE + """== Answers
layout: answer
One approval let the attacker in, and the shared folders held the vault's password.
notes:
The page says each step needed the one before.

== Want the detail?
layout: links
link: The technical kill chain | https://csoh.org/breaches/test-chain.html
link: The breach timeline | https://csoh.org/breach-timeline.html
The technical page has the full detail and its own slide deck.
notes:
The technical page names every technique.

== Sources
layout: links
link: Example Report | https://example.com/report
link: MITRE T1078 | https://attack.mitre.org/techniques/T1078/
notes:
These are the page's Primary Sources.
"""

GLOSSARY = """<html><body><main><dl>
<dt id="term-zero-trust">Zero Trust (ZT)</dt>
<dd>Never trusting a login just because it comes from inside the network.</dd>
</dl></main></body></html>
"""

# Long words in short sentences: enough to lift the notes' grade past the
# limit without any one sentence passing SENTENCE_LIMIT.
HEAVY = (
    "Organizational authentication infrastructure necessitates comprehensive administrative verification. "
    "Unauthorized authentication attempts demonstrated systematic vulnerability exploitation. "
    "Administrative credential repositories facilitated unrestricted organizational compromise. "
    "Insufficiently differentiated authorization boundaries exacerbated institutional vulnerability. "
    "Continuous authentication monitoring necessitates sophisticated organizational investment."
)
# Short words in one sentence past SENTENCE_LIMIT.
LONG_SENTENCE = (
    "It likely began with one stolen password that a worker had saved on a home laptop, and the "
    "attacker used it to try the login again and again and again until the worker at last gave in "
    "and said yes to it."
)


def _scratch(tmp: Path, glossary: bool = True) -> Path:
    """A scratch root holding glossary.html (one term) unless glossary is
    False, and the timeline page a links slide may name."""
    tmp.mkdir(parents=True, exist_ok=True)
    if glossary:
        (tmp / "glossary.html").write_text(GLOSSARY, encoding="utf-8")
    else:
        (tmp / "glossary.html").unlink(missing_ok=True)
    (tmp / "breach-timeline.html").write_text("<html><body><main></main></body></html>\n", encoding="utf-8")
    return tmp


def _deck(text: str = BOUTLINE, name: str = "test-chain.deck") -> bbd.BDeck:
    return bbd.parse_outline_text(text, name, BEGINNER)


def _gate(tmp: Path, text: str = BOUTLINE, html: str = BPAGE, glossary: bool = True) -> list[str]:
    with _rooted(_scratch(tmp, glossary)):
        return beginner_page_findings(_deck(text), html, today=TODAY)


def _one(tmp: Path, old: str, new: str, *needles: str, text: str = BOUTLINE) -> list[str]:
    """Plant one defect in the outline; the gate reports exactly one
    finding, and it names every needle."""
    found = _gate(tmp, _plant(text, old, new))
    assert len(found) == 1 and all(n in found[0] for n in needles), (needles, found)
    return found


def _case_parse_synthetic_page(tmp: Path) -> None:
    p = parse_beginner_page(BPAGE, BPATH)
    assert list(p.steps) == ["01", "02", "03", "04"], list(p.steps)
    assert p.steps["01"].label == "Getting a Password", p.steps["01"].label
    assert p.steps["01"].title == "The attacker likely bought a stolen password", p.steps["01"].title
    assert len(p.legend) == 5 and p.legend[0] == "The attacker logs in with the stolen password.", p.legend
    assert p.defenses == ["Step 1", "Steps 2 and 3", "Step 3", "Step 4", "Steps 1 to 4"], p.defenses
    assert p.defenses[1] == "Steps 2 and 3"
    assert p.steps["01"].techniques == {"T1078"}, p.steps["01"].techniques
    assert p.steps["02"].techniques == {"T1621"} and p.steps["04"].techniques == set()
    assert p.ideas == ["Password and login", "Second login check", "VPN", "Password vault"], p.ideas
    assert p.steps["01"].words == [
        ("Infostealer", "harmful software that copies saved passwords and sends them to criminals.")
    ], p.steps["01"].words
    assert p.steps["03"].words[0][0] == "Admin account (administrator)", p.steps["03"].words
    for w in ("infostealer", "mfa fatigue", "admin account (administrator)", "admin account", "login",
              "password and login", "vpn"):
        assert w in p.words, (w, p.words)
    assert p.sources == {
        "https://example.com/report": "Example Report",
        "https://attack.mitre.org/techniques/T1078": "MITRE T1078",
    }, p.sources
    assert {"3", "40", "2024", "1", "4"} <= p.numbers and "17" not in p.numbers, p.numbers
    assert {"T1078", "T1621", "T1083"} <= p.techniques, p.techniques
    assert "https://csoh.org/breaches/test-chain.html" in p.links, p.links
    assert '"Is this you?"' in p.text and "\u201c" not in p.text
    for gone in ("Find on this page", "All breaches", "Reading level", "Already work in cloud"):
        assert gone not in p.text, gone


def _case_parse_step_paragraphs_and_comparison(tmp: Path) -> None:
    """A step with two what-happened paragraphs and an HTML comparison
    figure: every paragraph and the comparison's words are step text, and
    the comparison is not a figure a slide could show."""
    p = parse_beginner_page(BPAGE, BPATH)
    text = p.steps["02"].text
    for want in (STEP2_DESC_1, STEP2_DESC_2, "The same login check, two ways",
                 "types the stolen password again and again", "The worker gives in and approves."):
        assert want in text, (want, text)
    assert STEP2_DESC_1 not in p.steps["01"].text and STEP2_DESC_1 not in p.steps["03"].text
    assert list(btd.figures(BPAGE)) == [MAP_FIGURE], list(btd.figures(BPAGE))


def _case_parse_real_pages(tmp: Path) -> None:
    pages = sorted((bbd.ROOT / BEGINNER.page_dir).glob("*.html"))
    assert pages, f"no beginner pages in {bbd.ROOT / BEGINNER.page_dir}"
    outside: list[str] = []
    for path in pages:
        rel = path.relative_to(bbd.ROOT).as_posix()
        html = path.read_text(encoding="utf-8")
        p = parse_beginner_page(html, rel)
        counts = {"steps": len(p.steps), "ideas": len(p.ideas), "legend": len(p.legend),
                  "defenses": len(p.defenses)}
        for key, (lo, hi) in PAGE_RANGES.items():
            if not lo <= counts[key] <= hi:
                outside.append(f"{rel}: {counts[key]} {key}, outside {lo} to {hi}")
        assert list(p.steps) == [f"{i:02d}" for i in range(1, len(p.steps) + 1)], (rel, list(p.steps))
        assert all(s.label and s.title and s.text for s in p.steps.values()), rel
        assert p.sources and all(p.sources.values()), rel
        assert MAP_FIGURE in btd.figures(html), rel
        ex = extract_text(html, rel)
        assert all(s.label in ex and s.title in ex for s in p.steps.values()), rel
    assert not outside, outside
    uber = "breaches/beginner/uber.html"
    assert len(parse_beginner_page((bbd.ROOT / uber).read_text(encoding="utf-8"), uber).steps) == 8


def _case_parse_no_kill_chain(tmp: Path) -> None:
    try:
        parse_beginner_page("<main><p>Nothing here.</p></main>", BPATH)
    except OutlineError as e:
        assert "kill chain" in str(e), e
    else:
        raise AssertionError("a page with no kill chain parsed")


def _case_clean_outline_passes(tmp: Path) -> None:
    found = _gate(tmp)
    assert found == [], found


def _case_clean_outline_style(tmp: Path) -> None:
    found = bbd.style_findings(_deck(), BEGINNER)
    assert found == [], found


def _case_number_not_on_page(tmp: Path) -> None:
    _one(tmp, "stat: 3 days", "stat: 17 days", "number 17")


def _case_quote_not_on_page(tmp: Path) -> None:
    _one(tmp, "After about an hour the worker approved one prompt.",
         'After about an hour the worker approved one prompt. A message said "press yes to stop it."',
         "press yes to stop it")


def _case_why_label_not_worked(tmp: Path) -> None:
    html = BPAGE.replace("Why it worked</span>A password works", "Why it failed</span>A password works", 1)
    assert html != BPAGE, "plant did nothing"
    with _rooted(_scratch(tmp, True)):
        found = beginner_page_findings(_deck(), html, today=TODAY)
    assert len(found) == 1 and "step 01" in found[0] and "Why it failed" in found[0], found


def _case_why_label_worked_ok(tmp: Path) -> None:
    found = _gate(tmp)
    assert found == [], found
    assert parse_beginner_page(BPAGE, BPATH).steps["01"].why_label == WHY_WORKED


def _case_technique_on_slide(tmp: Path) -> None:
    _one(tmp, "why: A password works for whoever types it.",
         "why: A password works for whoever types it (T1078).", "technique T1078")


def _case_technique_in_notes_wrong_step(tmp: Path) -> None:
    _one(tmp, "One folder held the key to the rest.",
         "One folder held the key to the rest. T1078 Valid Accounts.", "T1078", "step 03")


def _case_step_unknown(tmp: Path) -> None:
    extra = (
        "== One more step\nlayout: step\nstage: 07\nphase: Opening the Vault\n"
        "The attacker logged in.\npicture: Picture a key cabinet.\nnotes:\nNothing more.\n\n"
    )
    _one(tmp, STEP4_SLIDE, STEP4_SLIDE + extra, "step 07")


def _case_step_label_wrong(tmp: Path) -> None:
    _one(tmp, "phase: Getting a Password", "phase: Getting the Password",
         "'Getting the Password'", "'Getting a Password'")


def _case_steps_out_of_order(tmp: Path) -> None:
    _one(tmp, STEP2_SLIDE + STEP3_SLIDE, STEP3_SLIDE + STEP2_SLIDE, "order", "01, 03, 02, 04")


def _case_step_missing(tmp: Path) -> None:
    _one(tmp, STEP4_SLIDE, "", "step 04")


def _case_idea_unknown(tmp: Path) -> None:
    _one(tmp, "idea: VPN |", "idea: Firewall | A wall of rules that blocks traffic.\nidea: VPN |", "'Firewall'")


def _case_ideas_incomplete(tmp: Path) -> None:
    _one(tmp, "idea: Password vault | A store that keeps the most powerful passwords.\n", "",
         "'Password vault'")


def _case_word_unknown(tmp: Path) -> None:
    _one(tmp, "word: Admin account | an account that can change settings and see everything.\n",
         "word: Blorpwidget | an account that can change settings and see everything.\n", "'Blorpwidget'")


def _case_route_count_wrong(tmp: Path) -> None:
    _one(tmp, "point: The attacker opens the password vault.\n", "", "4 point lines", "has 5")


def _case_defense_unknown_label(tmp: Path) -> None:
    _one(tmp, "defense: Step 4 |",
         "defense: Steps 1 and 4 | Lock the door. | A lock stops a stranger.\ndefense: Step 4 |",
         "'Steps 1 and 4'")


def _case_defenses_incomplete(tmp: Path) -> None:
    _one(tmp, "defense: Step 3 | Divide the network. | A worker's login should reach only what the role needs.\n",
         "", "'Step 3'")


def _case_figure_not_map(tmp: Path) -> None:
    _one(tmp, "figure: pl-map-title", "figure: other-figure", "'other-figure'")


def _case_map_caption_not_none(tmp: Path) -> None:
    _one(tmp, "caption: none", "caption: Five numbered moves.", "caption")


def _case_no_map_slide(tmp: Path) -> None:
    _one(tmp, FIGURE_SLIDE, "", "map slide")


def _case_link_not_a_source(tmp: Path) -> None:
    _one(tmp, "link: Example Report | https://example.com/report\n",
         "link: Example Report | https://example.com/report\nlink: Elsewhere | https://example.org/elsewhere\n",
         "https://example.org/elsewhere")


def _case_link_csoh_page_missing(tmp: Path) -> None:
    """A csoh.org link passes only when the page exists in the tree."""
    _one(tmp, "https://csoh.org/breach-timeline.html", "https://csoh.org/no-such-page.html",
         "https://csoh.org/no-such-page.html")


def _case_no_technical_link(tmp: Path) -> None:
    _one(tmp, "link: The technical kill chain | https://csoh.org/breaches/test-chain.html\n", "",
         "technical page")


def _case_no_question_or_answer(tmp: Path) -> None:
    _one(tmp, QUESTION_SLIDE, "", "question")


def _case_reading_grade_too_high(tmp: Path) -> None:
    _one(tmp, "Let the group answer.", HEAVY, "notes", "grade")


def _case_sentence_too_long(tmp: Path) -> None:
    _one(tmp, "It likely began with one stolen password.", LONG_SENTENCE, "slide text", "-word sentence")


def _case_wiz_disclosure(tmp: Path) -> None:
    _one(tmp, "Follow the numbers from the stolen password to the vault.",
         "Follow the numbers from the stolen password to the vault, as Wiz traced it.", "Wiz")


def _case_as_of_future(tmp: Path) -> None:
    _one(tmp, "as-of: 2026-12-01", "as-of: 2027-01-05", "future")


def _case_page_mismatch(tmp: Path) -> None:
    _one(tmp, "page: breaches/beginner/test-chain.html", "page: breaches/beginner/other-chain.html",
         "breaches/beginner/test-chain.html", "other-chain")


def _case_technique_on_sources_slide_ok(tmp: Path) -> None:
    """A Primary Source's own label may carry its ID, on the row that links
    that source; anywhere else the ID is a finding."""
    assert _gate(tmp) == []
    _one(tmp, "link: MITRE T1078 | https://attack.mitre.org/techniques/T1078/",
         "link: MITRE T1078 page | https://attack.mitre.org/techniques/T1078/", "technique T1078")
    found = _gate(tmp, _plant(_plant(BOUTLINE, "link: Example Report | https://example.com/report\n", ""),
                              "link: MITRE T1078 | https://attack.mitre.org/techniques/T1078/",
                              "link: MITRE T1078 | https://example.com/report"))
    assert len(found) == 1 and "technique T1078" in found[0], found


def _case_word_from_glossary_ok(tmp: Path) -> None:
    """A word only glossary.html defines passes; without that entry it is a
    finding."""
    planted = _plant(BOUTLINE, "word: Infostealer | harmful software that copies saved passwords.\n",
                     "word: Infostealer | harmful software that copies saved passwords.\n"
                     "word: Zero trust | never trusting a login just because it comes from inside.\n")
    assert _gate(tmp, planted) == [], _gate(tmp, planted)
    found = _gate(tmp, planted, glossary=False)
    assert len(found) == 1 and "'Zero trust'" in found[0], found


def _case_defense_multi_step_label(tmp: Path) -> None:
    assert "defense: Steps 2 and 3 |" in BOUTLINE and _gate(tmp) == []
    found = _gate(tmp, _plant(BOUTLINE, "defense: Steps 2 and 3 |", "defense: Steps 2 to 3 |"))
    assert any("'Steps 2 to 3'" in f for f in found), found


def _exactly_one(found: list[str], *needles: str) -> None:
    assert len(found) == 1 and all(n in found[0] for n in needles), (needles, found)


DEF_1 = ("defense: Step 1 | Check workers' devices before they connect. | A health check can spot "
         "password-stealing software.")
DEF_23 = ("defense: Steps 2 and 3 | Use a login check that cannot be worn down. | Matching a number on the screen "
          "stops a flood of prompts.")
DEF_DIVIDE = "defense: Step 3 | Divide the network. | A worker's login should reach only what the role needs."
DEF_NEVER = ("defense: Step 4 | Never write passwords into files. | Programs should ask the vault for a "
             "short-lived login.")
DEF_NEVER_3 = DEF_NEVER.replace("Step 4 |", "Step 3 |")


def _two_step3() -> tuple[str, str]:
    """BPAGE with its Step 4 defense labelled Step 3, so two defenses share
    a label, and BOUTLINE with the same change: a clean pair."""
    html = _plant(BPAGE, '<span class="def-step">Step 4</span>', '<span class="def-step">Step 3</span>')
    return html, _plant(BOUTLINE, DEF_NEVER, DEF_NEVER_3)


def _case_defense_same_label_clean(tmp: Path) -> None:
    html, text = _two_step3()
    assert parse_beginner_page(html, BPATH).defenses.count("Step 3") == 2
    assert _gate(tmp / "a", text, html) == []
    # Writers shorten and reword a defense: lines in the page's order pass.
    reworded = _plant(text, DEF_DIVIDE, "defense: Step 3 | Split the network into zones. | "
                      "Then a worker's login reaches only the systems the role needs.")
    reworded = _plant(reworded, DEF_NEVER_3, "defense: Step 3 | Keep passwords out of files. | "
                      "A program should get a short-lived login from the vault.")
    assert _gate(tmp / "b", reworded, html) == []


def _case_defense_shown_twice_sibling_dropped(tmp: Path) -> None:
    html, text = _two_step3()
    found = _gate(tmp, _plant(text, DEF_NEVER_3, DEF_DIVIDE), html)
    _exactly_one(found, "'Step 3'", "do not pair", "two lines both match 'Divide the network.'",
                 "'Never write passwords into files.' has no line")


def _case_defense_same_label_swapped(tmp: Path) -> None:
    html, text = _two_step3()
    swapped = _plant(_plant(_plant(text, DEF_DIVIDE, "@@"), DEF_NEVER_3, DEF_DIVIDE), "@@", DEF_NEVER_3)
    found = _gate(tmp, swapped, html)
    _exactly_one(found, "'Step 3'", "out of the page's order", "'Never write passwords into files.' is its "
                 "'Step 3' defense 2 of 2")


def _case_defense_same_label_short(tmp: Path) -> None:
    html, text = _two_step3()
    found = _gate(tmp, _plant(text, DEF_NEVER_3 + "\n", ""), html)
    _exactly_one(found, "defense 'Step 3' has fewer defense lines than the page has entries for it")


def _case_defense_line_matches_nothing(tmp: Path) -> None:
    html, text = _two_step3()
    found = _gate(tmp, _plant(text, DEF_NEVER_3, "defense: Step 3 | Lock the door. | A lock stops a stranger."), html)
    _exactly_one(found, "'Lock the door.' shares no words", "'Never write passwords into files.' has no line")


def _case_defense_labels_swapped(tmp: Path) -> None:
    _one(tmp, DEF_1 + "\n" + DEF_23, DEF_23 + "\n" + DEF_1,
         "the defense lines run 'Steps 2 and 3', 'Step 1', 'Step 3'", "the page's order is 'Step 1', 'Steps 2 and 3'")


def _case_ideas_swapped(tmp: Path) -> None:
    first = "idea: Password and login | The secret details that prove who you are. Whoever has them can log in."
    second = "idea: Second login check | A check after the password, often a prompt on your phone."
    _one(tmp, first + "\n" + second, second + "\n" + first,
         "the idea lines run 'Second login check', 'Password and login'")


def _case_step_repeated(tmp: Path) -> None:
    _one(tmp, STEP4_SLIDE, STEP4_SLIDE + STEP4_SLIDE, "step 04", "more step slides")


def _case_map_missing_from_page(tmp: Path) -> None:
    html = BPAGE.replace("pl-map-title", "pl-chart-title")
    assert html != BPAGE
    _exactly_one(_gate(tmp, html=html), "no figure titled pl-map-title")


def _case_technique_in_notes_not_step(tmp: Path) -> None:
    _one(tmp, "Let the group answer.", "Let the group answer. The page calls this T1566 Phishing.",
         "notes name technique T1566", "not on the page")


def _case_number_in_title(tmp: Path) -> None:
    _one(tmp, "title: Test Chain\n", "title: Test Chain in 17 days\n", "title", "number 17")


def _case_number_in_promise(tmp: Path) -> None:
    _one(tmp, "cloud in 3 days.", "cloud in 17 days.", "promise", "number 17")


def _case_no_answer_slide(tmp: Path) -> None:
    answer = ("== Answers\nlayout: answer\nOne approval let the attacker in, and the shared folders held the "
              "vault's password.\nnotes:\nThe page says each step needed the one before.\n\n")
    _one(tmp, answer, "", "no answer slide")


def _case_slide_text_grade_too_high(tmp: Path) -> None:
    _one(tmp, "Why did one approved prompt matter so much?", " ".join([HEAVY] * 3), "slide text", "grade")


def _case_notes_sentence_too_long(tmp: Path) -> None:
    _one(tmp, "Let the group answer.", LONG_SENTENCE, "notes", "-word sentence")


def _case_quote_curly_and_apostrophe(tmp: Path) -> None:
    """Quoted words are checked in curly and straight quotes alike, and an
    apostrophe is never read as a quote."""
    assert "\u201cIs this you?\u201d" in BOUTLINE and _gate(tmp) == []
    straight = _plant(BOUTLINE, "After about an hour the worker approved one prompt.",
                      'After about an hour the worker approved one prompt. It asked "Is this you?" each time.')
    assert _gate(tmp, straight) == [], _gate(tmp, straight)
    _one(tmp, "\u201cIs this you?\u201d", "\u201cIs this really you?\u201d", "Is this really you?")
    # A quote must start and end on whole words of the page's text.
    _one(tmp, "After about an hour the worker approved one prompt.",
         'After about an hour "he worker approved one" prompt.', "he worker approved one")
    for text in ("Uber's app and the worker's phone were fine.", "Uber\u2019s app and the worker\u2019s phone."):
        found = _gate(tmp, _plant(BOUTLINE, "It likely began with one stolen password.", text))
        assert found == [], (text, found)


def _case_reading_measure_matches_check_page(tmp: Path) -> None:
    """The figures check_page.py gives for the same text: 4 sentences, 24
    words, 55 syllables, grade 13.79."""
    text = ['The attacker likely bought a stolen password. It "worked" for whoever typed it!',
            "Uber's vault held 12 logins (reportedly). Organizations rarely notice infrastructure "
            "compromises immediately."]
    sents = [s for t in text for s in sentences(t)]
    assert len(sents) == 4, sents
    words = [w for s in sents for w in WORD_RE.findall(s)]
    assert len(words) == 24 and sum(syllables(w) for w in words) == 55, words
    assert round(grade(sents), 2) == 13.79, grade(sents)
    assert [syllables(w) for w in ("the", "table", "free", "organizations", "infrastructure")] == [1, 2, 1, 5, 4]
    found = reading_findings("x", text)
    assert len(found) == 1 and "grade 13.8" in found[0], found
    assert reading_findings("x", ["A short line. Another one."]) == []


def _case_glossary_terms(tmp: Path) -> None:
    assert glossary_terms(_scratch(tmp)) == {"zero trust (zt)", "zero trust"}, glossary_terms(tmp)
    assert glossary_terms(_scratch(tmp, glossary=False)) == set()
    real = glossary_terms(bbd.ROOT)
    assert {"iaas (infrastructure as a service)", "iaas", "cloud provider"} <= real, len(real)


def _case_hash_ignores_generated_regions(tmp: Path) -> None:
    """Glossary links, the page finder, the pager, the reading-level switch
    and a deck line leave the page hash alone; one visible word moves it."""
    base = beginner_page_sha256(BPAGE)
    deck_line = bbd.deck_line_html(ID_A, "    ", BEGINNER)
    same = {
        "glossary link": _plant(BPAGE, "harmful software that copied",
                                '<a class="glossary-link" href="../../glossary.html#term-x">harmful</a> '
                                "software that copied"),
        "page finder": _plant(BPAGE, 'placeholder="Find on this page"', 'placeholder="Search this page"'),
        "page finder text": _plant(BPAGE, '<p class="page-finder-status">',
                                   '<p class="page-finder-status">Type to find'),
        "pager": _plant(BPAGE, "All breaches</a>", "Every breach kill chain</a>"),
        "reading level": _plant(BPAGE, "The technical version has the full", "The technical page has all the"),
        "deck line": _plant(BPAGE, "      <div class=\"inc-stat\"><strong>40 servers",
                            deck_line + "\n      <div class=\"inc-stat\"><strong>40 servers"),
    }
    for name, html in same.items():
        assert beginner_page_sha256(html) == base, name
    assert parse_beginner_page(same["deck line"], BPATH).text == parse_beginner_page(BPAGE, BPATH).text
    moved = _plant(BPAGE, "Divide the network.", "Split the network.")
    assert beginner_page_sha256(moved) != base


def _case_page_changes(tmp: Path) -> None:
    deck = _deck()
    entry = {"id": ID_A, "outline_sha256": "0" * 64, "page_sha256": beginner_page_sha256(BPAGE),
             "published": "2026-12-02"}
    assert BEGINNER.page_state(deck, BPAGE) == {"page_sha256": entry["page_sha256"]}
    assert BEGINNER.page_changes(deck, entry, BPAGE) == []
    moved = _plant(BPAGE, "Divide the network.", "Split the network.")
    found = BEGINNER.page_changes(deck, entry, moved)
    assert len(found) == 1 and "2026-12-02" in found[0], found


def _case_extract_order(tmp: Path) -> None:
    """--extract prints every part of the page in page order."""
    ex = extract_text(BPAGE, BPATH)
    order = [
        "reportedly took over a company's cloud account in 3 days",
        "3 days from first login to the reported takeover",
        "40 servers reached",
        "Password and login: The secret details",
        "Password vault: A store",
        "1. The attacker logs in with the stolen password.",
        "5. The attacker opens the password vault.",
        "Step 01: Getting a Password",
        "The attacker likely bought a stolen password",
        "Picture it like this: Picture a door code",
        "Infostealer: harmful software",
        "T1078",
        "Step 02: Wearing Down the Worker",
        STEP2_DESC_1,
        STEP2_DESC_2,
        "The same login check, two ways",
        "Step 03: Looking Around Inside",
        "Step 04: Opening the Vault",
        "Step 1: Check workers' devices before they connect.",
        "Steps 2 and 3: Use a login check",
        "Steps 1 to 4: Watch for odd logins.",
        "It covers the same four steps",
        "Example Report: https://example.com/report",
        "MITRE T1078: https://attack.mitre.org/techniques/T1078/",
    ]
    at = [ex.find(x) for x in order]
    missing = [x for x, i in zip(order, at) if i < 0]
    assert not missing, (missing, ex)
    assert at == sorted(at), [x for x, i, j in zip(order, at, at[1:]) if j < i]


def _beginner_tree(root: Path, outline: str | None = BOUTLINE, mapping: str | None = None) -> Path:
    """A scratch repository: the test page, glossary and timeline, the
    outline as test-chain.deck unless outline is None, and published.json
    when mapping is given."""
    _scratch(root)
    (root / "breaches" / "beginner").mkdir(parents=True)
    (root / BPATH).write_text(BPAGE, encoding="utf-8")
    decks = root / BEGINNER.outline_dir
    decks.mkdir(parents=True)
    if outline is not None:
        (decks / "test-chain.deck").write_text(outline, encoding="utf-8")
    if mapping is not None:
        (decks / "published.json").write_text(mapping, encoding="utf-8")
    return root


def _case_check_wired(tmp: Path) -> None:
    """--check runs the style limits and this gate on every outline."""
    with _rooted(_beginner_tree(tmp / "a")):
        rc, out = _capture(check_all)
        assert rc == 0 and "1 outlines checked" in out and "0 findings" in out, out
    with _rooted(_beginner_tree(tmp / "b", _plant(BOUTLINE, "stat: 3 days", "stat: 17 days"))):
        rc, out = _capture(check_all)
        assert rc == 1 and "number 17" in out, out


def _case_check_before_any_outline(tmp: Path) -> None:
    """With no outline written and nothing published, --check reads the
    pages' deck markup and passes; a mapping entry with no outline, or no
    pages at all, still fails."""
    with _rooted(_beginner_tree(tmp / "a", outline=None)):
        rc, out = _capture(check_all)
        assert rc == 0 and "0 outlines checked" in out and "1 beginner pages checked" in out, out
    with _rooted(_beginner_tree(tmp / "b", outline=None)):
        page = tmp / "b" / BPATH
        page.write_text(_plant(BPAGE, "  <div class=\"inc-header\">\n",
                               "  <div class=\"inc-header\">\n" + bbd.deck_line_html(ID_A, "    ", BEGINNER) + "\n"),
                        encoding="utf-8")
        rc, out = _capture(check_all)
        assert rc == 1 and "not in the mapping" in out, out
    entry = (f'{{"test-chain": {{"id": "{ID_A}", "outline_sha256": "{"0" * 64}", '
             f'"page_sha256": "{"1" * 64}", "published": "2026-12-02"}}}}\n')
    with _rooted(_beginner_tree(tmp / "c", outline=None, mapping=entry)):
        rc, out = _capture(check_all)
        assert rc == 1 and "no outlines found" in out, out
    (tmp / "d").mkdir()
    with _rooted(tmp / "d"):
        rc, out = _capture(check_all)
        assert rc == 1 and "nothing was checked" in out, out


ID_B = "1" + "B" * 43
ID_C = "1" + "C" * 43
ID_D = "1" + "D" * 43
STATS_END = "40 servers</strong> reached, as one firm reported</div>\n    </div>\n"


def _deck_line(pres_id: str = ID_A, indent: str = "    ") -> str:
    return bbd.deck_line_html(pres_id, indent, BEGINNER)


def _refused(html: str, needle: str) -> None:
    """insert_deck_line, and --stamp through it, refuse the page."""
    for fn in (lambda: insert_deck_line(html, ID_A), lambda: bbd.stamp_page(html, ID_A, BEGINNER)):
        try:
            fn()
        except ValueError as e:
            assert needle in str(e), (needle, str(e))
            continue
        raise AssertionError(f"the deck line went onto a page it should refuse ({needle})")


def _case_stamp_after_stats(tmp: Path) -> None:
    """--stamp puts the deck line on its own line at the end of inc-header,
    after the stats, indented as the inc-stats line is."""
    out = bbd.stamp_page(BPAGE, ID_A, BEGINNER)
    line = _deck_line()
    assert line.startswith('    <p class="u-mt-075" data-beginner-deck><strong>Slides:</strong> '), line
    assert [ln for ln in out.split("\n") if BEGINNER_DECK_ATTR in ln] == [line], out
    assert out == _plant(BPAGE, STATS_END, STATS_END + line + "\n"), out
    lines = out.split("\n")
    i = lines.index(line)
    assert lines[i - 1] == "    </div>" and lines[i + 1] == "  </div>", lines[i - 2: i + 2]
    # Control: the line follows the inc-stats line's indentation.
    deeper = _plant(BPAGE, '    <div class="inc-stats">', '      <div class="inc-stats">')
    assert _deck_line(indent="      ") + "\n  </div>\n" in bbd.stamp_page(deeper, ID_A, BEGINNER)


def _case_stamp_idempotent(tmp: Path) -> None:
    once = bbd.stamp_page(BPAGE, ID_A, BEGINNER)
    assert bbd.stamp_page(once, ID_A, BEGINNER) == once
    swapped = bbd.stamp_page(once, ID_B, BEGINNER)
    assert swapped == bbd.stamp_page(BPAGE, ID_B, BEGINNER) and ID_A not in swapped, swapped
    # A deck line anywhere else, or a second one, goes back to the one place.
    line = _deck_line() + "\n"
    moved = _plant(_plant(once, line, ""), '  <div class="inc-header">\n', '  <div class="inc-header">\n' + line)
    extra = _plant(once, "    </main>\n", line + "    </main>\n")
    for planted in (moved, extra):
        assert bbd.stamp_page(planted, ID_A, BEGINNER) == once, planted


def _case_stamp_remove(tmp: Path) -> None:
    assert bbd.stamp_page(bbd.stamp_page(BPAGE, ID_A, BEGINNER), None, BEGINNER) == BPAGE
    assert bbd.stamp_page(BPAGE, None, BEGINNER) == BPAGE


def _case_stamp_refuses_no_header(tmp: Path) -> None:
    """No inc-header opening on its own line, or no inc-stats inside it,
    leaves nowhere to put the deck line."""
    no_stats = BPAGE.replace('<div class="inc-stats">', '<div class="inc-figures">')
    primer = '  <section class="plain-section" aria-labelledby="plain-primer">\n'
    for html, needle in (
        (BPAGE.replace('<div class="inc-header">', '<div class="inc-top">'), "inc-header"),
        (_plant(BPAGE, '<div class="inc-header">\n    <div class="inc-meta">',
                '<div class="inc-header"><div class="inc-meta">'), "inc-header"),
        (no_stats, "inc-stats"),
        (_plant(no_stats, primer, primer + '    <div class="inc-stats">\n    </div>\n'), "inc-stats"),
    ):
        _refused(html, needle)


def _case_link_findings_missing_line(tmp: Path) -> None:
    mapping = {"test-chain": {"id": ID_A}}
    found = bbd.link_findings("test-chain", BPAGE, mapping, BEGINNER)
    assert len(found) == 1 and BPATH in found[0] and "no deck line" in found[0], found
    good = bbd.stamp_page(BPAGE, ID_A, BEGINNER)
    assert bbd.link_findings("test-chain", good, mapping, BEGINNER) == []
    line = _deck_line() + "\n"
    moved = _plant(_plant(good, line, ""), '  <div class="inc-header">\n', '  <div class="inc-header">\n' + line)
    found = bbd.link_findings("test-chain", moved, mapping, BEGINNER)
    assert len(found) == 1 and "not where --stamp puts it" in found[0] and "after the stats" in found[0], found
    found = bbd.link_findings("test-chain", good, {}, BEGINNER)
    assert len(found) == 1 and "not in the mapping" in found[0], found


def _case_check_page_untouched_marker(tmp: Path) -> None:
    """The stamped page holds neither marker check_page.py forbids on a
    beginner page (post-mortem links and the technical deck line)."""
    good = bbd.stamp_page(BPAGE, ID_A, BEGINNER)
    assert BEGINNER_DECK_ATTR in bbd._main_html(good), "control: the deck line is inside <main>"
    assert "data-breach-deck" not in good and "pm-link" not in good, good


def _entry_json(pres_id: str) -> dict:
    return {"id": pres_id, "outline_sha256": "0" * 64, "page_sha256": "1" * 64, "published": "2026-12-02"}


def _both_tree(root: Path, technical: dict, beginner: dict) -> Path:
    """A scratch repository holding both decks of test-chain: the technical
    outline, page and mapping, a timeline with the chain's card, and the
    beginner page, outline and mapping."""
    bbd._tree(root, {"test-chain": bbd._build_outline("test-chain")}, {"test-chain": bbd.PM_PAGE}, technical)
    (root / "glossary.html").write_text(GLOSSARY, encoding="utf-8")
    (root / "breaches" / "beginner").mkdir()
    (root / BPATH).write_text(BPAGE, encoding="utf-8")
    decks = root / BEGINNER.outline_dir
    decks.mkdir()
    (decks / "test-chain.deck").write_text(BOUTLINE, encoding="utf-8")
    (decks / "published.json").write_text(json.dumps(beginner, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return root


def _case_timeline_stamp_from_either_tool(tmp: Path) -> None:
    """Either tool's --stamp and --record writes the same timeline: the
    beginner deck leads the chain's strip and the technical deck's PDF stays
    beside it. Each tool's --check reads the strip, and each refuses to
    stamp while the other's mapping cannot be read."""
    hub = bbd.BREACH_HUB
    _both_tree(tmp, {"test-chain": _entry_json(ID_A)}, {"test-chain": _entry_json(ID_B)})
    tl = tmp / "breach-timeline.html"
    plain = tl.read_text(encoding="utf-8")
    assert BEGINNER.mapping_path == bbd.BEGINNER_MAPPING

    def want(own: str, lead: str) -> str:
        return hub.stamp(plain, {"test-chain": {"id": own}}, lead={"test-chain": lead})

    with _rooted(tmp):
        rc, out = _capture(bbd.stamp_all, bbd.BREACH)
        assert rc == 0 and tl.read_text(encoding="utf-8") == want(ID_A, ID_B), out
        rc, out = _capture(bbd.stamp_all, BEGINNER)
        assert rc == 0 and "breach-timeline.html" not in out and tl.read_text(encoding="utf-8") == want(ID_A, ID_B), out
        assert _deck_line(ID_B) in (tmp / BPATH).read_text(encoding="utf-8")
        rc, out = _capture(bbd.record, "test-chain", ID_C, bbd.BREACH)
        assert rc == 0 and tl.read_text(encoding="utf-8") == want(ID_C, ID_B), out
        rc, out = _capture(bbd.record, "test-chain", ID_D, BEGINNER)
        assert rc == 0 and tl.read_text(encoding="utf-8") == want(ID_C, ID_D), out
        for name, run in (("technical", lambda: bbd.check_all(bbd.BREACH)), ("beginner", check_all)):
            rc, out = _capture(run)
            assert "breach-timeline.html" not in out, (name, out)
        decked = tl.read_text(encoding="utf-8")
        tl.write_text(_plant(decked, f"d/{ID_D}/embed", f"d/{ID_C}/embed"), encoding="utf-8")
        for name, run in (("technical", lambda: bbd.check_all(bbd.BREACH)), ("beginner", check_all)):
            rc, out = _capture(run)
            assert rc == 1 and "breach-timeline.html" in out and "test-chain" in out, (name, out)
        tl.write_text(decked, encoding="utf-8")
        for kind, other in ((BEGINNER, bbd.BREACH), (bbd.BREACH, BEGINNER)):
            path = bbd.mapping_path(other)
            kept = path.read_text(encoding="utf-8")
            path.write_text("{not json", encoding="utf-8")
            before = bbd._snapshot(tmp)
            rc, out = _capture(bbd.stamp_all, kind)
            assert rc == 1 and bbd._rel(path) in out and bbd._snapshot(tmp) == before, (kind.name, out)
            path.write_text(kept, encoding="utf-8")


CASES = [
    ("parse_synthetic_page", _case_parse_synthetic_page),
    ("parse_step_paragraphs_and_comparison", _case_parse_step_paragraphs_and_comparison),
    ("parse_real_pages", _case_parse_real_pages),
    ("parse_no_kill_chain", _case_parse_no_kill_chain),
    ("clean_outline_passes", _case_clean_outline_passes),
    ("clean_outline_style", _case_clean_outline_style),
    ("number_not_on_page", _case_number_not_on_page),
    ("quote_not_on_page", _case_quote_not_on_page),
    ("why_label_not_worked", _case_why_label_not_worked),
    ("why_label_worked_ok", _case_why_label_worked_ok),
    ("technique_on_slide", _case_technique_on_slide),
    ("technique_in_notes_wrong_step", _case_technique_in_notes_wrong_step),
    ("step_unknown", _case_step_unknown),
    ("step_label_wrong", _case_step_label_wrong),
    ("steps_out_of_order", _case_steps_out_of_order),
    ("step_missing", _case_step_missing),
    ("idea_unknown", _case_idea_unknown),
    ("ideas_incomplete", _case_ideas_incomplete),
    ("word_unknown", _case_word_unknown),
    ("route_count_wrong", _case_route_count_wrong),
    ("defense_unknown_label", _case_defense_unknown_label),
    ("defenses_incomplete", _case_defenses_incomplete),
    ("figure_not_map", _case_figure_not_map),
    ("map_caption_not_none", _case_map_caption_not_none),
    ("no_map_slide", _case_no_map_slide),
    ("link_not_a_source", _case_link_not_a_source),
    ("link_csoh_page_missing", _case_link_csoh_page_missing),
    ("no_technical_link", _case_no_technical_link),
    ("no_question_or_answer", _case_no_question_or_answer),
    ("reading_grade_too_high", _case_reading_grade_too_high),
    ("sentence_too_long", _case_sentence_too_long),
    ("wiz_disclosure", _case_wiz_disclosure),
    ("as_of_future", _case_as_of_future),
    ("page_mismatch", _case_page_mismatch),
    ("technique_on_sources_slide_ok", _case_technique_on_sources_slide_ok),
    ("word_from_glossary_ok", _case_word_from_glossary_ok),
    ("defense_multi_step_label", _case_defense_multi_step_label),
    ("quote_curly_and_apostrophe", _case_quote_curly_and_apostrophe),
    ("defense_same_label_clean", _case_defense_same_label_clean),
    ("defense_shown_twice_sibling_dropped", _case_defense_shown_twice_sibling_dropped),
    ("defense_same_label_swapped", _case_defense_same_label_swapped),
    ("defense_line_matches_nothing", _case_defense_line_matches_nothing),
    ("defense_same_label_short", _case_defense_same_label_short),
    ("defense_labels_swapped", _case_defense_labels_swapped),
    ("ideas_swapped", _case_ideas_swapped),
    ("step_repeated", _case_step_repeated),
    ("map_missing_from_page", _case_map_missing_from_page),
    ("technique_in_notes_not_step", _case_technique_in_notes_not_step),
    ("number_in_title", _case_number_in_title),
    ("number_in_promise", _case_number_in_promise),
    ("no_answer_slide", _case_no_answer_slide),
    ("slide_text_grade_too_high", _case_slide_text_grade_too_high),
    ("notes_sentence_too_long", _case_notes_sentence_too_long),
    ("reading_measure_matches_check_page", _case_reading_measure_matches_check_page),
    ("glossary_terms", _case_glossary_terms),
    ("hash_ignores_generated_regions", _case_hash_ignores_generated_regions),
    ("page_changes", _case_page_changes),
    ("extract_order", _case_extract_order),
    ("check_wired", _case_check_wired),
    ("check_before_any_outline", _case_check_before_any_outline),
    ("stamp_after_stats", _case_stamp_after_stats),
    ("stamp_idempotent", _case_stamp_idempotent),
    ("stamp_remove", _case_stamp_remove),
    ("stamp_refuses_no_header", _case_stamp_refuses_no_header),
    ("link_findings_missing_line", _case_link_findings_missing_line),
    ("check_page_untouched_marker", _case_check_page_untouched_marker),
    ("timeline_stamp_from_either_tool", _case_timeline_stamp_from_either_tool),
]


def self_test() -> int:
    return _run_cases(CASES, "self-test")


def self_test_render() -> int:
    try:
        import beginner_deck_render
    except ImportError as e:
        print(f"self-test-render: cannot import the renderer: {e}")
        return 1
    return _run_cases(beginner_deck_render.RENDER_CASES, "self-test-render")


# The command line is the breach deck tool's plus --extract. --extract and
# --check run this module's own functions; every other mode is
# build_breach_decks.run_mode with the BEGINNER kind.
def main() -> int:
    ap = bbd.arg_parser(BEGINNER, __doc__.split("\n\n")[0])
    ap.add_argument(
        "--extract", metavar="SLUG",
        help="print a beginner page's parts in page order: summary, stats, ideas, route, steps, defenses, sources",
    )
    args = ap.parse_args()
    if args.extract:
        try:
            print(extract(args.extract), end="")
        except (OSError, ValueError, OutlineError) as e:
            print(f"extract: {e}")
            return 1
        return 0
    if args.check:
        return check_all()
    return bbd.run_mode(ap, args, BEGINNER, self_test, self_test_render)


if __name__ == "__main__":
    sys.exit(main())
