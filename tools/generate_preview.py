#!/usr/bin/env python3
"""
Preview Image Generator for CSOH Resources

Automatically captures and optimizes screenshots of resource URLs
to use as preview images.

A preview is the small picture a resource card shows: a JPEG scaled to fit
inside 400x300 pixels, saved in img/previews/, one per card URL.
preview-mapping.json at the repo root records which image belongs to which
URL.

Who runs it: .github/workflows/site-update-deploy.yml, the "housekeeping"
workflow that refreshes generated files after a push to main. A job that
holds no secret runs --check, then --self-test and --batch-auto if a card has
no preview. The job that can push then runs --take on what the first one
captured, and --fix-html, and commits the images, the mapping and any
rewritten card pages to main. submit_resource.py and submit_ctf.py can also call
generate_preview() on a contributor's machine. The full guide is
tools/GENERATE_PREVIEW_README.md.

Reads: the card pages that card_pages() lists, and preview-mapping.json.
Writes: images in img/previews/, a marker file in img/previews/.placeholders/
for each placeholder, preview-mapping.json, and (--fix-html only) the card
pages.

Features:
- Multiple capture methods, tried in order: (1) the page's own og:image
  social card, (2) a Playwright screenshot, (3) the thum.io screenshot API,
  (4) a generated placeholder.
- Image optimization and resizing (needs Pillow for every path)
- Automatic preview-mapping.json updates
- Fallback to placeholder images

What a capture is allowed to touch
---------------------------------
The URL comes from a resource card, and a card can be added by a pull request
or by the weekly automated update, so the page behind it is not trusted. In CI
the capture runs in a job that holds no secret and hands its images to the
job that commits them (see take_captures), and it is limited as well:

  - only public http(s) addresses are fetched, by urllib and by the capture
    browser alike. Loopback, private, link-local and reserved addresses, local
    names, and every other scheme (file:, ftp:, data: as a fetch target) are
    refused: for the card URL, for the og:image it names and for every
    redirect hop.
  - a downloaded image is read up to a fixed size and opened only as one of
    the formats in ALLOWED_IMAGE_FORMATS, so bytes that happen to be another
    format Pillow knows are never parsed.
  - the capture browser takes no downloads, runs no service workers, and its
    requests go through the same address check. A redirect inside the browser
    is the exception: the browser follows it before the check can see it, so
    a capture during which a redirect led anywhere non-public is thrown away
    instead of saved.

What the address check does not do. It reads how a host is spelled and does
not resolve names, so a public-looking name that answers with a private
address gets through. In the browser it cannot stop a redirect's request from
being sent (only keep the result from being used), and a page's WebSockets do
not pass through request routing at all. The check narrows what a hostile page
can reach; it does not make it safe to run a capture in a job that holds
credentials the page must never touch.

Usage:
    python3 tools/generate_preview.py <url> [output_filename]  # one URL
    python3 tools/generate_preview.py --check   # report missing
    python3 tools/generate_preview.py --batch-auto             # fill all gaps
    python3 tools/generate_preview.py --fix-html               # make card <img> tags follow the mapping
    python3 tools/generate_preview.py --take DIR               # copy in previews another job captured
    python3 tools/generate_preview.py --self-test              # planted cases, no network
    python3 tools/generate_preview.py --self-test-take         # the cases for --take alone, no Pillow
    python3 tools/generate_preview.py --self-test-browser      # the capture browser, loopback only
"""

import sys
import os
import contextlib
import io
import ipaddress
import json
import re
import socket
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urljoin, urlparse
import time

# Configuration
PREVIEW_DIR = Path(__file__).parent.parent / 'img' / 'previews'
PREVIEW_MAPPING = Path(__file__).parent.parent / 'preview-mapping.json'
TARGET_WIDTH = 400
TARGET_HEIGHT = 300
SCREENSHOT_TIMEOUT = 30  # seconds
MIN_PREVIEW_SIZE_KB = 8  # Unused: is_preview_good() goes by a marker file.

# A social card or a screenshot is tens to hundreds of kilobytes. Anything far
# beyond that is not one, and the whole body is held in memory.
MAX_IMAGE_BYTES = 8_000_000
# The only formats a capture can legitimately be. Pillow would otherwise try
# every format it knows on whatever bytes arrive, EPS (which it hands to
# Ghostscript) included.
ALLOWED_IMAGE_FORMATS = ("JPEG", "PNG", "WEBP", "GIF", "AVIF")

# Names that are never a public site: reserved for local or private use, or
# commonly pointed at this machine by a local resolver.
_LOCAL_SUFFIXES = (".localhost", ".local", ".internal", ".test", ".lan",
                   ".home.arpa", ".home", ".corp", ".intranet", ".svc")
# Addresses a cloud VM's own platform answers on, although they sit outside
# the private ranges.
_PLATFORM_ADDRESSES = frozenset({ipaddress.ip_address("168.63.129.16")})
_NAT64 = ipaddress.ip_network("64:ff9b::/96")
# A last label like this makes the whole host a number to a resolver and to a
# browser: "2130706433", "0x7f.1" and "0177.0.0.1" are all 127.0.0.1.
_NUMBER_LABEL = re.compile(r"0x[0-9a-f]*|[0-9]+")
# Characters a browser or urllib drops, rewrites or splits on differently from
# urlparse, so the host judged here might not be the host that is contacted.
_AMBIGUOUS_URL_CHARS = re.compile(r"[\x00-\x20\x7f\\]")


def _is_public_address(addr) -> bool:
    """True for an address on the public internet.

    An IPv6 address that carries an IPv4 one (mapped, 6to4, NAT64) is judged
    by the address inside it.
    """
    if addr.version == 6:
        inner = addr.ipv4_mapped or addr.sixtofour
        if inner is None and addr in _NAT64:
            inner = ipaddress.ip_address(int(addr) & 0xFFFFFFFF)
        if inner is not None:
            return _is_public_address(inner)
    return (addr.is_global and addr not in _PLATFORM_ADDRESSES
            and not (addr.is_multicast or addr.is_reserved or addr.is_loopback
                     or addr.is_link_local or addr.is_unspecified))


def is_public_web_url(url) -> bool:
    """True for an http(s) URL whose host is not this machine or a private network.

    The host is read the way the fetchers read it: percent-escapes, userinfo
    and backslashes are refused outright because urllib and browsers disagree
    with urlparse about them, a non-ASCII host is folded to its ASCII form
    first, and a numeric host is tested in every spelling a resolver accepts.
    A name is refused when it is a local one by spelling (one label, or a
    reserved private-use suffix). Names are not resolved.
    """
    if not isinstance(url, str) or _AMBIGUOUS_URL_CHARS.search(url):
        return False
    try:
        parts = urlparse(url)
        host = (parts.hostname or "").lower().rstrip(".")
    except ValueError:
        return False
    if parts.scheme not in ("http", "https") or not host or "@" in parts.netloc or "%" in host:
        return False
    if not host.isascii():
        try:
            host = host.encode("idna").decode("ascii")
        except UnicodeError:
            return False
    try:
        addr = ipaddress.ip_address(host)
    except ValueError:
        if not _NUMBER_LABEL.fullmatch(host.rsplit(".", 1)[-1]):
            return "." in host and not host.endswith(_LOCAL_SUFFIXES)
        try:
            addr = ipaddress.ip_address(socket.inet_aton(host))
        except (OSError, UnicodeError):
            return False
    return _is_public_address(addr)


