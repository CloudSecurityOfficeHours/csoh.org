#!/usr/bin/env python3
"""
Drop the cards the weekly catalog refresh should not have added.

update-resources.yml lets a model choose new resources for the category pages
and opens a pull request that merges on its own. A model can name a site that
is gone, and it cannot know that a resource was taken out of the catalog on
purpose. This runs after the model and before the pull request is opened. On
every resources-<category>.html page it finds the cards that are new since
HEAD and removes each one that

  - links somewhere that is not a public web address,
  - matches an entry in tools/removed_resources.json, or
  - does not answer a GET with a 2xx status after redirects.

A card counts as new when neither its link nor its title is on the same page
at HEAD. A card that was already there is never removed, even if its link was
edited: this tool takes back proposals, it does not delete content.

A site that serves browsers and refuses scripts (403, 429) fails the third
test and its card is dropped too. That is deliberate. The link checker would
flag the same card a week later, and a card dropped here costs nothing: the
resource can still be added by hand.

What it cannot see: a page that answers 200 and is no longer the resource (a
parked or hijacked domain, a soft 404). The refresh prompt asks the model to
look at each page; removed_resources.json is where a known case goes.

Requests go through generate_preview.py's opener, so only public web
addresses are contacted, at every redirect hop. Before any card is judged a
control address is fetched; if that fails the run stops with an error rather
than dropping every card for a network fault.

resource_issue_to_card.py, which builds a card from a Resource Suggestion
issue, imports the checks in this file: the fetch and its retry, the control
fetch, the removed-list lookup and the card parser. A change to one of them
also changes what a suggested resource has to pass.

Usage:
    python3 tools/vet_new_resources.py              # vet, drop, report
    python3 tools/vet_new_resources.py --dry-run    # report, change nothing
    python3 tools/vet_new_resources.py --self-test  # planted cases, no network

    --summary FILE         append a Markdown report (the Actions job summary)
    --github-output FILE   append vetted/kept/dropped as step outputs

A real run needs Python 3.11 or later, where urllib follows 308 redirects.

Idempotent: a second run finds nothing left to drop. Exits 0 when it ran,
whatever it dropped; non-zero when a page or the removed list could not be
read safely, or the control fetch failed.
"""

from __future__ import annotations

import argparse
import html as html_lib
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))

from generate_preview import _BROWSER_UA, _open, is_public_web_url  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
REMOVED_LIST = Path(__file__).resolve().parent / "removed_resources.json"

# Fetched before any card is judged. If this fails, the network is at fault.
CONTROL_URL = "https://csoh.org/"
TIMEOUT = 20          # seconds for a connect or one read, not a whole request
RETRY_PAUSE = 10      # seconds before the one retry
WORKERS = 8
# A weekly refresh adds two or three cards to each of eight pages.
MAX_NEW_CARDS = 60


@dataclass(frozen=True)
class Card:
    start: int               # offset of "<a" in the page
    end: int                 # offset just past "</a>"
    href: str
    title: Optional[str]     # the card's <h3> text, folded for comparison


@dataclass(frozen=True)
class Finding:
    page: str
    href: str
    title: str
    reason: str


class VetError(Exception):
    """Something this tool will not guess its way past."""


