#!/usr/bin/env python3
"""Publish a CSOH meeting recap: write its page and add it to the recap index.

Each weekly session gets a recap page, /meetings/YYYY-MM-DD.html. This script
turns one note (the text of a recap, saved to a file) into that page. Three
things run it:

- tools/backfill_zoom_summaries.py, once per new session, in the weekly
  publish-recaps.yml workflow. The note is Zoom's summary of the session.
- tools/rebuild_recaps.py, when a reviewer edits a recap's source file,
  meetings/src/YYYY-MM-DD.md, while the recap is in its pull request.
- A person, with a note exported from Apple Notes or written by hand.

The note's text is cleaned before anything is written: email addresses are
replaced (scrub_emails) and an attendee roster is dropped
(strip_participant_roster, is_roster_section). The script then:

1. Writes a standalone per-meeting page at /meetings/YYYY-MM-DD.html, using
   the newest recap page on disk as the template, and stamps the current nav
   and footer onto it (tools/sync_chrome.py).
2. Adds the recap's card to /meetings.html in date order, or replaces the
   card that date already has, and updates the counts on that page and its
   ItemList JSON-LD (the list of recaps that search engines read).
3. Rewires the pager links on both chronological neighbors so a recap can
   be inserted anywhere in the timeline, not just appended as the newest:
   the older neighbor gets a "Newer meeting →" link to the new page and the
   newer neighbor (if any) gets an "← Older meeting" link back to it.
4. Adds the page to sitemap.xml if it is not listed, and adds or replaces
   its record in meetings-search-index.json.
5. Regenerates recaps.xml (tools/generate_recaps_rss.py), and points the
   "Latest recap" link on sessions.html at the newest recap on disk
   (tools/sync_latest_recap.py).
6. With --write-source, also writes the cleaned recap to
   meetings/src/YYYY-MM-DD.md, the file a reviewer edits.

It does not draw the recap's social card, add topic links to the page,
refresh the "From the Friday sessions" blocks on topic pages, or update
counts and glossary usage lists on other pages. `tools/rebuild_recaps.py
--downstream` runs those; ADD_MEETING_README.md lists them.

Supported input formats:

1. Apple Notes HTML export: `<div>`/`<h1>`/`<h2>` soup as returned by the
   Apple Notes MCP `get_note_content` tool.
2. Plain text / Markdown: lines beginning with `#`, `##` or `###` are
   treated as headings; everything else is a paragraph belonging to the most
   recent heading. A recap source file is this format, with optional
   `Headline:` and `Tags:` lines under the title.

Expected content:
- An `<h1>` (or `# ...`) with the note title, e.g. `CSOH 2026-04-24`.
- An `<h2>` (or `## Quick recap`) followed by the recap paragraph.
- Any number of `<h2>` / `## ...` subsections followed by a paragraph each.

Usage:

    python3 tools/add_meeting.py path/to/note.html
    python3 tools/add_meeting.py path/to/note.txt --headline "Short headline" \\
        --tag AI --tag "Supply Chain"
    python3 tools/add_meeting.py path/to/note.md --write-source
    python3 tools/add_meeting.py --self-test   # planted cases, no publish

Re-running for an existing date replaces the prior page in place.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html as h
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from jsonld_safe import json_for_script  # noqa: E402


REPO_ROOT = Path(__file__).resolve().parent.parent
MEETINGS_HTML = REPO_ROOT / "meetings.html"
MEETINGS_DIR = REPO_ROOT / "meetings"
SITEMAP_XML = REPO_ROOT / "sitemap.xml"
SEARCH_INDEX = REPO_ROOT / "meetings-search-index.json"
# One Markdown file per recap that is still under review. It is the place to
# edit a recap's headline, tags and text: tools/rebuild_recaps.py renders
# every generated copy from it. site-publish.filter drops *.md, so the
# directory is never published.
SOURCE_DIR = MEETINGS_DIR / "src"

TITLE_RE = re.compile(r"CSOH\s+(\d{4}-\d{2}-\d{2})", re.IGNORECASE)
ENTITY_FIXES = [
    ("&quot;", '"'),
    ("&quot", '"'),
    ("&amp;", "&"),
    ("&amp", "&"),
    ("&#x27;", "'"),
    ("&#39;", "'"),
    ("&lt;", "<"),
    ("&gt;", ">"),
]


# Zoom's AI summaries refer to a participant by their DISPLAY NAME, and some
# people's display name is their work email address. Left alone, that address
# gets published verbatim in a recap paragraph and swept into the public search
# index. Recap prose should never contain an email address; the only one that
# legitimately belongs on the site is the project's own contact, which is
# stamped into page chrome (the nav and footer every page shares) by
# sync_chrome.py rather than typed into a recap. scrub_emails leaves an
# address at csoh.org as written and replaces every other one.
#
# The pattern is Unicode-aware on both sides of the "@". An ASCII-only local
# part matches just the tail of an address whose name holds an accented
# letter, and leaves most of the name on the page.
EMAIL_RE = re.compile(r"[\w.%+-]+@[\w-]+(?:\.[\w-]+)*\.[^\W\d_]{2,}")
EMAIL_PLACEHOLDER = "one attendee"


def scrub_emails(s: str) -> str:
    """Replace any email address in recap prose with a neutral placeholder.

    Warns loudly rather than failing, so a late-Friday publish is never blocked -
    but the address never reaches the page either. Review the warning and give
    the person a first name if one is appropriate.

    The warning gives a count and never the address. This runs in GitHub
    Actions, where the log is public, so printing the address would publish
    the thing the scrub removes. Search the page for the placeholder to find
    each spot.
    """
    found = EMAIL_RE.findall(s)
    if not found:
        return s
    scrubbed = len({a.lower() for a in found if not a.lower().endswith("@csoh.org")})
    if scrubbed:
        print(
            f"  ! scrubbed {scrubbed} email address{'es' if scrubbed != 1 else ''} "
            f"from recap text -> '{EMAIL_PLACEHOLDER}' (Zoom display name; "
            f"search the page for the placeholder and edit it if a first name "
            f"reads better)"
        )
    return EMAIL_RE.sub(
        lambda m: m.group(0) if m.group(0).lower().endswith("@csoh.org") else EMAIL_PLACEHOLDER,
        s,
    )


# Zoom appends a participant roster to the very end of its AI summary, under
# a horizontal rule:
#
#     ---
#     **Attendees:** Shawn Nunley (Organizer), Brian Smith (External), ...
#
# Neither line is a heading, so both parsers hand the pair to whichever topic
# came last, where `" ".join(body)` welds it onto the end of that paragraph
# and it renders as literal dashes and asterisks: display names, device
# names, employer tags, and third-party notetaker bots.
#
# This is the same failure class as scrub_emails above (a Zoom display name
# reaching the page), but deliberate rather than incidental: the roster is a
# list of names and nothing else. Publishing attendees is a choice this site
# has not made: privacy.html describes recaps as written summaries and says a
# participant is named on a recording only if they agree.
#
# The guard deletes the rest of the paragraph when it fires, so it is biased
# toward missing a roster, which shows on the page and can be fixed, over
# cutting prose, which nobody would notice. "Attendees" and "participants" are
# ordinary words: a session is titled "New Attendees and Wiz Implementation",
# and a recap can say "a question for the attendees: which SIEM do you run?".
#
# The labels are "Attendees", "Participants", "Attendee list", "Participant
# list" and "In attendance". In every shape below the label may carry a count
# ("Attendees (14):"), and the colon may be the fullwidth one. A label counts
# only in one of three shapes:
#
#   1. after a horizontal rule (three or more of "-", "*" or "_"), which is
#      how Zoom writes it. The label may be in bold or underscores, in any
#      letter case, and only here may a dash followed by a space stand in for
#      the colon.
#   2. in bold or underscores, with a colon inside or just outside the
#      emphasis, without a rule. Any letter case.
#   3. bare, but then only capitalised at the start of the paragraph or of a
#      sentence, with a colon, and only when what follows reads as a list of
#      names (looks_like_roster). A lower-case "attendees:" in mid-sentence is
#      prose.
#
# "Present:" is deliberately not a label in any shape.
#
# A roster can also arrive as a section of its own, under a heading that is
# nothing but the label. is_roster_section handles that case.
_FULLWIDTH_COLON = chr(0xFF1A)
_DASHES = "-" + chr(0x2013) + chr(0x2014)
_ROSTER_LABEL = r"(?:Attendees|Participants|Attendee\s+list|Participant\s+list|In\s+attendance)"
_ROSTER_COUNT = r"(?:\s*\(\s*\d+\s*\))?"
_ROSTER_COLON = f"[:{_FULLWIDTH_COLON}]"
_EMPHASIS = r"(?:\*\*|__)"
ROSTER_RE = re.compile(
    # 1. rule, optional emphasis, label, optional count, then a colon or a dash
    rf"\s*[-*_]{{3,}}\s*{_EMPHASIS}?\s*{_ROSTER_LABEL}{_ROSTER_COUNT}\s*{_EMPHASIS}?\s*"
    rf"(?:{_ROSTER_COLON}|[{_DASHES}]\s)\s*.*$"
    # 2. emphasised label with a colon inside or just outside the emphasis
    rf"|\s*{_EMPHASIS}\s*{_ROSTER_LABEL}{_ROSTER_COUNT}\s*"
    rf"(?:{_ROSTER_COLON}\s*{_EMPHASIS}|{_EMPHASIS}\s*{_ROSTER_COLON})\s*.*$",
    re.IGNORECASE | re.DOTALL,
)
# 3. the bare label. Case-sensitive on purpose.
ROSTER_BARE_RE = re.compile(
    rf"(?:^|(?<=[.!?]\s)){_ROSTER_LABEL}{_ROSTER_COUNT}\s*{_ROSTER_COLON}\s*"
)
ROSTER_HEADING_RE = re.compile(rf"^{_ROSTER_LABEL}{_ROSTER_COUNT}\s*{_ROSTER_COLON}?$", re.IGNORECASE)
# The tags Zoom puts after a display name.
_ROLE_TAG_RE = re.compile(r"\((?:Organizer|Host|Co-?host|External|Internal|Guest|Unverified)\)", re.IGNORECASE)
_NAME_PARTICLES = {"al", "bin", "da", "de", "del", "della", "der", "di", "dos", "du", "el", "la", "le", "van", "von"}


def looks_like_roster(text: str) -> bool:
    """True if `text` reads as a list of people rather than as a sentence.

    Either it carries one of Zoom's role tags, or it is three or more short
    comma-separated items in which every word is capitalised (name particles
    such as "van" aside). Two names, or any lower-case word, is not enough:
    the caller deletes what this approves.
    """
    if _ROLE_TAG_RE.search(text):
        return True
    plain = re.sub(r"\([^)]*\)", " ", text).strip().rstrip(".")
    items = [item.strip() for item in re.split(r"[,;]|\band\b", plain) if item.strip()]
    if len(items) < 3:
        return False
    for item in items:
        words = item.split()
        if not 1 <= len(words) <= 4:
            return False
        if any(w.lower() not in _NAME_PARTICLES and not w[0].isupper() for w in words):
            return False
    return True


def _roster_start(s: str) -> int | None:
    """Where a trailing roster begins in `s`, or None."""
    m = ROSTER_RE.search(s)
    starts = [m.start()] if m else []
    for bare in ROSTER_BARE_RE.finditer(s):
        if looks_like_roster(s[bare.end():]):
            starts.append(bare.start())
            break
    return min(starts) if starts else None


def strip_participant_roster(s: str) -> str:
    """Drop a trailing participant roster from a recap paragraph.

    Warns rather than failing, matching scrub_emails: a late-Friday publish is
    never blocked, but the names do not reach the page. If a roster ever does
    belong on a recap, add it deliberately rather than by letting this through.
    """
    at = _roster_start(s)
    if at is None:
        return s
    names = len([p for p in s[at:].split("),") if p.strip()])
    print(
        f"  ! dropped a trailing participant roster (~{names} names) from recap "
        f"text; CSOH recaps do not publish attendee lists"
    )
    return s[:at].rstrip()


def is_roster_section(heading: str, body: str) -> bool:
    """True for a whole section that is a roster: a heading that is just the
    label ("Attendees", "Participants (12)") over a body that is a list of names.

    A real topic can be titled with the same word, so the body decides.
    """
    return bool(ROSTER_HEADING_RE.match(heading.strip())) and looks_like_roster(body)


# Planted cases for strip_participant_roster, run by --self-test.
#
# The controls are the load-bearing half. This guard DELETES the tail of a
# paragraph when it fires, so a false positive costs content silently, while
# a missed roster is visible on the page. The first four benign cases are
# wording from the site: the first two are from meetings/2024-11-22.html,
# whose session is titled "New Attendees and Wiz Implementation", and the
# third and fourth are live prose on
# what-practitioners-think-about-security-conferences.html and
# ...-vulnerability-management.html. The later controls are written for this
# test.
ROSTER_CASES: list[tuple[str, str, bool]] = [
    # (label, input, must the guard cut it?)
    ("Zoom's shape: rule + bold label",
     "Real discussion. --- **Attendees:** Ann A (Organizer), Bo B (External)", True),
    ("bold label, no rule",
     "Real discussion. **Attendees:** Ann A (Organizer), Bo B (External)", True),
    ("bare label",
     "Real discussion. Attendees: Ann A (Organizer), Bo B (External)", True),
    ("underscore emphasis",
     "Real discussion. ___ __Attendees:__ Ann A (Organizer), Bo B (External)", True),
    ("Participants: variant",
     "Real discussion. --- **Participants:** Ann A (Organizer), Bo B (External)", True),
    # --- controls: none of these may be touched ---
    ("2024-11-22 session title",
     "New Attendees and Wiz Implementation", False),
    ("2024-11-22 topic prose",
     "The meeting began with introductions from new attendees.", False),
    ("live prose: 'Attendees described a shift'",
     "It was about RSA. Attendees described a shift where both vendors and "
     "buyers rethought the week.", False),
    ("live prose: 'Attendees flagged'",
     "Attendees flagged a three-day patching expectation for critical CVEs.", False),
    ("'Participants' followed by a verb, colon later in the sentence",
     "Participants raised questions about shared responsibility models: the "
     "cost implications matter.", False),
    ("a horizontal rule with no roster after it",
     "Real discussion. --- And more discussion after it.", False),
    ("'Present:' is deliberately NOT matched",
     "Real discussion. --- **Present:** Ann, Bo", False),
    # --- the same roster in the other ways it gets written ---
    ("rule + bold label with a count",
     "Real discussion. --- **Attendees (14):** Ann A (Organizer), Bo B (External)", True),
    ("rule + bold label, dash instead of a colon",
     "Real discussion. --- **Attendees** - Ann A (Organizer), Bo B (External)", True),
    ("rule + 'Attendee list:'",
     "Real discussion. --- **Attendee list:** Ann A (Organizer), Bo B (External)", True),
    ("rule + 'In attendance:'",
     "Real discussion. --- **In attendance:** Ann A (Organizer), Bo B (External)", True),
    ("rule + fullwidth colon",
     "Real discussion. --- **Attendees" + chr(0xFF1A) + "** Ann A (Organizer), Bo B (External)", True),
    ("bold label with a count, no rule",
     "Real discussion. **Attendees (14):** Ann A (Organizer), Bo B (External)", True),
    ("colon outside the bold",
     "Real discussion. **Participants**: Ann A (Organizer), Bo B (External)", True),
    ("bare label with a count and Zoom role tags",
     "Real discussion. Attendees (3): Ann A (Organizer), Bo B (External), Cy C", True),
    ("bare label over a plain list of names",
     "Real discussion. Participants: Ann Alder, Bo van Berg, Cy Cole and Di Dunn.", True),
    # --- controls: the bare word in prose, which the guard must leave whole ---
    ("lower-case 'attendees:' in mid-sentence",
     "The host put a question to the attendees: which SIEM do you run? Most said "
     "Sentinel. The group then compared KQL and SPL.", False),
    ("lower-case 'participants:' in mid-sentence",
     "A quick poll of participants: nine use AWS, four Azure. The discussion "
     "moved on to IAM Identity Center.", False),
    ("a count of attendees followed by a colon",
     "The vendor's webinar had 400 attendees: a record. Bo then demoed the "
     "detection rule.", False),
    ("a sentence that opens with the label but is prose",
     "Real discussion. Attendees: mostly beginners this week, so we kept it simple.", False),
    ("a label over two names is not enough to delete on",
     "Real discussion. Participants: Ann and Bo debated SCPs for an hour.", False),
    ("an upper-case label after a comma is not the start of a sentence",
     "We thanked the sponsors, Attendees: please fill in the survey.", False),
    ("'Invitees:' is not a label",
     "Real discussion. --- **Invitees:** Ann A, Bo B, Cy C", False),
]

# Planted cases for scrub_emails. (label, input, expected output)
EMAIL_CASES: list[tuple[str, str, str]] = [
    ("a plain address", "Ping jane.doe+zoom@example.co.uk for slides.", "Ping one attendee for slides."),
    ("an accented name is removed whole",
     "contact j" + chr(0xF6) + "rg.m" + chr(0xFC) + "ller@example.com for slides", "contact one attendee for slides"),
    ("a non-Latin name is removed whole",
     chr(0x43C) + chr(0x430) + chr(0x448) + chr(0x430) + "@example.org joined late", "one attendee joined late"),
    ("an underscore and digits", "from dev_ops99@sub.example.io today", "from one attendee today"),
    ("an address on a look-alike of the project's domain", "evil: admin@csoh.org.attacker.example", "evil: one attendee"),
    # --- controls ---
    ("the project's own address is kept", "write to admin@csoh.org", "write to admin@csoh.org"),
    ("a handle is not an address", "ping @ann on Signal", "ping @ann on Signal"),
    ("user@host with no domain suffix is not an address", "run ssh deploy@bastion first", "run ssh deploy@bastion first"),
    ("an at-sign in prose", "meet @ 7am PT, room 4", "meet @ 7am PT, room 4"),
]


def run_self_test() -> int:
    """Prove both directions of the roster guard before anyone trusts it,
    then run the other planted-case suites: roster sections and email
    addresses, JSON-LD, backslashes in recap text, and the source file."""
    failures = []
    for label, text, should_cut in ROSTER_CASES:
        out = strip_participant_roster(text)
        cut = out != text
        if cut != should_cut:
            failures.append(f"{label}: cut={cut}, wanted {should_cut}")
        elif cut and not text.startswith(out):
            failures.append(f"{label}: guard rewrote instead of truncating")
        print(f"  {'CUT ' if cut else 'keep'}  {label}")
    n_cut = sum(1 for c in ROSTER_CASES if c[2])
    print()
    if failures:
        for f in failures:
            print(f"  FAIL: {f}", file=sys.stderr)
        return 1
    print(f"✓ roster guard: {len(ROSTER_CASES)} cases correct "
          f"({n_cut} cut, {len(ROSTER_CASES) - n_cut} benign controls)")
    return (_section_and_email_self_test() or _jsonld_self_test() or _template_self_test()
            or _source_self_test())


def _section_and_email_self_test() -> int:
    """A roster under its own heading, and email addresses in every script."""
    failures = []

    def check(ok: bool, what: str) -> None:
        print(f"  {'ok  ' if ok else 'FAIL'}  {what}")
        if not ok:
            failures.append(what)

    note = ("# CSOH 2000-01-07\n\n## Quick recap\n\nReal recap text.\n\n### IAM discussion\n\nReal topic.\n\n"
            "### {heading}\n\n{body}\n")
    roster = "Ann A (Organizer), Bo B (External), Cy C (Acme Corp)"
    for heading in ("Attendees", "Participants (12)", "attendee list:"):
        topics = parse_markdown_note(note.format(heading=heading, body=roster))["topics"]
        check([hd for hd, _ in topics] == ["IAM discussion"], f"a roster under the heading {heading!r} is dropped")
    html_note = ("<h1>CSOH 2000-01-07</h1><h2>Quick recap</h2><div>Real recap text.</div>"
                 "<h2>IAM discussion</h2><div>Real topic.</div><h2>Attendees</h2><div>" + roster + "</div>")
    check([hd for hd, _ in parse_html_note(html_note)["topics"]] == ["IAM discussion"],
          "the same in an HTML note")
    kept = parse_markdown_note(note.format(
        heading="Attendees", body="New attendees asked how to get started, and the group shared three free labs."))["topics"]
    check([hd for hd, _ in kept] == ["IAM discussion", "Attendees"],
          "control: a real topic titled 'Attendees' is kept, because its body is prose")
    kept = parse_markdown_note(note.format(heading="New Attendees and Wiz Implementation", body=roster))["topics"]
    check(len(kept) == 2, "control: a longer title that contains the word is not a roster heading")

    import contextlib
    import io

    for label, text, want in EMAIL_CASES:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            got = scrub_emails(text)
        check(got == want, f"email: {label}")
        removed = [a for a in EMAIL_RE.findall(text) if a not in got]
        check(not any(a in out.getvalue() for a in removed),
              f"email: {label}: the warning does not print the address")
        check(bool(removed) == ("scrubbed 1 email address " in out.getvalue()),
              f"email: {label}: the warning appears only when an address was removed")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        scrub_emails("a@example.com, b@example.org, A@Example.com and admin@csoh.org")
    check("scrubbed 2 email addresses " in out.getvalue(),
          "email: the warning counts each distinct address once and skips the project's own")

    print()
    if failures:
        for f in failures:
            print(f"  FAIL: {f}", file=sys.stderr)
        return 1
    print("✓ roster sections and email addresses")
    return 0


def _source_self_test() -> int:
    """The source file of a recap reads back as the recap it was written from."""
    import contextlib
    import io

    failures = []

    def check(ok: bool, what: str) -> None:
        print(f"  {'ok  ' if ok else 'FAIL'}  {what}")
        if not ok:
            failures.append(what)

    meeting = {
        "date": "2000-01-07",
        "recap": 'The group compared "least privilege" in AWS & Azure.',
        "topics": [("IAM <roles> & policies", "Ann walked through SCPs."),
                   ("Quick recap", "A topic may reuse the recap's own heading.")],
        "tags": ["AI", "Supply Chain"],
    }
    headline = 'Tom & "Jerry" <b>'
    text = render_source(meeting, headline)
    back = parse_markdown_note(text)
    check((back["date"], back["recap"], back["topics"])
          == (meeting["date"], meeting["recap"], meeting["topics"]),
          "source: date, recap and topics read back as written")
    check(parse_source_meta(text) == (headline, ["AI", "Supply Chain"]),
          "source: a headline holding <, & and quotes, and the tags, read back as written")
    back["tags"] = parse_source_meta(text)[1]
    check(render_source(back, parse_source_meta(text)[0]) == text,
          "source: writing the file again from what was read changes nothing")
    crlf = text.replace("\n", "\r\n")
    check(parse_markdown_note(crlf)["topics"] == meeting["topics"] and parse_source_meta(crlf)[0] == headline,
          "source: CRLF line endings read the same as LF")

    note = "# CSOH 2000-01-07\n{meta}\n## Quick recap\n\nReal recap.\n\n## IAM\n\n{body}\n"
    check(parse_source_meta(note.format(meta="Headline:\nTags:\n", body="Real topic.")) == (None, None),
          "source: an empty Headline or Tags line counts as absent")
    check(parse_source_meta(note.format(meta="", body="Real topic.")) == (None, None),
          "source: a note with neither line has neither")
    check(parse_source_meta(note.format(meta="headline:  Spaced out  \nTags: AI,, ai , AI,Community\n",
                                        body="Real topic.")) == ("Spaced out", ["AI", "ai", "Community"]),
          "source: labels match in any case, values are trimmed, repeated tags are dropped in order")
    stray = note.format(meta="", body="Headline: not meta")
    check(parse_source_meta(stray) == (None, None)
          and parse_markdown_note(stray)["topics"] == [("IAM", "Headline: not meta")],
          "control: a topic paragraph that starts with 'Headline:' stays topic text")

    with contextlib.redirect_stdout(io.StringIO()):
        scrubbed = parse_markdown_note(note.format(meta="", body="Ask jane.doe@example.com for the slides."))
    check("example.com" not in render_source(scrubbed, "H") and "one attendee" in render_source(scrubbed, "H"),
          "source: an email address in the note is not written to the source file")

    with contextlib.redirect_stdout(io.StringIO()):
        in_heading = parse_markdown_note(
            "# CSOH 2000-01-07\n\n## Quick recap\n\nReal recap.\n\n"
            "### jane.doe@example.com on IAM &amp; SCPs\n\nReal topic.\n")
    check(in_heading["topics"] == [("one attendee on IAM & SCPs", "Real topic.")]
          and "example.com" not in render_source(in_heading, default_headline(in_heading)),
          "source: an email address or entity in a topic heading is cleaned like one in the text")

    file_meta = note.format(meta="Headline: From the file\nTags: AI\n", body="Real topic.")
    parsed = parse_markdown_note(file_meta)
    check(resolve_headline_and_tags(parsed, file_meta, None, []) == ("From the file", ["AI"]),
          "source: the file's headline and tags apply when the command line gives none")
    check(resolve_headline_and_tags(parsed, file_meta, "From the flag", ["Community"])
          == ("From the flag", ["Community"]),
          "source: --headline and --tag win over the file")
    bare = note.format(meta="", body="Real topic.")
    check(resolve_headline_and_tags(parse_markdown_note(bare), bare, None, []) == ("IAM", []),
          "control: with neither, the headline is the first topic heading and there are no tags")
    check(source_path("2000-01-07") == SOURCE_DIR / "2000-01-07.md" and SOURCE_DIR == MEETINGS_DIR / "src",
          "source: the file is meetings/src/<date>.md")

    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        md = Path(tmp) / "2000-01-07.md"
        md.write_text(note.format(meta="", body="The fix was to escape <div> and <p> in the template."),
                      encoding="utf-8")
        try:
            topics = parse_note(md)["topics"]
        except ValueError:
            topics = None
        check(topics == [("IAM", "The fix was to escape <div> and <p> in the template.")],
              "source: a Markdown note that mentions HTML tags is still read as Markdown")
        html_note = Path(tmp) / "note.html"
        html_note.write_text("<h1>CSOH 2000-01-07</h1><h2>Quick recap</h2><div>Real recap.</div>"
                             "<h2>IAM</h2><div>Real topic.</div>", encoding="utf-8")
        check(parse_note(html_note)["topics"] == [("IAM", "Real topic.")],
              "control: an Apple Notes HTML export is still read as HTML")

    print()
    if failures:
        for f in failures:
            print(f"  FAIL: {f}", file=sys.stderr)
        return 1
    print("✓ recap source file")
    return 0


def _template_self_test() -> int:
    """Recap text holding backslashes goes onto the page as written."""
    import tempfile

    global MEETINGS_HTML
    failures = []

    def check(ok: bool, what: str) -> None:
        print(f"  {'ok  ' if ok else 'FAIL'}  {what}")
        if not ok:
            failures.append(what)

    bs = chr(92)
    path = "C:" + bs + "Windows" + bs + "System32" + bs + "drivers" + bs + "etc" + bs + "hosts"
    recap = f"The sample dropped {path} and used {bs}d+ with {bs}1 and {bs}g<0> in a regex, then {bs}n."
    headline = f"Path {path} and {bs}1"
    meeting = {"date": "2000-01-07", "recap": recap, "topics": [(headline, "body")], "tags": []}
    try:
        page = render_full_page(meeting, headline, "", "")
        check(f'<meta name="description" content="{h.escape(truncate(recap, 155), quote=True)}">' in page,
              "recap page: a description with backslashes is written as it stands")
        check(f"<title>{h.escape(headline, quote=False)} - CSOH Recap</title>" in page,
              "recap page: a title with backslashes is written as it stands")
    except re.error as exc:
        check(False, f"recap page: backslashes in recap text raise {exc}")

    quoted = 'Insurers & "AI slides"'
    page = render_full_page({**meeting, "topics": [(quoted, "body")]}, quoted, "", "")
    og_title = re.search(r'<meta property="og:title" content="([^"]*)">', page)
    check(bool(og_title) and og_title.group(1).endswith("Insurers &amp; &quot;AI slides&quot;"),
          "recap page: a quote in the headline is escaped once in the social title")

    real = MEETINGS_HTML
    with tempfile.TemporaryDirectory(prefix="add_meeting-") as tmp:
        MEETINGS_HTML = Path(tmp) / "meetings.html"
        MEETINGS_HTML.write_text(real.read_text(encoding="utf-8"), encoding="utf-8")
        try:
            update_meetings_index(meeting, headline)     # inserts the card
            update_meetings_index(meeting, headline)     # replaces it
            index = MEETINGS_HTML.read_text(encoding="utf-8")
            check(h.escape(headline) in index and h.escape(truncate(recap, 240)) in index,
                  "index: a card with backslashes is inserted and replaced as it stands")
        except re.error as exc:
            check(False, f"index: backslashes in recap text raise {exc}")
        finally:
            MEETINGS_HTML = real

    print()
    if failures:
        for f in failures:
            print(f"  FAIL: {f}", file=sys.stderr)
        return 1
    print("✓ backslashes in recap text")
    return 0


def _jsonld_self_test() -> int:
    """Recap text in JSON-LD: nothing an HTML parser can act on, nothing escaped twice.

    The visible copy of a headline is HTML-escaped; the JSON-LD copy is a
    second, separate write. The planted headline holds the two sequences that
    matter inside a script element, a comment opener followed by a script tag
    and a closing script tag. The control is a plain headline, which has to be
    written exactly as json.dumps writes it so existing pages do not change.
    """
    import json
    import tempfile

    global MEETINGS_HTML
    failures = []

    def check(ok: bool, what: str) -> None:
        print(f"  {'ok  ' if ok else 'FAIL'}  {what}")
        if not ok:
            failures.append(what)

    ldjson = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.DOTALL)
    title = "Why <" + "!-- and <" + "script> still bite </" + "script>"
    meeting = {"date": "2000-01-07", "recap": title + " in the recap.", "topics": [(title, "body")], "tags": []}

    blocks = ldjson.findall(render_full_page(meeting, title, "", ""))
    check(bool(blocks) and all("<" not in b for b in blocks), "recap page: no '<' inside any JSON-LD block")
    try:
        article = next(d for d in map(json.loads, blocks) if "headline" in d)
        check(article["headline"] == title and title in article["description"],
              "recap page: headline and description read back as written")
    except (json.JSONDecodeError, StopIteration):
        check(False, "recap page: JSON-LD parses and carries the headline")

    plain = "IAM roles and SCPs"
    plain_page = render_full_page({**meeting, "recap": "Plain recap.", "topics": [(plain, "body")]}, plain, "", "")
    check(f'"headline": {json.dumps(plain)},' in plain_page, "control: a plain headline is written exactly as json.dumps writes it")

    real = MEETINGS_HTML
    with tempfile.TemporaryDirectory(prefix="add_meeting-") as tmp:
        MEETINGS_HTML = Path(tmp) / "meetings.html"
        original = real.read_text(encoding="utf-8")
        MEETINGS_HTML.write_text(original, encoding="utf-8")
        try:
            update_meetings_index(meeting, title)
            once = MEETINGS_HTML.read_text(encoding="utf-8")
            update_meetings_index(meeting, title)
            twice = MEETINGS_HTML.read_text(encoding="utf-8")
        finally:
            MEETINGS_HTML = real
    lists = [b for b in ldjson.findall(once) if '"ItemList"' in b]
    check(len(lists) == 1 and "<" not in lists[0], "index: no '<' inside the ItemList block")
    try:
        names = [item["name"] for item in json.loads(lists[0])["itemListElement"]]
        check(f"2000-01-07: {title}" in names, "index: the new entry's name reads back as written")
        before = [item["name"] for b in ldjson.findall(original) if '"ItemList"' in b
                  for item in json.loads(b)["itemListElement"]]
        check([n for n in names if not n.startswith("2000-01-07")] == before,
              "control: every existing entry keeps its name")
    except (json.JSONDecodeError, IndexError, KeyError):
        check(False, "index: the ItemList parses")
    check(once == twice, "index: a second run changes nothing, so no escape is applied twice")

    print()
    if failures:
        for f in failures:
            print(f"  FAIL: {f}", file=sys.stderr)
        return 1
    print("✓ JSON-LD: recap text is written safely and once")
    return 0


def clean_text(s: str) -> str:
    for before, after in ENTITY_FIXES:
        s = s.replace(before, after)
    s = re.sub(r"\s+", " ", s).strip()
    s = scrub_emails(s)
    return s


def strip_tags(fragment: str) -> str:
    return re.sub(r"<[^>]+>", "", fragment)


def parse_html_note(raw: str) -> dict:
    """Parse Apple Notes-style HTML into structured meeting data."""
    # Title (h1 or first CSOH date we find)
    title_match = TITLE_RE.search(raw)
    if not title_match:
        raise ValueError("Could not find a `CSOH YYYY-MM-DD` title in the note.")
    date_iso = title_match.group(1)

    # Normalize whitespace and remove line breaks between tags
    text = raw.replace("\r", "")

    # Find all h1/h2 headings and the content between them.
    pieces = re.split(
        r"<h([12])[^>]*>(.*?)</h\1>",
        text,
        flags=re.DOTALL | re.IGNORECASE,
    )
    # re.split with a capturing group returns: [before, lvl, heading, body, lvl, heading, body, ...]
    sections: list[tuple[str, str]] = []  # (heading, body_html)
    # Skip leading text; iterate in groups of 3
    for i in range(1, len(pieces), 3):
        heading_html = pieces[i + 1]
        body_html = pieces[i + 2] if i + 2 < len(pieces) else ""
        heading = clean_text(strip_tags(heading_html))
        if not heading:
            continue
        sections.append((heading, body_html))

    if not sections:
        # Fallback: maybe the note is plain text with h1 only
        raise ValueError("Note has no <h2> sections to parse.")

    # The first section with a CSOH date heading is the title; skip it.
    topics: list[tuple[str, str]] = []
    recap = ""
    for heading, body_html in sections:
        body_text = strip_participant_roster(clean_text(strip_tags(body_html)))
        if TITLE_RE.search(heading):
            continue
        if heading.lower() in ("quick recap", "summary") and not recap:
            if heading.lower() == "summary" and not body_text:
                # Some notes have an empty "Summary" heading that precedes topics.
                continue
            recap = body_text
            continue
        if body_text and is_roster_section(heading, body_text):
            print(f"  ! dropped the section {heading!r}: it is a participant roster")
            continue
        if body_text:
            topics.append((heading, body_text))

    if not recap:
        raise ValueError("Could not locate a 'Quick recap' paragraph in the note.")
    if not topics:
        raise ValueError("No topic sections with content found.")

    return {"date": date_iso, "recap": recap, "topics": topics}


def parse_markdown_note(raw: str) -> dict:
    """Parse a markdown/plain-text note whose headings are lines that start
    with #, ## or ###. Zoom's summaries put each topic under ###."""
    title_match = TITLE_RE.search(raw)
    if not title_match:
        raise ValueError("Could not find a `CSOH YYYY-MM-DD` title in the note.")
    date_iso = title_match.group(1)

    lines = [ln.strip() for ln in raw.splitlines()]
    sections: list[tuple[str, list[str]]] = []
    current_heading: str | None = None
    current_body: list[str] = []
    for ln in lines:
        m = re.match(r"^(#{1,3})\s+(.*)$", ln)
        if m:
            if current_heading is not None:
                sections.append((current_heading, current_body))
            # Cleaned like the text under it: a heading is recap text too,
            # and it is copied to the page, the card and the source file.
            current_heading = clean_text(m.group(2))
            current_body = []
        else:
            if current_heading is not None and ln:
                current_body.append(ln)
    if current_heading is not None:
        sections.append((current_heading, current_body))

    recap = ""
    topics: list[tuple[str, str]] = []
    for heading, body in sections:
        body_text = strip_participant_roster(clean_text(" ".join(body)))
        if TITLE_RE.search(heading):
            continue
        if heading.lower() in ("quick recap", "summary") and not recap:
            if heading.lower() == "summary" and not body_text:
                continue
            recap = body_text
            continue
        if body_text and is_roster_section(heading, body_text):
            print(f"  ! dropped the section {heading!r}: it is a participant roster")
            continue
        if body_text:
            topics.append((heading, body_text))

    if not recap:
        raise ValueError("Could not locate a 'Quick recap' section in the note.")
    if not topics:
        raise ValueError("No topic sections with content found.")

    return {"date": date_iso, "recap": recap, "topics": topics}


