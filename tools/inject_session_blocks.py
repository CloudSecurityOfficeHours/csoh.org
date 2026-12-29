#!/usr/bin/env python3
"""Stamp a "From the Friday sessions" block onto topic pages.

A search visitor landing on a topic page sees a reference article and leaves.
The thing CSOH has that no reference article has is 100+ recaps of practitioners
arguing about that same topic on a live call. This tool surfaces the most recent
of those recaps on the matching topic page, turning a static page into evidence
that a community is still working the problem, and giving the reader a reason to
show up on Friday.

A recap is the written summary of one Friday session, a page under meetings/.
A topic page is one of the root pages named in TOPIC_KEYWORDS (iam.html,
kubernetes.html and so on).

What it reads
-------------
- meetings-search-index.json: the full text of every recap, used for scoring.
  tools/build_meetings_search_index.py writes it, so run that first when a
  recap page has changed.
- meetings.html: the curated recap cards, for the date, headline and summary
  shown in the block, so the blurb a reader sees is the same one the recap
  index shows.
- meetings/YYYY-MM-DD.html: the recap's own sections, quoted when the card
  summary does not name the topic.

What it writes
--------------
The block between the SESSION_BLOCK markers on each page in TOPIC_KEYWORDS,
and nothing else on the page. The block is replaced whole on every run, so
running again after new recaps land refreshes the list, and a run with
nothing new changes nothing. A page with fewer than two qualifying recaps
gets no block, and loses one it already carries.

Who runs it
-----------
tools/rebuild_recaps.py, after it rebuilds the search index. That covers the
weekly publish-recaps.yml workflow, and rebuild-recaps.yml, which runs when a
reviewer edits a recap that is still in its pull request. add_meeting.py does
not call it, so after publishing a recap by hand run the index builder and
then this tool. There is no --check gate.

Usage
-----
    python3 tools/inject_session_blocks.py              # every topic page
    python3 tools/inject_session_blocks.py --dry-run    # report, write nothing
    python3 tools/inject_session_blocks.py --pages iam.html kubernetes.html

--pages with no page after it means every topic page.
INJECT_SESSION_BLOCKS_README.md explains the scoring and how to tune it.
"""
from __future__ import annotations

import argparse
import functools
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MEETINGS_HTML = REPO / "meetings.html"
MEETINGS_DIR = REPO / "meetings"
SEARCH_INDEX = REPO / "meetings-search-index.json"

START = "<!-- SESSION_BLOCK_START -->"
END = "<!-- SESSION_BLOCK_END -->"

# How many recaps to list, and the minimum keyword hits a recap needs before it
# counts as being "about" the topic. Two hits keeps out recaps that mention a
# term once in passing.
MAX_RECAPS = 4
MIN_SCORE = 2

# How long a pulled-in excerpt may run before it is trimmed to whole sentences.
# Roughly the length of the curated card summaries it stands in for.
EXCERPT_CHARS = 280

# Recaps that must never be echoed onto a topic page, by date.
#
# The recap page itself stays exactly where it is - the archive is an accurate
# record of what was said on the call, and the archive is not the problem. What
# is wrong is auto-promoting a recap onto a technical reference page under a
# heading that says the community worked *this topic* through, where a reader
# reads it as CSOH's position. See docs/EDITORIAL_STANDARDS.md §3 (Apolitical):
# party politics are off-topic "including when they arrive indirectly through an
# auto-surfaced session recap."
#
# Scoring cannot catch these. A session that spent its first ten minutes on an
# election and its next hour on incident response scores high on "incident
# response" precisely because the technical half was real.
INELIGIBLE: dict[str, str] = {
    "2025-08-08": "opens on the origins of the Trump-Russia investigation",
}

