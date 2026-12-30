#!/usr/bin/env python3
"""Publish meeting recaps from Zoom AI Companion meeting summaries.

Zoom's AI Companion writes a summary of a meeting after it ends. This script
lists the summaries on the Zoom account, keeps the "Cloud Security Office
Hours" sessions that started on a Friday around 7am Pacific, and
cross-references with what's already on meetings.html. For every NEW date
it fetches the summary content, strips what must not be published
(build_markdown), infers tags, and runs tools/add_meeting.py on the result.
add_meeting.py writes the recap page, meetings/YYYY-MM-DD.html, and updates
the files that list recaps.

.github/workflows/publish-recaps.yml runs this every Saturday and opens a
pull request with what it wrote. Run it by hand to work on the rules here.
It needs the Zoom credentials ZOOM_ACCOUNT_ID, ZOOM_CLIENT_ID and
ZOOM_CLIENT_SECRET, from the environment or from .env at the repo root.

A recap under review has a source file, meetings/src/YYYY-MM-DD.md, that a
reviewer may have edited. A date with a source file is published from that
file, and Zoom is not asked for it (see plan_dates).

Text that narrates the call itself (music on a screen share, microphone
trouble) is flagged for a rewrite and still published (see CHATTER_RULES).
--review-notes PATH writes the flagged recaps to a file, which the workflow
puts at the top of the pull request.

Each summary is staged at /tmp/csoh-backfill/csoh-YYYY-MM-DD.md, in a
directory only the current user can read, on its way to add_meeting.py.

Exit codes: 0 when every planned date was published, 1 when the Zoom
credentials are missing, 2 when at least one date could not be published
(the others were). publish-recaps.yml treats 0 and 2 as success.

Notes on de-duplication within a single Friday: Zoom AI Companion often
produces multiple summary records per meeting when the host stopped and
restarted the session. This script picks the LONGEST-duration summary on each
Friday (typically the main morning block), falling back to shorter
fragments only if the longest one has empty content.

Required Zoom Server-to-Server (S2S) OAuth scopes, beyond the ones
fetch_zoom_transcript.py needs:
    meeting:read:list_summaries:admin
    meeting:read:list_meetings:admin
    meeting:read:summary:admin

Usage:
    # Dry run: list what would be added and change nothing in the repo.
    # It still signs in to Zoom and stages each summary under /tmp.
    python3 tools/backfill_zoom_summaries.py --dry-run

    # Full backfill (default: skip dates already on page)
    python3 tools/backfill_zoom_summaries.py

    # Limit to N new meetings (useful to preview format on a small sample)
    python3 tools/backfill_zoom_summaries.py --limit 3

    # Replace existing dates too (will clobber Apple-Notes-sourced content)
    python3 tools/backfill_zoom_summaries.py --replace-existing

    # Check tag inference, the chatter guard and the run plan against
    # planted cases (no Zoom access)
    python3 tools/backfill_zoom_summaries.py --self-test
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_zoom_transcript as z  # noqa: E402
import rebuild_recaps  # noqa: E402


REPO_ROOT = Path(__file__).resolve().parent.parent
MEETINGS_HTML = REPO_ROOT / "meetings.html"
PACIFIC = ZoneInfo("America/Los_Angeles")

# Keyword → tag. Multiple tags can attach, in this order, up to max_tags.
# Keywords are matched case-insensitively against overview + topic headings,
# as whole words: see _keyword_re for what a keyword does and doesn't match.
#
# Whole-word matching does not catch inflections, so the forms the published
# recaps use are listed explicitly: "welcomed", "exploitation", "patching",
# "OpenAI", "1Password". Plurals need no entry of their own.
TAG_RULES: list[tuple[str, list[str]]] = [
    ("AI", ["ai", "llm", "genai", "openai", "claude", "chatgpt", "gemini", "copilot", "mythos", "generative ai"]),
    ("Supply Chain", ["supply chain", "dependency", "npm", "pypi", "dependabot", "package", "trivy", "chainguard", "maintainer"]),
    ("Vulnerabilities", ["vulnerability", "vulnerabilities", "cve", "zero-day", "zero day", "exploit", "exploited", "exploitation", "rce", "xss", "injection", "patch", "patching"]),
    ("Conferences", ["rsa", "rsac", "black hat", "def con", "defcon", "keynote", "conference"]),
    ("Governance", ["policy as code", "compliance", "grc", "fedramp", "audit", "auditor", "sbom", "policy", "governance"]),
    ("Guest Speaker", ["presented", "presentation", "talk on", "guest speaker", "spoke on", "demo"]),
    ("Passwords", ["password", "1password", "mfa", "multi-factor", "multifactor", "authentication"]),
    ("Insider Threats", ["insider threat", "malicious insider"]),
    ("SBOM", ["sbom", "software bill of materials"]),
    ("GitHub Actions", ["github actions", "workflow"]),
    ("Education", ["certification", "degree", "omscs", "homeschool", "homeschooling", "teach", "teaching"]),
    ("Community", ["welcome", "welcomed", "introduction", "new participant", "new member", "anniversary"]),
    ("Industry News", ["news", "acquisition", "acquired", "merger", "layoff"]),
    ("Anniversary", ["anniversary"]),
]


def _keyword_re(keyword: str) -> re.Pattern[str]:
    """Whole-word pattern for one TAG_RULES keyword.

    A substring test fires inside unrelated words: "rsa" in "conversation",
    "universal" and "adversarial" would tag Conferences, "ai" in "said",
    "training" and "email" would tag AI, and "rce" in "source" would tag
    Vulnerabilities. So a keyword has to match whole words. It also matches
    its plural, so "conference" finds "conferences".

    Inside a keyword, a space or hyphen matches any run of spaces or hyphens,
    or none at all: "def con" matches "DEF CON", "Def-Con" and "DEFCON", and
    "zero-day" matches "zero day".
    """
    words = re.split(r"[\s-]+", keyword.strip())
    body = r"[\s-]*".join(re.escape(w) for w in words)
    return re.compile(rf"\b{body}(?:s|es)?\b", re.IGNORECASE)


TAG_PATTERNS: list[tuple[str, list[re.Pattern[str]]]] = [
    (tag, [_keyword_re(k) for k in keywords]) for tag, keywords in TAG_RULES
]


def pacific_info(iso_utc: str):
    if not iso_utc:
        return None
    if iso_utc.endswith("Z"):
        iso_utc = iso_utc[:-1] + "+00:00"
    try:
        d = dt.datetime.fromisoformat(iso_utc).astimezone(PACIFIC)
    except ValueError:
        return None
    return d


def is_csoh_friday_summary(s: dict, target_hour: int = 7, slack_min: int = 90) -> bool:
    topic = s.get("meeting_topic") or ""
    if "cloud security office hours" not in topic.lower():
        return False
    d = pacific_info(s.get("meeting_start_time", ""))
    if d is None or d.strftime("%a") != "Fri":
        return False
    mins = d.hour * 60 + d.minute
    return abs(mins - target_hour * 60) <= slack_min


def list_all_summaries(token: str, start_date: dt.date, end_date: dt.date) -> list[dict]:
    """Paginate monthly windows (Zoom caps each request at ~1 month)."""
    all_s: list[dict] = []
    seen: set[str] = set()
    window_start = start_date
    while window_start <= end_date:
        window_end = min(end_date, window_start + dt.timedelta(days=30))
        next_page_token = ""
        while True:
            params = {
                "from": window_start.isoformat() + "T00:00:00Z",
                "to": window_end.isoformat() + "T23:59:59Z",
                "page_size": 50,
            }
            if next_page_token:
                params["next_page_token"] = next_page_token
            try:
                data = z.api_get("/meetings/meeting_summaries", token, params)
            except urllib.error.HTTPError as exc:
                print(
                    f"[warn] {window_start}..{window_end}: HTTP {exc.code} {exc.reason}",
                    file=sys.stderr,
                )
                break
            for s in data.get("summaries", []):
                key = s.get("meeting_uuid") or ""
                if not key or key in seen:
                    continue
                seen.add(key)
                all_s.append(s)
            next_page_token = data.get("next_page_token", "")
            if not next_page_token:
                break
        window_start = window_end + dt.timedelta(days=1)
    return all_s


def fetch_summary_detail(token: str, uuid: str) -> dict:
    enc = urllib.parse.quote(urllib.parse.quote(uuid, safe=""), safe="")
    return z.api_get(f"/meetings/{enc}/meeting_summary", token)


def infer_tags(text: str, max_tags: int = 4) -> list[str]:
    picked: list[str] = []
    for tag, patterns in TAG_PATTERNS:
        if any(p.search(text) for p in patterns):
            picked.append(tag)
        if len(picked) >= max_tags:
            break
    if not picked:
        picked = ["Community"]
    return picked


# Planted cases for infer_tags, run by --self-test.
#
# Both halves are load-bearing. Most "must not" cases are words that contain
# a keyword without being one ("conversation" contains "rsa"), which a
# substring test would tag. The "must" cases are what whole-word matching
# could break if it were too strict: phrases, joined and hyphenated spellings,
# plurals, and the inflections listed in TAG_RULES.
TAG_CASES: list[tuple[str, str, str, bool]] = [
    # (label, text, tag, must the tag attach?)
    ("RSA Conference", "Planning a meetup at the RSA Conference", "Conferences", True),
    ("RSA as the event", "Lessons from events like RSA and Black Hat", "Conferences", True),
    ("RSAC", "Meeting up at RSAC", "Conferences", True),
    ("Black Hat", "Takeaways from Black Hat briefings", "Conferences", True),
    ("DEF CON, spaced", "Badges and villages at DEF CON", "Conferences", True),
    ("DEFCON, joined", "Stories from DEFCON this year", "Conferences", True),
    ("Def-Con, hyphenated", "Villages at Def-Con", "Conferences", True),
    ("plural","Why security conferences feel different now", "Conferences", True),
    ("AI agents", "Securing AI agents that call tools", "AI", True),
    ("AI, hyphenated", "AI-driven triage in the SOC", "AI", True),
    ("OpenAI", "OpenAI's disclosure of the incident", "AI", True),
    ("LLMs", "Guardrails for LLMs in production", "AI", True),
    ("policy as code", "Adopting policy as code with OPA", "Governance", True),
    ("policy-as-code", "A policy-as-code rollout", "Governance", True),
    ("auditors", "What the auditors asked for", "Governance", True),
    ("zero-days", "Two zero-days in the edge appliance", "Vulnerabilities", True),
    ("exploitation", "Active exploitation of an old bug", "Vulnerabilities", True),
    ("patching", "Patching cadence for edge devices", "Vulnerabilities", True),
    ("1Password", "Moving the team to 1Password", "Passwords", True),
    ("teaching", "Teaching cloud security to students", "Education", True),
    # Community is also the fallback for text that matches nothing, so this
    # case names AI too: "welcomed" has to attach Community on its own.
    ("welcomed", "Shawn welcomed everyone before the AI discussion", "Community", True),
    # --- controls: substring hits that must not attach ---
    ("'conversation' is not RSA", "A long conversation about IAM roles", "Conferences", False),
    ("'universal' is not RSA", "A universal logging schema", "Conferences", False),
    ("'adversarial' is not RSA", "Adversarial testing of detection rules", "Conferences", False),
    ("'anniversary' is not RSA", "The community's second anniversary", "Conferences", False),
    # A whole word in the wrong sense. "sector" is not a keyword: it would
    # stand for the SecTor conference, but recaps use the word in "tech
    # sector" and "cybersecurity sector".
    ("'tech sector' is not SecTor", "Layoffs across the tech sector", "Conferences", False),
    ("'said' is not AI", "Shawn said the audit went well", "AI", False),
    ("'training' is not AI", "Security awareness training for staff", "AI", False),
    ("'email' is not AI", "Phishing email reporting", "AI", False),
    ("'supply chain' is not AI", "Supply chain attacks on build systems", "AI", False),
    ("'source' is not RCE", "Open source tooling for posture checks", "Vulnerabilities", False),
    ("'represented' is not 'presented'", "Every cloud was represented", "Guest Speaker", False),
]


def _tag_self_test() -> int:
    """Prove both directions of the keyword matching before anyone trusts it."""
    failures = []
    for label, text, tag, should_attach in TAG_CASES:
        attached = tag in infer_tags(text, max_tags=len(TAG_RULES))
        if attached != should_attach:
            failures.append(f"{label}: {tag} attached={attached}, wanted {should_attach}")
        print(f"  {'attach' if attached else '  --  '}  {tag:<15} {label}")
    n_attach = sum(1 for c in TAG_CASES if c[3])
    print()
    if failures:
        for f in failures:
            print(f"  FAIL: {f}", file=sys.stderr)
        return 1
    print(f"✓ tag inference: {len(TAG_CASES)} cases correct "
          f"({n_attach} must attach, {len(TAG_CASES) - n_attach} must not)")
    return 0


def _chatter_self_test() -> int:
    """Prove the chatter guard flags each planted shape, under the right label,
    and leaves every benign control alone."""
    failures = []
    for label, text, wanted in CHATTER_CASES:
        got = chatter_findings(f"# CSOH 2000-01-07\n\n## Quick recap\n\n{text}\n")
        if got != wanted:
            failures.append(f"{label}: flagged {got or 'nothing'}, wanted {wanted or 'nothing'}")
        print(f"  {'FLAG' if got else 'keep'}  {label}")
    n_flag = sum(1 for c in CHATTER_CASES if c[2])
    print()
    if failures:
        for f in failures:
            print(f"  FAIL: {f}", file=sys.stderr)
        return 1
    print(f"✓ chatter guard: {len(CHATTER_CASES)} cases correct "
          f"({n_flag} flagged, {len(CHATTER_CASES) - n_flag} benign controls)")
    return 0


def _plan_self_test() -> int:
    """Which dates a run publishes, and which it takes from a source file."""
    failures = []

    def check(ok: bool, what: str) -> None:
        print(f"  {'ok  ' if ok else 'FAIL'}  {what}")
        if not ok:
            failures.append(what)

    zoom = {"2026-01-02", "2026-01-09", "2026-01-16"}
    published = {"2026-01-02"}
    check(plan_dates(zoom, published, set(), False) == [("2026-01-16", False), ("2026-01-09", False)],
          "plan: unpublished Zoom dates are fetched, newest first")
    check(plan_dates(zoom, published, {"2026-01-09"}, False) == [("2026-01-16", False), ("2026-01-09", True)],
          "plan: an unpublished date with a source file is taken from the file")
    check(plan_dates(zoom, published, {"2026-01-23"}, False)[0] == ("2026-01-23", True),
          "plan: a source file is published even when Zoom lists no summary for its date")
    check(plan_dates(zoom, published, {"2026-01-02"}, False) == [("2026-01-16", False), ("2026-01-09", False)],
          "control: a published date is skipped, source file or not")
    check(plan_dates(zoom, published, {"2026-01-09", "2026-01-23"}, True)
          == [("2026-01-16", False), ("2026-01-09", False), ("2026-01-02", False)],
          "plan: --replace-existing fetches every Zoom date and reuses no source file")
    check(writes_source("2026-01-09", published, set()) and writes_source("2026-01-02", published, {"2026-01-02"}),
          "source: written for a new recap, and rewritten where one exists")
    check(not writes_source("2026-01-02", published, set()),
          "control: replacing a published recap that has no source file writes none")

    import tempfile

    good = "# CSOH {d}\n\nHeadline: H\nTags: AI\n\n## Quick recap\n\nReal recap.\n\n## IAM\n\nReal topic.\n"
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "meetings" / "src"
        src.mkdir(parents=True)
        (src / "2026-01-09.md").write_text(good.format(d="2026-01-09"), encoding="utf-8")
        check(source_problem(Path(tmp), "2026-01-09") is None,
              "control: a source file that reads as its own date has no problem")
        (src / "2026-01-09.md").write_text(good.format(d="2026-01-02"), encoding="utf-8")
        problem = source_problem(Path(tmp), "2026-01-09")
        check(problem is not None and "2026-01-02" in problem,
              "source: a file whose title names another date is refused, not published over that date")
        (src / "2026-01-09.md").write_text("# CSOH 2026-01-09\n\n## IAM\n\nNo recap.\n", encoding="utf-8")
        check(source_problem(Path(tmp), "2026-01-09") is not None,
              "source: a file with no Quick recap section is refused")

    # The guard reads a reused source file whole, so the lines add_meeting.py
    # puts around the recap must trip no rule, and the recap's own text must
    # still trip the rule it would in Zoom's markdown.
    render = rebuild_recaps.add_meeting.render_source
    clean = {"date": "2000-01-07", "recap": "The group compared SCPs and permission boundaries.",
             "topics": [("IAM", "Ann walked through a deny-by-default policy.")], "tags": ["AI"]}
    check(chatter_findings(render(clean, "IAM guardrails")) == [],
          "control: a source file with clean recap text is not flagged")
    flagged_text = next(text for _, text, wanted in CHATTER_CASES if wanted)
    check(chatter_findings(render({**clean, "recap": flagged_text}, "IAM guardrails")) != [],
          "source: chatter in a reused source file is still flagged")

    print()
    if failures:
        for f in failures:
            print(f"  FAIL: {f}", file=sys.stderr)
        return 1
    print("✓ run plan: fetched dates, reused source files, when a source is written")
    return 0


def run_self_test() -> int:
    """Run every planted-case suite. Each runs even if an earlier one fails, so
    one broken suite cannot hide the state of the other."""
    results = [_tag_self_test(), _chatter_self_test(), _plan_self_test()]
    return 1 if any(results) else 0


NOISE_TITLE_RE = re.compile(
    r'\b('
    r'music sharing'
    r'|audio clip[s]?'
    r'|sharing audio'
    r'|sharing music'
    r'|audio sharing session'
    r'|audio (?:and|&) chat'
    r'|audio reflections'
    r'|nonsensical (?:transcript|discussion|content|meeting)'
    r'|incoherent (?:rambling|monologue|discussion|transcript|meeting|song|conversation|lyric)'
    r'|rambling (?:without|with no) (?:clear|decisions|focus|topic)'
    r"|shawn(?:&#x27;|\u2019|')s disjointed"
    r'|disjointed (?:and (?:fragmented|unclear) )?'
    r'(?:discussion|conversation|monologue|meeting|transcript|thought)'
    r'|(?:provocative|song|incoherent|disjointed) lyrics?'
    r'|song lyric (?:and|discussion)'
    r'|lively discussion with music and camaraderie'
    r'|informal greeting and weather'
    r'|music discussion(?! at)'
    r'|opening greetings? (?:and|&) (?:music|chat)'
    r'|shawn listens to music'
    r'|listens to music quietly'
    r'|stream of consciousness'
    r'|indecipherable (?:meeting|discussion|transcript)'
    r'|bilingual text display'
    r'|(?:multilingual |)song medley'
    r'|warm-?up session'
    r'|philosophical (?:and )?poetic|poetic musings'
    r'|emotional connection (?:and|&)'
    r'|cybersecurity music video'
    r'|music performance'
    r'|personal songs?'
    r'|songs? and reflections'
    r')\b',
    re.IGNORECASE,
)

NOISE_BODY_RE = re.compile(
    r'\b('
    r'no significant decisions or action items'
    r'|(?:no|lacks) clear decisions[,]? action items[,]? or substantial'
    r'|no clear decisions[,]? alignments[,]? (?:or )?action items'
    r'|without a coherent topic'
    r'|without more context or a clearer (?:discussion topic|structure)'
    r'|lacks a clear discussion'
    r'|lacks a clear focus'
    r'|doesn[\u2019\']t contain any substantive discussion'
    r'|do(?:es)?n[\u2019\']t (?:have|seem to have) a clear (?:focus|topic|discussion)'
    r'|no clear discussion topic'
    r"|it[\u2019\']s (?:not possible|difficult) to provide a meaningful summary"
    r'|disjointed (?:collection|sequence|conversation|set|series|and fragmented conversation|monologue) '
    r'(?:of (?:phrases|sentences|words|greetings|comments|messages)|with )'
    r'|series of greetings and pleasantries'
    r'|series of audio clips'
    r'|mix of audio (?:clips|and chat)'
    r'|recording of [Ss]hawn [Nn]unley (?:performing|sharing)'
    r'|playing various tracks'
    r'|largely incoherent and lacked clear discussion'
    r'|recites lyrics from various songs'
    r'|stream of consciousness'
    r'|monologue or song lyrics'
    r"|no decisions[,]? action items[,]? or meaningful content can be summarized"
    r'|nonsensical (?:phrases|lyrics|content)'
    r'|mostly nonsensical'
    r'|not possible to provide a meaningful summary'
    r"|isn[\u2019\']t possible to provide a meaningful summary"
    r'|rather than a (?:real|meaningful|coherent) (?:meeting|discussion|conversation)'
    r'|without a (?:real|coherent) (?:topic|focus|discussion|conversation)'
    r'|rambling incoherently'
    r'|no meaningful conversation captured'
    r'|there does not seem to be any substantive content'
    r'|lyrics do not seem to convey any clear'
    r'|before any substantial business was addressed'
    r'|enjoy(?:ing|ed)? the music and camaraderie'
    r'|joining in the chorus'
    r'|audio clips and messages, including music'
    r'|listening to music and occasionally'
    r'|no substantive discussion or decisions seem to have taken place'
    r'|screen-?share (?:appears to )?display(?:s|ing)? (?:a (?:mix|series) of |what appears to be )?(?:song lyrics|disconnected|a poem)'
    r'|performs a medley (?:of |)'
    r'|reciting song lyrics'
    r'|warming up for (?:a |the )meeting (?:or |)(?:presentation )?by singing'
    r'|philosophical and poetic (?:statements|musings)'
    r'|feelings of loneliness (?:and longing|)'
    r'|expressed (?:his |her |)feelings about a past relationship'
    r'|random with recurring phrases'
    r'|song lyrics, greetings, and disconnected phrases'
    r'|lively discussion, filled with music'
    r'|no substantive discussion, decisions, or action items were captured'
    r'|shared audio of (?:personal )?songs'
    r'|lyrics from songs like'
    r'|thoughts expressed through music'
    r')',
    re.IGNORECASE,
)


def _strip_noise_sections(markdown: str) -> str:
    """Remove ### subsections that look like AI-gave-up or music-chitchat
    summaries (the ones the Zoom transcript pulls from intro music or
    quiet meetings). Each subsection runs from `### Heading\\n` up to the
    next `### ` or end of file."""
    section_re = re.compile(
        r'(?P<full>^### (?P<heading>[^\n]+)\n(?P<body>(?:(?!^### ).*\n?)+))',
        re.MULTILINE,
    )

    def maybe_strip(m: re.Match) -> str:
        heading = m.group("heading").strip()
        body = m.group("body").strip()
        if NOISE_TITLE_RE.search(heading) or NOISE_BODY_RE.search(body):
            return ""
        return m.group("full")

    return section_re.sub(maybe_strip, markdown)


def _strip_action_item_sections(markdown: str) -> str:
    """Remove the per-attendee subsections Zoom emits under "Next steps".

    Those bodies are bullets linking to private tasks.zoom.us action-item URLs,
    which are meaningless to a reader and name individuals against a to-do. The
    "## Next steps" heading strip in build_markdown cannot reach them: its match
    stops at the first "### " child, orphaning every subsection beneath it. Key
    off the tasks.zoom.us URL instead, which appears nowhere else in a summary.
    """
    section_re = re.compile(
        r'(?P<full>^### (?P<heading>[^\n]+)\n(?P<body>(?:(?!^### ).*\n?)+))',
        re.MULTILINE,
    )

    def maybe_strip(m: re.Match) -> str:
        return "" if "tasks.zoom.us" in m.group("body") else m.group("full")

    return section_re.sub(maybe_strip, markdown)


# Zoom narrating the call instead of the discussion: the host's screen-share
# audio, a microphone that failed, who flew in overnight, the recording notice.
# The strippers above see only ### subsections, and this lands mostly in the
# quick recap, where nothing can be cut safely. A quick recap is often one
# paragraph, and the chatter shares sentences with the real opening ("the
# host then opened the session, noted that Bo was present after a midnight
# flight, and asked if anyone new wanted to introduce themselves"), so dropping
# sentences would leave half-sentences or an empty recap that reads as
# finished. These rules therefore FLAG rather than strip: the recap still
# publishes, and main() writes the date to the --review-notes file, which
# publish-recaps.yml puts at the top of the publish PR as needing a rewrite.
#
# Each rule is (label, pattern). The label is what the PR names, and the PR
# never quotes Zoom's text. Keep the patterns narrow: a recap that discusses a
# music-streaming breach, audio deepfakes, an AI project that writes song
# lyrics, or Session Manager recording is real content. NOISE_TITLE_RE is not
# reused here for that reason: its "song lyrics" alternative fires on a real
# topic about using AI to write lyrics. CHATTER_CASES holds both kinds; run
# --self-test after any edit.
CHATTER_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("screen-share audio or music", re.compile(
        r"\baudio from [^.]{0,60}?\bscreen-?shar"
        r"|\bscreen-?shar\w* (?:audio|music|songs?)\b"
        r"|\bscreen[- ]?share display(?:s|ed|ing)? [^.]{0,40}?\blyrics\b"
        r"|\bplay(?:ed|ing|s)? (?:several |some |a few |various |a series of "
        r"|a medley of |a number of )?(?:songs?|music|tracks|tunes)\b"
        r"|\b(?:shar|play)(?:es|ed|ing) (?:audio clips|music)\b"
        r"|\bmusic sharing\b"
        r"|\brecitation of (?:song )?lyrics\b"
        r"|\bsongs? (?:including|such as|like)\b"
        r"|\bmusic (?:ended|stopped|faded|cut out|continued|was playing)\b",
        re.IGNORECASE)),
    ("audio or microphone trouble", re.compile(
        r"\bwrong (?:microphone|mic|audio (?:input|device|source))\b"
        r"|\b(?:microphone|mic|audio) (?:issues?|problems?|trouble|difficulties|glitch(?:es)?)\b"
        r"|\b(?:difficulties|trouble|problems|issues) with (?:the |his |her |their )?"
        r"(?:audio|microphone|mic)\b"
        r"|\b(?:difficulties|trouble|problems|issues) with the sound\b"
        # "could not hear back from the vendor" is ordinary prose.
        r"|\b(?:could not|couldn[’']t|(?:was|were) unable to|can[’']t|cannot) hear\b"
        r"(?! (?:back|from|about|of)\b)",
        re.IGNORECASE)),
    ("travel remark", re.compile(
        r"\b(?:midnight|red-?eye|overnight|late-night) flight\b", re.IGNORECASE)),
    # "the meeting", never "the session" or "the call": Session Manager
    # sessions and vishing calls are recorded in real recap topics.
    ("recording notice", re.compile(
        r"\b(?:the|this) meeting (?:was|is) being recorded\b", re.IGNORECASE)),
]


def chatter_findings(markdown: str) -> list[str]:
    """Labels of the CHATTER_RULES that the publishable recap text trips, in
    rule order. Reads everything after the H1, so it covers the quick recap and
    any topic subsection the strippers kept."""
    body = re.sub(r"\A# [^\n]*\n", "", markdown)
    return [label for label, rx in CHATTER_RULES if rx.search(body)]


def review_note(date: str, chatter: list[str]) -> str:
    """One flagged recap, as --review-notes writes it. `rebuild_recaps.py
    --review-notes` accepts this form and no other, so change them together."""
    return f"`meetings/{date}.html`: {'; '.join(chatter)}"


# Planted cases for chatter_findings, run by --self-test.
#
# The flagged cases are sentences of the shape Zoom wrote into a published
# quick recap, plus the audio-trouble and music narration found in earlier
# published recaps. The controls are what the patterns could plausibly catch
# by mistake. The AI-lyrics control is the wording of a real recap topic, and
# the controls marked live are prose on the site.
CHATTER_CASES: list[tuple[str, str, list[str]]] = [
    # (label, recap text, labels that must fire; [] means must not flag)
    ("screen-share audio playing songs",
     "The meeting began with a long period of audio from the host's "
     "screen-sharing, which played several songs including \"The Next Episode\".",
     ["screen-share audio or music"]),
    ("music ended, attendees could not hear the host",
     "After the music ended, Ann, Bo, and Cy noted they could not hear the host.",
     ["screen-share audio or music", "audio or microphone trouble"]),
    ("wrong microphone",
     "The host explained that their Mac had selected the wrong microphone.",
     ["audio or microphone trouble"]),
    ("midnight flight",
     "The host then opened the session, noted that Bo was present after a "
     "midnight flight, and asked if anyone new wanted to introduce themselves.",
     ["travel remark"]),
    ("recording reminder",
     "Cy asked a question, and Di reminded the group that the meeting "
     "was being recorded.",
     ["recording notice"]),
    ("technical difficulties with audio",
     "The meeting included technical difficulties with audio at the beginning.",
     ["audio or microphone trouble"]),
    ("technical issues with audio",
     "The team discussed updates, including technical issues with audio during "
     "the meeting.",
     ["audio or microphone trouble"]),
    ("sharing audio clips",
     "The meeting began with the host sharing audio clips with abstract lyrics.",
     ["screen-share audio or music"]),
    ("music sharing",
     "The meeting began with casual conversation and music sharing before "
     "transitioning to IAM.",
     ["screen-share audio or music"]),
    ("recitation of song lyrics",
     "The meeting began with a recitation of song lyrics and casual conversation.",
     ["screen-share audio or music"]),
    ("screen share displaying lyrics",
     "At the start there is a screen share displaying what appears to be song lyrics.",
     ["screen-share audio or music"]),
    ("chatter in a kept topic subsection",
     "Real opening.\n\n### Cloud Security Office Hours Discussion\n\nThe "
     "meeting included technical difficulties with audio at the beginning.",
     ["audio or microphone trouble"]),
    # --- controls: none of these may be flagged ---
    ("music-streaming breach",
     "Members discussed a breach at a music streaming service that exposed "
     "account emails.", []),
    ("audio deepfakes",
     "The group looked at audio deepfakes used to impersonate a CFO on a call.", []),
    ("AI project that writes song lyrics (recap prose)",
     "Ann shared a personal project of using AI to create song lyrics.", []),
    ("'played a role' (live prose)",
     "Analysts assess that AI-assisted workflows played a role in the intrusion.", []),
    ("presenter audio check (live present.html prose)",
     "Test your share and audio a few minutes before we start.", []),
    ("Session Manager recording",
     "Session Manager sessions are being recorded to S3 for audit.", []),
    ("vishing call recorded",
     "The caller told the help desk the call was being recorded.", []),
    ("could not hear back",
     "The team could not hear back from the vendor for three weeks.", []),
    ("free flight from a chatbot (live prose)",
     "Someone tricked a customer-service chatbot into giving them a free flight.", []),
    ("voicemail greeting recorded (live prose)",
     "Mitnick recorded an out-of-office greeting in his own voice.", []),
    ("microphone permissions",
     "Mobile apps that request microphone permissions they never use.", []),
    ("sound design",
     "The panel praised a sound problem statement for the threat model.", []),
]


def build_markdown(summary: dict, pacific_date: str) -> str:
    content = summary.get("summary_content", "").strip()
    if not content:
        raise ValueError("empty summary_content")
    # Strip Zoom's "Next steps" section first - those entries reference private
    # tasks.zoom.us action-item URLs and are mostly noise on a public page.
    # Stop at the next heading (## or ###).
    content = re.sub(
        r"^## Next steps\s*\n(?:(?!^#{2,3} ).*\n)*",
        "",
        content,
        flags=re.MULTILINE,
    )
    # Normalize: the content has "## Summary" preceding "### Topic" subheadings.
    # add_meeting.py's markdown parser treats h1/h2/h3 equally, so that works out
    # (the empty "## Summary" body is skipped by the parser), but we prepend the
    # required H1 and strip the redundant "## Summary" divider.
    content = re.sub(r"^## Summary\s*\n", "", content, flags=re.MULTILINE)
    # Strip the per-attendee action-item subsections orphaned by that removal.
    content = _strip_action_item_sections(content)
    # Strip music chitchat / AI-gave-up subsections (intro music, etc.).
    content = _strip_noise_sections(content)
    return f"# CSOH {pacific_date}\n\n{content.strip()}\n"


def already_on_page() -> set[str]:
    txt = MEETINGS_HTML.read_text(encoding="utf-8")
    return set(re.findall(r'id="meeting-(\d{4}-\d{2}-\d{2})"', txt))


def plan_dates(
    candidates: set[str], on_page: set[str], sources: set[str], replace_existing: bool
) -> list[tuple[str, bool]]:
    """(date, take it from its source file) for each date this run publishes,
    newest first.

    A recap under review has a source file, meetings/src/<date>.md, that a
    reviewer may have edited. Such a date is published from that file and
    Zoom is not asked for it again, so the edits survive a later run. A
    source file counts even when Zoom lists no summary for its date.
    --replace-existing means "regenerate from Zoom", so it reuses none."""
    if replace_existing:
        return [(d, False) for d in sorted(candidates, reverse=True)]
    return [(d, d in sources) for d in sorted((candidates | sources) - on_page, reverse=True)]


def writes_source(date: str, on_page: set[str], sources: set[str]) -> bool:
    """A new recap gets a source file, and an existing one is kept in step
    with the page. A published recap with no source file gets none: its page
    is the text of record."""
    return date not in on_page or date in sources


def source_problem(repo: Path, date: str) -> str | None:
    """Why meetings/src/<date>.md cannot be published as that date, or None.

    The same test rebuild_recaps.py applies before it writes anything.
    add_meeting.py publishes a note under the date in its title, so a source
    whose title names another date would replace that date's recap."""
    errors = rebuild_recaps.validate_sources(repo, [date])
    return errors[0][1] if errors else None


