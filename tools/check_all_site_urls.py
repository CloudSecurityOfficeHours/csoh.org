#!/usr/bin/env python3
"""
Check all URLs across every HTML page of the site for safety (the pages
tools/site_pages.py lists: the root and every page directory).

Three-phase pipeline:
  1. Extract  - collect all URLs from every HTML file (root + subdirs), deduplicate
  2. Resolve  - batch-resolve unique URLs concurrently (skip whitelisted domains);
                with --resolve-added-since REV, only URLs added since REV
  3. Check    - run safety checks on resolved URLs, per file

Phase 1 collects http(s) URLs only, so on its own it cannot see a link that
uses any other scheme. Every href is therefore also held to a short list of
schemes (see ALLOWED_HREF_SCHEMES), and a link outside it is reported as
unsafe. `--self-test` proves that check on planted links and writes nothing.

Usage:
    python3 tools/check_all_site_urls.py
        every URL, following redirects (takes minutes)
    python3 tools/check_all_site_urls.py --no-resolve
        every URL as written (seconds, no network)
    python3 tools/check_all_site_urls.py --resolve-added-since REV
        follow redirects only for URLs added since git revision REV
    python3 tools/check_all_site_urls.py --self-test
        planted link schemes, no network

It reads the pages and writes no file: the report goes to standard output.
The rules are check_url_safety.py's. A URL is unsafe when the host it ends
on (after its redirects, when they are followed) is on that file's
BLOCKLIST, when it cannot be parsed, or when it is a link with a scheme that
is not allowed. Everything else the rules find makes a URL suspicious: a
warning in the report for a person to read.

Exits 1 when any URL is unsafe, 0 when every URL is safe or only suspicious,
and 2 on an argument it does not know.

Who runs it:
  - check-url-safety.yml: on every pull request that changes a page, with
    --resolve-added-since the pull request's base; and in full every Monday
    and on demand.
  - site-update-deploy.yml, the housekeeping workflow that runs on each push
    to main that changes site files, in full. A failure stops that run
    before it normalizes URLs or captures previews; its SRI hash commit is
    still made. It does not stop the site from publishing, because
    deploy.yml does not wait for that workflow.
  - normalize-urls.yml, monthly, in full, before it rewrites any link.

normalize_urls.py imports extract_urls_from_html() from this file, so a
change to which URLs it collects also changes which links get normalized.
"""

import html as html_lib
import re
import subprocess
import sys
from check_url_safety import URLSafetyChecker, resolve_urls_concurrent
from site_pages import REPO, site_pages


# Regions whose text is sample content rather than links: code blocks and
# HTML comments. Blanked out before the prose URL sweep in
# extract_urls_from_html (attribute extraction is unaffected).
#
# <script> and <style> are deliberately NOT stripped. Inline scripts are
# banned site-wide by check_csp.py, so the only <script> bodies here are
# JSON-LD, the structured data that search engines read. Its `sameAs` lists
# carry real external URLs (Wikipedia entity pages, cloud-vendor pages) that
# exist nowhere else in the document, and the analytics endpoint is written
# in an attribute of a <script> tag. If <script> were stripped, every one of
# them would drop out of safety checking without a word. A reader cannot
# click them, but crawlers consume them and they are part of our entity
# graph, so they are still worth checking.
STRIP_NON_PROSE_RE = re.compile(r'(?is)<pre\b.*?</pre>|<code\b.*?</code>|<!--.*?-->')

# URLs that appear ONLY inside those regions. They are sample text rather than
# links a reader can click, so they are not safety-checked - but the count is
# printed on every run rather than dropped quietly. A check that bounds its own
# coverage without saying so reads as "covered everything" when it did not.
SKIPPED_IN_CODE = set()


