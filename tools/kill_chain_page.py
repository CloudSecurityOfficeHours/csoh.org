#!/usr/bin/env python3
"""
Read one technical kill chain page into a dictionary.

A kill chain is one breach told step by step, at breaches/<slug>.html. This
module turns that page into plain data: the title, the summary, the headline
figures, every step with its ATT&CK IDs and detail lines, the defenses and
the sources. tools/build_kill_chain_json.py adds what a page does not hold
and writes kill-chains.json.

The page is the text of record, so nothing here interprets it. Text comes out
as the page shows it with the tags removed, entities decoded and runs of
whitespace collapsed; paragraphs are joined with a blank line. A part the
page must have and does not raises PageError, which names the page, so a
missing part is reported and never written out as an empty value.

Text in a place this module does not read raises PageError too: a paragraph
with no class inside a step, a note between two steps, a second source box.
Without that, an edit could change what a reader of the page sees and leave
the data as it was, and the check that compares the two would still pass.
The parts of a page that are not the chain are named in FURNITURE.

    python3 tools/kill_chain_page.py --self-test  # planted controls
    python3 tools/kill_chain_page.py --all        # parse every page, print totals

`--self-test` runs in validate-html.yml. `--all` is for a person: its totals
are how to see that a change to the parser did not drop steps or sources.

Standard library only. This file writes nothing.
"""

from __future__ import annotations

import argparse
import html as html_lib
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

REPO = Path(__file__).resolve().parent.parent
SITE = "https://csoh.org/"

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
MAIN_RE = re.compile(r"<main\b.*?</main>", re.DOTALL)
JSONLD_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.DOTALL)
TECHNIQUE_RE = re.compile(r"^https://attack\.mitre\.org/techniques/(T\d{4})(?:/(\d{3}))?/?$")
CAMPAIGN_RE = re.compile(r"^https://attack\.mitre\.org/campaigns/(C\d{4})/?$")
# A campaign tag reads "Campaign C0057 - 3CX Supply Chain Attack".
CAMPAIGN_TEXT_RE = re.compile(r"^(?:Campaign\s+)?(C\d{4})\s+-\s+(\S.*)$")
# A phase label, a source title and a box heading open with an emoji and a
# space. The text starts at the first letter, digit or opening bracket.
LEADING_SYMBOLS_RE = re.compile(r"^[^\w(\[]+")
TRAILING_ARROW_RE = re.compile(r"\s*[\u2197\u2192]\s*$")
DEFENSES_HEADING = "How to Defend"
SOURCES_HEADING = "Primary Sources"
# Parts of a page that are not the chain: the link to the other reading
# level, the attack map (a copy of the beginner page's), the find field, the
# links to the neighbouring chains and the invitation to contribute.
FURNITURE = ("reading-level", "plain-section", "page-finder", "incident-pager", "contribute-cta")
# A note in the page header with no heading of its own. It is read as a note.
HEADER_NOTES = ("mitnick-note",)
# The information sign such a note opens with. Unicode classes it as a letter,
# so LEADING_SYMBOLS_RE does not remove it.
NOTE_MARK_RE = re.compile(r"^[\u2139\ufe0f\s]+")


class PageError(Exception):
    """A page lacks a part every kill chain page has."""

    def __init__(self, slug: str, message: str):
        super().__init__(f"{slug}: {message}")
        self.slug = slug


def plain(fragment: str) -> str:
    """The text of an HTML fragment: tags removed, entities decoded, every
    run of whitespace one space."""
    return " ".join(html_lib.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


class Node:
    """One element of the page, with its children in document order. A child
    is a Node or a string of text."""

    __slots__ = ("tag", "attrs", "children")

    def __init__(self, tag: str, attrs: dict[str, str | None]):
        self.tag = tag
        self.attrs = attrs
        self.children: list[Node | str] = []

    def has(self, cls: str) -> bool:
        return cls in (self.attrs.get("class") or "").split()

    def walk(self):
        for child in self.children:
            if isinstance(child, Node):
                yield child
                yield from child.walk()

    def all(self, cls: str) -> list[Node]:
        return [node for node in self.walk() if node.has(cls)]

    def first(self, cls: str) -> Node | None:
        return next((node for node in self.walk() if node.has(cls)), None)

    def text(self) -> str:
        return _text(self.children)


def _raw(child: Node | str) -> str:
    if isinstance(child, str):
        return child
    return " " if child.tag == "br" else "".join(_raw(c) for c in child.children)


def _text(children: list[Node | str]) -> str:
    return " ".join("".join(_raw(c) for c in children).split())


class _Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", {})
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag, dict(attrs))
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1].children.append(Node(tag, dict(attrs)))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def tree(html: str, slug: str) -> Node:
    """The <main> element of a page as a tree of Nodes."""
    main = MAIN_RE.search(html)
    if not main:
        raise PageError(slug, "no <main> element")
    builder = _Builder()
    builder.feed(main.group(0))
    builder.close()
    return builder.root