def run_add_meeting(md_path: Path, tags: list[str], write_source: bool = False) -> int:
    cmd = [sys.executable, str(Path(__file__).parent / "add_meeting.py"), str(md_path)]
    for t in tags:
        cmd += ["--tag", t]
    if write_source:
        cmd.append("--write-source")
    return subprocess.call(cmd)


def main() -> int:
    parser = argparse.ArgumentParser(description="Backfill meetings.html from Zoom AI Companion summaries.")
    parser.add_argument("--dry-run", action="store_true", help="List what would be added; make no changes.")
    parser.add_argument("--limit", type=int, default=0, help="Process at most N new meetings (0 = unlimited).")
    parser.add_argument("--replace-existing", action="store_true", help="Also replace meetings already on the page.")
    parser.add_argument("--months-back", type=int, default=60, help="How far back to scan (default 60).")
    parser.add_argument("--target-hour", type=int, default=7, help="Pacific hour for CSOH filter (default 7).")
    parser.add_argument("--hour-slack", type=int, default=90, help="Minutes either side of --target-hour (default 90).")
    parser.add_argument("--env-file", type=Path, default=REPO_ROOT / ".env")
    parser.add_argument("--self-test", action="store_true",
                        help="Run the tag-inference and chatter-guard cases and exit; contacts nothing.")
    parser.add_argument("--review-notes", type=Path, default=None,
                        help="Write one Markdown bullet per published recap that the chatter guard "
                             "flagged. The file is always (re)written, empty when nothing was flagged, "
                             "so a stale list can never survive into a later run.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    # Truncate before anything can fail, so a run that dies early leaves an
    # empty list rather than the previous run's.
    review_notes: list[str] = []
    if args.review_notes:
        args.review_notes.write_text("", encoding="utf-8")

    z.load_dotenv(args.env_file)
    missing = [k for k in ("ZOOM_ACCOUNT_ID", "ZOOM_CLIENT_ID", "ZOOM_CLIENT_SECRET") if not os.environ.get(k)]
    if missing:
        print(f"Missing env vars: {', '.join(missing)}", file=sys.stderr)
        return 1

    token = z.get_access_token(
        os.environ["ZOOM_ACCOUNT_ID"],
        os.environ["ZOOM_CLIENT_ID"],
        os.environ["ZOOM_CLIENT_SECRET"],
    )

    today = dt.date.today()
    start = today - dt.timedelta(days=31 * args.months_back)
    print(f"Scanning summaries from {start} to {today}…", file=sys.stderr)
    all_summaries = list_all_summaries(token, start, today)
    print(f"  found {len(all_summaries)} total summaries.", file=sys.stderr)

    # Filter to Friday ~7am PT CSOH topic.
    friday_summaries = [
        s for s in all_summaries
        if is_csoh_friday_summary(s, args.target_hour, args.hour_slack)
    ]
    print(f"  {len(friday_summaries)} match CSOH Friday {args.target_hour}:00 PT ±{args.hour_slack}m.", file=sys.stderr)

    # Group by Pacific date; keep all candidates sorted by duration desc so we
    # can try the longest one first and fall back if it has empty content.
    def summary_duration_sec(s: dict) -> int:
        start = pacific_info(s.get("meeting_start_time", ""))
        end = pacific_info(s.get("meeting_end_time", ""))
        if start is None or end is None:
            return 0
        return int((end - start).total_seconds())

    candidates_by_date: dict[str, list[dict]] = {}
    for s in friday_summaries:
        d = pacific_info(s.get("meeting_start_time", ""))
        if d is None:
            continue
        key = d.date().isoformat()
        candidates_by_date.setdefault(key, []).append(s)
    for key, lst in candidates_by_date.items():
        lst.sort(key=summary_duration_sec, reverse=True)
    print(f"  {len(candidates_by_date)} unique Fridays.", file=sys.stderr)

    existing = already_on_page()
    sources = set(rebuild_recaps.source_dates(REPO_ROOT))
    planned = plan_dates(set(candidates_by_date), existing, sources, args.replace_existing)
    print(f"  {len(planned)} to publish (skip={'no' if args.replace_existing else 'yes'}).", file=sys.stderr)

    if args.limit and args.limit < len(planned):
        planned = planned[:args.limit]
        print(f"  limited to first {len(planned)}.", file=sys.stderr)

    # Publish oldest first. add_meeting.py puts each card and pager link in
    # place by date, so those come out the same in any order, but it adds each
    # new record at the front of meetings-search-index.json: oldest first
    # leaves that file newest first too.
    todo_dates = [d for d, _ in reversed(planned)]
    from_source = {d for d, reuse in planned if reuse}

    if not todo_dates:
        print("Nothing to do.", file=sys.stderr)
        return 0

    # Recaps are staged under a predictable name in a shared directory before
    # add_meeting.py publishes them, so the directory has to be ours alone:
    # see private_dir() and write_private() in fetch_zoom_transcript.py.
    staging = z.private_dir("csoh-backfill")

    successes = 0
    failures: list[tuple[str, str]] = []

    for date in todo_dates:
        if date in from_source:
            # A reviewer's file, not Zoom's text: no fetch, no tag inference
            # (the file carries its own tags), but the chatter guard still
            # reads it, so the warning stays until the recap is rewritten.
            src = rebuild_recaps.source_dir(REPO_ROOT) / f"{date}.md"
            problem = source_problem(REPO_ROOT, date)
            if problem:
                # The reason is the parser's own fixed wording, or names two
                # dates; it carries none of the file's text.
                failures.append((date, f"meetings/src/{date}.md: {problem}"))
                print(f"  [fail] {date}  meetings/src/{date}.md cannot be published: {problem}",
                      file=sys.stderr)
                continue
            chatter = chatter_findings(src.read_text(encoding="utf-8"))
            if chatter:
                print(f"  [review {date}] recap narrates the call itself "
                      f"({'; '.join(chatter)}); rewrite it before merging", file=sys.stderr)
            if args.dry_run:
                print(f"  [dry] {date}  from meetings/src/{date}.md")
                continue
            rc = run_add_meeting(src, [], write_source=True)
            if rc == 0:
                successes += 1
                print(f"  [ok ] {date}  from meetings/src/{date}.md")
                if chatter:
                    review_notes.append(review_note(date, chatter))
            else:
                failures.append((date, f"add_meeting rc={rc}"))
                print(f"  [fail] {date}  add_meeting exited {rc}", file=sys.stderr)
            continue

        # Try each candidate on this date (longest duration first) until one has
        # non-empty content - Zoom often produces short fragment summaries when
        # a recording was stopped/restarted.
        detail = None
        tried = 0
        last_err = ""
        for meta in candidates_by_date[date]:
            uuid = meta["meeting_uuid"]
            tried += 1
            try:
                d = fetch_summary_detail(token, uuid)
            except urllib.error.HTTPError as exc:
                last_err = f"HTTP {exc.code}"
                continue
            if (d.get("summary_content") or "").strip():
                detail = d
                break
            last_err = "empty summary_content"

        if detail is None:
            print(f"  [skip {date}] no usable summary after {tried} candidate(s): {last_err}", file=sys.stderr)
            failures.append((date, last_err or "no summary"))
            continue

        overview = detail.get("summary_overview", "") or ""
        topic_labels = " ".join(
            (d.get("label") or "") for d in detail.get("summary_details", [])
        )
        tags = infer_tags(f"{overview} {topic_labels}")

        try:
            md = build_markdown(detail, date)
        except ValueError as exc:
            print(f"  [skip {date}] {exc}", file=sys.stderr)
            failures.append((date, str(exc)))
            continue

        md_path = staging / f"csoh-{date}.md"
        z.write_private(md_path, md.encode("utf-8"))

        # Flag, never strip: see CHATTER_RULES for why.
        chatter = chatter_findings(md)
        if chatter:
            print(f"  [review {date}] recap narrates the call itself "
                  f"({'; '.join(chatter)}); rewrite it before merging", file=sys.stderr)

        if args.dry_run:
            print(f"  [dry] {date}  tags={tags}  md={md_path.name}")
            continue

        rc = run_add_meeting(md_path, tags, write_source=writes_source(date, existing, sources))
        if rc == 0:
            successes += 1
            print(f"  [ok ] {date}  tags={tags}")
            if chatter:
                review_notes.append(review_note(date, chatter))
        else:
            failures.append((date, f"add_meeting rc={rc}"))
            print(f"  [fail] {date}  add_meeting exited {rc}", file=sys.stderr)

    if args.review_notes:
        args.review_notes.write_text("".join(f"- {n}\n" for n in review_notes), encoding="utf-8")
    print(
        f"\nDone. published={successes}  failures={len(failures)}  "
        f"flagged={len(review_notes)}  dry_run={args.dry_run}",
        file=sys.stderr,
    )
    for date, reason in failures:
        print(f"  failure {date}: {reason}", file=sys.stderr)
    return 0 if not failures else 2


if __name__ == "__main__":
    sys.exit(main())