SOURCE_HINT = (
    "<!-- Saving this file rebuilds the recap page, its card on meetings.html, the feed\n"
    "     and the social card. Keep the \"## Quick recap\" heading. Each section is\n"
    "     published as one paragraph of plain text. The page title keeps up to 52\n"
    "     characters of the headline. Tags are separated by commas. -->"
)
_SOURCE_META_RE = re.compile(r"^(Headline|Tags):\s*(.*)$", re.IGNORECASE)


def source_path(iso: str) -> Path:
    return SOURCE_DIR / f"{iso}.md"


def parse_source_meta(raw: str) -> tuple[str | None, list[str] | None]:
    """Read `Headline:` and `Tags:` from the lines under the `# CSOH <date>`
    heading. Only those lines count: the same words further down are recap
    text. An empty value reads as absent, so the caller falls back to its
    default."""
    headline: str | None = None
    tags: list[str] | None = None
    in_title = False
    for ln in (line.strip() for line in raw.splitlines()):
        heading = re.match(r"^#{1,3}\s+(.*)$", ln)
        if heading:
            if in_title:
                break
            in_title = bool(TITLE_RE.search(heading.group(1)))
            continue
        m = _SOURCE_META_RE.match(ln) if in_title else None
        if not m:
            continue
        value = clean_text(m.group(2))
        if m.group(1).lower() == "headline":
            headline = value or None
        else:
            tags = list(dict.fromkeys(t.strip() for t in value.split(",") if t.strip())) or None
    return headline, tags


