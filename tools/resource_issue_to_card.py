#!/usr/bin/env python3
"""
Turn one Resource Suggestion issue into a card on a category page.

resource-suggestion-pr.yml runs this when someone submits the Resource
Suggestion issue form, then opens a pull request from the page it changed.
The issue is text typed by anyone with a GitHub account, and the pull request
is opened by the csoh-ci App, which the Security Impact Review exempts. So
what this tool does with that text is the whole of the review it gets before
a person reads the pull request:

  - it reads the form's sections by their headings and nothing else,
  - it builds the card with submit_resource.py's template, which escapes
    every field,
  - it changes one category page, by adding one card,
  - and the pull request title and body it writes carry none of the
    submitter's free text except the cleaned resource name. The description
    is in the card, where the diff shows it.

It declines, with a fixed sentence for the issue, when the form cannot be read
or is incomplete, the category is "Not sure" and no --category was given, the
link is not a public http(s) address or is a link shortener, the link or the
name is already on a category page, the link matches
tools/removed_resources.json, check_url_safety.py blocks it, or it does not
answer a GET with a 2xx status. A declined issue stays open for a maintainer.

What it cannot see: whether the page is what the form says it is, and whether
it belongs in the catalog. A person decides both in the pull request.

The link checks are vet_new_resources.py's, including its control fetch: when
the network is at fault the run stops with an error rather than telling a
contributor that a good link is dead.

Usage:
    python3 tools/resource_issue_to_card.py --issue-json FILE
    python3 tools/resource_issue_to_card.py --self-test   # planted cases, no network

    --category SLUG        file the card under this category, whatever the form says
    --dry-run              report, and leave the page as it is
    --pr-body FILE         write the pull request body to FILE
    --comment FILE         write the issue comment for a declined form to FILE
    --summary FILE         append a Markdown report (the Actions job summary)
    --github-output FILE   append outcome, code, page, title and issue as step outputs

FILE for --issue-json is the issue as the GitHub REST API returns it
(`gh api repos/OWNER/REPO/issues/N`).

`outcome` is `card` (a page was changed), `declined` (a submission, and no
card: `code` says why) or `skip` (not a Resource Suggestion form). Exits 0 for
all three; non-zero when a page or the removed list could not be read, the
page's resource grid was not found, or the control fetch failed.

A real run needs Python 3.11 or later, as vet_new_resources.py does.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_url_safety import BLOCKLIST, URLSafetyChecker, is_shortener_domain  # noqa: E402
from commit_markers import ci_skip_marker  # noqa: E402
from generate_preview import is_public_web_url  # noqa: E402
from normalize_urls import strip_tracking_params  # noqa: E402
from submit_resource import create_resource_html, insert_card  # noqa: E402
from sync_counts import CATEGORY_META  # noqa: E402
from vet_new_resources import (CONTROL_URL, VetError, fetch, find_cards,  # noqa: E402
                               load_removed, python_too_old, removed_reason,
                               require_network, with_retry)

REPO = Path(__file__).resolve().parent.parent
FORM = REPO / ".github" / "ISSUE_TEMPLATE" / "resource_suggestion.yml"

# The form's field ids and the heading GitHub writes above each answer. The
# self-test reads the form and fails when a label there no longer matches.
HEADINGS = {
    "name": "Resource name",
    "url": "URL",
    "category": "Category",
    "description": "Why add this?",
    "tags": "Tags",
    "affiliation": "Are you affiliated with this resource?",
}

# The form's category dropdown, mapped to the category page's id. The form
# words two of them differently from the pages, so this is a table and not a
# lookup in CATEGORY_META.
FORM_CATEGORIES: dict[str, Optional[str]] = {
    "CTF Challenges & Vulnerable Environments": "ctf-challenges",
    "Hands-On Labs & Training Platforms": "labs-training",
    "Security Tools & Platforms": "security-tools",
    "Certifications & Professional Development": "certifications",
    "AI Security Resources": "ai-security",
    "Job Search Resources": "job-search",
    "Cloud Security Newsletters": "newsletters",
    "Cloud Security GitHub Projects": "github-projects",
    "Not sure": None,
}

# The form's tag checkboxes. A ticked label that is not here is ignored, so
# an issue written by hand cannot put an arbitrary tag on a card.
FORM_TAGS = (
    "AWS", "Azure", "GCP", "Kubernetes", "Multi-Cloud", "CTF", "Labs & Training",
    "Tool", "Certification", "Job Search", "AI Security", "Free", "Paid",
    "Open Source", "Penetration Testing", "Vulnerability Testing", "Cloud Scanning",
    "IAM", "DevSecOps", "Compliance", "Secrets Management",
)

# The form's affiliation dropdown, as the pull request body reports it.
AFFILIATION = {
    "No, I'm just a user/fan": "who says they are not affiliated with it",
    "Yes, I created or work on this": "who says they created it or work on it",
}

# Characters. A card is a title and a sentence or two; a longer answer is
# something a person should cut down, not something to print on a page.
LIMITS = {"name": 100, "url": 500, "description": 600}

# What GitHub writes for a field left empty.
NO_RESPONSE = "_No response_"

# The characters RFC 3986 allows in a URL. Whitespace, quotes, angle brackets
# and backticks are all outside it, which is what lets the link sit in the
# pull request body as an autolink.
_URL_RE = re.compile(r"https?://[A-Za-z0-9\-._~:/?#\[\]@!$&'()*+,;=%]+")
_HEADING_RE = re.compile(r"^###[ \t]+(.+?)[ \t]*$")
_CHECKED_RE = re.compile(r"^[ \t]*[-*][ \t]*\[[xX]\][ \t]*(.+?)[ \t]*$", re.M)
_LOGIN_RE = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})(?:\[bot\])?")

TAIL = ("No pull request was opened automatically. A maintainer will read this issue "
        "and add the card by hand if it fits.")

# One fixed sentence per reason a form is declined. `{page}` is one of the
# eight category page names; nothing the submitter typed goes into a comment.
DECLINES = {
    "not-sure": "The form's category is \"Not sure\", so there is no page to put the card on yet.",
    "missing-field": ("The form is missing its resource name, its link or its "
                      "\"Why add this?\" answer."),
    "ambiguous-form": ("One of the form's headings appears more than once in this issue, "
                       "so its answers could not be told apart reliably."),
    "too-long": (f"An answer is longer than a card holds. The limits are {LIMITS['name']} "
                 f"characters for the name, {LIMITS['url']} for the link and "
                 f"{LIMITS['description']} for the \"Why add this?\" answer."),
    "bad-url": "The link is not a public http or https web address.",
    "shortener": ("The link goes through a link shortener. The catalog links the address "
                  "a shortener leads to, never the short link."),
    "already-listed": ("This link, or a resource with this name, is already in the catalog "
                       "at https://csoh.org/{page}. If this is a correction to that card, "
                       "say so here."),
    "removed": "This resource was taken out of the catalog earlier, so it is not added back automatically.",
    "blocked": "The link did not pass the site's automatic link safety check.",
    "did-not-load": ("The link did not load for the automatic checker, which wants a "
                     "successful answer and gets refused by some sites that serve browsers."),
    "ci-skip-marker": ("The resource name contains text that GitHub reads as an instruction "
                       "to skip its checks, so it cannot go into a pull request title."),
}


class Decline(Exception):
    """A submission that gets no card. `code` is a key of DECLINES."""

    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(code)
        self.code = code
        self.detail = detail


@dataclass
class Submission:
    name: str
    url: str
    category: str
    description: str
    tags: list[str]
    affiliation: str
    category_overridden: bool = False
    tracking_removed: bool = False
    warnings: list[str] = field(default_factory=list)


@dataclass
class Result:
    outcome: str            # "card", "declined" or "skip"
    code: str = ""          # why, when declined
    detail: str = ""        # for the job log and summary, never for the issue
    page: str = ""
    html: str = ""          # the page with the card added
    title: str = ""
    pr_body: str = ""
    comment: str = ""


def clean(text: str) -> str:
    """`text` on one line: control characters become spaces, invisible ones go."""
    out = []
    for ch in unicodedata.normalize("NFC", text):
        kind = unicodedata.category(ch)
        if kind in ("Cc", "Zl", "Zp"):
            out.append(" ")
        elif kind not in ("Cf", "Cs", "Co", "Cn"):
            out.append(ch)
    return " ".join("".join(out).split())


def parse_form(body: str) -> Optional[dict[str, str]]:
    """The form's answers keyed by field id, or None when `body` is not this form.

    Only the form's own headings start a section; any other line, a `###`
    line included, is part of the answer above it. A heading that appears
    twice is refused: a free-text answer can hold a line that looks like one,
    and guessing which is the real field would let that answer replace it.
    """
    by_label = {label: key for key, label in HEADINGS.items()}
    sections: dict[str, list[str]] = {}
    current: Optional[list[str]] = None
    repeated = False
    for line in body.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        heading = _HEADING_RE.match(line)
        key = by_label.get(heading.group(1)) if heading else None
        if key is None:
            if current is not None:
                current.append(line)
            continue
        repeated = repeated or key in sections
        current = sections.setdefault(key, [])
    if "name" not in sections or "url" not in sections:
        return None
    if repeated:
        raise Decline("ambiguous-form")
    return {key: "\n".join(lines).strip() for key, lines in sections.items()}


def _answer(form: dict[str, str], key: str) -> str:
    value = clean(form.get(key, ""))
    return "" if value == NO_RESPONSE else value


def read_submission(form: dict[str, str], category: Optional[str] = None) -> Submission:
    """The cleaned submission, or Decline. `category` overrides the form's."""
    name, url, description = (_answer(form, key) for key in ("name", "url", "description"))
    if not name or not url or not description:
        raise Decline("missing-field")
    for key, value in (("name", name), ("url", url), ("description", description)):
        if len(value) > LIMITS[key]:
            raise Decline("too-long", key)
    stripped = strip_tracking_params(url)
    if not _URL_RE.fullmatch(stripped) or not is_public_web_url(stripped):
        raise Decline("bad-url")
    if is_shortener_domain(stripped):
        raise Decline("shortener")

    chosen = category or FORM_CATEGORIES.get(_answer(form, "category"))
    if chosen is None:
        raise Decline("not-sure")
    if chosen not in CATEGORY_META:
        raise VetError(f"unknown category {chosen!r}")

    ticked = {clean(label) for label in _CHECKED_RE.findall(form.get("tags", ""))}
    return Submission(
        name=name, url=stripped, category=chosen, description=description,
        tags=[tag for tag in FORM_TAGS if tag in ticked],
        affiliation=AFFILIATION.get(_answer(form, "affiliation"), ""),
        category_overridden=bool(category),
        tracking_removed=stripped != url,
    )