# Topic page -> phrases that mean the session covered that topic.
# tools/inject_meeting_topic_links.py keeps a similar table for the
# mirror-image job (linking OUT of a recap INTO a topic page). The two tables
# are separate and tuned separately: editing one does not change the other.
# This one deliberately excludes bare tokens like "AWS" or "IAM" that match
# nearly every session.
TOPIC_KEYWORDS: dict[str, list[str]] = {
    "ai-ml-security.html": ["prompt injection", "llm security", "ai agent", "ai agents",
                            "model security", "ai security", "ai/ml security", "ai/llm",
                            "agentic ai", "ai governance", "ai model"],
    "iam.html": ["iam identity center", "okta", "entra id", "azure ad", "identity provider",
                 "mfa fatigue", "identity and access management", "least privilege",
                 "privilege escalation", "credential theft", "access management",
                 "role-based access"],
    "kubernetes.html": ["kubernetes", "eks", "aks", "gke", "kubelet", "k8s cluster"],
    "containers.html": ["container image", "container security", "docker", "container runtime"],
    "detection-engineering.html": ["detection engineering", "sigma rule", "detection rule",
                                   "cloud detection and response", "cloud detection",
                                   "siem correlation"],
    "incident-response.html": ["incident response", "dfir", "tabletop exercise",
                               "ransomware attack", "breach response", "forensic investigation",
                               "cloud forensics"],
    "vulnerability-management.html": ["vulnerability management", "cvss", "patch management",
                                      "zero-day", "vulnerability scanning",
                                      "vulnerability prioritization"],
    "threat-research.html": ["mitre att&ck", "threat actor", "threat intelligence",
                             "threat research", "advanced persistent threat", "apt group",
                             "attribution"],
    "zero-trust.html": ["zero trust", "ztna"],
    "cspm-vs-cnapp.html": ["cnapp", "cspm", "ciem", "cwpp", "dspm", "posture management"],
    "backup-dr.html": ["backup strategy", "disaster recovery", "ransomware recovery",
                       "immutable backup", "backup and recovery", "data backup"],
    "compliance-frameworks.html": ["iso 27001", "soc 2", "pci dss", "hipaa", "fedramp",
                                   "nist csf", "compliance framework", "compliance"],
    "ci-cd.html": ["ci/cd pipeline", "supply chain attack", "build pipeline",
                   "devsecops pipeline", "software supply chain"],
    "github-actions.html": ["github actions"],
    "api-security.html": ["api security", "api gateway", "api abuse"],
    "network-security.html": ["security groups", "vpc peering", "network segmentation",
                              "cloud network", "network security", "network controls",
                              "network egress", "egress control", "egress filtering",
                              "firewall"],
    "data-security.html": ["data security", "data classification", "encryption at rest",
                           "data exfiltration", "data loss prevention", "bucket security",
                           "storage security"],
    "saas-security.html": ["saas security", "saas posture", "saas sprawl", "saas"],
    "software-supply-chain.html": ["supply chain attack", "supply chain security", "software supply chain",
                                   "malicious package", "npm package", "sbom"],
    "serverless.html": ["lambda function", "serverless function", "serverless security",
                        "serverless"],
    "landing-zones.html": ["landing zone", "control tower", "aws organizations"],
    # No billing phrases: a recap about an AWS invoice is about cost, and this
    # page's heading promises the community worked AWS security through.
    "aws-security.html": ["aws security hub", "amazon guardduty", "aws iam", "aws s3",
                          "s3 bucket", "s3 buckets", "ec2 instance", "aws account"],
    "azure-security.html": ["azure sentinel", "defender for cloud", "microsoft defender",
                            "azure tenant", "azure", "entra"],
    "gcp-security.html": ["security command center", "gcp organization", "gcp project",
                          "gcp", "google cloud"],
    "cloud-pentesting.html": ["cloud pentest", "red team", "pacu", "cloudgoat",
                              "offensive security", "penetration test", "pen test"],
    "cloud-soc.html": ["cloud soc", "soc operations", "security operations center"],
    # cloud-logging.html and working-a-finding.html are not listed. A sweep of
    # the recaps did not find two sessions that are actually about those
    # pages (logging keywords matched nothing; "reachability" matched a recap
    # whose title is travel logistics). Leaving a thin or mis-titled echo
    # under "the community worked this topic through" is worse than no echo.
    # Add them here when two recaps clear MIN_SCORE on phrases that mean the
    # page, not a passing use of the word.
    "grc.html": ["governance, risk", "grc program", "audit findings"],
    "threat-modeling.html": ["threat model", "threat modeling", "stride"],
    "service-mesh-security.html": ["service mesh", "istio", "linkerd"],
    "shared-responsibility-model.html": ["shared responsibility"],
    "mcp-security.html": ["mcp server", "model context protocol"],
    "non-human-identity.html": ["non-human identity", "non-human", "service account",
                                "workload identity", "machine identity"],
    "cloud-security-certifications.html": ["certification", "cissp", "ccsp", "cpe credits"],
    "conferences.html": ["black hat", "def con", "defcon", "rsa conference", "bsides"],
}