# Schemes a link on the site may use. Every link is a web page or a mail
# address. Any other scheme (javascript:, data:, an Office or mobile app
# scheme, file:, tel:) hands the click to something other than a web page, and
# no page needs one. Some pages are written by automation from outside text
# (news cards from feeds, calendar cards from a calendar), so this is checked
# on every page, not only on hand-written ones.
ALLOWED_HREF_SCHEMES = {"http", "https", "mailto"}

# The one link allowed to use another scheme, matched whole: the "subscribe"
# link to the CSOH calendar, which has to be webcal: for calendar apps to open.
ALLOWED_HREFS = {
    "webcal://calendar.google.com/calendar/ical/"
    "14386e48ea9f9cd57a6d2edf3689ef25d9c2cd0bdf4edeeb63bcd501e60dcb1e%40group.calendar.google.com/public/basic.ics",
}

COMMENT_RE = re.compile(r"(?s)<!--.*?-->")
# href on any element (a, area, link, base, and SVG's xlink:href), quoted or not.
HREF_ATTR_RE = re.compile(
    r"""(?is)<[a-z][^<>]*?\s(?:xlink:)?href\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'<>]+))"""
)
SCHEME_RE = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.\-]*):")


def disallowed_hrefs(content):
    """(href as written, scheme) for each link whose scheme a page may not use.

    The value is read the way a browser reads it: character references are
    decoded, tabs and line breaks inside it are dropped, and leading control
    characters and spaces are ignored, so `jav&#x61;script:` and
    ` java<TAB>script:` are both javascript:. Relative links, fragments and
    scheme-relative links have no scheme and pass. Commented-out markup is
    not a link and is skipped.
    """
    found = []
    for m in HREF_ATTR_RE.finditer(COMMENT_RE.sub(" ", content)):
        raw = next(g for g in m.groups() if g is not None)
        value = re.sub(r"[\t\n\r]", "", html_lib.unescape(raw)).lstrip("".join(map(chr, range(0x21))))
        scheme = SCHEME_RE.match(value)
        if not scheme:
            continue
        name = scheme.group(1).lower()
        if name in ALLOWED_HREF_SCHEMES or value.strip() in ALLOWED_HREFS:
            continue
        found.append((raw, name))
    return found


def scheme_result(scheme):
    """A result in the shape URLSafetyChecker returns, for a disallowed scheme."""
    return {
        'safe': False,
        'warnings': [],
        'errors': [f"link scheme '{scheme}:' is not allowed "
                   f"(only {', '.join(sorted(ALLOWED_HREF_SCHEMES))})"],
        'suspicious': False,
        'redirected': False,
        'resolved_url': None,
    }


