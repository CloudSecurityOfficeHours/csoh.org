#!/usr/bin/env python3
"""
Render a beginner kill chain deck (a BDeck parsed with
build_beginner_decks.BEGINNER) to a 16:9 .pptx, and reopen the saved file to
verify it.

A beginner deck is the slide deck of one page in breaches/beginner/, the
plain-language version of a breach kill chain page; its outline is
tools/decks/beginner/<slug>.deck. build_beginner_decks.py --build calls this
module's render_deck and then verify_pptx on each outline it is given, and
its --self-test-render runs RENDER_CASES, at the foot of this file. Running
this file directly runs the same cases. tools/DECKS_README.md describes the
whole deck system.

The layouts the beginner kind shares with the breach decks unchanged (text,
compare, question, answer, links) are breach_deck_render.py's, drawn by its
render_deck. This module adds:

- stats: the breach stat tiles, sized for a beginner page's header stats,
  whose values are often words;
- figure: the page's map as a picture. With prose, no caption and a map
  no wider than FIGURE_SIDE_MAX_RATIO, the prose sits in a column on the
  left and the map on its panel on the right, as tall as the slide allows
  under the heading; otherwise it is topic_deck_render.py's figure, the
  prose across the slide and the map under it;
- step: a band across the top reading "STEP <n> · <PHASE>" in the step's
  accent, the number on a tile beside the heading, the prose, the "Picture
  it like this" analogy in a panel that echoes the page's (an amber edge on
  amber tint), the step's words as rows of term and meaning, and the "Why it
  worked" line pinned to the bottom in a panel on the page's red tint, its
  edge and label a darker red that clears 4.5:1 on that tint;
- ideas: one box per idea, its name in bold over its line, in two columns
  when there are more than three;
- route: the map's numbered route, each number in a red circle like the
  map's badges, in two columns when there are more than five points;
- words: rows of term and meaning, side by side; more than four take two
  columns, each term over its meaning;
- defenses: one card per defense, the step label as the page writes it on
  a green chip, the "what" in bold and the "how" under it;
- the beginner look: a BEGINNER label above the cover's title, a
  "· Beginner" marker after the address in every footer, and the words of
  the generated "how to use" and closing slides.

Every element's height is estimated before it is placed, as the breach
renderer does, and anything that would end below the content limit raises
LayoutError naming the outline slide before a file is written. The step
accents are the site's step colours (breach-timeline.css, .step-*) darkened
by breach_deck_render._darken_for_white until white text clears 4.5:1.

A deck draws every slide of one layout this module sizes (stats, step,
ideas, route, words, defenses) at one level of LEVELS: the roomiest at which
all of them fit. render_deck starts at LOOK's sizes and moves a layout one
level tighter each time one of its slides overflows. A slide that overflows
at the tightest level raises LayoutError saying about how much text to cut.

The map renders with Playwright through topic_deck_render, with the
repository served as the site root, since a beginner page sits in
breaches/beginner/ and names its stylesheets from the root. PNGs are cached
in topic_deck_render.figure_cache(), the git-ignored folder
tools/decks/topics/build/figures/ that the topic decks use too, by the hash
of the map's SVG.

build_beginner_decks.py imports this module only on its --build and
--self-test-render paths, so its --check and --self-test need neither
python-pptx nor Playwright.
"""

from __future__ import annotations

import functools
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import breach_deck_render as r  # noqa: E402
import build_beginner_decks as bb  # noqa: E402
import build_breach_decks as bbd  # noqa: E402
import build_topic_decks as btd  # noqa: E402
import topic_deck_render as tdr  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE  # noqa: E402
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

LayoutError = r.LayoutError
STYLE = r.STYLE
X, W, Y = r.X, r.W, r.Y
FOOTER_MARK = " · Beginner"
FOOTER_WORD = "Beginner"
COVER_LABEL = "BEGINNER"
PICTURE_LABEL = "PICTURE IT LIKE THIS"
# What a kill chain is, as every beginner page defines it.
KILL_CHAIN_MEANS = "the list of steps the attacker had to get through, in order."
WHY_LABEL = "WHY IT WORKED"

# The beginner page's own colours (breach-timeline.css, .kc-plain): the
# analogy panel's amber edge and tint, the "why" panel's red tint, the red
# of the map's numbered badges, and the green the site uses for what holds.
# The why panel's edge and label take red-700, since the page's red falls
# short of 4.5:1 on its own tint.
KEY = "b45309"
KEY_TINT = "fffbeb"
ATTACK = "dc2626"
ATTACK_TEXT = "b91c1c"
ATTACK_TINT = "fef2f2"
OK = "15803d"

# The site's step colours, in the order steps take them, arranged so that
# neighbouring steps never share a colour family.
STEP_HUES = ("ef4444", "6366f1", "f97316", "22d3ee", "a855f7", "10b981", "f59e0b")
STEP_COLORS = tuple(r._darken_for_white(h) for h in STEP_HUES)

# Sizes and spacing for the beginner layouts, in inches and points.
LOOK = {
    "band_pt": 18,
    "band_pad": 0.1,
    "after_band": 0.2,
    "tile": 0.85,
    "tile_pt": 40,
    "step_heading_pt": 30,
    "gap": 0.15,
    "step_pt": 20,
    "panel_pad": 0.1,
    "panel_accent_w": 0.08,
    "panel_label_pt": 14,
    "panel_pt": 20,
    "step_word_pt": 18,
    # A word row's term column is as wide as its widest term needs, within
    # these bounds; a term wider than the most wraps.
    "term_w": (1.4, 3.6),
    "term_gap": 0.25,
    "word_row_gap": 0.12,
    "col_gap": 0.4,
    "card_pad": 0.14,
    "card_gap": 0.18,
    "card_accent_w": 0.08,
    "idea_name_pt": 22,
    "idea_pt": 20,
    "idea_para_gap": 0.06,
    "route_pt": 20,
    "route_dot": 0.5,
    "route_dot_pt": 20,
    "route_text_gap": 0.2,
    "route_row_gap": 0.16,
    "words_pt": 20,
    "words_meaning_stacked_pt": 18,
    "chip_pt": 16,
    "chip_pad_x": 0.14,
    "chip_pad_y": 0.07,
    "chip_min_w": 1.3,
    "defense_what_pt": 20,
    "defense_how_pt": 18,
    "defense_para_gap": 0.04,
    "cover_x": 0.9,
    # The title starts where the breach cover's does, the label above it.
    "cover_title_y": 1.2,
    "cover_label_pt": 20,
    "cover_label_pad_x": 0.2,
    "cover_label_pad_y": 0.08,
    "cover_label_spacing_pt": 2.0,
    "cover_label_gap": 0.2,
    "footer_right_w": 1.5,
    # Prose above a layout's own content, and the stat tiles' text.
    "prose_pt": STYLE["body_pt"],
    "stat_label_pt": r.LOOK["stat_label_pt"],
    "stat_detail_pt": r.LOOK["stat_detail_pt"],
    "stat_pad": r.LOOK["stat_pad"],
    "stat_gap": r.LOOK["stat_gap"],
    # A step slide's analogy and why side by side across the bottom, in
    # place of one under the prose and one pinned under it all.
    "panels_side": False,
    # An idea's name in bold at the start of its line, in place of over it.
    "idea_name_inline": False,
    # Four stats in one row when two rows of two do not fit.
    "stats_row_of_four": False,
}
# Tighter sizes for a layout whose slides do not all fit at LOOK's, each
# level adding to the one before. A deck draws every slide of one layout
# at one level: the roomiest at which all of them fit. Body text stays at
# 18 pt or more.
LEVELS = (
    {},
    {"step_heading_pt": 28, "tile": 0.75, "tile_pt": 36, "after_band": 0.15, "gap": 0.12,
     "step_pt": 18, "panel_pt": 18, "idea_name_pt": 20, "idea_pt": 18, "card_pad": 0.12,
     "card_gap": 0.14, "route_pt": 18, "route_dot": 0.45, "route_dot_pt": 18, "route_row_gap": 0.12,
     "words_pt": 18, "defense_what_pt": 18, "prose_pt": 20, "stat_label_pt": 20, "stat_pad": 0.2,
     "stat_gap": 0.25},
    {"band_pad": 0.07, "after_band": 0.12, "gap": 0.1, "panel_pad": 0.08, "word_row_gap": 0.08,
     "step_heading_pt": 26, "tile": 0.7, "card_pad": 0.1, "card_gap": 0.1, "idea_name_pt": 18,
     "prose_pt": 18, "route_row_gap": 0.08, "stat_pad": 0.16, "stat_gap": 0.2},
    {"panels_side": True, "idea_name_inline": True, "stat_label_pt": 18, "stat_pad": 0.14,
     "stats_row_of_four": True},
    {"step_heading_pt": 24, "tile": 0.65, "tile_pt": 32},
)
# The layouts drawn at a level; every other layout is the breach one.
LEVELLED = ("stats", "step", "ideas", "route", "words", "defenses")


def sizes(level: int) -> dict:
    """LOOK with LEVELS applied up to level."""
    out = dict(LOOK)
    for over in LEVELS[:level + 1]:
        out.update(over)
    return out
# How many items one column takes before a layout goes to two.
IDEAS_PER_COLUMN, WORDS_PER_COLUMN, ROUTE_PER_COLUMN = 3, 4, 5
# The map slide, when it has prose and its picture is no wider than
# FIGURE_SIDE_MAX_RATIO (width over height): the prose in a column
# FIGURE_PROSE_W wide on the left, the picture on its panel in the rest of
# the width, at least FIGURE_COL_GAP to the right of it. At this ratio the
# picture beside the prose still comes out at least as tall as it would
# under a single line of prose across the slide; a wider one is drawn
# stacked, the prose across the slide and the picture under it.
FIGURE_SIDE_MAX_RATIO = 1.4
FIGURE_PROSE_W = 5.2
FIGURE_COL_GAP = 0.4
# A stat value's size: the largest of these at which every value on the
# slide fits its tile on one line, down to STAT_ONE_LINE_PT, else the
# largest at which each fits in two lines, and the tiles fit the room left.
STAT_VALUE_PTS = (72, 60, 48, 40, 36, 32, 28)
STAT_ONE_LINE_PT = 40
STAT_VALUE_LINES = 2