# Sentences that are meetup logistics, never substance. Venue names ("Black
# Hat", "RSA Conference") turn up in "who's going, where's breakfast" at least
# as often as in a debrief, so keyword scoring alone keeps quoting an invitation
# to an event that is already over under a heading promising the community
# worked the topic through. These sentences are dropped before a passage is
# scored or quoted; a recap whose only on-topic sentences are logistics does not
# qualify. Matched case-insensitively against tag-stripped text.
LOGISTICS = (
    "breakfast", "booth crawl", "signal group", "food court", "happy hour",
    "planned to attend", "plan to attend", "plans to attend", "planning to attend",
    "upcoming attendance", "conference plans", "announced plans",
)

# Sentences that are small talk, never substance. A recap that opens "The
# meeting began with casual conversation about Thanksgiving ... before
# transitioning into ... network security solutions" names the topic in the
# same breath as the holiday, and quoting it puts the holiday under a heading
# promising the community worked the topic through. Treated exactly like
# LOGISTICS: dropped before a passage is scored or quoted.
ASIDES = (
    "casual conversation", "small talk", "humorous anecdote", "personal updates",
    "pleasantries", "catch-up conversation",
)

# A keyword followed by one of these is a job title ("Abdullah, a network
# security engineer, shared ..."): it says who was on the call, not what the
# call discussed, so the hit is not counted anywhere.
ROLE_NOUNS = (
    "engineer", "engineers", "architect", "architects", "analyst", "analysts",
    "manager", "managers", "specialist", "specialists", "consultant", "consultants",
    "role", "roles", "position", "positions", "job", "jobs", "career", "careers",
)
_ROLE_AFTER = re.compile(r"\s+(?:%s)\b" % "|".join(ROLE_NOUNS))

# Cloud names on their own. A recap that says a member "is using GCP", or that
# the site runs on "Azure, GCP, and AWS", names the cloud without discussing its
# security, and a provider page's heading promises the community worked that
# cloud's security through. So a hit on one of these counts only in a sentence
# that also names a security subject.
PLATFORM_NAMES = frozenset({"gcp", "google cloud", "azure"})
SECURITY_CONTEXT = re.compile(
    r"\b(?:secur|govern|complian|polic|iam\b|identit|access|permission|privilege"
    r"|encrypt|kms\b|dlp\b|data loss|threat|attack|breach|vulnerab|exploit"
    r"|misconfigur|audit|logging|detection|forensic|malware|ransomware|phish"
    r"|credential|secret|zero trust|firewall|sentinel|defender)"
)

CARD_RE = re.compile(
    r'<article class="section meeting-card" id="meeting-(?P<date>\d{4}-\d{2}-\d{2})">'
    r'.*?<h2><time datetime="[^"]*">(?P<human>[^<]*)</time>\s*(?P<headline>[^<]*)</h2>'
    r'.*?<p class="meeting-card-summary">(?P<summary>.*?)</p>',
    re.DOTALL,
)

# The recap body, and the per-discussion sections inside it. Scoped to the
# article so the site footer's own <h3>CSOH</h3> block cannot match.
ARTICLE_RE = re.compile(r'<article class="section meeting-page">(.*?)</article>', re.DOTALL)
SECTION_RE = re.compile(r"<h3>(?P<heading>.*?)</h3>\s*<p>(?P<body>.*?)</p>", re.DOTALL)
TAG_RE = re.compile(r"<[^>]+>")
ANCHOR_RE = re.compile(r"</?a\b[^>]*>")


def load_sections(date: str) -> list[tuple[str, str]]:
    """The (heading, paragraph) pairs a recap page breaks its discussion into."""
    path = MEETINGS_DIR / f"{date}.html"
    if not path.exists():
        return []
    article = ARTICLE_RE.search(path.read_text(encoding="utf-8"))
    if not article:
        return []
    return [
        (m.group("heading").strip(), _plain_links(m.group("body")))
        for m in SECTION_RE.finditer(article.group(1))
    ]


def _plain_links(body: str) -> str:
    """Recap prose with its anchors unwrapped, inline emphasis kept.

    A recap's links are written for a page one directory down ("../glossary.html")
    and are auto-inserted, so a paragraph pulled onto incident-response.html can
    easily contain a link back to incident-response.html. Unwrapping sidesteps
    both, and an excerpt is not the place we want a reader clicking away from.
    """
    return " ".join(ANCHOR_RE.sub("", body).split())