def self_test():
    """Planted links both ways: every disallowed scheme is reported, every ordinary link passes."""
    failed = 0

    def check(ok, what):
        nonlocal failed
        failed += not ok
        print(f"  {'ok  ' if ok else 'FAIL'} {what}")

    must_report = [
        ('<a href="javascript:alert(document.domain)">x</a>', "javascript"),
        ("<a class=\"card-link\" href='JaVaScRiPt:alert(1)'>x</a>", "javascript"),
        ('<a href="jav&#x61;script:alert(1)">x</a>', "javascript"),
        ('<a href=" java&#9;script:alert(1)">x</a>', "javascript"),
        ('<a href="&#106;avascript:alert(1)">x</a>', "javascript"),
        ('<a href="vbscript:msgbox(1)">x</a>', "vbscript"),
        ('<a href="data:text/html,hello">x</a>', "data"),
        ('<a href="ms-word:ofe|u|https://example.invalid/report.docm">x</a>', "ms-word"),
        ("<a href=intent://example.invalid/#Intent;scheme=https;end>x</a>", "intent"),
        ('<a href="file:///etc/passwd">x</a>', "file"),
        ('<a href="ftp://example.invalid/x">x</a>', "ftp"),
        ('<a href="tel:+15555550100">x</a>', "tel"),
        ('<a href="sms:+15555550100">x</a>', "sms"),
        ('<a href="webcal://example.invalid/other.ics">x</a>', "webcal"),
        ('<area shape="rect" href="javascript:alert(1)">', "javascript"),
        ('<svg><a xlink:href="javascript:alert(1)"><text>x</text></a></svg>', "javascript"),
    ]
    for markup, scheme in must_report:
        got = [s for _raw, s in disallowed_hrefs(markup)]
        check(got == [scheme], f"{scheme}: reported in {markup[:60]}")

    must_pass = [
        '<a href="https://example.com/page?a=1&amp;b=2#frag">x</a>',
        '<a href="http://flaws.cloud/">x</a>',
        '<a href="mailto:admin@csoh.org">x</a>',
        '<a href="MAILTO:admin@csoh.org?subject=Hi">x</a>',
        '<a href="resources.html">x</a>',
        '<a href="../meetings.html#meeting-2026-01-02">x</a>',
        '<a href="/search.html?q=a:b">x</a>',
        '<a href="#top">x</a>',
        '<a href="?page=2">x</a>',
        '<a href="//example.com/x">x</a>',
        '<a href="meetings/2026-01-02.html">x</a>',
        '<link rel="canonical" href="https://csoh.org/news.html">',
        f'<a href="{next(iter(ALLOWED_HREFS))}">Subscribe</a>',
        '<!-- <a href="javascript:alert(1)">commented out</a> -->',
        '<pre><code>&lt;a href="javascript:alert(1)"&gt;sample text&lt;/a&gt;</code></pre>',
        '<p>Type javascript:alert(1) into the address bar</p>',
    ]
    for markup in must_pass:
        check(disallowed_hrefs(markup) == [], f"control: passes {markup[:60]}")

    print("self-test:", "FAILED" if failed else "all cases handled")
    return 1 if failed else 0


def extract_urls_from_html(file_path, content=None):
    """Extract all URLs from an HTML file.

    Pass `content` to scan text that is not the file on disk (an earlier
    revision of it). Such a scan leaves SKIPPED_IN_CODE alone, since that
    count describes the pages being checked.
    """
    # XML namespace URIs are identifiers, not fetchable URLs - never normalize.
    # The SVG/XLink/XHTML/XML/MathML namespaces are spec-defined as the http://
    # form and rejected by HTML5 validators if rewritten to https://.
    XML_NAMESPACE_URIS = {
        'http://www.w3.org/2000/svg',
        'http://www.w3.org/1999/xlink',
        'http://www.w3.org/1999/xhtml',
        'http://www.w3.org/XML/1998/namespace',
        'http://www.w3.org/1998/Math/MathML',
        'http://www.w3.org/2001/xml-events',
    }

    urls = []
    note_skipped = content is None
    try:
        if content is None:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

        # Find all href attributes
        href_pattern = r'<a[^>]+href=["\'](https?://[^"\']+)["\']'
        urls.extend(re.findall(href_pattern, content))

        # Find all src attributes (images, scripts, iframes, etc.)
        src_pattern = r'<(?:img|script|iframe|source|video|audio)[^>]+src=["\'](https?://[^"\']+)["\']'
        urls.extend(re.findall(src_pattern, content))

        # Find any other http/https URLs that might be in content.
        #
        # This sweep exists to catch URLs sitting in prose rather than
        # in an attribute. It must NOT look inside <pre>, <code>, or HTML
        # comments: those hold sample text, not links the site offers a
        # reader.
        #
        # howto/regex-for-security.html teaches URL-matching patterns, so
        # it contains strings like `https://[a-z]+\.example\.com$`. That
        # matches the pattern below, and urlparse then reads the `[` as
        # the start of an IPv6 literal and raises. The gate fails closed on
        # a URL it cannot parse, which is the right call for a real URL, so
        # an unparseable *example* would fail the pull request check and
        # stop the housekeeping run (site-update-deploy.yml) on main.
        #
        # href/src extraction above deliberately still runs over the whole
        # document, so a real link inside a <pre> is checked either way and
        # no actual link loses coverage here.
        url_pattern = r'https?://[^\s<>"\']+[^\s<>"\'.,;:!?)]'
        prose = STRIP_NON_PROSE_RE.sub(' ', content)
        prose_urls = re.findall(url_pattern, prose)
        urls.extend(prose_urls)
        if note_skipped:
            SKIPPED_IN_CODE.update(
                set(re.findall(url_pattern, content)) - set(prose_urls) - set(urls))

    except Exception as e:
        print(f"  Warning: Error reading {file_path}: {e}")

    # Remove duplicates while preserving order, and drop XML namespace URIs
    # (which are identifiers, not fetchable links) so the URL normalizer
    # never tries to "upgrade" them to https://.
    seen = set()
    unique_urls = []
    for url in urls:
        if url in XML_NAMESPACE_URIS:
            continue
        if url not in seen:
            seen.add(url)
            unique_urls.append(url)

    return unique_urls