def render_source(meeting: dict, headline: str) -> str:
    """The recap as its source file. Written from the parsed meeting, so it
    holds what the page holds and nothing the guards removed."""
    parts = [
        f"# CSOH {meeting['date']}",
        f"Headline: {headline}\nTags: {', '.join(meeting.get('tags') or [])}".rstrip(" "),
        SOURCE_HINT,
        f"## Quick recap\n\n{meeting['recap']}",
    ]
    parts += [f"## {heading}\n\n{body}" for heading, body in meeting["topics"]]
    return "\n\n".join(parts) + "\n"


def resolve_headline_and_tags(
    meeting: dict, raw: str, cli_headline: str | None, cli_tags: list[str]
) -> tuple[str, list[str]]:
    """The command line wins, then the note's own Headline and Tags lines,
    then the first topic heading and no tags."""
    file_headline, file_tags = parse_source_meta(raw)
    tags = [t.strip() for t in cli_tags if t.strip()] or file_tags or []
    headline = ((cli_headline or "").strip() or file_headline or default_headline(meeting)).strip()
    return headline, tags


def parse_note(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    # A note whose first line is a Markdown heading is Markdown, whatever its
    # text mentions: a recap about escaping <div> is not an HTML export.
    starts_as_markdown = raw.lstrip().startswith("#")
    looks_like_html = (not starts_as_markdown and "<" in raw
                       and re.search(r"<(div|h1|h2|p|br)\b", raw, re.IGNORECASE))
    parser = parse_html_note if looks_like_html else parse_markdown_note
    return parser(raw)


def human_date(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return d.strftime("%A, %B %-d, %Y")


def default_headline(meeting: dict) -> str:
    if meeting["topics"]:
        return meeting["topics"][0][0]
    return "Meeting recap"


def truncate(s: str, n: int) -> str:
    """Trim a recap to <= ~n chars for a meta description.

    Prefer ending on a complete sentence: search for the last sentence
    boundary at/under n+5 chars that still leaves at least half the budget.
    Only when the first sentence itself overflows do we fall back to a word
    boundary with a trailing ellipsis to signal truncation."""
    s = " ".join(s.split())
    if len(s) <= n:
        return s
    window = s[: n + 5]
    best = -1
    for m in re.finditer(r'[.!?]["\')\]]?(?=\s|$)', window):
        if m.end() >= n * 0.5:
            best = m.end()
    if best != -1:
        return window[:best].strip()
    return s[: n - 1].rsplit(" ", 1)[0].rstrip(",;:· ") + "…"


def render_article_body(meeting: dict, headline: str) -> str:
    """Render the inner content of <article class="section meeting-page"> for
    a per-meeting page."""
    iso = meeting["date"]
    human = human_date(iso)
    month = iso[:7]
    tags = [month] + list(dict.fromkeys(meeting.get("tags") or []))
    tag_spans = "".join(f'<span class="tag">{h.escape(t)}</span>' for t in tags)
    topic_html = "\n".join(
        f"            <h3>{h.escape(hd)}</h3>\n            <p>{h.escape(bd)}</p>\n"
        for hd, bd in meeting["topics"]
    )
    return (
        f'<h2><time datetime="{iso}">{h.escape(human)}</time> - {h.escape(headline)}</h2>\n'
        f'            <p><strong>Quick recap.</strong> {h.escape(meeting["recap"])}</p>\n'
        f'            <div class="resource-tags meeting-tags">{tag_spans}</div>\n'
        f'            <div class="meeting-topics">\n'
        f'{topic_html}'
        f'            </div>\n'
        f'            <p class="small"><a href="../meetings.html">↑ All meeting recaps</a></p>'
    )


def find_template_page() -> Path:
    """Find the newest recap page on disk to use as the page template
    (preserves CSS/JS version hashes and any cross-cutting page updates).
    When the newest recap is the one being rendered again, the template is
    its own earlier copy."""
    candidates = sorted(
        MEETINGS_DIR.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9].html"),
        reverse=True,
    )
    if not candidates:
        raise RuntimeError(f"No existing meeting pages found in {MEETINGS_DIR}")
    return candidates[0]


def render_full_page(meeting: dict, headline: str, prev_iso: str, next_iso: str) -> str:
    """Build the full HTML for /meetings/YYYY-MM-DD.html by deriving from the
    current newest page."""
    iso = meeting["date"]
    human = human_date(iso)
    body = render_article_body(meeting, headline)
    meta_desc = truncate(meeting["recap"], 155)
    headline_clean = headline[:90]

    pager_parts = []
    if prev_iso:
        pager_parts.append(
            f'<a class="pager-link pager-prev" href="{prev_iso}.html">← Older meeting</a>'
        )
    pager_parts.append(
        '<a class="pager-link pager-index" href="../meetings.html">All meetings</a>'
    )
    if next_iso:
        pager_parts.append(
            f'<a class="pager-link pager-next" href="{next_iso}.html">Newer meeting →</a>'
        )
    pager_html = "\n            ".join(pager_parts)

    template_path = find_template_page()
    template_date = template_path.stem  # YYYY-MM-DD
    out = template_path.read_text(encoding="utf-8")

    template_human = human_date(template_date)
    out = out.replace(template_human, human)
    # Swapping the template's date for this one rewrites every URL and field
    # that carries it: the canonical link, the JSON-LD dates, and the
    # og:image, which then names img/og/meetings/<date>.jpg. That picture
    # does not exist until tools/generate_meeting_og_images.py draws it.
    out = out.replace(template_date, iso)
    # Every replacement below that carries recap text is a function, not a
    # template string. re.sub reads backslashes in a template as its own
    # escapes, so a Windows path in a recap would raise an error and a
    # backslash followed by "n" would become a line break.
    out = re.sub(
        r'<meta name="description" content="[^"]*">',
        lambda mm: f'<meta name="description" content="{h.escape(meta_desc, quote=True)}">',
        out, count=1,
    )
    out = re.sub(
        r'<meta name="keywords" content="[^"]*">',
        lambda mm: f'<meta name="keywords" content="cloud security meeting recap, CSOH, {iso}, Friday Zoom, {h.escape(headline_clean, quote=True)}">',
        out, count=1,
    )
    # Title budget: "<headline> - CSOH Recap" must stay <=65 chars for the
    # SERP pixel budget (the deterministic SEO audit flags anything longer).
    # " - CSOH Recap" is 13 chars, so the headline gets <=52. We drop the
    # trailing date - it's already in the URL, the <h1>, and og/JSON-LD - and
    # truncate at a word boundary so the title never ends mid-phrase. The
    # richer, untruncated headline still lives in JSON-LD and og:title.
    TITLE_SUFFIX = " - CSOH Recap"
    max_headline = 65 - len(TITLE_SUFFIX)
    if len(headline) <= max_headline:
        title_headline = headline
    else:
        title_headline = headline[:max_headline].rsplit(" ", 1)[0].rstrip(" ,;:-")
    out = re.sub(
        r"<title>[^<]*</title>",
        lambda mm: f"<title>{h.escape(title_headline, quote=False)}{TITLE_SUFFIX}</title>",
        out, count=1,
    )
    out = re.sub(
        r'<meta property="og:title" content="[^"]*">',
        lambda mm: f'<meta property="og:title" content="{human} CSOH Recap - {h.escape(headline[:80], quote=True)}">',
        out, count=1,
    )
    out = re.sub(
        r'<meta property="og:description" content="[^"]*">',
        lambda mm: f'<meta property="og:description" content="{h.escape(meta_desc, quote=True)}">',
        out, count=1,
    )
    out = re.sub(
        r'<meta name="twitter:title" content="[^"]*">',
        f'<meta name="twitter:title" content="{human} CSOH Recap">',
        out, count=1,
    )
    out = re.sub(
        r'<meta name="twitter:description" content="[^"]*">',
        lambda mm: f'<meta name="twitter:description" content="{h.escape(meta_desc, quote=True)}">',
        out, count=1,
    )
    # Recap text goes into JSON-LD through json_for_script, never bare
    # json.dumps: the page's visible copy is HTML-escaped, this copy is not.
    headline_json = json_for_script(headline)
    out = re.sub(
        r'"headline":\s*"(?:[^"\\]|\\.)+",',
        lambda mm: f'"headline": {headline_json},',
        out, count=1,
    )
    desc_json = json_for_script(meta_desc)
    out = re.sub(
        r'"description":\s*"(?:[^"\\]|\\.)*"',
        lambda mm: f'"description": {desc_json}',
        out, count=1,
    )
    # Breadcrumb final item (name/item pair). The Apple Notes-generated
    # template uses single quotes around the name, so handle both quote styles.
    name_json = json_for_script(human)
    repl = f'"name": {name_json},\n          "item": "https://csoh.org/meetings/{iso}.html"'
    out = re.sub(
        r"\"name\":\s*['\"][^'\"]+['\"],\s*\n\s*\"item\":\s*\"https://csoh\.org/meetings/[^\"]+\"",
        lambda mm: repl,
        out, count=1,
    )
    out = re.sub(
        r"<h1>[^<]+- Meeting Recap</h1>",
        f"<h1>{human} - Meeting Recap</h1>",
        out, count=1,
    )
    # Hero subtitle <p> immediately after the <h1>.
    #
    # The inner pattern must tolerate markup, not just text: crosslink_pages.py
    # wraps glossary terms in <a class="glossary-link"> inside this subtitle
    # too, and a `[^<]*` would silently fail to match (re.sub with no match is
    # a no-op), leaving the previous meeting's subtitle in place. Match
    # anything up to the closing tag.
    out, n_sub = re.subn(
        r'(<section class="hero hero--compact">.*?<h1>[^<]+</h1>\s*<p>)(?:(?!</p>).)*(</p>)',
        lambda mm: mm.group(1) + h.escape(headline) + mm.group(2),
        out, count=1, flags=re.DOTALL,
    )
    if n_sub != 1:
        raise SystemExit(
            "add_meeting: could not find the hero subtitle <p> to replace. "
            "The template markup changed - fix the pattern rather than "
            "shipping a recap that carries the previous meeting's subtitle."
        )
    out = re.sub(
        r'<li><span aria-current="page">[^<]+</span></li>',
        f'<li><span aria-current="page">{human}</span></li>',
        out, count=1,
    )
    out = re.sub(
        r'(<article class="section meeting-page">\s*)(.*?)(\s*</article>)',
        lambda mm: mm.group(1) + body + mm.group(3),
        out, count=1, flags=re.DOTALL,
    )
    out = re.sub(
        r'(<nav class="incident-pager" aria-label="Other meeting recaps">\s*)(.*?)(\s*</nav>)',
        lambda mm: mm.group(1) + pager_html + mm.group(3),
        out, count=1, flags=re.DOTALL,
    )
    return out


def patch_prev_pager(prev_iso: str, new_iso: str) -> None:
    """Add or update a 'Newer meeting →' link on the older neighbor's page
    (the newest page until now, when the recap is appended as the newest)."""
    p = MEETINGS_DIR / f"{prev_iso}.html"
    if not p.exists():
        return
    txt = p.read_text(encoding="utf-8")
    if re.search(r'class="pager-link pager-next"', txt):
        txt = re.sub(
            r'(<a class="pager-link pager-next" href=")[^"]+(">[^<]*</a>)',
            rf"\g<1>{new_iso}.html\g<2>",
            txt, count=1,
        )
    else:
        txt = re.sub(
            r'(<a class="pager-link pager-index" href="\.\./meetings\.html">All meetings</a>)',
            rf'\1\n            <a class="pager-link pager-next" href="{new_iso}.html">Newer meeting →</a>',
            txt, count=1,
        )
    p.write_text(txt, encoding="utf-8")


def patch_next_pager(next_iso: str, new_iso: str) -> None:
    """Add or update an '← Older meeting' link on the next (newer) page so it
    points back at a newly inserted page. Needed when a meeting is inserted in
    the middle of the timeline, not just appended as the newest."""
    p = MEETINGS_DIR / f"{next_iso}.html"
    if not p.exists():
        return
    txt = p.read_text(encoding="utf-8")
    if re.search(r'class="pager-link pager-prev"', txt):
        txt = re.sub(
            r'(<a class="pager-link pager-prev" href=")[^"]+(">[^<]*</a>)',
            rf"\g<1>{new_iso}.html\g<2>",
            txt, count=1,
        )
    else:
        txt = re.sub(
            r'(<a class="pager-link pager-index" href="\.\./meetings\.html">All meetings</a>)',
            rf'<a class="pager-link pager-prev" href="{new_iso}.html">← Older meeting</a>\n            \1',
            txt, count=1,
        )
    p.write_text(txt, encoding="utf-8")


def find_neighbors(iso: str) -> tuple[str, str]:
    """Return (older_iso, newer_iso): the chronological neighbors of `iso` among
    existing meeting pages. Either may be "" when there is no neighbor on that
    side. This lets a meeting be inserted anywhere in the timeline - not only
    appended as the newest - and still wire its pager to the right pages."""
    others = sorted(
        p.stem
        for p in MEETINGS_DIR.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9].html")
        if p.stem != iso
    )
    older = ""
    newer = ""
    for d in others:
        if d < iso:
            older = d          # ascending list, so the last one below iso wins
        elif d > iso and not newer:
            newer = d          # first one above iso
    return older, newer



