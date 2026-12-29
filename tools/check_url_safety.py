#!/usr/bin/env python3
"""
URL Safety Checker for CSOH

The site's shared rules for judging a URL before it goes onto a page. They
read how the URL is written and where its redirects end. This is static
analysis: no malware database or reputation service stands behind it.

Run it by hand on one URL, on a file of URLs or interactively (see Usage).
Other tools import it: check_all_site_urls.py (the site-wide scan the
workflows run), normalize_urls.py, resource_issue_to_card.py, and the submit
tools submit_resource.py, submit_ctf.py and submit_news_source.py.

It checks:
- URL format and structure
- Suspicious patterns (phishing indicators)
- Redirect resolution (follows redirects to check final destination)
- The host against three lists in this file: BLOCKLIST, WHITELIST (trusted
  hosts) and SHORTENER_DOMAINS

A URL is UNSAFE, an error, when it is empty, cannot be parsed, is not http
or https, has no host, or ends on a host in BLOCKLIST. Everything else the
checks find is a warning, and the URL is reported as SUSPICIOUS.

Usage:
    python3 tools/check_url_safety.py <url>
    python3 tools/check_url_safety.py --batch urls.txt
    python3 tools/check_url_safety.py --interactive
    python3 tools/check_url_safety.py --no-resolve <url>
    python3 tools/check_url_safety.py --self-test

By default the URL is requested and its redirects are followed, so the final
destination is what gets judged. --no-resolve skips that request, for one
URL or for a --batch file; --interactive always makes it. The tool reads
what it is given and writes no file. It exits 1 when a URL is unsafe (or an
argument or the batch file is missing) and 0 when every URL is safe or only
suspicious.
"""

import ipaddress
import queue
import sys
import re
import threading
import time
import urllib.request
import urllib.error
from urllib.parse import urljoin, urlparse
from typing import Dict, List, Optional, Tuple

# What makes a URL look suspicious. suspicious_patterns() below applies these.
# A match is a warning, never an error, and a host on WHITELIST skips them
# all. Each check reads the part of the URL it is about, because the same
# text means nothing elsewhere: `.tk` is a top-level domain only at the end of
# the host, four dotted numbers are an address only when they are the host,
# and an `@` hides the real host only when it sits in front of it.

# Top-level domains that cost nothing or close to it, so are cheap to abandon.
THROWAWAY_TLDS = ('tk', 'ml', 'ga', 'cf', 'gq')

# A path that ends in one of these is a program for Windows to run.
EXECUTABLE_EXTENSIONS = ('.exe', '.scr', '.bat', '.cmd', '.vbs')

# Names a phishing page borrows. The pattern below wants one of them and the
# word "login", in either order, anywhere in the URL.
BRAND_NAMES = r'paypal|amazon|microsoft|google|apple'

# Searched for in the whole URL, ignoring case: (what the warning says, regex).
SUSPICIOUS_PATTERNS = [
    ('a brand name with "login"', rf'({BRAND_NAMES}).*login|login.*({BRAND_NAMES})'),
    ('account wording used in phishing', r'secure.*account|verify.*account|suspended.*account'),
    ('ten or more dashes in a row', r'-{10,}'),
]

# A host made only of numbers: 203.0.113.7, and the single-number, octal and
# hex spellings a browser also reads as an address (3405803783, 0xcb.0.113.7).
# No real domain name ends in an all-numeric label.
NUMERIC_HOST = re.compile(r'(0x[0-9a-f]+|[0-9]+)(\.(0x[0-9a-f]+|[0-9]+)){0,3}')

# Domains known to be URL shorteners/redirectors. Matched against the
# hostname as whole domains (see host_in): an entry matches that domain and
# its subdomains.
SHORTENER_DOMAINS = [
    'bit.ly', 'goo.gl', 'tinyurl.com', 'ow.ly', 't.co',
    'is.gd', 'buff.ly', 'rebrand.ly', 'cutt.ly', 'shorturl.at',
]

