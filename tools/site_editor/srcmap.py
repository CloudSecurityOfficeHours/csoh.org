"""Where each piece of a page's text sits in its source file.

The editor never re-serialises a page. It numbers every run of text between
tags, remembers the character range each run occupies in the source, and
applies an edit by replacing only the changed characters inside one range.
Everything outside the change, including entities, line wrapping and the
markup around it, stays byte for byte as written.

    pm = build_map(source, "about.html")
    served = annotate(pm)            # the page with <!--ed:N:HASH--> before each run
    new_source = apply_edits(pm, [{"n": 3, "old": "About us", "new": "About the group"}])

Whitespace in this module means space, tab, newline, carriage return and
form feed only. A no-break space is text: it is visible, and the site writes
it on purpose.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser

WS = " \t\n\r\f"

# Text inside these is not page text a reader can click: it is code, metadata,
# form state, or drawn by a renderer that does not accept HTML comments.
SKIP_TAGS = frozenset({
    "script", "style", "title", "textarea", "select", "svg", "math",
    "template", "noscript", "iframe", "object",
})

# Elements with no end tag. They never go on the open-element stack.
VOID_TAGS = frozenset({
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "source", "track", "wbr",
})

# A self-closing tag closes itself only in SVG and MathML. In HTML the slash
# is ignored and the element stays open, so it is pushed like any start tag.
FOREIGN_ROOTS = frozenset({"svg", "math"})

# A browser drops one newline that comes straight after these start tags.
NEWLINE_DROPPERS = frozenset({"pre", "listing"})


@dataclass
class Run:
    """One run of text: its number, and its character range in the source."""
    n: int
    start: int
    end: int
    lock: int | None = None  # index into PageMap.locks when a tool owns this text
    skip: int = 0            # leading characters the served comment goes after (see annotate)


# One page's source and the runs found in it. `ok` is False when the page
# could not be mapped, and `why` says what stopped it. Such a page has no
# runs: it is served without run comments, the editor shows `why`, and
# apply_edits refuses every edit to it. `locks` holds the reason for each
# kind of locked text on the page; a locked run's `lock` is an index into it.
@dataclass
class PageMap:
    source: str
    runs: list[Run] = field(default_factory=list)
    locks: list[str] = field(default_factory=list)
    ok: bool = True
    why: str = ""


class EditError(Exception):
    """An edit the editor refuses. `code` is what the browser acts on."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def decode(src: str) -> str:
    """The text a browser shows for a run's source: newlines normalised, references resolved."""
    return html.unescape(src.replace("\r\n", "\n").replace("\r", "\n"))


def text_hash(text: str) -> str:
    """FNV-1a (32-bit) over the UTF-16 code units of the whitespace-collapsed text.

    The editor script computes the same value for the text node it finds in
    the page. Collapsing whitespace first means the two agree even where the
    browser drops a newline the source has (straight after <pre>).
    """
    collapsed = re.sub(r"[ \t\n\r\f]+", " ", text).strip(" ")
    data = collapsed.encode("utf-16-le")
    h = 0x811C9DC5
    for i in range(0, len(data), 2):
        h ^= data[i] | (data[i + 1] << 8)
        h = (h * 0x01000193) & 0xFFFFFFFF
    return f"{h:08x}"


