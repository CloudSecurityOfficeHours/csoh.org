#!/usr/bin/env python3
"""Build the PDF of each published deck with its speaker notes.

Google's public PDF export has the slides only, and its notes layout has no
address to link. So this tool downloads a deck's public PDF and .pptx, prints
one portrait page per slide with the notes on it, and places the slide above
them, as vector text with its links. It reads the published deck and never the
outline, so slide and notes are always from the same version.

It covers the breach, beginner and topic decks: every deck in the
published.json mappings that deck_notes.KINDS names. How-to decks are left
out, because their notes hold only a link to the guide. Each PDF goes to
slides/<kind>/, which is published with the site. Its hash, and the id and
hashes of the deck it was made from, go to tools/decks/notes.json. Commit
both with the mapping. The deck tools read notes.json when they write a
deck's links, and offer the PDF only for a presentation id it lists.

    python3 tools/build_deck_notes.py --build            # every missing or out-of-date PDF
    python3 tools/build_deck_notes.py --build topics/ai-learning   # one deck, named KIND/SLUG
    python3 tools/build_deck_notes.py --check            # the CI gate, standard library only
    python3 tools/build_deck_notes.py --self-test        # planted cases for the gate and the links

Run --build after a deck tool's --record, then that tool's --stamp, which
writes the links, and for a breach or beginner deck
tools/sync_breach_deck_index.py, whose deck list links the PDF too. Building
needs the network, pypdf, python-pptx and Playwright's Chromium, so it is
done by hand. validate-html.yml runs --self-test and --check, which compare
hashes and download nothing: a deck recorded without rebuilding its PDF
fails there.
"""
from __future__ import annotations

import argparse
import base64
import concurrent.futures
import html
import io
import json
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import deck_notes as dn

WORKERS = 4
# US Letter in points, and the slide's box on it.
PAGE_W, PAGE_H = 612, 792
MARGIN = 36
SLIDE_W = PAGE_W - 2 * MARGIN
# Notes are set at the first of these sizes, in points, at which they fit.
NOTE_SIZES = (11.5, 11, 10.5, 10, 9.5, 9)
URL_RE = re.compile(r"https?://[^\s<>\"']*[^\s<>\"'.,;:!?)\]]")


class BuildError(Exception):
    """This deck's PDF could not be built; the message says why."""


# The deck's public export as fmt ("pdf" or "pptx"), downloaded from Google
# without signing in. The answer is checked by its first bytes: a deck that
# is not shared with anyone who has the link answers with a web page, not a
# file. A failed download is tried again after a growing wait.
def fetch(pres_id: str, fmt: str) -> bytes:
    url = f"https://docs.google.com/presentation/d/{pres_id}/export/{fmt}"
    magic = {"pdf": b"%PDF", "pptx": b"PK"}[fmt]
    why = ""
    for attempt in range(5):
        if attempt:
            time.sleep(4 * 2 ** attempt)
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                data = r.read()
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            why = str(e)
            continue
        if data.startswith(magic):
            return data
        why = "the answer was not a file; is the deck shared with anyone who has the link?"
    raise BuildError(f"cannot download {url}: {why}")


def read_notes(pptx: bytes) -> list[str]:
    """Each slide's notes, in order."""
    from pptx import Presentation

    prs = Presentation(io.BytesIO(pptx))
    notes = []
    for slide in prs.slides:
        frame = slide.notes_slide.notes_text_frame if slide.has_notes_slide else None
        notes.append((frame.text if frame is not None else "").replace("\v", "\n").strip())
    return notes


def note_html(text: str) -> str:
    def para(p: str) -> str:
        out, pos = [], 0
        for m in URL_RE.finditer(p):
            out += [html.escape(p[pos:m.start()]), f'<a href="{html.escape(m[0])}">{html.escape(m[0])}</a>']
            pos = m.end()
        return "<p>" + "".join(out) + html.escape(p[pos:]) + "</p>"

    paras = [p.strip() for p in text.split("\n") if p.strip()]
    return "".join(map(para, paras)) or '<p class="none">This slide has no speaker notes.</p>'


