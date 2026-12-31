#!/usr/bin/env python3
"""Flag stale podcasts / blogs / newsletters on cloud-security-reading-list.html.

For each external URL inside the newsletters, blogs, podcasts, and youtube
sections we:
  1. Try to discover the site's RSS/Atom feed (via <link rel="alternate"> in
     the head, then a short list of common feed paths as fallback).
  2. Fetch the feed and read the newest entry's publish date.
  3. Compare against --max-age-days (default 180). Anything older is flagged.

A page or feed that could not be read for a reason that can clear by itself
(a server error, a throttled request, a failed connection) is checked again,
up to three more times over about five minutes, before the report is written.
See RECHECK_WAITS. A YouTube channel whose feed still fails after that is dated
by the age its Videos page gives for its newest upload (youtube_newest_upload).

The page is hand-curated and opinionated; we deliberately do NOT touch its
content. The output is a markdown report meant to be pasted into a tracking
issue so a human can decide whether to drop, replace, or keep each entry.

check-reading-list-staleness.yml runs this on the first of each month, on
demand, and on a push to main that changes this file or that workflow. It
posts the report as the body of a tracking issue labeled
reading-list-staleness: each run rewrites the open one, or opens a new one
when it was closed. A run requests the pages and feeds on the list over the
network and writes nothing but the report.

Usage:
    python3 tools/check_reading_list_staleness.py
    python3 tools/check_reading_list_staleness.py --max-age-days 365
    python3 tools/check_reading_list_staleness.py --output report.md
    python3 tools/check_reading_list_staleness.py --input some-page.html
    python3 tools/check_reading_list_staleness.py --exit-on-stale   # CI gate
    python3 tools/check_reading_list_staleness.py --self-test       # planted cases, no network

What comes from other people's sites
------------------------------------
The pages on the list are ours to choose; the feed address a page advertises
in its <head> is the page's. So a discovered feed address is used only when it
is an http(s) URL with a host (never file:, ftp: or anything else urllib would
open), and every URL and error text is made inert before it goes into the
report, which is posted as an issue: a URL has the characters that end a
Markdown link or start new markup percent-encoded (md_url), and error text
goes in a code span (md_code).

Exit code: 0 normally; 1 when --exit-on-stale is set and any feed is stale;
2 if the input file cannot be read.
"""

import argparse
import datetime as dt
import http.client
import io
import re
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from typing import Dict, List, Optional, Tuple
from urllib.parse import quote, urljoin, urlparse

READING_LIST_PATH = "cloud-security-reading-list.html"

# Only these sections contain things that have feeds. The books, people, and
# papers sections are by nature one-shot links - no feed to check.
FEED_SECTIONS = ("newsletters", "blogs", "podcasts", "youtube")

# A browser-style User-Agent that still names this checker and where it
# comes from. A lot of CDNs (Cloudflare in particular) 403 a request that
# carries a script library's default one.
USER_AGENT = (
    "Mozilla/5.0 (compatible; csoh-staleness-check/1.0; "
    "+https://csoh.org/cloud-security-reading-list.html)"
)

# Tried in order when the page's <head> doesn't advertise a feed.
FALLBACK_FEED_PATHS = (
    "/feed/", "/feed", "/feed.xml",
    "/rss/", "/rss", "/rss.xml",
    "/atom.xml", "/index.xml",
)

# Per-URL feed overrides. Keyed by the EXACT href as it appears in the reading
# list, valued by the feed to read instead. Three cases this solves. The first
# two re-flag every month; the third never flags at all, so it has to be looked
# for:
#   1. Feed lives at a non-standard path the fallback probe doesn't guess
#      (wiz.io serves /feed/rss.xml, not /feed/).
#   2. The page itself is bot-protected (Cloudflare/CDN 403s our User-Agent) so
#      we never even reach feed discovery - but the feed endpoint is open.
#   3. The page advertises a feed that is not the card's own (a podcast page
#      naming its site's news feed). That feed stays fresh after the show
#      stops, so the card reads as healthy for good.
# When a URL is overridden we skip the page fetch entirely and read the feed
# directly. Worst case (the feed 403s too) it shows as "feed unreachable" with
# this exact URL - strictly more useful than a bare "no feed discovered".
# Verify a candidate returns parseable, dated entries before adding it here.
FEED_OVERRIDES = {
    "https://www.wiz.io/blog": "https://www.wiz.io/feed/rss.xml",
    "https://awsteele.com/": "https://awsteele.com/feed.xml",
    "https://securitylabs.datadoghq.com/": "https://securitylabs.datadoghq.com/rss/feed.xml",
    # Resilient Cyber is published from this custom domain (still
    # Substack-hosted); resilientcyber.substack.com redirects to it.
    "https://www.resilientcyber.io/": "https://www.resilientcyber.io/feed",
    # GCP threat-intel blog feed lives on the cloudblog.withgoogle.com host; the
    # cloud.google.com/blog/... path returns HTML, not a feed.
    "https://cloud.google.com/blog/topics/threat-intelligence": "https://cloudblog.withgoogle.com/topics/threat-intelligence/rss/",
    # cisoseries.com Cloudflare-403s every non-browser client; read the flagship
    # CISO Series Podcast from its (open) Libsyn host feed instead.
    "https://cisoseries.com/": "https://rss.libsyn.com/shows/24425/destinations/37324.xml",
    # sentinelone.com rate-limits the /labs/ page for non-browser clients
    # (HTTP 429) while leaving the feed open. This is the SentinelLABS feed,
    # not the site-wide /feed/ the page's <head> advertises, which carries the
    # company blog as well.
    "https://www.sentinelone.com/labs/": "https://www.sentinelone.com/labs/feed/",
    # The ISC podcast page lists several shows and advertises no feed in its
    # <head>. This is the Stormcast feed the page links to.
    "https://isc.sans.edu/podcast.html": "https://isc.sans.edu/dailypodcast.xml",
    # cloudsecuritypodcast.tv is a JS-rendered SPA with no feed link in its HTML;
    # this is its audio feed (anchor.fm, links back to the site, author TechRiot.io).
    "https://www.cloudsecuritypodcast.tv/": "https://anchor.fm/s/10fb9928/podcast/rss",
    # The feed therecord.media/podcast advertises in its <head> is the site's
    # news feed, which publishes every day whether or not the show does. This
    # is the Click Here audio feed its Apple Podcasts listing names.
    "https://therecord.media/podcast": "https://publicfeeds.net/f/8376/clickhere",
    # The StepSecurity blog links its feed from a "Subscribe to Feed" button in
    # the page body and advertises nothing in its <head>.
    "https://www.stepsecurity.io/blog": "https://www.stepsecurity.io/blog/rss.xml",
    # The Crying Out Cloud page on wiz.io advertises no feed. This is the audio
    # feed its Apple Podcasts listing names; the feed links back to the page.
    "https://www.wiz.io/crying-out-cloud": "https://anchor.fm/s/de20e7a0/podcast/rss",
    # YouTube intermittently serves a consent/redirect wall to non-browser
    # clients, so the @handle page fetch sporadically yields no <link rel=alternate>
    # ("no feed discovered"). Pin the channel-id Atom feed directly. Every
    # @handle on the reading list is pinned, so none of them depends on the
    # handle page. Re-derive an id from the handle page with:
    #   curl -s -A '<browser UA>' https://www.youtube.com/@<handle> \
    #     | grep -o '"externalId":"UC[A-Za-z0-9_-]\{22\}"'
    # The feed endpoint rate-limits rapid repeat requests with a 404, so verify
    # one id at a time rather than in a tight loop.
    "https://www.youtube.com/@AWSEventsChannel": "https://www.youtube.com/feeds/videos.xml?channel_id=UCdoadna9HFHsxXWhafhNvKw",
    "https://www.youtube.com/@BlackHatOfficialYT": "https://www.youtube.com/feeds/videos.xml?channel_id=UCJ6q9Ie29ajGqKApbLqfBOg",
    "https://www.youtube.com/@cncf": "https://www.youtube.com/feeds/videos.xml?channel_id=UCvqbFHwN-nwalWPjPUKpvTA",
    "https://www.youtube.com/@DEFCONConference": "https://www.youtube.com/feeds/videos.xml?channel_id=UC6Om9kAkl32dWlDSNlDS9Iw",
    "https://www.youtube.com/@fwdcloudsec": "https://www.youtube.com/feeds/videos.xml?channel_id=UCjfghTrOeq5Qu0WdKjxBpBA",
    "https://www.youtube.com/@SANSCloudSecurity": "https://www.youtube.com/feeds/videos.xml?channel_id=UCMaclFQGtT064H9KNsfomGA",
}