def link_key(url: str) -> str:
    """`url` reduced to what makes two links the same resource.

    Scheme, a leading "www.", a trailing slash, tracking parameters and the
    fragment do not; the host, the path and the rest of the query do.
    """
    parts = urlparse(strip_tracking_params(url))
    host = (parts.hostname or "").lower().rstrip(".")
    if host.startswith("www."):
        host = host[len("www."):]
    return host + parts.path.rstrip("/") + ("?" + parts.query if parts.query else "")


def already_listed(url: str, name: str, pages: dict[str, str]) -> Optional[str]:
    """The category page that already has this link or this title, or None."""
    key, title = link_key(url), name.casefold()
    for page in sorted(pages):
        for card in find_cards(pages[page]):
            if link_key(card.href) == key or (card.title and card.title.casefold() == title):
                return page
    return None


def _code(text: str, limit: int = 300) -> str:
    """`text` as a Markdown code span: printable ASCII, one line, no backticks."""
    text = "".join(ch if " " <= ch <= "~" and ch != "`" else " " for ch in text)
    text = " ".join(text.split())
    return "`" + (text if len(text) <= limit else text[:limit - 3] + "...") + "`"


def pr_text(number: int, login: str, sub: Submission, page: str) -> tuple[str, str]:
    """(title, body) of the pull request. The name is the only free text in either."""
    category_name = CATEGORY_META[sub.category][0]
    how = ("set by the maintainer who ran the workflow" if sub.category_overridden
           else "as the form chose it")
    who = f"@{login}" if _LOGIN_RE.fullmatch(login or "") else "an account whose name could not be read"
    lines = [
        f"Adds the resource suggested in #{number} to `{page}`.",
        "",
        f"- Name: {_code(sub.name)}",
        f"- Link: <{sub.url}>",
        f"- Category: {category_name} ({how})",
        f"- Suggested by {who}" + (f", {sub.affiliation}" if sub.affiliation else ""),
        "",
        "The card's description and tooltip are the submitter's own words, from the form's "
        "\"Why add this?\" answer, escaped and otherwise unedited. Edit them in this pull "
        "request before merging: `docs/EDITORIAL_STANDARDS.md` has the rules for card text.",
        "",
        "Checked before this pull request was opened:",
        "",
        "- the link is a public web address and answered with a 2xx status",
        "- neither the link nor the name is already on a category page",
        "- the link does not match `tools/removed_resources.json`",
        "- `tools/check_url_safety.py` did not block the link",
    ]
    if sub.tracking_removed:
        lines.append("- tracking parameters were removed from the link the form gave")
    lines += [f"- `tools/check_url_safety.py` warns: {_code(warning)}" for warning in sub.warnings]
    lines += [
        "",
        "Not checked: whether the page is what the form says it is, and whether it belongs "
        "in the catalog. Nothing approves or merges this pull request automatically. The "
        "counts and the preview image are generated on main after the merge.",
        "",
        f"Closes #{number}",
        "",
    ]
    return f"Add resource: {sub.name}", "\n".join(lines)