# The page Chromium prints: one US Letter section per slide, holding an
# empty box as tall as the slide (assemble lays the slide's own PDF page over
# it), the notes under it and a footer. The site's fonts are inlined as data
# URLs, so the page loads nothing.
def notes_page_html(title: str, notes: list[str], slide_h: float) -> str:
    def font(family: str, weight: int, name: str) -> str:
        data = base64.b64encode((dn.ROOT / "fonts" / name).read_bytes()).decode()
        return (f"@font-face{{font-family:'{family}';font-weight:{weight};"
                f"src:url(data:font/woff2;base64,{data}) format('woff2')}}")

    css = (
        font("Source Sans 3", 400, "source-sans-3-400.woff2")
        + font("Source Sans 3", 600, "source-sans-3-600.woff2")
        + f"@page{{size:{PAGE_W}pt {PAGE_H}pt;margin:0}}"
        "*{box-sizing:border-box;margin:0;padding:0}"
        "body{font-family:'Source Sans 3',sans-serif;color:#1f2937;font-variant-ligatures:none}"
        f"section{{width:{PAGE_W}pt;height:{PAGE_H}pt;padding:{MARGIN}pt;display:flex;flex-direction:column;"
        "break-after:page;overflow:hidden}section:last-child{break-after:auto}"
        f".slide{{height:{slide_h}pt;flex:none;outline:.75pt solid #cbd5e1}}"
        "h2{font-size:9pt;font-weight:600;color:#0369a1;margin:14pt 0 6pt;flex:none}"
        ".notes{flex:1;min-height:0;overflow:hidden;line-height:1.42}"
        ".notes p{margin-bottom:.55em;overflow-wrap:anywhere}.none{color:#5b6573}"
        "a{color:#0369a1}"
        "footer{flex:none;display:flex;justify-content:space-between;gap:12pt;font-size:8pt;color:#5b6573;"
        "border-top:.5pt solid #cbd5e1;padding-top:5pt;margin-top:8pt}"
    )
    pages = "".join(
        f'<section><div class="slide"></div><h2>Speaker notes</h2><div class="notes">{note_html(n)}</div>'
        f"<footer><span>{html.escape(title)}</span><span>Cloud Security Office Hours, csoh.org. CC BY-NC 4.0</span>"
        f"<span>{i} / {len(notes)}</span></footer></section>"
        for i, n in enumerate(notes, 1)
    )
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
            f"<style>{css}</style></head><body>{pages}</body></html>")


# Runs in the page: sets each notes block to the first of the sizes at which
# it fits its box, and returns the size used per block, 0 where none fits.
FIT_JS = """sizes => [...document.querySelectorAll('.notes')].map(el => {
  for (const s of sizes) {
    el.style.fontSize = s + 'pt';
    if (el.scrollHeight <= el.clientHeight + 1) return s;
  }
  return 0;
})"""


# The notes pages as a PDF, printed by headless Chromium. Raises BuildError
# naming each slide whose notes do not fit at the smallest of NOTE_SIZES.
def print_notes(title: str, notes: list[str], slide_h: float) -> bytes:
    from playwright.sync_api import sync_playwright

    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        src = Path(tmp) / "notes.html"
        src.write_text(notes_page_html(title, notes, slide_h), encoding="utf-8")
        browser = p.chromium.launch()
        try:
            page = browser.new_page()
            page.goto(src.as_uri())
            page.emulate_media(media="print")
            page.evaluate("document.fonts.ready")
            fits = page.evaluate(FIT_JS, list(NOTE_SIZES))
            full = [str(i) for i, s in enumerate(fits, 1) if not s]
            if full:
                raise BuildError(f"notes do not fit under slide {', '.join(full)} at {NOTE_SIZES[-1]} pt")
            return page.pdf(prefer_css_page_size=True, print_background=True)
        finally:
            browser.close()