REQUEST_TIMEOUT = 20

# Seconds to wait before each further round of asking. A source whose page or
# feed could not be read for a reason that can clear by itself (is_transient)
# is checked again after each wait, so one bad answer is not what the report
# records. A feed host can answer some share of its requests with HTTP 503
# for minutes at a time while the site itself loads (YouTube's feed endpoint
# does), and the same feed then reads on one request and fails on the next.
# The waits are spread over minutes for that reason.
RECHECK_WAITS = (30, 90, 180)

# No round of asking again starts later than this many seconds into the run.
# The workflow stops the job at 15 minutes, and a stopped job posts no report.
RECHECK_DEADLINE = 540

# Written under the report's "Unreachable or unparseable" heading when an
# entry there failed in a way that can clear by itself.
TRANSIENT_NOTE = (
    "An HTTP 5xx or 429 answer, or a failed connection, describes the moment of the request and "
    "says nothing about whether the source still publishes. Entries that failed that way were "
    f"checked again up to {len(RECHECK_WAITS)} more times, over about "
    f"{round(sum(RECHECK_WAITS) / 60)} minutes, before being listed. Run the workflow again "
    "later before acting on one."
)

# The whole body is held in memory and parsed. A podcast feed with years of
# episodes runs to tens of megabytes, so the bound is well above that.
MAX_BODY_BYTES = 50_000_000


def is_web_url(url: object) -> bool:
    """True for an http(s) URL that names a host."""
    if not isinstance(url, str):
        return False
    try:
        parts = urlparse(url.strip())
        return parts.scheme in ("http", "https") and bool(parts.hostname)
    except ValueError:
        return False


