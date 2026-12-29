#!/usr/bin/env python3
"""
CI gate: refuse private join links in anything we publish.

A private invite link is an unguessable join token for a members-only space:
a Signal group invite, a Signal direct-contact link, a Telegram private
invite, a WhatsApp group invite, a Zoom join link. Publishing one silently
converts "vetted, members-only" into "open to anyone who reads the page", and
no link checker notices, because the URL resolves perfectly - that is the
whole point of it.

The gate runs in three workflows, each time straight after its own
--self-test: validate-html.yml (on pull requests and pushes), and the
`validate` job that has to pass before deploy.yml or deploy-qa.yml publishes
anything. It reads the tracked files and changes nothing.

A link is the same link however it is spelled, so each pattern matches the
host with or without a scheme (`https://`, `//`, none, or the app's own such
as `sgnl://`), and the token whether "#" or "+" is written literally, as a
character reference, or percent-encoded.

The main route in is the resource-card pipeline, which harvests links from
the group chat, while `community.html` promises the invite is deliberately
not posted publicly.

What is NOT flagged, deliberately:

  - `discord.gg/<code>` and `discord.com/invite/<code>`. Discord invites to
    public community servers are ordinary shared resources, and the chat
    archive links several. They are advertised openly by their own
    communities; a Signal group invite never is.
  - `t.me/<name>`. That is a public Telegram channel. Only the `t.me/+token`
    and `t.me/joinchat/token` forms are private invites, and the patterns
    below are written to tell those two apart.
  - Zoom pages that are not a way into a meeting: the product site, settings,
    support articles, and `/meeting/register/` or `/webinar/register/` sign-up
    forms, which are public by design. Only `/j/`, `/w/`, `/s/`, `/my/` and
    `/wc/join/` paths, `zoommtg://` links and any Zoom URL carrying `pwd=`
    are join links.

So the rule is not "no chat links". It is "no unguessable join token".

The corpus comes from `git ls-files`, never a recursive walk: `rglob` and
`grep -r` descend into the git worktrees under `.claude/`, which hold full
copies of the site, and a sweep that scans those reports findings that are
not in this checkout. `tools/site-publish.filter` is the list of what is
kept out of the published site. Of what it excludes, `/tools/`, `*.py` and
`*.sh` are skipped here too, so a URL sitting in a local cache under `tools/`
is not treated as published. Markdown outside `tools/` is scanned even though
the filter excludes it: see UNPUBLISHED_PREFIXES.

Usage:
    python3 tools/check_private_invites.py            # scan, exit 1 on hits
    python3 tools/check_private_invites.py --check    # same (CI spelling)
    python3 tools/check_private_invites.py --self-test  # prove the detector

Exit codes: 0 clean, 1 private invite link found, 2 self-test failed.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

# Extensions that get published and can carry a URL. Binary assets are not
# scanned, so a screenshot of a join page is not found here, and deleting the
# card does not delete it. What is found is the link the screenshot was taken
# from: the files that map a card's link to its preview image
# (chat-screenshots/url-mapping.json, preview-mapping.json) are JSON, and the
# message printed on a finding names the image folders to clean up.
PUBLISHED_SUFFIXES = {
    ".html", ".htm", ".json", ".xml", ".txt", ".ics",
    ".css", ".js", ".webmanifest", ".md",
    # The Terraform under infra/ is published as teaching content, and an SVG
    # can carry a link like any page.
    ".tf", ".svg",
}

# Paths `tools/site-publish.filter` keeps out of the published site. Markdown
# is excluded there too, but README/SECURITY/CONTRIBUTING are read on GitHub
# by exactly the audience an invite link should not reach, so .md stays in
# the scan and only /tools/ is dropped.
UNPUBLISHED_PREFIXES = ("tools/",)

# Each pattern must match the *invite* form and not the public form.
#
# The host must not be the tail of a longer host name or of an email address,
# and that is all that is asked of what comes before it, so `https://`, `//`,
# a bare host in prose and `sgnl://` all match.
_HOST_START = r"(?<![\w.@-])"
# "#" as written, as a character reference, or percent-encoded.
_HASH = r"(?:#|&\#35;|&\#x23;|&num;|%23)"
# An optional query string between the path and the fragment.
_QUERY = r"""(?:\?[^#\s"'<>]*)?"""
_ZOOM_HOST = rf"{_HOST_START}(?:[a-z0-9-]+\.)*zoom(?:gov)?\.(?:us|com)"

PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    (
        "Signal group invite",
        re.compile(rf"{_HOST_START}signal\.group/?{_QUERY}{_HASH}[A-Za-z0-9_+/=-]+", re.I),
        "Signal group links are invite-only by construction; publishing one "
        "opens the group to anyone who reads the page.",
    ),
    (
        "Signal direct-contact link",
        re.compile(rf"{_HOST_START}signal\.me/?{_QUERY}{_HASH}[A-Za-z0-9_+/=-]+", re.I),
        "A signal.me link lets any reader message that person directly on "
        "Signal, and the token identifies them.",
    ),
    (
        "Telegram private invite",
        re.compile(
            rf"{_HOST_START}(?:t\.me|telegram\.me|telegram\.dog)/(?:\+|%2B|joinchat/)[A-Za-z0-9_-]+"
            r"|\btg://join\?invite=[A-Za-z0-9_-]+",
            re.I,
        ),
        "The t.me/+token and t.me/joinchat/ forms are private group invites. "
        "A public channel is t.me/<name> and is not flagged.",
    ),
    (
        "WhatsApp group invite",
        re.compile(
            rf"{_HOST_START}chat\.whatsapp\.com/(?:invite/)?[A-Za-z0-9]+"
            rf"|{_HOST_START}api\.whatsapp\.com/accept/?\?code=[A-Za-z0-9]+"
            r"|\bwhatsapp://chat/?\?code=[A-Za-z0-9]+",
            re.I,
        ),
        "chat.whatsapp.com links are group join tokens.",
    ),
    (
        "Zoom join link",
        re.compile(
            rf"{_ZOOM_HOST}/(?:j|w|s|my|wc/join)/[A-Za-z0-9._-]+"
            rf"""|{_ZOOM_HOST}/[^\s"'<>]*[?&;]pwd="""
            r"|\bzoommtg://[^\s\"'<>]+",
            re.I,
        ),
        "A Zoom join link lets any reader into the session. The link is given "
        "out through the mailing list and is deliberately not on the site.",
    ),
]


def tracked_files(repo: Path) -> list[Path]:
    out = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=repo, capture_output=True, text=True, check=True,
    ).stdout
    files = []
    for rel in out.split("\0"):
        if not rel:
            continue
        if rel.startswith(UNPUBLISHED_PREFIXES):
            continue
        if Path(rel).suffix.lower() not in PUBLISHED_SUFFIXES:
            continue
        files.append(repo / rel)
    return files