def load_meetings() -> list[dict]:
    """Display copy from the recap cards, scoring text from the search index.

    A card with no record in the index is left out: that recap is neither
    scored nor counted in the block's "browse all N recaps" total.
    """
    cards = {}
    for m in CARD_RE.finditer(MEETINGS_HTML.read_text(encoding="utf-8")):
        date = m.group("date")
        cards[date] = {
            "date": date,
            "human": m.group("human").strip(),
            "headline": m.group("headline").strip(),
            "summary": m.group("summary").strip(),
            "sections": load_sections(date),
        }
    index = json.loads(SEARCH_INDEX.read_text(encoding="utf-8"))
    for rec in index:
        date = rec.get("id", "").replace("meeting-", "")
        if date in cards:
            cards[date]["text"] = rec.get("text", "").lower()
    return sorted(
        (c for c in cards.values() if c.get("text")),
        key=lambda c: c["date"],
        reverse=True,
    )


def pick(meetings: list[dict], keywords: list[str]) -> list[dict]:
    """Recaps that clearly covered this topic, most recent first.

    Ineligible recaps are filtered here rather than at load time so they still
    count toward the "browse all N recaps" total: they remain in the archive
    and are only barred from being promoted onto a topic page.

    A recap has to clear the bar twice: once across the whole recap text, and
    again inside a single passage we can quote. Whole-recap scoring alone
    would put sessions on pages where the topic came up in scattered asides,
    under a heading claiming the community worked it through.
    """
    hits = []
    for m in meetings:
        if m["date"] in INELIGIBLE:
            continue
        if _hits(m["text"], keywords) < MIN_SCORE:
            continue
        blurb = blurb_for(m, keywords)
        if blurb is None:
            continue
        hits.append({**m, "blurb": blurb})
        if len(hits) >= MAX_RECAPS:
            break
    return hits


def _sentences(text: str) -> list[str]:
    return re.split(r"(?<=[.!?])\s+", text)


def _drop_logistics(text: str) -> str:
    """`text` without its logistics and small-talk sentences (LOGISTICS, ASIDES)."""
    return " ".join(
        s for s in _sentences(text)
        if not any(p in TAG_RE.sub("", s).lower() for p in LOGISTICS + ASIDES)
    )


@functools.lru_cache(maxsize=None)
def _keyword_re(kw: str) -> re.Pattern:
    """`kw` as a whole word, so "eks" does not match "weeks" or "entra" "central".

    A short single-word keyword (an acronym or product name) also needs a word
    end, allowing a plural. Longer keywords keep their suffixes open, so "red
    team" still matches "red teaming".
    """
    tail = r"(?:e?s)?(?![a-z0-9])" if re.fullmatch(r"[a-z0-9]{1,5}", kw) else ""
    return re.compile(r"(?<![a-z0-9])" + re.escape(kw) + tail)


def _hits(text: str, keywords: list[str]) -> int:
    """Keyword occurrences in `text`, not counting job titles (see ROLE_NOUNS),
    or cloud names outside a sentence about security (see PLATFORM_NAMES)."""
    plain = TAG_RE.sub("", text).lower()
    total = 0
    for sentence in _sentences(plain):
        about_security = SECURITY_CONTEXT.search(sentence) is not None
        for kw in keywords:
            if kw in PLATFORM_NAMES and not about_security:
                continue
            total += sum(
                1
                for m in _keyword_re(kw).finditer(sentence)
                if not _ROLE_AFTER.match(sentence, m.end())
            )
    return total


def _mentions(text: str, keywords: list[str]) -> bool:
    return _hits(text, keywords) > 0


def _excerpt(body: str, keywords: list[str]) -> str:
    """Whole sentences from `body`, starting at the first one to name the topic.

    An excerpt that starts at the paragraph's opening sentence can be
    off-topic: a section can spend two sentences on preamble before reaching
    the thing the reader came for. Anchoring on the keyword is what makes "the
    copy we display mentions the topic" true rather than merely likely.
    """
    sentences = _sentences(body)
    start = next((i for i, s in enumerate(sentences) if _mentions(s, keywords)), 0)
    kept: list[str] = []
    for sentence in sentences[start:]:
        if kept and len(TAG_RE.sub("", " ".join(kept + [sentence]))) > EXCERPT_CHARS:
            break
        kept.append(sentence)
    out = " ".join(kept)
    if out == body:
        return out
    # Cutting on a sentence boundary leaves a full stop the ellipsis would follow
    # as ".…". Drop it, matching how the curated card summaries trail off.
    return out.rstrip().removesuffix(".") + "…"