def render_card(meeting: dict, headline: str) -> str:
    iso = meeting["date"]
    human = human_date(iso)
    teaser = truncate(meeting["recap"], 240)
    tags = [iso[:7]] + list(dict.fromkeys(meeting.get("tags") or []))
    tags_html = "".join(f'<span class="tag">{h.escape(t)}</span>' for t in tags)
    return (
        f'        <article class="section meeting-card" id="meeting-{iso}">\n'
        f'            <a class="meeting-card-link" href="meetings/{iso}.html">\n'
        f'                <h2><time datetime="{iso}">{h.escape(human)}</time> {h.escape(headline)}</h2>\n'
        f'                <p class="meeting-card-summary">{h.escape(teaser)}</p>\n'
        f'                <div class="resource-tags meeting-tags">{tags_html}</div>\n'
        f'                <span class="meeting-card-cta">Read recap →</span>\n'
        f'            </a>\n'
        f'        </article>'
    )


def update_meetings_index(meeting: dict, headline: str) -> None:
    """Insert or replace the meeting card in meetings.html and refresh counts
    plus the ItemList JSON-LD."""
    import json

    iso = meeting["date"]
    txt = MEETINGS_HTML.read_text(encoding="utf-8")

    # Replace existing card if present, otherwise insert at top.
    card = render_card(meeting, headline)
    existing_card_re = re.compile(
        rf'        <article class="section meeting-card" id="meeting-{re.escape(iso)}">.*?</article>',
        re.DOTALL,
    )
    if existing_card_re.search(txt):
        txt = existing_card_re.sub(lambda mm: card, txt, count=1)
    else:
        # Insert in date-descending position: before the first existing card
        # whose date is older than this one. Falls back to top (newest) or
        # bottom (oldest) as appropriate, so mid-timeline back-fills land in
        # the right slot instead of always at the top.
        card_body = card.lstrip(" ")
        cards = list(re.finditer(
            r'<article class="section meeting-card" id="meeting-([0-9-]+)">.*?</article>',
            txt, re.DOTALL,
        ))
        older = next((m for m in cards if m.group(1) < iso), None)
        if older is not None:
            pos = older.start()
            txt = txt[:pos] + card_body + "\n        " + txt[pos:]
        elif cards:
            pos = cards[-1].end()
            txt = txt[:pos] + "\n        " + card_body + txt[pos:]
        else:
            txt = re.sub(
                r'(<div class="meeting-list">\s*\n)',
                lambda mm: f"{mm.group(1)}{card}\n",
                txt, count=1,
            )

    n_now = len(re.findall(r'<article class="section meeting-card"', txt))

    # Rebuild ItemList JSON-LD positions/numberOfItems.
    ld_match = re.search(
        r'(<script type="application/ld\+json">\s*\{[^{}]*"@type":\s*"ItemList".*?</script>)',
        txt, re.DOTALL,
    )
    if ld_match:
        block = ld_match.group(1)
        # Read each entry back as JSON, so an escape already in the block
        # (a quote, a non-ASCII letter, a "<") is decoded once here and
        # written once below instead of being escaped a second time.
        existing = []
        for em in re.finditer(
            r'\{\s*"@type":\s*"ListItem",\s*"position":\s*\d+,'
            r'\s*"url":\s*("(?:[^"\\]|\\.)*"),\s*"name":\s*("(?:[^"\\]|\\.)*")\s*\}',
            block, re.DOTALL,
        ):
            existing.append((json.loads(em.group(1)), json.loads(em.group(2))))
        new_url = f"https://csoh.org/meetings/{iso}.html"
        new_name = f"{iso}: {headline.replace(chr(34), chr(39))}"
        # Drop any prior entry for this iso (replace path), then re-sort the
        # whole list date-descending so a mid-timeline insert lands in order.
        existing = [(u, n) for (u, n) in existing if iso not in u]
        full = existing + [(new_url, new_name)]

        def _iso_of(url: str) -> str:
            m = re.search(r"/meetings/(\d{4}-\d{2}-\d{2})\.html", url)
            return m.group(1) if m else ""

        full.sort(key=lambda un: _iso_of(un[0]), reverse=True)
        rebuilt = []
        for pos, (url, name) in enumerate(full, start=1):
            rebuilt.append(
                "    {\n"
                '      "@type": "ListItem",\n'
                f'      "position": {pos},\n'
                f"      \"url\": {json_for_script(url)},\n"
                f"      \"name\": {json_for_script(name)}\n"
                "    }"
            )
        items_str = ",\n".join(rebuilt)
        new_block = re.sub(
            r'"numberOfItems":\s*\d+',
            f'"numberOfItems": {len(full)}',
            block, count=1,
        )
        # A function, not a template string: the entries hold JSON escapes,
        # and re.sub would read their backslashes as its own.
        new_block = re.sub(
            r'"itemListElement":\s*\[.*?\]',
            lambda mm: f'"itemListElement": [\n{items_str}\n  ]',
            new_block, count=1, flags=re.DOTALL,
        )
        txt = txt.replace(block, new_block, 1)

    # Counts in copy + meta tags.
    txt = re.sub(r"(notes from )\d+( CSOH sessions)", rf"\g<1>{n_now}\g<2>", txt)
    txt = re.sub(r"(\b)\d+( CSOH sessions)", rf"\g<1>{n_now}\g<2>", txt)
    txt = re.sub(
        r"(\b)\d+( sessions of vendor-neutral practitioner discussion)",
        rf"\g<1>{n_now}\g<2>", txt,
    )
    txt = re.sub(
        r"(Topic-by-topic recaps from )\d+( weekly CSOH sessions)",
        rf"\g<1>{n_now}\g<2>", txt,
    )
    txt = re.sub(
        r'<p class="meeting-count"><span id="visibleMeetings">\d+(</span> meetings)',
        rf'<p class="meeting-count"><span id="visibleMeetings">{n_now}\g<1>',
        txt,
    )

    MEETINGS_HTML.write_text(txt, encoding="utf-8")


