#!/usr/bin/env python3
"""
URL Normalizer for CSOH Site

Reads the HTML pages at the repository root, strips tracking parameters from
their links, upgrades HTTP to HTTPS, resolves redirecting URLs, and
optionally replaces them in-place. Pages in subdirectories (breaches/,
meetings/ and the rest) are not read, and links to csoh.org itself are never
rewritten (see is_own_domain).

Who runs it:
  - site-update-deploy.yml, the housekeeping workflow that runs on each push
    to main that changes site files. One job follows the links with --cache
    and holds no secret. The job that can push takes that cache file, runs
    this again with --resolutions on its own checkout, and commits the
    rewritten pages and the cache straight to main.
  - normalize-urls.yml, once a month, with --apply and no cache, so every
    link is requested again. It opens a pull request for a person to read.

Usage:
    python3 tools/normalize_urls.py              # Dry-run (default)
    python3 tools/normalize_urls.py --apply       # Apply changes
    python3 tools/normalize_urls.py --skip-resolve # Only strip params + HTTPS upgrade

    # Back redirect resolution with a persistent cache so only new URLs hit
    # the network. Every URL is resolved again once the cache's last full
    # refresh is older than --cache-ttl-days (default 30), or at once with
    # --refresh-cache. The cache file is written even in a dry run. Leave
    # tools/url_resolution_cache.json to the workflow that commits it: a
    # redirect can depend on where the request comes from.
    python3 tools/normalize_urls.py --apply --cache tools/url_resolution_cache.json

    # Apply the answers another run wrote to its --cache file, and request
    # nothing. site-update-deploy.yml follows the links on a machine that
    # holds no credential, then runs this on the one that pushes to main.
    python3 tools/normalize_urls.py --apply --resolutions answers.json \
        --cache tools/url_resolution_cache.json

    python3 tools/normalize_urls.py --self-test   # planted cases, no network, writes nothing

    --timeout N    seconds one connect or read may take (default 10); a URL
                   gets at most four times that in all
    --workers N    URLs resolved at once (default 10)

Exit codes: 2, in either mode, when a redirect ends somewhere that fails the
URL safety check or holds a character that could break out of an attribute
(that destination is not written into any page, and the workflow step that
ran the tool fails). 3 when the --resolutions file is refused, with nothing
changed. Otherwise 1 from a dry run that found changes to make,
and 0 in every other case.

What happens to each URL, in order
----------------------------------
  1. Tracking parameters are removed (TRACKING_PARAMS).
  2. http:// becomes https://, except for the hosts in HTTP_ONLY_DOMAINS and
     for local, private and .onion addresses.
  3. The result is requested and its redirects are followed. A host in
     BOT_BLOCKED_DOMAINS (sites that refuse scripts) is never requested.
     Steps 1 and 2 still apply to those links, and to a link whose request
     fails.

What a rewrite needs
--------------------
A link on a page is rewritten to its redirect destination only when all of
these hold. Each one exists because the link is committed without a person
reading it:

  - every hop was permanent (HTTP 301 or 308). A 302, 303 or 307 is what a
    login wall, a maintenance page, a parked domain and a hijacked site send,
    and the original URL is gone from the page once it is replaced;
  - the destination is not a sign-in page or a signed download
    (is_auth_wall, is_signed_download), holds no character that could break
    out of an attribute, and passes the URL safety check;
  - if the answer came from the cache file and would move the link to a
    different host, it was asked again over the network in this run. The
    cache is a file in the repository, so its contents are not proof. (With
    --resolutions there is no network to ask: the answers are the ones the
    other job has just confirmed, and every other condition here is applied
    to them again);
  - the old URL is replaced only where it stands as a whole URL, never where
    it is the beginning or the tail of a longer one.
"""

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

sys.path.insert(0, str(Path(__file__).parent))
from check_url_safety import (resolve_urls_concurrent, SHORTENER_DOMAINS,
                              URLSafetyChecker, host_in)
from check_all_site_urls import extract_urls_from_html

# --- Constants -----------------------------------------------------------

TRACKING_PARAMS = {
    # Google / GA4
    'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content',
    'utm_id', 'utm_source_platform', 'utm_creative_format',
    'utm_marketing_tactic',
    # Google Workspace help pages append a per-visit id on in-product links
    'visit_id',
    # Click IDs
    'fbclid', 'gclid', 'msclkid', 'dclid', 'twclid', 'li_fat_id',
    # Google's newer pair, used where gclid is unavailable (iOS/consent mode)
    'wbraid', 'gbraid',
    # Mailchimp
    'mc_cid', 'mc_eid',
    # Eloqua / marketing automation
    '_mc', 'cid', 'sp_aid', 'elq_cid', 'sp_eh', 'sp_cid',
    'elqTrackId', 'elqTrack', 'assetType', 'assetId',
    'recipientId', 'campaignId', 'siteId',
    # HubSpot
    'hsa_cam', 'hsa_grp', 'hsa_mt', 'hsa_src', 'hsa_ad', 'hsa_acc',
    'hsa_net', 'hsa_ver', 'hsa_la', 'hsa_ol', 'hsa_kw', 'hsa_tgt',
    # Misc
    'ref', 'ref_', 'ref_src', 'ref_url', 'rdt',
    # Amazon
    'social_share', 'titlesource', 'bestformat',
    # Beehiiv
    '_bhlid',
}

# Domains that refuse automated requests. Their links are never requested, so
# no redirect is followed for them; tracking parameters are still stripped
# and http is still upgraded. Each is also excluded in .lychee.toml, the link
# checker's config, for the same reason.
BOT_BLOCKED_DOMAINS = [
    'linkedin.com', 'web.archive.org',
    'blog.appsecco.com', 'bleepingcomputer.com', 'community.sap.com',
    'darkreading.com', 'dl.acm.org', 'fiverr.com', 'glassdoor.com',
    'imdb.com', 'indeed.com', 'instagram.com', 'mdpi.com', 'meco.org',
    'medium.com', 'nexos.ai', 'nytimes.com', 'openai.com',
    'help.otter.ai', 'reddit.com', 'rsaconference.com',
    'sec-consult.com', 'securitytrails.com', 'shodan.io',
    'substack.com', 'training.cloudsecurityalliance.org', 'uber.com',
    'udemy.com', 'upwork.com', 'washingtontimes.com', 'zoomeye.org',
    'blackhat.com', 'euvd.enisa.europa.eu', 'gitconnected.com',
    'jobs.sap.com', 'programs.com', 'trustoncloud.com',
    'careersinaudit.com',
    'root-me.org',  # Anubis wall. Lychee excludes the host. Resolving it would follow the challenge page.
]

# Extend shortener list with Amazon short links
SHORTENER_DOMAINS_EXT = list(SHORTENER_DOMAINS) + ['a.co']

# Domains that only serve HTTP (HTTPS is broken or unsupported).
# upgrade_scheme() will leave these as http:// so links don't break.
HTTP_ONLY_DOMAINS = {
    'flaws.cloud',
    'flaws2.cloud',
}