def step_color(stage: str) -> str:
    """The accent for a step: STEP_COLORS in order by its number, starting
    again past the end. A stage that is not a number takes the first."""
    try:
        n = int(stage)
    except (TypeError, ValueError):
        n = 1
    return STEP_COLORS[(n - 1) % len(STEP_COLORS)]


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def _ceil_emu(inches: float) -> float:
    """inches rounded up to a whole EMU, which a shape's width otherwise
    truncates."""
    return math.ceil(inches * 914400) / 914400


# ---------------------------------------------------------------------------
# The page: the topic page class (pictures, and a context holding the
# page's figures) with the beginner words and footer.
# ---------------------------------------------------------------------------


class _BeginnerPage(tdr._TopicPage):
    """A beginner slide. The generated slides read as the beginner page's,
    and the footer marks the deck as the beginner one."""

    NOTES_LINK = "Beginner kill chain"
    PAGE_NOUN = "beginner kill chain"
    # The first slide text to use "kill chain" explains it, in the words
    # every beginner page uses for it.
    HOW_TO_INTRO = (
        "Read it on your own or present it. Every fact about the incident comes from the csoh.org "
        f"beginner kill chain: {KILL_CHAIN_MEANS}",
        "Each new word is explained before a slide relies on it. The speaker notes are a presenter's "
        "script, and the technical version has more detail.",
    )
    CLOSING_HEADING = "Read the beginner kill chain"
    CLOSING_LEAD = "Every step, comparison and defense in plain words: "

    def footer(self, n: int, total: int) -> None:
        """The address and a bold "Beginner" after it on the left, in the
        link blue on a light slide and amber on a dark one; the slide
        number on the right."""
        top = STYLE["slide_h"] - STYLE["footer_from_bottom"] - STYLE["footer_h"]
        right_w = LOOK["footer_right_w"]
        pt, muted = STYLE["small_pt"], self.muted
        mark = STYLE["accent"] if self.dark else STYLE["bar"]
        self.box("footer-left", X, top, W - right_w, STYLE["footer_h"], [[
            r._Run(f"csoh.org/{self.deck.page}{FOOTER_MARK[:-len(FOOTER_WORD)]}", pt, muted),
            r._Run(FOOTER_WORD, pt, mark, bold=True),
        ]], track=False)
        self.box("footer-right", X + W - right_w, top, right_w, STYLE["footer_h"],
                 [r._p(f"{n} / {total}", pt, muted)], align=PP_ALIGN.RIGHT, track=False)


# ---------------------------------------------------------------------------
# Pieces the beginner layouts share.
# ---------------------------------------------------------------------------


def _prose(page, s, name: str, y: float, pt: float) -> float:
    """The slide's paragraphs, then bullets, in a box named name at y;
    returns its bottom (y when there are none)."""
    items = list(s.paragraphs) + [f"• {b}" for b in s.bullets]
    if not items:
        return y
    h = r._block_h(items, W, pt)
    page.box(name, X, y, W, h, [r._p(t, pt, STYLE["text"]) for t in items], gap=r.LOOK["para_gap"])
    return y + h


def _top(page, s, sz: dict) -> float:
    """The heading and any prose under it; returns where the layout's own
    content starts."""
    y = r._heading(page, s.heading, Y) + STYLE["block_gap"]
    if s.paragraphs or s.bullets:
        y = _prose(page, s, "body", y, sz["prose_pt"]) + STYLE["block_gap"]
    return y


def _label(text: str, color: str) -> list:
    return r._p(text, LOOK["panel_label_pt"], color, font="heading_font", bold=True,
                spacing=r.LOOK["type_spacing_pt"])


def _panel_h(text: str, sz: dict, w: float = W) -> tuple[float, float, float]:
    """A panel's label height, text height and whole height, for text set
    across the inner width of a panel w inches wide."""
    pad, aw = sz["panel_pad"], sz["panel_accent_w"]
    iw = w - aw - 2 * pad
    label_h = r._line_h(sz["panel_label_pt"]) + 0.04
    text_h = r._block_h([text], iw, sz["panel_pt"])
    return label_h, text_h, 2 * pad + label_h + text_h


def _panel(page, prefix: str, top: float, text: str, label: str, edge: str, tint: str, sz: dict,
           track: bool = True, x: float = X, w: float = W, h: float | None = None) -> float:
    """A panel w inches wide at (x, top): the tint, a coloured edge down its
    left side, a small label in the edge's colour and the text under it;
    h, when given, makes it taller than its text needs, to match a panel
    beside it. Shapes are named <prefix>-box (or <prefix> alone for the why
    panel, as the breach slides name theirs), -accent, -label and -text.
    Returns its bottom."""
    pad, aw = sz["panel_pad"], sz["panel_accent_w"]
    ix, iw = x + aw + pad, w - aw - 2 * pad
    label_h, text_h, need = _panel_h(text, sz, w)
    h = max(need, h or 0.0)
    box = prefix if prefix == "why" else f"{prefix}-box"
    page.box(box, x, top, w, h, fill=tint, track=track)
    page.box(f"{prefix}-accent", x, top, aw, h, fill=edge, track=track)
    page.box(f"{prefix}-label", ix, top + pad, iw, label_h, [_label(label, edge)], track=track)
    page.box(f"{prefix}-text", ix, top + pad + label_h, iw, text_h,
             [r._p(text, sz["panel_pt"], STYLE["text"])], track=track)
    return top + h


def _term_w(terms: list[str], pt: float, most: float) -> float:
    """The term column: as wide as the widest term set in bold at pt,
    measured safely, within LOOK's bounds and no wider than most."""
    lo, hi = LOOK["term_w"]
    need = max((r._safe_width(t, pt, bold=True) for t in terms), default=lo)
    return _clamp(need, lo, min(hi, most))


def _word_rows(page, pairs: list[list[str]], x: float, y: float, w: float, pt: float, sz: dict) -> float:
    """Rows of term (bold) and meaning side by side across w inches from
    (x, y), a hairline between rows; returns the bottom of the last. A
    term's lines are counted with the measure that sized its column."""
    tw = _term_w([t for t, _m in pairs], pt, w / 3)
    mx = x + tw + sz["term_gap"]
    mw = x + w - mx
    gap = sz["word_row_gap"]
    for i, (term, meaning) in enumerate(pairs):
        h = max(
            r._safe_rows(term, tw, pt, bold=True) * r._line_h(pt),
            r._rows(meaning, r._per_line(mw, pt)) * r._line_h(pt),
        ) + 0.1
        if i:
            page.box("word-rule", x, y - gap / 2, w, 0.012, fill=STYLE["light"])
        page.box("word-term", x, y, tw, h, [r._p(term, pt, STYLE["heading"], bold=True)])
        page.box("word-meaning", mx, y, mw, h, [r._p(meaning, pt, STYLE["text"])])
        y += h + gap
    return y - gap


def _columns(n: int, per_column: int, sz: dict) -> tuple[int, int, float]:
    """Columns, items per column and column width for n items when one
    column holds per_column."""
    cols = 1 if n <= per_column else 2
    per = math.ceil(n / cols)
    return cols, per, (W - sz["col_gap"] * (cols - 1)) / cols


def _grid(n: int, per: int, heights: list[float], gap: float) -> list[tuple[int, float, float]]:
    """Each item's column, top offset and height in a grid filled down the
    first column first, rows sharing their tallest item's height so the
    columns line up."""
    row_hs = [max(heights[k] for k in range(row, n, per)) for row in range(per)]
    out = []
    for i in range(n):
        col, row = divmod(i, per)
        out.append((col, sum(row_hs[:row]) + gap * row, row_hs[row]))
    return out


# ---------------------------------------------------------------------------
# The beginner layouts.
# ---------------------------------------------------------------------------


def _value_rows(text: str, width: float, pt: float) -> int | None:
    """Lines a stat value wraps to across width inches at pt, whole words
    filling each line, each word measured safely in the heading face
    (breach_deck_render._heading_width); None when one word alone is wider
    than the line, since Google Slides would break it mid-word."""
    space = r._heading_width(" ", pt)
    rows, cur = 1, 0.0
    for word in text.split():
        w = r._heading_width(word, pt)
        if w > width + 1e-9:
            return None
        if cur == 0:
            cur = w
        elif cur + space + w <= width + 1e-9:
            cur += space + w
        else:
            rows += 1
            cur = w
    return rows