def blurb_for(meeting: dict, keywords: list[str]) -> str | None:
    """Display copy for this recap on *this* topic page, or None if it has none.

    The curated card summary describes the whole meeting, so on a page about one
    topic it is often filler: an opening pleasantry is off-topic under a heading
    promising the community worked the topic through.

    So: use the card summary when it already names the topic, otherwise quote the
    recap's own passage on it. If no passage names it, the topic only came up in
    scattered asides and the recap does not belong on this page at all.
    """
    summary = meeting["summary"]
    if _mentions(summary, keywords) and _drop_logistics(summary) == summary:
        return summary
    # Ranked on the body alone. A section that matches only in its heading has no
    # sentence to quote, and the heading itself is never displayed.
    best, best_score = "", 0
    for _heading, raw in meeting["sections"]:
        body = _drop_logistics(raw)
        score = _hits(body, keywords)
        if score > best_score:
            best, best_score = body, score
    return _excerpt(best, keywords) if best_score else None


def render(picks: list[dict], total: int) -> str:
    items = []
    for m in picks:
        # Every display field is lifted verbatim out of meetings.html, where it is
        # already HTML-escaped. Escaping again here would render entities as
        # literal text ("CISA&#x27;s"), so these interpolate raw by design.
        items.append(
            f'        <li class="session-echo-item">\n'
            f'          <a class="session-echo-link" href="meetings/{m["date"]}.html">\n'
            f'            <time datetime="{m["date"]}">{m["human"]}</time>\n'
            f'            <span class="session-echo-title">{m["headline"]}</span>\n'
            f'          </a>\n'
            f'          <p class="session-echo-summary">{m["blurb"]}</p>\n'
            f'        </li>'
        )
    lines = "\n".join(items)
    return (
        f'{START}\n'
        f'      <section class="section session-echo" id="from-the-sessions">\n'
        f'        <h2>From the Friday sessions</h2>\n'
        f'        <p>This topic is not settled. The CSOH community has worked through it '
        f'on these live Friday calls:</p>\n'
        f'        <ul class="session-echo-list">\n'
        f'{lines}\n'
        f'        </ul>\n'
        f'        <p class="session-echo-cta"><a href="sessions.html">Join the next Friday '
        f'session</a> to argue with us in real time, or <a href="meetings.html">browse all '
        f'{total} recaps</a>.</p>\n'
        f'      </section>\n'
        f'      {END}'
    )


def splice(page: str, block: str) -> str | None:
    """Replace an existing block, else insert before the author card / </main>."""
    if START in page and END in page:
        return re.sub(
            re.escape(START) + r".*?" + re.escape(END), lambda _: block, page, flags=re.DOTALL
        )
    anchor = page.rfind('<aside class="author-card"')
    if anchor == -1:
        anchor = page.rfind("</main>")
        if anchor == -1:
            return None
    return page[:anchor] + block + "\n\n      " + page[anchor:]


def unsplice(page: str) -> str:
    """`page` with any existing block removed, along with the line it sat on."""
    return re.sub(
        r"[ \t]*" + re.escape(START) + r".*?" + re.escape(END) + r"[ \t]*\n?",
        "", page, flags=re.DOTALL,
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true", help="report only, write nothing")
    ap.add_argument("--pages", nargs="*", help="limit to these topic pages")
    args = ap.parse_args()

    meetings = load_meetings()
    total = len(meetings)
    print(f"Loaded {total} recaps.")

    targets = TOPIC_KEYWORDS
    if args.pages:
        wanted = {Path(p).name for p in args.pages}
        targets = {k: v for k, v in TOPIC_KEYWORDS.items() if k in wanted}

    changed, skipped = 0, []
    for page_name, keywords in sorted(targets.items()):
        path = REPO / page_name
        if not path.exists():
            skipped.append(f"{page_name} (missing)")
            continue
        picks = pick(meetings, keywords)
        page = path.read_text(encoding="utf-8")
        if len(picks) < 2:
            # A page that no longer qualifies loses the block it had; leaving
            # it would keep showing entries the current rules reject.
            if START in page:
                changed += 1
                print(f"  ✗ {page_name}: block removed, only {len(picks)} matching recap(s)")
                if not args.dry_run:
                    path.write_text(unsplice(page), encoding="utf-8")
            else:
                skipped.append(f"{page_name} (only {len(picks)} matching recap(s))")
            continue
        new_page = splice(page, render(picks, total))
        if new_page is None:
            skipped.append(f"{page_name} (no insertion point)")
            continue
        if new_page != page:
            changed += 1
            print(f"  ✓ {page_name}: {', '.join(p['date'] for p in picks)}")
            if not args.dry_run:
                path.write_text(new_page, encoding="utf-8")

    print(f"\n{'Would update' if args.dry_run else 'Updated'} {changed} page(s).")
    if skipped:
        print(f"Skipped {len(skipped)}:")
        for s in skipped:
            print(f"  - {s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
