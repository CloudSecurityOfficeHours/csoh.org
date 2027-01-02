#!/usr/bin/env python3
"""Documentation consistency: the half of the weekly review a script can decide.

Much of what a documentation review finds is mechanical: a visible date
disagreeing with the page's own JSON-LD, a social card pointing at a file that
does not exist, a count in prose that content drift left behind. A model
rediscovering those every week costs tokens, phrases the same defect
differently each time, and buries the findings that genuinely need a human.
So this script owns everything decidable, and the weekly model pass
(`.github/workflows/weekly-docs-review.yml`) is left with accuracy,
neutrality, member temperature, reading level and voice, the things no regex
can settle. `docs/EDITORIAL_STANDARDS.md` is the standard both halves check
against.

It reads every `.html` file outside the excluded directories and the authored
Markdown named by `DOC_GLOBS`, plus the two copies of security.txt. The only
thing `--fix` writes is a date inside a page's byline, the
`<p class="page-meta">` line.

Two classes of finding, and the distinction drives the exit code:

  FIXABLE   - wrong, and the correct value is derivable from something already
              in the repo. `--fix` rewrites it; `--check` fails CI so drift
              cannot accumulate.
  REPORT    - wrong or suspicious, but the correct value is not in the repo (a
              real authoring date, a missing image asset, whether a term earns
              its place). Never auto-applied, never fails CI. These flow into
              the weekly review pull request and wait for a human.

`--check` deliberately ignores REPORT findings. A gate that fails on something
CI cannot fix would block every push forever.

**This script never deletes.** It rewrites values in place and nothing else:
no file, section, card, or glossary entry is ever removed. Removal is a human
decision every time (`docs/EDITORIAL_STANDARDS.md` §7).

Who runs it:

  * validate-html.yml runs `--check` on every pull request, and on a push to
    main that changes a file the workflow reads.
  * weekly-docs-review.yml runs `--fix` in its `mechanical` job when a push to
    main changes this script, the review tools, the standard or that workflow
    file, and opens a pull request with whatever that fixed.
  * tools/docs_review.py, in the weekly run, calls `--fix` after each finding
    it applies, `--check` as one of its site gates, and `--report` to copy the
    REPORT findings into the pull request's description.

Usage:
    python3 tools/check_docs_consistency.py                  # list findings
    python3 tools/check_docs_consistency.py --check          # CI gate
    python3 tools/check_docs_consistency.py --fix            # apply
    python3 tools/check_docs_consistency.py --report r.md    # markdown report
    python3 tools/check_docs_consistency.py --report -       # print it
    python3 tools/check_docs_consistency.py --self-test      # planted cases for the January 1 rule

Exit code: 0 when no FIXABLE finding remains; 1 from --check when any does.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import functools
import json
import os
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sync_counts import CATEGORY_ALIASES, canonical_counts, display_values  # noqa: E402

REPO = Path(__file__).resolve().parent.parent

# Same exclusion set as check_jsonld.py: build output, vendored code, and any
# dot-directory (.git, .claude worktrees) which holds stale copies of pages.
EXCLUDE_DIRS = {"dist", "vendor", "node_modules", "__pycache__", "seo-audits"}

# Markdown that is authored prose rather than generated output.
DOC_GLOBS = ("*.md", "tools/*.md", "docs/*.md")

# datePublished on an Article is the date the write-up was authored, not the
# date of the incident it describes (docs/EDITORIAL_STANDARDS.md section 5).
# For the breach series that is the date the page was first committed
# (`git log --follow --diff-filter=A`); the incident date belongs in the page
# text. A January 1 datePublished is a page where nobody filled the template in,
# unless the page really was first committed that day.

# ---------------------------------------------------------------- known exceptions
#
# Recorded decisions, in the style of check_glossary_coverage.py's UNREACHABLE:
# a false positive that is silently skipped will be rediscovered by the next
# person to read the code, but one listed with a reason is an argument you can
# disagree with.

# Count phrases that look like a site inventory claim but are not.
COUNT_EXCEPTIONS = {
    # RSA Conference's exhibitor hall, not our vendor landscape.
    ("conferences.html", "600"): "RSA exhibitor count, not a CSOH inventory number",
    # "the 24 vendors that appear under more than one category" - describing how
    # the vendor count is computed, not claiming an inventory total. Prose
    # about a number and prose asserting one look identical to a regex, which
    # is why count findings are reported rather than auto-fixed.
    ("tools/DOCS_CONSISTENCY_README.md", "24"): "explains the dedupe, not a total",
    # "Marcello noting that 562 vendors were transacted in 2025" - a market
    # statistic a participant quoted in the session, not our vendor landscape.
    # A recap records what was said, so the number is not ours to correct, and
    # rewriting it to the site's vendor floor would falsify the record.
    ("meetings/2026-08-21.html", "562"): "a participant's market statistic in a recap, not a CSOH inventory count",
    # "GigaOm scored 27 vendors" in a news card and its JSON-LD copy. That is
    # the report's vendor count, not the site's vendor landscape. Rewriting it
    # to the site floor would falsify the blurb. The card is replaced on the
    # next news run; the exception stays so the same figure is not "fixed" if
    # it comes back.
    ("news.html", "27"): "a scored-vendor count inside a news blurb, not the CSOH vendor landscape",
    # "Unit 42 recaps its five most popular Insights blogs" is Palo Alto's
    # research team, not a CSOH meeting-recap inventory. The regex sees
    # "42 recaps" and would otherwise report news.html against the live
    # recap count. The card is replaced on the next news run; the exception
    # stays so the same vendor name is not "fixed" if it comes back.
    ("news.html", "42"): "Unit 42 recaps its Insights blogs, not a CSOH meeting-recap count",
}

# Where the deliberately unlinkable glossary headwords are recorded (the
# UNREACHABLE map in that file). No check here reads this path: check 8
# (check_glossary_orphans) leaves those headwords out another way, by skipping
# every entry that yields no lookup keys under PAGE_DENYLIST.
GLOSSARY_UNREACHABLE_SOURCE = REPO / "tools" / "check_glossary_coverage.py"


@dataclass
class Finding:
    kind: str
    path: str
    message: str
    fixable: bool
    detail: str = ""


@dataclass
class FileEdit:
    """One in-place rewrite. `new` is the whole file's text after it."""
    path: Path
    new: str
    notes: list[str] = field(default_factory=list)