# --- Utility functions ---------------------------------------------------


# Parameters that a tracking name collides with on one host, where they are
# the content of the link rather than analytics. Google Calendar's `cid` IS the
# calendar being subscribed to: strip it and the subscribe button on
# calendar.html opens an empty Google Calendar. Keyed by exact host.
CONTENT_PARAMS_BY_HOST = {
    'calendar.google.com': {'cid', 'src', 'ctz'},
}


def strip_tracking_params(url):
    """Remove tracking/analytics query parameters from a URL."""
    try:
        parsed = urlparse(url)
        if not parsed.query:
            return url
        keep = CONTENT_PARAMS_BY_HOST.get((parsed.hostname or '').lower(), set())
        params = parse_qs(parsed.query, keep_blank_values=True)
        cleaned = {k: v for k, v in params.items()
                   if k.lower() not in TRACKING_PARAMS or k.lower() in keep}
        if cleaned == params:
            return url  # nothing stripped
        new_query = urlencode(cleaned, doseq=True) if cleaned else ''
        return urlunparse(parsed._replace(query=new_query))
    except Exception:
        return url


def upgrade_scheme(url):
    """Upgrade http:// to https:// (skip .onion, localhost, private IPs,
    and domains known to not support HTTPS)."""
    try:
        parsed = urlparse(url)
        if parsed.scheme != 'http':
            return url
        host = (parsed.hostname or '').lower()
        if host.endswith('.onion') or host in ('localhost', '127.0.0.1'):
            return url
        # Skip private and link-local IPs (e.g. 169.254.169.254 AWS metadata)
        if _is_private_ip(host):
            return url
        # Skip domains that don't support HTTPS (upgrade would break the link)
        if host in HTTP_ONLY_DOMAINS:
            return url
        return urlunparse(parsed._replace(scheme='https'))
    except Exception:
        return url


def _is_private_ip(host):
    """Check if host is a private, link-local, or loopback IP address."""
    import ipaddress
    try:
        addr = ipaddress.ip_address(host)
        return addr.is_private or addr.is_link_local or addr.is_loopback
    except ValueError:
        return False


def is_shortener(url):
    """Check if URL is from a known shortener domain."""
    return host_in(_host(url), SHORTENER_DOMAINS_EXT)


# A redirect that lands on a sign-in form says something about *our crawler's*
# auth state, not about the link. Following one rewrites a real destination
# into a login URL carrying that resolve session's throwaway tokens - Google's
# `dsh`/`ifkv`, Atlassian's `orgId`, GitHub's `return_to` - which expire within
# minutes. So the "normalized" link is then broken for everyone, permanently,
# including the readers who could have opened the original.
#
# This is the same shape as the bot-challenge guard in is_meaningful_redirect:
# an auth wall is a property of the fetch, not a canonical destination.
#
# Hosts whose only job is authentication. Landing here is always a wall.
AUTH_WALL_HOSTS = {
    'accounts.google.com', 'accounts.youtube.com',
    'id.atlassian.com', 'auth.atlassian.com',
    'login.microsoftonline.com', 'login.live.com', 'account.live.com',
    'signin.aws.amazon.com', 'login.salesforce.com', 'login.okta.com',
    'appleid.apple.com', 'idmsa.apple.com', 'login.yahoo.com',
    'auth.openai.com', 'secure.login.gov',
    # Cloudflare Access puts its sign-in on <team>.cloudflareaccess.com.
    'cloudflareaccess.com',
}

# Sign-in paths on hosts that also serve real content, so the host alone
# cannot decide (github.com/login, gitlab.com/users/sign_in, SharePoint).
AUTH_WALL_PATH_MARKERS = (
    '/login', '/signin', '/sign_in', '/sso/', '/oauth/authorize',
    '/authenticate', '/session/new', '/users/sign_in', '/accounts/login',
    # Hyphenated spellings, LinkedIn's wall, a bare OAuth endpoint, and the
    # paths Keycloak and SAML identity providers serve their forms from.
    '/log-in', '/sign-in', '/authwall', '/authorize',
    '/openid-connect/auth', '/saml/', '/saml2/', '/idp/profile/',
    # GoatCounter sends an unauthenticated GET of the instance root to its
    # signup form with a 303; following it would rewrite our own analytics
    # endpoint into `.../user/new/count`, which records nothing.
    '/user/new',
    '/_layouts/15/authenticate.aspx',
    # X answers a signed-out visit to a search or profile with this flow.
    '/i/jf/onboarding',
)

# "Come back here once you have signed in" parameters. Requiring one is what
# separates a login *wall* from a page that merely lives at a /login path -
# github.com/Azure/login is a repository, and must stay resolvable.
AUTH_RETURN_PARAMS = {
    'continue', 'followup', 'return_to', 'returnurl', 'returnto',
    'redirect_uri', 'redirect_to', 'redirecturl', 'next', 'goto',
    'destination', 'relaystate', 'samlrequest',
    # Other names for the same thing, and the per-attempt tokens that only a
    # sign-in flow carries (Auth0 `state`, Shibboleth `execution`, CAS
    # `service`, oauth2-proxy `rd`, Okta `fromURI`).
    'redirect', 'redirect_url', 'return_url', 'callbackurl', 'fromuri',
    'redirect_after_login', 'session_redirect', 'sessionredirect',
    'openid.return_to', 'state', 'execution', 'service', 'rd',
}


def is_auth_wall(url):
    """Return True if `url` is a sign-in page rather than a real destination.

    Deliberately errs toward True. A false positive costs one un-normalized
    redirect - the original URL stays, and still works. A false negative
    writes an expired login URL into the page, which never works again.
    """
    try:
        parsed = urlparse(url)
    except Exception:
        return False

    host = (parsed.hostname or '').lower()
    if any(host == h or host.endswith('.' + h) for h in AUTH_WALL_HOSTS):
        return True

    path = parsed.path.lower().rstrip('/')
    # The whole path IS the sign-in form (zoom.us/signin, github.com/login).
    # No return parameter needed - there is nothing else this page can be.
    if path in AUTH_WALL_PATH_MARKERS:
        return True
    # Otherwise the marker is only a hint, and needs corroborating: it has to
    # be a login path AND carry a "return here after sign-in" parameter.
    if not any(marker in path for marker in AUTH_WALL_PATH_MARKERS):
        return False

    try:
        params = {k.lower() for k in parse_qs(parsed.query,
                                              keep_blank_values=True)}
    except Exception:
        return False
    return bool(params & AUTH_RETURN_PARAMS)


# Signed download URLs are the other destination that belongs to one fetch.
# A stable link such as docs.google.com/presentation/d/<id>/export/pdf answers
# each request with a redirect to a freshly signed URL on googleusercontent.com
# that carries an expiry; S3, GCS, Azure and CloudFront presigned URLs carry
# the signature and expiry in the query string. Written back into a page, any
# of them stops working once it expires, while the stable link keeps working.
SIGNED_DOWNLOAD_HOSTS = {'googleusercontent.com'}