def split_lead(node: Node, tag: str, cls: str | None = None) -> tuple[str | None, str]:
    """The text of the element that opens `node`, when it is a `tag` (with
    class `cls`), and the text after it. (None, all the text) otherwise."""
    kids = [c for c in node.children if not (isinstance(c, str) and not c.strip())]
    if kids and isinstance(kids[0], Node) and kids[0].tag == tag and (cls is None or kids[0].has(cls)):
        return kids[0].text(), _text(kids[1:])
    return None, _text(kids)


def _heading(text: str) -> str:
    return TRAILING_ARROW_RE.sub("", LEADING_SYMBOLS_RE.sub("", text)).strip()


def _has(*classes: str):
    return lambda node: any(node.has(cls) for cls in classes)


def _unread(node: Node, read):
    """Each run of text under `node` that sits outside every element `read`
    accepts."""
    for child in node.children:
        if isinstance(child, str):
            if child.strip():
                yield " ".join(child.split())
        elif not read(child):
            yield from _unread(child, read)


def _refuse_unread(slug: str, where: str, node: Node, read) -> None:
    stray = next(_unread(node, read), None)
    if stray is not None:
        raise PageError(slug, f"text {where} that this tool does not read: {stray[:70]!r}. "
                              "Move it into a part the tool reads, or teach tools/kill_chain_page.py the new part")


def _one(slug: str, nodes: list[Node], what: str) -> Node:
    if len(nodes) != 1:
        raise PageError(slug, f"{len(nodes)} {what} where there must be one")
    return nodes[0]


def _links(node: Node, cls: str, page_url: str) -> list[dict]:
    return [{"title": a.text(), "url": urljoin(page_url, a.attrs.get("href") or "")}
            for a in node.all(cls) if a.tag == "a"]


def _published(html: str, slug: str) -> str:
    for block in JSONLD_RE.findall(html):
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        for item in data if isinstance(data, list) else [data]:
            date = str(item.get("datePublished", ""))[:10] if isinstance(item, dict) else ""
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
                return date
    raise PageError(slug, "no datePublished in the page's JSON-LD")


def _step(step: Node, phase: str | None, slug: str) -> dict:
    num = step.first("step-num")
    num_text = num.text() if num else ""
    if not num_text.isdigit():
        raise PageError(slug, f"a .step-num that is not a number: {num_text!r}")
    number = int(num_text)
    title = step.first("step-title")
    if title is None or not title.text():
        raise PageError(slug, f"step {number} has no .step-title")
    if phase is None:
        raise PageError(slug, f"step {number} comes before any .phase-lbl, so it has no phase")
    techniques: list[str] = []
    campaigns: list[dict] = []
    for tag in step.all("mt"):
        href = tag.attrs.get("href") or ""
        technique, campaign = TECHNIQUE_RE.match(href), CAMPAIGN_RE.match(href)
        if technique:
            found = technique.group(1) + (f".{technique.group(2)}" if technique.group(2) else "")
            if not tag.text().startswith(f"{found} - "):
                raise PageError(slug, f"step {number} has a tag that links to {found} and reads {tag.text()!r}; "
                                      f"its text must open '{found} - '")
            if found not in techniques:
                techniques.append(found)
        elif campaign:
            named = CAMPAIGN_TEXT_RE.match(tag.text())
            if not named or named.group(1) != campaign.group(1):
                raise PageError(slug, f"step {number} has a campaign tag whose text is not "
                                      f"'Campaign {campaign.group(1)} - Name': {tag.text()!r}")
            if campaign.group(1) not in [c["id"] for c in campaigns]:
                campaigns.append({"id": campaign.group(1), "name": named.group(2).strip()})
        else:
            raise PageError(slug, f"step {number} has an ATT&CK tag that links to neither a technique nor a campaign: {href!r}")
    codes = step.all("step-code")
    if len(codes) > 1:
        raise PageError(slug, f"step {number} has {len(codes)} .step-code boxes; this tool reads one")
    _refuse_unread(slug, f"in step {number}", step, _has("step-num", "step-title", "mt", "step-desc", "step-code", "stag"))
    details = []
    code = codes[0] if codes else None
    line: list[Node | str] = []
    for child in [*(code.children if code else []), Node("br", {})]:
        if not (isinstance(child, Node) and child.tag == "br"):
            line.append(child)
            continue
        holder = Node("#line", {})
        holder.children, line = line, []
        label, value = split_lead(holder, "span", "hl")
        if label is not None and label.endswith(":"):
            details.append({"label": label[:-1].rstrip(), "value": value})
        elif holder.text():
            details.append({"label": None, "value": holder.text()})
    return {
        "number": number,
        "phase": phase,
        "title": title.text(),
        "description": "\n\n".join(p.text() for p in step.all("step-desc")),
        "techniques": techniques,
        "campaigns": campaigns,
        "details": details,
        "tags": [tag.text() for tag in step.all("stag")],
    }