# ------------------------------------------------------------------------ helpers

def _excluded(rel: Path) -> bool:
    return any(p in EXCLUDE_DIRS or p.startswith(".") for p in rel.parts)


def html_pages() -> list[Path]:
    out = []
    for p in REPO.rglob("*.html"):
        rel = p.relative_to(REPO)
        if not _excluded(rel):
            out.append(p)
    return sorted(out)


def doc_files() -> list[Path]:
    out: list[Path] = []
    for g in DOC_GLOBS:
        for p in REPO.glob(g):
            rel = p.relative_to(REPO)
            if not _excluded(rel):
                out.append(p)
    return sorted(set(out))


def rel(p: Path) -> str:
    return str(p.relative_to(REPO))


def strip_code(text: str) -> str:
    """Blank out <script>/<style> and fenced code so prose checks skip them.

    Replaced with same-length filler rather than deleted, so offsets computed
    against the result still point at the right place in the original.
    """
    def blank(m: re.Match) -> str:
        return "\x00" * len(m.group(0))
    text = re.sub(r"(?is)<(script|style)\b.*?</\1>", blank, text)
    text = re.sub(r"(?s)```.*?```", blank, text)
    return text


# JSON-LD dates
DATE_MODIFIED = re.compile(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})')
DATE_PUBLISHED = re.compile(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})')
LD_JSON = re.compile(
    r'<script type="application/ld\+json">(.*?)</script>',
    re.DOTALL,
)

# The page-meta byline is the ONLY visible date that makes a claim about the
# page itself. Body <time> elements are session and conference dates; matching
# those produces confident false positives on pages like conferences.html.
PAGE_META = re.compile(r'<p class="page-meta">(.*?)</p>', re.DOTALL)
META_TIME = re.compile(
    r'(<time datetime=")(\d{4}-\d{2}-\d{2})("[^>]*>\s*)'
    r'(Published|Last updated)(\s*<strong>)(\d{4}-\d{2}-\d{2})(</strong>)',
    re.IGNORECASE,
)


# ------------------------------------------------------------------- checks 1 - 3

