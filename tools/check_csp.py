#!/usr/bin/env python3
"""CI gate: nothing in a page that production's Content-Security-Policy drops.

The Content-Security-Policy (CSP) is a response header that lists where a
page may load scripts, styles, images and frames from, and the browser
enforces it. Production sends a strict CSP and localhost sends none. So a
page that uses something the policy forbids looks right in every local
preview and breaks only once it is deployed: the browser discards the
offending script, style, image or frame without an error on the page. This
gate reads the policy the site actually ships and fails on anything in the
HTML that it would block.

What is checked, per page:

  inline script     <script> with a body. JSON-LD and other data types are
                    not executed, so they are allowed.
  inline style      a <style> block or a style="..." attribute. Use a class
                    in a stylesheet; inside SVG use presentation attributes.
  inline handler    onclick="..." and every other on*="..." attribute.
  javascript: URL   in href, src, action or formaction.
  blocked source    a <script src>, stylesheet, image, frame, media file,
                    form action, <object>/<embed> or <base> whose URL the
                    matching directive does not allow.

The policy is read from nginx-security-headers.conf, one of the three places
the header is written (see the comment at the top of that file). If it cannot
be read the gate fails; it never falls back to a guess.

What this gate cannot see: what JavaScript does at run time
(`setAttribute('style', ...)`, an injected <style>), and url() references
inside stylesheets. Those need a browser run under the real policy.

Who runs it: validate-html.yml on every run, and the `validate` job of
deploy.yml and deploy-qa.yml before anything is published. The `self-tests`
job in lint.yml runs `--self-test`. It writes nothing.

Usage:
    python3 tools/check_csp.py              # self-test, then scan every page
    python3 tools/check_csp.py --self-test  # only prove the detectors work
    python3 tools/check_csp.py FILE ...     # scan the named files

"Every page" is the list site_pages() returns (tools/site_pages.py): each
.html file outside tools/ that git tracks or does not ignore, so a new page
directory is scanned without being named here.

Exit status is 1 on any finding, or if the self-test shows a detector is
blind.
"""

from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_pages import REPO, site_pages  # noqa: E402

CSP_SOURCE = REPO / "nginx-security-headers.conf"

# The origin 'self' stands for. A page may also name it in full.
SITE_ORIGIN = ("https", "csoh.org")

# <script type="..."> values the browser treats as data, not code. The
# script-src directive does not apply to them.
DATA_SCRIPT_TYPES = {
    "application/ld+json",
    "application/json",
    "text/template",
    "text/x-template",
    "text/x-handlebars-template",
}

# Fetch directives fall back to default-src when the policy omits them.
# These three do not: an absent base-uri or form-action allows everything.
NO_FALLBACK = {"base-uri", "form-action", "frame-ancestors"}


def load_policy(path: Path = CSP_SOURCE) -> dict[str, list[str]]:
    """Return {directive: [source, ...]} from the nginx header file.

    The line looks like:
        add_header Content-Security-Policy   "default-src 'self'; ..." always;
    """
    text = path.read_text(encoding="utf-8")
    m = re.search(r'(?m)^\s*add_header\s+Content-Security-Policy\s+"([^"]+)"', text)
    if not m:
        raise SystemExit(f"ERROR: no Content-Security-Policy add_header line in {path.name}")
    policy: dict[str, list[str]] = {}
    for part in m.group(1).split(";"):
        words = part.split()
        if words:
            policy[words[0].lower()] = words[1:]
    if "default-src" not in policy:
        raise SystemExit(f"ERROR: the policy in {path.name} has no default-src")
    return policy


def sources_for(policy: dict[str, list[str]], directive: str) -> list[str] | None:
    """The source list that governs `directive`, or None if nothing does."""
    if directive in policy:
        return policy[directive]
    if directive in NO_FALLBACK:
        return None
    return policy["default-src"]


def url_allowed(url: str, sources: list[str] | None) -> bool:
    """True if a source list permits loading `url` from a page on the site."""
    if sources is None:
        return True
    url = url.strip()
    parts = urlsplit(url)
    scheme = parts.scheme.lower()
    host = (parts.hostname or "").lower()
    if not scheme and not host:
        # A relative URL resolves against the page, so it is same-origin.
        scheme, host = SITE_ORIGIN
    elif not scheme:
        # //host/path inherits the page's scheme, and the site is HTTPS only.
        scheme = "https"
    for src in sources:
        s = src.lower()
        if s == "'none'":
            continue
        if s == "'self'":
            if (scheme, host) == SITE_ORIGIN:
                return True
        elif s.endswith(":") and "/" not in s:
            # A scheme source such as data: or blob:.
            if scheme == s[:-1]:
                return True
        elif not s.startswith("'"):
            # A host source: [scheme://]host, where host may start with "*.".
            sp = urlsplit(s if "//" in s else "//" + s)
            want_scheme = sp.scheme or "https"
            want_host = sp.netloc
            if scheme != want_scheme:
                continue
            if want_host.startswith("*."):
                if host.endswith(want_host[1:]):
                    return True
            elif host == want_host:
                return True
    return False