def _deck(root: Node, attribute: str, page_url: str, slug: str) -> dict | None:
    holders = [node for node in root.walk() if attribute in node.attrs]
    if not holders:
        return None
    hrefs = [a.attrs.get("href") or "" for holder in holders for a in holder.walk() if a.tag == "a"]
    deck = {}
    for key, ending, what in (("slides_pdf", "/export/pdf", "the slides PDF"),
                              ("slides_with_notes_pdf", "-slides-with-notes.pdf", "the PDF with speaker notes"),
                              ("editable_copy", "/copy", "an editable copy")):
        href = next((h for h in hrefs if h.endswith(ending)), None)
        if href is None:
            raise PageError(slug, f"the deck paragraph ({attribute}) has no link to {what}")
        deck[key] = urljoin(page_url, href)
    return deck


def parse_deck(html: str, attribute: str, page_url: str, slug: str) -> dict | None:
    """The three deck links in the paragraph that carries `attribute`
    (data-breach-deck on a technical page, data-beginner-deck on a beginner
    page), or None when the page has no such paragraph."""
    return _deck(tree(html, slug), attribute, page_url, slug)


def parse_page(html: str, slug: str) -> dict:
    """The chain on one technical page. See the module docstring."""
    root = tree(html, slug)
    page_url = f"{SITE}breaches/{slug}.html"

    def need(node: Node | None, what: str) -> Node:
        if node is None or not node.text():
            raise PageError(slug, f"no {what}")
        return node

    meta = need(root.first("inc-meta"), ".inc-meta line")
    summary = [p.text() for p in root.all("inc-summary") if p.text()]
    if not summary:
        raise PageError(slug, "no .inc-summary paragraph")

    stats = []
    for stat in root.all("inc-stat"):
        lead, rest = split_lead(stat, "strong")
        if lead is None:
            raise PageError(slug, f"an .inc-stat with no leading <strong>: {stat.text()!r}")
        stats.append({"text": stat.text(), "lead": re.sub(r"\s*:$", "", lead), "rest": re.sub(r"^:\s*", "", rest)})

    steps, phase = [], None
    for node in root.walk():
        if node.has("phase-lbl"):
            phase = _heading(node.text())
        elif node.has("kc-step"):
            steps.append(_step(node, phase, slug))
    if not steps:
        raise PageError(slug, "no steps (.kc-step)")

    defenses, defended = [], False
    notes = [{"title": None, "text": NOTE_MARK_RE.sub("", note.text())}
             for note in root.walk() if any(note.has(cls) for cls in HEADER_NOTES) and note.text()]
    for box in root.all("def-box"):
        heading = _heading(next((c.text() for c in box.children if isinstance(c, Node) and c.tag == "h3"), ""))
        if DEFENSES_HEADING in heading:
            defended = True
            for item in box.all("def-item"):
                lead, rest = split_lead(item, "strong")
                defenses.append({"title": re.sub(r"[.:]$", "", lead) if lead is not None else None, "text": rest})
            _refuse_unread(slug, "in the defenses box", box, lambda n: n.tag == "h3" or n.has("def-item"))
        else:
            notes.append({"title": heading, "text": "\n\n".join(p.text() for p in box.walk() if p.tag == "p")})
            _refuse_unread(slug, f"in the box headed {heading!r}", box, lambda n: n.tag in ("h3", "p"))
    if not defended:
        raise PageError(slug, f"no box headed '{DEFENSES_HEADING} ...'")

    source_boxes = []
    for box in root.all("src-box"):
        heading = next((c.text() for c in box.children if isinstance(c, Node) and c.tag == "h4"), "")
        if heading == SOURCES_HEADING and not box.has("defense-topics-box"):
            source_boxes.append(box)
        elif not box.has("defense-topics-box"):
            raise PageError(slug, f"a source box headed {heading!r}; this tool reads '{SOURCES_HEADING}' and the defense topics box")
        _refuse_unread(slug, f"in the box headed {heading!r}", box, lambda n: n.tag == "h4" or n.has("src-link"))
    if not source_boxes:
        raise PageError(slug, f"no box headed '{SOURCES_HEADING}'")
    # Every link in the box is kept, two to one address included. A link in
    # the header is added only when the box does not already hold its address.
    sources = _links(_one(slug, source_boxes, f"boxes headed '{SOURCES_HEADING}'"), "src-link", page_url)
    listed = {source["url"] for source in sources}
    for link in _links(root, "pm-link", page_url):
        if link["url"] not in listed:
            listed.add(link["url"])
            sources.append({"title": _heading(link["title"]), "url": link["url"]})

    chain = {
        "title": need(root.first("inc-title"), ".inc-title heading").text(),
        "period": need(meta.first("inc-year"), ".inc-year in .inc-meta").text(),
        "severity": need(meta.first("sev-badge"), ".sev-badge in .inc-meta").text(),
        "providers": [tag.text() for tag in meta.all("prov-tag")],
        "summary": "\n\n".join(summary),
        "stats": stats,
        "published": _published(html, slug),
        "steps": steps,
        "defenses": defenses,
        "notes": notes,
        "sources": sources,
        "topics": _links(need(root.first("defense-topics-box"), "Related defense topics box"), "src-link", page_url),
        "deck": _deck(root, "data-breach-deck", page_url, slug),
    }

    # Last, so that a missing part is reported as missing and not as stray text.
    header = _one(slug, root.all("inc-header"), ".inc-header blocks")
    _refuse_unread(slug, "in the header line (.inc-meta)", meta, _has("inc-year", "sev-badge", "prov-tag"))
    _refuse_unread(slug, "in the page header", header,
                   lambda n: _has("inc-meta", "inc-title", "inc-summary", "inc-stat", "pm-link", "reading-level", *HEADER_NOTES)(n)
                   or "data-breach-deck" in n.attrs)
    _refuse_unread(slug, "between the chain's steps", _one(slug, root.all("kill-chain"), ".kill-chain blocks"),
                   _has("phase-lbl", "kc-step", "def-box", "src-box"))
    _refuse_unread(slug, "outside the page's header and chain", root,
                   _has("inc-header", "kill-chain", "phase-lbl", "kc-step", "def-box", "src-box", *FURNITURE))
    return chain