def urls_added_since(rev, workspace_root, file_urls):
    """URLs on the site now that were nowhere on it at git revision `rev`.

    Only files that changed since `rev` can hold a URL the site did not
    already have, so earlier revisions are read for those files alone.
    Returns None if git cannot answer, so the caller resolves everything.
    """
    def git(*args):
        return subprocess.run(['git', '-C', str(workspace_root), *args],
                              capture_output=True, text=True)

    # Compare the merge base with the working tree, not with HEAD, and add
    # untracked files: the URLs being checked are read from disk, so an
    # uncommitted page must count as changed.
    base = git('merge-base', rev, 'HEAD')
    if base.returncode == 0:
        rev = base.stdout.strip()
        diff = git('diff', '--name-only', rev)
        untracked = git('ls-files', '--others', '--exclude-standard')
    if base.returncode or diff.returncode or untracked.returncode:
        failed = base if base.returncode else diff if diff.returncode else untracked
        print(f"::warning::cannot diff against {rev} ({failed.stderr.strip()}); "
              "resolving every URL instead")
        return None
    changed = set(diff.stdout.splitlines()) | set(untracked.stdout.splitlines())

    before = set()
    unchanged_now = set()
    for path, urls in file_urls.items():
        rel = path.relative_to(workspace_root).as_posix()
        if rel not in changed:
            unchanged_now.update(urls)
            continue
        old = git('show', f'{rev}:{rel}')
        if old.returncode == 0:      # absent at rev means the file is new
            before.update(extract_urls_from_html(path, content=old.stdout))

    changed_now = {u for p, urls in file_urls.items()
                   if p.relative_to(workspace_root).as_posix() in changed
                   for u in urls}
    return changed_now - before - unchanged_now


USAGE = """Usage:
  python3 tools/check_all_site_urls.py                              every URL, following redirects (minutes)
  python3 tools/check_all_site_urls.py --no-resolve                 every URL as written (seconds)
  python3 tools/check_all_site_urls.py --resolve-added-since REV    follow redirects only for URLs added since REV
  python3 tools/check_all_site_urls.py --self-test                  planted link schemes, no network"""