def _squash(s: str) -> str:
    return re.sub(r"\s+", "", s)


def assemble(slides_pdf: bytes, notes: list[str]) -> bytes:
    """One page per slide: the slide's own PDF page, scaled, over its notes."""
    from pypdf import PdfReader, PdfWriter, Transformation
    from pypdf.generic import ArrayObject, DictionaryObject, FloatObject, NameObject, NumberObject, TextStringObject

    slides = PdfReader(io.BytesIO(slides_pdf))
    if len(slides.pages) != len(notes):
        raise BuildError(f"the PDF has {len(slides.pages)} pages and the deck {len(notes)} slides")
    # Google gives the deck's name to the PDF and not to the .pptx.
    title = str((slides.metadata or {}).get("/Title") or "").strip()
    if not title:
        raise BuildError("the slides PDF has no title")
    box = slides.pages[0].mediabox
    scale = SLIDE_W / float(box.width)
    slide_h = float(box.height) * scale
    writer = PdfWriter(clone_from=io.BytesIO(print_notes(title, notes, slide_h)))
    if len(writer.pages) != len(notes):
        raise BuildError(f"the notes printed on {len(writer.pages)} pages, not {len(notes)}")
    dy = PAGE_H - MARGIN - slide_h
    for page, slide in zip(writer.pages, slides.pages):
        page.merge_transformed_page(slide, Transformation().scale(scale).translate(MARGIN, dy))
        # Merging moves the drawing and leaves the link areas behind, so the
        # slide's web links are added again at the scaled position.
        annots = page.get("/Annots")
        kept = ArrayObject([a for a in (annots.get_object() if annots is not None else [])])
        for ref in slide.get("/Annots") or []:
            a = ref.get_object()
            action = a.get("/A")
            if a.get("/Subtype") != "/Link" or action is None or "/URI" not in action.get_object():
                continue
            x0, y0, x1, y1 = (float(v) for v in a["/Rect"])
            rect = (x0 * scale + MARGIN, y0 * scale + dy, x1 * scale + MARGIN, y1 * scale + dy)
            kept.append(writer._add_object(DictionaryObject({
                NameObject("/Type"): NameObject("/Annot"),
                NameObject("/Subtype"): NameObject("/Link"),
                NameObject("/Rect"): ArrayObject(FloatObject(round(v, 2)) for v in rect),
                NameObject("/Border"): ArrayObject(NumberObject(0) for _ in range(3)),
                NameObject("/A"): DictionaryObject({
                    NameObject("/S"): NameObject("/URI"),
                    NameObject("/URI"): TextStringObject(action.get_object()["/URI"]),
                }),
            })))
        page[NameObject("/Annots")] = kept
        page.compress_content_streams()
    writer.add_metadata({"/Title": f"{title}, slides with speaker notes",
                         "/Author": "Cloud Security Office Hours, csoh.org"})
    writer.root_object[NameObject("/Lang")] = TextStringObject("en")
    writer.compress_identical_objects()
    out = io.BytesIO()
    writer.write(out)
    verify(out.getvalue(), slides, notes)
    return out.getvalue()


def _links(page) -> list[str]:
    found = []
    for ref in page.get("/Annots") or []:
        action = ref.get_object().get("/A")
        if action is not None and "/URI" in action.get_object():
            found.append(str(action.get_object()["/URI"]))
    return found


def verify(pdf: bytes, slides, notes: list[str]) -> None:
    """Every page holds its own slide's text, its own notes and both sets of
    links. Raises BuildError naming the first page that does not."""
    from pypdf import PdfReader

    made = PdfReader(io.BytesIO(pdf))
    if len(made.pages) != len(notes):
        raise BuildError(f"{len(made.pages)} pages for {len(notes)} slides")
    for i, (page, slide, note) in enumerate(zip(made.pages, slides.pages, notes), 1):
        text = _squash(page.extract_text())
        if _squash(note) not in text:
            raise BuildError(f"page {i} does not hold its notes")
        if not all(_squash(line) in text for line in slide.extract_text().splitlines()):
            raise BuildError(f"page {i} does not hold its slide's text")
        links = _links(page)
        for url in _links(slide):
            if url not in links:
                raise BuildError(f"page {i} lost the slide's link to {url}")