# --- self-test --------------------------------------------------------------

FIXTURE = """<!DOCTYPE html><html><head>
<script type="application/ld+json">{"@type": "BreadcrumbList"}</script>
<script type="application/ld+json">{"@type": "NewsArticle", "datePublished": "2026-04-30T08:00:00Z", "dateModified": "2026-12-28"}</script>
</head><body><nav><a class="src-link" href="https://example.com/not-in-main">Chrome</a></nav>
<main class="kc-main kc-page" id="main-content">
<div class="incident-panel active" role="article" id="example">
<div class="inc-header">
  <div class="inc-meta">
    <span class="inc-year">March-July 2019</span>
    <span class="sev-badge sev-critical">Critical</span>
    <span class="prov-tag prov-aws">AWS</span>
    <span class="prov-tag prov-tag--green">npm</span>
  </div>
  <h2 class="inc-title">Example Co - <span class="no-glossary">SSRF</span> &rarr; <a class="glossary-link" href="../glossary.html#term-iam-role">IAM Role</a> &rarr; S3 Data   Exfiltration</h2>
  <p class="inc-summary">An engineer exploited a <a class="glossary-link" href="../glossary.html#term-waf">WAF</a>
     via request forgery.</p>
  <p class="inc-summary">A jury convicted her in June&nbsp;2022.</p>
  <div class="inc-stats">
    <div class="inc-stat"><strong>106M</strong> people affected</div>
    <div class="inc-stat"><strong>117 days</strong> <a class="glossary-link" href="../glossary.html#term-dwell-time">dwell time</a></div>
    <div class="inc-stat"><strong><a class="glossary-link" href="../glossary.html#term-threat-actor">Threat actor</a>:</strong> A former employee</div>
    <div class="inc-stat"><strong>CVSS 9.8</strong>: remote, no sign-in</div>
    <div class="inc-stat"><strong>Not disclosed</strong></div>
  </div>
  <nav class="reading-level" aria-label="Reading level"><span class="reading-level-label">Reading level</span>
    <span class="reading-level-opts"><a class="reading-level-opt" href="beginner/example.html">Beginner</a></span>
    <span class="reading-level-hint">New here? The beginner version explains every term.</span></nav>
  <a class="pm-link" href="https://example.com/krebs" target="_blank" rel="noopener">&#128196; Krebs post-mortem &#8599;</a>
  <a class="pm-link" href="https://example.com/only-in-header" target="_blank" rel="noopener">&#128196; Vendor response &#8599;</a>
  <p class="u-mt-075" data-breach-deck><strong>Slides:</strong> download the PDF (<a href="https://docs.google.com/presentation/d/DECKID/export/pdf">slides only</a> or <a href="/slides/breaches/example-slides-with-notes.pdf" download>with speaker notes</a>) or <a href="https://docs.google.com/presentation/d/DECKID/copy">make your own editable copy</a>. Licensed <a href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a>.</p>
  <div class="mitnick-note">
    &#8505;&#65039; The site's founder was the administrator in this chain. Read the <a href="../kevin-mitnick.html">tribute</a>.
  </div>
</div>
<div class="page-finder"><label class="visually-hidden" for="find">Find on this page</label><p class="page-finder-status">&uarr;</p></div>
<section class="plain-section"><svg viewBox="0 0 10 10"><text class="pl-t">Attacker</text><path d="M0 0"/></svg></section>
<div class="kill-chain">
  <div class="phase-lbl ph-recon">&#128269; <a class="glossary-link" href="../glossary.html#term-reconnaissance">Reconnaissance</a></div>
  <div class="kc-step step-r">
    <div class="step-num">01</div>
    <div class="step-body">
      <div class="step-hdr">
        <div class="step-title">Scanning for apps vulnerable to <a class="glossary-link" href="../glossary.html#term-ssrf">SSRF</a></div>
        <a class="mt mt-ta" href="https://attack.mitre.org/techniques/T1595/" target="_blank" rel="noopener">T1595 - Active Scanning</a>
        <a class="mt mt-ca" href="https://attack.mitre.org/techniques/T1552/005/" target="_blank" rel="noopener">T1552.005 - Cloud Instance Metadata API</a>
        <a class="mt mt-ta" href="https://attack.mitre.org/techniques/T1595/" target="_blank" rel="noopener">T1595 - Active Scanning</a>
      </div>
      <p class="step-desc">She built a tool. See <a href="https://attack.mitre.org/techniques/T1190/">T1190</a> for the class.</p>
      <p class="step-desc">SSRF was not in the default rules.</p>
      <div class="step-code">
        <span class="hl">Target:</span> Public WAF on EC2<br>
        <span class="hl">Why it worked:</span> Rules &amp; defaults<br>
        GET /latest/meta-data/ HTTP/1.1<br>
        <span class="hl">curl</span> http://169.254.169.254/<br>
      </div>
      <div class="step-tags"><span class="stag">SSRF</span><span class="stag no-glossary">R&amp;D</span></div>
    </div>
  </div>
  <div class="kc-step step-o">
    <div class="step-num">02</div>
    <div class="step-body">
      <div class="step-hdr">
        <div class="step-title">A step the sources do not map</div>
      </div>
      <p class="step-desc">Nothing public says how.</p>
      <div class="step-code"></div>
      <div class="step-tags"></div>
    </div>
  </div>
  <div class="phase-lbl ph-impact">&#128165; Impact</div>
  <div class="kc-step step-p">
    <div class="step-num">03</div>
    <div class="step-body">
      <div class="step-hdr">
        <div class="step-title">Part of a tracked campaign</div>
        <a class="mt mt-ef" href="https://attack.mitre.org/campaigns/C0057/" target="_blank" rel="noopener">Campaign C0057 - 3CX Supply Chain Attack</a>
      </div>
      <p class="step-desc">One paragraph.</p>
      <div class="step-code"><span class="hl">Result:</span> Data copied out</div>
      <div class="step-tags"><span class="stag">S3</span></div>
    </div>
  </div>
  <div class="def-box">
    <h3>&#128737; How to Defend Against This Chain</h3>
    <div class="def-items">
      <div class="def-item"><strong>Enforce <a class="glossary-link" href="../glossary.html#term-imds">IMDSv2</a>.</strong> It needs a session token.</div>
      <div class="def-item">An item with no bold lead.</div>
    </div>
  </div>
  <div class="def-box">
    <h3>&#128279; A related tool, seen elsewhere</h3>
    <p class="step-desc">First paragraph of the note.</p>
    <p class="step-desc">Second paragraph.</p>
  </div>
  <div class="src-box">
    <h4>Primary Sources</h4>
    <div class="src-links">
      <a class="src-link" href="https://example.com/krebs" target="_blank" rel="noopener">KrebsOnSecurity</a>
      <a class="src-link" href="https://example.com/krebs" target="_blank" rel="noopener">Figure 1 in the same post</a>
      <a class="src-link" href="http://example.org/old" target="_blank" rel="noopener">An old report (PDF)</a>
      <a class="src-link" href="other-chain.html">A sibling chain</a>
    </div>
  </div>
</div>
<div class="src-box defense-topics-box">
  <h4>Related defense topics</h4>
  <div class="src-links">
    <a class="src-link" href="../iam.html">IAM &amp; cloud identity</a>
    <a class="src-link" href="../data-security.html">Cloud data security</a>
  </div>
</div>
<nav class="incident-pager" aria-label="More kill chains"><a href="other-chain.html">Next: Other chain</a></nav>
<div class="contribute-cta"><h3>Know a breach?</h3><p>Send it in.</p></div>
</div>
</main></body></html>
"""