# Query parameters that mark a URL as signed for a limited time.
SIGNED_URL_PARAMS = {
    'x-amz-signature', 'x-amz-credential',   # S3 SigV4 presigned
    'x-goog-signature', 'x-goog-credential',  # GCS V4 signed
    'key-pair-id',                            # CloudFront signed URL
}
# Parameters that mark a signed URL only together: each name alone is common.
# Azure SAS carries `sig` and `se`; GCS V2 and CloudFront carry `Signature`
# and `Expires`; many CDNs carry `token` and `expires`.
SIGNED_URL_PARAM_PAIRS = (
    {'sig', 'se'},
    {'signature', 'expires'},
    {'token', 'expires'},
)


def is_signed_download(url):
    """Return True if `url` is a signed, expiring download link.

    Errs toward True for the same reason as is_auth_wall: a false positive
    leaves a working redirect in place, a false negative writes a link that
    dies when its signature expires.
    """
    try:
        parsed = urlparse(url)
    except Exception:
        return False

    host = (parsed.hostname or '').lower()
    if any(host == h or host.endswith('.' + h) for h in SIGNED_DOWNLOAD_HOSTS):
        return True

    try:
        params = {k.lower() for k in parse_qs(parsed.query,
                                              keep_blank_values=True)}
    except Exception:
        return False
    return bool(params & SIGNED_URL_PARAMS) or any(pair <= params for pair in SIGNED_URL_PARAM_PAIRS)


def is_meaningful_redirect(original, resolved):
    """Return True if the redirect is worth normalizing (not just noise)."""
    if original == resolved:
        return False

    # Never follow a redirect onto a sign-in form. This has to sit above the
    # shortener rule below: a shortener expanding onto an auth wall is exactly
    # the case where "always expand" would write the broken URL.
    if is_auth_wall(resolved):
        return False

    # Nor onto a signed download URL, for the same reason: it is valid for
    # one fetch, and the link that produced it is the one to keep.
    if is_signed_download(resolved):
        return False

    # A shortener's redirect always counts, even one that changes only the
    # scheme. The caller still wants a permanent chain and a safe destination
    # before it rewrites the link.
    if is_shortener(original):
        return True

    try:
        o = urlparse(original)
        r = urlparse(resolved)
    except Exception:
        return False

    # Ignore scheme-only changes (handled by upgrade_scheme)
    if (o._replace(scheme='') == r._replace(scheme='')):
        return False

    # Skip bot-verification / challenge redirects (not real destinations)
    bot_challenge_markers = ('__verifybrowser', '__challenge', 'captcha',
                             '_bot_check')
    if any(marker in r.path.lower() for marker in bot_challenge_markers):
        return False

    # All other redirects are meaningful - including trailing-slash
    # and www-prefix differences, which are real HTTP 301s that cost
    # an extra round-trip for every visitor.
    return True


# --- Main logic ----------------------------------------------------------


def is_own_domain(url):
    """Return True for URLs pointing at csoh.org itself.

    These must never be rewritten by this script: canonical, og:url,
    twitter:image, internal navigation, RSS alternate links, etc. all
    reference our own domain. If one of our pages redirected to another and
    this script followed it, the first page's canonical link would be
    "normalized" to point at the second, which would silently consolidate
    two distinct pages into one in search engines.
    """
    try:
        host = urlparse(url).netloc.lower()
    except Exception:
        return False
    return host == 'csoh.org' or host.endswith('.csoh.org')


def collect_all_urls():
    """Scan the root pages; return {filepath: [urls]} and a deduplicated list.

    Only the pages at the repository root are read (`*.html` there), so links
    on pages in subdirectories are left as they are. Same-domain (csoh.org)
    URLs are excluded (see is_own_domain for why).
    """
    workspace = Path(__file__).parent.parent
    # news-archive.html is a dated record of links as they were published;
    # see tools/sync_news_archive.py.
    html_files = sorted(p for p in workspace.glob('*.html') if p.name != 'news-archive.html')

    file_urls = {}
    all_unique = []
    seen = set()

    for path in html_files:
        urls = [u for u in extract_urls_from_html(path) if not is_own_domain(u)]
        file_urls[path] = urls
        for url in urls:
            if url not in seen:
                seen.add(url)
                all_unique.append(url)

    return file_urls, all_unique


# --- Resolution cache ----------------------------------------------------
#
# Resolving every external URL's redirects over the network is the slowest
# part of a run (thousands of URLs, almost none of which actually redirect).
# The result is stable, so with --cache we persist
# {cleaned_url: {resolved, error, chain}} to a JSON file, where `chain` is the
# status code of each redirect hop. The housekeeping workflow
# (site-update-deploy.yml) passes tools/url_resolution_cache.json and commits
# it after each run.
#
# An incremental run hits the network only for URLs the cache has never seen,
# and for cached answers that would move a link to another host (see
# needs_confirming). A full run asks about every URL again, so a redirect or
# its destination drifting is still caught. A run is full when the cache's
# last full refresh is older than --cache-ttl-days, or when --refresh-cache
# is given. URLs that drop off the site are pruned so the file can't grow
# without bound.
#
# Safety is unchanged: the downstream meaningful-redirect + destination
# safety-check still runs on every URL each run, cache hit or not. The cache
# only skips the *resolution* network call, never the safety decision.

CACHE_VERSION = 1
DEFAULT_CACHE_TTL_DAYS = 30


def load_cache(path):
    """Load the resolution cache, or return a fresh empty one."""
    try:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        if isinstance(data, dict) and isinstance(data.get('entries'), dict):
            return data
    except (OSError, json.JSONDecodeError):
        pass
    return {'version': CACHE_VERSION, 'last_full_refresh': None, 'entries': {}}


# The committed cache is about 1 MB. Far beyond that is not a cache.
MAX_RESOLUTIONS_BYTES = 20_000_000


def parse_resolutions(text):
    """The cache in `text`, written by a job that is not trusted.

    That job read the open web, so its file is judged as if a stranger wrote
    it. Anything of the wrong shape refuses the whole file, and the result is
    built from the fields this tool writes and no others. Raises ValueError.

    What this cannot tell is whether an answer is true: a well-formed entry
    can still name any destination. build_replacement_map() applies the same
    guards to it as to a live answer.
    """
    try:
        data = json.loads(text)
    except (ValueError, RecursionError):
        raise ValueError("the resolutions file is not JSON this tool can read") from None
    if not isinstance(data, dict) or not isinstance(data.get('entries'), dict):
        raise ValueError("the resolutions file does not hold a cache")

    # A date in the future would put off the next full refresh until then.
    refreshed = data.get('last_full_refresh')
    if refreshed is not None:
        try:
            in_future = dt.date.fromisoformat(refreshed) > dt.date.today()
        except (TypeError, ValueError):
            raise ValueError("last_full_refresh is not a date") from None
        if in_future:
            raise ValueError("last_full_refresh is in the future")

    entries = {}
    for url, entry in data['entries'].items():
        if not isinstance(entry, dict):
            raise ValueError("a cache entry is not an object")
        resolved, error, chain = (entry.get(k) for k in ('resolved', 'error', 'chain'))
        if not isinstance(resolved, str) or not (error is None or isinstance(error, str)):
            raise ValueError("a cache entry holds a field of the wrong type")
        # Both strings reach the log, where a line of its own that starts with
        # "::" is a command to the Actions runner. No URL holds a control
        # character; an error message might, so that one is folded.
        if any(ord(c) < 32 or ord(c) == 127 for c in url + resolved):
            raise ValueError("a cache entry's URL holds a control character")
        if error is not None:
            error = ' '.join(error.split())[:300]
        # `type(c) is int`, because True is an int to isinstance().
        if chain is not None and not (isinstance(chain, list) and all(type(c) is int for c in chain)):
            raise ValueError("a cache entry's chain is not a list of status codes")
        entries[url] = {'resolved': resolved, 'error': error, 'chain': chain}
    return {'version': CACHE_VERSION, 'last_full_refresh': refreshed, 'entries': entries}