def decline_comment(code: str, page: str = "") -> str:
    return (f"Thanks for the suggestion. {DECLINES[code].format(page=page)}\n\n{TAIL}\n")


def convert(issue: dict, pages: dict[str, str], removed: list[dict],
            probe: Callable[[str], Optional[str]],
            category: Optional[str] = None) -> Result:
    """What to do with `issue`.

    `pages` maps each category page's name to its HTML. `probe` returns None
    for an address that loads and the reason for one that does not; it is
    called only for a submission that passed every check that needs no
    network, and the control address is asked first.
    """
    if "pull_request" in issue:
        return Result("skip")
    try:
        form = parse_form(issue.get("body") or "")
        if form is None:
            return Result("skip")
        sub = read_submission(form, category)
        page = f"resources-{sub.category}.html"
        if page not in pages:
            raise VetError(f"{page} was not read")
        listed = already_listed(sub.url, sub.name, pages)
        if listed:
            raise Decline("already-listed", listed)
        if removed_reason(sub.url, removed) is not None:
            raise Decline("removed")
        verdict = URLSafetyChecker().check_url(sub.url)
        if not verdict["safe"]:
            raise Decline("blocked", "; ".join(verdict["errors"]))
        sub.warnings = list(verdict["warnings"])
        require_network(probe)
        why = probe(sub.url)
        if why:
            raise Decline("did-not-load", why)
        title, body = pr_text(int(issue["number"]), (issue.get("user") or {}).get("login", ""),
                              sub, page)
        if ci_skip_marker(title + "\n" + body):
            raise Decline("ci-skip-marker")
    except Decline as declined:
        listed_on = declined.detail if declined.code == "already-listed" else ""
        return Result("declined", code=declined.code, detail=declined.detail,
                      comment=decline_comment(declined.code, listed_on))

    card = create_resource_html(sub.name, sub.url, sub.description, sub.tags,
                                tooltip=sub.description, category_id=sub.category)
    new_html = insert_card(pages[page], card)
    if new_html is None:
        raise VetError(f"the end of the resource grid was not found in {page}")
    # The page gained this card and nothing else. Read back through the same
    # parser the vetter uses, this also proves the escaping round-trips.
    def listing(text: str) -> list[tuple[str, Optional[str]]]:
        return sorted((found.href, found.title) for found in find_cards(text))
    before, after = listing(pages[page]), listing(new_html)
    if sorted(before + [(sub.url, sub.name)]) != after:
        raise VetError(f"adding the card to {page} did not leave it with that card and no other change")
    return Result("card", page=page, html=new_html, title=title, pr_body=body)