# Known malicious or spam domains (add to this list as needed). This is the
# one list that makes a URL unsafe: a host here, or a subdomain of one, is an
# error. The first two entries are stand-ins; the blocked-URL example in
# CHECK_URL_SAFETY_README.md uses the first.
BLOCKLIST = [
    'malicious-example.com',
    'spam-domain.tk',
    # Bot-detection redirect trap - legitimate sites 302 to this when they
    # see a non-browser User-Agent. Never a real destination.
    'survey-smiles.com',
]

# Whitelist of trusted domains, matched as whole domains (see host_in). A
# trusted host skips the shortener, pattern, length and subdomain checks, and
# resolve_urls_concurrent() does not request it. It still gets the plain-HTTP
# warning, and the single-URL and interactive modes still follow its redirects.
WHITELIST = [
    'github.com',
    'youtube.com',
    'wiz.io',
    'aws.amazon.com',
    'docs.aws.amazon.com',
    'owasp.org',
    'cisa.gov',
    'nist.gov',
    'csoh.org',
    'microsoft.com',
    'google.com',
    'withgoogle.com',
    'cloudflare.com',
    'wikipedia.org',
]


def host_of(url: str) -> str:
    """The hostname of a URL in lower case, without userinfo or port; '' if none.

    Every list below is matched against this, never against the raw netloc:
    in `https://github.com@203.0.113.7/` the host is the IP address, and
    `github.com` is only a user name. A dot at the end of the host is dropped:
    `example.com.` names the same site as `example.com`, and with the dot left
    on it would match no list.
    """
    try:
        return (urlparse(url).hostname or "").lower().rstrip(".")
    except ValueError:
        return ""


def suspicious_patterns(url: str) -> List[str]:
    """What looks suspicious about a URL, as short phrases; [] if nothing does."""
    try:
        parsed = urlparse(url)
        netloc, path = parsed.netloc, parsed.path.lower()
    except ValueError:
        return []
    host = host_of(url)
    found = []
    # https://github.com@203.0.113.7/ goes to the address; "github.com" is
    # only a user name. An @ later in the URL (a path, a query) hides nothing.
    if '@' in netloc:
        found.append('a user name before the host (@)')
    tld = host.rsplit('.', 1)[-1] if '.' in host else ''
    if tld in THROWAWAY_TLDS:
        found.append(f'throwaway top-level domain (.{tld})')
    is_address = bool(NUMERIC_HOST.fullmatch(host))
    if not is_address:
        try:
            ipaddress.ip_address(host)      # also true for an IPv6 address
            is_address = True
        except ValueError:
            pass
    if is_address:
        found.append('raw IP address as the host')
    # The path, so a query string or a fragment after the file name does not
    # hide it: /tool.exe?download=1 is still a program.
    extension = next((e for e in EXECUTABLE_EXTENSIONS if path.endswith(e)), None)
    if extension:
        found.append(f'executable file ({extension})')
    for says, pattern in SUSPICIOUS_PATTERNS:
        if re.search(pattern, url, re.IGNORECASE):
            found.append(says)
    return found


def host_in(host: str, names) -> bool:
    """True if `host` is one of `names` or a subdomain of one.

    A list entry is a domain, so it matches itself and anything ending in
    "." plus itself. It does not match a host that merely contains the name:
    `github.com.account-verify.tk` and `notgithub.com` are not github.com.
    """
    return bool(host) and any(host == n or host.endswith("." + n) for n in names)


def is_shortener_domain(url: str) -> bool:
    """Check if the URL's domain is a known URL shortener."""
    return host_in(host_of(url), SHORTENER_DOMAINS)