def update_sitemap(iso: str) -> None:
    if not SITEMAP_XML.exists():
        return
    txt = SITEMAP_XML.read_text(encoding="utf-8")
    if f"meetings/{iso}.html" in txt:
        return  # Already present; update_sitemap.py refreshes lastmod separately.
    today = dt.date.today().isoformat()
    # Insert before the closing </urlset>.
    block = (
        "  <url>\n"
        f"    <loc>https://csoh.org/meetings/{iso}.html</loc>\n"
        f"    <lastmod>{today}</lastmod>\n"
        "    <changefreq>yearly</changefreq>\n"
        "    <priority>0.5</priority>\n"
        "  </url>\n"
    )
    txt = txt.replace("</urlset>", block + "</urlset>", 1)
    SITEMAP_XML.write_text(txt, encoding="utf-8")


def update_search_index(meeting: dict, headline: str) -> None:
    if not SEARCH_INDEX.exists():
        return
    import json

    data = json.loads(SEARCH_INDEX.read_text(encoding="utf-8"))
    iso = meeting["date"]
    human = human_date(iso).lower()
    parts = [
        f"{human} - {headline.lower()}",
        "quick recap.", meeting["recap"].lower(),
    ]
    for hd, bd in meeting["topics"]:
        parts.append(hd.lower())
        parts.append(bd.lower())
    parts.append(" ".join((iso[:7], *(meeting.get("tags") or []))).lower())
    record = {
        "id": f"meeting-{iso}",
        "text": re.sub(r"\s+", " ", " ".join(parts)).strip(),
    }
    existing = next((i for i, r in enumerate(data) if r["id"] == record["id"]), None)
    if existing is not None:
        data[existing] = record
    else:
        data.insert(0, record)
    SEARCH_INDEX.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")