class _Mapper(HTMLParser):
    """Walks the page once, checking every token against the source as it goes.

    HTMLParser reports a line and column for each token. A text run's range
    is only as good as those positions, so each token is compared with the
    source at the offset the parser claims. One mismatch marks the page
    read-only: an edit written to a wrong range would corrupt the file.
    """

    def __init__(self, source: str, rel_path: str) -> None:
        super().__init__(convert_charrefs=False)
        self.src = source
        self.rel_path = rel_path
        self.line_starts = [0] + [m.end() for m in re.finditer("\n", source)]
        self.stack: list[str] = []
        self.skip_depth = 0
        self.body_open = False
        self.run_start: int | None = None
        self.after_pre = False       # the last token was a <pre> start tag
        self.run_after_pre = False
        self.last_off = 0
        self.pm = PageMap(source=source)
        self.tracker = None  # set by build_map; says whether a tool owns the current position

    # -- positions ---------------------------------------------------------

    def _off(self) -> int:
        line, col = self.getpos()
        off = self.line_starts[line - 1] + col
        if off < self.last_off:
            self._fail("the parser reported a position that goes backwards")
        self.last_off = off
        return off

    def _fail(self, what: str) -> None:
        if self.pm.ok:
            self.pm.ok = False
            self.pm.why = f"This page cannot be edited here: {what} at line {self.getpos()[0]}."

    def _expect(self, off: int, text: str) -> None:
        if not self.src.startswith(text, off):
            self._fail("the markup does not line up with the file")

    # -- runs --------------------------------------------------------------

    def _text(self, off: int) -> None:
        if self.run_start is None:
            self.run_start = off
            self.run_after_pre = self.after_pre
        self.after_pre = False

    def close_run(self, off: int) -> None:
        start, self.run_start = self.run_start, None
        self.after_pre = False
        if start is None or not self.body_open or self.skip_depth:
            return
        if not self.src[start:off].strip(WS):
            return
        lock = None
        reason = self.tracker.current() if self.tracker else None
        if reason is not None:
            if reason not in self.pm.locks:
                self.pm.locks.append(reason)
            lock = self.pm.locks.index(reason)
        skip = 0
        if self.run_after_pre:
            skip = 2 if self.src.startswith("\r\n", start) else 1 if self.src.startswith("\n", start) else 0
        self.pm.runs.append(Run(len(self.pm.runs), start, off, lock, skip))

    # -- the open-element stack -------------------------------------------

    def _push(self, tag: str) -> None:
        self.stack.append(tag)
        if tag in SKIP_TAGS:
            self.skip_depth += 1

    def _pop_to(self, tag: str) -> None:
        if tag not in self.stack:
            return
        while self.stack:
            top = self.stack.pop()
            if top in SKIP_TAGS:
                self.skip_depth -= 1
            if top == tag:
                break

    # -- parser callbacks --------------------------------------------------

    def _start(self, tag: str, attrs: list[tuple[str, str | None]], self_closing: bool) -> None:
        off = self._off()
        self.close_run(off)
        self._expect(off, self.get_starttag_text() or "<")
        if tag == "body":
            self.body_open = True
        stays_open = tag not in VOID_TAGS and not (self_closing and any(t in FOREIGN_ROOTS for t in self.stack))
        if self.tracker:
            self.tracker.on_start(tag, dict(attrs))
            if not stays_open:
                self.tracker.on_end(tag)
        if stays_open:
            self._push(tag)
        self.after_pre = tag in NEWLINE_DROPPERS

    def handle_starttag(self, tag, attrs):
        self._start(tag, attrs, False)

    def handle_startendtag(self, tag, attrs):
        self._start(tag, attrs, True)

    def handle_endtag(self, tag):
        off = self._off()
        self.close_run(off)
        self._expect(off, "</")
        if tag in VOID_TAGS:
            return
        self._pop_to(tag)
        if self.tracker:
            self.tracker.on_end(tag)

    def _other(self) -> int:
        off = self._off()
        self.close_run(off)
        self._expect(off, "<")
        return off

    def handle_comment(self, data):
        self._other()
        if self.tracker:
            self.tracker.on_comment(data)

    def handle_decl(self, decl):
        self._other()

    def handle_pi(self, data):
        self._other()

    def unknown_decl(self, data):
        self._other()

    def handle_data(self, data):
        off = self._off()
        self._expect(off, data)
        self._text(off)

    def handle_entityref(self, name):
        off = self._off()
        self._expect(off, "&" + name)
        self._text(off)

    def handle_charref(self, name):
        off = self._off()
        self._expect(off, "&#" + name)
        self._text(off)


def build_map(source: str, rel_path: str) -> PageMap:
    """Number every editable-looking run of text in `source` and record its range.

    `rel_path` is the page's path from the repo root with forward slashes;
    some regions are generated on one kind of page and hand-written on another.
    """
    mapper = _Mapper(source, rel_path)
    try:
        from site_editor.locks import LockTracker
    except ModuleNotFoundError:
        LockTracker = None
    if LockTracker is not None:
        mapper.tracker = LockTracker(rel_path)
    try:
        mapper.feed(source)
        mapper.close()
    except Exception as e:  # a parser crash on odd markup means read-only, never a wrong write
        mapper._fail(f"the markup could not be read ({type(e).__name__})")
    mapper.close_run(len(source))
    if not mapper.pm.ok:
        mapper.pm.runs = []
    return mapper.pm


def annotate(pm: PageMap) -> str:
    """The page as served: an HTML comment naming each run, placed just before it.

    A comment matches no CSS selector and is not part of any element's text,
    so the annotated page lays out exactly as the file does. The one place
    its position matters is straight after <pre>: the browser drops a newline
    there only when nothing comes between, so the comment goes after it.
    """
    out, pos = [], 0
    for r in pm.runs:
        at = r.start + r.skip
        out.append(pm.source[pos:at])
        lock = "" if r.lock is None else f":L{r.lock}"
        out.append(f"<!--ed:{r.n}:{text_hash(decode(pm.source[r.start:r.end]))}{lock}-->")
        pos = at
    out.append(pm.source[pos:])
    return "".join(out)