class _ChainRecorder(urllib.request.HTTPRedirectHandler):
    """Follows redirects as urllib does, and notes the status code of each hop.

    The final URL alone cannot say whether a redirect is permanent. A 301 or
    308 is the site saying "this page lives there now"; a 302, 303 or 307 says
    "go there for now", which is what a login wall, a maintenance page, a
    parked domain and a hijacked site all send. Callers that rewrite links
    need to tell the two apart.

    A hop that leaves http(s) is refused: urllib would otherwise follow a
    redirect to ftp:.
    """

    def __init__(self) -> None:
        self.chain: List[int] = []

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlparse(newurl).scheme.lower() not in {"http", "https"}:
            raise urllib.error.HTTPError(newurl, code, "redirect leaves http(s)", headers, fp)
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None:
            self.chain.append(code)
        return new


def resolve_url(url: str, timeout: int = 5) -> Tuple[str, Optional[str]]:
    """Follow redirects and return (final_url, error_or_none)."""
    final, error, _chain = resolve_url_chain(url, timeout)
    return final, error


def resolve_url_chain(url: str, timeout: int = 5) -> Tuple[str, Optional[str], List[int]]:
    """Follow redirects and return (final_url, error_or_none, status code of each hop).

    The chain is empty when nothing redirected, and also when the request
    failed, so an empty chain never means "permanent".

    Uses HEAD first; falls back to GET if HEAD gets any HTTP error status
    (405 Method Not Allowed and the rest: many hosts answer HEAD unreliably).

    SECURITY: only http/https schemes are accepted. urllib.request.urlopen
    will happily handle file://, ftp://, gopher://, etc., which would let a
    malicious URL in HTML trigger SSRF / local-file-read on the CI runner
    (and potentially leak content into a PR comment via the safety report).
    Reject anything that isn't a real web URL before issuing any request.
    """
    try:
        scheme = urlparse(url).scheme.lower()
    except Exception:
        return url, "unparseable URL", []
    if scheme not in {"http", "https"}:
        return url, f"unsupported scheme: {scheme or '(none)'}", []

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers=headers)
        recorder = _ChainRecorder()
        opener = urllib.request.build_opener(recorder)
        try:
            with opener.open(req, timeout=timeout) as resp:
                final = resp.url
                if final and final != url:
                    return final, None, recorder.chain
                return url, None, []
        except urllib.error.HTTPError as e:
            if method == "HEAD" and (e.code == 405 or e.code >= 400):
                continue  # HEAD is unreliable on many hosts; try GET
            # 308 Permanent Redirect, which urllib follows only from Python
            # 3.11. Location may be relative, so resolve it against the URL.
            if e.code == 308:
                location = e.headers.get("Location")
                if location:
                    return urljoin(url, location), None, recorder.chain + [308]
            return url, f"HTTP {e.code}", []
        except Exception as e:
            return url, str(e), []
    return url, None, []