def summary_markdown(number: object, result: Result) -> str:
    lines = [f"## Resource suggestion #{number}", ""]
    if result.outcome == "card":
        lines.append(f"A card was added to `{result.page}`.")
    elif result.outcome == "declined":
        lines.append(f"No card: `{result.code}`."
                     + (f" Detail: {_code(result.detail)}" if result.detail else ""))
    else:
        lines.append("Not a Resource Suggestion form. Nothing was done.")
    return "\n".join(lines) + "\n"


# --- self-test ---------------------------------------------------------------

def _form_body(name="Otto Sensei resume checker",
               url="https://www.ottosensei.example.com/resume-checker",
               category="Job Search Resources",
               description="Checks a finished resume before you apply. Free, no account.",
               ticked=("Tool", "Job Search", "Free"),
               affiliation="Yes, I created or work on this") -> str:
    boxes = "\n".join(f"- [{'x' if tag in ticked else ' '}] {tag}" for tag in FORM_TAGS)
    return (f"### Resource name\n\n{name}\n\n### URL\n\n{url}\n\n### Category\n\n{category}\n\n"
            f"### Why add this?\n\n{description}\n\n### Tags\n\n{boxes}\n\n"
            f"### Are you affiliated with this resource?\n\n{affiliation}\n")


def _fixture_card(href: str, title: str) -> str:
    return (f'<a href="{href}" class="card-link" target="_blank" rel="noopener noreferrer">\n'
            f'<div class="resource-card"><h3>{title}</h3><p>Text.</p></div>\n</a>')


