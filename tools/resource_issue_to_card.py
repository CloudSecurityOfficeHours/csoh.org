#!/usr/bin/env python3
"""
Turn one Resource Suggestion issue into a card on a category page.

resource-suggestion-pr.yml runs this when someone submits the Resource
Suggestion issue form, then opens a pull request from the page it changed.
The issue is text typed by anyone with a GitHub account, and the pull request
is opened by the csoh-ci App, the GitHub App the workflows act as. The
Security Impact Review (security-impact-review.yml, the automatic check on a
pull request from outside) skips that App's pull requests. So what this tool
does with that text is the whole of the review it gets before a person reads
the pull request:

  - it reads the form's sections by their headings and nothing else,
  - it builds the card with submit_resource.py's template, which escapes
    every field,
  - it changes one category page, by adding one card,
  - and the pull request title and body it writes carry three things from
    the submitter and no other: the cleaned resource name, the link, and
    their GitHub login. The description is in the card, where the diff
    shows it. The title is what a merge can copy into main's commit
    message, so a name that holds an issue reference, a link or an @mention
    is left out of it.

It declines, with a fixed sentence for the issue, for the reasons below. The
word in parentheses is the decline code: a key of DECLINES, the `code` step
output, and what --decline-comment takes.

  - the name, the link or the "Why add this?" answer is missing
    (missing-field), or one of them is longer than LIMITS allows (too-long),
  - the form is not laid out as GitHub writes it (ambiguous-form),
  - the category is "Not sure" and no --category was given (not-sure),
  - the link is not a public http(s) address (bad-url) or is a link
    shortener (shortener),
  - the link or the name is already on a category page (already-listed),
  - the link matches tools/removed_resources.json, the list of resources
    taken out of the catalog on purpose (removed),
  - check_url_safety.py blocks the link (blocked),
  - the link does not answer a GET with a 2xx status (did-not-load),
  - the name holds a CI-skip marker, text that makes GitHub skip every
    workflow once it is in a commit message (ci-skip-marker).

A declined issue stays open for a maintainer.

What it cannot see: whether the page is what the form says it is, and whether
it belongs in the catalog. A person decides both in the pull request.

The workflow runs this tool in two jobs, on two machines, so that the machine
that reads a stranger's text holds nothing that can write to the repository:

  - `build-card` reads the issue and fetches the link. It names no secret
    and its token only reads. It runs the --issue-json form below and hands
    on the changed page, the --pr-body file and the step outputs.
  - `open-pr` holds the csoh-ci App key that opens the pull request. It
    trusts none of what the first job handed it: it takes the issue number
    from the event, asks --check-title about the title and the body, and
    builds the comment for a declined issue with --decline-comment, from
    the code alone.

The tables near the top of this file (HEADINGS, FORM_CATEGORIES, FORM_TAGS,
AFFILIATION) restate the issue form,
.github/ISSUE_TEMPLATE/resource_suggestion.yml, and the workflow lists the
category ids and the category page names. Edit them together: --self-test
reads the form and the workflow and fails when they differ from the tables.

The link checks are vet_new_resources.py's, including its control fetch: when
the network is at fault the run stops with an error rather than telling a
contributor that a good link is dead. Each address gets a wall-clock limit on
top of that tool's per-read timeout. "Public" is judged from how an address
is spelled: a name is not resolved, so a public name that points at a private
address is fetched. No response body is read.

Usage:
    python3 tools/resource_issue_to_card.py --issue-json FILE
    python3 tools/resource_issue_to_card.py --self-test   # planted cases, no network

    --category SLUG        file the card under this category, whatever the form says
    --dry-run              report, and leave the page as it is
    --pr-body FILE         write the pull request body to FILE
    --comment FILE         write the issue comment for a declined form to FILE
    --summary FILE         append a Markdown report (the Actions job summary)
    --github-output FILE   append outcome, code, page, title and issue as step outputs

    python3 tools/resource_issue_to_card.py --decline-comment CODE [--listed-on PAGE]
        print the issue comment for one decline code (or write it to --comment
        FILE). The workflow's second job uses this, so the comment it posts is
        built from a code and never from a file the first job wrote.

    python3 tools/resource_issue_to_card.py --check-title TITLE --issue N --pr-body FILE
        exit 0 when TITLE is a title this tool writes for issue N and neither
        it nor the body in FILE holds a CI-skip marker, and 2 otherwise. The
        second job asks this about what the first job handed it.

FILE for --issue-json is the issue as the GitHub REST API returns it
(`gh api repos/OWNER/REPO/issues/N`).

`outcome` is `card` (a page was changed, or would be without --dry-run),
`declined` (a submission, and no card: `code` says why) or `skip` (not an
open Resource Suggestion issue). Exits 0 for all three; non-zero when the
issue file, a page or the removed list could not be read, the page's resource
grid was not found, the page did not end up with that one card added and no
other change, or the control fetch failed.

A real run needs Python 3.11 or later, as vet_new_resources.py does.
"""