class _PublicOnlyRedirects(urllib.request.HTTPRedirectHandler):
    """Follows a redirect only to another public web address."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not is_public_web_url(newurl):
            fp.close()
            raise urllib.error.URLError("redirect to an address that is not a public web address")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open(request, timeout):
    """urlopen for untrusted URLs: public web addresses only, at every hop."""
    if not is_public_web_url(request.full_url):
        raise urllib.error.URLError("not a public web address")
    return urllib.request.build_opener(_PublicOnlyRedirects()).open(request, timeout=timeout)


def _read_capped(response, limit=MAX_IMAGE_BYTES):
    """The response body, or None when it is longer than `limit` bytes."""
    data = response.read(limit + 1)
    return None if len(data) > limit else data


def request_allowed(url) -> bool:
    """Whether the capture browser may make this request.

    data:, blob: and about: never leave the page. Everything else has to be a
    public web address, so a page cannot make the browser read local files or
    reach services on the runner or its network.
    """
    if url.split(":", 1)[0].lower() in ("data", "blob", "about"):
        return True
    return is_public_web_url(url)


def _guard_route(route):
    if request_allowed(route.request.url):
        route.continue_()
    else:
        route.abort()


def _strayed_by_redirect(request) -> bool:
    """True when a redirect has taken the browser to an address that is not public.

    Playwright does not hand redirect hops to route handlers, so _guard_route
    never sees these. A request the page makes directly is not counted: the
    route guard aborts those before they leave.
    """
    return request.redirected_from is not None and not request_allowed(request.url)


def new_capture_context(browser):
    """(context, strayed) for loading a page nobody here vouches for.

    No downloads, no service workers (they would make requests the route
    guard never sees), and every request held to public web addresses by
    request_allowed(). `strayed` is a list that gains the address each time a
    redirect leads somewhere non-public; by then the request has been sent, so
    the caller's part is to discard whatever the page went on to show.

    The guard runs on Playwright's event loop, which only turns while the
    caller is inside a Playwright call. Wait with page.wait_for_timeout(),
    never time.sleep(): during a sleep every request the page makes is held
    unanswered.
    """
    context = browser.new_context(
        viewport={'width': 1280, 'height': 720},
        user_agent=_BROWSER_UA,
        accept_downloads=False,
        service_workers="block",
    )
    context.route("**/*", _guard_route)
    strayed = []

    def note(request):
        if _strayed_by_redirect(request):
            strayed.append(request.url)

    context.on("request", note)
    return context, strayed


def is_private_invite(url: str) -> bool:
    """True for members-only join links (Signal group, Telegram +token, ...).

    Screenshotting one of these renders its "Join Group" landing page and
    publishes the invite twice over: in the card href and in an image named
    after the URL. The patterns live in check_private_invites.py so the CI
    gate and this pipeline can never disagree about what counts as private;
    if that import ever breaks, fail closed rather than start screenshotting
    invite links again.
    """
    try:
        from check_private_invites import PATTERNS
    except ImportError:  # pragma: no cover - defensive
        return url.startswith(('https://signal.group/', 'https://signal.me/'))
    return any(pattern.search(url) for _kind, pattern, _why in PATTERNS)


# URLs that consistently fail to produce useful previews: bot detection,
# JS-heavy SPAs that render blank, login walls, etc. --check and --batch-auto
# both skip these, so the housekeeping workflow does not try them again on
# every run.
PREVIEW_IGNORE_URLS = {
    'https://www.sentinelone.com/labs/',
    'https://www.ibm.com/reports/threat-intelligence',
    'https://www.sophos.com/en-us/content/state-of-ransomware',
    'https://blog.lastpass.com/posts/2023/03/security-incident-update-recommended-actions',
    'https://otx.alienvault.com/',
    'https://www.cyber.gov.au/alerts-and-advisories',
    # Conferences pages with bot detection / JS-rendered hero / login walls
    # that defeat headless screenshots - keep their existing placeholder JPGs.
    'https://www.rsaconference.com/',
    'https://cloud.withgoogle.com/next',
    'https://www.blackhat.com/upcoming.html',
    # Substack / blog / podcast sites that block headless screenshots
    # or render blank without full JS execution.
    'https://www.resilientcyber.io/',
    'https://orca.security/resources/blog/',
    'https://www.philvenables.com/',
    'https://www.cloudsecuritypodcast.tv/',
    # Resource cards whose capture was a bot wall or consent dialog
    # ("Access Denied", "Verification Required", a cookie modal).
    'https://www.bls.gov/ooh/computer-and-information-technology/information-security-analysts.htm',
    'https://www.monster.com/',
    'https://www.iso.org/standard/77304.html',
}


def _placeholder_marker_path(preview_path, repo_root=None):
    """Return the Path of the sidecar marker that flags a preview as a placeholder."""
    full_path = (repo_root or Path(__file__).parent.parent) / preview_path
    return full_path.parent / '.placeholders' / (full_path.name + '.placeholder')


def is_preview_good(preview_path, repo_root=None):
    """Return True if the preview file exists and is not a generated placeholder.

    File size is not a usable signal: real Playwright screenshots of sparse
    pages (grep.app, offline pages, etc.) can legitimately be 1-4 KB. So
    placeholders are distinguished by a sidecar marker written at generation
    time - any file without a marker is trusted.
    """
    full_path = (repo_root or Path(__file__).parent.parent) / preview_path
    if not full_path.exists():
        return False
    if _placeholder_marker_path(preview_path, repo_root).exists():
        return False
    return True

def generate_filename_from_url(url):
    """Generate a safe filename from URL."""
    parsed = urlparse(url)
    domain = parsed.netloc.replace('www.', '')
    path = parsed.path.strip('/').replace('/', '-')

    if path:
        filename = f"{domain}-{path}"
    else:
        filename = domain

    # Clean up filename
    filename = filename.lower()
    filename = ''.join(c if c.isalnum() or c in ['-', '_'] else '-' for c in filename)
    filename = filename[:100]  # Limit length

    return f"{filename}.jpg"

# Minimum byte size for an og:image to count as a real preview. Anything
# smaller is almost always a 1x1 tracking pixel, a tiny favicon, or a SVG
# icon - none of which look good at our 400x300 card size.
MIN_OG_IMAGE_BYTES = 4_000


def _is_svg(data, content_type):
    """Return True if an og:image response is SVG rather than a raster image.

    Pillow can't open SVG, so accepting one writes vector markup to a .jpg
    path: optimize_image() then fails, the raw bytes stay, and the card
    renders broken (served as image/jpeg, decoded as XML). The size guard
    above doesn't catch it, since an SVG logo can be well over the minimum.
    Sniff the bytes as well as the Content-Type, since some CDNs serve SVG as
    application/octet-stream.
    """
    if 'svg' in content_type:
        return True
    head = data[:512].lstrip()
    return head.startswith(b'<?xml') or head.startswith(b'<svg')


# A modern desktop UA. Some sites (e.g. *.microsoft.com) return a stripped
# response or block entirely when they see urllib's default UA.
_BROWSER_UA = (
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
    'AppleWebKit/537.36 (KHTML, like Gecko) '
    'Chrome/123.0.0.0 Safari/537.36'
)


_OG_IMAGE_PATTERNS = [
    r'<meta[^>]+property=["\']og:image(?::secure_url)?["\'][^>]+content=["\']([^"\']+)["\']',
    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image(?::secure_url)?["\']',
    r'<meta[^>]+name=["\']twitter:image(?::src)?["\'][^>]+content=["\']([^"\']+)["\']',
    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']twitter:image(?::src)?["\']',
]


def og_image_candidates(html, final_url):
    """(image URLs worth fetching, URLs refused) from a page's social-card tags.

    og:image first (Open Graph), then twitter:image as backup, tolerating
    either attribute order and either quote style, first match per tag.
    Relative values (//cdn.example.com/foo.png, /foo.png) are resolved against
    the page's final URL. The page chooses these values, so one that is not a
    public web address (file:, a private or loopback host) is refused here
    rather than opened.
    """
    wanted, refused = [], []
    for pat in _OG_IMAGE_PATTERNS:
        m = re.search(pat, html, re.IGNORECASE)
        if not m:
            continue
        abs_url = urljoin(final_url, m.group(1).strip())
        (wanted if is_public_web_url(abs_url) else refused).append(abs_url)
    return wanted, refused


def capture_from_og_image(url, output_path):
    """Try to use the page's own <meta property="og:image"> as the preview.

    This is the highest-ROI capture method for cloud-security resources:
    most vendor docs, GitHub repos, and marketing pages set a curated OG
    image specifically for social sharing. Fetching that image is
    - faster than a headless browser screenshot,
    - higher quality than a viewport-cropped page render,
    - immune to cookie banners and Cloudflare bot challenges (we never
      render the page, we just parse the HTML head).
    Returns (True, message) on success - output_path will hold the raw
    bytes of the OG image, ready for optimize_image() to resize/recompress.
    """
    try:
        if not is_public_web_url(url):
            return False, "og:image skipped: not a public web address"

        print(f"  🔗 Trying og:image for {url}")

        # Fetch the page HTML. We don't need the full page - head/meta tags
        # are at the top, so a partial read of the first 256 KB is plenty
        # and avoids waiting on slow asset loads.
        req = urllib.request.Request(url, headers={
            'User-Agent': _BROWSER_UA,
            'Accept': 'text/html,application/xhtml+xml',
            'Accept-Language': 'en-US,en;q=0.9',
        })
        try:
            with _open(req, timeout=15) as resp:
                final_url = resp.geturl()
                html = resp.read(256 * 1024).decode('utf-8', errors='replace')
        except urllib.error.HTTPError as e:
            return False, f"og:image fetch HTTP {e.code}"
        except Exception as e:
            return False, f"og:image fetch error: {e}"

        candidates, refused = og_image_candidates(html, final_url)
        for bad in refused:
            print(f"    ↳ candidate {bad} refused: not a public web address")

        if not candidates:
            if refused:
                return False, "og:image candidates were not public web addresses"
            return False, "no og:image / twitter:image meta tag"

        # Try each candidate in order - the first one that downloads as a
        # real, non-trivial image wins.
        for abs_url in candidates:
            try:
                img_req = urllib.request.Request(abs_url, headers={
                    'User-Agent': _BROWSER_UA,
                    'Accept': 'image/avif,image/webp,image/png,image/jpeg,image/*;q=0.8',
                    'Referer': final_url,
                })
                with _open(img_req, timeout=15) as img_resp:
                    ctype = (img_resp.headers.get('Content-Type') or '').lower()
                    data = _read_capped(img_resp)
            except Exception as e:
                print(f"    ↳ candidate {abs_url} failed: {e}")
                continue

            if data is None:
                print(f"    ↳ candidate {abs_url} is larger than {MAX_IMAGE_BYTES} bytes")
                continue

            if 'image/' not in ctype:
                print(f"    ↳ candidate {abs_url} returned {ctype or 'unknown type'}")
                continue
            if len(data) < MIN_OG_IMAGE_BYTES:
                print(f"    ↳ candidate {abs_url} too small ({len(data)} bytes)")
                continue
            if _is_svg(data, ctype):
                print(f"    ↳ candidate {abs_url} is SVG - Pillow can't rasterize it")
                continue

            # Pillow handles the format conversion - we write raw bytes
            # here and let optimize_image() convert to JPEG + resize.
            with open(output_path, 'wb') as f:
                f.write(data)
            return True, f"og:image captured from {abs_url} ({len(data) // 1024}KB)"

        return False, "all og:image candidates were too small / wrong type"

    except Exception as e:
        return False, f"og:image error: {e}"


# CSS that hides the cookie / consent banners that block the top half of
# most vendor pages. We inject this before screenshot so the actual page
# content shows through. Covers OneTrust, Cookiebot, Drupal cookie-notice,
# Hubspot, and a catch-all for anything with "cookie"/"consent" in its id
# or class. The `display: none !important` wins over the banner's own
# fixed-position styling.
_COOKIE_BANNER_HIDE_CSS = """
#onetrust-banner-sdk, #onetrust-consent-sdk, #onetrust-pc-sdk,
#CybotCookiebotDialog, #CybotCookiebotDialogBodyUnderlay,
#cookie-notice, #cookie-banner, #cookie-law-info-bar,
.cookie-banner, .cookie-notice, .cookie-consent, .cc-banner,
.cc-window, .cookies-eu-banner, .gdpr-banner,
[id*="cookie-banner" i], [id*="cookie-notice" i],
[id*="cookie-consent" i], [id*="consent-banner" i],
[class*="cookie-banner" i], [class*="cookie-notice" i],
[class*="cookie-consent" i], [class*="consent-banner" i],
[aria-label*="cookie" i], [aria-label*="consent" i] {
    display: none !important;
    visibility: hidden !important;
}
"""


def capture_with_playwright(url, output_path):
    """Capture screenshot using Playwright (best quality)."""
    if not is_public_web_url(url):
        return False, "Playwright skipped: not a public web address"
    try:
        from playwright.sync_api import sync_playwright

        print(f"  📸 Using Playwright to capture {url}")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context, strayed = new_capture_context(browser)
            page = context.new_page()

            # Set timeout
            page.set_default_timeout(SCREENSHOT_TIMEOUT * 1000)

            # Navigate. `domcontentloaded` returns as soon as the HTML is
            # parsed - way more reliable than `networkidle`, which hangs
            # on pages with WebSockets, analytics beacons, or other
            # long-lived connections. We add an explicit settle delay
            # below so JS still has time to render.
            try:
                page.goto(url, wait_until='domcontentloaded')
            except Exception as e:
                # If even DOMContentLoaded fails (e.g. ERR_TIMED_OUT on a
                # really slow page), continue anyway - we may still have
                # enough of the page to screenshot.
                print(f"    ⚠️  navigation warning: {e}")

            # Let async JS render. Most cookie banners and hero sections
            # finish first paint within ~3s. This has to be Playwright's own
            # wait: see new_capture_context().
            page.wait_for_timeout(3000)

            # Hide cookie / consent banners so they don't cover the
            # screenshot. Best-effort - if injection fails, fall through.
            try:
                page.add_style_tag(content=_COOKIE_BANNER_HIDE_CSS)
            except Exception:
                pass

            # Scroll to top in case any "back to top" rendering shifted
            # the viewport, then take the screenshot.
            try:
                page.evaluate("window.scrollTo(0, 0)")
            except Exception:
                pass

            # Take screenshot
            page.screenshot(path=str(output_path), full_page=False)

            browser.close()

        if strayed:
            # The picture may show whatever answered at that address.
            Path(output_path).unlink(missing_ok=True)
            return False, "Playwright capture discarded: a redirect led to an address that is not a public web address"

        return True, "Screenshot captured with Playwright"

    except ImportError:
        return False, "Playwright not installed (pip install playwright)"
    except Exception as e:
        return False, f"Playwright error: {str(e)}"

def capture_with_screenshot_api(url, output_path):
    """Capture screenshot using the thum.io screenshot API (no key is sent)."""
    try:
        if not is_public_web_url(url):
            return False, "Screenshot API skipped: not a public web address"

        print(f"  🌐 Using Screenshot API for {url}")

        # thum.io endpoint. The path asks for a capture 800 pixels wide,
        # cropped to 600 high.
        api_url = f"https://image.thum.io/get/width/800/crop/600/{url}"

        # Download screenshot
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        }

        request = urllib.request.Request(api_url, headers=headers)

        with _open(request, timeout=SCREENSHOT_TIMEOUT) as response:
            content_type = (response.headers.get('Content-Type') or '').lower()
            data = _read_capped(response)
        if data is None:
            return False, f"API returned more than {MAX_IMAGE_BYTES} bytes"

        # thum.io returns a GIF loading spinner when it can't capture the page.
        # Reject anything that isn't a JPEG so we fall through to the placeholder.
        if 'jpeg' not in content_type and not data.startswith(b'\xff\xd8\xff'):
            return False, f"API returned non-JPEG content ({content_type or 'unknown'}) - likely a placeholder"

        with open(output_path, 'wb') as f:
            f.write(data)

        return True, "Screenshot captured with API"

    except Exception as e:
        return False, f"API error: {str(e)}"

def capture_with_screencapture(url, output_path):
    """Placeholder for a macOS screencapture method: it captures nothing.

    It always reports failure, and generate_preview() leaves it out of its
    list of capture methods.
    """
    try:
        print(f"  🖥️  Using macOS Safari to capture {url}")

        # Open URL in Safari and take screenshot (requires macOS)
        # This is a fallback and requires manual interaction
        # Not recommended for automation

        return False, "macOS screencapture requires manual interaction"

    except Exception as e:
        return False, f"screencapture error: {str(e)}"

def create_placeholder_image(output_path, message="Preview Not Available"):
    """Create a simple placeholder image."""
    try:
        from PIL import Image, ImageDraw, ImageFont

        # Create blank image
        img = Image.new('RGB', (TARGET_WIDTH, TARGET_HEIGHT), color='#2c3e50')
        draw = ImageDraw.Draw(img)

        # Add text
        try:
            # Try to use a nice font
            font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 24)
        except (OSError, IOError):
            font = ImageFont.load_default()

        # Center text
        text = message
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

        position = ((TARGET_WIDTH - text_width) // 2, (TARGET_HEIGHT - text_height) // 2)
        draw.text(position, text, fill='#ecf0f1', font=font)

        # Save
        img.save(output_path, 'JPEG', quality=85, optimize=True)

        # Write a sidecar marker so is_preview_good() knows this is a placeholder
        # (and the next run should retry capture) regardless of file size.
        out_path = Path(output_path)
        marker_dir = out_path.parent / '.placeholders'
        marker_dir.mkdir(parents=True, exist_ok=True)
        (marker_dir / (out_path.name + '.placeholder')).touch()

        return True, "Created placeholder image"

    except ImportError:
        return False, "Pillow not installed (pip install Pillow)"
    except Exception as e:
        return False, f"Placeholder error: {str(e)}"

def _pillow_available():
    """Return True if Pillow can be imported.

    Lets callers tell "this capture is garbage" apart from "this machine
    can't process images at all" - optimize_image() reports both as a
    plain False, but they call for opposite responses.
    """
    try:
        import PIL  # noqa: F401
        return True
    except ImportError:
        return False


def _known_formats(names=ALLOWED_IMAGE_FORMATS):
    """The formats in `names` this Pillow build can open.

    Image.open() raises on a name it has no plugin for, so a format that is
    allowed but not built in (AVIF on an older Pillow) is left out.
    """
    from PIL import Image
    Image.init()
    return [name for name in names if name in Image.OPEN]


def optimize_image(image_path):
    """Optimize and resize image to target dimensions.

    Doubles as the decode check for a fresh capture: a file Pillow can't
    open is not a usable preview, whatever the capture method claimed.
    """
    try:
        from PIL import Image

        print("  🔧 Optimizing image...")

        # Open image, as one of the expected formats only.
        img = Image.open(image_path, formats=_known_formats())

        # Convert to RGB if needed
        if img.mode in ('RGBA', 'P'):
            img = img.convert('RGB')

        # Calculate resize dimensions (maintain aspect ratio)
        aspect = img.width / img.height
        if aspect > TARGET_WIDTH / TARGET_HEIGHT:
            # Width is limiting factor
            new_width = TARGET_WIDTH
            new_height = int(TARGET_WIDTH / aspect)
        else:
            # Height is limiting factor
            new_height = TARGET_HEIGHT
            new_width = int(TARGET_HEIGHT * aspect)

        # Resize with high-quality algorithm
        img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

        # Save optimized
        img.save(image_path, 'JPEG', quality=85, optimize=True)

        file_size = os.path.getsize(image_path)
        print(f"  ✅ Optimized to {file_size // 1024}KB ({new_width}x{new_height})")

        return True, f"Optimized to {file_size // 1024}KB"

    except ImportError:
        return False, "Pillow not installed"
    except Exception as e:
        return False, f"Optimization error: {str(e)}"

def update_preview_mapping(url, image_filename, mapping_path=None):
    """Update preview-mapping.json with new entry."""
    # The self-test of --take passes the mapping of a scratch site.
    mapping_path = mapping_path or PREVIEW_MAPPING
    try:
        # Load existing mapping
        if mapping_path.exists():
            with open(mapping_path, 'r', encoding='utf-8') as f:
                mapping = json.load(f)
        else:
            mapping = {}

        # Add new entry
        mapping[url] = f"img/previews/{image_filename}"

        # Sort by URL for consistency
        mapping = dict(sorted(mapping.items()))

        # Save
        with open(mapping_path, 'w', encoding='utf-8') as f:
            json.dump(mapping, f, indent=2, ensure_ascii=False)
            f.write('\n')  # Add trailing newline

        print("  📋 Updated preview-mapping.json")
        return True

    except Exception as e:
        print(f"  ⚠️  Could not update preview-mapping.json: {e}")
        return False

def check_existing_preview(url):
    """Check if a good preview already exists for this URL."""
    if not PREVIEW_MAPPING.exists():
        return None

    try:
        with open(PREVIEW_MAPPING, 'r', encoding='utf-8') as f:
            mapping = json.load(f)

        preview_path = mapping.get(url)
        if preview_path and is_preview_good(preview_path):
            return preview_path

        return None

    except Exception:
        return None

def generate_preview(url, output_filename=None, force=False):
    """
    Generate preview image for a URL.

    Args:
        url: URL to capture
        output_filename: Optional custom filename
        force: Force regeneration even if exists

    Returns:
        (success, image_path, message). success is True whenever the URL
        ends up with an image, and a placeholder counts.
    """
    print(f"\n🖼️  Generating preview for: {url}")

    # Check if preview already exists
    if not force:
        existing = check_existing_preview(url)
        if existing:
            print(f"  ✅ Preview already exists: {existing}")
            return True, existing, "Preview already exists"

    # Generate filename
    if not output_filename:
        output_filename = generate_filename_from_url(url)

    # Ensure it ends with .jpg
    if not output_filename.endswith('.jpg'):
        output_filename += '.jpg'

    # Create output path
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    output_path = PREVIEW_DIR / output_filename

    print(f"  📁 Output: img/previews/{output_filename}")

    # Try capture methods in order of preference. og:image first because
    # for resources that have one it's free, fast, and higher quality than
    # a viewport screenshot. Playwright handles everything else, and thum.io
    # is tried when Playwright is not installed or its capture fails.
    methods = [
        capture_from_og_image,
        capture_with_playwright,
        capture_with_screenshot_api,
        # capture_with_screencapture,  # Skip manual method
    ]

    # Capture into a temp sibling and promote it only once Pillow proves it
    # decodes. Two reasons this isn't written straight to output_path:
    # a method that reports success while writing bytes Pillow can't read
    # (an SVG saved under a .jpg name, for example) would otherwise leave that
    # file on disk as the preview, and a failed regeneration would clobber a
    # good existing preview. The name keeps a .jpg extension because
    # Playwright picks its output format from the path's suffix.
    tmp_path = output_path.with_name(output_path.stem + '.capture-tmp.jpg')
    marker = output_path.parent / '.placeholders' / (output_path.name + '.placeholder')

    success = False
    try:
        for method in methods:
            result, message = method(url, tmp_path)
            if not result:
                print(f"  ⚠️  {message}")
                tmp_path.unlink(missing_ok=True)
                continue
            print(f"  ✅ {message}")

            # Decode check - see optimize_image's docstring. A capture that
            # can't be opened doesn't count as one, so fall through to the
            # next method rather than shipping an unreadable file.
            optimize_result, optimize_msg = optimize_image(tmp_path)
            if optimize_result:
                success = True
                break
            print(f"  ⚠️  {optimize_msg}")
            tmp_path.unlink(missing_ok=True)
            if not _pillow_available():
                # Environment problem, not a bad capture. Every remaining
                # path needs Pillow too, so stop instead of burning a
                # Playwright launch and a thum.io request to fail the same way.
                return False, None, "Pillow not installed - cannot generate previews"
            print("  🗑️  Discarded undecodable capture, trying next method")

        if success:
            tmp_path.replace(output_path)
            # Real capture - clear any stale placeholder marker from a prior run.
            if marker.exists():
                marker.unlink()
        else:
            if output_path.exists() and not marker.exists():
                # Every method failed, but a real preview from an earlier run
                # is already on disk. Keep it: stamping "Preview Not Available"
                # over a working screenshot because of one transient failure
                # is a downgrade, and --batch-auto never reaches here anyway
                # (it only processes URLs with no good preview).
                print("  ↩️  All capture methods failed - keeping existing preview")
            else:
                print("  📝 Creating placeholder image...")
                result, message = create_placeholder_image(output_path)
                if not result:
                    return False, None, "Failed to create preview or placeholder"
                print(f"  ✅ {message}")
                optimize_result, optimize_msg = optimize_image(output_path)
                if not optimize_result:
                    print(f"  ⚠️  {optimize_msg}")
    finally:
        # Never leave a half-written capture behind for generate_webp.py
        # or a later run to trip over.
        tmp_path.unlink(missing_ok=True)

    # Update mapping
    update_preview_mapping(url, output_filename)

    relative_path = f"img/previews/{output_filename}"
    return True, relative_path, "Preview generated successfully"

# One HTML start tag, read past any ">" inside a quoted attribute value.
_DIV_TAG_RE = re.compile(r'<div\b(?:[^>"\']|"[^"]*"|\'[^\']*\')*>')
_QUOTED_VALUE_RE = re.compile(r'"[^"]*"|\'[^\']*\'')
_CLASS_ATTR_RE = re.compile(r'\bclass="([^"]*)"')
_H3_RE = re.compile(r'<h3\b[^>]*>(.*?)</h3>', re.DOTALL | re.IGNORECASE)
_CARD_IMAGE_RE = re.compile(r'<(?:img|picture)\b', re.IGNORECASE)
# The only shape of path --fix-html writes into a page as a new <img src>.
# The value comes from preview-mapping.json and lands inside an attribute.
_PREVIEW_PATH_RE = re.compile(r'img/previews/[A-Za-z0-9][A-Za-z0-9._-]*\.(?:jpe?g|png)', re.IGNORECASE)


def _card_with_preview_tag(card_html, preview_path, repo_root):
    """Return a card-link card with a preview <img> added, or unchanged.

    The <img> goes first inside the card's .resource-card, on its own line,
    in the form the weekly refresh and submit_resource.py write. The card is
    returned as it was when it already holds an image, opts out with
    data-no-preview, has no title to describe the image, or when
    `preview_path` is not a real capture under img/previews/ (a missing file,
    a placeholder, or any other shape of path).
    """
    if _CARD_IMAGE_RE.search(card_html):
        return card_html
    if not _PREVIEW_PATH_RE.fullmatch(preview_path) or not is_preview_good(preview_path, repo_root):
        return card_html
    for tag in _DIV_TAG_RE.finditer(card_html):
        classes = _CLASS_ATTR_RE.search(tag.group(0))
        if classes and 'resource-card' in classes.group(1).split():
            break
    else:
        return card_html
    # The attribute itself, not the same words quoted inside a tooltip.
    if re.search(r'\sdata-no-preview\b', _QUOTED_VALUE_RE.sub('""', tag.group(0))):
        return card_html
    title = _H3_RE.search(card_html)
    name = ' '.join(re.sub(r'<[^>]+>', '', title.group(1)).split()) if title else ''
    if not name:
        return card_html
    alt = name.replace('"', '&quot;')
    img = (f'<img src="{preview_path}" alt="{alt} preview" class="resource-preview" '
           f'loading="lazy" decoding="async">')
    # Indent it like whatever follows the card's opening tag.
    gap = re.match(r'\s*', card_html[tag.end():]).group(0)
    return card_html[:tag.end()] + gap + img + card_html[tag.end():]


def fix_html_image_paths(repo_root=None):
    """Make every card's preview <img> in the catalog pages follow
    preview-mapping.json.

    Why this exists: contributors (including the weekly Update Resources
    workflow's model) add new cards with `<img src="img/previews/foo.jpg">`
    using whatever filename they happen to pick. The screenshot generator
    derives its own filename from the URL via generate_filename_from_url()
    and writes to that path - so the file on disk and the path the HTML
    points to drift, leaving broken image references on the live site.

    Using preview-mapping.json as the source of truth, this function walks
    every resource card in the listed pages and rewrites its <img src>
    to whatever the mapping says. Cards whose URL isn't in the mapping
    yet are skipped (the screenshot step will populate them on a future
    run, which then re-runs this).

    A card-link card written with no <img> gains one once its preview has
    been captured (see _card_with_preview_tag), so a card added by hand
    needs no image tag. The tag is bare; tools/wrap_img_webp.py wraps it
    in <picture>.

    Returns the number of paths rewritten plus the number of <img> tags added.
    """
    import re

    # `repo_root` is the site to work on. The self-test passes a scratch one.
    mapping_path = PREVIEW_MAPPING if repo_root is None else repo_root / PREVIEW_MAPPING.name
    repo_root = repo_root or Path(__file__).parent.parent

    if not mapping_path.exists():
        print("⚠️  preview-mapping.json not found - nothing to rewrite.")
        return 0

    with open(mapping_path, 'r', encoding='utf-8') as f:
        mapping = json.load(f)

    pages = card_pages(repo_root)

    # Match a full resource-card block (anchor through the closing </a>)
    # in either of the two layouts the site uses. The DOTALL flag lets `.`
    # span newlines so the card body matches.
    card_patterns = [
        # Resources / CTFs / threat-research / conferences: card-link wraps
        # the whole card and points to the external URL.
        re.compile(
            r'(<a\b[^>]*?\bhref="(?P<url>[^"]+)"[^>]*class="card-link"[^>]*>'
            r'(?P<body>.*?)'
            r'</a>)',
            re.DOTALL,
        ),
        # Reading-list layout: <a> sits inside an <h3> inside .resource-card.
        # The img is a sibling of the h3 within the same .resource-card.
        re.compile(
            r'(<div\s+class="resource-card"[^>]*>\s*'
            r'<h3>\s*<a\s+href="(?P<url>[^"]+)"[^>]*>[^<]*</a>\s*</h3>'
            r'(?P<body>.*?)'
            r'</div>)',
            re.DOTALL,
        ),
    ]

    img_src_re = re.compile(r'(<img\b[^>]*\bsrc=")([^"]+)(")')
    # The <img> is usually wrapped in <picture> with a WebP <source> (see
    # tools/wrap_img_webp.py). The <source srcset> must track the <img src>:
    # a WebP-capable browser fetches the srcset and does NOT fall back to the
    # <img> if it 404s, so a stale srcset is a *broken* card, not a slow one.
    source_srcset_re = re.compile(r'(<source\b[^>]*\bsrcset=")([^"]+)(")')
    picture_re = re.compile(
        r'<picture\b[^>]*>\s*(?:<source\b[^>]*>\s*)*(?P<img><img\b[^>]*>)\s*</picture>',
        re.DOTALL | re.IGNORECASE,
    )

    def unwrap_picture(html: str) -> str:
        """Reduce <picture><source ...><img ...></picture> to the bare <img>."""
        return picture_re.sub(lambda m: m.group('img'), html)

    total_rewrites = 0
    total_adds = 0
    for page in pages:
        if not page.exists():
            continue
        original = page.read_text(encoding='utf-8')
        rewrites_this_page = 0
        adds_this_page = 0

        def rewrite_card(match, _mapping=mapping, add_tag=False):
            # `match` is the whole card block. We only want to touch the
            # <img src> *inside* this card, not anywhere else on the page.
            nonlocal rewrites_this_page, adds_this_page
            full = match.group(0)
            url = match.group('url')
            correct_path = _mapping.get(url)
            if not correct_path:
                # Not in the mapping yet - leave the card alone.
                return full
            # Some entries in the wild use a leading slash. Normalize to
            # the same form the HTML uses (no leading slash, relative).
            correct_path = correct_path.lstrip('/')

            if add_tag:
                tagged = _card_with_preview_tag(full, correct_path, repo_root)
                if tagged != full:
                    adds_this_page += 1
                    return tagged

            def swap_src(m):
                nonlocal rewrites_this_page
                old = m.group(2)
                # Only rewrite if this is a preview image and the path is
                # actually different - avoids gratuitous edits and skips
                # things like the site logo if it ever appears in a card.
                if 'img/previews/' not in old:
                    return m.group(0)
                if old.lstrip('/') == correct_path:
                    return m.group(0)
                rewrites_this_page += 1
                return f'{m.group(1)}{correct_path}{m.group(3)}'

            webp_path = re.sub(r'\.(jpe?g|png)$', '.webp', correct_path, flags=re.I)
            webp_exists = (
                webp_path != correct_path and (repo_root / webp_path).is_file()
            )

            def swap_srcset(m):
                nonlocal rewrites_this_page
                old = m.group(2)
                if 'img/previews/' not in old:
                    return m.group(0)
                if old.lstrip('/') == webp_path:
                    return m.group(0)
                rewrites_this_page += 1
                return f'{m.group(1)}{webp_path}{m.group(3)}'

            full = img_src_re.sub(swap_src, full)
            if webp_exists:
                full = source_srcset_re.sub(swap_srcset, full)
            else:
                # No WebP for the mapped path, so there's nothing valid for a
                # <source> to point at. Unwrap to a bare <img>; a later
                # generate_webp.py + wrap_img_webp.py run re-wraps it.
                unwrapped = unwrap_picture(full)
                if unwrapped != full:
                    rewrites_this_page += 1
                full = unwrapped
            return full

        updated = original
        for layout, pat in enumerate(card_patterns):
            # Only the card-link layout gains a missing <img>. A card whose
            # title is the link gets its preview from main.js at page load.
            updated = pat.sub(
                lambda m, _add=(layout == 0): rewrite_card(m, add_tag=_add), updated)

        if updated != original:
            page.write_text(updated, encoding='utf-8')
            print(f"  ✏️  {page.name}: rewrote {rewrites_this_page} <img src> path(s), "
                  f"added {adds_this_page} <img> tag(s)")
            total_rewrites += rewrites_this_page
            total_adds += adds_this_page

    if total_rewrites == 0 and total_adds == 0:
        print("✅ Every card's preview image already matches preview-mapping.json")
    else:
        print(f"\n✅ Rewrote {total_rewrites} <img src> path(s) and added {total_adds} <img> tag(s) total")
    return total_rewrites + total_adds


def card_pages(repo_root):
    """Pages whose cards carry preview images.

    The resource cards live in the resources-<category>.html pages;
    resources.html is a generated search hub with no cards of its own.
    They are globbed rather than listed so a new category page is picked
    up without an edit here. A category page missing from this list would
    get <img> tags pointing at previews that were never captured, and
    --check would still report all clear.
    """
    return sorted(repo_root.glob('resources-*.html')) + [
        repo_root / 'ctfs.html',
        repo_root / 'threat-research.html',
        repo_root / 'conferences.html',
        repo_root / 'cloud-security-reading-list.html',
    ]


def extract_urls_from_resources_html():
    """The card URLs on the card pages that have no good preview yet.

    Leaves out the URLs in PREVIEW_IGNORE_URLS and members-only invite links.
    --check prints this list and --batch-auto captures it.
    """
    import re

    repo_root = Path(__file__).parent.parent
    pages = card_pages(repo_root)
    # Match either `<a class="card-link" href="...">` (resources/ctfs/etc.)
    # or `<h3><a href="...">` inside a .resource-card (reading-list pattern).
    patterns = [
        # `[^>]*?` before href: stamp_card_ids.py puts id="card-..." first,
        # so a pattern pinned to `<a href` would match no card at all.
        re.compile(r'<a\b[^>]*?\bhref="([^"]+)"[^>]*class="card-link"'),
        re.compile(r'<div\s+class="resource-card"[^>]*>\s*<h3>\s*<a\s+href="([^"]+)"', re.DOTALL),
    ]

    all_urls = []
    seen = set()
    for page in pages:
        if not page.exists():
            continue
        content = page.read_text(encoding='utf-8')
        for pattern in patterns:
            for url in pattern.findall(content):
                # Skip relative / internal links - we only screenshot external URLs
                if not url.startswith(('http://', 'https://')):
                    continue
                if url not in seen:
                    seen.add(url)
                    all_urls.append(url)

    urls_needing_previews = [
        u for u in all_urls
        if u not in PREVIEW_IGNORE_URLS
        and not is_private_invite(u)
        and not check_existing_preview(u)
    ]
    return urls_needing_previews

# A preview is a JPEG no bigger than 400x300 and its WebP sibling, well under
# this size.
MAX_PREVIEW_BYTES = 1_000_000


def _handed_over(bundle, name, looks_right):
    """The bytes of `name` in the bundle, or None when it is not there.

    Raises ValueError for anything but a plain file of a sane size whose first
    bytes are what the name promises. The file is not decoded: this runs on
    the machine that can push to main, and an image decoder is the kind of
    code a hostile picture is aimed at.
    """
    path = bundle / name
    if not path.is_symlink() and not path.exists():
        return None
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"{name} is not a regular file")
    if path.stat().st_size > MAX_PREVIEW_BYTES:
        raise ValueError(f"{name} is too large to be a preview")
    data = path.read_bytes()
    if not looks_right(data):
        raise ValueError(f"{name} is not the kind of image its name says")
    return data


def take_captures(bundle, urls, repo_root=None):
    """Copy the previews another job captured into the repository.

    That job loaded pages chosen by strangers, so its bundle is judged as if a
    stranger packed it. Every name read here is worked out here: `urls` is the
    list of cards with no preview, read from this checkout, and a capture's
    file name follows from its URL. So the bundle cannot choose where a file
    lands, replace an image no card is waiting for, or say what the mapping
    holds. Everything is checked before anything is written.

    Takes three kinds of file: <name>.jpg, its <name>.webp, and an (ignored)
    <name>.jpg.placeholder whose presence says the image is a placeholder.
    An image already in the repository with no WebP sibling can gain one too.

    Returns how many files in the bundle were not read. Raises ValueError when
    a file it wants is not what it should be.
    """
    repo_root = Path(repo_root) if repo_root else Path(__file__).parent.parent
    bundle = Path(bundle)
    previews = repo_root / 'img' / 'previews'
    if not bundle.is_dir():
        raise ValueError("there is no bundle to take previews from")

    def is_jpeg(data):
        return data.startswith(b'\xff\xd8\xff')

    def is_webp(data):
        return data[:4] == b'RIFF' and data[8:12] == b'WEBP'

    read = set()

    def take(name, looks_right):
        data = _handed_over(bundle, name, looks_right)
        if data is not None:
            read.add(name)
        return data

    captures, mapped = {}, {}
    for url in urls:
        name = generate_filename_from_url(url)
        jpeg = take(name, is_jpeg)
        if jpeg is not None:
            marker = f'{name}.placeholder'
            if (bundle / marker).exists():
                read.add(marker)
            captures[name] = (jpeg, take(f'{Path(name).stem}.webp', is_webp), marker in read)
            mapped[url] = name
        elif is_preview_good(f'img/previews/{name}', repo_root):
            # Every capture failed, but the image it would replace is good.
            mapped[url] = name

    siblings = {}
    for image in sorted(previews.glob('*')):
        sibling = image.with_suffix('.webp')
        if (image.suffix.lower() in ('.jpg', '.jpeg', '.png')
                and image.name not in captures and not sibling.exists()):
            data = take(sibling.name, is_webp)
            if data is not None:
                siblings[sibling] = data

    previews.mkdir(parents=True, exist_ok=True)
    for name, (jpeg, webp, placeholder) in captures.items():
        target = previews / name
        target.write_bytes(jpeg)
        # Without a new WebP an old one would show the previous picture.
        if webp is None:
            target.with_suffix('.webp').unlink(missing_ok=True)
        else:
            target.with_suffix('.webp').write_bytes(webp)
        marker = previews / '.placeholders' / f'{name}.placeholder'
        if placeholder:
            marker.parent.mkdir(exist_ok=True)
            marker.touch()
        else:
            marker.unlink(missing_ok=True)
    for sibling, data in siblings.items():
        sibling.write_bytes(data)
    for url, name in mapped.items():
        update_preview_mapping(url, name, repo_root / PREVIEW_MAPPING.name)

    print(f"Took {len(captures)} preview(s) and {len(siblings)} WebP sibling(s); "
          f"{len(mapped)} card(s) mapped.")
    return sum(1 for p in bundle.rglob('*') if p.is_symlink() or not p.is_dir()) - len(read)


# Self-test inputs. Every URL in _NOT_PUBLIC reaches this machine, a private
# network, a cloud platform service or a local file when a browser or urllib
# is handed it; the spellings are the ones that slip past a plain string test.
_NOT_PUBLIC = [
    "file:///etc/passwd", "ftp://example.com/card.png", "javascript:alert(1)",
    "data:image/png;base64,AAAA", "//example.com/card.png", "", "http://",
    "http://localhost/", "http://localhost:8080/x", "http://LOCALHOST./", "http://app.localhost/",
    "http://printer.local/", "http://build.test/", "http://metadata/",
    "http://kubernetes.default.svc/",
    "http://metadata.google.internal/computeMetadata/v1/",
    "http://127.0.0.1/", "http://127.1/", "http://2130706433/", "http://0x7f000001/",
    "http://0x7f.1/", "http://0177.0.0.1/", "http://0/", "http://0.0.0.0:8000/", "http://127.0.0.1./",
    "http://10.0.0.5/", "http://172.16.3.4/", "http://192.168.1.1/admin",
    "http://169.254.169.254/latest/meta-data/", "http://100.100.100.200/latest/meta-data/",
    "http://168.63.129.16/machine", "http://224.0.0.1/", "http://240.0.0.1/",
    "http://[::1]/", "http://[::ffff:127.0.0.1]/", "http://[::ffff:a9fe:a9fe]/", "http://[fe80::1]/",
    "http://[fd00:ec2::254]/", "http://[2002:7f00:1::]/", "http://[64:ff9b::7f00:1]/", "http://[::1",
    "http://127.0.0.%31/", "http://app.localhos%74/", "http://example.com@127.0.0.1/",
    "http://user@example.com/", "http://127.0.0.1\\@example.com/", "http://exa mple.com/",
    "http://loc\talhost/",
    "http://" + chr(0xFF11) + chr(0xFF12) + chr(0xFF17) + ".0.0.1/",       # fullwidth digits
    "http://127.0.0." + chr(0x2460) + "/",                                 # a circled digit one
    "http://127" + chr(0x3002) + "0" + chr(0x3002) + "0" + chr(0x3002) + "1/",  # ideographic full stops
    "http://local" + chr(0xAD) + "host/",                                  # a soft hyphen
]
# Controls: ordinary public addresses, including ones that resemble a refused shape.
_PUBLIC = [
    "https://example.com/", "http://example.com/a?b=c#d", "HTTPS://Example.COM/", "https://example.com./",
    "https://sub.example.co.uk:8443/x", "https://8.8.8.8/", "https://[2606:4700:4700::1111]/",
    "https://abc.de/", "https://x.ee/", "https://cdc.ca/", "https://f5.com/", "https://1e100.net/",
    "https://0x.org/", "https://docs.example.com/@user/page", "https://example.com/a%20b",
    "https://xn--mnchen-3ya.de/", "https://m" + chr(0xFC) + "nchen.de/",
    "https://my-internal-tools.example.com/", "https://localhost.example.com/", "https://test.example.com/",
    "https://example.com/?next=http://127.0.0.1/", "https://example.com/file:///etc/passwd",
]


class _FakeRoute:
    """Stands in for Playwright's Route: records what the guard did."""

    def __init__(self, url):
        self.request = self
        self.url = url
        self.did = None

    def continue_(self):
        self.did = "continue"

    def abort(self):
        self.did = "abort"


def self_test_take():
    """Planted bundles for --take. Needs neither Pillow nor a browser."""
    failed = 0

    def check(ok, what):
        nonlocal failed
        failed += not ok
        print(f"  {'ok  ' if ok else 'FAIL'} {what}")

    jpeg, webp = b"\xff\xd8\xff\xe0" + b"j" * 40, b"RIFF\x28\x00\x00\x00WEBPVP8 " + b"w" * 20
    url, name = "https://a.example/tool", "a-example-tool"
    before = {"img/previews/old.jpg": jpeg, "img/previews/old.webp": webp, "tools/x.py": b"code",
              "preview-mapping.json": b'{"https://old.example/": "img/previews/old.jpg"}'}

    def run(bundle, urls=(url,), extra=None, link=None):
        """(files that differ from the start, mapping, refused, unread count)"""
        with tempfile.TemporaryDirectory(prefix="generate_preview-") as tmp:
            root, handed = Path(tmp) / "repo", Path(tmp) / "bundle"
            start = {**before, **(extra or {})}
            for base, files in ((root, start), (handed, bundle)):
                base.mkdir()
                for rel, data in files.items():
                    (base / rel).parent.mkdir(parents=True, exist_ok=True)
                    (base / rel).write_bytes(data)
            if link:
                (handed / link).symlink_to(root / "tools" / "x.py")
            refused, unread = False, None
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    unread = take_captures(handed, urls, root)
            except ValueError:
                refused = True
            now = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            changed = {k for k in now.keys() | start.keys() if now.get(k) != start.get(k)}
            return changed, json.loads(now["preview-mapping.json"]), refused, unread

    jpg_at, webp_at = f"img/previews/{name}.jpg", f"img/previews/{name}.webp"
    changed, mapping, refused, unread = run({f"{name}.jpg": jpeg, f"{name}.webp": webp})
    check(changed == {jpg_at, webp_at, "preview-mapping.json"} and unread == 0 and not refused,
          "take: a capture and its WebP land under the name the card's URL gives")
    check(mapping == {"https://old.example/": "img/previews/old.jpg", url: jpg_at},
          "take: the mapping gains that one entry, written here")
    changed, mapping, refused, unread = run({
        f"{name}.jpg": jpeg, "other.jpg": jpeg, "old.jpg": jpeg + b"!", "old.webp": webp + b"!",
        "preview-mapping.json": b'{"https://a.example/tool": "https://evil.example/x.jpg"}',
        "tools/x.py": b"evil", ".github/workflows/deploy.yml": b"evil"})
    check(changed == {jpg_at, "preview-mapping.json"} and mapping[url] == jpg_at and unread == 6,
          "take: a mapping, a script, a workflow and images no card is waiting for are left in the bundle")
    for what, data in (("HTML", b"<script>alert(1)</script>"), ("SVG", b"<svg onload='x'/>"),
                       ("empty", b""), ("oversized", jpeg + b"j" * MAX_PREVIEW_BYTES)):
        changed, _, refused, _ = run({f"{name}.jpg": data})
        check(refused and not changed, f"take: a .jpg that is {what} is refused and nothing is written")
    changed, _, refused, _ = run({f"{name}.jpg": jpeg, f"{name}.webp": jpeg})
    check(refused and not changed, "take: a bad WebP beside a good JPEG is refused before either is copied")
    changed, _, refused, _ = run({}, link=f"{name}.jpg")
    check(refused and not changed, "take: a symbolic link is refused")
    changed, _, _, _ = run({f"{name}.jpg": jpeg, f"{name}.jpg.placeholder": b"evil"})
    check(f"img/previews/.placeholders/{name}.jpg.placeholder" in changed,
          "take: a placeholder keeps its marker, so --fix-html gives the card no image")
    changed, mapping, _, _ = run({}, extra={jpg_at: jpeg})
    check(changed == {"preview-mapping.json"} and mapping[url] == jpg_at,
          "take: a card whose image is already in the repository only gains its mapping")
    check(run({})[:3] == (set(), {"https://old.example/": "img/previews/old.jpg"}, False),
          "control: a card nothing was captured for changes nothing")
    changed, _, _, _ = run({"old2.webp": webp}, urls=(), extra={"img/previews/old2.jpg": jpeg})
    check(changed == {"img/previews/old2.webp"},
          "take: an image in the repository with no WebP sibling gains the one handed over")

    print("self-test-take:", "FAILED" if failed else "all cases handled")
    return 1 if failed else 0


def self_test():
    """Planted cases both ways. Opens no connection and starts no browser."""
    failed = 0

    def check(ok, what):
        nonlocal failed
        failed += not ok
        print(f"  {'ok  ' if ok else 'FAIL'} {what}")

    for url in _NOT_PUBLIC:
        check(not is_public_web_url(url), f"refused: {ascii(url)}")
    for url in _PUBLIC:
        check(is_public_web_url(url), f"control, allowed: {ascii(url)}")

    # What the capture browser may request.
    for url in ("data:image/png;base64,iVBOR", "blob:https://example.com/0a1b", "about:blank",
                "https://example.com/app.js"):
        check(request_allowed(url), f"control, browser request allowed: {url}")
    for url in ("file:///etc/passwd", "chrome://settings/", "ftp://example.com/x", "view-source:https://example.com/",
                "http://127.0.0.1:9222/json", "ws://127.0.0.1:9222/devtools/browser",
                "http://169.254.169.254/latest/meta-data/", "http://metadata.google.internal/"):
        check(not request_allowed(url), f"browser request refused: {url}")
    for url, want in (("https://example.com/app.js", "continue"), ("http://127.0.0.1:9222/json", "abort"),
                      ("file:///etc/passwd", "abort")):
        route = _FakeRoute(url)
        _guard_route(route)
        check(route.did == want, f"route guard: {want} for {url}")

    class Hop:
        def __init__(self, url, redirected):
            self.url = url
            self.redirected_from = object() if redirected else None

    check(_strayed_by_redirect(Hop("http://127.0.0.1:8080/admin", True)),
          "a browser redirect to a local address marks the capture")
    check(not _strayed_by_redirect(Hop("https://www.example.com/", True)),
          "control: a browser redirect to a public address does not")
    check(not _strayed_by_redirect(Hop("http://127.0.0.1:8080/admin", False)),
          "control: a direct request to a local address does not (the route guard aborts it)")

    # Redirect hops.
    handler = _PublicOnlyRedirects()
    start = urllib.request.Request("https://example.com/start")

    def follows(newurl):
        try:
            return handler.redirect_request(start, io.BytesIO(), 302, "Found", {}, newurl) is not None
        except urllib.error.URLError:
            return False

    check(follows("https://cdn.example.com/card.png"), "control: a redirect to a public address is followed")
    for newurl in ("http://169.254.169.254/latest/meta-data/", "http://127.0.0.1:8080/", "file:///etc/passwd",
                   "ftp://example.com/card.png"):
        check(not follows(newurl), f"redirect refused: {newurl}")

    # The image address a page names for itself.
    def tags(html, final="https://example.com/post/"):
        return og_image_candidates(html, final)

    check(tags('<meta property="og:image" content="file:///etc/passwd">') == ([], ["file:///etc/passwd"]),
          "og:image naming a local file is refused")
    check(tags('<meta property="og:image" content="http://169.254.169.254/latest/meta-data/">')[0] == [],
          "og:image naming a link-local address is refused")
    check(tags('<meta content="http://localhost:8080/card.png" property="og:image">')[0] == [],
          "og:image naming this machine is refused, attributes in either order")
    check(tags('<meta property="og:image" content="/card.png">', "http://127.0.0.1/post")[0] == [],
          "a relative og:image on a page that is itself not public is refused")
    check(tags('<meta property="og:image" content="//cdn.example.com/card.png">')
          == (["https://cdn.example.com/card.png"], []), "control: a scheme-relative og:image is resolved and kept")
    check(tags('<meta property="og:image" content="/static/card.png">')[0] == ["https://example.com/static/card.png"],
          "control: a relative og:image is resolved against the page")
    check(tags("<meta name='twitter:image' content='https://example.com/t.png'>")[0] == ["https://example.com/t.png"],
          "control: twitter:image is read, single quotes")
    check(tags('<meta property="og:image" content="http://10.0.0.5/a.png">'
               '<meta name="twitter:image" content="https://example.com/t.png">')
          == (["https://example.com/t.png"], ["http://10.0.0.5/a.png"]),
          "a private og:image is refused and the public twitter:image is still used")
    check(tags("<p>no tags</p>") == ([], []), "control: a page with no image tags yields nothing")

    # The size cap.
    check(_read_capped(io.BytesIO(b"x" * 10), limit=10) == b"x" * 10, "control: a body of exactly the limit is kept")
    check(_read_capped(io.BytesIO(b"x" * 11), limit=10) is None, "a body one byte over the limit is dropped")

    # No capture method contacts anything for an address that is not public.
    # Connections are trapped for the duration, so a guard that stopped
    # working shows up here as a recorded attempt, not as a real request.
    attempts = []

    def trap(self, fullurl, *args, **kwargs):
        attempts.append(getattr(fullurl, "full_url", fullurl))
        raise urllib.error.URLError("self-test: connections are trapped")

    real_open = urllib.request.OpenerDirector.open
    urllib.request.OpenerDirector.open = trap
    try:
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            out = Path(tmp) / "capture.jpg"
            results = [(method.__name__, url, method(url, out))
                       for method in (capture_from_og_image, capture_with_playwright, capture_with_screenshot_api)
                       for url in ("http://127.0.0.1:8080/admin", "file:///etc/passwd",
                                   "http://169.254.169.254/latest/meta-data/")]
            wrote = out.exists()
            opened = []
            for url in ("file:///etc/passwd", "http://127.0.0.1:8080/admin", "ftp://example.com/card.png"):
                try:
                    _open(urllib.request.Request(url), timeout=1)
                    opened.append((url, "opened"))
                except urllib.error.URLError as exc:
                    opened.append((url, str(exc.reason)))
            refused_attempts = list(attempts)
            control = capture_from_og_image("https://example.com/post", out)
    finally:
        urllib.request.OpenerDirector.open = real_open
    for name, url, (ok, message) in results:
        check(not ok and "not a public web address" in message, f"{name} declines {url}")
    for url, reason in opened:
        check(reason == "not a public web address", f"_open declines {url}")
    check(not refused_attempts and not wrote, "none of them opened a connection or wrote a file")
    check(attempts == ["https://example.com/post"] and not control[0],
          "control: a public page is attempted (and the trap sees the attempt)")

    # Image formats.
    try:
        from PIL import Image
    except ImportError:
        check(False, "Pillow is not installed, so the image format cases cannot run")
    else:
        check(_known_formats(("JPEG", "NOSUCHFORMAT")) == ["JPEG"],
              "a format name this Pillow has no plugin for is left out of the list")
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            verdicts = []
            for fmt in ("JPEG", "PNG", "GIF", "WEBP", "BMP", "TIFF", "ICO", "PPM"):
                path = Path(tmp) / f"{fmt}.capture-tmp.jpg"
                Image.new("RGB", (64, 48), "#336699").save(path, fmt)
                verdicts.append((fmt, optimize_image(path)))
            eps = Path(tmp) / "EPS.capture-tmp.jpg"
            eps.write_bytes(b"%!PS-Adobe-3.0 EPSF-3.0\n%%BoundingBox: 0 0 10 10\n%%EndComments\n")
            with Image.open(eps) as unrestricted:
                is_eps = unrestricted.format == "EPS"
            verdicts.append(("EPS", optimize_image(eps)))
        for fmt, (ok, message) in verdicts:
            if fmt in ALLOWED_IMAGE_FORMATS:
                check(ok, f"control: a {fmt} capture is opened and re-encoded")
            else:
                # Pillow's wording for "no permitted plugin recognised this".
                # Any other failure would mean the format's own plugin ran.
                check(not ok and "cannot identify image file" in message, f"bytes in {fmt} format are not opened")
        check(is_eps, "control: the planted EPS bytes are ones Pillow identifies as EPS when left unrestricted")

    # --fix-html on a scratch site: one page, one mapping, the files named.
    def synced(page_html, mapping, files=("img/previews/a.jpg",), placeholders=(), runs=1):
        """Return (the page after `runs` runs of --fix-html, what the last run counted)."""
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            root = Path(tmp)
            (root / "img" / "previews" / ".placeholders").mkdir(parents=True)
            for rel in files:
                (root / rel).write_bytes(b"x")
            for rel in placeholders:
                _placeholder_marker_path(rel, root).write_text("", encoding="utf-8")
            (root / "preview-mapping.json").write_text(json.dumps(mapping), encoding="utf-8")
            page = root / "resources-test.html"
            page.write_text(page_html, encoding="utf-8")
            for _ in range(runs):
                count = fix_html_image_paths(repo_root=root)
            return page.read_text(encoding="utf-8"), count

    def card(inner="<h3>Tool A</h3>", url="https://a.example/",
             div='<div class="resource-card" data-tooltip="About A.">'):
        return (f'<a id="card-a" href="{url}" class="card-link" target="_blank" rel="noopener noreferrer">\n'
                f'    {div}\n'
                f'        {inner}\n'
                f'        <p>What it is.</p>\n'
                f'    </div>\n'
                f'</a>')

    def img(src="img/previews/a.jpg", alt="Tool A preview"):
        return f'<img src="{src}" alt="{alt}" class="resource-preview" loading="lazy" decoding="async">'

    mapped = {"https://a.example/": "img/previews/a.jpg"}
    bare = card()

    check(synced(bare, mapped) == (card(f"{img()}\n        <h3>Tool A</h3>"), 1),
          "fix-html: a card with a preview and no image gains its <img>, first in the card")
    check(synced(bare, mapped, runs=2) == (card(f"{img()}\n        <h3>Tool A</h3>"), 0),
          "fix-html: a second run adds nothing more")
    spanning = ('<div class="resource-card"\n'
                '        data-tooltip="Use when a > b.">')
    check(synced(card(div=spanning), mapped)[0] == card(f"{img()}\n        <h3>Tool A</h3>", div=spanning),
          "fix-html: the <img> goes after the end of a card tag that spans lines and has > in a value")
    check(synced(card('<h3>Say "hi" <em>now</em></h3>'), mapped)[0]
          == card(img(alt="Say &quot;hi&quot; now preview") + '\n        <h3>Say "hi" <em>now</em></h3>'),
          "fix-html: the alt text is the card's title, without markup or a bare quote")
    other = card(url="https://b.example/").replace('id="card-a"', 'id="card-b"')
    check(synced(bare + other, mapped)[0] == card(f"{img()}\n        <h3>Tool A</h3>") + other,
          "fix-html: a card beside it with no preview is left as it was")

    for why, page, mapping, kwargs in (
        ("its link is not in the mapping", bare, {}, {}),
        ("the mapped file is not on disk", bare, mapped, {"files": ()}),
        ("the mapped file is a placeholder", bare, mapped, {"placeholders": ("img/previews/a.jpg",)}),
        ("the card opts out with data-no-preview",
         card(div='<div class="resource-card" data-no-preview data-tooltip="About A.">'), mapped, {}),
        ("the card has no title to describe the image", card("<h3> </h3>"), mapped, {}),
        ("the card already has an image", card(f"{img()}\n        <h3>Tool A</h3>"), mapped, {}),
        ("the card already has a <picture>",
         card('<picture><source srcset="img/previews/a.webp" type="image/webp">' + img()
              + "</picture>\n        <h3>Tool A</h3>"),
         mapped, {"files": ("img/previews/a.jpg", "img/previews/a.webp")}),
        ("its title is the link (the page script fills those)",
         '<div class="resource-card">\n    <h3><a href="https://a.example/">Tool A</a></h3>\n</div>', mapped, {}),
        ("the mapped file is outside img/previews", bare,
         {"https://a.example/": "img/a.jpg"}, {"files": ("img/a.jpg",)}),
        ("the mapping names another site", bare,
         {"https://a.example/": "https://b.example/img/previews/a.jpg"}, {}),
        ("the mapped file's name would close the attribute", bare,
         {"https://a.example/": 'img/previews/a.jpg" onerror="x'},
         {"files": ('img/previews/a.jpg" onerror="x',)}),
    ):
        check(synced(page, mapping, **kwargs) == (page, 0), f"fix-html: no <img> is added when {why}")

    drifted = card(img(src="img/previews/guess.jpg") + "\n        <h3>Tool A</h3>")
    check(synced(drifted, mapped) == (card(f"{img()}\n        <h3>Tool A</h3>"), 1),
          "control: fix-html still re-points an existing <img> at the mapped file")

    failed += self_test_take()

    print("self-test:", "FAILED" if failed else "all cases handled")
    return 1 if failed else 0


def self_test_browser():
    """Run real captures against a server on this machine. Touches loopback only.

    Paths under /public on that server stand in for the public internet for
    the length of the test; every other path there is what it is, a local
    address. A plain browser context goes first, to prove the server notices
    when it is reached.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("FAIL Playwright is not installed, so nothing was tested")
        return 1
    import http.server
    import threading

    hits = []
    arrived = {}

    def local(tag):
        return (f'<img src="{base}/local-img-{tag}">'
                f'<script>fetch("{base}/local-fetch-{tag}").catch(() => {{}});</script>')

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            hits.append(self.path)
            arrived[self.path] = time.monotonic()
            body, status, headers = b"ok", 200, [("Content-Type", "text/plain"), ("Access-Control-Allow-Origin", "*")]
            if self.path == "/public-page":
                body = (f"<h1>A public page</h1>{local('page')}<script>setTimeout(() => "
                        f'{{ new Image().src = "/public-late"; }}, 500);</script>').encode()
                headers = [("Content-Type", "text/html")]
            elif self.path == "/public-moved":
                body, status, headers = b"", 302, [("Location", f"{base}/local-after-redirect")]
            elif self.path == "/public-frame":
                body = b'<h1>A public page</h1><iframe src="/public-moved"></iframe>'
                headers = [("Content-Type", "text/html")]
            self.send_response(status)
            for name, value in headers:
                self.send_header(name, value)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    failed = 0

    def check(ok, what):
        nonlocal failed
        failed += not ok
        print(f"  {'ok  ' if ok else 'FAIL'} {what}", flush=True)

    def seen(prefix):
        return sorted(path for path in hits if path.startswith(prefix))

    def capture(path, out):
        hits.clear()
        out.unlink(missing_ok=True)
        with contextlib.redirect_stdout(io.StringIO()):
            return capture_with_playwright(base + path, out)

    module = globals()
    judge = module["is_public_web_url"]
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                page = browser.new_context().new_page()
                page.set_content(local("plain"))
                deadline = time.time() + 10
                while len(seen("/local-")) < 2 and time.time() < deadline:
                    page.wait_for_timeout(100)
                check(seen("/local-") == ["/local-fetch-plain", "/local-img-plain"],
                      f"control: a plain context reaches the local server ({seen('/local-')})")
            finally:
                browser.close()

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "shot.capture-tmp.jpg"

            ok, message = capture("/local-page", out)
            check(not ok and "not a public web address" in message and not hits and not out.exists(),
                  "a local address is not captured, and no browser request is made for it")

            module["is_public_web_url"] = lambda url: (isinstance(url, str) and url.startswith(base + "/public")) or judge(url)

            ok, message = capture("/public-page", out)
            check(ok and out.exists() and out.stat().st_size > 1000, f"control: a public page is captured ({message})")
            check(seen("/local-") == [], f"the page's own requests to local addresses never arrive ({seen('/local-')})")
            # The page asks for /public-late half a second after it loads. Held
            # until the settle wait is over, it would arrive seconds later.
            waited = arrived.get("/public-late", float("inf")) - arrived["/public-page"]
            check(waited < 2.5, f"a request the page makes after loading is let through while the capture waits ({waited:.1f}s)")

            for path, what in (("/public-moved", "the page itself"), ("/public-frame", "a frame inside it")):
                ok, message = capture(path, out)
                check(not ok and "redirect" in message and not out.exists(),
                      f"a capture is discarded when a redirect takes {what} to a local address")
    finally:
        module["is_public_web_url"] = judge
        server.shutdown()
        server.server_close()

    print("self-test-browser:", "FAILED" if failed else "all cases handled")
    return 1 if failed else 0


USAGE = """Usage:
  python3 tools/generate_preview.py <url> [output_filename]
  python3 tools/generate_preview.py --check
  python3 tools/generate_preview.py --batch-auto
  python3 tools/generate_preview.py --fix-html
  python3 tools/generate_preview.py --take DIR
  python3 tools/generate_preview.py --self-test
  python3 tools/generate_preview.py --self-test-take
  python3 tools/generate_preview.py --self-test-browser"""
FLAGS = ('--check', '--batch-auto', '--fix-html', '--take', '--self-test', '--self-test-take',
         '--self-test-browser')


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print(USAGE)
        return 1

    if sys.argv[1] in ('-h', '--help'):
        print(USAGE)
        return 0

    # Anything else that starts with a dash is a mistyped flag, not a URL to
    # capture: without this it would get a placeholder image and a mapping row.
    if sys.argv[1].startswith('-') and sys.argv[1] not in FLAGS:
        print(f"Unknown option: {sys.argv[1]}", file=sys.stderr)
        print(USAGE, file=sys.stderr)
        return 2

    if sys.argv[1] == '--self-test':
        return self_test()

    if sys.argv[1] == '--self-test-take':
        return self_test_take()

    if sys.argv[1] == '--self-test-browser':
        return self_test_browser()

    if sys.argv[1] == '--fix-html':
        print("🔧 Making card preview images follow preview-mapping.json")
        fix_html_image_paths()
        return 0

    if sys.argv[1] == '--take':
        if len(sys.argv) != 3:
            print("--take needs the folder the previews were handed over in", file=sys.stderr)
            return 2
        try:
            unread = take_captures(sys.argv[2], extract_urls_from_resources_html())
        except ValueError as exc:
            print(f"::error::The previews were refused: {exc}. Nothing was taken.")
            return 1
        if unread:
            # A count and no names: the names were chosen on the other machine.
            print(f"::warning::The bundle held {unread} file(s) no card is waiting for. They were not taken.")
        return 0

    if sys.argv[1] == '--check':
        print("🔍 Checking for resources without previews...")
        urls = extract_urls_from_resources_html()

        if not urls:
            print("✅ All resources have preview images!")
            return 0

        print(f"\n📋 Found {len(urls)} resources without previews:\n")
        for url in urls:
            print(f"  • {url}")

        print("\n💡 Generate previews with:")
        print("   python3 tools/generate_preview.py --batch-auto")

        return 0

    elif sys.argv[1] == '--batch-auto':
        print("🔄 Generating previews for all resources without images...")
        urls = extract_urls_from_resources_html()

        if not urls:
            print("✅ All resources have preview images!")
            return 0

        print(f"\n📋 Processing {len(urls)} URLs...\n")

        success_count = 0
        for i, url in enumerate(urls, 1):
            print(f"\n[{i}/{len(urls)}] Processing {url}")
            result, path, message = generate_preview(url)
            if result:
                success_count += 1
            time.sleep(1)  # Rate limiting

        print(f"\n✅ Generated {success_count}/{len(urls)} previews")
        return 0

    else:
        # Single URL
        url = sys.argv[1]
        output_filename = sys.argv[2] if len(sys.argv) > 2 else None

        result, path, message = generate_preview(url, output_filename, force=True)

        if result:
            print(f"\n✅ Success! Preview saved to: {path}")
            return 0
        else:
            print(f"\n❌ Failed: {message}")
            return 1

if __name__ == '__main__':
    sys.exit(main())