# The same page before its deck is published: no deck paragraph at all.
FIXTURE_NO_DECK = re.sub(r'  <p class="u-mt-075" data-breach-deck>.*?</p>\n', "", FIXTURE, flags=re.DOTALL)

EXPECTED = {
    "title": "Example Co - SSRF \u2192 IAM Role \u2192 S3 Data Exfiltration",
    "period": "March-July 2019",
    "severity": "Critical",
    "providers": ["AWS", "npm"],
    "summary": "An engineer exploited a WAF via request forgery.\n\nA jury convicted her in June 2022.",
    "stats": [
        {"text": "106M people affected", "lead": "106M", "rest": "people affected"},
        {"text": "117 days dwell time", "lead": "117 days", "rest": "dwell time"},
        {"text": "Threat actor: A former employee", "lead": "Threat actor", "rest": "A former employee"},
        {"text": "CVSS 9.8: remote, no sign-in", "lead": "CVSS 9.8", "rest": "remote, no sign-in"},
        {"text": "Not disclosed", "lead": "Not disclosed", "rest": ""},
    ],
    "published": "2026-04-30",
    "steps": [
        {
            "number": 1,
            "phase": "Reconnaissance",
            "title": "Scanning for apps vulnerable to SSRF",
            "description": "She built a tool. See T1190 for the class.\n\nSSRF was not in the default rules.",
            "techniques": ["T1595", "T1552.005"],
            "campaigns": [],
            "details": [
                {"label": "Target", "value": "Public WAF on EC2"},
                {"label": "Why it worked", "value": "Rules & defaults"},
                {"label": None, "value": "GET /latest/meta-data/ HTTP/1.1"},
                {"label": None, "value": "curl http://169.254.169.254/"},
            ],
            "tags": ["SSRF", "R&D"],
        },
        {
            "number": 2,
            "phase": "Reconnaissance",
            "title": "A step the sources do not map",
            "description": "Nothing public says how.",
            "techniques": [],
            "campaigns": [],
            "details": [],
            "tags": [],
        },
        {
            "number": 3,
            "phase": "Impact",
            "title": "Part of a tracked campaign",
            "description": "One paragraph.",
            "techniques": [],
            "campaigns": [{"id": "C0057", "name": "3CX Supply Chain Attack"}],
            "details": [{"label": "Result", "value": "Data copied out"}],
            "tags": ["S3"],
        },
    ],
    "defenses": [
        {"title": "Enforce IMDSv2", "text": "It needs a session token."},
        {"title": None, "text": "An item with no bold lead."},
    ],
    "notes": [
        {"title": None, "text": "The site's founder was the administrator in this chain. Read the tribute."},
        {"title": "A related tool, seen elsewhere", "text": "First paragraph of the note.\n\nSecond paragraph."},
    ],
    "sources": [
        {"title": "KrebsOnSecurity", "url": "https://example.com/krebs"},
        {"title": "Figure 1 in the same post", "url": "https://example.com/krebs"},
        {"title": "An old report (PDF)", "url": "http://example.org/old"},
        {"title": "A sibling chain", "url": "https://csoh.org/breaches/other-chain.html"},
        {"title": "Vendor response", "url": "https://example.com/only-in-header"},
    ],
    "topics": [
        {"title": "IAM & cloud identity", "url": "https://csoh.org/iam.html"},
        {"title": "Cloud data security", "url": "https://csoh.org/data-security.html"},
    ],
    "deck": {
        "slides_pdf": "https://docs.google.com/presentation/d/DECKID/export/pdf",
        "slides_with_notes_pdf": "https://csoh.org/slides/breaches/example-slides-with-notes.pdf",
        "editable_copy": "https://docs.google.com/presentation/d/DECKID/copy",
    },
}

