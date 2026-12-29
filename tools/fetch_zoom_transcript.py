#!/usr/bin/env python3
"""Fetch a CSOH meeting transcript from Zoom cloud recordings.

Run by hand, when a recap is to be written from what was said on the call.
The transcript is a VTT file (timed captions with the speakers' names); a
person or an AI assistant summarizes it into a note for tools/add_meeting.py.
No workflow runs this script. The weekly publish-recaps.yml takes Zoom's own
AI Companion summaries instead, through tools/backfill_zoom_summaries.py,
which imports this module for its Zoom sign-in, API and private-file helpers
(load_dotenv, get_access_token, api_get, private_dir, write_private).

Uses a Server-to-Server OAuth app (account-level). Credentials come from
environment variables, optionally loaded from a `.env` file at the repo root:

    ZOOM_ACCOUNT_ID=...
    ZOOM_CLIENT_ID=...
    ZOOM_CLIENT_SECRET=...

Usage:

    # Most recent transcript across the last 14 days
    python3 tools/fetch_zoom_transcript.py --last

    # Specific date
    python3 tools/fetch_zoom_transcript.py --date 2026-04-24

    # List what's available without downloading
    python3 tools/fetch_zoom_transcript.py --list

    # Override the output path
    python3 tools/fetch_zoom_transcript.py --last --output /tmp/x.vtt

    # Check the token, redirect and file rules against planted cases (no Zoom access)
    python3 tools/fetch_zoom_transcript.py --self-test

By default transcripts land at
`/tmp/csoh-transcripts/csoh-YYYY-MM-DD-transcript.vtt`. A transcript is
everything said on the call with the speakers' names, so that directory is
readable by the current user only and the file is written with mode 0600
(see private_dir and write_private). On success the script prints one
machine-readable line per key:

    OUTPUT=/tmp/csoh-transcripts/csoh-2026-04-24-transcript.vtt
    MEETING_DATE=2026-04-24
    MEETING_TOPIC=Cloud Security Office Hours
    MEETING_DURATION_MIN=62
    MEETING_ID=87654321098
    TRANSCRIPT_BYTES=12345

so a calling process (or Claude) can easily pick up the next steps. Read the
path from the OUTPUT= line; do not assume it.

The Zoom credentials and the access token are sent only over https and only
to zoom.us or a host under it. A redirect to plain http is refused, and a
redirect to any other host is followed without the Authorization header (see
_TokenStaysWithZoom).

Required Zoom app scopes: FETCH_ZOOM_TRANSCRIPT_README.md lists them, by
their exact names, under its one-time setup.
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import os
import re
import stat
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


ZOOM_API_BASE = "https://api.zoom.us/v2"
ZOOM_OAUTH_URL = "https://zoom.us/oauth/token"

REPO_ROOT = Path(__file__).resolve().parent.parent

# Where transcripts and staged recaps are kept between steps. Shared with
# every other user of the machine, which is why private_dir() exists.
TEMP_ROOT = Path("/tmp")

# In the part of a URL that names the host, these are read differently by
# urlparse and by the code that opens the connection, so a URL holding one
# could pass the host test and go somewhere else.
_AMBIGUOUS_IN_HOST = re.compile(r"[\x00-\x20\x7f\\%@]")


def is_zoom_https(url: str) -> bool:
    """True for an https URL on zoom.us or a host under it."""
    try:
        parts = urllib.parse.urlparse(url)
        host = (parts.hostname or "").lower()
    except ValueError:
        return False
    if parts.scheme != "https" or _AMBIGUOUS_IN_HOST.search(parts.netloc):
        return False
    return host == "zoom.us" or host.endswith(".zoom.us")


def _is_https(url: str) -> bool:
    return urllib.parse.urlparse(url).scheme == "https"


class _TokenStaysWithZoom(urllib.request.HTTPRedirectHandler):
    """Redirect rules for a request that carries Zoom credentials.

    urllib copies every header of the original request onto the request it
    makes for a redirect, Authorization included, whatever host the redirect
    names. Here a hop to anything but https is refused, and a hop to a host
    that is not Zoom's is made without the Authorization header. Once dropped
    the header is not added back if a later hop returns to Zoom.
    """

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _is_https(newurl):
            fp.close()
            raise urllib.error.URLError("redirect to a URL that is not https refused")
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and not is_zoom_https(newurl):
            new.remove_header("Authorization")
        return new


def _open(req: urllib.request.Request, timeout: int):
    """Open a request that carries Zoom credentials: https to Zoom only, redirects per _TokenStaysWithZoom."""
    if not is_zoom_https(req.full_url):
        host = urllib.parse.urlparse(req.full_url).hostname
        raise ValueError(
            f"Refusing to send Zoom credentials to {host!r}; "
            "expected https on zoom.us or *.zoom.us"
        )
    return urllib.request.build_opener(_TokenStaysWithZoom()).open(req, timeout=timeout)


def private_dir(name: str) -> Path:
    """TEMP_ROOT/name as a directory only the current user can enter, created if missing.

    The name is predictable and TEMP_ROOT is shared, so an existing entry is
    trusted only when it is a real directory (not a symlink) owned by this
    user; anything else could have been put there to receive what is about to
    be written, and raises. A directory of ours with looser permissions is
    tightened: nobody else could have added entries to it.
    """
    path = TEMP_ROOT / name
    try:
        os.mkdir(path, 0o700)
    except FileExistsError:
        pass
    info = os.lstat(path)
    if not stat.S_ISDIR(info.st_mode) or (hasattr(os, "getuid") and info.st_uid != os.getuid()):
        raise PermissionError(f"{path} exists and is not a directory owned by this user; remove it and run again")
    if stat.S_IMODE(info.st_mode) != 0o700:
        os.chmod(path, 0o700)
    return path


def write_private(path: Path, data: bytes) -> None:
    """Write `data` to `path` as a new file only the current user can read.

    Whatever is at the path is removed first (a symlink is removed, not
    followed) and the file is then created exclusively, so in a shared
    directory the bytes cannot land in a file or behind a link that somebody
    else prepared. Where the existing entry cannot be removed, this raises.
    """
    try:
        os.unlink(path)
    except FileNotFoundError:
        pass
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(data)


def safe_date(start_time: str) -> str:
    """The YYYY-MM-DD at the front of a Zoom start_time, or "unknown".

    The value becomes part of a file name, so anything that is not exactly a
    date (a path separator, dots) is not used.
    """
    head = (start_time or "")[:10]
    return head if re.fullmatch(r"\d{4}-\d{2}-\d{2}", head) else "unknown"


# Allowlist of keys this script will consume from .env. Anything else in
# the file is ignored - protects against an attacker (or a careless edit)
# slipping LD_PRELOAD, PATH, PYTHONPATH, etc. into .env and altering how
# this script runs. Practical risk is near zero (you author .env yourself),
# but the cost of the allowlist is one tiny set lookup.
_DOTENV_ALLOWED_KEYS = frozenset({
    "ZOOM_ACCOUNT_ID",
    "ZOOM_CLIENT_ID",
    "ZOOM_CLIENT_SECRET",
})


def load_dotenv(path: Path) -> None:
    """Populate os.environ from a KEY=VALUE file. Silent if missing.

    Only keys in _DOTENV_ALLOWED_KEYS are loaded; everything else is dropped.
    """
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, _, v = s.partition("=")
        k = k.strip()
        if k not in _DOTENV_ALLOWED_KEYS:
            continue
        v = v.strip().strip('"').strip("'")
        # Don't override already-set env vars.
        os.environ.setdefault(k, v)


def get_access_token(account_id: str, client_id: str, client_secret: str) -> str:
    creds = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    body = urllib.parse.urlencode({
        "grant_type": "account_credentials",
        "account_id": account_id,
    }).encode()
    req = urllib.request.Request(
        ZOOM_OAUTH_URL,
        data=body,
        headers={
            "Authorization": f"Basic {creds}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        method="POST",
    )
    with _open(req, timeout=30) as resp:
        data = json.loads(resp.read())
    return data["access_token"]


def api_get(path: str, token: str, params: dict | None = None) -> dict:
    url = f"{ZOOM_API_BASE}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {token}"},
    )
    with _open(req, timeout=30) as resp:
        return json.loads(resp.read())


def list_recordings(token: str, user_id: str, start: dt.date, end: dt.date) -> list[dict]:
    """List recordings in [start, end]. Zoom caps each request at a 1-month window,
    so we iterate month by month and paginate within each window."""
    all_meetings: list[dict] = []
    seen_ids: set = set()
    window_start = start
    while window_start <= end:
        # Stay within Zoom's 30-day window per request.
        window_end = min(end, window_start + dt.timedelta(days=30))
        next_page_token = ""
        while True:
            params = {
                "from": window_start.isoformat(),
                "to": window_end.isoformat(),
                "page_size": 300,
            }
            if next_page_token:
                params["next_page_token"] = next_page_token
            data = api_get(f"/users/{user_id}/recordings", token, params=params)
            for m in data.get("meetings", []):
                mid = m.get("uuid") or m.get("id")
                if mid in seen_ids:
                    continue
                seen_ids.add(mid)
                all_meetings.append(m)
            next_page_token = data.get("next_page_token", "")
            if not next_page_token:
                break
        # Advance window by 31 days so we don't overlap start/end by one.
        window_start = window_end + dt.timedelta(days=1)
    return all_meetings


def in_pacific(iso_utc: str) -> tuple[str, int, int] | None:
    """Convert Zoom's start_time (ISO UTC) to (weekday_name, hour, minute) in US/Pacific.

    Returns None on parse failure. Uses zoneinfo (Python 3.9+ stdlib)."""
    try:
        from zoneinfo import ZoneInfo
        # Zoom sends "2026-04-17T14:01:23Z" - parse as UTC
        if iso_utc.endswith("Z"):
            iso_utc = iso_utc[:-1] + "+00:00"
        when_utc = dt.datetime.fromisoformat(iso_utc)
        pacific = when_utc.astimezone(ZoneInfo("America/Los_Angeles"))
        return pacific.strftime("%a"), pacific.hour, pacific.minute
    except Exception:
        return None


def is_csoh_friday(meeting: dict, target_hour: int = 7, hour_slack_min: int = 45) -> bool:
    """True if the meeting started Friday around target_hour local Pacific.
    Default slack: 45 minutes either side of 07:00 catches sessions started early or late."""
    info = in_pacific(meeting.get("start_time", ""))
    if not info:
        return False
    weekday, hour, minute = info
    if weekday != "Fri":
        return False
    minutes_into_day = hour * 60 + minute
    target_minutes = target_hour * 60
    return abs(minutes_into_day - target_minutes) <= hour_slack_min


def transcript_file(meeting: dict) -> dict | None:
    """Return the best transcript file for a meeting, or None."""
    candidates = []
    for f in meeting.get("recording_files", []):
        if f.get("file_type") == "TRANSCRIPT" or f.get("file_extension", "").upper() == "VTT":
            candidates.append(f)
    if not candidates:
        return None
    # Prefer TRANSCRIPT file_type; fall back to whatever VTT.
    candidates.sort(key=lambda f: 0 if f.get("file_type") == "TRANSCRIPT" else 1)
    return candidates[0]


def download_file(url: str, token: str) -> bytes:
    """Download from a Zoom-controlled URL with the bearer token attached.

    SECURITY: the URL comes out of an API response. If it ever points
    somewhere off-domain or at plain http (compromised response, parser bug),
    _open() refuses before the bearer is sent, and if Zoom's own answer is a
    redirect elsewhere, the redirect is followed without it.
    """
    req = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {token}"},
    )
    with _open(req, timeout=60) as resp:
        return resp.read()


def find_for_date(meetings: list[dict], target: dt.date) -> dict | None:
    for m in meetings:
        start = m.get("start_time", "")
        if start[:10] == target.isoformat() and transcript_file(m):
            return m
    return None


def find_most_recent(meetings: list[dict]) -> dict | None:
    meetings_with_transcript = [m for m in meetings if transcript_file(m)]
    if not meetings_with_transcript:
        return None
    return sorted(meetings_with_transcript, key=lambda m: m.get("start_time", ""), reverse=True)[0]


def print_listing(meetings: list[dict]) -> None:
    if not meetings:
        print("No recordings in range.", file=sys.stderr)
        return
    print("Recordings in range (most recent first):")
    for m in sorted(meetings, key=lambda m: m.get("start_time", ""), reverse=True):
        has_vtt = transcript_file(m) is not None
        tag = "transcript ✓" if has_vtt else "no transcript"
        topic = m.get("topic", "").replace("\n", " ").strip() or "(untitled)"
        print(
            f"  {m.get('start_time', '')[:16]}  {tag:14}  "
            f"{m.get('duration', 0):>3}min  {topic}  [id={m.get('id')}]"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch a CSOH meeting transcript from Zoom.")
    parser.add_argument("--date", type=str, help="Meeting date YYYY-MM-DD.")
    parser.add_argument("--last", action="store_true", help="Use most recent recording with a transcript.")
    parser.add_argument("--list", action="store_true", dest="list_only", help="List recordings in range without downloading.")
    parser.add_argument("--days-back", type=int, default=14, help="How many days back to search (default 14).")
    parser.add_argument("--months-back", type=int, default=None, help="Shortcut: scan N months back instead of --days-back.")
    parser.add_argument("--csoh-only", action="store_true", help="Filter to Friday CSOH meetings (~07:00 US/Pacific).")
    parser.add_argument("--target-hour", type=int, default=7, help="Pacific hour for --csoh-only filter (default 7).")
    parser.add_argument("--hour-slack", type=int, default=45, help="Minutes either side of --target-hour (default 45).")
    parser.add_argument("--output", type=Path,
                        help="Output file path (default /tmp/csoh-transcripts/csoh-DATE-transcript.vtt).")
    parser.add_argument("--user-id", type=str, default="me", help="Zoom user ID (default: me = the S2S app's owner).")
    parser.add_argument("--env-file", type=Path, default=REPO_ROOT / ".env", help="Path to a .env file (default: repo .env).")
    parser.add_argument("--self-test", action="store_true",
                        help="Run the token, redirect and file cases and exit; contacts nothing.")
    args = parser.parse_args()

    if args.self_test:
        return self_test()

    load_dotenv(args.env_file)

    account_id = os.environ.get("ZOOM_ACCOUNT_ID")
    client_id = os.environ.get("ZOOM_CLIENT_ID")
    client_secret = os.environ.get("ZOOM_CLIENT_SECRET")
    missing = [
        n for n, v in [
            ("ZOOM_ACCOUNT_ID", account_id),
            ("ZOOM_CLIENT_ID", client_id),
            ("ZOOM_CLIENT_SECRET", client_secret),
        ] if not v
    ]
    if missing:
        print(f"Missing env vars: {', '.join(missing)}", file=sys.stderr)
        print(f"Set them in {args.env_file} or export them in your shell.", file=sys.stderr)
        return 1

    try:
        token = get_access_token(account_id, client_id, client_secret)
    except urllib.error.HTTPError as exc:
        print(f"Zoom OAuth failed: HTTP {exc.code} {exc.reason}", file=sys.stderr)
        try:
            body = exc.read().decode()
            print(body, file=sys.stderr)
        except Exception:
            pass
        return 1

    today = dt.date.today()
    if args.months_back:
        start_date = today - dt.timedelta(days=31 * args.months_back)
    else:
        start_date = today - dt.timedelta(days=args.days_back)
    if args.date:
        try:
            target = dt.date.fromisoformat(args.date)
        except ValueError:
            print("Invalid --date, expected YYYY-MM-DD.", file=sys.stderr)
            return 1
        start_date = min(start_date, target)
        end_date = max(today, target)
    else:
        end_date = today

    try:
        meetings = list_recordings(token, args.user_id, start_date, end_date)
    except urllib.error.HTTPError as exc:
        print(f"Zoom recordings list failed: HTTP {exc.code} {exc.reason}", file=sys.stderr)
        try:
            print(exc.read().decode(), file=sys.stderr)
        except Exception:
            pass
        return 1

    if args.csoh_only:
        meetings = [m for m in meetings if is_csoh_friday(m, args.target_hour, args.hour_slack)]

    if args.list_only:
        print_listing(meetings)
        return 0

    if args.date:
        meeting = find_for_date(meetings, dt.date.fromisoformat(args.date))
        if not meeting:
            print(f"No recording with a transcript found for {args.date}.", file=sys.stderr)
            print("Try --list to see what's available, or --days-back to widen the search window.", file=sys.stderr)
            return 1
    else:
        meeting = find_most_recent(meetings)
        if not meeting:
            print("No recordings with transcripts in the search window.", file=sys.stderr)
            print("Try --list or --days-back to widen the window.", file=sys.stderr)
            return 1

    transcript = transcript_file(meeting)
    if not transcript:
        print("Selected meeting has no transcript file.", file=sys.stderr)
        return 1

    date_str = safe_date(meeting.get("start_time", ""))
    download_url = transcript.get("download_url")
    if not download_url:
        print("Transcript file has no download_url.", file=sys.stderr)
        return 1

    try:
        content = download_file(download_url, token)
    except urllib.error.HTTPError as exc:
        print(f"Transcript download failed: HTTP {exc.code} {exc.reason}", file=sys.stderr)
        return 1
    except (urllib.error.URLError, ValueError) as exc:
        print(f"Transcript download failed: {exc}", file=sys.stderr)
        return 1

    if args.output:
        out = args.output
        out.parent.mkdir(parents=True, exist_ok=True)
    else:
        out = private_dir("csoh-transcripts") / f"csoh-{date_str}-transcript.vtt"
    write_private(out, content)

    # Machine-readable summary for downstream callers. One line per key: a
    # topic is free text, and a line break in it would start a line of its own.
    print(f"OUTPUT={out}")
    print(f"MEETING_DATE={date_str}")
    print(f"MEETING_TOPIC={' '.join(str(meeting.get('topic', '')).split())}")
    print(f"MEETING_DURATION_MIN={meeting.get('duration', 0)}")
    print(f"MEETING_ID={meeting.get('id', '')}")
    print(f"TRANSCRIPT_BYTES={len(content)}")
    return 0


def self_test() -> int:
    """Planted cases both ways. Contacts nothing; files go in a throwaway directory."""
    global TEMP_ROOT
    failed = 0

    def check(ok: bool, what: str) -> None:
        nonlocal failed
        failed += not ok
        print(f"  {'ok  ' if ok else 'FAIL'} {what}")

    # Which URLs may be sent Zoom credentials.
    for url in ("https://zoom.us/oauth/token", "https://api.zoom.us/v2/users/me/recordings",
                "https://us02web.zoom.us/rec/download/abc?x=%2F", "https://ZOOM.US/rec/download/abc",
                "https://ssrweb.zoom.us:443/replay/abc"):
        check(is_zoom_https(url), f"control, Zoom over https: {url}")
    for url in ("http://zoom.us/rec/download/abc", "http://api.zoom.us/v2/x", "https://zoom.us.example.com/x",
                "https://examplezoom.us/x", "https://example.com/zoom.us/x", "https://zoom.us@example.com/x",
                "https://example.com\\@zoom.us/x", "https://example.com%23.zoom.us/x", "https://example.com%2f.zoom.us/x",
                "https://zoom.us%2eexample.com/x", "ftp://zoom.us/x", "//zoom.us/x", "https://[zoom.us/x", ""):
        check(not is_zoom_https(url), f"not sent credentials: {url!r}")

    # What a redirect does to the Authorization header.
    handler = _TokenStaysWithZoom()

    def hop(newurl: str, start: str = "https://zoom.us/rec/download/abc"):
        req = urllib.request.Request(start, headers={"Authorization": "Bearer example-token", "User-Agent": "x"})
        try:
            new = handler.redirect_request(req, _Closable(), 302, "Found", {}, newurl)
        except urllib.error.URLError:
            return "refused"
        return "kept" if new.has_header("Authorization") else "dropped"

    check(hop("https://ssrweb.zoom.us/replay/abc") == "kept", "control: a redirect to another Zoom host keeps the token")
    for newurl in ("https://files.example.com/replay/abc", "https://zoom.us.example.com/replay/abc",
                   "https://example.com\\@zoom.us/replay/abc"):
        check(hop(newurl) == "dropped", f"a redirect off Zoom is followed without the token: {newurl}")
    for newurl in ("http://ssrweb.zoom.us/replay/abc", "http://files.example.com/replay/abc", "ftp://zoom.us/x"):
        check(hop(newurl) == "refused", f"a redirect to a URL that is not https is refused: {newurl}")
    # Two hops: off Zoom, then back. The second request is built from the
    # first redirect's request, which no longer has the header.
    first = handler.redirect_request(
        urllib.request.Request("https://zoom.us/a", headers={"Authorization": "Bearer example-token"}),
        _Closable(), 302, "Found", {}, "https://files.example.com/b")
    second = handler.redirect_request(first, _Closable(), 302, "Found", {}, "https://zoom.us/c")
    check(not second.has_header("Authorization"), "a token dropped at one hop is not added back at the next")

    # Connections are trapped for these cases, so a rule that stopped working
    # shows up as a recorded attempt and never as a real request.
    attempts = []

    def trap(self, fullurl, *args, **kwargs):
        attempts.append(getattr(fullurl, "full_url", fullurl))
        raise urllib.error.URLError("self-test: connections are trapped")

    real_open = urllib.request.OpenerDirector.open
    urllib.request.OpenerDirector.open = trap
    try:
        outcomes = []
        for url in ("http://zoom.us/rec/download/abc", "https://files.example.com/x", "file:///etc/passwd"):
            try:
                _open(urllib.request.Request(url, headers={"Authorization": "Bearer example-token"}), timeout=1)
                outcomes.append((url, "opened"))
            except ValueError:
                outcomes.append((url, "refused"))
            except urllib.error.URLError:
                outcomes.append((url, "attempted"))
        refused_attempts = list(attempts)
        try:
            download_file("https://zoom.us/rec/download/abc", "example-token")
        except urllib.error.URLError:
            pass
    finally:
        urllib.request.OpenerDirector.open = real_open
    for url, outcome in outcomes:
        check(outcome == "refused", f"credentials are not sent to {url}")
    check(not refused_attempts, "no connection was attempted for any of them")
    check(attempts == ["https://zoom.us/rec/download/abc"],
          "control: a Zoom https download is attempted (and the trap sees the attempt)")

    # Dates that become file names.
    check(safe_date("2026-04-24T14:01:23Z") == "2026-04-24", "control: a start time gives its date")
    for value in ("", "/../../etc", "2026-04-2", "../2026-04", "2026/04/24", None):
        check(safe_date(value) == "unknown", f"not used in a file name: {value!r}")

    # Files and the directory that holds them.
    real_root = TEMP_ROOT
    with tempfile.TemporaryDirectory() as tmp:
        TEMP_ROOT = Path(tmp)
        try:
            made = private_dir("fresh")
            check(stat.S_IMODE(os.lstat(made).st_mode) == 0o700, "a new directory is created with mode 0700")

            os.mkdir(TEMP_ROOT / "loose", 0o755)
            os.chmod(TEMP_ROOT / "loose", 0o755)
            check(stat.S_IMODE(os.lstat(private_dir("loose")).st_mode) == 0o700,
                  "an existing directory of ours with looser permissions is tightened")

            os.mkdir(TEMP_ROOT / "elsewhere", 0o700)
            os.symlink(TEMP_ROOT / "elsewhere", TEMP_ROOT / "linked")
            (TEMP_ROOT / "a-file").write_text("x")
            for name, what in (("linked", "a symlink"), ("a-file", "a file")):
                try:
                    private_dir(name)
                    outcome = "used"
                except PermissionError:
                    outcome = "refused"
                check(outcome == "refused", f"{what} at the directory's path is refused")
            if hasattr(os, "getuid"):
                real_getuid = os.getuid
                os.getuid = lambda: real_getuid() + 1
                try:
                    private_dir("fresh")
                    outcome = "used"
                except PermissionError:
                    outcome = "refused"
                finally:
                    os.getuid = real_getuid
                check(outcome == "refused", "a directory owned by another user is refused")

            target = made / "csoh-2026-04-24-transcript.vtt"
            write_private(target, b"WEBVTT one")
            check(target.read_bytes() == b"WEBVTT one" and stat.S_IMODE(os.lstat(target).st_mode) == 0o600,
                  "a transcript is written with mode 0600")
            os.chmod(target, 0o644)
            write_private(target, b"WEBVTT two")
            check(target.read_bytes() == b"WEBVTT two" and stat.S_IMODE(os.lstat(target).st_mode) == 0o600,
                  "control: writing again replaces the file, and it is 0600 again")

            victim = TEMP_ROOT / "victim.txt"
            victim.write_text("untouched")
            planted = made / "csoh-2026-05-01-transcript.vtt"
            os.symlink(victim, planted)
            write_private(planted, b"WEBVTT three")
            check(victim.read_text() == "untouched" and not planted.is_symlink()
                  and planted.read_bytes() == b"WEBVTT three",
                  "a symlink planted at the file's path is replaced, not written through")
        finally:
            TEMP_ROOT = real_root

    print("self-test:", "FAILED" if failed else "all cases handled")
    return 1 if failed else 0


class _Closable:
    """Stands in for the response object a redirect handler is given."""

    def close(self) -> None:
        pass


if __name__ == "__main__":
    sys.exit(main())