# A host of two or more labels, then optionally a path prefix. No scheme and
# no "www.": an entry names the site, and covers its subdomains.
_MATCH_RE = re.compile(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+(?:/\S*)?")


def load_removed(path: Path = REMOVED_LIST) -> list[dict]:
    """The removed list, or VetError. A list that cannot be read is not an empty one."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise VetError(f"{path.name} could not be read: {e}") from e
    entries = data.get("removed") if isinstance(data, dict) else None
    if not isinstance(entries, list):
        raise VetError(f'{path.name} has no "removed" list')
    for entry in entries:
        if not isinstance(entry, dict) or any(
                not isinstance(entry.get(key), str) or not entry[key].strip()
                for key in ("match", "name", "reason")):
            raise VetError(f'{path.name}: every entry needs "match", "name" and "reason": {entry!r}')
        if not _MATCH_RE.fullmatch(entry["match"]):
            raise VetError(f'{path.name}: "match" is a lowercase host, optionally with a path, '
                           f'and no scheme: {entry["match"]!r}')
    return entries


def removed_reason(url: str, removed: list[dict]) -> Optional[str]:
    """Why `url` is on the removed list, or None when it is not."""
    try:
        parts = urlparse(url)
        host = (parts.hostname or "").lower().rstrip(".")
    except ValueError:
        return None
    path = (parts.path or "/").lower()
    for entry in removed:
        want_host, _, want_path = entry["match"].partition("/")
        if host != want_host and not host.endswith("." + want_host):
            continue
        prefix = "/" + want_path.strip("/").lower()
        if prefix == "/" or path.rstrip("/") == prefix or path.startswith(prefix + "/"):
            return entry["reason"]
    return None


# A card is one <a class="card-link"> wrapping one resource card. Attributes
# come in any order and the tag can break across lines.
_CARD_OPEN_RE = re.compile(r'<a\b[^>]*\bclass="[^"]*(?<![\w-])card-link(?![\w-])[^"]*"[^>]*>')
_HREF_RE = re.compile(r'\bhref="([^"]*)"')
_H3_RE = re.compile(r"<h3\b[^>]*>(.*?)</h3>", re.S)
_TAG_RE = re.compile(r"<[^>]+>")
_ANCHOR_OPEN_RE = re.compile(r"<a\b")


def find_cards(page_html: str) -> list[Card]:
    cards = []
    for opening in _CARD_OPEN_RE.finditer(page_html):
        close = page_html.find("</a>", opening.end())
        if close < 0:
            raise VetError("a card link is never closed")
        end = close + len("</a>")
        href = _HREF_RE.search(opening.group(0))
        heading = _H3_RE.search(page_html, opening.end(), end)
        title = None
        if heading:
            title = " ".join(html_lib.unescape(_TAG_RE.sub("", heading.group(1))).split()) or None
        cards.append(Card(opening.start(), end,
                          html_lib.unescape(href.group(1)).strip() if href else "", title))
    return cards


def new_cards(base_html: str, work_html: str) -> list[Card]:
    """Cards in `work_html` whose link and title are both absent from `base_html`."""
    base = find_cards(base_html)
    hrefs = {card.href for card in base}
    titles = {card.title.casefold() for card in base if card.title}
    return [card for card in find_cards(work_html)
            if card.href not in hrefs and not (card.title and card.title.casefold() in titles)]


def drop_cards(page_html: str, cards: list[Card]) -> str:
    """`page_html` without `cards`, or VetError if a card is not a shape to cut."""
    before = len(find_cards(page_html))
    out = page_html
    for card in sorted(cards, key=lambda c: c.start, reverse=True):
        if len(_ANCHOR_OPEN_RE.findall(out[card.start:card.end])) != 1:
            raise VetError(f"the card for {card.href!r} has another link inside it")
        start = card.start
        # A card on a line of its own takes its indentation with it.
        lead = start
        while lead > 0 and out[lead - 1] in " \t\r\n":
            lead -= 1
        if lead > 0 and out[lead - 1] == ">":
            start = lead
        out = out[:start] + out[card.end:]
    if len(find_cards(out)) != before - len(cards):
        raise VetError("dropping cards left the page with the wrong number of them")
    return out


def with_retry(fetch: Callable[[str], tuple[Optional[int], str]],
               sleep: Callable[[float], None] = time.sleep) -> Callable[[str], Optional[str]]:
    """Turn `fetch` into a probe: None when the address loads, else why not.

    `fetch(url)` returns (status, final address), or (None, what went wrong).
    Only a 2xx passes. No answer, a 5xx and a 429 can be a blip and get one
    more try; any other status is the site's answer.
    """
    def probe(url: str) -> Optional[str]:
        status, detail = fetch(url)
        if status is None or status >= 500 or status == 429:
            sleep(RETRY_PAUSE)
            status, detail = fetch(url)
        if status is None:
            return f"no answer: {detail}"
        if 200 <= status < 300:
            return None
        return f"HTTP {status}" + (f" at {detail}" if detail and detail != url else "")
    return probe


def fetch(url: str) -> tuple[Optional[int], str]:
    """GET `url` as a browser would name itself, public addresses only."""
    request = urllib.request.Request(url, headers={
        "User-Agent": _BROWSER_UA,
        "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    })
    try:
        with _open(request, TIMEOUT) as response:
            return response.status, response.url
    except urllib.error.HTTPError as e:
        return e.code, e.url or url
    except Exception as e:  # noqa: BLE001 - DNS, TLS, timeouts, resets: all "no answer"
        return None, str(getattr(e, "reason", "") or e or type(e).__name__)


def python_too_old(version: tuple = sys.version_info) -> bool:
    """True when this interpreter's urllib does not follow 308 redirects."""
    return tuple(version[:2]) < (3, 11)


def require_network(probe: Callable[[str], Optional[str]]) -> None:
    """VetError unless the control address loads."""
    reason = probe(CONTROL_URL)
    if reason:
        raise VetError(f"the control fetch of {CONTROL_URL} failed ({reason}), "
                       "so no card was judged")


def vet(base: dict[str, str], work: dict[str, str], removed: list[dict],
        probe: Callable[[str], Optional[str]]) -> tuple[dict[str, str], list[Finding], int]:
    """(pages with the failing new cards dropped, what was dropped, how many were kept).

    `base` and `work` map a page name to its HTML at HEAD and now. `probe`
    returns None for an address that loads and the reason for one that does not.
    """
    fresh = {page: new_cards(base.get(page, ""), work[page]) for page in sorted(work)}
    total = sum(len(cards) for cards in fresh.values())
    if total > MAX_NEW_CARDS:
        raise VetError(f"{total} new cards, more than a refresh adds ({MAX_NEW_CARDS}): "
                       "the pages were probably misread, so none was judged")

    verdict: dict[str, Optional[str]] = {}
    to_probe: list[str] = []
    for cards in fresh.values():
        for card in cards:
            if card.href in verdict:
                continue
            verdict[card.href] = None
            if not is_public_web_url(card.href):
                verdict[card.href] = "not a public web address"
            elif (why := removed_reason(card.href, removed)) is not None:
                verdict[card.href] = f"on the removed list: {why}"
            else:
                to_probe.append(card.href)
    if to_probe:
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            for href, reason in zip(to_probe, pool.map(probe, to_probe)):
                if reason:
                    verdict[href] = f"did not load: {reason}"

    out = dict(work)
    findings: list[Finding] = []
    kept = 0
    for page, cards in fresh.items():
        failing = [card for card in cards if verdict[card.href]]
        kept += len(cards) - len(failing)
        if failing:
            out[page] = drop_cards(work[page], failing)
            findings += [Finding(page, card.href, card.title or "", verdict[card.href])
                         for card in failing]
    return out, findings, kept


def _plain(text: str, limit: int = 200) -> str:
    """Page text made safe to print inside a Markdown code span."""
    text = "".join(ch if " " <= ch <= "~" and ch != "`" else " " for ch in text)
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit - 3] + "..."


