#!/usr/bin/env python3
"""
Copy the attack map from each beginner kill chain onto its technical page.

Every page in breaches/beginner/ draws the whole attack on one map: a section
holding a heading, a lede that says how to read the drawing, the inline SVG and
its numbered legend. The technical page breaches/<slug>.html carries the same
section between the `attack-map` marker comments, after the incident header
and before the "Find on this page" field. The beginner page is the source:
edit the map there and re-run this tool. An edit made between the markers on a
technical page is overwritten.

A kill chain is one breach told step by step. Its technical page is
breaches/<slug>.html, and its beginner page, breaches/beginner/<slug>.html,
retells the same chain for newcomers. A chain with no beginner page has no
map.

    python3 tools/sync_attack_maps.py              # write
    python3 tools/sync_attack_maps.py --check      # exit 1 if any page differs
    python3 tools/sync_attack_maps.py --self-test  # planted controls

Run it after editing a beginner page's map and after adding a beginner page.
`--self-test` and `--check` run in validate-html.yml.

What changes on the way across:

- Relative links are rebased from breaches/beginner/ to breaches/, so
  "../../glossary.html#term-x" becomes "../glossary.html#term-x".
- Step numbers. A legend line or lede may name a step ("(Step 3)"). The
  beginner steps are the technical steps one to one unless the technical
  chain is long enough that the beginner page groups it, which it marks with
  data-tech-steps (a step that names only its own number is not grouped). When the steps do not line up and the map names a step
  number, the lede gains a sentence saying whose step numbers they are.

The map draws its colours from the --pl-* tokens in breach-timeline.css,
which are scoped to the figure itself so they apply on both pages.

Three other tools leave the copy alone, and --self-test proves each one with
its real code: tools/crosslink_pages.py adds no glossary link inside it (the
beginner page is not cross-linked, so a link here would be a difference);
tools/build_breach_decks.py leaves it out of the page text it hashes, so
adding a map never makes a published deck look stale; and
tools/sync_page_finder.py keeps the field directly above the chain, which
leaves the map above the field.

A technical page whose beginner page has gone loses its map. A beginner page
with no map section, or a map whose ids are already used elsewhere on the
technical page, is refused.

Standard library only.
"""

from __future__ import annotations

import argparse
import html as htmllib
import posixpath
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))

from site_pages import site_pages  # noqa: E402

START = "<!-- attack-map -->"
END = "<!-- /attack-map -->"

# The region, from the start of the START line to the end of the END line.
REGION_RE = re.compile(r"^[ \t]*" + re.escape(START) + r".*?" + re.escape(END) + r"[ \t]*\n", re.S | re.M)

# The map's section on a beginner page.
SECTION_RE = re.compile(r'<section\b[^>]*\baria-labelledby="plain-map"[^>]*>.*?</section>', re.S)
LEDE_RE = re.compile(r'(<p class="plain-lede">.*?)(</p>)', re.S)
STEP_RE = re.compile(r'<div class="kc-step\b')
STEP_NUMBER_RE = re.compile(r"\bsteps? \d", re.I)
ID_RE = re.compile(r'\bid="([^"]+)"')
URL_ATTR_RE = re.compile(r'\b(href|src)="([^"]*)"')
# A URL this tool leaves as it is: absolute, scheme-qualified, root-relative,
# a fragment or a query.
FIXED_URL_RE = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|/|#|\?)", re.I)
FINDER_LINE_RE = re.compile(r"^([ \t]*)<!-- page-finder -->", re.M)
CHAIN_LINE_RE = re.compile(r'^([ \t]*)<div class="kill-chain"', re.M)

BEGINNER_DIR = "breaches/beginner"
TECHNICAL_DIR = "breaches"


def rebase(url: str) -> str:
    """A URL written on a beginner page, as the technical page must write it."""
    path, tail = re.match(r"([^?#]*)(.*)", url, re.S).groups()
    if FIXED_URL_RE.match(url) or not path:
        return url
    target = posixpath.normpath(posixpath.join(BEGINNER_DIR, path))
    return posixpath.relpath(target, TECHNICAL_DIR) + tail