def resolve_urls_concurrent(
    urls: List[str],
    max_workers: int = 10,
    timeout: int = 5,
    skip_domains: Optional[List[str]] = None,
    deadline: Optional[float] = None,
    with_chain: bool = False,
) -> Dict[str, tuple]:
    """Resolve multiple URLs concurrently, returning {original: (resolved, error)}.

    URLs whose domain is in skip_domains are returned unchanged without
    making HTTP requests. `deadline` caps the wall-clock time spent on any
    one URL (default: four times `timeout`); a URL that overruns it is
    returned unchanged with an error.

    With `with_chain`, each value is (resolved, error, chain): the status
    code of every redirect hop, as resolve_url_chain() returns it.
    """
    if skip_domains is None:
        skip_domains = WHITELIST

    results: Dict[str, tuple] = {}

    def finish() -> Dict[str, tuple]:
        return results if with_chain else {u: r[:2] for u, r in results.items()}
    to_resolve: List[str] = []

    for url in urls:
        if host_in(host_of(url), skip_domains):
            results[url] = (url, None, [])
        else:
            to_resolve.append(url)

    if not to_resolve:
        return finish()

    # `timeout` bounds each socket operation, not the request. A server that
    # sends a byte every few seconds, or streams an endless redirect body
    # (urllib reads a 3xx body in full before following it), never trips it,
    # and one such URL would hold the whole scan until the CI job is killed.
    # So every URL also gets a wall-clock deadline, enforced from outside the
    # request: past it, the URL is reported unresolved and its worker is
    # abandoned and replaced. Workers are daemon threads because an abandoned
    # one may never return, and a ThreadPoolExecutor joins its threads at
    # interpreter exit.
    if deadline is None:
        deadline = timeout * 4
    # The wait below counts results, so a repeated URL would never complete.
    to_resolve = list(dict.fromkeys(to_resolve))
    pending: "queue.Queue[str]" = queue.Queue()
    for url in to_resolve:
        pending.put(url)
    lock = threading.Lock()
    in_flight: Dict[str, float] = {}

    def worker() -> None:
        while True:
            try:
                url = pending.get_nowait()
            except queue.Empty:
                return
            with lock:
                in_flight[url] = time.monotonic()
            try:
                outcome = resolve_url_chain(url, timeout)
            except Exception as e:
                outcome = (url, str(e), [])
            with lock:
                # Absent means the deadline already reported this URL.
                if in_flight.pop(url, None) is not None:
                    results[url] = outcome

    def start_worker() -> None:
        threading.Thread(target=worker, daemon=True).start()

    # Counted before any worker starts, or a fast result would be counted twice.
    expected = len(results) + len(to_resolve)
    for _ in range(min(max_workers, len(to_resolve))):
        start_worker()

    while True:
        with lock:
            if len(results) >= expected:
                break
            now = time.monotonic()
            overdue = [u for u, t in in_flight.items() if now - t > deadline]
            for url in overdue:
                del in_flight[url]
                results[url] = (url, f"no complete response within {deadline:g}s", [])
        for _ in overdue:
            start_worker()
        time.sleep(0.1)

    return finish()


class URLSafetyChecker:
    def __init__(self):
        self.warnings = []
        self.errors = []

    def check_url(self, url: str, resolved_url: Optional[str] = None,
                  resolve_error: Optional[str] = None) -> Dict:
        """
        Check a URL for safety issues.

        If resolved_url is provided, pattern/blocklist checks run against the
        resolved URL.  Cross-domain redirects are flagged as warnings.
        """
        self.warnings = []
        self.errors = []

        # Basic validation
        if not url or not isinstance(url, str):
            self.errors.append("Invalid URL: empty or not a string")
            return self._result(False, url, resolved_url)

        url = url.strip()

        # Determine which URL to check for patterns
        check_target = resolved_url if resolved_url and resolved_url != url else url

        # Flag cross-domain redirects
        if resolved_url and resolved_url != url:
            try:
                orig_domain = urlparse(url).netloc.lower()
                resolved_domain = urlparse(resolved_url).netloc.lower()
                if orig_domain != resolved_domain:
                    self.warnings.append(
                        f"Redirects to different domain: {orig_domain} -> {resolved_domain}"
                    )
            except Exception:
                pass

        # Note resolution failures (warning, not error - graceful fallback)
        if resolve_error:
            self.warnings.append(f"Could not resolve URL: {resolve_error}")

        # Parse the target URL
        try:
            parsed = urlparse(check_target)
        except Exception as e:
            self.errors.append(f"Failed to parse URL: {e}")
            return self._result(False, url, resolved_url)

        # Check scheme
        if parsed.scheme not in ['http', 'https']:
            self.errors.append(f"Invalid scheme: {parsed.scheme} (only http/https allowed)")
            return self._result(False, url, resolved_url)

        if parsed.scheme == 'http':
            self.warnings.append("Uses HTTP (not HTTPS) - may be insecure")

        # Check domain
        domain = parsed.netloc.lower()
        if not domain:
            self.errors.append("No domain found in URL")
            return self._result(False, url, resolved_url)

        # Lists are matched on the hostname, as whole domains (see host_in).
        host = host_of(check_target)

        # Check against blocklist
        if host_in(host, BLOCKLIST):
            self.errors.append(f"Domain '{domain}' is on blocklist")
            return self._result(False, url, resolved_url)

        # Check if whitelisted (skip pattern checks)
        is_whitelisted = host_in(host, WHITELIST)

        if not is_whitelisted:
            # Check if it's a URL shortener (the domain or a subdomain of it)
            if is_shortener_domain(check_target):
                self.warnings.append(f"URL shortener domain: {domain}")

            # Check suspicious patterns
            for found in suspicious_patterns(check_target):
                self.warnings.append(f"Suspicious pattern detected: {found}")

            # Check domain length (very long domains can be suspicious)
            if len(domain) > 50:
                self.warnings.append(f"Unusually long domain: {len(domain)} characters")

            # Check for excessive subdomains
            parts = domain.split('.')
            if len(parts) > 5:
                self.warnings.append(f"Excessive subdomains: {len(parts)} levels")

        # No critical errors
        return self._result(True, url, resolved_url)

    def _result(self, safe: bool, original_url: Optional[str] = None,
                resolved_url: Optional[str] = None) -> Dict:
        redirected = (resolved_url is not None and original_url is not None
                      and resolved_url != original_url)
        return {
            'safe': safe and len(self.errors) == 0,
            'warnings': self.warnings,
            'errors': self.errors,
            'suspicious': len(self.warnings) > 0,
            'redirected': redirected,
            'resolved_url': resolved_url if redirected else None,
        }

    def check_batch(self, urls: List[str], resolve: bool = True) -> List[Tuple[str, Dict]]:
        """Check multiple URLs, optionally resolving redirects first."""
        results = []

        if resolve:
            unique_urls = list(dict.fromkeys(urls))
            resolution_map = resolve_urls_concurrent(unique_urls)

            for url in urls:
                resolved, error = resolution_map.get(url, (url, None))
                result = self.check_url(url, resolved_url=resolved, resolve_error=error)
                results.append((url, result))
        else:
            for url in urls:
                result = self.check_url(url)
                results.append((url, result))

        return results