# (what is wrong, text to find in FIXTURE, its replacement, words the error must hold)
REFUSALS = [
    ("no title", '<h2 class="inc-title">', '<h2 class="other">', "inc-title"),
    ("a step with no title", '<div class="step-title">A step the sources do not map</div>', "", "step 2"),
    ("a step before any phase label",
     '<div class="phase-lbl ph-recon">&#128269; <a class="glossary-link" href="../glossary.html#term-reconnaissance">Reconnaissance</a></div>',
     "", "phase"),
    ("no summary", 'class="inc-summary"', 'class="other"', "inc-summary"),
    ("no publication date", '"datePublished": "2026-04-30T08:00:00Z", ', "", "datePublished"),
    ("a figure with no bold part", "<strong>106M</strong> people affected", "106M people affected", "inc-stat"),
    ("a step number that is not a number", '<div class="step-num">03</div>', '<div class="step-num">three</div>', "step-num"),
    ("a deck paragraph missing a link",
     '<a href="/slides/breaches/example-slides-with-notes.pdf" download>with speaker notes</a>', "with speaker notes", "deck"),
    ("no steps", '<div class="kc-step', '<div class="other', "no steps"),
    ("a campaign tag with no name", "Campaign C0057 - 3CX Supply Chain Attack", "Campaign C0057", "campaign"),
    ("a technique tag whose text names another ID than its link",
     ">T1552.005 - Cloud Instance Metadata API<", ">T1552.001 - Credentials In Files<", "T1552.005"),
    # Text in a place this tool does not read. Each must be refused, or an
    # edit to a page could change what a reader sees and leave the data as it was.
    ("a second code box in a step",
     '<div class="step-code"><span class="hl">Result:</span> Data copied out</div>',
     '<div class="step-code"><span class="hl">Result:</span> Data copied out</div><div class="step-code">A second box</div>',
     "step-code"),
    ("a paragraph in a step with no class", '<p class="step-desc">One paragraph.</p>',
     '<p class="step-desc">One paragraph.</p><p>A stray paragraph.</p>', "A stray paragraph"),
    ("a list in a step", '<p class="step-desc">One paragraph.</p>',
     '<p class="step-desc">One paragraph.</p><ul><li>A stray item</li></ul>', "A stray item"),
    ("a paragraph in the defenses box outside an item", '<div class="def-items">',
     '<p>A stray defense.</p><div class="def-items">', "A stray defense"),
    ("a list in a note box", '<p class="step-desc">Second paragraph.</p>',
     '<p class="step-desc">Second paragraph.</p><ul><li>A stray note item</li></ul>', "A stray note item"),
    ("a note between steps", '<div class="phase-lbl ph-impact">',
     '<p class="kc-note">A stray note.</p><div class="phase-lbl ph-impact">', "A stray note"),
    ("a second source box",
     '<div class="src-box defense-topics-box">',
     '<div class="src-box"><h4>Primary Sources</h4><a class="src-link" href="https://example.com/x">X</a></div>'
     '<div class="src-box defense-topics-box">', "Primary Sources"),
    ("a source box with a heading this tool does not know",
     '<div class="src-box defense-topics-box">',
     '<div class="src-box"><h4>Further reading</h4><a class="src-link" href="https://example.com/x">X</a></div>'
     '<div class="src-box defense-topics-box">', "Further reading"),
    ("text in the source box outside a link", '<div class="src-links">\n      <a class="src-link" href="https://example.com/krebs"',
     '<p>A stray source note.</p><div class="src-links">\n      <a class="src-link" href="https://example.com/krebs"', "A stray source note"),
    ("a correction note in the header", '<div class="inc-stats">',
     '<p class="correction">A stray correction.</p><div class="inc-stats">', "A stray correction"),
    ("text beside the year in the header line", '<span class="inc-year">March-July 2019</span>',
     '<span class="inc-year">March-July 2019</span> <span>Updated</span>', "Updated"),
    ("a paragraph outside the header and the chain", '<div class="page-finder">',
     '<p>A stray page note.</p><div class="page-finder">', "A stray page note"),
    ("a second header", '<div class="page-finder">',
     '<div class="inc-header"><p class="inc-summary">Another.</p></div><div class="page-finder">', "inc-header"),
]