def regenerate_recaps_feed() -> None:
    """Refresh recaps.xml so the RSS feed never lags the recap index.

    Best-effort: a feed that failed to rebuild should not fail the publish, since
    the recap page itself is already written by this point. The feed can always be
    regenerated on its own with tools/generate_recaps_rss.py.

    The feed is written by the interpreter this script runs under. Run it with
    Python 3.13 or later: an older one writes each double quote in feed text
    as &quot;, which rewrites every item that holds one.
    """
    script = Path(__file__).parent / "generate_recaps_rss.py"
    if not script.exists():
        return
    result = subprocess.run(
        [sys.executable, str(script)], capture_output=True, text=True
    )
    if result.returncode == 0:
        print(f"  {result.stdout.strip()}")
    else:
        print(f"  warning: recaps.xml not regenerated ({result.stderr.strip()})",
              file=sys.stderr)


def stamp_chrome(page: Path) -> None:
    """Give a recap page the canonical nav, header buttons and footer.

    render_full_page() builds each recap from the newest existing one, so the
    new page starts with that page's chrome as it was when it was written. If
    that copy is behind tools/sync_chrome.py, every later recap inherits the
    same stale nav. Stamping here stops the hand-me-down at its source;
    `sync_chrome.py --check` in validate-html.yml is the backstop.
    """
    sys.path.insert(0, str(Path(__file__).parent))
    import sync_chrome

    result = sync_chrome.process(page)
    if result == "skipped":
        print(f"  warning: could not stamp nav/footer on {page.name}: a landmark "
              "sync_chrome.py anchors on is missing", file=sys.stderr)
    elif result == "updated":
        print(f"  stamped current nav and footer onto {page.name}")