def print_result(url: str, result: Dict, verbose: bool = True):
    """Pretty print check result"""
    status = "✅ SAFE" if result['safe'] else "❌ UNSAFE"
    if result['suspicious'] and result['safe']:
        status = "⚠️  SUSPICIOUS (but not blocked)"

    print(f"\n{status}: {url}")

    if result.get('redirected') and result.get('resolved_url'):
        print(f"  -> Resolved to: {result['resolved_url']}")

    if result['errors']:
        print("  ERRORS:")
        for error in result['errors']:
            print(f"    • {error}")

    if result['warnings'] and verbose:
        print("  WARNINGS:")
        for warning in result['warnings']:
            print(f"    • {warning}")


def interactive_mode():
    """Interactive mode for checking URLs"""
    print("=" * 60)
    print("CSOH URL Safety Checker - Interactive Mode")
    print("=" * 60)
    print("Enter URLs to check (one per line)")
    print("Type 'quit' or press Ctrl+C to exit")
    print("=" * 60)

    checker = URLSafetyChecker()

    try:
        while True:
            url = input("\nURL: ").strip()
            if url.lower() in ['quit', 'exit', 'q']:
                break
            if not url:
                continue

            resolved, error = resolve_url(url)
            result = checker.check_url(url, resolved_url=resolved, resolve_error=error)
            print_result(url, result)

            if not result['safe']:
                print("\n⛔ This URL should NOT be added to chat-resources.html")
            elif result['suspicious']:
                print("\n⚠️  Review this URL carefully before adding")
            else:
                print("\n✅ This URL appears safe to add")

    except KeyboardInterrupt:
        print("\n\nExiting...")