def summary_markdown(findings: list[Finding], kept: int) -> str:
    lines = [f"### Catalog refresh: {kept} kept, {len(findings)} dropped", ""]
    if findings:
        lines += ["New cards dropped before the pull request was opened:", ""]
        lines += [f"- `{_plain(f.href)}` (`{_plain(f.title, 80) or 'untitled'}`, {f.page}): "
                  f"`{_plain(f.reason, 300)}`" for f in findings]
    else:
        lines.append("Every new card passed.")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------
# Self-test: planted pages, a planted removed list and a planted network.
# --------------------------------------------------------------------------

def _card(href: str, title: str, card_id: str = "") -> str:
    ident = f'id="{card_id}" ' if card_id else ""
    return (f'<a {ident}href="{href}" class="card-link" target="_blank" rel="noopener noreferrer">\n'
            f'                        <div class="resource-card" data-tooltip="About {title}.">\n'
            f'                            <h3>{title}</h3>\n'
            f'                            <p>One line about it.</p>\n'
            f'                        </div>\n'
            f'                    </a>')


def _page(*cards: str) -> str:
    grid = "".join(cards)
    return ('<main>\n            <div class="resource-grid">\n                    '
            f'{grid}\n                </div>\n</main>\n')


def self_test() -> int:
    failures: list[str] = []

    def check(label: str, got, want) -> None:
        if got != want:
            failures.append(f"{label}: got {got!r}, want {want!r}")

    removed = [
        {"match": "pulled.example", "name": "Pulled", "reason": "Taken down on request."},
        {"match": "github.com/gone-org/gone-repo", "name": "Gone Repo", "reason": "Archived."},
    ]

    # The removed list covers the host, its subdomains and a path prefix, and
    # nothing that merely looks like it.
    for url, want in [
        ("https://pulled.example/", "Taken down on request."),
        ("https://www.pulled.example/tools/x", "Taken down on request."),
        ("http://docs.pulled.example", "Taken down on request."),
        ("https://PULLED.example/", "Taken down on request."),
        ("https://notpulled.example/", None),
        ("https://pulled.example.evil.test/", None),
        ("https://github.com/gone-org/gone-repo", "Archived."),
        ("https://github.com/gone-org/gone-repo/tree/main", "Archived."),
        ("https://github.com/gone-org/gone-repo-two", None),
        ("https://github.com/gone-org", None),
    ]:
        check(f"removed_reason({url})", removed_reason(url, removed), want)

    old_a = _card("https://alpha.example/", "Alpha", "card-alpha")
    old_b = _card("https://beta.example/", "Beta", "card-beta")
    base = _page(old_a, old_b)

    live = _card("https://live.example/", "Live One")
    dead = _card("https://dead.example/", "Dead One")
    pulled = _card("https://www.pulled.example/tools", "Pulled")
    walled = _card("https://walled.example/", "Walled")
    local = _card("http://169.254.169.254/latest/meta-data/", "Metadata")
    # Attributes in another order, and the tag broken across lines.
    wrapped = ('<a class="card-link" target="_blank"\n'
               '                        rel="noopener noreferrer" href="https://wrapped.example/">'
               '<div class="resource-card"><h3>Wrapped &amp; Dead</h3></div></a>')
    # An existing card whose link was edited to a dead address: not new.
    edited_b = _card("https://dead.example/beta-moved", "Beta", "card-beta")

    sep = "\n                    "
    work = _page(old_a, edited_b, sep + live, sep + dead, sep + pulled,
                 sep + walled, sep + local, sep + wrapped)

    found = find_cards(work)
    check("find_cards count", len(found), 8)
    check("find_cards hrefs", [c.href for c in found][-1:], ["https://wrapped.example/"])
    check("new_cards hrefs", [c.href for c in new_cards(base, work)],
          ["https://live.example/", "https://dead.example/", "https://www.pulled.example/tools",
           "https://walled.example/", "http://169.254.169.254/latest/meta-data/",
           "https://wrapped.example/"])

    network = {
        "https://live.example/": None,
        "https://dead.example/": "HTTP 503",
        "https://walled.example/": "HTTP 403 at https://walled.example/login",
        "https://wrapped.example/": "no answer: timed out",
        "https://www.pulled.example/tools": None,   # loads fine; the list is what stops it
    }
    probed: list[str] = []

    def probe(url: str) -> Optional[str]:
        probed.append(url)
        return network[url]

    out, findings, kept = vet({"p.html": base}, {"p.html": work}, removed, probe)
    check("kept", kept, 1)
    check("dropped", sorted((f.href, f.reason) for f in findings), sorted([
        ("https://dead.example/", "did not load: HTTP 503"),
        ("https://www.pulled.example/tools", "on the removed list: Taken down on request."),
        ("https://walled.example/", "did not load: HTTP 403 at https://walled.example/login"),
        ("http://169.254.169.254/latest/meta-data/", "not a public web address"),
        ("https://wrapped.example/", "did not load: no answer: timed out"),
    ]))
    check("finding title", [f.title for f in findings if "wrapped" in f.href], ["Wrapped & Dead"])
    # No request for a card the list or the address check already settles.
    check("probed", sorted(probed),
          ["https://dead.example/", "https://live.example/", "https://walled.example/",
           "https://wrapped.example/"])
    # What is left is the edited page with the one good new card, byte for byte.
    check("page after vet", out.get("p.html"), _page(old_a, edited_b, sep + live))
    # The second run parses the first run's output and has nothing to do.
    again, findings2, kept2 = vet({"p.html": base}, out, removed, probe)
    check("second run", (again, findings2, kept2), (out, [], 1))
    # Nothing new: nothing touched, nothing probed.
    probed.clear()
    check("unchanged page", vet({"p.html": base}, {"p.html": base}, removed, probe),
          ({"p.html": base}, [], 0))
    check("unchanged page probed", probed, [])

    # A page that is new at HEAD has no base: every card on it is new.
    out3, findings3, kept3 = vet({}, {"q.html": _page(live, dead)}, removed, probe)
    check("new page", (out3.get("q.html"), len(findings3), kept3), (_page(live), 1, 1))

    # A new card with another link inside it is not a shape this tool edits.
    nested = ('<a class="card-link" href="https://nested.example/"><div class="resource-card">'
              '<h3>Nested</h3><a href="https://x.example/">x</a></div></a>')
    try:
        vet({"p.html": base}, {"p.html": _page(old_a, old_b, nested)}, removed,
            lambda url: "HTTP 404")
        failures.append("nested anchor: vet did not refuse")
    except VetError:
        pass

    # More new cards than a refresh adds means the pages were misread, and
    # judging them could take existing cards out. Refuse.
    flood = _page(old_a, old_b, *[_card(f"https://n{i}.example/", f"New {i}")
                                  for i in range(MAX_NEW_CARDS + 1)])
    try:
        vet({"p.html": base}, {"p.html": flood}, removed, lambda url: "HTTP 404")
        failures.append("flood of new cards: vet did not refuse")
    except VetError:
        pass

    # A failed control fetch stops the run; a good one lets it go on.
    try:
        require_network(lambda url: "no answer: timed out")
        failures.append("control fetch failed and the run went on")
    except VetError:
        pass
    check("control fetch ok", require_network(lambda url: None), None)

    # urllib follows a 308 redirect only from Python 3.11. On anything older a
    # live site behind one would read as dead, so a real run refuses to start.
    check("python 3.10 is too old", python_too_old((3, 10, 0)), True)
    check("python 3.11 will do", python_too_old((3, 11, 0)), False)

    # What goes into the job summary cannot carry markup of its own.
    report = summary_markdown([Finding("p.html", "https://x.example/`|\n[a](b)", "T <img> `x`",
                                       "did not load: HTTP 500")], kept=2)
    check("summary is one line per finding", report.count("\n- "), 1)
    check("summary strips backticks from page text", report.count("`"), 6)
    check("summary counts", "2 kept, 1 dropped" in report, True)

    # One retry for an answer that may be a blip, none for a plain refusal.
    def run(answers: list[tuple[Optional[int], str]]) -> tuple[Optional[str], int, list[float]]:
        calls: list[str] = []
        naps: list[float] = []

        def fetch(url: str) -> tuple[Optional[int], str]:
            calls.append(url)
            return answers[len(calls) - 1]

        return with_retry(fetch, naps.append)("https://r.example/"), len(calls), naps

    check("retry: ok first time", run([(200, "https://r.example/")]), (None, 1, []))
    check("retry: 503 then 200", run([(503, "https://r.example/"), (200, "https://r.example/")]),
          (None, 2, [RETRY_PAUSE]))
    check("retry: 503 twice", run([(503, "https://r.example/"), (503, "https://r.example/")]),
          ("HTTP 503", 2, [RETRY_PAUSE]))
    check("retry: no answer twice", run([(None, "timed out"), (None, "timed out")]),
          ("no answer: timed out", 2, [RETRY_PAUSE]))
    check("retry: 404 is final", run([(404, "https://r.example/")]), ("HTTP 404", 1, []))
    check("retry: 403 after a redirect", run([(403, "https://other.example/wall")]),
          ("HTTP 403 at https://other.example/wall", 1, []))
    check("retry: 429 then 200", run([(429, "https://r.example/"), (204, "https://r.example/")]),
          (None, 2, [RETRY_PAUSE]))
    check("retry: 301 left unfollowed is not a pass", run([(301, "https://r.example/")]),
          ("HTTP 301", 1, []))

    # The removed list is read strictly: a typo must not read as an empty list.
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        good = Path(tmp) / "good.json"
        good.write_text(json.dumps({"about": "x", "removed": removed}))
        check("load_removed", load_removed(good), removed)
        for label, text in [
            ("not JSON", "{"),
            ("no removed key", json.dumps({"remove": []})),
            ("entry without a reason", json.dumps({"removed": [{"match": "a.example", "name": "A"}]})),
            ("match with a scheme", json.dumps({"removed": [
                {"match": "https://a.example", "name": "A", "reason": "r"}]})),
            ("match without a dot", json.dumps({"removed": [
                {"match": "com", "name": "A", "reason": "r"}]})),
        ]:
            bad = Path(tmp) / "bad.json"
            bad.write_text(text)
            try:
                load_removed(bad)
                failures.append(f"load_removed accepted a bad list ({label})")
            except VetError:
                pass

    # The checked-in list has to load.
    try:
        check("checked-in list is not empty", bool(load_removed()), True)
    except VetError as e:
        failures.append(f"tools/removed_resources.json: {e}")

    if failures:
        print(f"SELF-TEST FAILED ({len(failures)}):")
        for f in failures:
            print("  -", f)
        return 1
    print("Self-test passed.")
    return 0