def visible_text(fragment: str) -> str:
    return " ".join(htmllib.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def map_section(beginner: str, slug: str, technical: str) -> str:
    """The section as the technical page carries it, without markers."""
    found = SECTION_RE.findall(beginner)
    if len(found) != 1:
        raise ValueError(f"{BEGINNER_DIR}/{slug}.html: needs exactly one map section "
                         f'(<section aria-labelledby="plain-map">), found {len(found)}')
    section = URL_ATTR_RE.sub(lambda m: f'{m.group(1)}="{rebase(m.group(2))}"', found[0])

    n_beg = len(STEP_RE.findall(beginner))
    n_tech = len(STEP_RE.findall(technical))
    covers = re.findall(r'<div class="kc-step\b[^>]*>', beginner)
    lined_up = n_beg == n_tech and all(
        named is None or named.group(1).strip().lstrip("0") == str(number)
        for number, named in enumerate((re.search(r'data-tech-steps="([^"]*)"', tag) for tag in covers), 1))
    if not lined_up and STEP_NUMBER_RE.search(visible_text(section)):
        note = (f' Step numbers here are those of the <a href="beginner/{slug}.html">beginner version</a>,'
                f" which retells the {n_tech} steps below as {n_beg}.")
        # The lede that says how to read the map: the last one above the
        # figure.
        head, sep, figure = section.partition("<figure")
        ledes = list(LEDE_RE.finditer(head))
        if not ledes:
            raise ValueError(f"{BEGINNER_DIR}/{slug}.html: the map names a step number but has no "
                             '<p class="plain-lede"> above its figure to say whose steps they are')
        at = ledes[-1].start(2)
        section = head[:at] + note + head[at:] + sep + figure
    return section


def render(technical: str, beginner: str | None, slug: str) -> str:
    """The technical page with its map current: copied from the beginner page
    when there is one, and taken out when there is not."""
    out = REGION_RE.sub("", technical)
    if beginner is None:
        return out

    section = map_section(beginner, slug, out)
    taken = set(ID_RE.findall(out))
    clash = sorted(i for i in set(ID_RE.findall(section)) if i in taken)
    if clash:
        raise ValueError(f"{TECHNICAL_DIR}/{slug}.html: the map's ids {clash} are already used on the page")

    anchor = FINDER_LINE_RE.search(out) or CHAIN_LINE_RE.search(out)
    if anchor is None:
        raise ValueError(f"{TECHNICAL_DIR}/{slug}.html: no page-finder marker or "
                         '<div class="kill-chain"> to put the map above')
    indent = anchor.group(1)
    block = (f"{indent}{START}\n"
             f"{indent}<!-- Copied from beginner/{slug}.html by tools/sync_attack_maps.py."
             f" Edit the map there and re-run it. -->\n"
             f"{indent}{section}\n"
             f"{indent}{END}\n")
    return out[:anchor.start()] + block + out[anchor.start():]


def pairs(root: Path, pages: list[Path]) -> list[tuple[Path, Path | None]]:
    """Each technical kill chain page that has, or had, a map, with its
    beginner page (None when it has none)."""
    rels = {p.relative_to(root).as_posix(): p for p in pages}
    out = []
    for rel, path in sorted(rels.items()):
        if posixpath.dirname(rel) != TECHNICAL_DIR:
            continue
        beg = rels.get(f"{BEGINNER_DIR}/{posixpath.basename(rel)}")
        if beg is not None or START in path.read_text(encoding="utf-8"):
            out.append((path, beg))
    return out


def sync(root: Path, pages: list[Path], check: bool) -> int:
    rels = {p.relative_to(root).as_posix() for p in pages}
    orphans = sorted(r for r in rels if posixpath.dirname(r) == BEGINNER_DIR
                     and f"{TECHNICAL_DIR}/{posixpath.basename(r)}" not in rels)
    if orphans:
        print("beginner pages with no technical page:", ", ".join(orphans))
        return 1
    stale, mapped = [], 0
    for tech, beg in pairs(root, pages):
        page = tech.read_text(encoding="utf-8")
        try:
            new = render(page, beg.read_text(encoding="utf-8") if beg else None, tech.stem)
        except ValueError as exc:
            print(exc)
            return 1
        mapped += beg is not None
        if new != page:
            stale.append(tech.relative_to(root).as_posix())
            if not check:
                tech.write_text(new, encoding="utf-8")
    if check:
        if stale:
            print("attack map out of step on:", ", ".join(stale))
            print("run: python3 tools/sync_attack_maps.py")
            return 1
        print(f"attack maps current on {mapped} technical pages")
        return 0
    print(f"attack maps: {len(stale)} page(s) updated, {mapped} technical pages carry a map")
    return 0


# ---------------------------------------------------------------- self-test

TECH = """<html><body><main class="kc-main kc-page">
  <div class="inc-header"><h2>T</h2>
  </div>
  <!-- page-finder -->
  <div class="page-finder" role="search"></div>
  <!-- /page-finder -->
  <div class="kill-chain">
    <div class="kc-step"><p>One</p></div>
    <div class="kc-step"><p>Two</p></div>
  </div>
</main></body></html>
"""

BEG = """<html><body><main class="kc-main kc-page kc-plain">
  <section class="plain-section" aria-labelledby="plain-map">
    <h2 class="plain-h" id="plain-map">The whole attack on one map</h2>
    <p class="plain-lede">Follow the numbers. See the <a class="glossary-link" href="../../glossary.html#term-iam">IAM</a> entry and <a href="../zz.html">the technical page</a>.</p>
    <figure class="plain-figure plain-figure--map">
      <svg viewBox="0 0 10 10" role="img" aria-labelledby="pl-map-title"><title id="pl-map-title">Map</title></svg>
      <figcaption><ol class="plain-legend"><li>The attacker gets in (Step 1).</li></ol></figcaption>
    </figure>
  </section>
  <div class="kill-chain">
    <div class="kc-step"><p>One</p></div>
    <div class="kc-step"><p>Two</p></div>
  </div>
</main></body></html>
"""


def self_test() -> int:
    failures: list[str] = []

    def expect(cond: bool, what: str) -> None:
        print(("ok   " if cond else "FAIL ") + what)
        if not cond:
            failures.append(what)

    def refused(tech: str, beg: str | None) -> bool:
        try:
            render(tech, beg, "zz")
        except ValueError:
            return True
        return False

    out = render(TECH, BEG, "zz")
    expect(START in out and out.index(START) < out.index("<!-- page-finder -->")
           and out.index('<div class="inc-header"') < out.index(START),
           "the map goes between the incident header and the page finder")
    expect(render(out, BEG, "zz") == out, "a second run changes nothing")
    expect('href="../glossary.html#term-iam"' in out and 'href="zz.html"' in out and "../../" not in out,
           "relative links are rebased from breaches/beginner/ to breaches/")
    expect("Step numbers here" not in out, "no step note when the steps line up one to one")

    grouped = BEG.replace('<div class="kc-step"><p>Two</p></div>\n', "", 1)
    assert grouped != BEG, "plant did nothing"
    g = render(TECH, grouped, "zz")
    expect('<a href="beginner/zz.html">beginner version</a>, which retells the 2 steps below as 1.' in g,
           "a step note when the counts differ and the map names a step")
    expect(render(TECH, grouped.replace("(Step 1)", ""), "zz").count("Step numbers here") == 0,
           "no step note when the map names no step")
    marked = BEG.replace('<div class="kc-step"><p>One</p></div>',
                         '<div class="kc-step" data-tech-steps="1 2"><p>One</p></div>', 1)
    assert marked != BEG, "plant did nothing"
    expect("Step numbers here" in render(TECH, marked, "zz"),
           "a step note when the beginner page groups steps with data-tech-steps")
    named = BEG.replace('<div class="kc-step"><p>One</p></div>',
                        '<div class="kc-step" data-tech-steps="01"><p>One</p></div>', 1)
    assert named != BEG, "plant did nothing"
    expect("Step numbers here" not in render(TECH, named, "zz"),
           "no step note when data-tech-steps names each step's own number")

    edited = out.replace("The attacker gets in", "Someone gets in", 1)
    assert edited != out, "plant did nothing"
    expect(render(edited, BEG, "zz") == out, "a hand edit inside the markers is overwritten")
    expect(render(out, None, "zz") == TECH, "the map is taken out when the beginner page is gone")
    expect(refused(TECH, BEG.replace('aria-labelledby="plain-map"', "", 1)), "a beginner page with no map is refused")
    expect(refused(TECH.replace("<h2>T</h2>", '<h2 id="plain-map">T</h2>'), BEG), "a map id already on the page is refused")
    no_anchor = TECH.replace("<!-- page-finder -->", "").replace('<div class="kill-chain">', "<div>")
    expect(refused(no_anchor, BEG), "a page with nowhere to put the map is refused")

    # The real tools, on a real pair.
    real = sorted((REPO / BEGINNER_DIR).glob("*.html"))
    if not real:
        expect(False, "no beginner page to test the other tools against")
        return 1
    beg_path = real[0]
    tech_path = REPO / TECHNICAL_DIR / beg_path.name
    rel = tech_path.relative_to(REPO).as_posix()
    bare = REGION_RE.sub("", tech_path.read_text(encoding="utf-8"))
    mapped = render(bare, beg_path.read_text(encoding="utf-8"), tech_path.stem)
    region = REGION_RE.search(mapped).group(0)

    try:
        import build_breach_decks as bd
        expect(bd.page_sha256(mapped) == bd.page_sha256(bare),
               f"build_breach_decks leaves the map out of {rel}'s page hash")
        unmarked = mapped.replace(START, "").replace(END, "")
        expect(bd.page_sha256(unmarked) != bd.page_sha256(bare),
               "control: the same section without its markers changes the hash")
    except Exception as exc:  # noqa: BLE001 - report, never pass silently
        expect(False, f"deck hash check could not run: {exc!r}")

    try:
        import sync_page_finder as pf
        expect(pf.render(mapped, rel) == mapped, f"sync_page_finder leaves {rel} as it is, map above the field")
    except Exception as exc:  # noqa: BLE001
        expect(False, f"page finder check could not run: {exc!r}")

    try:
        import crosslink_pages as cl
        keys_to_slug, keys = cl.load_glossary_terms()
        patterns = cl.build_term_regexes(keys)
        words = htmllib.escape(" ".join(keys), quote=False)
        link = '<a class="glossary-link" href="../glossary.html#term-iam">IAM</a>'
        planted = region.replace("</figcaption>", f"<p>{words} {link}</p></figcaption>", 1)
        assert planted != region, "plant did nothing"
        page = mapped.replace(region, planted, 1)
        final, _, _ = cl.crosslink_text(page, rel, patterns, keys_to_slug)
        expect(REGION_RE.search(final).group(0) == planted,
               "crosslink_pages neither adds nor strips a link inside the map")
        control = page.replace(START, "").replace(END, "")
        final, _, _ = cl.crosslink_text(control, rel, patterns, keys_to_slug)
        expect(planted.replace(START, "").replace(END, "") not in final,
               "control: without its markers the same section is relinked")
    except Exception as exc:  # noqa: BLE001
        expect(False, f"cross-linker check could not run: {exc!r}")

    print(f"\nself-test: {len(failures)} failure(s)")
    return 1 if failures else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[1].strip())
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="exit 1 if any page differs")
    mode.add_argument("--self-test", action="store_true", help="run the planted controls")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    return sync(REPO, site_pages(), check=args.check)


if __name__ == "__main__":
    sys.exit(main())