def self_test() -> int:
    failures: list[str] = []
    try:
        got = parse_page(FIXTURE, "example")
    except Exception as exc:  # noqa: BLE001 - any failure here is a failed test
        got = None
        failures.append(f"the fixture page did not parse: {type(exc).__name__}: {exc}")
    if got is not None:
        for key in sorted(set(EXPECTED) | set(got)):
            if got.get(key) != EXPECTED.get(key):
                failures.append(f"{key}:\n      got  {json.dumps(got.get(key), ensure_ascii=False)}\n"
                                f"      want {json.dumps(EXPECTED.get(key), ensure_ascii=False)}")
    for what, find, replace, must_say in REFUSALS:
        assert find in FIXTURE, f"self-test plant for '{what}' found nothing to change"
        try:
            parse_page(FIXTURE.replace(find, replace), "example")
        except PageError as exc:
            if must_say not in str(exc) or not str(exc).startswith("example: "):
                failures.append(f"{what}: refused, but the message does not name the page and '{must_say}': {exc}")
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{what}: raised {type(exc).__name__}, not PageError: {exc}")
        else:
            failures.append(f"{what}: accepted")
    try:
        assert FIXTURE_NO_DECK != FIXTURE, "self-test plant for a page with no deck paragraph found nothing to remove"
        no_deck = parse_page(FIXTURE_NO_DECK, "example")
        if no_deck["deck"] is not None:
            failures.append("a page with no deck paragraph: deck is not None")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"a page with no deck paragraph: {type(exc).__name__}: {exc}")
    if plain(" a <b>b</b>\n&amp;&nbsp;c ") != "a b & c":
        failures.append(f"plain(): got {plain(' a <b>b</b> &amp;&nbsp;c ')!r}")
    if failures:
        print("kill_chain_page.py self-test FAILED:")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print(f"kill_chain_page.py self-test OK (1 page, {len(EXPECTED)} fields, {len(REFUSALS)} refusals)")
    return 0