def _git(*args: str) -> bytes:
    result = subprocess.run(["git", *args], cwd=REPO, capture_output=True)
    if result.returncode != 0:
        raise VetError(f"git {' '.join(args)} failed: "
                       f"{result.stderr.decode('utf-8', 'replace').strip()}")
    return result.stdout


def read_pages() -> tuple[dict[str, str], dict[str, str]]:
    """(category pages at HEAD, the same pages in the working tree).

    Read as bytes so line endings are left exactly as they are. A page git
    cannot show at HEAD is an error unless HEAD does not have it at all:
    reading a tracked page as empty would make every card on it look new.
    """
    names = sorted(path.name for path in REPO.glob("resources-*.html"))
    if not names:
        raise VetError("no resources-*.html pages found")
    at_head = set(_git("ls-tree", "--name-only", "HEAD", "--", *names).decode("utf-8").split())
    base = {name: _git("show", f"HEAD:{name}").decode("utf-8") for name in names if name in at_head}
    work = {name: (REPO / name).read_bytes().decode("utf-8") for name in names}
    return base, work


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--self-test", action="store_true",
                        help="run the planted cases and exit")
    parser.add_argument("--dry-run", action="store_true",
                        help="report what would be dropped and change nothing")
    parser.add_argument("--summary", type=Path, metavar="FILE",
                        help="append a Markdown report to FILE")
    parser.add_argument("--github-output", type=Path, metavar="FILE",
                        help="append vetted, kept and dropped to FILE as step outputs")
    args = parser.parse_args()
    if args.self_test:
        return self_test()

    try:
        if python_too_old():
            raise VetError("needs Python 3.11 or later: older urllib does not follow 308 "
                           "redirects, so live sites would be dropped as dead")
        removed = load_removed()
        base, work = read_pages()
        probe = with_retry(fetch)
        if any(new_cards(base.get(page, ""), work[page]) for page in work):
            require_network(probe)
        out, findings, kept = vet(base, work, removed, probe)
    except VetError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2

    for finding in findings:
        print(f"DROP {finding.page}: {_plain(finding.href)} ({_plain(finding.title, 80)}): "
              f"{_plain(finding.reason, 300)}")
    print(f"{kept} new card(s) kept, {len(findings)} dropped"
          + (" (dry run: nothing changed)." if args.dry_run else "."))
    if not args.dry_run:
        for page, text in out.items():
            if text != work[page]:
                (REPO / page).write_bytes(text.encode("utf-8"))
    if args.summary:
        with args.summary.open("a", encoding="utf-8") as handle:
            handle.write(summary_markdown(findings, kept))
    if args.github_output:
        with args.github_output.open("a", encoding="utf-8") as handle:
            handle.write(f"vetted=true\nkept={kept}\ndropped={len(findings)}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