def _render_stats(page, s, sz: dict) -> None:
    """The breach stat tiles, sized for a beginner page's header stats,
    whose values are often words ("Who did it:", "About 9,931 accounts").
    Two or three stats take one row; four take two rows of two, or, with
    stats_row_of_four, one row of four when two rows do not fit. The values share one size: the
    largest in STAT_VALUE_PTS at which each fits its tile on one line (no
    smaller than STAT_ONE_LINE_PT), else in two lines, with the tiles and
    any prose under them inside the slide. When nothing fits, LayoutError
    names the slide and why."""
    y = r._heading(page, s.heading, Y) + r.LOOK["section_gap"]
    stats = s.items.get("stat", [])
    n = max(1, len(stats))
    gap, pad, pgap = sz["stat_gap"], sz["stat_pad"], r.LOOK["stat_para_gap"]
    lpt, dpt = sz["stat_label_pt"], sz["stat_detail_pt"]
    prose = list(s.paragraphs) + [f"• {b}" for b in s.bullets]
    after = r._block_h(prose, W, sz["prose_pt"]) + r.LOOK["section_gap"] if prose else 0.0
    room = page.floor - y - after

    def tile_h(inner: float, vpt: float, lines: int, label: str, detail: str) -> float:
        return (2 * pad + 2 * pgap + 0.1 + lines * r._line_h(vpt, heading=True)
                + r._rows(label, r._per_line(inner, lpt, bold=True)) * r._line_h(lpt)
                + r._rows(detail, r._per_line(inner, dpt)) * r._line_h(dpt))

    def fit():
        tallest = None
        for per in ((2, 4) if n == 4 and sz["stats_row_of_four"] else (2,) if n == 4 else (n,)):
            nrows = math.ceil(n / per)
            tw = (W - gap * (per - 1)) / per
            inner = tw - 2 * pad
            first = r.LOOK["stat_value_pt"][min(max(per, 2), 4)]
            tries = [(pt, 1) for pt in STAT_VALUE_PTS if STAT_ONE_LINE_PT <= pt <= first]
            tries += [(pt, STAT_VALUE_LINES) for pt in STAT_VALUE_PTS if pt <= first]
            for vpt, most in tries:
                lines = [_value_rows(value, inner, vpt) for value, _l, _d in stats]
                if any(k is None or k > most for k in lines):
                    continue
                th = max(tile_h(inner, vpt, k, label, detail) for k, (_v, label, detail) in zip(lines, stats))
                grid = nrows * th + gap * (nrows - 1)
                if grid <= room + 1e-9:
                    return per, tw, th, grid, vpt
                tallest = grid if tallest is None else min(tallest, grid)
        if tallest is None:
            raise LayoutError(
                f"{page.where}: a stat value does not fit its tile in {STAT_VALUE_LINES} lines at "
                f"{STAT_VALUE_PTS[-1]} pt; shorten the longest value or move its words to the label"
            )
        raise LayoutError(
            f"{page.where}: the stat tiles need {tallest:.2f} in at the least and the slide has "
            f"{room:.2f} in under the heading{' and above the prose' if prose else ''}; shorten the "
            "longest labels and details" + (", or the prose" if prose else "")
        )

    per, tw, th, grid, vpt = fit()
    for i, (value, label, detail) in enumerate(stats):
        col, row = i % per, i // per
        page.box("stat-tile", X + col * (tw + gap), y + row * (th + gap), tw, th, [
            r._p(value, vpt, STYLE["accent"], font="heading_font", bold=True),
            r._p(label, lpt, STYLE["white"], bold=True),
            r._p(detail, dpt, STYLE["light"]),
        ], fill=STYLE["dark"], kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06, margins=pad, gap=pgap)
    _prose(page, s, "body", y + grid + r.LOOK["section_gap"], sz["prose_pt"])


def _step_band(page, text: str, color: str, sz: dict) -> float:
    """The band across the top in the step's accent; returns its height.
    It runs the full slide width and its text lines up with the content."""
    pt, sp, pad = sz["band_pt"], r.LOOK["band_spacing_pt"], sz["band_pad"]
    h = r._rows(text, r._caps_per_line(W, pt, sp)) * r._line_h(pt) + 2 * pad
    right = STYLE["slide_w"] - X - W
    page.box("step-band", 0, 0, STYLE["slide_w"], h,
             [r._p(text, pt, STYLE["white"], font="heading_font", bold=True, spacing=sp)],
             fill=color, margins=(X, 0, right, 0), anchor=MSO_ANCHOR.MIDDLE)
    return h


def _render_step(page, s, sz: dict) -> None:
    """One step of the attack: the band, the number tile and heading, the
    why line pinned to the bottom, then the prose, the analogy panel and
    the step's words in the room between. With panels_side, the analogy
    and the why share the bottom side by side, the words under the prose."""
    stage = s.stage or ""
    color = step_color(stage)
    num = str(int(stage)) if stage.isdigit() else stage
    y = _step_band(page, f"STEP {num} · {(s.phase or '').upper()}", color, sz) + sz["after_band"]
    tile = sz["tile"]
    page.box("step-number", X, y, tile, tile,
             [r._p(num, sz["tile_pt"], STYLE["white"], font="heading_font", bold=True)],
             fill=color, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, wrap=False)
    hx = X + tile + r.LOOK["section_gap"]
    y = r._heading(page, s.heading, y, x=hx, w=X + W - hx, pt=sz["step_heading_pt"], min_h=tile)

    why = [w for (w,) in s.items.get("why", [])]
    pictures = [p for (p,) in s.items.get("picture", [])]
    gap = sz["gap"]
    if sz["panels_side"] and why and pictures:
        half = (W - sz["col_gap"]) / 2
        h = max(_panel_h(pictures[0], sz, half)[2], _panel_h(why[0], sz, half)[2])
        top = page.claim_bottom(h, gap)
        _panel(page, "picture", top, pictures[0], PICTURE_LABEL, KEY, KEY_TINT, sz, track=False, w=half, h=h)
        _panel(page, "why", top, why[0], WHY_LABEL, ATTACK_TEXT, ATTACK_TINT, sz, track=False,
               x=X + half + sz["col_gap"], w=half, h=h)
        pictures = []
    elif why:
        h = _panel_h(why[0], sz)[2]
        _panel(page, "why", page.claim_bottom(h, gap), why[0], WHY_LABEL, ATTACK_TEXT, ATTACK_TINT, sz,
               track=False)
    y = _prose(page, s, "step-text", y + gap, sz["step_pt"])
    for picture in pictures:
        y = _panel(page, "picture", y + gap, picture, PICTURE_LABEL, KEY, KEY_TINT, sz)
    words = s.items.get("word", [])
    if words:
        _word_rows(page, words, X, y + gap + sz["word_row_gap"] / 2, W, sz["step_word_pt"], sz)


def _render_ideas(page, s, sz: dict) -> None:
    """One box per idea, its name in bold over its one plain line (or at
    its start, with idea_name_inline), on a white card with a blue edge."""
    y = _top(page, s, sz)
    ideas = s.items.get("idea", [])
    cols, per, cw = _columns(len(ideas), IDEAS_PER_COLUMN, sz)
    pad, aw = sz["card_pad"], sz["card_accent_w"]
    iw = cw - aw - 2 * pad
    npt, pt, pgap = sz["idea_name_pt"], sz["idea_pt"], sz["idea_para_gap"]

    inline = sz["idea_name_inline"]

    def text_h(name: str, line: str) -> float:
        if inline:
            return r._rows(f"{name}: {line}", r._per_line(iw, pt, bold=True)) * r._line_h(pt) + 0.1
        return (r._rows(name, r._per_line(iw, npt, bold=True)) * r._line_h(npt) + pgap
                + r._rows(line, r._per_line(iw, pt)) * r._line_h(pt) + 0.1)

    def paras(name: str, line: str) -> list:
        if inline:
            return [[r._Run(f"{name}: ", pt, STYLE["heading"], bold=True), r._Run(line, pt, STYLE["text"])]]
        return [r._p(name, npt, STYLE["heading"], bold=True), r._p(line, pt, STYLE["text"])]

    heights = [2 * pad + text_h(name, line) for name, line in ideas]
    for (col, dy, h), (name, line) in zip(_grid(len(ideas), per, heights, sz["card_gap"]), ideas):
        x, top = X + col * (cw + sz["col_gap"]), y + dy
        page.box("idea-card", x, top, cw, h, fill=STYLE["white"], line=(STYLE["light"], 1))
        page.box("idea-accent", x, top, aw, h, fill=STYLE["bar"])
        page.box("idea", x + aw + pad, top + pad, iw, h - 2 * pad, paras(name, line), gap=pgap)


def _render_route(page, s, sz: dict) -> None:
    """The map's numbered route: each number in a red circle like the map's
    badges, the point beside it, level with its first line."""
    y = _top(page, s, sz)
    points = [p for (p,) in s.items.get("point", [])]
    cols, per, cw = _columns(len(points), ROUTE_PER_COLUMN, sz)
    d, pt = sz["route_dot"], sz["route_pt"]
    tx = d + sz["route_text_gap"]
    tw = cw - tx
    # The point's first line is centred on its circle.
    lift = (d - r._line_h(pt)) / 2

    def text_h(p: str) -> float:
        return r._rows(p, r._per_line(tw, pt)) * r._line_h(pt) + 0.1

    heights = [max(d, lift + text_h(p)) for p in points]
    for i, ((col, dy, _h), p) in enumerate(zip(_grid(len(points), per, heights, sz["route_row_gap"]), points)):
        x, top = X + col * (cw + sz["col_gap"]), y + dy
        page.box("route-number", x, top, d, d,
                 [r._p(str(i + 1), sz["route_dot_pt"], STYLE["white"], font="heading_font", bold=True)],
                 fill=ATTACK, kind=MSO_SHAPE.OVAL, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, wrap=False)
        page.box("route-text", x + tx, top + lift, tw, text_h(p), [r._p(p, pt, STYLE["text"])])


def _render_words(page, s, sz: dict) -> None:
    """Rows of term and meaning. Up to WORDS_PER_COLUMN words run side by
    side across the slide; more take two columns, each term in bold over
    its meaning."""
    y = _top(page, s, sz)
    words = s.items.get("word", [])
    pt = sz["words_pt"]
    if len(words) <= WORDS_PER_COLUMN:
        _word_rows(page, words, X, y + sz["word_row_gap"] / 2, W, pt, sz)
        return
    _cols, per, cw = _columns(len(words), WORDS_PER_COLUMN, sz)
    mpt = sz["words_meaning_stacked_pt"]

    def parts(term: str, meaning: str) -> tuple[float, float]:
        return (r._safe_rows(term, cw, pt, bold=True) * r._line_h(pt) + 0.05,
                r._rows(meaning, r._per_line(cw, mpt)) * r._line_h(mpt) + 0.1)

    heights = [sum(parts(t, m)) for t, m in words]
    gap = sz["card_gap"]
    for i, ((col, dy, _h), (term, meaning)) in enumerate(zip(_grid(len(words), per, heights, gap), words)):
        x, top = X + col * (cw + sz["col_gap"]), y + dy
        th, mh = parts(term, meaning)
        if i % per:
            page.box("word-rule", x, top - gap / 2, cw, 0.012, fill=STYLE["light"])
        page.box("word-term", x, top, cw, th, [r._p(term, pt, STYLE["heading"], bold=True)])
        page.box("word-meaning", x, top + th, cw, mh, [r._p(meaning, mpt, STYLE["text"])])