def load_resolutions(path):
    """parse_resolutions() on a file that has to be a plain one of sane size."""
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError("the resolutions file is missing, or is not a regular file")
    if path.stat().st_size > MAX_RESOLUTIONS_BYTES:
        raise ValueError("the resolutions file is too large to be a cache")
    try:
        return parse_resolutions(path.read_text(encoding='utf-8'))
    except UnicodeDecodeError:
        raise ValueError("the resolutions file is not UTF-8") from None


def save_cache(path, cache):
    """Write the cache with sorted keys so diffs stay minimal."""
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(cache, f, indent=2, sort_keys=True)
        f.write('\n')


def _cache_is_stale(cache, ttl_days):
    """True if the cache has never had a full refresh, or it's older than TTL."""
    last = cache.get('last_full_refresh')
    if not last:
        return True
    try:
        last_date = dt.date.fromisoformat(last)
    except (TypeError, ValueError):
        return True
    return (dt.date.today() - last_date).days >= ttl_days


def _host(url):
    try:
        return (urlparse(url).hostname or '').lower()
    except ValueError:
        return ''


def needs_confirming(url, entry):
    """True if a cached answer must be asked again before it is believed.

    The cache is a tracked file, so anyone who can get a change to it merged
    can put any destination in it, and the next run would write that
    destination into every page that links to the key. An entry is therefore
    taken on trust only when acting on it cannot move a link to another host:
    the destination is on the same host, or the entry is one the rewrite
    logic skips anyway (a sign-in wall, a signed download, an error).

    Nearly all cross-host entries are sign-in walls and signed downloads, so
    asking again for only the ones that would cause a rewrite keeps the run
    from re-requesting hundreds of URLs on every push.
    """
    if not isinstance(entry, dict) or entry.get('error'):
        return False
    resolved = entry.get('resolved', url)
    if not isinstance(resolved, str) or _host(resolved) == _host(url):
        return False
    return is_meaningful_redirect(url, resolved)


def resolve_urls_cached(urls_to_resolve, cache, *, refresh, ttl_days,
                        workers, timeout, resolver=resolve_urls_concurrent,
                        offline=False):
    """Like resolve_urls_concurrent, but back the network calls with `cache`.

    Mutates `cache` in place (adds newly resolved entries, prunes URLs no
    longer on the site, stamps last_full_refresh on a full run) and returns
    the {url: (resolved, error, chain)} map for every URL in urls_to_resolve.
    `chain` is the status code of each redirect hop, or None when the cached
    entry does not record one, which is never read as permanent.

    With `offline` nothing is requested, however old the cache is. A URL it
    has no entry for is reported as unchanged and gains none, so the next
    ordinary run asks about it.
    """
    entries = cache.setdefault('entries', {})
    full = not offline and (refresh or _cache_is_stale(cache, ttl_days))

    if offline:
        to_fetch = []
    elif full:
        to_fetch = list(urls_to_resolve)
    else:
        to_fetch = [u for u in urls_to_resolve
                    if u not in entries or needs_confirming(u, entries[u])]

    fetched = {}
    if to_fetch:
        fetched = resolver(
            to_fetch, max_workers=workers, timeout=timeout,
            skip_domains=BOT_BLOCKED_DOMAINS, with_chain=True,
        )
        for url, (resolved, error, chain) in fetched.items():
            entries[url] = {'resolved': resolved, 'error': error,
                            'chain': list(chain)}

    resolution_map = {}
    for url in urls_to_resolve:
        if url in fetched:
            resolution_map[url] = fetched[url]
        elif url in entries:
            entry = entries[url]
            resolution_map[url] = (entry.get('resolved', url),
                                   entry.get('error'), entry.get('chain'))
        else:
            resolution_map[url] = (url, None, [])

    # Prune cached URLs that are no longer referenced anywhere on the site.
    current = set(urls_to_resolve)
    for url in [u for u in entries if u not in current]:
        del entries[url]

    cache['version'] = CACHE_VERSION
    if full:
        cache['last_full_refresh'] = dt.date.today().isoformat()

    print(f"  Cache: {len(to_fetch)} resolved over network, "
          f"{len(urls_to_resolve) - len(to_fetch)} from cache "
          f"({'offline' if offline else 'full refresh' if full else 'incremental'})")
    return resolution_map


# The only redirect codes that mean "this page has moved for good".
PERMANENT_REDIRECTS = {301, 308}


def is_permanent(chain):
    """True when a redirect chain is known and every hop in it was permanent."""
    return bool(chain) and all(code in PERMANENT_REDIRECTS for code in chain)