def check_dates(path: Path, text: str) -> tuple[list[Finding], str]:
    """Date coherence within a single page.

    Three distinct defects, only two of them mechanical:

    1. `Last updated <date>` disagreeing with the page's own JSON-LD
       `dateModified`. One claim, two values, so one is wrong. dateModified is
       authoritative: the visible date is typically a stale copy of
       datePublished. FIXABLE.

    2. The `datetime` attribute disagreeing with the human-readable date beside
       it. Machines read one, people read the other. FIXABLE.

    3. `datePublished` after `dateModified`, which cannot be true. REPORT,
       because which of the two is wrong is not derivable.

    A page-meta reading `Published <date>` with a LATER dateModified is not a
    defect and is deliberately not flagged - an article published in July and
    edited in August is exactly that. Rewriting the label would be an
    editorial choice dressed as a correction.
    """
    findings: list[Finding] = []
    meta = PAGE_META.search(text)
    if not meta:
        return findings, text

    dm = DATE_MODIFIED.search(text)
    dp = DATE_PUBLISHED.search(text)
    block = meta.group(1)
    m = META_TIME.search(block)
    if not m:
        return findings, text

    attr, label, shown = m.group(2), m.group(4), m.group(6)
    new_block = block

    # 2. attribute vs visible text, resolved toward the attribute.
    if attr != shown:
        findings.append(Finding(
            "date-attr-text", rel(path),
            f"<time datetime=\"{attr}\"> but the visible text reads {shown}",
            fixable=True,
        ))
        new_block = new_block.replace(m.group(0), m.group(0)[: m.start(6) - m.start(0)]
                                      + attr + m.group(7), 1)
        m = META_TIME.search(new_block) or m
        attr = shown = attr

    # 1. "Last updated" vs dateModified.
    if label.lower() == "last updated" and dm and attr != dm.group(1):
        findings.append(Finding(
            "date-visible-vs-jsonld", rel(path),
            f"visible \"Last updated {attr}\" but JSON-LD dateModified is {dm.group(1)}",
            fixable=True,
            detail="dateModified is authoritative; the visible date is stale.",
        ))
        fixed = META_TIME.sub(
            lambda mm: (mm.group(1) + dm.group(1) + mm.group(3) + mm.group(4)
                        + mm.group(5) + dm.group(1) + mm.group(7)),
            new_block, count=1,
        )
        new_block = fixed

    # 3. published after modified.
    if dp and dm and dp.group(1) > dm.group(1):
        findings.append(Finding(
            "date-incoherent", rel(path),
            f"datePublished {dp.group(1)} is after dateModified {dm.group(1)}",
            fixable=False,
        ))

    if new_block != block:
        text = text.replace(meta.group(0), meta.group(0).replace(block, new_block, 1), 1)
    return findings, text


def _jsonld_nodes(text: str) -> list[dict]:
    """Top-level JSON-LD objects on a page, including @graph members.

    Nested items (news.html's hasPart NewsArticle dates, ItemList entries)
    are not the page's own datePublished.
    """
    nodes: list[dict] = []
    for m in LD_JSON.finditer(text):
        try:
            data = json.loads(m.group(1))
        except json.JSONDecodeError:
            continue
        stack = data if isinstance(data, list) else [data]
        for item in stack:
            if not isinstance(item, dict):
                continue
            graph = item.get("@graph")
            if isinstance(graph, list):
                nodes.extend(n for n in graph if isinstance(n, dict))
            else:
                nodes.append(item)
    return nodes


def page_date_published(text: str) -> str | None:
    """The page's own datePublished (YYYY-MM-DD), or None."""
    for node in _jsonld_nodes(text):
        dp = node.get("datePublished")
        if isinstance(dp, str) and len(dp) >= 10:
            return dp[:10]
    return None


@functools.lru_cache(maxsize=None)
def first_commit_days(repo: Path) -> dict[str, str]:
    """The day each page was first committed, keyed by its path in `repo`.

    Empty when git cannot say. A shallow clone is such a case: it shows every
    file as added by its oldest commit, a plausible wrong answer.
    """
    def git(*args: str) -> str:
        r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
        return r.stdout if r.returncode == 0 else ""

    if git("rev-parse", "--is-shallow-repository").strip() != "false":
        return {}
    days: dict[str, str] = {}
    day = ""
    for line in git("-c", "core.quotePath=false", "log", "--diff-filter=A", "--no-renames",
                    "--date=short", "--format=@%ad", "--name-only", "--", "*.html").splitlines():
        if line.startswith("@"):
            day = line[1:]
        elif line:
            days[line] = day    # newest first, so the oldest commit is the one that stays
    return days