def _fixture_page(*cards: str) -> str:
    return ('<section class="category-section">\n<div class="category-content">\n'
            '<div class="resource-grid">' + "".join(cards) + "\n</div>\n</div>\n</section>\n")


def _read_form_file() -> tuple[dict[str, str], dict[str, list[str]]]:
    """({field id: label}, {field id: options}) as the issue form states them."""
    labels: dict[str, str] = {}
    options: dict[str, list[str]] = {}
    current = None
    # Indentation of the `options:` key being read, or None outside one. An
    # option is a list item indented further than its key.
    depth: Optional[int] = None
    for line in FORM.read_text(encoding="utf-8").splitlines():
        indent = len(line) - len(line.lstrip())
        if depth is not None and line.strip() and indent <= depth:
            depth = None
        found = re.match(r"\s+id:\s*(\S+)\s*$", line)
        if found:
            current, depth = found.group(1), None
            continue
        if current is None:
            continue
        found = re.match(r"\s+label:\s*(.+?)\s*$", line)
        if found and not line.lstrip().startswith("-") and current not in labels:
            labels[current] = found.group(1).strip("\"'")
            continue
        if re.match(r"\s+options:\s*$", line):
            depth = indent
            continue
        found = re.match(r"\s+-\s+(?:label:\s*)?(.+?)\s*$", line) if depth is not None else None
        if found:
            options.setdefault(current, []).append(found.group(1).strip("\"'"))
    return labels, options