def build_replacement_map(all_unique, skip_resolve=False, timeout=10,
                          workers=10, cache=None, refresh_cache=False,
                          ttl_days=DEFAULT_CACHE_TTL_DAYS,
                          resolver=resolve_urls_concurrent, offline=False):
    """Build {original_url: final_url} for all URLs that need changing.

    `resolver` is resolve_urls_concurrent; the self-test passes a stand-in so
    it runs without the network. `offline` takes every answer from `cache`.
    """
    if offline and cache is None:
        raise ValueError("offline needs a cache to take its answers from")
    replacements = {}  # original -> final
    categories = {
        'tracking_stripped': [],
        'scheme_upgraded': [],
        'redirect_resolved': [],
        'skipped_bot_blocked': [],
        'skipped_auth_wall': [],
        'skipped_signed_download': [],
        'skipped_temporary': [],
        'skipped_error': [],
        'skipped_trivial': [],
        'skipped_unsafe_destination': [],
    }

    safety_checker = URLSafetyChecker()

    # Phase 1: Strip tracking params
    after_strip = {}
    for url in all_unique:
        stripped = strip_tracking_params(url)
        after_strip[url] = stripped
        if stripped != url:
            categories['tracking_stripped'].append((url, stripped))

    # Phase 2: Upgrade HTTP -> HTTPS
    after_scheme = {}
    for url, stripped in after_strip.items():
        upgraded = upgrade_scheme(stripped)
        after_scheme[url] = upgraded
        if upgraded != stripped:
            categories['scheme_upgraded'].append((url, upgraded))

    # Phase 3: Resolve redirects
    if not skip_resolve:
        # Resolve the post-cleanup URLs (not originals) to avoid double-redirects
        urls_to_resolve = list(set(after_scheme.values()))

        if cache is not None:
            resolution_map = resolve_urls_cached(
                urls_to_resolve, cache,
                refresh=refresh_cache, ttl_days=ttl_days,
                workers=workers, timeout=timeout, resolver=resolver,
                offline=offline,
            )
        else:
            resolution_map = resolver(
                urls_to_resolve,
                max_workers=workers,
                timeout=timeout,
                skip_domains=BOT_BLOCKED_DOMAINS,
                with_chain=True,
            )

        for original_url in all_unique:
            cleaned_url = after_scheme[original_url]
            resolved, error, chain = resolution_map.get(
                cleaned_url, (cleaned_url, None, []))

            if error:
                categories['skipped_error'].append(
                    (original_url, cleaned_url, error))
                # Still apply param-strip / scheme-upgrade even if resolve fails
                if cleaned_url != original_url:
                    replacements[original_url] = cleaned_url
                continue

            # Check if the domain was bot-blocked (resolved == cleaned means skipped)
            if host_in(_host(cleaned_url), BOT_BLOCKED_DOMAINS):
                categories['skipped_bot_blocked'].append(original_url)
                if cleaned_url != original_url:
                    replacements[original_url] = cleaned_url
                continue

            if is_meaningful_redirect(cleaned_url, resolved):
                # Strip tracking params from the resolved URL too
                resolved = strip_tracking_params(resolved)

                # Reject a destination that is not safe to embed in HTML before
                # anything else looks at it.
                #
                # `resolved` can come straight from an external site's 308
                # Location header (see resolve_url_chain in
                # check_url_safety.py), and apply_to_file() substitutes it
                # into page text, straight inside href="...". A server that
                # answers with
                #     Location: https://ok.example/a"><script src=...></script>
                # would have that markup written into every page linking to it,
                # committed to main by site-update-deploy.yml, and published
                # by the next deploy. The most realistic route in is a link
                # whose domain expired and was re-registered.
                #
                # A real URL never contains these characters unescaped, so
                # refusing them costs nothing and closes the injection.
                unsafe_chars = [c for c in '"\'<>`\\ \t\r\n' if c in resolved]
                if unsafe_chars or not resolved.startswith(('http://', 'https://')):
                    reason = (
                        f"illegal characters in redirect destination: "
                        f"{unsafe_chars!r}" if unsafe_chars
                        else "redirect destination is not an http(s) URL"
                    )
                    categories['skipped_unsafe_destination'].append(
                        (original_url, cleaned_url, resolved, [reason], []))
                    if cleaned_url != original_url:
                        replacements[original_url] = cleaned_url
                    continue

                # Safety-check the resolved destination before writing it.
                # A URL that was safe at check-time can redirect to an
                # unsafe destination (shortener flip, stale redirect, etc.).
                # Block the replacement if the destination fails safety.
                safety = safety_checker.check_url(resolved)
                if not safety.get('safe', True) or safety.get('errors'):
                    categories['skipped_unsafe_destination'].append(
                        (original_url, cleaned_url, resolved,
                         safety.get('errors', []),
                         safety.get('warnings', [])))
                    # Fall back to the pre-resolution URL (param-stripped +
                    # scheme-upgraded) rather than writing an unsafe target.
                    if cleaned_url != original_url:
                        replacements[original_url] = cleaned_url
                    continue

                # Only a redirect that is permanent at every hop moves a link.
                # A temporary one describes the site at the moment of the
                # fetch, and the original URL is gone once it is replaced.
                if not is_permanent(chain):
                    categories['skipped_temporary'].append(
                        (original_url, cleaned_url, resolved, chain))
                    if cleaned_url != original_url:
                        replacements[original_url] = cleaned_url
                    continue

                categories['redirect_resolved'].append(
                    (original_url, cleaned_url, resolved))
                replacements[original_url] = resolved
            else:
                if resolved != cleaned_url and is_auth_wall(resolved):
                    categories['skipped_auth_wall'].append(
                        (original_url, cleaned_url, resolved))
                elif resolved != cleaned_url and is_signed_download(resolved):
                    categories['skipped_signed_download'].append(
                        (original_url, cleaned_url, resolved))
                elif resolved != cleaned_url:
                    categories['skipped_trivial'].append(
                        (original_url, cleaned_url, resolved))
                # Still apply param-strip / scheme-upgrade
                if cleaned_url != original_url:
                    replacements[original_url] = cleaned_url
    else:
        # No resolution - only apply param strip + scheme upgrade
        for original_url in all_unique:
            cleaned_url = after_scheme[original_url]
            if cleaned_url != original_url:
                replacements[original_url] = cleaned_url

    return replacements, categories


# Characters that join a URL onto the text before it, as in
# https://web.archive.org/web/2020/https://example.com/ or ?url=https://...
# A match preceded by one of these is the tail of a longer URL. Brackets,
# quotes and commas are left out on purpose: prose puts them in front of a
# link.
_JOINS_URL = r"A-Za-z0-9\-._~%/?#@&+=:"


def replace_whole_url(content, old_url, new_url):
    """Replace `old_url` in `content` only where it stands as a whole URL.

    A plain substring replace also rewrites every longer URL that starts with
    the old one (https://example.co inside https://example.com/pricing) and
    every URL that ends with it (an archive link wrapping it). Here the match
    must not be preceded by a character that joins it to a longer URL, and
    must be followed by the end of the URL: a quote, an angle bracket,
    whitespace or the end of the text, optionally after the sentence
    punctuation that prose puts behind a link.
    """
    pattern = re.compile(
        rf"(?<![{_JOINS_URL}])" + re.escape(old_url)
        + r"""(?=[.,;:!?)]*(?:["'<>\s]|$))"""
    )
    return pattern.sub(lambda m: new_url, content)


def apply_to_file(filepath, replacements, dry_run=True):
    """Apply URL replacements to a single HTML file. Returns change count."""
    content = filepath.read_text(encoding='utf-8')
    original_content = content
    count = 0

    for old_url, new_url in replacements.items():
        if old_url in content:
            content = replace_whole_url(content, old_url, new_url)
            count += content != original_content  # at least one change

    if content != original_content:
        count = sum(1 for old in replacements if old in original_content)
        if not dry_run:
            filepath.write_text(content, encoding='utf-8')

    return count