def build_one(key: str, entry: dict) -> tuple[str, bytes | None, str]:
    """(key, the PDF, "") or (key, None, why not). Runs in a worker process."""
    try:
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            pdf, pptx = pool.map(lambda f: fetch(entry["id"], f), ("pdf", "pptx"))
        return key, assemble(pdf, read_notes(pptx)), ""
    except BuildError as e:
        return key, None, str(e)


def write_record(record: dict) -> None:
    text = json.dumps(record, indent=2, sort_keys=True) + "\n"
    (dn.ROOT / dn.RECORD).write_text(text, encoding="utf-8")


# Build the named decks' PDFs, or every one out_of_date lists when none is
# named. notes.json is rewritten after each PDF, so a run that stops partway
# keeps what it finished, and entries for decks that are not published are
# dropped from it.
def build(keys: list[str]) -> int:
    live = dn.published()
    unknown = [k for k in keys if k not in live]
    if unknown:
        print(f"not a published deck: {', '.join(unknown)} (write KIND/SLUG; kinds: {', '.join(dn.KINDS)})")
        return 1
    todo = keys or sorted(dn.out_of_date())
    record = {k: v for k, v in dn.load_record().items() if k in live}
    failed = 0
    with concurrent.futures.ProcessPoolExecutor(min(WORKERS, len(todo) or 1)) as pool:
        for job in concurrent.futures.as_completed([pool.submit(build_one, k, live[k]) for k in todo]):
            key, pdf, why = job.result()
            if pdf is None:
                failed += 1
                print(f"FAILED {key}: {why}", flush=True)
                continue
            path = dn.ROOT / dn.pdf_rel(key)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(pdf)
            record[key] = {**dn.source_of(live[key]), "pdf_sha256": dn.pdf_sha256(path)}
            write_record(record)
            print(f"built {dn.pdf_rel(key)} ({len(pdf) // 1024} KB)", flush=True)
    print(f"{len(todo) - failed} built, {failed} failed")
    return 1 if failed else 0


def self_test() -> None:
    """Plant each defect the gate exists for and require it to be reported."""
    def tree(tmp: Path) -> Path:
        (tmp / "tools/decks/breaches").mkdir(parents=True)
        entry = {"id": "A" * 44, "outline_sha256": "1", "page_sha256": "p", "published": "2026-01-01"}
        (tmp / dn.KINDS["breaches"]).write_text(json.dumps({"aa": entry}))
        pdf = tmp / dn.pdf_rel("breaches/aa")
        pdf.parent.mkdir(parents=True)
        pdf.write_bytes(b"%PDF-1")
        (tmp / dn.RECORD).write_text(
            json.dumps({"breaches/aa": {**dn.source_of(entry), "pdf_sha256": dn.pdf_sha256(pdf)}}))
        return tmp

    def edit(rel: str, old: str, new: str):
        def do(t: Path) -> None:
            before = (t / rel).read_text()
            assert old in before, f"plant did nothing: {old}"
            (t / rel).write_text(before.replace(old, new))
        return do

    pdf, mapping = dn.pdf_rel("breaches/aa"), dn.KINDS["breaches"]
    cases = {
        "clean": (lambda t: None, None),
        "page changed, deck did not": (edit(mapping, '"p"', '"q"'), None),
        "re-published in place": (edit(mapping, '"1"', '"2"'), "earlier version"),
        "re-published under a new id": (edit(mapping, "A" * 44, "B" * 44), "earlier version"),
        "never built": (lambda t: (t / dn.RECORD).unlink(), "no notes PDF"),
        "deleted": (lambda t: (t / pdf).unlink(), "is missing"),
        "altered": (lambda t: (t / pdf).write_bytes(b"%PDF-2"), "not the file that was built"),
        "left behind": (lambda t: (t / "slides/breaches/zz.pdf").write_bytes(b"x"), "belongs to no published deck"),
        "withdrawn deck": (lambda t: (t / mapping).write_text("{}"), "not a published deck"),
    }
    for name, (plant, want) in cases.items():
        with tempfile.TemporaryDirectory() as d:
            root = tree(Path(d))
            plant(root)
            got = dn.check(root)
            assert (not got) if want is None else any(want in g for g in got), f"{name}: wanted {want!r}, got {got}"
    got = note_html('See https://csoh.org/a.html, or <b> & "x".\n\nNext (https://csoh.org/b).')
    assert got == ('<p>See <a href="https://csoh.org/a.html">https://csoh.org/a.html</a>, or &lt;b&gt; &amp; '
                   '&quot;x&quot;.</p><p>Next (<a href="https://csoh.org/b">https://csoh.org/b</a>).</p>'), got
    _test_links()
    print(f"self-test: OK ({len(cases)} gate cases, link cases)")