def check_placeholder_dates(path: Path, text: str) -> list[Finding]:
    """January 1 datePublished: the template nobody filled in.

    REPORT only, and not at all for a page first committed on that January 1.
    The right value is the page's first-commit date (see the note above). Its last-commit date is no use: site-wide SRI and chrome sweeps
    touch every file, so every page shares it.

    Reads the page-level JSON-LD date, not the first datePublished in the
    file. news.html has no page datePublished; its first match is a news
    article, which on January 1 is a real publication date.

    A recap under meetings/ is named for the Friday session. When that
    Friday is January 1, datePublished is the session date even if the
    page was first committed the next day.
    """
    dp = page_date_published(text)
    if not dp or not dp.endswith("-01-01"):
        return []
    if path.parent.name == "meetings" and path.stem == dp:
        return []
    if first_commit_days(REPO).get(rel(path)) == dp:
        return []
    return [Finding(
        "date-placeholder", rel(path),
        f"datePublished {dp} is a January 1 placeholder",
        fixable=False,
        detail="Use the date the page was first committed.",
    )]


# ----------------------------------------------------------------------- check 4

OG_IMAGE = re.compile(r'<meta\s+(?:property|name)="(og:image|twitter:image)"\s+content="([^"]+)"')


def check_social_cards(path: Path, text: str) -> list[Finding]:
    """og:image / twitter:image must resolve to a file that exists.

    A card that was never generated breaks the page's unfurl silently, because
    nothing else fetches the URL a meta tag advertises.

    REPORT, not fixable: the correct action is to run the generator that owns
    the card (`tools/generate_meeting_og_images.py` for a recap,
    `tools/generate_og_images.py` for any other page), and both need
    Playwright. Inventing a substitute image would hide the gap.
    """
    # og:image and twitter:image almost always name the same asset, so report
    # per missing FILE rather than per meta tag - otherwise every broken card
    # is counted twice and the total overstates the problem.
    missing: dict[str, set[str]] = {}
    for m in OG_IMAGE.finditer(text):
        prop, url = m.group(1), m.group(2)
        local = url.split("csoh.org/", 1)[-1].lstrip("/")
        if not local or local.startswith(("http://", "https://", "data:")):
            continue
        if not (REPO / local).exists():
            missing.setdefault(local, set()).add(prop)
    return [
        Finding(
            "og-asset-missing", rel(path),
            f"{' and '.join(sorted(props))} point at {local}, which does not exist"
            if len(props) > 1 else
            f"{next(iter(props))} points at {local}, which does not exist",
            fixable=False,
            detail="Regenerate the card (tools/generate_meeting_og_images.py "
                   "or tools/generate_og_images.py).",
        )
        for local, props in sorted(missing.items())
    ]


# ----------------------------------------------------------------------- check 5

# Prose inventory claims whose true value is derivable from the repo.
# "vendors" is derived by sync_counts.vendor_landscape(), which counts the
# `<li><strong>Name</strong>` entries inside vendor-landscape.html's category
# sections.
COUNT_SUBJECTS = {
    "vendors": "vendors_floor",
    "curated resources": "resources_floor",
    "curated cloud security resources": "resources_floor",
    "resources": "resources_floor",
    "meeting recaps": "meetings",
    "recaps": "meetings",
    "glossary terms": "glossary_terms_floor",
    "breach kill chains": "breaches",
    "conferences": "conferences",
}

COUNT_RE = re.compile(
    r"(\d{2,4})(\+?)\s+(?:curated\s+)?"
    r"(curated cloud security resources|curated resources|meeting recaps|glossary terms|"
    r"breach kill chains|conferences|resources|recaps|vendors)\b",
    re.IGNORECASE,
)


def count_key(path: Path, subject: str) -> str | None:
    """Which sync_counts key a prose count is claiming.

    A resources category page states that category's own card count in its
    descriptions ("N curated resources"). sync_counts owns those sentences
    through HTML_PAGE_PROSE_RULES, under cat_<alias>, because a marker comment
    cannot sit inside a content attribute. The site-wide resources floor is a
    different number, so comparing a category total to it reports a correct
    count as drift. Any other subject still uses COUNT_SUBJECTS.
    """
    name = path.name
    if (
        subject in ("resources", "curated resources")
        and name.startswith("resources-")
        and name.endswith(".html")
    ):
        cid = name[len("resources-"):-len(".html")]
        alias = CATEGORY_ALIASES.get(cid)
        if alias:
            return f"cat_{alias}"
    return COUNT_SUBJECTS.get(subject)