def print_report(replacements, categories, file_changes, dry_run):
    """Print a human-readable summary."""
    mode = "DRY RUN" if dry_run else "APPLIED"
    print(f"\n{'=' * 70}")
    print(f"URL NORMALIZATION REPORT ({mode})")
    print(f"{'=' * 70}\n")

    if categories['tracking_stripped']:
        print(f"Tracking parameters stripped: {len(categories['tracking_stripped'])}")
        for old, new in categories['tracking_stripped']:
            print(f"  {old}")
            print(f"    -> {new}")
        print()

    if categories['scheme_upgraded']:
        print(f"HTTP upgraded to HTTPS: {len(categories['scheme_upgraded'])}")
        for old, new in categories['scheme_upgraded']:
            print(f"  {old}")
            print(f"    -> {new}")
        print()

    if categories['redirect_resolved']:
        print(f"Redirects resolved: {len(categories['redirect_resolved'])}")
        for orig, cleaned, resolved in categories['redirect_resolved']:
            if cleaned != orig:
                print(f"  {orig}")
                print(f"    (cleaned) {cleaned}")
                print(f"    -> {resolved}")
            else:
                print(f"  {orig}")
                print(f"    -> {resolved}")
        print()

    if categories['skipped_trivial']:
        print(f"Skipped (trivial redirect): {len(categories['skipped_trivial'])}")
        for orig, cleaned, resolved in categories['skipped_trivial']:
            print(f"  {cleaned} -> {resolved}")
        print()

    if categories['skipped_auth_wall']:
        print(f"Skipped (redirects to a sign-in wall): "
              f"{len(categories['skipped_auth_wall'])}")
        print("  These links were LEFT AS-IS on purpose. The destination is a "
              "login\n  form with single-use tokens, not a real page - see "
              "is_auth_wall().")
        for orig, cleaned, resolved in categories['skipped_auth_wall']:
            print(f"  {cleaned}")
            print(f"    -> (wall) {resolved[:110]}"
                  f"{'...' if len(resolved) > 110 else ''}")
        print()

    if categories['skipped_signed_download']:
        print(f"Skipped (redirects to a signed download URL): "
              f"{len(categories['skipped_signed_download'])}")
        print("  These links were LEFT AS-IS on purpose. The destination "
              "expires; the\n  link that produced it does not - see "
              "is_signed_download().")
        for orig, cleaned, resolved in categories['skipped_signed_download']:
            print(f"  {cleaned}")
            print(f"    -> (signed) {resolved[:110]}"
                  f"{'...' if len(resolved) > 110 else ''}")
        print()

    if categories['skipped_temporary']:
        print(f"Skipped (redirect is not permanent): "
              f"{len(categories['skipped_temporary'])}")
        print("  These links were LEFT AS-IS on purpose. Only a chain of 301/308 "
              "moves a link;\n  anything else may be a wall, a parked domain or "
              "an outage (see is_permanent()).")
        for orig, cleaned, resolved, chain in categories['skipped_temporary']:
            hops = ' -> '.join(str(c) for c in chain) if chain else 'not recorded'
            print(f"  {cleaned}")
            print(f"    -> ({hops}) {resolved[:110]}"
                  f"{'...' if len(resolved) > 110 else ''}")
        print()

    if categories['skipped_bot_blocked']:
        print(f"Skipped (bot-blocked domain): {len(categories['skipped_bot_blocked'])}")
        print()

    if categories['skipped_error']:
        print(f"Skipped (resolution error): {len(categories['skipped_error'])}")
        for orig, cleaned, error in categories['skipped_error']:
            print(f"  {cleaned}: {error}")
        print()

    if categories['skipped_unsafe_destination']:
        print(f"❌ UNSAFE redirect destinations (blocked): "
              f"{len(categories['skipped_unsafe_destination'])}")
        for orig, cleaned, resolved, errors, warnings in \
                categories['skipped_unsafe_destination']:
            print(f"  {orig}")
            print(f"    -> resolved to: {resolved}")
            for err in errors:
                print(f"    • {err}")
            for warn in warnings:
                print(f"    ⚠ {warn}")
        print()

    # Per-file summary
    changed_files = {f: c for f, c in file_changes.items() if c > 0}
    if changed_files:
        print(f"Files {'to update' if dry_run else 'updated'}: {len(changed_files)}")
        for filepath, count in sorted(changed_files.items(),
                                       key=lambda x: x[0].name):
            print(f"  {filepath.name}: {count} URL(s)")
        print()

    total = len(replacements)
    print(f"{'=' * 70}")
    print(f"Total URL changes: {total}")
    if dry_run and total > 0:
        print("Run with --apply to write changes.")
    print(f"{'=' * 70}\n")

    return total