def main():
    args = sys.argv[1:]
    if '-h' in args or '--help' in args:
        print(USAGE)
        return 0
    # A mistyped flag must not fall through to the full scan, which takes
    # minutes and makes a request per external URL.
    known = {'--self-test', '--no-resolve', '--resolve-added-since'}
    for i, arg in enumerate(args):
        if arg in known or (i and args[i - 1] == '--resolve-added-since'):
            continue
        print(f"Unknown argument: {arg}", file=sys.stderr)
        print(USAGE, file=sys.stderr)
        return 2
    if args and args[-1] == '--resolve-added-since':
        print("--resolve-added-since needs a revision", file=sys.stderr)
        return 2
    if '--self-test' in sys.argv:
        return self_test()
    no_resolve = '--no-resolve' in sys.argv
    # --resolve-added-since REV: follow redirects only for URLs added since
    # REV. A pull request can only introduce the URLs it adds; the rest were
    # resolved when they arrived, and the weekly run and the push-to-main
    # gate re-resolve all of them. Every URL still gets the static checks.
    added_since = None
    if '--resolve-added-since' in sys.argv:
        added_since = sys.argv[sys.argv.index('--resolve-added-since') + 1]

    # Every page of the site, from the shared list: a list of directories
    # kept here would leave a new directory's links unchecked.
    workspace_root = REPO
    html_files = site_pages()

    print("=" * 80)
    print("COMPREHENSIVE SITE-WIDE URL SAFETY CHECK")
    print("=" * 80)
    print()

    checker = URLSafetyChecker()

    # --- Phase 1: Extract all URLs from all files ---
    file_urls = {}  # {path: [urls]}
    all_unique_urls = []
    seen = set()

    for html_file in html_files:
        urls = extract_urls_from_html(html_file)
        file_urls[html_file] = urls
        for url in urls:
            if url not in seen:
                seen.add(url)
                all_unique_urls.append(url)

    total_urls = sum(len(u) for u in file_urls.values())
    print(f"Found {total_urls} URLs ({len(all_unique_urls)} unique) across {len(html_files)} files")
    if SKIPPED_IN_CODE:
        print(f"Not swept: {len(SKIPPED_IN_CODE)} URL-shaped strings found only "
              "inside <pre>/<code>/comments (sample text, not clickable links)")
    print()

    # --- Phase 2: Resolve unique URLs concurrently ---
    resolution_map = {}
    if not no_resolve:
        to_resolve = all_unique_urls
        added = urls_added_since(added_since, workspace_root, file_urls) if added_since else None
        if added is not None:
            to_resolve = [u for u in all_unique_urls if u in added]
            print(f"Resolving the {len(to_resolve)} URL(s) added since {added_since}; "
                  f"the other {len(all_unique_urls) - len(to_resolve)} get the "
                  "static checks only")
        print("Resolving URLs (skipping whitelisted domains)...")
        resolution_map = resolve_urls_concurrent(to_resolve)

        resolved_count = sum(1 for u, (r, _) in resolution_map.items() if r != u)
        error_count = sum(1 for _, (_, e) in resolution_map.items() if e)
        print(f"  Resolved: {resolved_count} URLs redirected to different destinations")
        if error_count:
            print(f"  Errors: {error_count} URLs could not be resolved (checking original)")
        print()
    else:
        print("Skipping URL resolution (--no-resolve)\n")

    # --- Phase 3: Check each file's URLs using resolution data ---
    all_results = {
        'safe': [],
        'suspicious': [],
        'unsafe': []
    }

    file_results = {}

    for html_file in html_files:
        urls = file_urls[html_file]
        print(f"Checking: {html_file.name}")

        # A link that is not http(s) is invisible to the URL extraction above,
        # so it is checked on the page itself, before the "no URLs" shortcut.
        try:
            bad_hrefs = disallowed_hrefs(html_file.read_text(encoding='utf-8'))
        except (OSError, UnicodeDecodeError) as e:
            print(f"  Warning: Error reading {html_file}: {e}")
            bad_hrefs = []

        if not urls and not bad_hrefs:
            print("   No URLs found\n")
            continue

        print(f"   Found {len(urls)} URL(s)")

        file_safe = []
        file_suspicious = []
        file_unsafe = []

        for raw_href, scheme in bad_hrefs:
            result = scheme_result(scheme)
            file_unsafe.append((raw_href, result))
            all_results['unsafe'].append((html_file.name, raw_href, result))

        for url in urls:
            resolved, error = resolution_map.get(url, (url, None))
            result = checker.check_url(url, resolved_url=resolved, resolve_error=error)

            if not result['safe']:
                file_unsafe.append((url, result))
                all_results['unsafe'].append((html_file.name, url, result))
            elif result['suspicious']:
                file_suspicious.append((url, result))
                all_results['suspicious'].append((html_file.name, url, result))
            else:
                file_safe.append((url, result))
                all_results['safe'].append((html_file.name, url, result))

        file_results[html_file.name] = {
            'safe': file_safe,
            'suspicious': file_suspicious,
            'unsafe': file_unsafe,
            'total': len(urls) + len(bad_hrefs)
        }

        print(f"   Safe: {len(file_safe)}")
        if file_suspicious:
            print(f"   Suspicious: {len(file_suspicious)}")
        if file_unsafe:
            print(f"   Unsafe: {len(file_unsafe)}")
        print()

    # Print summary
    print("=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print()

    total_checked = len(all_results['safe']) + len(all_results['suspicious']) + len(all_results['unsafe'])

    print(f"Total HTML files scanned: {len(html_files)}")
    print(f"Total URLs checked: {total_checked}")
    print()
    print(f"  Safe:        {len(all_results['safe'])} ({len(all_results['safe'])/total_checked*100:.1f}%)")
    print(f"  Suspicious:  {len(all_results['suspicious'])} ({len(all_results['suspicious'])/total_checked*100:.1f}%)")
    print(f"  Unsafe:      {len(all_results['unsafe'])} ({len(all_results['unsafe'])/total_checked*100:.1f}%)")
    print()

    # Detailed results by file
    if any(file_results[f]['suspicious'] or file_results[f]['unsafe'] for f in file_results):
        print("=" * 80)
        print("DETAILED RESULTS BY FILE")
        print("=" * 80)
        print()

        for filename in sorted(file_results.keys()):
            results = file_results[filename]

            if results['suspicious'] or results['unsafe']:
                print(f"  {filename}")
                print(f"   Total URLs: {results['total']}")
                print()

                if results['unsafe']:
                    print("   UNSAFE URLs:")
                    for url, result in results['unsafe']:
                        print(f"      {url}")
                        if result.get('redirected') and result.get('resolved_url'):
                            print(f"        -> Resolved to: {result['resolved_url']}")
                        for reason in result['errors']:
                            print(f"        - {reason}")
                    print()

                if results['suspicious']:
                    print("   SUSPICIOUS URLs:")
                    for url, result in results['suspicious']:
                        print(f"      {url}")
                        if result.get('redirected') and result.get('resolved_url'):
                            print(f"        -> Resolved to: {result['resolved_url']}")
                        for reason in result['warnings']:
                            print(f"        - {reason}")
                    print()

    # Print all suspicious URLs summary
    if all_results['suspicious']:
        print("=" * 80)
        print(f"SUSPICIOUS URLS ({len(all_results['suspicious'])})")
        print("=" * 80)
        print()
        for filename, url, result in all_results['suspicious']:
            print(f"  {filename}")
            print(f"   {url}")
            if result.get('redirected') and result.get('resolved_url'):
                print(f"   -> Resolved to: {result['resolved_url']}")
            for reason in result['warnings']:
                print(f"   - {reason}")
            print()

    # Print all unsafe URLs summary
    if all_results['unsafe']:
        print("=" * 80)
        print(f"UNSAFE URLS ({len(all_results['unsafe'])})")
        print("=" * 80)
        print()
        for filename, url, result in all_results['unsafe']:
            print(f"  {filename}")
            print(f"   {url}")
            if result.get('redirected') and result.get('resolved_url'):
                print(f"   -> Resolved to: {result['resolved_url']}")
            for reason in result['errors']:
                print(f"   - {reason}")
            print()

    print("=" * 80)

    # Exit with error code if unsafe URLs found
    if all_results['unsafe']:
        print("\n❌ FAILED: Unsafe URLs detected")
        return 1

    print("\n✅ PASSED: No unsafe URLs detected")
    return 0

if __name__ == '__main__':
    exit(main())