def check_counts(path: Path, text: str, disp: dict) -> list[Finding]:
    """Inventory numbers in prose that are FALSE, reported for a human.

    Two deliberate narrowings.

    **Only disagreement, never "correct but unmarked."** Many pages carry a
    "browse all N recaps" line, and every one is generated by
    inject_session_blocks.py from the real total. Flagging them as unwrapped
    would fight a generator that is already keeping them right.

    **Only claims that are false.** "N+" is a floor, so "300+ glossary terms"
    with 317 live is true. Rewriting a true floor toward the canonical value
    is a wrong edit.

    Report-only, deliberately. A number in prose carries context a regex cannot
    read: "N meeting recaps in img/og/meetings/" counts image FILES, not the
    recaps the subject phrase matches, and an auto-fix would write a confident
    falsehood. A human decides.
    """
    findings: list[Finding] = []
    for m in COUNT_RE.finditer(strip_code(text)):
        num, plus, subject = m.group(1), m.group(2), m.group(3).lower()
        if (rel(path), num) in COUNT_EXCEPTIONS:
            continue
        # "Unit 42 recaps ..." is a vendor name. COUNT_EXCEPTIONS covers the
        # current news.html card; this also skips the same phrase if it lands
        # on another page, without hiding a real "42 recaps" inventory claim.
        if num == "42" and subject == "recaps":
            prefix = strip_code(text)[max(0, m.start() - 5):m.start()]
            if prefix.endswith("Unit "):
                continue
        key = count_key(path, subject)
        truth = disp.get(key) if key else None
        if not truth:
            continue
        real = int(truth.rstrip("+"))
        claimed = int(num)
        false_claim = (claimed > real) if plus else (claimed != real)
        if not false_claim:
            continue
        if key.startswith("cat_"):
            detail = (
                "This is the category's own card count. sync_counts.py owns it "
                "through HTML_PAGE_PROSE_RULES. Do not replace it with the "
                "site-wide resources floor."
            )
        else:
            detail = (
                "Check what the sentence is actually counting before changing it, "
                f"then consider a <!--count:{key}--> marker so sync_counts.py "
                "owns it."
            )
        findings.append(Finding(
            "count-drift", rel(path),
            f"prose says \"{num}{plus} {subject}\" but the real count is {truth}",
            fixable=False,
            detail=detail,
        ))
    return findings


# ----------------------------------------------------------------------- check 6

# Em-dash characters and the HTML entities that render as one. A spaced
# hyphen is not a substitute (EDITORIAL_STANDARDS.md §5), so this check
# reports the sentence for a rewrite and never rewrites it.
_EM_DASH = re.compile(r"—|&mdash;|&#8212;|&#x2014;", re.IGNORECASE)


def check_em_dashes(path: Path, text: str) -> tuple[list[Finding], str]:
    """Em-dashes, per docs/EDITORIAL_STANDARDS.md §5.

    Reported, not rewritten. The right edit is a new sentence: a comma, a
    period, a colon, or parentheses. `--fix` must not insert a spaced hyphen.
    Script, style, and fenced code blocks are skipped: an em-dash in vendored
    JS or a code sample is not prose.
    """
    scan = strip_code(text)
    n = len(_EM_DASH.findall(scan))
    if not n:
        return [], text
    noun = "em-dash" if n == 1 else "em-dashes"
    return [Finding(
        "em-dash", rel(path),
        f"{n} {noun} in prose; rewrite the sentence with a comma, period, "
        "colon, or parentheses. Do not substitute a spaced hyphen.",
        fixable=False,
    )], text


# ----------------------------------------------------------------------- check 7

TOOL_REF = re.compile(r"\btools/([a-z0-9_]+\.py)\b")


def check_repo_doc_refs(path: Path, text: str) -> list[Finding]:
    """A Markdown doc naming a `tools/*.py` script that does not exist.

    It runs on every file in `doc_files()`. Cheap, and it catches the
    documentation half of a rename: the half that breaks no other check, so
    nothing else would report it.
    """
    out = []
    for m in sorted(set(TOOL_REF.findall(text))):
        if not (REPO / "tools" / m).exists():
            out.append(Finding(
                "dead-tool-ref", rel(path),
                f"references tools/{m}, which does not exist",
                fixable=False,
            ))
    return out