def report_all(root: Path = REPO) -> int:
    """Parse every technical page and print what was found, so a change to
    the parser that drops steps or sources shows as a changed total."""
    totals: dict[str, int] = {}
    errors: list[str] = []
    pages = sorted((root / "breaches").glob("*.html"))
    for page in pages:
        try:
            chain = parse_page(page.read_text("utf-8"), page.stem)
        except PageError as exc:
            errors.append(str(exc))
            continue
        steps = chain["steps"]
        for key, count in (
                ("steps", len(steps)),
                ("steps with no technique", sum(not s["techniques"] for s in steps)),
                ("technique tags", sum(len(s["techniques"]) for s in steps)),
                ("campaign tags", sum(len(s["campaigns"]) for s in steps)),
                ("detail lines", sum(len(s["details"]) for s in steps)),
                ("detail lines with no label", sum(d["label"] is None for s in steps for d in s["details"])),
                ("steps with no description", sum(not s["description"] for s in steps)),
                ("step tags", sum(len(s["tags"]) for s in steps)),
                ("figures", len(chain["stats"])),
                ("figures with nothing after the bold part", sum(not f["rest"] for f in chain["stats"])),
                ("defenses", len(chain["defenses"])),
                ("defenses with no title", sum(d["title"] is None for d in chain["defenses"])),
                ("notes", len(chain["notes"])),
                ("sources", len(chain["sources"])),
                ("sources not https", sum(not s["url"].startswith("https://") for s in chain["sources"])),
                ("topics", len(chain["topics"])),
                ("pages with a deck", chain["deck"] is not None)):
            totals[key] = totals.get(key, 0) + int(count)
    print(f"{len(pages)} pages, {len(errors)} could not be read")
    for key, count in totals.items():
        print(f"  {count:6}  {key}")
    for error in errors:
        print(f"  - {error}")
    return 1 if errors or not pages else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].strip())
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--self-test", action="store_true", help="run the planted controls")
    mode.add_argument("--all", action="store_true", help="parse every page in breaches/ and print totals")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    return report_all()


if __name__ == "__main__":
    sys.exit(main())