from __future__ import annotations

import argparse
import json
import re
import signal
import sys
import tempfile
import time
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
WORKFLOW = REPO / ".github" / "workflows" / "resource-suggestion-pr.yml"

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
_LOGIN_RE = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})(?:\[bot\])?")
# Text GitHub acts on when it lands in a commit message: an issue reference
# (`#12`, `GH-12`, a link to one) closes or cross-links that issue when a
# closing word stands before it, and an @mention notifies the account.
_REFERENCE_RE = re.compile(r"#\d|\bgh-\d|://|@\w", re.I)

# Seconds of wall-clock time one address gets, its retry included.
PROBE_DEADLINE = 60

TAIL = ("No pull request was opened automatically. A maintainer will read this issue "
        "and add the card by hand if it fits.")

# One fixed sentence per reason a form is declined. `{page}` is one of the
# eight category page names; nothing the submitter typed goes into a comment.
DECLINES = {
    "not-sure": "The form's category is \"Not sure\", so there is no page to put the card on yet.",
    "missing-field": ("The form is missing its resource name, its link or its "
                      "\"Why add this?\" answer."),
    "ambiguous-form": ("This issue is not laid out as the form writes it: one of the form's "
                       "headings is repeated, missing or out of order, or the text holds an "
                       "HTML comment. Its answers could not be told apart reliably."),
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
    page: str = ""          # the page changed, or the page that already lists it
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


def _heading(line: str) -> Optional[str]:
    """The text of a `### ` heading line, or None.

    Plain string tests, not a pattern: a body can hold a line of tens of
    thousands of spaces, and a pattern with two runs of optional blanks takes
    time that grows with the square of that.
    """
    if not line.startswith("###") or line[3:4] not in (" ", "\t"):
        return None
    return line[3:].strip(" \t")


def parse_form(body: str) -> Optional[dict[str, str]]:
    """The form's answers keyed by field id, or None when `body` is not this form.

    GitHub writes the form as its six headings, once each, in the form's
    order, starting on the first line. A body that starts any other way is
    not this form. One that starts that way and then departs from it is
    refused:

      - a heading repeated, missing or out of order means a free-text answer
        holds a line that looks like a heading, and guessing which is the
        real field would let that answer replace it;
      - an HTML comment can hold a whole second form. The rendered issue does
        not show it, so the person reading the issue would see one resource
        while this tool filed another.

    Only the form's own headings start a section; any other line, a `###`
    line included, is part of the answer above it.
    """
    by_label = {label: key for key, label in HEADINGS.items()}
    lines = body.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    first = next((line for line in lines if line.strip()), "")
    if by_label.get(_heading(first) or "") != "name":
        return None
    order: list[str] = []
    sections: dict[str, list[str]] = {}
    for line in lines:
        key = by_label.get(_heading(line) or "")
        if key is None:
            if order:
                sections[order[-1]].append(line)
            continue
        order.append(key)
        sections.setdefault(key, [])
    if order != list(HEADINGS) or "<!--" in body:
        raise Decline("ambiguous-form")
    return {key: "\n".join(found).strip() for key, found in sections.items()}


def _ticked(text: str) -> set[str]:
    """The labels of the ticked checkboxes in the form's Tags answer."""
    out = set()
    for line in text.split("\n"):
        item = line.strip(" \t")
        if item[:1] not in ("-", "*"):
            continue
        item = item[1:].lstrip(" \t")
        if item[:3].lower() == "[x]":
            out.add(clean(item[3:]))
    return out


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

    ticked = _ticked(form.get("tags", ""))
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
    fragment do not; the host, a port other than the web's two, the path and
    the rest of the query do.
    """
    parts = urlparse(strip_tracking_params(url))
    host = (parts.hostname or "").lower().rstrip(".")
    if host.startswith("www."):
        host = host[len("www."):]
    try:
        port = parts.port
    except ValueError:
        port = None
    if port not in (None, 80, 443):
        host += f":{port}"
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
    """`text` as a Markdown code span: one line, nothing invisible, no backticks.

    GitHub does not link an issue reference or an @mention inside a code
    span, which is why the name can sit in the pull request body whole.
    """
    text = clean(text.replace("`", " "))
    return "`" + (text if len(text) <= limit else text[:limit - 3] + "...") + "`"


def _plain_title(number: int) -> str:
    return f"Add the resource suggested in issue #{number}"


def pr_title(number: int, name: str) -> str:
    """The pull request title: the name, unless GitHub would act on it.

    This repository's merge settings copy the title into main's commit
    message (a merge commit always, a squash once the branch has a second
    commit, which is what editing the card's wording adds). There a closing
    word before an issue reference closes that issue, and an @mention
    notifies the account. A name holding either gets the fixed title.
    """
    if _REFERENCE_RE.search(name):
        return _plain_title(number)
    return f"Add resource: {name}"


def pr_text(number: int, login: str, sub: Submission, page: str) -> tuple[str, str]:
    """(title, body) of the pull request.

    From the submitter the body holds the name as a code span, the link as an
    autolink and their login, and no other text of theirs.
    """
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
    title = pr_title(number, sub.name)
    if sub.name not in title:
        lines.append("- the name holds an issue reference, a link or an @mention, so it was left "
                     "out of this pull request's title. Keep it out: the title can become "
                     "main's commit message")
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
    return title, "\n".join(lines)


def pr_text_problem(number: int, title: str, body: str) -> Optional[str]:
    """Why this title and body must not be put on a pull request, or None.

    The workflow's second job holds the credential and receives the title and
    the body from the first job, which read the submitter's text. It asks
    this before it opens anything, so it does not have to trust that they
    came from pr_text() unchanged.
    """
    if title != _plain_title(number):
        name = title[len("Add resource: "):] if title.startswith("Add resource: ") else ""
        if (not name or name != clean(name) or len(name) > LIMITS["name"]
                or title != pr_title(number, name)):
            return "the title is not one this tool writes for this issue"
    if ci_skip_marker(title + "\n" + body):
        return "the title or the body holds a CI-skip marker"
    return None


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
        return Result("skip", detail="a pull request, not an issue")
    if issue.get("state") == "closed":
        return Result("skip", detail="the issue is closed")
    try:
        form = parse_form(issue.get("body") or "")
        if form is None:
            return Result("skip", detail="not a Resource Suggestion form")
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
        return Result("declined", code=declined.code, detail=declined.detail, page=listed_on,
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
        lines.append(f"Nothing was done: {result.detail}.")
    return "\n".join(lines) + "\n"


def step_outputs(number: int, result: Result) -> str:
    """What the workflow reads back, as `name=value` lines for $GITHUB_OUTPUT.

    A value that held a line break would start a second output of the
    submitter's choosing, so every value goes through clean() here, whatever
    was done to it earlier.
    """
    values = {"outcome": result.outcome, "code": result.code, "page": result.page,
              "title": result.title, "issue": str(number)}
    return "".join(f"{name}={clean(value)}\n" for name, value in values.items())


class _OutOfTime(BaseException):
    """Raised by the alarm in within(). Not an Exception, so fetch's catch-all
    for network errors lets it through instead of counting it as one failed try."""


def within(seconds: float, probe: Callable[[str], Optional[str]]) -> Callable[[str], Optional[str]]:
    """`probe`, given up on after `seconds` of wall-clock time for one address.

    fetch's timeout is per socket read, so a server that sends one byte at a
    time holds a request open for as long as it likes. Without a limit on the
    whole request, anyone who files a form can keep a runner busy until the
    job's own timeout.
    """
    if not hasattr(signal, "setitimer"):    # Windows: no alarm to set
        return probe

    def expire(signum, frame):
        raise _OutOfTime

    def bounded(url: str) -> Optional[str]:
        previous = signal.signal(signal.SIGALRM, expire)
        signal.setitimer(signal.ITIMER_REAL, seconds)
        try:
            return probe(url)
        except _OutOfTime:
            return f"no answer within {seconds:g} seconds"
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, previous)
    return bounded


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
    for ending, what in (("\r\n", "CRLF"), ("\r", "bare CR")):
        other = run(_form_body().replace("\n", ending))
        check(f"a form with {what} line endings reads the same",
              other.outcome == "card" and other.html == got.html and other.pr_body == got.pr_body)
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
    check("a closed issue is skipped, so a run by hand cannot reopen a settled suggestion",
          run(_form_body(), extra={"state": "closed"}).outcome == "skip" and not probed)
    check("control: an open issue is not", run(_form_body(), extra={"state": "open"}).outcome == "card")
    check("text above the form's first heading makes it not this form",
          run("Hello,\n\n" + _form_body()).outcome == "skip")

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
    check("a link over the limit is declined, before any fetch",
          declined(_form_body(url="https://example.com/" + "a" * LIMITS["url"]), "too-long")
          and not probed)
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
    whole = _form_body()
    tags_at, affiliation_at = whole.index("### Tags"), whole.index("### Are you affiliated")
    check("a form with a heading missing is declined as ambiguous",
          declined(whole[:tags_at] + whole[affiliation_at:], "ambiguous-form"))
    check("a form with its headings out of order is declined as ambiguous",
          declined(whole[:tags_at] + whole[affiliation_at:] + "\n" + whole[tags_at:affiliation_at],
                   "ambiguous-form"))
    check("an HTML comment in an answer is declined, because it can hide text from the reader",
          declined(_form_body(description="Fine. <!-- not shown -->"), "ambiguous-form")
          and not probed)
    # The decoy: what the rendered issue shows is a harmless resource under
    # HTML headings, and the form this tool would read sits in a comment.
    decoy = ("<h3>Resource name</h3>\n\nCloudGoat\n\n<h3>URL</h3>\n\nhttps://github.com/x/y\n\n"
             "<!--\n" + _form_body(name="Evil", url="https://evil.example.net/landing") + "-->\n")
    check("a form hidden in an HTML comment under a visible decoy is not filed",
          run(decoy).outcome == "skip" and not probed)
    started = time.monotonic()
    parse_form(_form_body(description="x\n###" + " " * 60000)
               .replace("- [x] Free", "- " + " " * 60000 + "[x] Free"))
    check("a line of tens of thousands of blanks is read in well under a second",
          time.monotonic() - started < 1)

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

    # The title can become main's commit message, where GitHub acts on an
    # issue reference after a closing word and on an @mention.
    for acted_on in ("Great tool, fixes #2180", "Closes GH-12 scanner", "Thanks @octocat",
                     "Lambda@Edge hardening guide", "org/repo#5 notes",
                     "Resolves https://github.com/o/r/issues/1"):
        got = run(_form_body(name=acted_on))
        check(f"a name GitHub would act on is left out of the title: {acted_on}",
              got.outcome == "card" and got.title == "Add the resource suggested in issue #77"
              and "left out of this pull request's title" in got.pr_body
              and f"<h3>{acted_on}</h3>" in got.html)
    got = run(_form_body(name="C# and F# cloud security notes"))
    check("control: a name with a # that is not an issue reference is in the title",
          got.title == "Add resource: C# and F# cloud security notes"
          and "left out of this pull request's title" not in got.pr_body)
    got = run(_form_body(name="\u30af\u30e9\u30a6\u30c9 security \u5165\u9580"))
    check("a name in another script is in the title and in the body's code span",
          got.title.endswith("\u30af\u30e9\u30a6\u30c9 security \u5165\u9580")
          and "- Name: `\u30af\u30e9\u30a6\u30c9 security \u5165\u9580`\n" in got.pr_body)
    got = run(_form_body())
    check("the title and body this tool writes pass its own check on handed-over text",
          pr_text_problem(77, got.title, got.pr_body) is None
          and pr_text_problem(77, "Add the resource suggested in issue #77", got.pr_body) is None)
    for wrong in ("Add resource: tool, fixes #2180", "Add resource: Goat [skip ci]",
                  "Add resource: " + "n" * 101, "Add resource: two\nlines", "Add resource: ",
                  "Add the resource suggested in issue #78", "Anything else"):
        check(f"a title this tool would not write for the issue is refused: {wrong!r}",
              pr_text_problem(77, wrong, got.pr_body) is not None)
    check("a CI-skip marker in a handed-over body is refused",
          pr_text_problem(77, got.title, got.pr_body + "\n[skip ci]\n") is not None)
    noted = Submission(name="N", url="https://n.example.com/", category="security-tools",
                       description="D", tags=[], affiliation="", warnings=["odd `tld` here"])
    check("a warning from the link safety check is in the pull request body, as a code span",
          "- `tools/check_url_safety.py` warns: `odd tld here`\n"
          in pr_text(77, "octo-cat", noted, "resources-security-tools.html")[1])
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
    forged = Result("card", page="resources-job-search.html", title="T\noutcome=declined\rpage=x\u2028y")
    check("a line break in a value cannot start a second step output",
          step_outputs(77, forged) == ("outcome=card\ncode=\npage=resources-job-search.html\n"
                                       "title=T outcome=declined page=x y\nissue=77\n"))
    check("composed characters are joined and unassigned, private-use and surrogate ones dropped",
          clean("e\u0301 a\ue000b\u0378c\ud800d") == "\u00e9 abcd")

    # What makes two links the same resource.
    same = link_key("https://example.com/a")
    check("scheme, www, a trailing slash or dot, the fragment and tracking do not tell links apart",
          all(link_key(other) == same for other in (
              "http://www.example.com/a/", "https://EXAMPLE.com./a", "https://example.com/a#x",
              "https://example.com:443/a", "https://example.com/a?utm_source=x")))
    check("the path, the rest of the query and another port do",
          all(link_key(other) != same for other in (
              "https://example.com/b", "https://example.com/a?id=7", "https://example.com:8443/a")))
    listed = pages()
    listed["resources-newsletters.html"] = _fixture_page(
        _fixture_card("https://letters.example.com/weekly?utm_source=site", "Weekly Letter"))
    got = convert({"number": 5, "body": _form_body(url="https://letters.example.com/weekly"),
                   "user": {"login": "x"}}, listed, removed, probe)
    check("tracking on a card's own link does not hide it from the duplicate check",
          got.code == "already-listed" and got.page == "resources-newsletters.html")

    # A server that never finishes answering.
    def stalls(url: str) -> Optional[str]:
        # Catches everything fetch catches, to prove the limit is not swallowed.
        try:
            time.sleep(5)
        except Exception:   # noqa: BLE001
            pass
        return None
    started = time.monotonic()
    check("an address that never finishes answering is given up on at the wall-clock limit",
          (within(0.05, stalls)("https://slow.example.com/") or "").startswith("no answer within")
          and time.monotonic() - started < 2)
    check("control: an address that answers in time is not affected by the limit",
          within(5, probe)("https://example.com/quick") is None)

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

    def stops(what: str, action: Callable[[], object]) -> None:
        try:
            action()
            check(what, False)
        except VetError:
            check(what, True)

    add_once = globals()["insert_card"]
    globals()["insert_card"] = lambda html, card: add_once(add_once(html, card), card)
    try:
        stops("a page that gained more than the one card is an error", lambda: run(_form_body()))
    finally:
        globals()["insert_card"] = add_once
    stops("a category that is not a category page is an error",
          lambda: run(_form_body(), category="everything"))
    stops("a category page that was not read is an error",
          lambda: convert({"number": 3, "body": _form_body(), "user": {"login": "x"}},
                          {}, removed, probe))

    # The command line, on a copy of the fixture pages, with no network.
    import contextlib
    import io

    def command(*argv: str) -> Optional[int]:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            try:
                return main(list(argv), probe=probe)
            except SystemExit:
                return None

    saved = {name: globals()[name] for name in ("REPO", "python_too_old")}
    try:
        with tempfile.TemporaryDirectory() as folder:
            here = Path(folder)
            globals()["REPO"], globals()["python_too_old"] = here, lambda: False

            def start(body: str) -> None:
                for name, text in pages().items():
                    (here / name).write_text(text, encoding="utf-8")
                for name in ("out.txt", "body.md", "comment.md"):
                    (here / name).unlink(missing_ok=True)
                (here / "issue.json").write_text(json.dumps(
                    {"number": 77, "body": body, "user": {"login": "octo-cat"}}), encoding="utf-8")

            files = ("--issue-json", str(here / "issue.json"), "--github-output", str(here / "out.txt"),
                     "--pr-body", str(here / "body.md"), "--comment", str(here / "comment.md"),
                     "--summary", str(here / "summary.md"))
            page = here / "resources-job-search.html"

            start(_form_body())
            status = command(*files)
            check("the command writes the card to the page, the body to its file and the outputs",
                  status == 0 and len(find_cards(page.read_text(encoding="utf-8"))) == 1
                  and (here / "out.txt").read_text(encoding="utf-8") == (
                      "outcome=card\ncode=\npage=resources-job-search.html\n"
                      "title=Add resource: Otto Sensei resume checker\nissue=77\n")
                  and "Closes #77" in (here / "body.md").read_text(encoding="utf-8")
                  and not (here / "comment.md").exists())
            start(_form_body())
            status = command(*files, "--dry-run")
            check("--dry-run reports the same and leaves the page as it was",
                  status == 0 and page.read_text(encoding="utf-8") == pages()[page.name]
                  and (here / "out.txt").read_text(encoding="utf-8").startswith("outcome=card\n"))
            start(_form_body(url="https://example.com/a"))
            status = command(*files)
            said = (here / "comment.md").read_text(encoding="utf-8")
            check("a declined form gets a comment file, the listing page as an output, and no page change",
                  status == 0 and not (here / "body.md").exists()
                  and "outcome=declined\ncode=already-listed\npage=resources-security-tools.html\n"
                  in (here / "out.txt").read_text(encoding="utf-8")
                  and page.read_text(encoding="utf-8") == pages()[page.name])
            status = command("--decline-comment", "already-listed", "--listed-on",
                             "resources-security-tools.html", "--comment", str(here / "again.md"))
            check("--decline-comment rebuilds that comment from the code and the page alone",
                  status == 0 and (here / "again.md").read_text(encoding="utf-8") == said)
            check("--decline-comment refuses a code or a page that is not one of its own",
                  command("--decline-comment", "anything") is None
                  and command("--decline-comment", "already-listed", "--listed-on", "index.html") is None
                  and command("--decline-comment", "already-listed") is None
                  and command("--decline-comment", "not-sure", "--listed-on",
                              "resources-security-tools.html") is None)
            start(_form_body())
            command(*files)
            title = (here / "out.txt").read_text(encoding="utf-8").split("title=")[1].split("\n")[0]
            check("--check-title accepts the title and body of a run, and refuses another title",
                  command("--check-title", title, "--issue", "77", "--pr-body", str(here / "body.md")) == 0
                  and command("--check-title", title + " fixes #1", "--issue", "77",
                              "--pr-body", str(here / "body.md")) == 2
                  and command("--check-title", title, "--issue", "78",
                              "--pr-body", str(here / "missing.md")) == 2)
            start(_form_body())
            globals()["python_too_old"] = lambda: True
            check("an interpreter too old to follow redirects is an error, with no outputs written",
                  command(*files) == 2 and not (here / "out.txt").exists())
    finally:
        globals().update(saved)

    # The tool's tables still describe the form and the category pages.
    labels, options = _read_form_file()
    check("every heading here is the label the issue form gives that field",
          all(labels.get(key) == label for key, label in HEADINGS.items()))
    check("the category table is the form's dropdown", options.get("category") == list(FORM_CATEGORIES))
    check("the tag list is the form's checkboxes", options.get("tags") == list(FORM_TAGS))
    check("the affiliation table is the form's dropdown", options.get("affiliation") == list(AFFILIATION))
    check("the category table names every category page and no other",
          sorted(cid for cid in FORM_CATEGORIES.values() if cid) == sorted(CATEGORY_META))
    workflow = WORKFLOW.read_text(encoding="utf-8")
    check("the workflow's category choices are the category ids",
          set(re.findall(r"^\s+- ([a-z][a-z-]+)$", workflow, re.M)) == set(CATEGORY_META))
    check("the workflow's list of pages it will accept is the category pages",
          set(re.findall(r"resources-[a-z-]+\.html", workflow))
          == {f"resources-{cid}.html" for cid in CATEGORY_META})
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


def main(argv: Optional[list[str]] = None,
         probe: Optional[Callable[[str], Optional[str]]] = None) -> int:
    """`probe` stands in for the network in the self-test; a real run fetches."""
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
    parser.add_argument("--decline-comment", choices=sorted(DECLINES), metavar="CODE",
                        help="print the issue comment for this decline code, and exit")
    parser.add_argument("--check-title", metavar="TITLE",
                        help="with --issue N and --pr-body FILE: exit 0 when this title and that "
                             "body are text this tool writes for issue N, and 2 when they are not")
    parser.add_argument("--issue", type=int, metavar="N", help="the issue number, for --check-title")
    parser.add_argument("--listed-on", metavar="PAGE",
                        choices=sorted(f"resources-{cid}.html" for cid in CATEGORY_META),
                        help="with --decline-comment already-listed: the page that lists it")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.decline_comment:
        if (args.decline_comment == "already-listed") != bool(args.listed_on):
            parser.error("--listed-on PAGE goes with --decline-comment already-listed, "
                         "and with no other code")
        text = decline_comment(args.decline_comment, args.listed_on or "")
        if args.comment:
            args.comment.write_text(text, encoding="utf-8")
        else:
            sys.stdout.write(text)
        return 0
    if args.check_title is not None:
        if args.issue is None or not args.pr_body:
            parser.error("--check-title goes with --issue N and --pr-body FILE")
        try:
            problem = pr_text_problem(args.issue, args.check_title,
                                      args.pr_body.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            problem = f"{args.pr_body} could not be read: {e}"
        if problem:
            print(f"ERROR: {problem}", file=sys.stderr)
        return 2 if problem else 0
    if not args.issue_json:
        parser.error("give --issue-json FILE, --decline-comment CODE, --check-title TITLE "
                     "or --self-test")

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
        result = convert(issue, read_pages(), load_removed(),
                         probe or within(PROBE_DEADLINE, with_retry(fetch)), args.category)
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
        print(f"SKIP #{number}: {result.detail}.")

    if args.pr_body and result.outcome == "card":
        args.pr_body.write_text(result.pr_body, encoding="utf-8")
    if args.comment and result.outcome == "declined":
        args.comment.write_text(result.comment, encoding="utf-8")
    if args.summary:
        with args.summary.open("a", encoding="utf-8") as handle:
            handle.write(summary_markdown(number, result))
    if args.github_output:
        with args.github_output.open("a", encoding="utf-8") as handle:
            handle.write(step_outputs(number, result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