def self_test() -> int:
    failed = 0

    def check(what: str, ok: bool) -> None:
        nonlocal failed
        failed += not ok
        print(f"  {'ok  ' if ok else 'FAIL'} {what}")

    probed: list[str] = []
    dead: set[str] = set()

    def probe(url: str) -> Optional[str]:
        probed.append(url)
        return "HTTP 404" if url in dead else None

    def pages() -> dict[str, str]:
        out = {f"resources-{cid}.html": _fixture_page() for cid in CATEGORY_META}
        out["resources-security-tools.html"] = _fixture_page(
            _fixture_card("https://example.com/a", "Example Tool"))
        return out

    removed = [{"match": "gone.example.org", "name": "Gone", "reason": "left on purpose"}]

    def run(body: str, category: Optional[str] = None, login: str = "octo-cat",
            extra: Optional[dict] = None) -> Result:
        probed.clear()
        issue = {"number": 77, "title": "Resource: x", "body": body, "user": {"login": login}}
        issue.update(extra or {})
        return convert(issue, pages(), removed, probe, category)

    # A form as GitHub writes it becomes one card on the chosen page.
    got = run(_form_body())
    check("a complete form becomes a card on the page its category names",
          got.outcome == "card" and got.page == "resources-job-search.html")
    check("the card carries the name, the link and the description, as title, href and text",
          '<h3>Otto Sensei resume checker</h3>' in got.html
          and 'href="https://www.ottosensei.example.com/resume-checker"' in got.html
          and '<p>Checks a finished resume before you apply. Free, no account.</p>' in got.html)
    check("the category's lead tag and the ticked tags are on the card, and no other tag",
          '<span class="tag job">Job Board</span>' in got.html
          and all(f'<span class="tag">{tag}</span>' in got.html for tag in ("Tool", "Job Search", "Free"))
          and '<span class="tag">AWS</span>' not in got.html)
    check("the control address and then the link were fetched, in that order",
          probed == [CONTROL_URL, "https://www.ottosensei.example.com/resume-checker"])
    check("the pull request closes the issue and names the submitter and what they said",
          got.title == "Add resource: Otto Sensei resume checker"
          and "\nCloses #77\n" in got.pr_body and "@octo-cat, who says they created it" in got.pr_body)
    check("a ticked label the form does not offer is ignored",
          "Sponsored" not in run(_form_body().replace("- [x] Free", "- [x] Free\n- [x] Sponsored")).html)
    check("a form that lists only its ticked boxes reads the same",
          '<span class="tag">Free</span>' in run(
              _form_body().split("### Tags")[0]
              + "### Tags\n\n- [X] Free\n\n### Are you affiliated with this resource?\n\nNo, I'm just a user/fan\n").html)

    # Not a submission at all: nothing to say, nothing to fetch.
    check("an issue without the form's headings is skipped",
          run("The site is down on Safari.").outcome == "skip" and not probed)
    check("a pull request is skipped even when its body holds the form",
          run(_form_body(), extra={"pull_request": {}}).outcome == "skip")
    check("an issue with no body is skipped",
          convert({"number": 1, "body": None}, pages(), removed, probe).outcome == "skip")

    # Each reason a form is declined, from one planted input.
    def declined(body: str, code: str, **kwargs) -> bool:
        result = run(body, **kwargs)
        return (result.outcome == "declined" and result.code == code
                and result.comment.startswith("Thanks for the suggestion.")
                and TAIL in result.comment and not result.html and not result.pr_body)

    check("category \"Not sure\" is declined, before any fetch",
          declined(_form_body(category="Not sure"), "not-sure") and not probed)
    check("a category the form does not offer is declined the same way",
          declined(_form_body(category="Everything"), "not-sure"))
    got = run(_form_body(category="Not sure"), category="labs-training")
    check("--category files a \"Not sure\" form, and the pull request says who chose",
          got.outcome == "card" and got.page == "resources-labs-training.html"
          and "set by the maintainer who ran the workflow" in got.pr_body)
    check("an empty description is declined", declined(_form_body(description=NO_RESPONSE), "missing-field"))
    check("an empty name is declined", declined(_form_body(name="  "), "missing-field"))
    check("a description one character over the limit is declined",
          declined(_form_body(description="a" * (LIMITS["description"] + 1)), "too-long"))
    check("control: a description at the limit is accepted",
          run(_form_body(description="a" * LIMITS["description"])).outcome == "card")
    check("a name over the limit is declined", declined(_form_body(name="n" * 101), "too-long"))
    for bad in ("javascript:alert(1)", "ftp://example.com/x", "http://localhost/x",
                "https://169.254.169.254/latest/meta-data", "https://user:pw@example.com/",
                "https://exa mple.com/", "https://intranet/", "example.com/tool",
                'https://example.com/"onmouseover="x', "https://example.com/<b>"):
        check(f"a link that is not a public web address is declined: {bad}",
              declined(_form_body(url=bad), "bad-url") and not probed)
    check("a link shortener is declined", declined(_form_body(url="https://bit.ly/abc"), "shortener"))
    for same in ("https://example.com/a", "http://www.example.com/a/", "https://EXAMPLE.com/a#top",
                 "https://example.com/a?utm_source=csoh"):
        got = run(_form_body(url=same))
        check(f"a link the catalog already has is declined, whatever its spelling: {same}",
              got.outcome == "declined" and got.code == "already-listed"
              and "https://csoh.org/resources-security-tools.html" in got.comment and not probed)
    check("a name the catalog already has is declined, on any page and in any case",
          declined(_form_body(name="example TOOL"), "already-listed"))
    check("control: another path on a listed host is a different resource",
          run(_form_body(url="https://example.com/b")).outcome == "card")
    check("a link on the removed list is declined, and the list's reason is not repeated",
          declined(_form_body(url="https://www.gone.example.org/tool"), "removed")
          and "left on purpose" not in run(_form_body(url="https://www.gone.example.org/tool")).comment)
    check("a blocklisted domain is declined, before any fetch",
          declined(_form_body(url=f"https://{BLOCKLIST[0]}/x"), "blocked") and not probed)
    dead.add("https://dead.example.com/")
    got = run(_form_body(url="https://dead.example.com/"))
    check("a link that does not load is declined, and the status stays out of the comment",
          got.outcome == "declined" and got.code == "did-not-load"
          and got.detail == "HTTP 404" and "404" not in got.comment)
    dead.add(CONTROL_URL)
    try:
        run(_form_body())
        check("a failed control fetch is an error, not a decline", False)
    except VetError:
        check("a failed control fetch is an error, not a decline", probed == [CONTROL_URL])
    dead.clear()
    for marked in ("Goat [skip ci]", "[CI SKIP] Goat", "Goat [no ci]"):
        check(f"a name holding a CI-skip marker is declined: {marked}",
              declined(_form_body(name=marked), "ci-skip-marker"))
    got = run(_form_body(description="Good tool. [skip ci] Really."))
    check("control: a marker in the description is fine, because it reaches no title or body",
          got.outcome == "card" and "skip ci" not in got.pr_body + got.title)

    # A line that looks like a heading inside a free-text answer.
    check("a form heading repeated inside an answer is declined as ambiguous",
          declined(_form_body(description="Great.\n\n### URL\n\nhttps://evil.example.com/"),
                   "ambiguous-form"))
    check("the repeated category heading cannot turn \"Not sure\" into a category",
          declined(_form_body(category="Not sure",
                              description="x\n\n### Category\n\nSecurity Tools & Platforms"),
                   "ambiguous-form"))
    got = run(_form_body(description="Great.\n\n### Notes\n\nMore."))
    check("control: a heading the form does not have stays part of the answer",
          got.outcome == "card" and "<p>Great. ### Notes More.</p>" in got.html)

    # Markup in an answer is text on the card and absent from the pull request.
    hostile = 'Goat <script>alert(1)</script> "x" `y` @everyone'
    got = run(_form_body(name=hostile,
                         description='Try <img src=x onerror=alert(1)> and "quotes" & more.'))
    check("markup in the name and description is escaped in the card",
          got.outcome == "card" and "<script>" not in got.html and "<img src=x" not in got.html
          and "&lt;script&gt;alert(1)&lt;/script&gt;" in got.html
          and 'data-tooltip="Try &lt;img src=x onerror=alert(1)&gt; and &quot;quotes&quot; &amp; more."' in got.html)
    check("the description is not in the pull request body, and the name is a code span there",
          "onerror" not in got.pr_body
          and "- Name: `Goat <script>alert(1)</script> \"x\" y @everyone`\n" in got.pr_body)
    got = run(_form_body(name="Zero\u200bWidth\u202e Name\tHere\x07"))
    check("invisible and control characters are taken out of the name",
          got.outcome == "card" and "<h3>ZeroWidth Name Here</h3>" in got.html)
    got = run(_form_body(url="https://tool.example.com/x?utm_source=csoh&id=7"))
    check("tracking parameters are removed from the link, and the pull request says so",
          'href="https://tool.example.com/x?id=7"' in got.html
          and "tracking parameters were removed" in got.pr_body)
    got = run(_form_body(), login="not a login`")
    check("an account name that is not a GitHub login is not mentioned",
          "@" not in got.pr_body.split("Suggested by")[1].split("\n")[0])
    check("the title is one line, so it is a valid step output",
          all("\n" not in run(_form_body(name=name)).title for name in ("A\nB", "A\r\nB")))

    # The page gained one card and nothing else, or the run stops.
    grown = run(_form_body(category="Security Tools & Platforms"))
    base = pages()["resources-security-tools.html"]
    cut = base.index("\n</div>")
    check("the page keeps every byte it had and gains exactly one card, at the end of the grid",
          len(find_cards(grown.html)) == len(find_cards(base)) + 1
          and grown.html.startswith(base[:cut]) and grown.html.endswith(base[cut:])
          and len(grown.html) > len(base))
    two_grids = pages()
    two_grids["resources-job-search.html"] = _fixture_page() + _fixture_page()
    try:
        convert({"number": 3, "body": _form_body(), "user": {"login": "x"}}, two_grids, removed, probe)
        check("a page with no single grid end is an error", False)
    except VetError:
        check("a page with no single grid end is an error", True)

    # The tool's tables still describe the form and the category pages.
    labels, options = _read_form_file()
    check("every heading here is the label the issue form gives that field",
          all(labels.get(key) == label for key, label in HEADINGS.items()))
    check("the category table is the form's dropdown", options.get("category") == list(FORM_CATEGORIES))
    check("the tag list is the form's checkboxes", options.get("tags") == list(FORM_TAGS))
    check("the affiliation table is the form's dropdown", options.get("affiliation") == list(AFFILIATION))
    check("the category table names every category page and no other",
          sorted(cid for cid in FORM_CATEGORIES.values() if cid) == sorted(CATEGORY_META))
    check("every decline has a sentence, with no dash used as punctuation",
          all(" - " not in text and "\u2014" not in text and "\u2013" not in text
              for text in list(DECLINES.values()) + [TAIL]))

    print(f"\n{'FAILED' if failed else 'OK'}: {failed} failing case(s)")
    return 1 if failed else 0