def srcset_urls(value: str) -> list[str]:
    """The URLs in a srcset: 'a.webp 1x, b.webp 2x' -> ['a.webp', 'b.webp']."""
    return [c.split()[0] for c in value.split(",") if c.strip()]


class Scanner(HTMLParser):
    """Collect (line, kind, detail) for everything the policy would drop.

    html.parser hands over each start tag with its attributes already split,
    so a `>` inside an attribute value cannot hide a later attribute the way
    it can from a regex. It treats <script> and <style> bodies as raw text
    and skips comments, so markup inside either is not mistaken for tags.
    """

    def __init__(self, policy: dict[str, list[str]]):
        super().__init__(convert_charrefs=True)
        self.policy = policy
        self.findings: list[tuple[int, str, str]] = []

    def add(self, kind: str, detail: str) -> None:
        self.findings.append((self.getpos()[0], kind, detail[:140]))

    def check_url(self, directive: str, tag: str, attr: str, url: str) -> None:
        if not url_allowed(url, sources_for(self.policy, directive)):
            self.add("blocked source", f"<{tag} {attr}=\"{url}\"> is not allowed by {directive}")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}

        for name, value in a.items():
            if name == "style":
                self.add("inline style", f"<{tag} style=\"{value}\">")
            elif re.fullmatch(r"on[a-z]+", name):
                self.add("inline handler", f"<{tag} {name}=\"{value}\">")
            elif name in ("href", "src", "action", "formaction", "xlink:href"):
                if value.strip().lower().startswith("javascript:"):
                    self.add("javascript: URL", f"<{tag} {name}=\"{value}\">")

        if tag == "script":
            if "src" in a:
                self.check_url("script-src", tag, "src", a["src"])
            elif a.get("type", "").lower() not in DATA_SCRIPT_TYPES:
                self.add("inline script", "<script> with a body; move it to a .js file")
        elif tag == "style":
            self.add("inline style", "<style> block; move the rules to a stylesheet")
        elif tag == "link":
            rel = a.get("rel", "").lower().split()
            if "stylesheet" in rel and "href" in a:
                self.check_url("style-src", tag, "href", a["href"])
            elif ("icon" in rel or "apple-touch-icon" in rel) and "href" in a:
                self.check_url("img-src", tag, "href", a["href"])
            elif "manifest" in rel and "href" in a:
                self.check_url("manifest-src", tag, "href", a["href"])
        elif tag == "img":
            if "src" in a:
                self.check_url("img-src", tag, "src", a["src"])
            for u in srcset_urls(a.get("srcset", "")):
                self.check_url("img-src", tag, "srcset", u)
        elif tag == "source":
            # <source srcset> belongs to a <picture>; <source src> to media.
            for u in srcset_urls(a.get("srcset", "")):
                self.check_url("img-src", tag, "srcset", u)
            if "src" in a:
                self.check_url("media-src", tag, "src", a["src"])
        elif tag in ("video", "audio", "track"):
            if "src" in a:
                self.check_url("media-src", tag, "src", a["src"])
            if "poster" in a:
                self.check_url("img-src", tag, "poster", a["poster"])
        elif tag in ("iframe", "frame"):
            if "src" in a:
                self.check_url("frame-src", tag, "src", a["src"])
        elif tag in ("object", "embed"):
            self.check_url("object-src", tag, "data" if tag == "object" else "src",
                           a.get("data") or a.get("src") or "")
        elif tag == "form":
            if "action" in a:
                self.check_url("form-action", tag, "action", a["action"])
        elif tag == "base":
            if "href" in a:
                self.check_url("base-uri", tag, "href", a["href"])
        if tag in ("button", "input") and "formaction" in a:
            self.check_url("form-action", tag, "formaction", a["formaction"])


def scan_text(text: str, policy: dict[str, list[str]]) -> list[tuple[int, str, str]]:
    scanner = Scanner(policy)
    scanner.feed(text)
    scanner.close()
    return scanner.findings