# ----------------------------------------------------------------------- check 8

def _linkable_prose(html: str) -> str:
    """Page text with the zones crosslink_pages.py refuses to touch removed.

    An `<a>` cannot contain another `<a>` (invalid HTML), and the linker also
    skips headings, code, and pre. Comparing against raw text instead reports
    terms that are already spoken for: CALDERA appears on cloud-pentesting.html
    only as the anchor text of a link to apache/caldera, and ISO/IEC 27001
    appears on compliance-frameworks.html only inside an `<h2>` and a table-of-
    contents anchor. Neither can ever gain a glossary link, so neither is an
    orphan worth anyone's time.
    """
    html = re.sub(r"(?is)<(script|style|code|pre|title|button)\b.*?</\1>", " ", html)
    html = re.sub(r"(?is)<h[1-6]\b[^>]*>.*?</h[1-6]>", " ", html)
    html = re.sub(r"(?is)<a\b[^>]*>.*?</a>", " ", html)
    return re.sub(r"<[^>]+>", " ", html)


def check_glossary_orphans(pages: list[Path]) -> list[Finding]:
    """Glossary entries whose headword sits in linkable prose but is not linked.

    The useful signal is narrow. "No inbound link" alone is mostly noise:

      * Some headwords (container, drift, subnet) yield no keys under
        PAGE_DENYLIST, the list in glossary_terms.py of ordinary English
        words that crosslink_pages.py deliberately never auto-links from a
        page. Unlinked is the correct state, as for the entries
        check_glossary_coverage.py lists in UNREACHABLE.
      * A headword that appears nowhere in site prose is not a defect. A
        glossary is a reference, not an index of what the site discusses.
      * A term that appears only inside anchors or headings can never gain a
        link. And a `\\b` before a term alone would match CWE inside "CWEE"
        and IOA inside "IOActive".

    So: match on both boundaries, ignore what the linker cannot touch, and
    report only terms that could gain a link and have not. REPORT, firmly - an
    orphan is never evidence a term should be cut (EDITORIAL_STANDARDS.md §7).
    """
    glossary = REPO / "glossary.html"
    if not glossary.exists():
        return []
    html = glossary.read_text(encoding="utf-8")

    try:
        from glossary_terms import PAGE_DENYLIST, derive_keys, key_regex
    except ImportError:  # pragma: no cover - the parser is a sibling module
        return []

    entries: dict[str, set[str]] = {}
    for m in re.finditer(r'<dt[^>]*\bid\s*=\s*["\'](term-[^"\']+)["\'][^>]*>(.*?)</dt>',
                         html, re.DOTALL):
        keys = derive_keys(m.group(2), PAGE_DENYLIST)
        if keys:  # no page keys means "never linkable from a page", by design
            entries[m.group(1)] = keys

    linked: set[str] = set()
    prose: list[str] = []
    for p in pages:
        text = p.read_text(encoding="utf-8", errors="replace")
        if p.name == "glossary.html":
            continue
        for m in re.finditer(r'href="[^"]*glossary\.html#(term-[^"#]+)"', text):
            linked.add(m.group(1))
        prose.append(_linkable_prose(text))
    corpus = "\n".join(prose)

    actionable = []
    for slug, keys in sorted(entries.items()):
        if slug in linked:
            continue
        for key in keys:
            if re.search(rf"(?<![A-Za-z0-9]){key_regex(key)}(?![A-Za-z0-9])", corpus):
                actionable.append((slug, key))
                break

    if not actionable:
        return []
    shown = ", ".join(f"{s.replace('term-', '')} (\"{k}\")" for s, k in actionable[:8])
    more = f" (+{len(actionable) - 8} more)" if len(actionable) > 8 else ""
    noun = "entry appears" if len(actionable) == 1 else "entries appear"
    return [Finding(
        "glossary-orphan", "glossary.html",
        f"{len(actionable)} {noun} in prose but not linked: {shown}{more}",
        fixable=False,
        detail="Re-running tools/crosslink_pages.py would link these, but it "
               "rewrites glossary links across ~144 pages - do it deliberately, "
               "not as a side effect. Never a deletion list.",
    )]


# ----------------------------------------------------------------------- check 9