def scan_text(text: str) -> list[tuple[int, str, str, str]]:
    """Return (line, kind, url, why) for every private invite link in text."""
    hits = []
    for kind, pattern, why in PATTERNS:
        for m in pattern.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            hits.append((line, kind, m.group(0), why))
    return sorted(hits)


def self_test() -> int:
    """Prove every pattern fires, and that public equivalents do not.

    Run against synthetic strings rather than by planting text in a real
    file: this checkout is shared with other sessions, and a sweep that dies
    mid-run would leave the planted string behind for the next baseline to
    "find".
    """
    # Synthetic tokens only, never a real invite: this file is public on
    # GitHub, and a real token here would republish it. URLs are assembled at
    # runtime so a repo-wide grep for invite links does not match this file.
    fake = "EXAMPLE0example0EXAMPLE0example0"
    group, me, tme, zoom = "signal" + ".group", "signal" + ".me", "t" + ".me", "zoom" + ".us"
    meeting, code = "8123" + "4567890", "AbCdEf" + "123456"
    must_match = [
        ("Signal group invite", "https://" + group + "/#" + fake),
        ("Signal direct-contact link", "https://" + me + "/#eu/" + fake),
        ("Telegram private invite", "https://" + tme + "/+" + fake[:16]),
        ("Telegram private invite", "https://" + tme + "/joinchat/" + fake),
        ("WhatsApp group invite", "https://chat.whatsapp" + ".com/" + fake),
        # The same links in other spellings.
        ("Signal group invite", "https://" + group + "#" + fake),               # no slash before the fragment
        ("Signal group invite", '<a href="//' + group + "/#" + fake + '">'),    # scheme-relative
        ("Signal group invite", "join at " + group + "/#" + fake),              # no scheme at all
        ("Signal group invite", "https://" + group + "/&#35;" + fake),          # "#" as a character reference
        ("Signal group invite", "https://" + group + "/&num;" + fake),
        ("Signal group invite", "https://" + group + "/%23" + fake),
        ("Signal group invite", "sgnl://" + group + "/#" + fake),               # the app's own scheme
        ("Signal group invite", "https://" + group + "/?x=1#" + fake),          # a query before the fragment
        ("Signal direct-contact link", "//" + me + "/#p/+15555550100"),
        ("Telegram private invite", "https://telegram" + ".me/+" + fake[:16]),
        ("Telegram private invite", "https://" + tme + "/%2B" + fake[:16]),
        ("Telegram private invite", "tg://join?invite=" + fake[:16]),
        ("WhatsApp group invite", "https://api.whatsapp" + ".com/accept?code=" + fake),
        ("WhatsApp group invite", "whatsapp://chat?code=" + fake),
        ("WhatsApp group invite", "chat.whatsapp" + ".com/invite/" + fake),
        ("Zoom join link", "https://us02web." + zoom + "/j/" + meeting + "?pwd=" + code),
        ("Zoom join link", "us02web." + zoom + "/j/" + meeting),
        ("Zoom join link", "https://" + zoom + "/my/some.room"),
        ("Zoom join link", "https://" + zoom + "/wc/join/" + meeting),
        ("Zoom join link", "https://example." + zoom + "/rec/share/abc?pwd=" + code),
        ("Zoom join link", "https://" + zoom + "/meeting/x?a=1&amp;pwd=" + code),
        ("Zoom join link", "zoommtg://" + zoom + "/join?confno=" + meeting),
        ("Zoom join link", "https://www.zoomgov" + ".com/j/" + meeting),
    ]
    must_not_match = [
        "https://discord.gg/cloudsec",              # public server invite
        "https://discord.com/invite/cloudsec",      # same, canonical form
        "https://t.me/durov",                       # public channel
        "https://signal.org/download/",             # product page
        "https://whatsapp.com/",                    # product page
        "confirm in the signal group at the next session",  # prose, no URL
        "https://" + group + "/",                   # the host with no token
        "https://notsignal" + ".group/#" + fake,    # a different host that ends the same way
        "mail someone@" + tme + "/+x",              # an address, not a host
        "https://smart" + ".me/+" + fake[:16],      # a host that only ends in t.me's letters
        "https://" + zoom + "/profile/setting?tab=recording",   # settings page (linked from the site)
        "https://" + zoom + "/download",
        "https://" + zoom + "/signin",
        "https://support." + zoom + "/hc/en-us/articles/201362033",
        "https://" + zoom + "/webinar/register/WN_abc123",      # public sign-up form
        "https://" + zoom + "/meeting/register/tJ0abc",
        "https://explore." + zoom + "/en/products/meetings/",
        "the Friday Zoom session (link via the mailing list)",
        "https://example.com/reset?pwd=x",          # pwd= on a host that is not Zoom
    ]
    failures = []
    for expect_kind, sample in must_match:
        hits = scan_text(sample)
        if not hits:
            failures.append(f"MISS: {sample!r} should have matched {expect_kind}")
        elif hits[0][1] != expect_kind:
            failures.append(f"WRONG KIND: {sample!r} matched {hits[0][1]}, want {expect_kind}")
    for sample in must_not_match:
        hits = scan_text(sample)
        if hits:
            failures.append(f"FALSE POSITIVE: {sample!r} matched {hits[0][1]}")

    if failures:
        print("Self-test FAILED:", file=sys.stderr)
        for f in failures:
            print(f"  {f}", file=sys.stderr)
        return 2
    print(
        f"Self-test OK: {len(must_match)} invite forms detected, "
        f"{len(must_not_match)} public/prose lookalikes ignored."
    )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="CI spelling of the default scan")
    ap.add_argument("--self-test", action="store_true", help="prove the detector still fires")
    args = ap.parse_args()

    if args.self_test:
        return self_test()

    repo = Path(__file__).resolve().parent.parent
    targets = tracked_files(repo)

    failures = []
    for path in targets:
        try:
            text = path.read_text(errors="replace")
        except OSError:
            continue
        for line, kind, url, why in scan_text(text):
            failures.append((path.relative_to(repo), line, kind, url, why))

    if failures:
        print("Private invite links found in published files:", file=sys.stderr)
        for rel, line, kind, url, _why in failures:
            print(f"  {rel}:{line}: {kind}: {url}", file=sys.stderr)
        print("", file=sys.stderr)
        for kind, _pat, why in PATTERNS:
            if any(f[2] == kind for f in failures):
                print(f"  {kind}: {why}", file=sys.stderr)
        print(
            "\nRemove the card or link, delete any preview screenshot named after it "
            "(chat-screenshots/, img/previews/), drop the URL from "
            "chat-screenshots/url-mapping.json and tools/url_resolution_cache.json so "
            "the preview pipeline cannot recreate it, and rotate the invite in the app "
            "if it was public for any length of time.",
            file=sys.stderr,
        )
        return 1

    print(f"OK: scanned {len(targets)} published file(s); no private invite links.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