def _test_links() -> None:
    """Every writer of deck links offers the notes PDF of a deck that has one,
    right after its slides-only PDF, and writes no link for one that has not."""
    from types import SimpleNamespace

    import build_breach_decks as bbd
    import build_topic_decks as btd
    import sync_breach_deck_index as idx

    has, lacks = "1" + "H" * 43, "1" + "L" * 43
    real, dn._hrefs = dn._hrefs, lambda: {has: "/slides/x.pdf"}
    try:
        def index_card(beginner: str | None, own: str) -> str:
            blank = dict.fromkeys(idx.Deck.__dataclass_fields__, "")
            return "\n".join(idx.render_card(SimpleNamespace(**{**blank, "beginner_id": beginner, "pres_id": own})))

        card = SimpleNamespace(ind="", name="X")
        written = {
            "page line": lambda i: bbd.deck_line_html(i),
            "topic strip": lambda i: btd._strip_html(card, i),
            "timeline strip": lambda i: bbd.BREACH_HUB._strip(i, "", "X"),
            "timeline lead": lambda i: bbd.BREACH_HUB._strip(lacks, "", "X", i),
            "timeline own": lambda i: bbd.BREACH_HUB._strip(i, "", "X", lacks),
            "index card": lambda i: index_card(None, i),
            "index lead": lambda i: index_card(i, lacks),
            "index own": lambda i: index_card(lacks, i),
        }
        for name, write in written.items():
            got = write(has)
            hrefs = re.findall(r'href="([^"]+)"', got)
            assert hrefs.count("/slides/x.pdf") == 1, f"{name}: {got}"
            assert hrefs[hrefs.index("/slides/x.pdf") - 1].endswith(f"{has}/export/pdf"), f"{name}: {hrefs}"
            assert "/slides/" not in write(lacks) and "download>" not in write(lacks), f"{name}: {write(lacks)}"
    finally:
        dn._hrefs = real


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--build", nargs="*", metavar="KIND/SLUG", help="build these decks, or every one that needs it")
    mode.add_argument("--check", action="store_true", help="fail when a published deck's notes PDF is missing or old")
    mode.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return 0
    if args.check:
        findings = dn.check()
        print("\n".join(findings) or f"OK: {len(dn.published())} published decks, each with a current notes PDF")
        return 1 if findings else 0
    try:
        import playwright.sync_api  # noqa: F401
        import pptx  # noqa: F401
        import pypdf  # noqa: F401
    except ImportError as e:
        print(f"--build needs {e.name}: pip install pypdf python-pptx playwright")
        return 1
    return build(args.build)


if __name__ == "__main__":
    sys.exit(main())