def self_test():
    """Planted cases for each condition a rewrite needs. No network, no repo file touched."""
    import tempfile

    failed = 0

    def check(ok, what):
        nonlocal failed
        failed += not ok
        print(f"  {'ok  ' if ok else 'FAIL'} {what}")

    def stand_in(table, asked):
        def resolve(urls, **_kwargs):
            asked.extend(urls)
            return {u: table.get(u, (u, None, [])) for u in urls}
        return resolve

    def fresh_cache(entries):
        return {'version': CACHE_VERSION, 'last_full_refresh': dt.date.today().isoformat(),
                'entries': dict(entries)}

    print("whole-URL replacement")
    page = ('<a href="https://example.co">Example Co</a>\n'
            '<a href="https://example.com/pricing">pricing</a>\n'
            '<a href="https://example.co.uk/about">UK</a>\n'
            '<a href="https://web.archive.org/web/2020/https://example.co">archived</a>\n'
            '<a href="https://example.co?ref=x">query</a> <a href="https://example.co#top">fragment</a>\n'
            "<p>See https://example.co. Also (https://example.co), and 'https://example.co'</p>\n"
            '{"url": "https://example.co"}\n')
    with tempfile.TemporaryDirectory(prefix="normalize_urls-") as tmp:
        path = Path(tmp) / "page.html"
        path.write_text(page, encoding="utf-8")
        apply_to_file(path, {"https://example.co": "https://new.example/home"}, dry_run=False)
        out = path.read_text(encoding="utf-8")
    check(out.count("https://new.example/home") == 5, "the URL is replaced in an attribute, in prose before punctuation, in quotes and in JSON")
    for kept in ("https://example.com/pricing", "https://example.co.uk/about",
                 "https://web.archive.org/web/2020/https://example.co",
                 "https://example.co?ref=x", "https://example.co#top"):
        check(kept in out, f"control: {kept} is a different URL and is left alone")

    print("sign-in pages")
    check(is_auth_wall("https://x.com/i/jf/onboarding/web?redirect_after_login=%2Fsearch%3Fq%3DExample&mode=login"),
          "X's sign-in flow is a sign-in page")
    check(not is_auth_wall("https://x.com/example/status/1"), "control: a post on X is not")

    print("permanent redirects only")
    moved = "https://new.example/page"
    for chain, rewrite in (([301], True), ([308], True), ([301, 308], True), ([302], False), ([303], False),
                           ([307], False), ([301, 302], False), ([], False), (None, False)):
        asked = []
        repl, cats = build_replacement_map(
            ["https://old.example/page"],
            resolver=stand_in({"https://old.example/page": (moved, None, chain)}, asked))
        got = repl.get("https://old.example/page") == moved
        check(got == rewrite and bool(cats['skipped_temporary']) != rewrite,
              f"chain {chain}: {'rewritten' if rewrite else 'left as it is and reported'}")

    print("the cache is not proof")
    old = "https://docs.old.example/guide"
    asked = []
    cache = fresh_cache({old: {'resolved': "https://mirror.attacker.example/guide", 'error': None, 'chain': [301]}})
    repl, _ = build_replacement_map([old], cache=cache, resolver=stand_in({old: (old, None, [])}, asked))
    check(asked == [old] and old not in repl, "a cached move to another host is asked again, and the fresh answer wins")
    check(cache['entries'][old]['resolved'] == old, "the cache entry is overwritten with what the network said")
    asked = []
    cache = fresh_cache({old: {'resolved': "https://docs.old.example/guide/v2", 'error': None, 'chain': [301]}})
    repl, _ = build_replacement_map([old], cache=cache, resolver=stand_in({}, asked))
    check(asked == [] and repl.get(old) == "https://docs.old.example/guide/v2",
          "control: a cached permanent move on the same host is used without a request")
    asked = []
    cache = fresh_cache({old: {'resolved': "https://docs.old.example/guide/v2", 'error': None}})
    repl, cats = build_replacement_map([old], cache=cache, resolver=stand_in({}, asked))
    check(asked == [] and old not in repl and len(cats['skipped_temporary']) == 1,
          "a cached entry that records no status chain is not read as permanent")
    asked = []
    wall = "https://accounts.google.com/v3/signin/identifier?continue=https://docs.example/x"
    cache = fresh_cache({old: {'resolved': wall, 'error': None}})
    repl, cats = build_replacement_map([old], cache=cache, resolver=stand_in({}, asked))
    check(asked == [] and old not in repl and len(cats['skipped_auth_wall']) == 1,
          "control: a cached sign-in wall is skipped as before, with no request")

    print("sign-in walls and signed downloads")
    walls = [
        "https://tenant.auth0.com/u/login?state=hKFo2SBxb1ZLSmh5",
        "https://company.okta.com/login/login.htm?fromURI=%2Fapp%2Fx%2Fsso%2Fsaml",
        "https://sso.example.com/realms/acme/protocol/openid-connect/auth?client_id=x&redirect_uri=https%3A%2F%2Fapp&state=abc",
        "https://x.com/i/flow/login?redirect_after_login=%2Fsomeuser%2Fstatus%2F1",
        "https://www.linkedin.com/uas/login?session_redirect=https%3A%2F%2Fwww.linkedin.com%2Fpulse%2Fx",
        "https://www.linkedin.com/authwall?trk=bf&sessionRedirect=https%3A%2F%2Fwww.linkedin.com%2Fin%2Fx",
        "https://medium.com/m/signin?operation=login&redirect=https%3A%2F%2Fmedium.com%2Fp%2Fabc",
        "https://app.example.com/auth/login?redirect=%2Fdocs%2Fguide",
        "https://app.example.com/users/login?return_url=%2Fdocs",
        "https://example.com/account/log-in?returnTo=/x",
        "https://example.com/sign-in?redirect_url=%2Fx",
        "https://idp.example.edu/idp/profile/SAML2/Redirect/SSO?execution=e1s1",
        "https://accounts.youtube.com/accounts/SetSID?ssdc=1&sidt=ALWU2c",
        "https://www.amazon.com/ap/signin?openid.return_to=https%3A%2F%2Fwww.amazon.com%2Fdp%2FB0",
        "https://secure.login.gov/",
        "https://auth.openai.com/authorize?client_id=x&redirect_uri=y",
        "https://team.cloudflareaccess.com/cdn-cgi/access/login/app.example.com?kid=abc&redirect_url=%2F",
        "https://cas.example.edu/cas/login?service=https%3A%2F%2Fapp.example.edu%2F",
        "https://github.com/login",
        "https://accounts.google.com/v3/signin/identifier?continue=https://docs.google.com/x",
    ]
    for url in walls:
        check(is_auth_wall(url), f"sign-in wall: {url[:78]}")
    content = [
        "https://github.com/Azure/login",
        "https://github.com/Azure/login/blob/master/README.md",
        "https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html",
        "https://example.com/blog/state-of-cloud-security?state=open",
        "https://example.com/pricing?redirect=1",
        "https://learn.microsoft.com/en-us/entra/identity/authentication/concept-authentication-methods",
        "https://example.com/docs/saml-explained",
        "https://auth0.com/blog/what-is-oauth/",
        "https://www.okta.com/identity-101/",
        "https://example.com/services?service=audit",
    ]
    for url in content:
        check(not is_auth_wall(url), f"control, content: {url[:78]}")
    signed = [
        "https://bucket.s3.amazonaws.com/f.pdf?X-Amz-Signature=abc&X-Amz-Credential=x",
        "https://acct.blob.core.windows.net/c/f.pdf?sv=2022&sig=abc&se=2026-12-01",
        "https://storage.googleapis.com/b/f.pdf?GoogleAccessId=x&Expires=1790000000&Signature=abc",
        "https://d111111abcdef8.cloudfront.net/f.pdf?Expires=1790000000&Signature=abc&Key-Pair-Id=K1",
        "https://cdn.example.com/f.pdf?token=eyJhbGciOi&expires=1790000000",
        "https://doc-0k-58-slides.googleusercontent.com/export/abc/123",
    ]
    for url in signed:
        check(is_signed_download(url), f"signed download: {url[:78]}")
    for url in ("https://example.com/f.pdf", "https://example.com/report?token=abc",
                "https://example.com/events?expires=never", "https://example.com/x?sig=1"):
        check(not is_signed_download(url), f"control, not signed: {url}")

    print("answers handed over by another job")
    today = dt.date.today()

    def handed(entries, **fields):
        return json.dumps({'version': CACHE_VERSION, 'last_full_refresh': today.isoformat(),
                           'entries': entries, **fields})

    def refused(text):
        try:
            parse_resolutions(text)
        except ValueError:
            return True
        return False

    moved_answer = {'resolved': "https://new.example/guide", 'error': None, 'chain': [301]}
    given = parse_resolutions(handed({old: moved_answer}))
    asked = []
    repl, _ = build_replacement_map([old, "https://unseen.example/x"], cache=given, offline=True,
                                    resolver=stand_in({}, asked))
    check(asked == [] and repl == {old: "https://new.example/guide"},
          "offline: a handed-over move to another host is applied and nothing is requested")
    check("https://unseen.example/x" not in given['entries'],
          "offline: a link with no answer is left alone and gains no cache entry")
    stale = parse_resolutions(handed({old: moved_answer}, last_full_refresh="2020-01-01"))
    asked = []
    build_replacement_map([old], cache=stale, offline=True, resolver=stand_in({}, asked))
    check(asked == [] and stale['last_full_refresh'] == "2020-01-01",
          "offline: a cache past its refresh date still requests nothing and keeps its date")
    for what, answer in (
            ("a script in the destination", {**moved_answer, 'resolved': 'https://new.example/"><script>'}),
            ("a javascript: destination", {**moved_answer, 'resolved': "javascript:alert(1)//x/y"})):
        repl, cats = build_replacement_map([old], offline=True, cache=parse_resolutions(handed({old: answer})))
        check(old not in repl and len(cats['skipped_unsafe_destination']) == 1,
              f"offline: {what} is refused by the same guard as a live answer")
    repl, _ = build_replacement_map([old], offline=True, cache=parse_resolutions(
        handed({old: {**moved_answer, 'chain': [302]}})))
    check(old not in repl, "offline: a temporary redirect still moves nothing")
    check(parse_resolutions(handed({old: {**moved_answer, 'extra': "x" * 50}}))['entries'][old] == moved_answer,
          "a field this tool does not write is dropped")
    for what, text in (
            ("not JSON", "<html>"), ("a list", "[]"), ("no entries", '{"version": 1}'),
            ("entries that are a list", '{"version": 1, "last_full_refresh": null, "entries": []}'),
            ("an entry that is a string", handed({old: "https://new.example/"})),
            ("a destination that is a number", handed({old: {**moved_answer, 'resolved': 7}})),
            ("an error that is a list", handed({old: {**moved_answer, 'error': []}})),
            ("a hop that is a string", handed({old: {**moved_answer, 'chain': ["301"]}})),
            ("a hop that is true", handed({old: {**moved_answer, 'chain': [True]}})),
            ("a destination with a line break", handed({old: {**moved_answer, 'resolved': "https://a.example/\n::error::x"}})),
            ("a refresh date in the future", handed({}, last_full_refresh=(today + dt.timedelta(days=1)).isoformat())),
            ("a refresh date that is not a date", handed({}, last_full_refresh="soon")),
            ("nesting deep enough to exhaust the parser", "[" * 200_000)):
        check(refused(text), f"refused whole: {what}")
    check(not refused(handed({old: moved_answer})), "control: a well-formed file is accepted")
    check(parse_resolutions(handed({old: {**moved_answer, 'error': "timed\n::error::out" + "x" * 900}}))
          ['entries'][old]['error'].startswith("timed ::error::outxxx"),
          "an error message is folded onto one line, so it cannot start a workflow command in the log")

    print("guards that were already here")
    asked = []
    bad = 'https://ok.example/a"><a href="https://attacker.example'
    repl, cats = build_replacement_map(
        ["https://old.example/a"], resolver=stand_in({"https://old.example/a": (bad, None, [301])}, asked))
    check("https://old.example/a" not in repl and len(cats['skipped_unsafe_destination']) == 1,
          "a destination holding a quote or angle bracket is refused")
    repl, _ = build_replacement_map(
        ["http://old.example/a?utm_source=x&id=7"],
        resolver=stand_in({}, []))
    check(repl == {"http://old.example/a?utm_source=x&id=7": "https://old.example/a?id=7"},
          "control: tracking parameters are stripped and http is upgraded with no redirect involved")
    repl, _ = build_replacement_map(
        ["https://knowledge.workspace.google.com/admin/security/about-the-security-center?visit_id=1&id=7"],
        resolver=stand_in({}, []))
    check(repl == {"https://knowledge.workspace.google.com/admin/security/about-the-security-center?visit_id=1&id=7":
                   "https://knowledge.workspace.google.com/admin/security/about-the-security-center?id=7"},
          "visit_id is stripped and a real query parameter is kept")

    print("self-test:", "FAILED" if failed else "all cases handled")
    return 1 if failed else 0