def sync_latest_recap_link() -> None:
    """Point the "Latest recap" link on sessions.html at the newest recap.

    The tool reads the newest date from meetings/ rather than taking this
    recap's, so replacing an older recap leaves the link alone. Best-effort for
    the same reason as the feed: the recap is already written. A failure here
    is not silent, because validate-html.yml runs the same tool with --check.
    """
    script = Path(__file__).parent / "sync_latest_recap.py"
    result = subprocess.run(
        [sys.executable, str(script)], capture_output=True, text=True
    )
    if result.returncode == 0:
        print(f"  {result.stdout.strip()}")
    else:
        print(f"  warning: sessions.html latest-recap link not updated "
              f"({result.stderr.strip()})", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Publish a CSOH meeting recap.")
    parser.add_argument("note", type=Path, nargs="?",
                        help="Path to the Apple Notes export (HTML or text)")
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run the roster-guard cases and exit; publishes nothing.",
    )
    parser.add_argument(
        "--headline",
        type=str,
        default=None,
        help="Short headline for the card and h2 (default: first topic heading).",
    )
    parser.add_argument(
        "--tag",
        action="append",
        default=[],
        help="Topical tag to attach (repeatable). Example: --tag AI --tag Conferences",
    )
    parser.add_argument(
        "--write-source",
        action="store_true",
        help="Also write the recap to meetings/src/<date>.md, the file a reviewer "
             "edits. A Headline or Tags line in the note applies unless "
             "--headline or --tag is given.",
    )
    parser.add_argument(
        "--meetings-file",
        type=Path,
        default=MEETINGS_HTML,
        help="Path to meetings.html (default: repo-root meetings.html).",
    )
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()

    if args.note is None:
        parser.error("a note path is required unless --self-test is given")
    if not args.note.exists():
        print(f"Error: {args.note} not found", file=sys.stderr)
        return 1

    try:
        meeting = parse_note(args.note)
    except ValueError as exc:
        print(f"Error parsing note: {exc}", file=sys.stderr)
        return 1

    headline, meeting["tags"] = resolve_headline_and_tags(
        meeting, args.note.read_text(encoding="utf-8"), args.headline, args.tag)

    iso = meeting["date"]
    if args.write_source:
        # Written before the page, from the parsed note, so the file a
        # reviewer opens holds exactly the text the page is rendered from.
        SOURCE_DIR.mkdir(exist_ok=True)
        source_path(iso).write_text(render_source(meeting, headline), encoding="utf-8")
        print(f"Wrote {source_path(iso).relative_to(REPO_ROOT)}")
    # Wire the pager to the meeting's actual chronological neighbors, so a
    # back-filled recap can be inserted anywhere in the timeline (not only
    # appended as the newest).
    older_iso, newer_iso = find_neighbors(iso)

    page = render_full_page(meeting, headline, prev_iso=older_iso, next_iso=newer_iso)
    out_path = MEETINGS_DIR / f"{iso}.html"
    action = "Replaced" if out_path.exists() else "Wrote"
    out_path.write_text(page, encoding="utf-8")
    print(f"{action} {out_path.relative_to(REPO_ROOT)}")
    stamp_chrome(out_path)

    if older_iso:
        patch_prev_pager(older_iso, iso)
        print(f"  patched {older_iso}.html pager → next={iso}")
    if newer_iso:
        patch_next_pager(newer_iso, iso)
        print(f"  patched {newer_iso}.html pager → prev={iso}")

    update_meetings_index(meeting, headline)
    update_sitemap(iso)
    update_search_index(meeting, headline)
    print("  updated meetings.html, sitemap.xml, meetings-search-index.json")
    regenerate_recaps_feed()
    sync_latest_recap_link()
    return 0


if __name__ == "__main__":
    sys.exit(main())