# The same pattern html.unescape uses, so a run splits into references exactly
# where the browser would resolve them.
_REF = re.compile(r"&(#[0-9]+;?|#[xX][0-9a-fA-F]+;?|[^\t\n\f <&#;]{1,32};?)")


def _units(src: str) -> list[tuple[str, int]]:
    """Split a run's source into (decoded text, source length) pieces.

    A character reference is one piece, CRLF is one piece, and everything
    else is one character. An edit is cut on piece boundaries, so it can
    never split `&amp;` down the middle.
    """
    units: list[tuple[str, int]] = []
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if c == "&":
            m = _REF.match(src, i)
            if m and html.unescape(m.group(0)) != m.group(0):
                units.append((html.unescape(m.group(0)), len(m.group(0))))
                i = m.end()
                continue
        if c == "\r":
            width = 2 if src.startswith("\r\n", i) else 1
            units.append(("\n", width))
            i += width
            continue
        units.append((c, 1))
        i += 1
    return units


def _escape(text: str) -> str:
    """Typed text as HTML source. A no-break space is written as a reference so it stays visible in the file."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\u00a0", "&nbsp;")


def _edge(original: str, typed: str, leading: bool) -> str:
    """The whitespace to keep at one end of an edited run.

    Where the source has whitespace at that edge (indentation, the space
    before a link), it is kept exactly. Where it has none, whatever the
    reader typed there becomes at most one space.
    """
    strip = str.lstrip if leading else str.rstrip
    kept = len(original) - len(strip(original, WS))
    if kept:
        return original[:kept] if leading else original[len(original) - kept:]
    return " " if len(typed) != len(strip(typed, WS)) else ""


def _patch(source: str, run: Run, old: str, new: str) -> tuple[int, int, str] | None:
    """The (start, end, replacement) that turns this run's text from `old` into `new`."""
    src = source[run.start:run.end]
    units = _units(src)
    was = "".join(u[0] for u in units)
    if was != decode(src):
        raise EditError("mismatch", "This text could not be matched to the page file.")
    # A browser drops one newline straight after <pre>, so its copy starts a character later.
    if old != was and not (was.startswith("\n") and old == was[1:]):
        raise EditError("mismatch", "This text no longer matches the page file. Reload the page and try again.")

    core = new.strip(WS)
    if not core:
        raise EditError("empty", "Text cannot be emptied here.")
    now = _edge(was, new, True) + core + _edge(was, new, False)
    if now == was:
        return None

    limit = min(len(was), len(now))
    p = 0
    while p < limit and was[p] == now[p]:
        p += 1
    s = 0
    while s < limit - p and was[-1 - s] == now[-1 - s]:
        s += 1

    # Shrink the shared prefix and suffix to whole pieces of source.
    head_dec = head_src = 0
    lead = 0
    while lead < len(units) and head_dec + len(units[lead][0]) <= p:
        head_dec += len(units[lead][0])
        head_src += units[lead][1]
        lead += 1
    tail_dec = tail_src = 0
    trail = len(units)
    while trail > lead and tail_dec + len(units[trail - 1][0]) <= s:
        tail_dec += len(units[trail - 1][0])
        tail_src += units[trail - 1][1]
        trail -= 1

    middle = _escape(now[head_dec:len(now) - tail_dec])
    result = src[:head_src] + middle + src[len(src) - tail_src:]
    if decode(result) != now:
        # The kept source and the new text read differently once joined (a bare
        # ampersand followed by typed letters, say). Rewrite the whole run instead.
        result = _escape(now)
        if decode(result) != now:
            raise EditError("mismatch", "This text could not be written safely.")
        return run.start, run.end, result
    return run.start + head_src, run.end - tail_src, middle


def apply_edits(pm: PageMap, edits: list[dict]) -> str:
    """The page source with every edit applied. Raises EditError and changes nothing on any refusal."""
    if not pm.ok:
        raise EditError("read-only", pm.why)
    patches = []
    seen: set[int] = set()
    for e in edits:
        n, old, new = e.get("n"), e.get("old"), e.get("new")
        if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n < len(pm.runs) or n in seen:
            raise EditError("no-such-run", "That piece of text is not on this page.")
        if not isinstance(old, str) or not isinstance(new, str):
            raise EditError("mismatch", "The edit was not understood.")
        seen.add(n)
        run = pm.runs[n]
        if run.lock is not None:
            raise EditError("locked", pm.locks[run.lock])
        patch = _patch(pm.source, run, old, new)
        if patch:
            patches.append(patch)
    out = pm.source
    for start, end, text in sorted(patches, reverse=True):
        out = out[:start] + text + out[end:]
    return out