def self_test() -> int:
    """Planted URLs for the host lists and the pattern checks. Makes no request.

    The lookalikes carry a trusted name somewhere a substring test would find
    it: as a left-hand label, as a suffix of another domain, or as the user
    name in front of the real host. None may be treated as the trusted site.
    """
    global resolve_url_chain
    failed = 0

    def check(ok: bool, what: str) -> None:
        nonlocal failed
        failed += not ok
        print(f"  {'ok  ' if ok else 'FAIL'} {what}")

    checker = URLSafetyChecker()
    lookalikes = [
        "https://github.com.account-verify.tk/login.exe",
        "https://github.com@203.0.113.7/secure-account/verify",
        "https://notgithub.com/paypal-login",
        "https://wiz.io.evil.example/secure-account",
        "https://csoh.org.evil.example/verify-account",
    ]
    trusted = [
        "https://github.com/CloudSecurityOfficeHours/csoh.org",
        "https://gist.github.com/someone/abc",
        "https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html",
        "https://GitHub.com:443/login",
        "https://cloud.withgoogle.com/cloudsecurity/podcast/",
    ]
    for url in lookalikes:
        check(bool(checker.check_url(url)["warnings"]), f"{url}: not treated as a trusted site, warnings raised")
    for url in trusted:
        result = checker.check_url(url)
        check(result["safe"] and not result["warnings"], f"control: {url} is trusted")

    asked: List[str] = []
    real = resolve_url_chain
    try:
        def recording(url: str, timeout: int = 5):
            asked.append(url)
            return url, None, []

        resolve_url_chain = recording
        results = resolve_urls_concurrent(lookalikes + trusted)
    finally:
        resolve_url_chain = real
    check(sorted(asked) == sorted(lookalikes), "redirects are followed for every lookalike and for no trusted site")
    check(len(results) == len(lookalikes) + len(trusted) and all(len(v) == 2 for v in results.values()),
          "control: every URL gets a two-value result")

    # The last one ends the host with a dot, which names the same site.
    for url in ("https://survey-smiles.com/x", "https://www.survey-smiles.com/x", "https://survey-smiles.com./x"):
        check(not checker.check_url(url)["safe"], f"{url}: on the blocklist")
    for url in ("https://notsurvey-smiles.com/x", "https://survey-smiles.com.example.org/x"):
        check(checker.check_url(url)["safe"], f"control: {url} is a different domain and is not blocked")
    check(is_shortener_domain("https://bit.ly:443/abc") and not is_shortener_domain("https://rabbit.ly/abc"),
          "a shortener is recognised with a port, and a host that only ends in its letters is not")
    check(host_of("https://[bad") == "" and not host_in("", WHITELIST), "a URL with no readable host matches no list")

    # The suspicious-pattern warnings. Each is judged on the part of the URL
    # it is about (the host, the path, the user name), so every case below is
    # paired with a control that holds the same text somewhere it means
    # nothing. `says` is a few words of the warning that case should raise.
    def warned(url: str, says: str) -> bool:
        return any(says in w for w in checker.check_url(url)["warnings"])

    pattern_cases = [
        # (words of the warning, URLs that must raise it, URLs that must not)
        ("top-level domain",
         ["https://free-prizes.tk/claim/now", "https://a.b.example.gq/x?y=1", "https://free-prizes.ml"],
         ["https://example.com/files/notes.tk", "https://example.com/?next=x.ml"]),
        ("IP address",
         ["https://203.0.113.7/login", "http://203.0.113.7:8080/", "https://[2001:db8::1]/x",
          "https://3405803783/x", "https://0xcb.0.113.7/", "https://203.0.113.7./x"],
         ["https://example.com/releases/1.2.3.4/notes", "https://search.example.net/rdap/?query=203.0.113.7"]),
        ("executable file",
         ["https://example.com/setup.EXE", "https://example.com/tool.exe?download=1", "https://example.com/a/run.vbs#top"],
         ["https://example.com/exe/guide.html", "https://example.com/what-is-cmd.exe-doing/"]),
        ("brand name",
         ["https://example.com/google-login", "https://paypal-login.example.com/", "https://apple.example.com/login",
          "https://login-microsoft.example.com/"],
         ["https://www.amazon.com/dp/1098107004", "https://googleprojectzero.blogspot.com/2024/01/x.html",
          "https://example.com/login"]),
        ("user name before the host",
         ["https://github.com@203.0.113.7/x", "https://user:pw@example.com/"],
         ["https://infosec.example/@someone/115095803130379945", "https://example.com/?to=a@b.example"]),
        ("account wording",
         ["https://example.com/verify-your-account", "https://secure-my-account.example.com/"],
         ["https://example.com/account/settings"]),
        ("dashes in a row",
         ["https://example.com/a------------b"],
         ["https://example.com/a-b-c-d-e-f-g-h-i-j-k"]),
    ]
    for says, raise_it, stay_quiet in pattern_cases:
        for url in raise_it:
            check(warned(url, says), f"{url}: warns about {says}")
        for url in stay_quiet:
            check(not warned(url, says), f"control: {url} does not warn about {says}")
    check(all(checker.check_url(u)["safe"] for _, urls, _ in pattern_cases for u in urls),
          "control: a suspicious pattern is a warning and does not make a URL unsafe")
    quiet = checker.check_url("https://www.amazon.com.evil.example/google-login.exe")
    trusted_host = checker.check_url("https://github.com/someone/google-login/releases/tool.exe")
    check(len(quiet["warnings"]) >= 2 and not trusted_host["warnings"],
          "control: a trusted host skips the pattern checks, a host that only starts with a trusted name does not")

    print("self-test:", "FAILED" if failed else "all cases handled")
    return 1 if failed else 0