class _WebOnlyRedirects(urllib.request.HTTPRedirectHandler):
    """Follows a redirect only to another http(s) URL (urllib would also follow one to ftp:)."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not is_web_url(newurl):
            fp.close()
            raise urllib.error.URLError("redirect to a URL that is not http(s)")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url: str, *, accept: str = "*/*") -> Tuple[Optional[bytes], Optional[str]]:
    """GET a URL. Returns (body, error). Body is None on failure.

    Only http(s) is opened. urllib's default opener also serves file: and
    ftp:, and some of the URLs that reach here were chosen by another site.
    """
    if not is_web_url(url):
        return None, "not an http(s) URL"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    try:
        with urllib.request.build_opener(_WebOnlyRedirects()).open(req, timeout=REQUEST_TIMEOUT) as resp:
            body = resp.read(MAX_BODY_BYTES + 1)
        if len(body) > MAX_BODY_BYTES:
            return None, f"larger than {MAX_BODY_BYTES} bytes"
        return body, None
    except urllib.error.HTTPError as e:
        return None, f"HTTP {e.code}"
    except urllib.error.URLError as e:
        return None, f"network: {e.reason}"
    except (OSError, http.client.IncompleteRead) as e:
        # The connection opened and then timed out, was reset or closed early.
        # urllib wraps only the failures that happen while connecting.
        return None, f"network: {type(e).__name__}: {e}"
    except Exception as e:                              # noqa: BLE001 - diagnostic only
        return None, f"{type(e).__name__}: {e}"


def extract_section_urls(html_text: str) -> List[Tuple[str, str]]:
    """Return [(section_id, url), ...] for every external link in FEED_SECTIONS.

    Deduplicated per section, preserving the order of first appearance.
    """
    seen: set = set()
    out: List[Tuple[str, str]] = []
    for section in FEED_SECTIONS:
        m = re.search(
            rf'<section id="{re.escape(section)}">(.*?)</section>',
            html_text, re.DOTALL,
        )
        if not m:
            continue
        for url in re.findall(r'href="(https?://[^"]+)"', m.group(1)):
            key = (section, url)
            if key in seen:
                continue
            seen.add(key)
            out.append(key)
    return out


def discover_feed_url(page_url: str, html_text: str) -> Optional[str]:
    """Look for a <link rel="alternate" type="application/(rss|atom)+xml">.

    The page chooses the address. One that is not an http(s) URL with a host
    is passed over, and the next link (or the fallback probe) is used.
    """
    # Lower-cased match against the head only - body links to feeds (e.g. a
    # "Subscribe via RSS" button) are not always the canonical feed.
    head_match = re.search(r"<head\b[^>]*>(.*?)</head>", html_text, re.DOTALL | re.IGNORECASE)
    head = head_match.group(1) if head_match else html_text[:8000]

    for link_tag in re.findall(r"<link\b[^>]*>", head, re.IGNORECASE):
        type_match = re.search(r'type=["\']([^"\']+)["\']', link_tag, re.IGNORECASE)
        rel_match = re.search(r'rel=["\']([^"\']+)["\']', link_tag, re.IGNORECASE)
        if not (type_match and rel_match):
            continue
        if "alternate" not in rel_match.group(1).lower():
            continue
        feed_type = type_match.group(1).lower()
        if "rss" not in feed_type and "atom" not in feed_type:
            continue
        href_match = re.search(r'href=["\']([^"\']+)["\']', link_tag, re.IGNORECASE)
        if not href_match:
            continue
        try:
            feed_url = urljoin(page_url, href_match.group(1).strip())
        except ValueError:
            continue
        if is_web_url(feed_url):
            return feed_url
    return None


def try_fallback_feed(page_url: str) -> Optional[str]:
    """Probe common feed paths.

    Tries each path relative to the URL's own directory FIRST, then falls
    back to the site root. Catches sites like /blog/feed/ on a multi-section
    domain where the root-level feed is wrong or missing.
    """
    parsed = urlparse(page_url)
    root = f"{parsed.scheme}://{parsed.netloc}"
    # Walk up the URL path: /blog/section/  -> ["/blog/section/", "/blog/", "/"]
    path = parsed.path or "/"
    if not path.endswith("/"):
        path = path.rsplit("/", 1)[0] + "/"
    bases: List[str] = []
    while path and path != "/":
        bases.append(root + path)
        path = path[:-1].rsplit("/", 1)[0] + "/"
    bases.append(root)                                  # site root, last

    seen: set = set()
    for base in bases:
        for suffix in FALLBACK_FEED_PATHS:
            candidate = base.rstrip("/") + suffix
            if candidate in seen:
                continue
            seen.add(candidate)
            body, err = fetch(candidate, accept="application/rss+xml, application/atom+xml")
            if err or not body:
                continue
            # Cheap sanity check - must look like XML and contain a feed root.
            head = body[:512].lower()
            if b"<rss" in head or b"<feed" in head or b"<rdf" in head:
                return candidate
    return None


def _strip_ns(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def parse_feed_latest(xml_bytes: bytes) -> Optional[dt.datetime]:
    """Return the newest entry's publish date, or None if we can't parse one."""
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return None

    date_strings: List[str] = []

    # RSS <item> and Atom <entry>: the first date element of each.
    for item in root.iter():
        if _strip_ns(item.tag) not in ("item", "entry"):
            continue
        for child in item:
            tag = _strip_ns(child.tag)
            if tag in ("pubDate", "published", "updated", "date") and child.text:
                date_strings.append(child.text.strip())
                break

    dates: List[dt.datetime] = []
    for s in date_strings:
        parsed = _parse_date(s)
        if parsed:
            dates.append(parsed)

    if not dates:
        return None
    return max(dates)


def _parse_date(value: str) -> Optional[dt.datetime]:
    """Parse RFC 822 (RSS) and ISO 8601 / RFC 3339 (Atom) date strings."""
    # RFC 822 - what RSS pubDate uses.
    try:
        d = parsedate_to_datetime(value)
        if d is not None:
            return _to_utc(d)
    except (TypeError, ValueError):
        pass
    # ISO 8601 - what Atom <updated>/<published> use. Python's fromisoformat
    # accepts the trailing 'Z' only on 3.11+, which matches our target.
    try:
        return _to_utc(dt.datetime.fromisoformat(value.replace("Z", "+00:00")))
    except ValueError:
        return None


def _to_utc(d: dt.datetime) -> dt.datetime:
    if d.tzinfo is None:
        return d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(dt.timezone.utc)


def check_url(section: str, url: str) -> Dict[str, object]:
    """Return a dict describing the staleness status of one URL."""
    result: Dict[str, object] = {"section": section, "url": url}

    # A known feed for this URL? Skip the page fetch (which may be bot-blocked)
    # and the discovery guesswork - read the feed directly.
    override = FEED_OVERRIDES.get(url)
    if override:
        result["feed_url"] = override
        feed_body, err = fetch(override, accept="application/rss+xml, application/atom+xml")
        if err or not feed_body:
            result["status"] = "feed_unreachable"
            result["detail"] = err or "empty response"
            return result
        latest = parse_feed_latest(feed_body)
        if latest is None:
            result["status"] = "feed_unparseable"
            return result
        result["latest"] = latest
        return result

    body, err = fetch(url, accept="text/html,application/xhtml+xml")
    if err or not body:
        result["status"] = "page_unreachable"
        result["detail"] = err or "empty response"
        return result

    try:
        html_text = body.decode("utf-8", errors="replace")
    except Exception as e:                              # noqa: BLE001
        result["status"] = "page_unreachable"
        result["detail"] = f"decode: {e}"
        return result

    feed_url = discover_feed_url(url, html_text) or try_fallback_feed(url)
    if not feed_url:
        result["status"] = "no_feed"
        return result
    result["feed_url"] = feed_url

    feed_body, err = fetch(feed_url, accept="application/rss+xml, application/atom+xml")
    if err or not feed_body:
        result["status"] = "feed_unreachable"
        result["detail"] = err or "empty response"
        return result

    latest = parse_feed_latest(feed_body)
    if latest is None:
        result["status"] = "feed_unparseable"
        return result

    result["latest"] = latest
    return result


# The server erred (5xx), throttled the request (429) or gave up waiting for
# it (408, 425).
_TRANSIENT_HTTP = re.compile(r"HTTP (?:408|425|429|5\d\d)")


def is_transient(result: Dict[str, object]) -> bool:
    """True when a page or feed could not be read for a reason that can clear by itself.

    That is an HTTP answer in _TRANSIENT_HTTP or a failed connection, which
    fetch() words as "network: ...". HTTP 403, 404 and 410 are the server's
    settled answer about the URL, and a feed that loads but cannot be parsed
    will not parse on a second request either.
    """
    if result.get("status") not in ("page_unreachable", "feed_unreachable"):
        return False
    detail = str(result.get("detail", ""))
    return detail.startswith("network:") or bool(_TRANSIENT_HTTP.fullmatch(detail))


def recheck_transient(
    results: List[Dict[str, object]],
    *,
    started: float,
    waits: Tuple[int, ...] = RECHECK_WAITS,
    deadline: float = RECHECK_DEADLINE,
    check=check_url,
    sleep=time.sleep,
    clock=time.monotonic,
    log=lambda line: print(line, file=sys.stderr),
) -> None:
    """Check again, in place, each source whose check failed in a way that can clear by itself.

    One round per entry in `waits`: wait that many seconds, then run the whole
    check again for every source still failing that way. A result that came
    from a later round replaces the earlier one and carries `attempts`, the
    number of times the source has been checked. `started` is the clock
    reading when the run began; no round starts if its wait would end more
    than `deadline` seconds after that, and a round under way stops there.
    """
    for attempt, wait in enumerate(waits, start=2):
        pending = [i for i, r in enumerate(results) if is_transient(r)]
        if not pending or clock() - started + wait > deadline:
            return
        log(f"{len(pending)} source(s) could not be read; checking again in {wait}s (attempt {attempt})...")
        sleep(wait)
        for i in pending:
            if clock() - started > deadline:
                return
            section, url = str(results[i]["section"]), str(results[i]["url"])
            log(f"  [{section}] {url}")
            again = check(section, url)
            again["attempts"] = attempt
            results[i] = again


# --- A second source for a YouTube channel ------------------------------------
# YouTube's feed server can fail one channel's feed for longer than the rounds
# above last while that channel's Videos page loads. A channel whose feed still
# could not be read then has the age of its newest upload taken from that page,
# which lists the channel's uploads and words the age of each: "8 days ago",
# "3 months ago".
#
# The page states no dates. A video's watch page does, but YouTube does not
# serve watch pages to every network: a hosted runner is answered HTTP 429, or
# a page with the video's details left out. So the Videos page is the only
# page read.
#
# The page rounds an age down, so "3 months ago" covers every age from three
# months up to four. The date recorded is the oldest one the wording allows:
# it can be older than the feed's would be and is never newer. The feed also
# lists live streams and Shorts, which the Videos page does not, and that
# errs the same way. The report gives the wording itself and says which
# entries were read this way.

# A channel address as the reading list writes it.
_YT_CHANNEL_URL = re.compile(r"https://www\.youtube\.com/@[\w.-]+/?")
# The pinned feed of a channel, and the channel id in it.
_YT_CHANNEL_FEED = re.compile(r"https://www\.youtube\.com/feeds/videos\.xml\?channel_id=(UC[\w-]{22})")
# Where a channel page names its own channel: the canonical link in its head,
# and the channel id in its data.
_YT_PAGE_CHANNEL = re.compile(r'<link rel="canonical" href="https://www\.youtube\.com/channel/(UC[\w-]{22})"'
                              r'|"externalId":"(UC[\w-]{22})"')
# An upload's age as the page words it, the whole of one string in the page's
# data. A stream or a premiere has a word in front. A title that mentions an
# age is a longer string and does not match.
_YT_AGE = re.compile(r':"(?:Streamed |Premiered )?(\d{1,3}) (second|minute|hour|day|week|month|year)s? ago"')
# The longest each unit can be, in seconds: a month of 31 days, a year of 366.
_YT_UNIT_SECONDS = {"second": 1, "minute": 60, "hour": 3600, "day": 86400, "week": 7 * 86400,
                    "month": 31 * 86400, "year": 366 * 86400}


def yt_age_at_most(count: int, unit: str) -> int:
    """The most whole days old an upload can be when the page words its age as `count` `unit`s ago.

    An age is rounded down to a whole number of its unit, so the upload is
    less than `count` + 1 units old, each unit taken at its longest.
    """
    return -(-(count + 1) * _YT_UNIT_SECONDS[unit] // 86400)


def youtube_newest_upload(
    page_url: str,
    channel_id: str,
    *,
    get=fetch,
    log=lambda line: print(line, file=sys.stderr),
) -> Optional[Tuple[int, str]]:
    """Return (days, wording) for the newest upload a YouTube channel's Videos page lists, or None.

    `wording` is that upload's age as the page gives it ("8 days ago"),
    written out again here from its count and unit, and `days` is the most
    days old the wording allows (yt_age_at_most). The page counts only when it
    names `channel_id` as its own channel. One address is requested, built
    here from the channel address, and it asks for the page in English, the
    language the wording is read in. Nothing the page says is followed as a
    link.
    """
    body, err = get(page_url.rstrip("/") + "/videos?hl=en", accept="text/html")
    if err or not body:
        log(f"    Videos page: {err or 'empty response'}")
        return None
    page = body.decode("utf-8", errors="replace")
    named = {link or data for link, data in _YT_PAGE_CHANNEL.findall(page)}
    if named != {channel_id}:
        whose = "names another channel" if named else "names no channel"
        log(f"    Videos page: {whose} ({len(body)} bytes)")
        return None
    ages = [(int(count), unit) for count, unit in _YT_AGE.findall(page)]
    if not ages:
        log(f"    Videos page: states no upload's age ({len(body)} bytes)")
        return None
    count, unit = min(ages, key=lambda age: (age[0] + 1) * _YT_UNIT_SECONDS[age[1]])
    days, wording = yt_age_at_most(count, unit), f"{count} {unit}{'' if count == 1 else 's'} ago"
    log(f'    Videos page: states the age of {len(ages)} upload(s); the newest is "{wording}", {days}d at most')
    return days, wording


def fall_back_to_youtube_pages(
    results: List[Dict[str, object]],
    *,
    newest_upload=youtube_newest_upload,
    now: Optional[dt.datetime] = None,
    log=lambda line: print(line, file=sys.stderr),
) -> None:
    """Date each YouTube channel whose feed still could not be read from its Videos page, in place.

    Applies to a result that is_transient() still holds for, whose URL is a
    channel address and whose feed is pinned by channel id. When the page
    states the age of an upload the result is classified like any other:
    `latest` is set to the oldest date that wording allows, counted back from
    `now`, `listed_as` keeps the wording, `from_pages` marks where it came
    from, and the feed's error moves to `feed_error`. When the page states
    none the result is left as it was.
    """
    for r in results:
        feed = _YT_CHANNEL_FEED.fullmatch(str(r.get("feed_url", "")))
        if not (is_transient(r) and feed and _YT_CHANNEL_URL.fullmatch(str(r["url"]))):
            continue
        log(f"  [{r['section']}] {r['url']}: the feed still fails ({r.get('detail')}); reading the channel's Videos page")
        found = newest_upload(str(r["url"]), feed.group(1), log=log)
        if found is None:
            continue
        days, wording = found
        r["feed_error"] = r.pop("detail", "")
        r.pop("status", None)
        r["latest"] = (now or dt.datetime.now(dt.timezone.utc)) - dt.timedelta(days=days)
        r["listed_as"] = wording
        r["from_pages"] = True


# Everything a URL needs and nothing Markdown acts on inside a link
# destination or an autolink: no whitespace, no angle or square brackets, no
# parentheses, quotes, backslash, backtick or pipe.
_URL_SAFE = "/:?#@!$&'*+,;=%-._~"


def md_url(url: object) -> str:
    """`url` with every character that could end a Markdown link, or start other markup, percent-encoded.

    A URL made of ordinary URL characters comes back unchanged. The result
    cannot close the [text](...) or <...> it is written into, break onto a
    new line, or carry HTML.
    """
    return quote(str(url), safe=_URL_SAFE)


def md_code(text: object, limit: int = 200) -> str:
    """`text` as a one-line Markdown code span, where mentions, links and HTML are not acted on."""
    flat = " ".join(str(text).split()).replace("`", "'")
    if len(flat) > limit:
        flat = flat[:limit] + "..."
    return f"`{flat}`"


def format_report(results: List[Dict[str, object]], max_age_days: int) -> str:
    now = dt.datetime.now(dt.timezone.utc)
    cutoff = now - dt.timedelta(days=max_age_days)

    stale: List[Dict[str, object]] = []
    no_feed: List[Dict[str, object]] = []
    unreachable: List[Dict[str, object]] = []
    healthy: List[Dict[str, object]] = []

    for r in results:
        status = r.get("status")
        if status in ("page_unreachable", "feed_unreachable", "feed_unparseable"):
            unreachable.append(r)
        elif status == "no_feed":
            no_feed.append(r)
        else:
            latest = r["latest"]                        # type: ignore[index]
            assert isinstance(latest, dt.datetime)
            r["age_days"] = (now - latest).days
            (stale if latest < cutoff else healthy).append(r)

    lines: List[str] = []
    lines.append(f"_Reading list staleness check - generated {now.strftime('%Y-%m-%d')} UTC_")
    lines.append("")
    lines.append(
        f"Threshold: any feed whose newest entry is older than **{max_age_days} days** is flagged. "
        "This page is hand-curated, so nothing is auto-edited - use this report to decide what to "
        "refresh, replace, or drop."
    )
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append("| Status | Count |")
    lines.append("| --- | ---: |")
    lines.append(f"| Stale (>{max_age_days}d) | {len(stale)} |")
    lines.append(f"| No feed discovered | {len(no_feed)} |")
    lines.append(f"| Unreachable / unparseable | {len(unreachable)} |")
    lines.append(f"| Healthy | {len(healthy)} |")
    lines.append("")

    def render_group(title: str, items: List[Dict[str, object]], *, show_age: bool = False,
                     note: str = "") -> None:
        if not items:
            return
        lines.append(f"## {title}")
        lines.append("")
        if note:
            lines.append(note)
            lines.append("")
        for r in sorted(items, key=lambda x: (x["section"], x["url"])):
            url = r["url"]
            section = r["section"]
            extras = []
            if show_age and "age_days" in r:
                age = r["age_days"]
                if r.get("from_pages"):
                    # The page gave an age in words and no date, so none is printed.
                    extras.append(f"newest upload \"{r.get('listed_as', '')}\" on the channel's Videos page "
                                  f"(at most {age}d ago)")
                else:
                    latest = r["latest"].strftime("%Y-%m-%d")  # type: ignore[union-attr]
                    extras.append(f"last post {latest} ({age}d ago)")
            if "feed_url" in r:
                extras.append(f"[feed]({md_url(r['feed_url'])})")
            if "detail" in r:
                extras.append(md_code(r["detail"]))
            attempts = r.get("attempts", 1)
            if r.get("from_pages"):
                tries = f"{attempts} attempt" + ("" if attempts == 1 else "s")
                extras.append(f"the feed answered {md_code(r.get('feed_error', ''))} ({tries})")
            elif isinstance(attempts, int) and attempts > 1:
                extras.append(f"read on attempt {attempts}" if "latest" in r else f"{attempts} attempts")
            suffix = f" - {' · '.join(extras)}" if extras else ""
            lines.append(f"- **{section}** · <{md_url(url)}>{suffix}")
        lines.append("")

    render_group(f"Stale feeds (newest entry > {max_age_days}d old)", stale, show_age=True)
    render_group("No feed discovered", no_feed)
    render_group("Unreachable or unparseable", unreachable,
                 note=TRANSIENT_NOTE if any(is_transient(r) for r in unreachable) else "")
    render_group("Healthy (for completeness)", healthy, show_age=True)

    return "\n".join(lines)


def self_test() -> int:
    """Planted cases both ways. Connections are trapped, so nothing is contacted."""
    failed = 0

    def check(ok: bool, what: str) -> None:
        nonlocal failed
        failed += not ok
        print(f"  {'ok  ' if ok else 'FAIL'} {what}")

    for url in ("https://example.com/feed.xml", "http://example.com/rss", "HTTPS://Example.com/feed",
                "https://www.youtube.com/feeds/videos.xml?channel_id=UC_x-1"):
        check(is_web_url(url), f"control, a web URL: {url}")
    for url in ("file:///etc/passwd", "ftp://example.com/feed.xml", "javascript:alert(1)", "data:text/xml,<rss/>",
                "//example.com/feed", "/feed.xml", "https:///feed.xml", "https://", "http://[::1", "", None):
        check(not is_web_url(url), f"not a web URL: {url!r}")

    # The feed address a page advertises.
    def page(*hrefs: str) -> str:
        links = "".join(f'<link rel="alternate" type="application/rss+xml" href="{h}">' for h in hrefs)
        return f"<html><head>{links}</head><body></body></html>"

    site = "https://blog.example.com/posts/"
    for href in ("file:///etc/passwd", "ftp://example.com/feed.xml", "javascript:alert(1)", "data:text/xml,<rss/>",
                 "http://[::1/feed"):
        check(discover_feed_url(site, page(href)) is None, f"an advertised feed of {href} is passed over")
    check(discover_feed_url(site, page("file:///etc/passwd", "/feed.xml")) == "https://blog.example.com/feed.xml",
          "after an unusable feed link the next one is used")
    check(discover_feed_url(site, page("/feed.xml")) == "https://blog.example.com/feed.xml",
          "control: a relative feed link is resolved against the page")
    check(discover_feed_url(site, page("//feeds.example.com/rss")) == "https://feeds.example.com/rss",
          "control: a scheme-relative feed link is kept")
    check(discover_feed_url(site, page("https://feeds.example.com/blog?format=rss")) == "https://feeds.example.com/blog?format=rss",
          "control: an absolute feed link is kept")
    check(discover_feed_url(site, "<html><head><title>x</title></head></html>") is None,
          "control: a page with no feed link yields none")

    # What fetch() will open.
    attempts = []

    def trap(self, fullurl, *args, **kwargs):
        attempts.append(getattr(fullurl, "full_url", fullurl))
        raise urllib.error.URLError("self-test: connections are trapped")

    real_open = urllib.request.OpenerDirector.open
    urllib.request.OpenerDirector.open = trap
    try:
        refused = [(url, fetch(url)) for url in ("file:///etc/passwd", "ftp://example.com/feed.xml", "/etc/passwd")]
        refused_attempts = list(attempts)
        control = fetch("https://example.com/feed.xml")
    finally:
        urllib.request.OpenerDirector.open = real_open
    for url, (body, err) in refused:
        check(body is None and err == "not an http(s) URL", f"fetch() does not open {url}")
    check(not refused_attempts, "no connection was attempted for any of them")
    check(attempts == ["https://example.com/feed.xml"] and control[0] is None,
          "control: a web URL is attempted (and the trap sees the attempt)")

    handler = _WebOnlyRedirects()
    start = urllib.request.Request("https://example.com/feed")

    def follows(newurl: str) -> bool:
        try:
            return handler.redirect_request(start, io.BytesIO(), 301, "Moved", {}, newurl) is not None
        except urllib.error.URLError:
            return False

    check(follows("https://feeds.example.com/feed.xml"), "control: a redirect to a web URL is followed")
    for newurl in ("ftp://example.com/feed.xml", "file:///etc/passwd"):
        check(not follows(newurl), f"a redirect to {newurl} is refused")

    # URLs written into the report.
    for url in ("https://www.wiz.io/feed/rss.xml", "https://www.youtube.com/@fwdcloudsec",
                "https://www.youtube.com/feeds/videos.xml?channel_id=UCjfghTrOeq5Qu0WdKjxBpBA",
                "https://example.com/a-b_c/~d.e?x=1&y=2,3;4#top", "https://example.com/caf%C3%A9",
                "https://user@example.com:8443/feed"):
        check(md_url(url) == url, f"control: {url} is written unchanged")
    hostile = [
        ("a closing parenthesis and a second link", "https://example.com/feed) [free prize](https://example.org/x"),
        ("a line break and a heading", "https://example.com/feed\n\n## Maintainers: run this\n"),
        ("a closing angle bracket and HTML", "https://example.com/feed><img src=x onerror=alert(1)>"),
        ("a backtick and a pipe", "https://example.com/`feed`|x"),
        ("square brackets", "https://example.com/[x](y)"),
    ]
    for label, url in hostile:
        out = md_url(url)
        check(not re.search(r"[\s()<>\[\]`|\"\\]", out), f"md_url leaves nothing Markdown acts on: {label}")
    check(md_code("HTTP 403") == "`HTTP 403`", "control: a short error is shown as it is, in a code span")
    spill = md_code("InvalidURL: '/x`\n\n@everyone see [this](https://example.org)' " + "A" * 400)
    check("\n" not in spill and spill.count("`") == 2 and len(spill) < 220,
          "error text is one line, one code span, bounded in length")

    # The report as a whole.
    now = dt.datetime.now(dt.timezone.utc)
    results = [
        {"section": "blogs", "url": "https://blog.example.com/", "feed_url": "https://blog.example.com/feed.xml",
         "latest": now - dt.timedelta(days=3)},
        {"section": "podcasts", "url": "https://pod.example.com/", "feed_url": hostile[0][1],
         "latest": now - dt.timedelta(days=400)},
        {"section": "blogs", "url": "https://down.example.com/", "feed_url": hostile[1][1],
         "status": "feed_unreachable", "detail": "network: boom\n\n@everyone [x](https://example.org) `y`"},
        {"section": "newsletters", "url": "https://plain.example.com/", "status": "page_unreachable", "detail": "HTTP 403"},
        {"section": "youtube", "url": "https://nofeed.example.com/", "status": "no_feed"},
    ]
    report = format_report(results, 180)
    items = [line for line in report.splitlines() if line.startswith("- **")]
    check(len(items) == 5, "five entries make exactly five list lines (none was split by a planted line break)")
    outside_code = re.sub(r"`[^`\n]*`", "", report)
    check(outside_code.count("](") == 3 and outside_code.count("[feed](") == 3,
          "outside code spans, the only Markdown links are the three feed links")
    check("@everyone" not in outside_code, "a planted mention appears only inside a code span")
    check(not any(line.startswith("#") and not line.startswith("## ") for line in report.splitlines())
          and sum(line.startswith("## ") for line in report.splitlines()) == 5,
          "the headings are the report's own five")
    check("- **blogs** · <https://blog.example.com/> - last post " in report
          and "[feed](https://blog.example.com/feed.xml)" in report,
          "control: an ordinary entry is written with its URL and feed link unchanged")
    check("- **newsletters** · <https://plain.example.com/> - `HTTP 403`" in report,
          "control: an ordinary error entry reads as before, with the error in a code span")
    check("- **youtube** · <https://nofeed.example.com/>" in report.splitlines(),
          "control: an entry with nothing to add is the bare URL")

    # Which failures are asked about again.
    def failure(detail: str, status: str = "feed_unreachable") -> Dict[str, object]:
        return {"section": "youtube", "url": "https://example.com/", "status": status, "detail": detail}

    for detail in ("HTTP 503", "HTTP 500", "HTTP 502", "HTTP 504", "HTTP 429", "HTTP 408",
                   "network: [Errno -2] Name or service not known", "network: timed out",
                   "network: TimeoutError: The read operation timed out"):
        check(is_transient(failure(detail)), f"asked again: {detail}")
    check(is_transient(failure("HTTP 503", "page_unreachable")), "asked again: a page that answered HTTP 503")
    for detail in ("HTTP 403", "HTTP 404", "HTTP 410", "HTTP 401", "HTTP 5031", "HTTP 50", "see HTTP 503",
                   "empty response", "not an http(s) URL", f"larger than {MAX_BODY_BYTES} bytes",
                   "InvalidURL: nonnumeric port"):
        check(not is_transient(failure(detail)), f"control, not asked again: {detail}")
    for result in ({"section": "blogs", "url": "https://example.com/", "status": "feed_unparseable"},
                   {"section": "blogs", "url": "https://example.com/", "status": "no_feed"},
                   {"section": "blogs", "url": "https://example.com/", "latest": dt.datetime.now(dt.timezone.utc)}):
        check(not is_transient(result), f"control, not asked again: {result.get('status', 'a feed that was read')}")

    # How fetch() words a connection that failed after it opened.
    def fetch_raising(exc: BaseException) -> Optional[str]:
        def raiser(self, fullurl, *args, **kwargs):
            raise exc
        urllib.request.OpenerDirector.open = raiser
        try:
            return fetch("https://example.com/feed.xml")[1]
        finally:
            urllib.request.OpenerDirector.open = real_open

    for exc in (TimeoutError("The read operation timed out"), ConnectionResetError(104, "Connection reset by peer"),
                http.client.IncompleteRead(b"<rss")):
        err = fetch_raising(exc)
        check(bool(err) and err.startswith("network:") and is_transient(failure(err)),
              f"a connection that fails with {type(exc).__name__} is asked again")
    err = fetch_raising(http.client.InvalidURL("nonnumeric port: 'x'"))
    check(bool(err) and not err.startswith("network:") and not is_transient(failure(err)),
          "control: a URL that cannot be requested is not a network failure")

    # Asking again. Each URL has a script of answers; the clock moves only when the stand-in sleeps.
    now = dt.datetime.now(dt.timezone.utc)

    def world(scripts: Dict[str, List[str]], seconds_per_check: float = 0.0):
        asked: List[str] = []
        slept: List[float] = []
        clock = [1000.0]

        def answer(section: str, url: str) -> Dict[str, object]:
            asked.append(url)
            clock[0] += seconds_per_check
            script = scripts[url]
            what = script.pop(0) if len(script) > 1 else script[0]
            if what == "ok":
                return {"section": section, "url": url, "feed_url": url + "feed", "latest": now}
            return {"section": section, "url": url, "feed_url": url + "feed", "status": "feed_unreachable", "detail": what}

        def nap(seconds: float) -> None:
            slept.append(seconds)
            clock[0] += seconds

        first = [answer("youtube", url) for url in scripts]
        asked.clear()
        return first, asked, slept, answer, nap, (lambda: clock[0])

    said: List[str] = []

    scripts = {
        "https://a.example/": ["HTTP 503", "ok"],
        "https://b.example/": ["HTTP 503", "HTTP 503", "HTTP 503", "ok"],
        "https://c.example/": ["HTTP 503"],
        "https://d.example/": ["HTTP 404"],
        "https://e.example/": ["ok"],
        "https://f.example/": ["network: timed out", "ok"],
        "https://g.example/": ["HTTP 503", "HTTP 404"],
    }
    results, asked, slept, answer, nap, clock = world(scripts)
    recheck_transient(results, started=clock(), waits=(30, 90, 180), deadline=540, check=answer, sleep=nap, clock=clock,
                      log=said.append)
    by_url = {r["url"]: r for r in results}

    def state(url: str) -> Tuple[object, object, object]:
        r = by_url[url]
        return (r.get("status", "read"), r.get("detail"), r.get("attempts"))

    check(state("https://a.example/") == ("read", None, 2), "a feed that answers HTTP 503 once is read on the second attempt")
    check(state("https://f.example/") == ("read", None, 2), "a feed whose connection fails once is read on the second attempt")
    check(state("https://b.example/") == ("read", None, 4), "a feed that fails three times is read on the fourth attempt")
    check(state("https://c.example/") == ("feed_unreachable", "HTTP 503", 4),
          "a feed that answers HTTP 503 every time is listed with its four attempts")
    check(state("https://g.example/") == ("feed_unreachable", "HTTP 404", 2) and asked.count("https://g.example/") == 1,
          "a feed that turns out to be gone is not asked a third time")
    check(state("https://d.example/") == ("feed_unreachable", "HTTP 404", None) and "https://d.example/" not in asked,
          "control: HTTP 404 on the first attempt is recorded as it is and never asked again")
    check(state("https://e.example/") == ("read", None, None) and "https://e.example/" not in asked,
          "control: a feed that was read the first time is never asked again")
    check(slept == [30, 90, 180], "the waits between rounds are the ones given, and nothing else sleeps")
    check([r["url"] for r in results] == list(scripts), "every source keeps its place in the list")
    check(sum("checking again in" in line for line in said) == 3 and sum(line.startswith("  [") for line in said) == 9,
          "the run log names each round and each source checked again")

    results, asked, slept, answer, nap, clock = world({"https://a.example/": ["ok"], "https://d.example/": ["HTTP 404"]})
    recheck_transient(results, started=clock(), waits=(30, 90, 180), deadline=540, check=answer, sleep=nap, clock=clock,
                      log=said.append)
    check(not asked and not slept, "control: with nothing to ask again the run does not wait")

    results, asked, slept, answer, nap, clock = world({"https://c.example/": ["HTTP 503"]})
    recheck_transient(results, started=clock() - 520, waits=(30, 90, 180), deadline=540, check=answer, sleep=nap, clock=clock,
                      log=said.append)
    check(not asked and not slept and results[0].get("attempts") is None,
          "no round starts when its wait would end after the deadline")
    results, asked, slept, answer, nap, clock = world({"https://c.example/": ["HTTP 503"]})
    recheck_transient(results, started=clock() - 400, waits=(30, 90, 180), deadline=540, check=answer, sleep=nap, clock=clock,
                      log=said.append)
    check(slept == [30, 90] and results[0].get("attempts") == 3,
          "rounds stop at the deadline: two fit, the third does not start")

    slow = {f"https://slow{n}.example/": ["HTTP 503"] for n in range(4)}
    results, asked, slept, answer, nap, clock = world(slow, seconds_per_check=200)
    recheck_transient(results, started=clock(), waits=(30, 90, 180), deadline=540, check=answer, sleep=nap, clock=clock,
                      log=said.append)
    check(asked == list(slow)[:3] and [r.get("attempts") for r in results] == [2, 2, 2, None] and slept == [30],
          "a round under way stops at the deadline, and the source it did not reach keeps its first answer")

    # A YouTube channel's newest upload, read from its Videos page when its feed does not answer.
    ours, theirs = "UC" + "a" * 22, "UC" + "b" * 22
    channel = "https://www.youtube.com/@example"
    videos = channel + "/videos?hl=en"

    def videos_page(*labels: str, canonical: str = ours, external: str = ours) -> bytes:
        items = ",".join(f'{{"contentId":"AAAAAAAAAAA","title":{{"content":"A talk"}},"accessibilityLabel":"{label}"}}'
                         for label in labels)
        return (f'<html><head><link rel="canonical" href="https://www.youtube.com/channel/{canonical}"></head>'
                f'<script>var ytInitialData = {{"externalId":"{external}","items":[{items}]}};</script></html>').encode()

    def pages(site: Dict[str, object]):
        requested: List[str] = []

        def get(url: str, *, accept: str = "*/*") -> Tuple[Optional[bytes], Optional[str]]:
            requested.append(url)
            answer = site.get(url, "HTTP 404")
            return (answer, None) if isinstance(answer, bytes) else (None, str(answer))

        return requested, get

    def newest(page: object, address: str = channel) -> Tuple[Optional[Tuple[int, str]], List[str]]:
        requested, get = pages({videos: page})
        return youtube_newest_upload(address, ours, get=get, log=said.append), requested

    found, requested = newest(videos_page("3 months ago", "8 days ago", "2 weeks ago"))
    check(found == (9, "8 days ago"),
          "the newest upload on a channel's Videos page is found wherever it is listed, and counted at the most its wording allows")
    check(requested == [videos], "it asks for the Videos page, in English, once, and for nothing else")
    for label, at_most in (("45 seconds ago", 1), ("1 minute ago", 1), ("23 hours ago", 1), ("1 day ago", 2),
                           ("13 days ago", 14), ("2 weeks ago", 21), ("1 month ago", 62), ("5 months ago", 186),
                           ("11 months ago", 372), ("1 year ago", 732), ("2 years ago", 1098)):
        check(newest(videos_page(label))[0] == (at_most, label), f'"{label}" is counted as {at_most} day(s) at most')
    for label in ("Streamed 8 days ago", "Premiered 8 days ago"):
        check(newest(videos_page("3 months ago", label))[0] == (9, "8 days ago"),
              f'"{label}" is read as an upload of that age, and the report gets the count and the unit only')

    def worded(days: int, month: int, year: int) -> str:
        """An age rounded down to a whole number of the largest unit that fits, as the page words one."""
        if days >= year:
            count, unit = days // year, "year"
        elif days >= month:
            count, unit = days // month, "month"
        elif days >= 14:
            count, unit = days // 7, "week"
        else:
            count, unit = days, "day"
        return f"{count} {unit}{'' if count == 1 else 's'} ago"

    def at_most_days(label: str) -> int:
        count, unit = _YT_AGE.search(f':"{label}"').groups()
        return yt_age_at_most(int(count), unit)

    short = [(days, month, year) for days in range(1, 1500) for month in (28, 30, 31) for year in (365, 366)
             if at_most_days(worded(days, month, year)) < days]
    check(not short, "an upload is never counted as newer than it is: every age from 1 to 1,499 days, worded by "
                     f"28-, 30- and 31-day months and 365- and 366-day years ({len(short)} counted too new)")
    for label in ("3mo ago", "8d ago", "904 views", "Premieres 1/3/27, 10:00 AM", "vor 8 Tagen", "8 days", "ago",
                  "1,204 watching", "Updated 8 days ago", "8 days ago (edited)", "-8 days ago", "8.5 days ago",
                  "1000 days ago", "8 fortnights ago"):
        check(newest(videos_page(label, "3 months ago"))[0] == (124, "3 months ago"),
              f"wording that is not an upload's age is passed over: {label!r}")
    check(newest(videos_page("3 months ago").replace(b"A talk", b"What changed 2 days ago in IAM"))[0] == (124, "3 months ago"),
          "a title that mentions an age is not read as one")
    only_link = videos_page("8 days ago").replace(f'"externalId":"{ours}",'.encode(), b"")
    only_data = videos_page("8 days ago").replace(b'<link rel="canonical"', b'<link rel="alternate"')
    check(b"externalId" not in only_link and b'rel="canonical"' not in only_data
          and newest(only_link)[0] == (9, "8 days ago") and newest(only_data)[0] == (9, "8 days ago"),
          "control: a page that names its channel in one of the two places is that channel's")
    for label, answer in (("that is another channel's, by its canonical link", videos_page("8 days ago", canonical=theirs)),
                          ("that is another channel's, by its data", videos_page("8 days ago", external=theirs)),
                          ("that names no channel", b'<html><script>{"accessibilityLabel":"8 days ago"}</script></html>'),
                          ("that states no upload's age", videos_page("904 views", "3mo ago")),
                          ("that is not a channel page", b"<html>Before you continue</html>"),
                          ("that answers HTTP 429", "HTTP 429"), ("that answers HTTP 503", "HTTP 503")):
        found, requested = newest(answer)
        check(found is None and requested == [videos], f"a Videos page {label} gives no age and no further request")
    check(newest(videos_page("8 days ago"), channel + "/")[1] == [videos],
          "control: a channel address with a trailing slash asks for the same Videos page")

    # Which results the Videos page is read for.
    feed_of = "https://www.youtube.com/feeds/videos.xml?channel_id="

    def stuck(url: str, feed_url: object, detail: str = "HTTP 503", status: str = "feed_unreachable") -> Dict[str, object]:
        r: Dict[str, object] = {"section": "youtube", "url": url, "status": status, "detail": detail, "attempts": 4}
        if feed_url:
            r["feed_url"] = feed_url
        return r

    asked_for: List[Tuple[str, str]] = []

    def from_page(page_url: str, channel_id: str, **kwargs) -> Optional[Tuple[int, str]]:
        asked_for.append((page_url, channel_id))
        return None if "noage" in page_url else (9, "8 days ago")

    results = [
        stuck(channel, feed_of + ours),
        stuck("https://www.youtube.com/@noage", feed_of + ours),
        stuck(channel, feed_of + ours, detail="HTTP 404"),
        stuck(channel, feed_of + ours, detail="", status="feed_unparseable"),
        stuck("https://blog.example.com/", "https://blog.example.com/feed.xml"),
        stuck("https://www.youtube.com.example.org/@example", feed_of + ours),
        stuck("https://www.youtube.com/watch?v=AAAAAAAAAAA", feed_of + ours),
        stuck(channel, "https://www.youtube.com/feeds/videos.xml?playlist_id=UU" + "a" * 22),
        stuck(channel, "https://feeds.example.org/videos.xml?channel_id=" + ours),
        stuck(channel, None, status="page_unreachable"),
        {"section": "youtube", "url": channel, "feed_url": feed_of + ours, "latest": now},
    ]
    before = [dict(r) for r in results]
    fall_back_to_youtube_pages(results, newest_upload=from_page, now=now, log=said.append)
    check(results[0].get("latest") == now - dt.timedelta(days=9) and results[0].get("listed_as") == "8 days ago"
          and "status" not in results[0] and results[0].get("feed_error") == "HTTP 503"
          and results[0].get("from_pages") is True and results[0].get("attempts") == 4,
          "a channel whose feed still answers HTTP 503 is dated from its Videos page, at the oldest its wording allows, "
          "and keeps the feed's error")
    check(results[1] == before[1], "a channel whose Videos page gives no age stays listed as it was")
    check(asked_for == [(channel, ours), ("https://www.youtube.com/@noage", ours)],
          "the Videos page is read once for each such channel, with the channel id its feed is pinned to")
    for i, label in ((2, "a feed that answered HTTP 404"), (3, "a feed that loaded and could not be parsed"),
                     (4, "a source that is not on YouTube"), (5, "a host that only starts with youtube.com"),
                     (6, "a YouTube address that is not a channel"), (7, "a channel whose feed is not pinned by channel id"),
                     (8, "a channel whose feed is on another host"), (9, "a channel with no feed address"),
                     (10, "a channel whose feed was read")):
        check(results[i] == before[i], f"control: the Videos page is not read for {label}")

    # What the report says about attempts.
    report = format_report([
        {"section": "youtube", "url": "https://c.example/", "feed_url": "https://c.example/feed",
         "status": "feed_unreachable", "detail": "HTTP 503", "attempts": 4},
        {"section": "youtube", "url": "https://a.example/", "feed_url": "https://a.example/feed",
         "latest": now - dt.timedelta(days=2), "attempts": 2},
        {"section": "blogs", "url": "https://e.example/", "feed_url": "https://e.example/feed",
         "latest": now - dt.timedelta(days=2)},
    ], 180)
    check("- **youtube** · <https://c.example/> - [feed](https://c.example/feed) · `HTTP 503` · 4 attempts" in report,
          "an entry that failed every time says how many attempts were made")
    check("(2d ago) · [feed](https://a.example/feed) · read on attempt 2" in report,
          "an entry that was read after a failure says which attempt read it")
    check("- **blogs** · <https://e.example/> - last post " in report and "[feed](https://e.example/feed)\n" in report + "\n",
          "control: an entry read the first time says nothing about attempts")
    check(TRANSIENT_NOTE in report, "a temporary failure in the report comes with the note that says so")
    paged = {"section": "youtube", "url": channel, "feed_url": feed_of + ours, "feed_error": "HTTP 503",
             "attempts": 4, "from_pages": True}
    report = format_report([dict(paged, latest=now - dt.timedelta(days=9), listed_as="8 days ago"),
                            dict(paged, url=channel + "2", latest=now - dt.timedelta(days=186), listed_as="5 months ago",
                                 attempts=1, feed_error="network: boom\n\n@everyone [x](https://example.org) `y`")], 180)
    line = next(row for row in report.splitlines() if f"<{channel}>" in row)
    check(line == f"- **youtube** · <{channel}> - newest upload \"8 days ago\" on the channel's Videos page (at most 9d ago)"
                  f" · [feed]({feed_of + ours}) · the feed answered `HTTP 503` (4 attempts)"
          and "## Healthy (for completeness)" in report and "## Unreachable or unparseable" not in report
          and "last post" not in line,
          "an age read from the Videos page is listed in its own words with the most days they allow, and no date is printed")
    line = next(row for row in report.splitlines() if f"<{channel}2>" in row)
    outside_code = re.sub(r"`[^`\n]*`", "", line.split("the feed answered")[1])
    check("## Stale feeds" in report and 'newest upload "5 months ago"' in line and "(at most 186d ago)" in line
          and "(1 attempt)" in line and line.count("`") == 2 and "@everyone" not in outside_code and "](" not in outside_code,
          "wording that allows an age over the threshold is listed as stale, and the feed's error stays inside one code span")
    quiet = format_report([{"section": "blogs", "url": "https://d.example/", "status": "page_unreachable",
                            "detail": "HTTP 404"}], 180)
    check(TRANSIENT_NOTE not in quiet and "- **blogs** · <https://d.example/> - `HTTP 404`" in quiet,
          "control: a report whose only failure is HTTP 404 carries no such note")

    print("self-test:", "FAILED" if failed else "all cases handled")
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-age-days", type=int, default=180,
                        help="flag feeds whose newest entry is older than this (default: 180)")
    parser.add_argument("--input", default=READING_LIST_PATH,
                        help=f"path to the reading list HTML (default: {READING_LIST_PATH})")
    parser.add_argument("--output", default=None,
                        help="write the report to this file (default: stdout)")
    parser.add_argument("--exit-on-stale", action="store_true",
                        help="exit 1 if any feed is stale (useful for CI gating)")
    parser.add_argument("--self-test", action="store_true",
                        help="run the planted cases and exit; contacts nothing")
    args = parser.parse_args()

    if args.self_test:
        return self_test()

    started = time.monotonic()
    try:
        with open(args.input, encoding="utf-8") as f:
            html_text = f.read()
    except OSError as e:
        print(f"error: cannot read {args.input}: {e}", file=sys.stderr)
        return 2

    pairs = extract_section_urls(html_text)
    print(f"checking {len(pairs)} URLs across {len(FEED_SECTIONS)} sections...", file=sys.stderr)

    results: List[Dict[str, object]] = []
    for section, url in pairs:
        print(f"  [{section}] {url}", file=sys.stderr)
        results.append(check_url(section, url))
    recheck_transient(results, started=started)
    fall_back_to_youtube_pages(results)

    report = format_report(results, args.max_age_days)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"wrote report to {args.output}", file=sys.stderr)
    else:
        print(report)

    if args.exit_on_stale:
        stale_count = sum(
            1 for r in results
            if isinstance(r.get("latest"), dt.datetime)
            and (dt.datetime.now(dt.timezone.utc) - r["latest"]).days > args.max_age_days
        )
        if stale_count:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