SECURITY_TXT = (REPO / "security.txt", REPO / ".well-known" / "security.txt")
EXPIRES_RE = re.compile(r"(?mi)^Expires:\s*(\d{4}-\d{2}-\d{2})T")
# How far ahead of the Expires date the report starts asking for a review.
# The report is read weekly, so this leaves several chances to act.
SECURITY_TXT_WARN_DAYS = 60


def check_security_txt(today: _dt.date | None = None,
                       paths: tuple[Path, Path] = SECURITY_TXT) -> list[Finding]:
    """security.txt must be current, and its two copies must match.

    RFC 9116 makes `Expires` mandatory and tells a researcher to distrust the
    file once that date has passed, so an expired file is as good as no
    contact at all. The date is not extended automatically: moving it is a
    statement that someone checked the contact and policy lines still work.
    So every finding here is REPORT, never FIXABLE.

    The file is served at two URLs (/security.txt, and the canonical
    /.well-known/security.txt). They are two tracked files, and a reader may
    fetch either, so they have to be the same bytes.
    """
    today = today or _dt.date.today()
    root, well_known = paths
    name = rel(root) if root.is_relative_to(REPO) else root.name
    if not root.exists() or not well_known.exists():
        return [Finding("security-txt", name,
                        "security.txt or .well-known/security.txt is missing", fixable=False)]
    text = root.read_text(encoding="utf-8")
    out = []
    if text != well_known.read_text(encoding="utf-8"):
        out.append(Finding(
            "security-txt", name,
            "security.txt and .well-known/security.txt differ; they must be identical",
            fixable=False))
    m = EXPIRES_RE.search(text)
    if not m:
        out.append(Finding("security-txt", name,
                           "no readable `Expires:` line (RFC 9116 requires one)", fixable=False))
        return out
    expires = _dt.date.fromisoformat(m.group(1))
    days = (expires - today).days
    how = ("confirm the Contact and Policy lines still work, then set Expires "
           "to a date less than a year ahead in both copies")
    if days < 0:
        out.append(Finding("security-txt", name,
                           f"expired {-days} day(s) ago ({expires}); {how}", fixable=False))
    elif days <= SECURITY_TXT_WARN_DAYS:
        out.append(Finding("security-txt", name,
                           f"expires in {days} day(s) ({expires}); {how}", fixable=False))
    elif days > 366:
        out.append(Finding("security-txt", name,
                           f"Expires is {days} days ahead ({expires}); RFC 9116 recommends "
                           "less than a year, so the file is reviewed at least yearly",
                           fixable=False))
    return out


# --------------------------------------------------------------------------- main

def collect(apply: bool) -> tuple[list[Finding], list[FileEdit]]:
    disp = display_values(canonical_counts())
    findings: list[Finding] = []
    edits: list[FileEdit] = []

    pages = html_pages()
    docs = doc_files()

    for p in pages + docs:
        original = p.read_text(encoding="utf-8", errors="replace")
        text = original
        is_html = p.suffix == ".html"

        if is_html:
            f, text = check_dates(p, text)
            findings += f
            findings += check_placeholder_dates(p, text)
            findings += check_social_cards(p, text)
        else:
            findings += check_repo_doc_refs(p, text)

        findings += check_counts(p, text, disp)
        f, text = check_em_dashes(p, text)
        findings += f

        if text != original:
            edits.append(FileEdit(p, text))

    findings += check_glossary_orphans(pages)
    findings += check_security_txt()

    if apply:
        for e in edits:
            e.path.write_text(e.new, encoding="utf-8")

    return findings, edits


def render_report(findings: list[Finding]) -> str:
    fixable = [f for f in findings if f.fixable]
    report = [f for f in findings if not f.fixable]
    out = ["# Documentation consistency report", ""]
    out.append(f"{len(fixable)} mechanical, {len(report)} needing a human.")
    out.append("")
    if fixable:
        out += ["## Mechanical fixes applied by `--fix`", ""]
        for f in sorted(fixable, key=lambda x: (x.kind, x.path)):
            out.append(f"- **{f.path}**: {f.message}")
            if f.detail:
                out.append(f"  - {f.detail}")
        out.append("")
    if report:
        out += ["## Needs a human", "",
                "Not auto-applied. Nothing here is deleted by any tool.", ""]
        for f in sorted(report, key=lambda x: (x.kind, x.path)):
            out.append(f"- [ ] **{f.path}**: {f.message}")
            if f.detail:
                out.append(f"  - {f.detail}")
        out.append("")
    if not findings:
        out.append("No findings.")
    return "\n".join(out)