USAGE = """Usage:
  Single URL:    python3 tools/check_url_safety.py <url>
  Batch file:    python3 tools/check_url_safety.py --batch urls.txt
  Interactive:   python3 tools/check_url_safety.py --interactive
  No resolution: python3 tools/check_url_safety.py --no-resolve <url>
  Self-test:     python3 tools/check_url_safety.py --self-test"""


def main():
    if len(sys.argv) < 2:
        print(USAGE)
        sys.exit(1)

    if sys.argv[1] in ('-h', '--help'):
        print(USAGE)
        sys.exit(0)

    if sys.argv[1] == '--self-test':
        sys.exit(self_test())

    resolve = '--no-resolve' not in sys.argv
    args = [a for a in sys.argv[1:] if a != '--no-resolve']

    checker = URLSafetyChecker()

    # Interactive mode
    if args[0] == '--interactive':
        interactive_mode()
        return

    # Batch mode
    if args[0] == '--batch':
        if len(args) < 2:
            print("Error: --batch requires a filename")
            sys.exit(1)

        filename = args[1]
        try:
            with open(filename, 'r') as f:
                urls = [line.strip() for line in f if line.strip()]
        except FileNotFoundError:
            print(f"Error: File '{filename}' not found")
            sys.exit(1)

        results = checker.check_batch(urls, resolve=resolve)

        safe_count = sum(1 for _, r in results if r['safe'])
        unsafe_count = sum(1 for _, r in results if not r['safe'])
        suspicious_count = sum(1 for _, r in results if r['suspicious'] and r['safe'])

        print(f"\n{'=' * 60}")
        print(f"Checked {len(urls)} URLs")
        print(f"  ✅ Safe: {safe_count}")
        print(f"  ⚠️  Suspicious: {suspicious_count}")
        print(f"  ❌ Unsafe: {unsafe_count}")
        print(f"{'=' * 60}\n")

        for url, result in results:
            print_result(url, result, verbose=False)

        if unsafe_count > 0:
            print(f"\n⛔ {unsafe_count} URL(s) should NOT be added")
            sys.exit(1)

    # Single URL mode
    else:
        url = args[0]
        if resolve:
            resolved, error = resolve_url(url)
        else:
            resolved, error = url, None
        result = checker.check_url(url, resolved_url=resolved, resolve_error=error)
        print_result(url, result)

        if not result['safe']:
            print("\n⛔ This URL should NOT be added to chat-resources.html")
            sys.exit(1)
        elif result['suspicious']:
            print("\n⚠️  Review this URL carefully before adding")
        else:
            print("\n✅ This URL appears safe to add")


if __name__ == '__main__':
    main()