# --- command line ------------------------------------------------------------

def read_pages() -> dict[str, str]:
    """Each category page's HTML, read as bytes so line endings stay as they are."""
    out = {}
    for cid in CATEGORY_META:
        path = REPO / f"resources-{cid}.html"
        try:
            out[path.name] = path.read_bytes().decode("utf-8")
        except (OSError, ValueError) as e:
            raise VetError(f"{path.name} could not be read: {e}") from e
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--self-test", action="store_true",
                        help="run the planted cases and exit")
    parser.add_argument("--issue-json", type=Path, metavar="FILE",
                        help="the issue, as the GitHub REST API returns it")
    parser.add_argument("--category", choices=sorted(CATEGORY_META),
                        help="file the card under this category, whatever the form says")
    parser.add_argument("--dry-run", action="store_true",
                        help="report, and leave the page as it is")
    parser.add_argument("--pr-body", type=Path, metavar="FILE",
                        help="write the pull request body to FILE")
    parser.add_argument("--comment", type=Path, metavar="FILE",
                        help="write the issue comment for a declined form to FILE")
    parser.add_argument("--summary", type=Path, metavar="FILE",
                        help="append a Markdown report to FILE")
    parser.add_argument("--github-output", type=Path, metavar="FILE",
                        help="append outcome, code, page, title and issue to FILE as step outputs")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if not args.issue_json:
        parser.error("give --issue-json FILE, or --self-test")

    try:
        if python_too_old():
            raise VetError("needs Python 3.11 or later: older urllib does not follow 308 "
                           "redirects, so live sites would be reported as dead")
        try:
            issue = json.loads(args.issue_json.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise VetError(f"{args.issue_json} could not be read: {e}") from e
        if not isinstance(issue, dict) or not isinstance(issue.get("number"), int):
            raise VetError(f"{args.issue_json} is not one issue with a number")
        result = convert(issue, read_pages(), load_removed(), with_retry(fetch), args.category)
    except VetError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2

    number = issue["number"]
    if result.outcome == "card":
        print(f"CARD #{number}: added to {result.page}"
              + (" (dry run: nothing changed)." if args.dry_run else "."))
        if not args.dry_run:
            (REPO / result.page).write_bytes(result.html.encode("utf-8"))
    elif result.outcome == "declined":
        print(f"DECLINED #{number}: {result.code}"
              + (f" ({_code(result.detail)})" if result.detail else ""))
    else:
        print(f"SKIP #{number}: not a Resource Suggestion form.")

    if args.pr_body and result.outcome == "card":
        args.pr_body.write_text(result.pr_body, encoding="utf-8")
    if args.comment and result.outcome == "declined":
        args.comment.write_text(result.comment, encoding="utf-8")
    if args.summary:
        with args.summary.open("a", encoding="utf-8") as handle:
            handle.write(summary_markdown(number, result))
    if args.github_output:
        with args.github_output.open("a", encoding="utf-8") as handle:
            handle.write(f"outcome={result.outcome}\ncode={result.code}\npage={result.page}\n"
                         f"title={result.title}\nissue={number}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