def self_test() -> int:
    """Planted cases for the January 1 rule, in a throwaway repository. Writes nothing here."""
    global REPO
    page = '<script type="application/ld+json">{"@type": "Article", "datePublished": "%s"}</script>'
    failures: list[str] = []
    real = REPO
    with tempfile.TemporaryDirectory() as tmp:
        full, shallow = Path(tmp) / "full", Path(tmp) / "shallow"
        full.mkdir()

        def git(*args: str, day: str = "2027-03-03") -> None:
            when = f"{day}T12:00:00-08:00"
            env = {**os.environ, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when,
                   "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.test", *args],
                           cwd=full, env=env, check=True, capture_output=True)

        def flagged(root: Path, name: str, day: str) -> bool:
            global REPO
            REPO = root
            try:
                return bool(check_placeholder_dates(root / name, page % day))
            finally:
                REPO = real

        git("init", "-q", "-b", "main")
        for name, day in (("new-year.html", "2027-01-01"), ("template.html", "2027-02-10"), ("last.html", "2027-01-01")):
            (full / name).write_text(page % "2027-01-01", encoding="utf-8")
            git("add", name, day=day)
            git("commit", "-q", "-m", name, day=day)
        (full / "meetings").mkdir()
        (full / "meetings" / "2027-01-01.html").write_text(page % "2027-01-01", encoding="utf-8")
        git("add", "meetings/2027-01-01.html", day="2027-01-02")
        git("commit", "-q", "-m", "recap", day="2027-01-02")
        git("clone", "-q", "--depth", "1", full.as_uri(), str(shallow))

        for root, name, day, want, what in (
            (full, "new-year.html", "2027-01-01", False, "a page first committed that January 1 is reported"),
            (full, "template.html", "2027-01-01", True, "a page first committed on another day is not reported"),
            (full, "new-year.html", "2026-01-01", True, "a January 1 of another year is not reported"),
            (full, "not-committed.html", "2027-01-01", True, "a page git does not know is not reported"),
            (full, "template.html", "2027-02-10", False, "an ordinary date is reported"),
            (full, "meetings/2027-01-01.html", "2027-01-01", False, "a January 1 recap published the next day is reported"),
            # A shallow clone shows every file as added by its oldest commit.
            (shallow, "template.html", "2027-01-01", True, "a shallow clone's made-up dates are believed"),
        ):
            if flagged(root, name, day) != want:
                failures.append(what)
    for f in failures:
        print(f"SELF-TEST FAILED: {f}", file=sys.stderr)
    if not failures:
        print("self-test OK")
    return 1 if failures else 0


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Mechanical documentation consistency checks. Never deletes.")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true",
                      help="report and exit 1 if any FIXABLE finding remains (CI gate)")
    mode.add_argument("--fix", action="store_true",
                      help="apply every mechanical fix in place")
    mode.add_argument("--self-test", action="store_true",
                      help="run the planted cases and exit; changes nothing")
    ap.add_argument("--report", metavar="FILE",
                    help="write a markdown report (use - for stdout)")
    args = ap.parse_args()
    if args.self_test:
        return self_test()

    findings, edits = collect(apply=args.fix)
    fixable = [f for f in findings if f.fixable]
    human = [f for f in findings if not f.fixable]

    if args.report:
        text = render_report(findings)
        if args.report == "-":
            print(text)
        else:
            Path(args.report).write_text(text, encoding="utf-8")
            print(f"Wrote {args.report}")

    if args.fix:
        print(f"Applied {len(fixable)} mechanical fix(es) across {len(edits)} file(s).")
        for e in edits:
            print(f"  {rel(e.path)}")
    elif not args.report:
        for f in sorted(findings, key=lambda x: (not x.fixable, x.kind, x.path)):
            tag = "FIX " if f.fixable else "HUMAN"
            print(f"  [{tag}] {f.path}: {f.message}")

    print(f"\n{len(fixable)} mechanical, {len(human)} needing a human.")

    if args.check and fixable:
        print("\nRun `python3 tools/check_docs_consistency.py --fix` to apply the "
              "mechanical fixes. The rest are reported, never auto-applied.",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