# Each case is (name, html, kinds the scan must report). An empty list is a
# benign control: markup that looks close to a violation and must pass.
SELF_TEST_CASES = [
    ("inline script", "<script>alert(1)</script>", ["inline script"]),
    ("inline script with a type that still executes", '<script type="module">x()</script>', ["inline script"]),
    ("style block", "<style>p{color:red}</style>", ["inline style"]),
    ("style attribute", '<p style="color:red">x</p>', ["inline style"]),
    ("style attribute after a > inside another attribute",
     '<div data-tooltip="a > b" style="color:red">x</div>', ["inline style"]),
    ("style attribute inside svg", '<svg width="1" height="1"><path style="fill:red"/></svg>', ["inline style"]),
    ("inline handler", '<button onclick="go()">x</button>', ["inline handler"]),
    ("javascript: link", '<a href="javascript:void(0)">x</a>', ["javascript: URL"]),
    ("remote script", '<script src="https://cdn.example.com/a.js"></script>', ["blocked source"]),
    ("remote stylesheet", '<link rel="stylesheet" href="https://fonts.example.com/a.css">', ["blocked source"]),
    ("image from a host the policy does not list", '<img src="https://images.example.com/a.png" alt="">',
     ["blocked source"]),
    ("frame from a host the policy does not list", '<iframe src="https://player.example.com/x"></iframe>',
     ["blocked source"]),
    ("form posting off site", '<form action="https://forms.example.com/submit"></form>', ["blocked source"]),
    ("object element", '<object data="movie.swf"></object>', ["blocked source"]),
    ("plain http copy of an allowed host", '<img src="http://img.youtube.com/vi/x/0.jpg" alt="">',
     ["blocked source"]),
    # Benign controls.
    ("JSON-LD", '<script type="application/ld+json">{"@type":"Thing"}</script>', []),
    ("local script", '<script src="main.js?v=abc" defer></script>', []),
    ("local script from a subdirectory", '<script src="../main.js" defer></script>', []),
    ("local stylesheet", '<link rel="stylesheet" href="style.css?v=abc">', []),
    ("violation shown as escaped sample code", "<pre>&lt;style&gt;p{}&lt;/style&gt; &lt;p style=&quot;x&quot;&gt;</pre>", []),
    ("violation inside an HTML comment", "<!-- <style>p{}</style> <p style='x'> -->", []),
    ("attributes that only resemble style or a handler", '<p data-style="x" data-onclick="y" class="online">x</p>', []),
    ("image on the site origin written in full", '<img src="https://csoh.org/img/a.png" alt="">', []),
    ("data: image", '<img src="data:image/png;base64,AAAA" alt="">', []),
    ("picture with local sources", '<picture><source srcset="a.webp 1x, b.webp 2x" type="image/webp">'
                                   '<img src="a.jpg" alt=""></picture>', []),
    ("preconnect to another host", '<link rel="preconnect" href="https://github.com">', []),
    ("ordinary outbound link", '<a href="https://example.com/">x</a>', []),
]


def self_test(policy: dict[str, list[str]]) -> list[str]:
    """Return a list of failure messages; empty means every detector works."""
    failures = []
    for name, html, expected in SELF_TEST_CASES:
        got = sorted({kind for _, kind, _ in scan_text(html, policy)})
        if got != sorted(expected):
            failures.append(f"{name}: expected {expected or 'no finding'}, got {got or 'no finding'}")
    # The allow-list cases depend on the live policy, so derive them from it:
    # every host the policy lists for images and frames must be accepted.
    for directive, tag in (("img-src", "img"), ("frame-src", "iframe")):
        for src in sources_for(policy, directive) or []:
            if src.startswith("https://"):
                html = f'<{tag} src="{src}/x"></{tag}>'
                if scan_text(html, policy):
                    failures.append(f"{directive} lists {src} but <{tag} src> to it was reported")
    return failures


def main(argv: list[str]) -> int:
    policy = load_policy()

    failures = self_test(policy)
    if failures:
        print("SELF-TEST FAILED: the gate cannot be trusted until this is fixed.", file=sys.stderr)
        for f in failures:
            print(f"  {f}", file=sys.stderr)
        return 1
    if argv == ["--self-test"]:
        print(f"OK: self-test passed ({len(SELF_TEST_CASES)} cases).")
        return 0

    targets = [Path(a).resolve() for a in argv] if argv else site_pages()
    findings = []
    for path in targets:
        text = path.read_text(encoding="utf-8", errors="replace")
        for line, kind, detail in scan_text(text, policy):
            findings.append((path.relative_to(REPO) if path.is_relative_to(REPO) else path, line, kind, detail))

    if findings:
        print("Blocked by the production Content-Security-Policy "
              f"(read from {CSP_SOURCE.name}):", file=sys.stderr)
        for rel, line, kind, detail in findings:
            print(f"  {rel}:{line}: {kind}: {detail}", file=sys.stderr)
        print(f"\n{len(findings)} finding(s). None of these fail on localhost, which "
              "sends no policy; all of them fail in production.", file=sys.stderr)
        return 1

    print(f"OK: scanned {len(targets)} page(s); nothing the Content-Security-Policy would block.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