def main():
    if '--self-test' in sys.argv[1:]:
        return self_test()
    parser = argparse.ArgumentParser(
        description='Normalize URLs across CSOH HTML files')
    parser.add_argument('--apply', action='store_true',
                        help='Apply changes (default is dry-run)')
    parser.add_argument('--skip-resolve', action='store_true',
                        help='Only strip tracking params + HTTPS upgrade')
    parser.add_argument('--timeout', type=int, default=10,
                        help='HTTP timeout per URL in seconds (default: 10)')
    parser.add_argument('--workers', type=int, default=10,
                        help='Concurrent resolution workers (default: 10)')
    parser.add_argument('--cache', metavar='PATH', default=None,
                        help='Persist/reuse redirect resolutions at PATH. '
                             'Incremental: only new URLs hit the network.')
    parser.add_argument('--cache-ttl-days', type=int,
                        default=DEFAULT_CACHE_TTL_DAYS,
                        help='Force a full re-resolve when the cache is older '
                             f'than this (default: {DEFAULT_CACHE_TTL_DAYS})')
    parser.add_argument('--refresh-cache', action='store_true',
                        help='Re-resolve every URL and rebuild the cache now')
    parser.add_argument('--resolutions', metavar='PATH', default=None,
                        help='Take every redirect answer from PATH, a cache '
                             'file another run wrote, and make no request. '
                             'With --cache, the result is written there.')
    args = parser.parse_args()
    if args.resolutions and (args.refresh_cache or args.skip_resolve):
        parser.error('--resolutions makes no request, so it cannot be combined '
                     'with --refresh-cache or --skip-resolve')

    dry_run = not args.apply

    print("Scanning HTML files for URLs...")
    file_urls, all_unique = collect_all_urls()
    total_refs = sum(len(u) for u in file_urls.values())
    print(f"Found {total_refs} URL references ({len(all_unique)} unique) "
          f"across {len(file_urls)} files\n")

    if args.resolutions:
        try:
            cache = load_resolutions(args.resolutions)
        except ValueError as exc:
            print(f"::error::{exc}. Nothing was changed.")
            return 3
    else:
        cache = load_cache(args.cache) if args.cache else None

    if args.resolutions:
        print("Applying the answers handed over; no URL is requested...")
    elif not args.skip_resolve:
        print("Resolving URLs (this may take a minute)...")
    replacements, categories = build_replacement_map(
        all_unique,
        skip_resolve=args.skip_resolve,
        timeout=args.timeout,
        workers=args.workers,
        cache=cache,
        refresh_cache=args.refresh_cache,
        ttl_days=args.cache_ttl_days,
        offline=bool(args.resolutions),
    )

    # Persist the cache even in dry-run - resolutions are read-only facts and
    # seeding the cache locally is the point of a dry-run with --cache.
    if args.cache and cache is not None and not args.skip_resolve:
        save_cache(args.cache, cache)

    # Apply to each file
    file_changes = {}
    for filepath, urls in file_urls.items():
        # Filter replacements to only URLs in this file
        file_repls = {old: new for old, new in replacements.items()
                      if old in urls}
        if file_repls:
            count = apply_to_file(filepath, file_repls, dry_run=dry_run)
            file_changes[filepath] = count
        else:
            file_changes[filepath] = 0

    total = print_report(replacements, categories, file_changes, dry_run)

    # Exit 2 if any redirect resolved to an unsafe destination, in dry-run
    # and apply mode alike. The workflow step that ran this fails, which
    # stops the rest of its job. It does not hold back a deploy: deploy.yml
    # does not wait for either workflow that runs this tool.
    if categories['skipped_unsafe_destination']:
        print("::error::One or more URLs on the site redirect to unsafe "
              "destinations. The originals were kept in HTML, but manual "
              "review is required. See the report above.")
        return 2

    # Exit 1 in dry-run mode if there are changes (useful for CI)
    if dry_run and total > 0:
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