def _render_defenses(page, s, sz: dict) -> None:
    """One card per defense, down the slide: the step label on a green chip
    in a column as wide as the widest label, then the what in bold and the
    how under it, in one box so the how follows however the what wraps."""
    y = _top(page, s, sz)
    rows = s.items.get("defense", [])
    pad, cpt = sz["card_pad"], sz["chip_pt"]
    px, py = sz["chip_pad_x"], sz["chip_pad_y"]
    chip_w = _ceil_emu(max([sz["chip_min_w"]] + [r._safe_width(lbl, cpt, bold=True) + 2 * px
                                                    for lbl, _w, _h in rows]))
    chip_h = r._line_h(cpt) + 2 * py
    tx = X + pad + chip_w + r.LOOK["section_gap"]
    tw = X + W - pad - tx
    wpt, hpt, pgap = sz["defense_what_pt"], sz["defense_how_pt"], sz["defense_para_gap"]
    for label, what, how in rows:
        th = (r._rows(what, r._per_line(tw, wpt, bold=True)) * r._line_h(wpt) + pgap
              + r._rows(how, r._per_line(tw, hpt)) * r._line_h(hpt) + 0.1)
        h = 2 * pad + max(chip_h, th)
        page.box("defense-card", X, y, W, h, fill=STYLE["white"], line=(STYLE["light"], 1))
        page.box("chip", X + pad, y + pad, chip_w, chip_h,
                 [r._p(label, cpt, STYLE["white"], bold=True)], fill=OK,
                 kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.2, margins=(px, py, px, py),
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        page.box("defense", tx, y + pad, tw, th, [
            r._p(what, wpt, STYLE["heading"], bold=True),
            r._p(how, hpt, STYLE["text"]),
        ], gap=pgap)
        y += h + sz["card_gap"]


def _render_figure(page, s) -> None:
    """The map. With prose, no caption and a picture no wider than
    FIGURE_SIDE_MAX_RATIO, two columns under the heading: the prose on the
    left, FIGURE_PROSE_W wide at topic_deck_render's lead size, and the
    picture on its panel on the right, as tall as the room from under the
    heading to the floor allows and as wide as the rest of the width
    allows. The prose starts at the content's left edge and the panel ends
    at its right edge, the heading's two edges, and any width the picture
    does not take falls between them. Anything else is topic_deck_render's
    figure: the prose across the slide, the picture under it and any
    caption under that."""
    fig = page.ctx.page.figures.get(s.figure)
    path = page.ctx.art.get(s.figure)
    if fig is None or path is None or btd.slide_caption(fig, s) or not (s.paragraphs or s.bullets):
        tdr._render_figure(page, s)
        return
    px_w, px_h = tdr._checked(s.where, path)
    if px_w / px_h > FIGURE_SIDE_MAX_RATIO:
        tdr._render_figure(page, s)
        return
    look = tdr.LOOK
    pad = look["panel_pad"]
    area = r._heading(page, s.heading, Y) + STYLE["block_gap"]
    room = page.floor - area - 2 * pad
    if room < look["min_picture_h"]:
        raise LayoutError(f"{s.where}: the figure has {room:.2f} in of height left, under "
                          f"{look['min_picture_h']} in; shorten the heading or the prose")
    w, h = tdr._fit(px_w, px_h, W - FIGURE_PROSE_W - FIGURE_COL_GAP - 2 * pad, room)
    top = area + (room - h) / 2
    x = X + W - pad - w
    panel_h = h + 2 * pad
    # The prose is centred on the panel's middle line, in a box as tall as
    # the panel; prose taller than the panel runs down from its top.
    items = list(s.paragraphs) + [f"• {b}" for b in s.bullets]
    pt = look["lead_pt"]
    page.box("body", X, top, FIGURE_PROSE_W, max(panel_h, r._block_h(items, FIGURE_PROSE_W, pt)),
             [r._p(t, pt, STYLE["light"] if page.dark else STYLE["text"]) for t in items],
             gap=r.LOOK["para_gap"], anchor=MSO_ANCHOR.MIDDLE)
    page.box("figure-panel", x - pad, top, w + 2 * pad, panel_h, fill=look["panel"],
             line=(look["panel_line"], look["panel_line_pt"]))
    page.picture("figure", path, x, top + pad, w, h, fig.title)


def _render_cover(page) -> None:
    """The BEGINNER label on the amber accent, then the breach cover's
    title, promise and lines under it."""
    pt, sp = LOOK["cover_label_pt"], LOOK["cover_label_spacing_pt"]
    px, py = LOOK["cover_label_pad_x"], LOOK["cover_label_pad_y"]
    w = _ceil_emu(r._heading_width(COVER_LABEL, pt, sp) + 2 * px)
    h = r._line_h(pt) + 2 * py
    x, title_y = LOOK["cover_x"], LOOK["cover_title_y"]
    y = title_y - LOOK["cover_label_gap"] - h
    page.box("beginner-label", x, y, w, h,
             [r._p(COVER_LABEL, pt, STYLE["dark"], font="heading_font", bold=True, spacing=sp)],
             fill=STYLE["accent"], kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5,
             margins=(px, 0, px, 0), align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, wrap=False)
    r.cover_text(page, x, title_y, r.COVER_W, STYLE["cover_title_pt"],
                 STYLE["cover_promise_pt"])


DRAW = {
    "stats": _render_stats,
    "step": _render_step,
    "ideas": _render_ideas,
    "route": _render_route,
    "words": _render_words,
    "defenses": _render_defenses,
}
assert set(DRAW) == set(LEVELLED)


def renderers(levels: dict[str, int] | None = None) -> dict:
    """Every layout's renderer: the breach ones, the beginner figure, and
    the beginner ones drawn at the level levels names for each (0 when it
    names none)."""
    levels = levels or {}
    return {
        **r.RENDERERS,
        "figure": _render_figure,
        **{k: functools.partial(_drawn, draw, sizes(levels.get(k, 0))) for k, draw in DRAW.items()},
    }


def _drawn(draw, sz: dict, page, s) -> None:
    draw(page, s, sz)


RENDERERS = renderers()
OVERFLOW_RE = re.compile(r"content would end at (?P<end>[\d.]+) in; this slide has room to (?P<room>[\d.]+) in$")
# Words on one 18 pt line across the slide, for the hint below.
WORDS_PER_LINE = 15


def _cut_hint(message: str) -> str:
    """message, from a slide that overflows at the tightest level, with how
    much to cut when it says how far over it runs."""
    m = OVERFLOW_RE.search(message)
    if not m:
        return f"{message} (at the tightest sizes)"
    lines = math.ceil((float(m["end"]) - float(m["room"])) / r._line_h(18) - 1e-9)
    return (f"{message} at the tightest sizes; cut about {lines} line{'s' if lines > 1 else ''} of text "
            f"(some {lines * WORDS_PER_LINE} words) from the slide")


def page_class(deck, page_html: str | None = None, art: dict[str, Path] | None = None):
    """The page class for deck's slides, holding the beginner page's
    figures. page_html is the page's HTML (read from the tree when None);
    art maps each figure the deck shows (the map) to its PNG, rendered and
    cached with Playwright when None."""
    if page_html is None:
        page_html = (bbd.ROOT / deck.page).read_text(encoding="utf-8")
    page = btd.parse_topic_page(page_html, deck.page)
    if art is None:
        wanted = [s.figure for s in deck.slides if s.layout == "figure" and s.figure in page.figures]
        art = (tdr.render_figure_pngs(bbd.ROOT / deck.page, wanted, tdr.figure_cache(), root=bbd.ROOT)
               if wanted else {})
    return functools.partial(_BeginnerPage, ctx=tdr._Context(page, art, None, {}))


def render_deck(deck, out: Path, page_html: str | None = None, art: dict[str, Path] | None = None,
                levels: dict[str, int] | None = None) -> Path:
    """Write the beginner deck as a .pptx at out (page_html and art as
    page_class takes them). Every slide of a beginner layout is drawn at one
    level, the roomiest at which all of the deck's slides of that layout
    fit; levels, when given, is filled with the level each layout took. A
    slide that fits at none raises LayoutError, as the figure's problems
    raise topic_deck_render.FigureError, before anything is written."""
    cls = page_class(deck, page_html, art)
    levels = {} if levels is None else levels
    while True:
        try:
            return r.render_deck(deck, out, page_cls=cls, renderers=renderers(levels), cover=_render_cover)
        except LayoutError as e:
            s = next((s for s in deck.slides if str(e).startswith(f"{s.where}:")), None)
            if s is None or s.layout not in LEVELLED:
                raise
            if levels.get(s.layout, 0) == len(LEVELS) - 1:
                raise LayoutError(_cut_hint(str(e))) from None
            levels[s.layout] = levels.get(s.layout, 0) + 1


# ---------------------------------------------------------------------------
# Verification of the saved file.
# ---------------------------------------------------------------------------

# Labels held to the 14 pt floor besides breach_deck_render.SMALL_SHAPES.
SMALL_SHAPES = ("picture-label",)
_SMALL_RUN_RE = re.compile(
    rf"^(?P<tag>.+ slide \d+): (?P<name>[\w-]+) run is (?P<pt>[\d.]+) pt, below {r.LOOK['body_floor_pt']}$")


def _beginner_exempt(finding: str, path: Path, deck) -> bool:
    """Whether a breach verify finding is one the beginner look makes on
    purpose: the footer address followed by the beginner marker, and a
    small label at or above the label floor. Only these exact findings are
    set aside; this module checks both itself."""
    m = _SMALL_RUN_RE.match(finding)
    if m and m["name"] in SMALL_SHAPES and float(m["pt"]) >= r.LOOK["small_floor_pt"]:
        return True
    want, technical = f"csoh.org/{deck.page}{FOOTER_MARK}", f"csoh.org/{deck.page}"
    return re.fullmatch(rf"{re.escape(path.name)} slide \d+: footer-left is "
                        rf"{re.escape(repr(want))}, expected {re.escape(repr(technical))}", finding) is not None


def verify_pptx(path: Path, deck, pictures: bool = True, page_html: str | None = None) -> list[str]:
    """Every breach verify finding but the two the beginner look makes on
    purpose, plus: every footer reads the address and the beginner marker;
    the cover carries the BEGINNER label; the figure slide carries its one
    picture, the map, with the page's SVG title as alt text, the caption its
    caption: line gives, its image's aspect ratio, enough pixels and more
    than one colour; and no other slide carries a picture."""
    findings = [f for f in r.verify_pptx(path, deck, pictures=pictures) if not _beginner_exempt(f, path, deck)]
    if page_html is None:
        page_html = (bbd.ROOT / deck.page).read_text(encoding="utf-8")
    page = btd.parse_topic_page(page_html, deck.page)
    outline = {i + 3: s for i, s in enumerate(deck.slides)}
    footer = f"csoh.org/{deck.page}{FOOTER_MARK}"
    for n, slide in enumerate(r.reopen(path).slides, start=1):
        tag = f"{path.name} slide {n}"
        got = [sh.text_frame.text for sh in slide.shapes if sh.name == "footer-left"]
        if got != [footer]:
            findings.append(f"{tag}: footer-left is {got!r}, expected {footer!r}")
        labels = [sh.text_frame.text for sh in slide.shapes if sh.name == "beginner-label"]
        if labels != ([COVER_LABEL] if n == 1 else []):
            findings.append(f"{tag}: beginner label {labels!r}, expected "
                            f"{[COVER_LABEL] if n == 1 else []!r}")
        s = outline.get(n)
        want: list[tuple[str, str | None]] = []
        if s is not None and s.layout == "figure":
            fig = page.figures.get(s.figure)
            want = [("figure", fig.title if fig else None)]
            got = [sh.text_frame.text for sh in slide.shapes if sh.name == "figure-caption"]
            cap = btd.slide_caption(fig, s) if fig is not None else ""
            if fig is not None and got != ([cap] if cap else []):
                findings.append(f"{tag}: figure caption is {got!r}, expected {cap!r}")
        pics = [sh for sh in slide.shapes if sh.shape_type == MSO_SHAPE_TYPE.PICTURE]
        if [p.name for p in pics] != [name for name, _ in want]:
            findings.append(f"{tag}: pictures {[p.name for p in pics]}, expected {[name for name, _ in want]}")
        for pic, (_name, alt) in zip(pics, want):
            findings += tdr._picture_problems(tag, pic, alt)
    return findings


# ---------------------------------------------------------------------------
# Render cases. They need python-pptx and PIL; the last two need Playwright.
# build_beginner_decks.py --self-test-render runs them.
# ---------------------------------------------------------------------------

# Words of everyday length, for a field filled to its word limit.
FILLER = ("the attacker tried to log in again and every try sent a prompt to the worker's "
          "phone until one tired person pressed yes").split()


def _words(n: int) -> str:
    return " ".join(FILLER[i % len(FILLER)] for i in range(n)).capitalize() + "."


def _art(tmp: Path) -> dict[str, Path]:
    return {bb.MAP_FIGURE: tdr._png(tmp / "art" / "map.png", 1280, 900)}


def _render(tmp: Path, deck=None, name: str = "b.pptx", html: str = bb.BPAGE) -> Path:
    return render_deck(deck or bb._deck(), tmp / name, page_html=html, art=_art(tmp))


def _slides(path: Path) -> list:
    return list(r.reopen(path).slides)


def _named(slide, name: str) -> list:
    return [sh for sh in slide.shapes if sh.name == name]


def _one(slide, name: str):
    found = _named(slide, name)
    assert len(found) == 1, (name, [sh.name for sh in slide.shapes])
    return found[0]


def _text(slide, name: str) -> str:
    return _one(slide, name).text_frame.text


def _at(deck, layout: str, nth: int = 0) -> int:
    """The index in the saved file's slide list of the deck's nth slide of
    layout: the cover and "how to use" come first."""
    return [i for i, s in enumerate(deck.slides) if s.layout == layout][nth] + 2


def _bottom(sh) -> int:
    return sh.top + sh.height


def _layout_error(fn, *needles: str) -> LayoutError:
    """The LayoutError fn raises; its message holds at least one needle."""
    try:
        fn()
    except LayoutError as e:
        assert any(n in str(e) for n in needles), (needles, str(e))
        return e
    raise AssertionError("LayoutError was not raised")


def _replanted(src: Path, dst: Path, n: int, change) -> Path:
    """dst: src with change(slide) applied to file slide n (from 1)."""
    prs = r.reopen(src)
    change(list(prs.slides)[n - 1])
    prs.save(str(dst))
    return dst


def _case_step_slide_shapes(tmp: Path) -> None:
    deck = bb._deck()
    slides = _slides(_render(tmp, deck))
    first = slides[_at(deck, "step")]
    names = {sh.name for sh in first.shapes}
    want = {"step-band", "step-number", "step-text", "picture-box", "picture-label", "why", "word-term",
            "word-meaning"}
    assert want <= names, sorted(want - names)
    assert _text(first, "step-band") == "STEP 1 · GETTING A PASSWORD", _text(first, "step-band")
    assert _text(first, "picture-label") == "PICTURE IT LIKE THIS"
    assert _text(first, "why-label") == "WHY IT WORKED"
    assert _text(first, "word-term") == "Infostealer"
    # Down the slide: the prose, the picture box, the words, the why line.
    text, box, term, why = (_one(first, n) for n in ("step-text", "picture-box", "word-term", "why"))
    assert _bottom(text) <= box.top and _bottom(box) <= term.top and _bottom(term) <= why.top, (
        text.top, box.top, term.top, why.top)
    # The band spans the slide; the number tile and the band share the step's colour.
    band, tile = _one(first, "step-band"), _one(first, "step-number")
    assert band.left == 0 and abs(band.width - Inches(STYLE["slide_w"])) <= r.EMU_SLACK, (band.left, band.width)
    assert str(band.fill.fore_color.rgb) == str(tile.fill.fore_color.rgb)
    # Control: step 4 has no why: line and no word: line, and draws neither.
    last = slides[_at(deck, "step", 3)]
    assert _text(last, "step-band") == "STEP 4 · OPENING THE VAULT", _text(last, "step-band")
    assert not {sh.name for sh in last.shapes} & {"why", "why-label", "word-term", "word-meaning"}


def _case_step_overflow_reported(tmp: Path) -> None:
    """Every field at its word limit under a heading that wraps cannot fit,
    and the render says so before writing a file; a step as full as a real
    page's fits."""
    spec = bbd.LAYOUTS["step"]
    n = spec.max_field_words
    deck = bb._deck()
    s = next(x for x in deck.slides if x.layout == "step")
    s.heading = "The attacker flooded the contractor's phone with login prompts until one was approved"
    s.paragraphs = [_words(spec.max_prose_words)]
    s.items = {"picture": [[_words(n)]], "why": [[_words(n)]],
               "word": [[_words(n), _words(n)]] * spec.typed["word"][1]}
    out = tmp / "over.pptx"
    e = _layout_error(lambda: render_deck(deck, out, page_html=bb.BPAGE, art=_art(tmp)),
                      "content would end at", "in of height left")
    assert s.where in str(e), e
    # It was refused at the tightest sizes, and says how much to cut.
    assert re.search(r"at the tightest sizes; cut about \d+ lines? of text \(some \d+ words\)", str(e)), e
    assert not out.exists(), "a refused render left a file"
    # Control: a full step from a real page, its prose at the limit, a
    # long analogy, a one-line reason and two words, renders and verifies.
    s.heading = "A flood of login prompts until one was approved"
    s.paragraphs = [_words(spec.max_prose_words)]
    s.items = {"picture": [[_words(n)]], "why": [[_words(14)]],
               "word": [["MFA fatigue", _words(12)], ["Social engineering", _words(12)]]}
    out = render_deck(deck, out, page_html=bb.BPAGE, art=_art(tmp))
    assert verify_pptx(out, deck, page_html=bb.BPAGE) == [], verify_pptx(out, deck, page_html=bb.BPAGE)


def _case_footer_says_beginner(tmp: Path) -> None:
    deck = bb._deck()
    out = _render(tmp, deck)
    slides = _slides(out)
    want = f"csoh.org/{deck.page} · Beginner"
    got = [_text(sl, "footer-left") for sl in slides]
    assert got == [want] * len(slides), got
    assert all(t.endswith("· Beginner") for t in got)
    # Control: a footer without the marker is reported, naming the slide.

    def technical(sl):
        tf = _one(sl, "footer-left").text_frame
        tf.paragraphs[0].runs[0].text = f"csoh.org/{deck.page}"
        for run in tf.paragraphs[0].runs[1:]:
            run.text = ""

    f = verify_pptx(_replanted(out, tmp / "f.pptx", 5, technical), deck, page_html=bb.BPAGE)
    assert any("slide 5" in x and "footer-left" in x for x in f), f


def _case_cover_label_contrast(tmp: Path) -> None:
    deck = bb._deck()
    out = _render(tmp, deck)
    cover = _slides(out)[0]
    label = _one(cover, "beginner-label")
    assert label.text_frame.text == "BEGINNER", label.text_frame.text
    fill = str(label.fill.fore_color.rgb)
    runs = [run for p in label.text_frame.paragraphs for run in p.runs]
    assert runs and all(r.contrast(str(run.font.color.rgb), fill) >= 4.5 for run in runs), fill
    # Above the title, which follows it.
    assert _bottom(label) <= _one(cover, "title").top
    # Control: a technical cover has no such label, and verify reports a
    # beginner cover that lost it.
    tech = bbd._render_sample()
    assert not _named(_slides(r.render_deck(tech, tmp / "t.pptx"))[0], "beginner-label")

    def drop(sl):
        el = _one(sl, "beginner-label")._element
        el.getparent().remove(el)

    f = verify_pptx(_replanted(out, tmp / "nolabel.pptx", 1, drop), deck, page_html=bb.BPAGE)
    assert any("slide 1" in x and "BEGINNER" in x for x in f), f


def _case_map_picture_alt(tmp: Path) -> None:
    deck = bb._deck()
    art = _art(tmp)
    out = render_deck(deck, tmp / "m.pptx", page_html=bb.BPAGE, art=art)
    slides = _slides(out)
    k = _at(deck, "figure")
    pics = [sh for sh in slides[k].shapes if sh.shape_type == MSO_SHAPE_TYPE.PICTURE]
    title = btd.figures(bb.BPAGE)[bb.MAP_FIGURE].title
    assert title == "Map of the test attack", title
    assert [tdr._alt(p) for p in pics] == [title], [tdr._alt(p) for p in pics]
    assert pics[0].image.blob == art[bb.MAP_FIGURE].read_bytes()
    # caption: none prints no caption under the map.
    assert not _named(slides[k], "figure-caption")
    # No other slide carries a picture.
    assert all(sh.shape_type != MSO_SHAPE_TYPE.PICTURE
               for i, sl in enumerate(slides) if i != k for sh in sl.shapes)
    # Control: verify reports the map's alt text gone wrong.

    def realt(sl):
        next(sh for sh in sl.shapes if sh.shape_type == MSO_SHAPE_TYPE.PICTURE)._element.nvPicPr.cNvPr.set(
            "descr", "A map")

    f = verify_pptx(_replanted(out, tmp / "alt.pptx", k + 1, realt), deck, page_html=bb.BPAGE)
    assert any(f"slide {k + 1}" in x and "alt text" in x for x in f), f


def _figure_shapes(path: Path, k: int) -> list[tuple]:
    return [(sh.name, sh.left, sh.top, sh.width, sh.height) for sh in _slides(path)[k].shapes]


def _stacked(deck, tmp: Path, name: str, art: dict[str, Path]) -> Path:
    """deck rendered with topic_deck_render's figure in place of the
    beginner one."""
    cls = page_class(deck, bb.BPAGE, art)
    return r.render_deck(deck, tmp / name, page_cls=cls, renderers={**renderers(), "figure": tdr._render_figure},
                         cover=_render_cover)


def _case_map_beside_prose(tmp: Path) -> None:
    """A map no wider than FIGURE_SIDE_MAX_RATIO sits on its panel right of
    the prose, from just under the heading to the floor, taller than it
    would be under the prose, the prose centred on the panel's middle line
    and nothing below the floor. A wider map, a slide with no prose, and a
    slide that prints a caption are drawn exactly as topic_deck_render
    draws them."""
    deck = bb._deck()
    k = _at(deck, "figure")
    s = deck.slides[k - 2]
    floor = Inches(STYLE["bottom_limit"] - r.LOOK["footer_gap"])
    chrome = {r.BAR_SHAPE, "footer-left", "footer-right"}

    def side(art: dict[str, Path], name: str):
        out = render_deck(deck, tmp / name, page_html=bb.BPAGE, art=art)
        sl = _slides(out)[k]
        body, panel, pic = _one(sl, "body"), _one(sl, "figure-panel"), _one(sl, "figure")
        assert pic.left > body.left + body.width and panel.left >= body.left + body.width, (
            body.left + body.width, panel.left, pic.left)
        assert body.left == Inches(X) and abs(panel.left + panel.width - Inches(X + W)) <= r.EMU_SLACK
        assert abs(2 * body.top + body.height - 2 * panel.top - panel.height) <= 2 * r.EMU_SLACK
        assert body.text_frame.vertical_anchor == MSO_ANCHOR.MIDDLE
        low = [(sh.name, _bottom(sh)) for sh in sl.shapes if sh.name not in chrome and _bottom(sh) > floor]
        assert not low, (low, floor)
        assert verify_pptx(out, deck, page_html=bb.BPAGE) == [], verify_pptx(out, deck, page_html=bb.BPAGE)
        stacked = _one(_slides(_stacked(deck, tmp, f"stacked-{name}", art))[k], "figure")
        return sl, pic, stacked

    # A map shaped like the real square ones: the panel runs from just
    # under the heading to the floor.
    square = {bb.MAP_FIGURE: tdr._png(tmp / "art" / "square.png", 1080, 1104)}
    sl, pic, stacked = side(square, "square.pptx")
    panel, heading = _one(sl, "figure-panel"), _one(sl, "heading")
    assert panel.top - _bottom(heading) <= Inches(STYLE["block_gap"]) + r.EMU_SLACK
    assert floor - _bottom(panel) <= r.EMU_SLACK, (_bottom(panel), floor)
    assert pic.height > stacked.height, (pic.height, stacked.height)
    # At the threshold, under one line of prose, the picture is still no
    # shorter than stacked.
    assert len(s.paragraphs) == 1 and r._rows(s.paragraphs[0], r._per_line(W, tdr.LOOK["lead_pt"])) == 1
    edge_w = round(1000 * FIGURE_SIDE_MAX_RATIO)
    edge = {bb.MAP_FIGURE: tdr._png(tmp / "art" / "edge.png", edge_w, 1000)}
    _sl, pic, stacked = side(edge, "edge.pptx")
    assert pic.height >= stacked.height, (pic.height, stacked.height)
    # Control: a slide that prints the page's caption, a wide map, and a
    # map slide with no prose are the stacked layout shape for shape.
    s.caption = None
    out = render_deck(deck, tmp / "caption.pptx", page_html=bb.BPAGE, art=square)
    assert _figure_shapes(out, k) == _figure_shapes(_stacked(deck, tmp, "caption-stacked.pptx", square), k)
    assert _named(_slides(out)[k], "figure-caption")
    assert verify_pptx(out, deck, page_html=bb.BPAGE) == [], verify_pptx(out, deck, page_html=bb.BPAGE)
    s.caption = "none"
    for name, size in (("over", (edge_w + 2, 1000)), ("wide", (1600, 800))):
        wide = {bb.MAP_FIGURE: tdr._png(tmp / "art" / f"{name}.png", *size)}
        got = _figure_shapes(render_deck(deck, tmp / f"{name}.pptx", page_html=bb.BPAGE, art=wide), k)
        assert got == _figure_shapes(_stacked(deck, tmp, f"{name}-stacked.pptx", wide), k), (name, got)
        body, pic = (_one(_slides(tmp / f"{name}.pptx")[k], n) for n in ("body", "figure"))
        assert body.width == Inches(W) and pic.top > _bottom(body), name
    s.paragraphs = []
    got = _figure_shapes(render_deck(deck, tmp / "bare.pptx", page_html=bb.BPAGE, art=square), k)
    assert got == _figure_shapes(_stacked(deck, tmp, "bare-stacked.pptx", square), k), got
    # Control: a heading that leaves the map too little height is refused,
    # in topic_deck_render's words, naming the slide.
    s.paragraphs = ["Follow the numbers."]
    s.heading = _words(70)
    e = _layout_error(lambda: render_deck(deck, tmp / "short.pptx", page_html=bb.BPAGE, art=square),
                      "in of height left, under")
    assert str(e).startswith(f"{s.where}: the figure has ") and "shorten the heading or the prose" in str(e), e
    assert not (tmp / "short.pptx").exists()


def _case_generated_words(tmp: Path) -> None:
    deck = bb._deck()
    slides = _slides(_render(tmp, deck))

    def words(sl) -> str:
        return " ".join(sh.text_frame.text for sh in sl.shapes if sh.has_text_frame)

    how_to, closing = words(slides[1]), slides[-1]
    assert "beginner kill chain" in how_to, how_to
    # The first slide text to say "kill chain" explains it as the pages do.
    meaning = f"beginner kill chain: {KILL_CHAIN_MEANS}"
    assert meaning in how_to and how_to.find("kill chain") == how_to.find(meaning) + len("beginner "), how_to
    assert all(f"kill chain: {KILL_CHAIN_MEANS}" in (bbd.ROOT / p).read_text(encoding="utf-8")
               for p in sorted((bbd.ROOT / bb.BEGINNER.page_dir).glob("*.html"))[:5])
    # The generated words read as plainly as the slides must.
    generated = [*_BeginnerPage.HOW_TO_INTRO, _BeginnerPage.CLOSING_HEADING, _BeginnerPage.CLOSING_LEAD]
    assert bb.reading_findings("generated", generated) == [], bb.reading_findings("generated", generated)
    # Control: the technical deck's wording is gone.
    assert "Background" not in how_to and "sources it cites" not in how_to, how_to
    url = f"https://csoh.org/breaches/beginner/{deck.slug}.html"
    links = [run.hyperlink.address for sh in closing.shapes if sh.has_text_frame
             for p in sh.text_frame.paragraphs for run in p.runs if run.hyperlink.address]
    assert links == [url], links
    assert "Read the beginner kill chain" in words(closing), words(closing)
    # Every slide's notes end with the beginner page's address.
    notes = [sl.notes_slide.notes_text_frame.text for sl in slides]
    assert all(t.endswith(f"Beginner kill chain: {url}") for t in notes), notes[-1]


def _case_verify_clean_and_planted(tmp: Path) -> None:
    deck = bb._deck()
    out = _render(tmp, deck)
    assert verify_pptx(out, deck, page_html=bb.BPAGE) == [], verify_pptx(out, deck, page_html=bb.BPAGE)
    k = next(i for i, s in enumerate(deck.slides) if s.layout == "text") + 3

    def shrink(name: str, pt: float):
        def change(sl):
            _named(sl, name)[0].text_frame.paragraphs[0].runs[0].font.size = Pt(pt)
        return change

    f = verify_pptx(_replanted(out, tmp / "small.pptx", k, shrink("body", 12)), deck, page_html=bb.BPAGE)
    assert any(f"slide {k}" in x and "body run is 12.0 pt" in x for x in f), f
    # The picture label is a small label: held to 14 pt, not to the body's 18.
    s = _at(deck, "step") + 1
    f = verify_pptx(_replanted(out, tmp / "label12.pptx", s, shrink("picture-label", 12)), deck,
                    page_html=bb.BPAGE)
    assert any(f"slide {s}" in x and "picture-label run is 12.0 pt" in x for x in f), f
    f = verify_pptx(_replanted(out, tmp / "label14.pptx", s, shrink("picture-label", 14)), deck,
                    page_html=bb.BPAGE)
    assert f == [], f


def _variant(layout: str, key: str, rows: list[list[str]], heading: str = "More to know"):
    """The sample deck with its first layout slide's key: lines replaced."""
    deck = bb._deck()
    s = next(x for x in deck.slides if x.layout == layout)
    s.items = {key: rows}
    s.heading = heading
    return deck, _at(deck, layout)


def _lefts(slide, name: str) -> list[int]:
    return sorted({sh.left for sh in _named(slide, name)})


def _case_ideas_columns(tmp: Path) -> None:
    """Up to three ideas take one column; four or five take two, filled
    down the left column first. Each idea is one box, its name in bold
    over its line."""
    deck = bb._deck()
    sl = _slides(_render(tmp, deck))[_at(deck, "ideas")]
    boxes = _named(sl, "idea")
    assert len(boxes) == 2 and len(_lefts(sl, "idea")) == 1, [b.left for b in boxes]
    name, line = boxes[0].text_frame.paragraphs
    assert name.text == "Password and login" and name.runs[0].font.bold, name.text
    assert line.text.startswith("The secret details") and not line.runs[0].font.bold
    rows = [[f"Idea {c}", f"What idea {c} means, in one plain line."] for c in "ABCDE"]
    deck, k = _variant("ideas", "idea", rows)
    sl = _slides(_render(tmp, deck, "i5.pptx"))[k]
    assert len(_lefts(sl, "idea")) == 2, _lefts(sl, "idea")
    order = sorted(_named(sl, "idea"), key=lambda b: (b.left, b.top))
    assert [b.text_frame.paragraphs[0].text for b in order] == [f"Idea {c}" for c in "ABCDE"]
    # Control: three ideas stay in one column.
    deck, k = _variant("ideas", "idea", rows[:3])
    assert len(_lefts(_slides(_render(tmp, deck, "i3.pptx"))[k], "idea")) == 1


def _case_route_numbers_in_circles(tmp: Path) -> None:
    """Each route point is numbered in a filled circle, in order down the
    slide; six to eight points take two columns."""
    deck = bb._deck()
    sl = _slides(_render(tmp, deck))[_at(deck, "route")]
    dots, texts = _named(sl, "route-number"), _named(sl, "route-text")
    assert [d.text_frame.text for d in dots] == ["1", "2", "3", "4", "5"], [d.text_frame.text for d in dots]
    assert all(d.auto_shape_type == MSO_SHAPE.OVAL for d in dots)
    assert [t.text_frame.text for t in texts] == [p for (p,) in deck.slides[_at(deck, "route") - 2].items["point"]]
    assert [d.top for d in dots] == sorted(d.top for d in dots) and len(_lefts(sl, "route-number")) == 1
    # Each number sits level with the first line of its point.
    for d, t in zip(dots, texts):
        assert d.top <= t.top < _bottom(d), (d.top, t.top)
    points = [[f"Move {i} of the attack, in a few plain words."] for i in range(1, 8)]
    deck, k = _variant("route", "point", points)
    sl = _slides(_render(tmp, deck, "r7.pptx"))[k]
    assert len(_lefts(sl, "route-number")) == 2, _lefts(sl, "route-number")
    order = sorted(_named(sl, "route-number"), key=lambda d: (d.left, d.top))
    assert [d.text_frame.text for d in order] == [str(i) for i in range(1, 8)]


def _case_words_rows_and_columns(tmp: Path) -> None:
    """Up to four words are rows of term and meaning side by side; five to
    eight take two columns, each term over its meaning."""
    deck = bb._deck()
    sl = _slides(_render(tmp, deck))[_at(deck, "words")]
    terms, meanings = _named(sl, "word-term"), _named(sl, "word-meaning")
    assert [t.text_frame.text for t in terms] == ["Infostealer", "MFA fatigue", "Admin account"]
    assert all(t.text_frame.paragraphs[0].runs[0].font.bold for t in terms)
    assert all(t.top == m.top and t.left + t.width <= m.left for t, m in zip(terms, meanings))
    rows = [[f"Word {c}", f"what word {c} means, in a short plain line."] for c in "ABCDEF"]
    deck, k = _variant("words", "word", rows)
    sl = _slides(_render(tmp, deck, "w6.pptx"))[k]
    terms, meanings = _named(sl, "word-term"), _named(sl, "word-meaning")
    assert len(_lefts(sl, "word-term")) == 2, _lefts(sl, "word-term")
    assert all(t.left == m.left and _bottom(t) <= m.top for t, m in zip(terms, meanings))
    order = sorted(terms, key=lambda t: (t.left, t.top))
    assert [t.text_frame.text for t in order] == [f"Word {c}" for c in "ABCDEF"]


def _case_defense_cards(tmp: Path) -> None:
    """One card per defense: the step label as the page writes it on a chip,
    the what in bold, the how under it."""
    deck = bb._deck()
    k = _at(deck, "defenses")
    sl = _slides(_render(tmp, deck))[k]
    rows = deck.slides[k - 2].items["defense"]
    assert [c.text_frame.text for c in _named(sl, "chip")] == [lbl for lbl, _w, _h in rows]
    texts = _named(sl, "defense")
    assert len(_named(sl, "defense-card")) == len(rows) == len(texts)
    for box, (_lbl, what, how) in zip(texts, rows):
        w, h = box.text_frame.paragraphs
        assert (w.text, h.text) == (what, how) and w.runs[0].font.bold and not h.runs[0].font.bold
    # Cards stack down the slide; every chip sits in its own card.
    cards = _named(sl, "defense-card")
    assert all(_bottom(a) <= b.top for a, b in zip(cards, cards[1:]))
    assert all(c.top <= ch.top and _bottom(ch) <= _bottom(c) for c, ch in zip(cards, _named(sl, "chip")))


def _case_step_colors(tmp: Path) -> None:
    """Each step takes the accent for its number: white text clears the
    contrast floor on every one, neighbouring steps differ, and the list
    repeats past its end."""
    assert all(r.contrast("ffffff", c) >= r.LOOK["min_contrast"] for c in STEP_COLORS), STEP_COLORS
    picks = [step_color(f"{i:02d}") for i in range(1, 9)]
    assert all(a != b for a, b in zip(picks, picks[1:])), picks
    assert picks[len(STEP_COLORS)] == picks[0]
    deck = bb._deck()
    slides = _slides(_render(tmp, deck))
    bands = [str(_one(slides[_at(deck, "step", i)], "step-band").fill.fore_color.rgb).lower() for i in range(4)]
    assert bands == picks[:4], (bands, picks[:4])


STAT_RE = re.compile(r'<div class="inc-stat"><strong>(.*?)</strong>', re.S)


def _case_stats_fit_every_page(tmp: Path) -> None:
    """Every beginner page's header stat values fit a stat slide, as many
    tiles as the page has stats; four take two rows of two. A value with a
    word too wide for its tile, or too long for two lines, is refused."""
    import html as htmllib

    deck = bb._deck()
    k = _at(deck, "stats")
    tiles = _named(_slides(_render(tmp, deck))[k], "stat-tile")
    assert [t.text_frame.paragraphs[0].text for t in tiles] == ["3 days", "40 servers"]
    assert len({t.top for t in tiles}) == 1
    pages = sorted((bbd.ROOT / bb.BEGINNER.page_dir).glob("*.html"))
    assert pages, "no beginner pages to read"
    deck.slides = []
    for p in pages:
        values = [htmllib.unescape(bbd._strip_tags(v)) for v in STAT_RE.findall(p.read_text(encoding="utf-8"))]
        assert 2 <= len(values) <= 4, (p.name, values)
        s = bbd.BSlide(heading="At a glance", layout="stats", notes=["N."], where=f"{p.stem}.deck:6",
                       items={"stat": [[v, "as the page reports it", "with its hedge kept"] for v in values]})
        deck.slides.append(s)
    out = render_deck(deck, tmp / "all.pptx", page_html=bb.BPAGE, art=_art(tmp))
    slides = _slides(out)
    for i, s in enumerate(deck.slides):
        got = _named(slides[i + 2], "stat-tile")
        assert len(got) == len(s.items["stat"]), s.where
        if len(got) == 4:
            assert len({t.left for t in got}) == 2 and len({t.top for t in got}) == 2, s.where
    # Control: a value with a word too wide for its tile, and one too long
    # for two lines, are refused, naming the slide.
    s = deck.slides[0]
    s.items = {"stat": [["Supercalifragilisticexpialidociousness", "a", "b"], ["3 days", "a", "b"],
                        ["Who did it:", "a", "b"], ["Not disclosed", "a", "b"]]}
    _layout_error(lambda: render_deck(deck, tmp / "wide.pptx", page_html=bb.BPAGE, art=_art(tmp)), s.where)
    s.items = {"stat": [[" ".join(["Several hundred"] * 6), "a", "b"], ["3 days", "a", "b"]]}
    _layout_error(lambda: render_deck(deck, tmp / "long.pptx", page_html=bb.BPAGE, art=_art(tmp)), s.where)


def _sizes_in(slide, name: str) -> set[float]:
    return {run.font.size.pt for sh in _named(slide, name) for p in sh.text_frame.paragraphs for run in p.runs}


def _load_step(s) -> None:
    """Fill step slide s as full as the fullest real outlines' steps."""
    s.heading = "The attacker flooded the worker's phone with prompts until one got through"
    s.paragraphs = [_words(35)]
    s.items["picture"] = [[_words(30)]]
    s.items["why"] = [[_words(22)]]
    s.items["word"] = [[t, _words(17)] for t in ("MFA fatigue", "Social engineering", "Push prompt")]


def _case_levels_per_deck(tmp: Path) -> None:
    """A deck draws every slide of a beginner layout at one level: the
    roomiest at which all of them fit. One full step slide takes every step
    slide to the level it needs, side by side panels and all, and leaves
    the other layouts where they were."""
    deck = bb._deck()
    got: dict[str, int] = {}
    slides = _slides(render_deck(deck, tmp / "plain.pptx", page_html=bb.BPAGE, art=_art(tmp), levels=got))
    # Control: the sample fits at the roomiest sizes.
    assert got == {}, got
    steps = [_at(deck, "step", i) for i in range(4)]
    assert all(_sizes_in(slides[k], "step-text") == {LOOK["step_pt"]} for k in steps)
    _load_step([x for x in deck.slides if x.layout == "step"][1])
    out = render_deck(deck, tmp / "tight.pptx", page_html=bb.BPAGE, art=_art(tmp), levels=got)
    level = got.get("step", 0)
    assert set(got) == {"step"} and level >= 3, got
    sz = sizes(level)
    slides = _slides(out)
    assert all(_sizes_in(slides[k], "step-text") == {sz["step_pt"]} for k in steps)
    # Steps 1 and 2 carry a why line: both set it beside the analogy, under the words.
    for k in steps[:2]:
        pic, why, terms = _one(slides[k], "picture-box"), _one(slides[k], "why"), _named(slides[k], "word-term")
        assert pic.top == why.top and pic.left + pic.width < why.left, (pic.left, pic.width, why.left)
        assert pic.height == why.height and all(_bottom(t) <= pic.top for t in terms)
    ideas = slides[_at(deck, "ideas")]
    assert all(len(sh.text_frame.paragraphs) == 2 for sh in _named(ideas, "idea")), "the ideas left their level"
    assert verify_pptx(out, deck, page_html=bb.BPAGE) == [], verify_pptx(out, deck, page_html=bb.BPAGE)
    # The level is the roomiest that fits: one level roomier overflows.
    cls = page_class(deck, bb.BPAGE, _art(tmp))
    _layout_error(lambda: r.render_deck(deck, tmp / "roomier.pptx", page_cls=cls,
                                        renderers=renderers({"step": level - 1}), cover=_render_cover),
                  "content would end at")


CHAOSDB_STATS = [
    ["Several thousand", "Azure customers exposed", "many of them Fortune 500 companies"],
    ["About 48 hours", "from the report", "to Microsoft switching the feature off"],
    ["Open for months", "before the researchers found it, Wiz says",
     "and a stolen key could keep working after the fix"],
    ["What broke", "the wall between customers", "which customers cannot check for themselves"],
]


def _case_stats_row_of_four(tmp: Path) -> None:
    """Four stats take two rows of two; when those cannot fit above the
    slide's prose at any level, one row of four. Tiles too tall for either
    are refused, saying so."""
    deck = bb._deck()
    k = _at(deck, "stats")
    s = deck.slides[k - 2]
    s.items = {"stat": [list(x) for x in CHAOSDB_STATS]}
    # Control: with no prose, two rows of two.
    s.paragraphs = []
    tiles = _named(_slides(_render(tmp, deck, "two.pptx"))[k], "stat-tile")
    assert len({t.top for t in tiles}) == 2 and len({t.left for t in tiles}) == 2
    s.paragraphs = [_words(14), _words(12), _words(12)]
    got: dict[str, int] = {}
    out = render_deck(deck, tmp / "row.pptx", page_html=bb.BPAGE, art=_art(tmp), levels=got)
    tiles = _named(_slides(out)[k], "stat-tile")
    assert len({t.top for t in tiles}) == 1 and len(tiles) == 4, [(t.left, t.top) for t in tiles]
    assert got.get("stats") == max(i for i, lv in enumerate(LEVELS) if lv.get("stats_row_of_four")), got
    assert verify_pptx(out, deck, page_html=bb.BPAGE) == [], verify_pptx(out, deck, page_html=bb.BPAGE)
    s.items = {"stat": [[v, _words(14), _words(14)] for v, _l, _d in CHAOSDB_STATS]}
    s.paragraphs = [_words(30), _words(30)]
    e = _layout_error(lambda: _render(tmp, deck, "tall.pptx"), "the stat tiles need")
    assert s.where in str(e) and "shorten the longest labels and details, or the prose" in str(e), e


# Five ideas as full as a real outline's.
LONG_IDEAS = [
    ["Tenant", "A company's own space in a cloud service, with its own accounts, settings and data. One "
     "company can have several."],
    ["Test environment", "Systems for building or testing software, not for running the real business, "
     "which is called production. They often get weaker security."],
    ["MFA (multi-factor authentication)", "A second check at sign-in on top of the password, such as a "
     "code on your phone or a physical security key."],
    ["OAuth app", "A program registered with a company's sign-in service and given permissions, like "
     "reading email. It keeps them until someone removes them."],
    ["Credentials", "The secret values that prove who you are to a system: a password for a person, or "
     "a key for a program."],
]


def _case_ideas_inline_when_tight(tmp: Path) -> None:
    """Five ideas as full as a real outline's set each name in bold at the
    start of its line; the sample's short ideas keep the name over it."""
    deck = bb._deck()
    k = _at(deck, "ideas")
    plain = _named(_slides(_render(tmp, deck))[k], "idea")[0].text_frame.paragraphs
    assert [run.font.bold for run in plain[0].runs] == [True] and len(plain) == 2
    s = deck.slides[k - 2]
    s.items = {"idea": [list(x) for x in LONG_IDEAS]}
    got: dict[str, int] = {}
    out = render_deck(deck, tmp / "ideas.pptx", page_html=bb.BPAGE, art=_art(tmp), levels=got)
    assert sizes(got.get("ideas", 0))["idea_name_inline"], got
    boxes = _named(_slides(out)[k], "idea")
    assert len(boxes) == 5
    for box, (name, line) in zip(boxes, s.items["idea"]):
        (para,) = box.text_frame.paragraphs
        assert [(run.text, bool(run.font.bold)) for run in para.runs] == [(f"{name}: ", True), (line, False)]
    assert verify_pptx(out, deck, page_html=bb.BPAGE) == [], verify_pptx(out, deck, page_html=bb.BPAGE)


def _case_map_render_from_subfolder(tmp: Path) -> None:
    """Playwright end to end: a beginner page sits two folders down and
    names root-relative stylesheets, so its map renders only when the tree
    is served from the repository root."""
    site = tmp / "site"
    (site / "breaches" / "beginner").mkdir(parents=True)
    (site / "style.css").write_text("body { margin: 0; }\n", encoding="utf-8")
    page = site / "breaches" / "beginner" / "test-chain.html"
    head = '<link rel="stylesheet" href="/style.css?v=1" integrity="sha384-planted">'
    page.write_text(bb.BPAGE.replace("<head>", f"<head>{head}", 1), encoding="utf-8")
    out = tmp / "figures"
    paths = tdr.render_figure_pngs(page, [bb.MAP_FIGURE], out, root=site)
    w, h = tdr.check_png(paths[bb.MAP_FIGURE])
    assert w > 0 and h > 0 and paths[bb.MAP_FIGURE].parent == out / "test-chain", paths
    # Control: served from the page's own folder, the stylesheet is missing.
    _layout_error(lambda: tdr.render_figure_pngs(page, [bb.MAP_FIGURE], tmp / "other"), "stylesheet")


def _case_build_path_end_to_end(tmp: Path) -> None:
    """build_beginner_decks.py --build runs bbd.build_decks with the
    BEGINNER kind, which calls this module's render_deck(deck, out) and
    verify_pptx(out, deck, pictures=True): the map renders from the page
    with Playwright, and the deck is written and verified. A page whose map
    cannot render is refused and leaves no file."""
    root = bb._beginner_tree(tmp / "repo")
    (root / "style.css").write_text("body { margin: 0; }\n", encoding="utf-8")
    page = root / bb.BPATH
    head = '<link rel="stylesheet" href="/style.css?v=1" integrity="sha384-planted">'
    page.write_text(bb.BPAGE.replace("<head>", f"<head>{head}", 1), encoding="utf-8")
    built = bbd.outline_dir(bb.BEGINNER) / "build" / "test-chain.pptx"
    with bbd._rooted(root):
        rc, out = bbd._capture(lambda: bbd.build_decks(["test-chain"], bb.BEGINNER))
        built = bbd.outline_dir(bb.BEGINNER) / "build" / "test-chain.pptx"
        assert rc == 0 and "built" in out and built.is_file(), out
        assert verify_pptx(built, bb._deck()) == []
        # Control: without the stylesheet the map cannot render.
        page.write_text(bb.BPAGE, encoding="utf-8")
        for p in (root / "tools" / "decks" / "topics" / "build" / "figures").rglob("*.png"):
            p.unlink()
        rc, out = bbd._capture(lambda: bbd.build_decks(["test-chain"], bb.BEGINNER))
        assert rc == 1 and "stylesheet" in out and not built.exists(), out


RENDER_CASES: list = [
    ("step_slide_shapes", _case_step_slide_shapes),
    ("step_overflow_reported", _case_step_overflow_reported),
    ("footer_says_beginner", _case_footer_says_beginner),
    ("cover_label_contrast", _case_cover_label_contrast),
    ("map_picture_alt", _case_map_picture_alt),
    ("map_beside_prose", _case_map_beside_prose),
    ("generated_words", _case_generated_words),
    ("verify_clean_and_planted", _case_verify_clean_and_planted),
    ("ideas_columns", _case_ideas_columns),
    ("route_numbers_in_circles", _case_route_numbers_in_circles),
    ("words_rows_and_columns", _case_words_rows_and_columns),
    ("defense_cards", _case_defense_cards),
    ("step_colors", _case_step_colors),
    ("stats_fit_every_page", _case_stats_fit_every_page),
    ("levels_per_deck", _case_levels_per_deck),
    ("stats_row_of_four", _case_stats_row_of_four),
    ("ideas_inline_when_tight", _case_ideas_inline_when_tight),
    ("map_render_from_subfolder", _case_map_render_from_subfolder),
    ("build_path_end_to_end", _case_build_path_end_to_end),
]


if __name__ == "__main__":
    sys.exit(bbd._run_cases(RENDER_CASES, "self-test-render"))
