#!/usr/bin/env python3
"""
Generate banner images for news sources.

Captures homepage screenshots of each RSS feed source and saves them
as preview banners for use in news article cards. Each capture is resized
to 400x300 to match the resource-preview card, and a .webp sibling is
written alongside each .jpg.

Run it by hand after adding a news source; no workflow runs it. For a new
source, first give it a slug (a short file-safe name) in SOURCE_SLUGS in
update_news.py and a row for that slug in SOURCES below, then run this and
commit the two files it writes. tools/check_news_banners.py, run by the
housekeeping workflow, fails when news.html names a banner that is missing.

Reads: SOURCES below, and the homepage each row names (over the network).
Writes: img/news-banners/<slug>.jpg and <slug>.webp.
Needs Playwright with its Chromium build for the captures. Without Pillow
the screenshots are kept at full size and no .webp is written.

Usage:
    python3 tools/generate_news_banners.py          # generate all missing
    python3 tools/generate_news_banners.py --force   # regenerate all
"""

import argparse
import os
import time
from pathlib import Path

BANNER_DIR = Path(__file__).parent.parent / "img" / "news-banners"
BANNER_DIR.mkdir(parents=True, exist_ok=True)

# Unique source sites: slug to homepage URL. The slugs are the values of
# SOURCE_SLUGS in update_news.py, which is how a card finds its banner.
# Shared domains (The Register × 2, CISA × 3) map to a single slug.
SOURCES = {
    "aws-security-blog":      "https://aws.amazon.com/blogs/security/",
    "google-cloud-blog":      "https://cloud.google.com/blog/products/identity-security/",
    "microsoft-security-blog": "https://www.microsoft.com/en-us/security/blog/",
    "cloudflare-blog":        "https://blog.cloudflare.com/",
    "sans-isc":               "https://isc.sans.edu/",
    "bleepingcomputer":       "https://www.bleepingcomputer.com/",
    "thehackernews":          "https://thehackernews.com/",
    "securityweek":           "https://www.securityweek.com/",
    "krebsonsecurity":        "https://krebsonsecurity.com/",
    "darkreading":            "https://www.darkreading.com/",
    "helpnetsecurity":        "https://www.helpnetsecurity.com/",
    "infosecurity-magazine":  "https://www.infosecurity-magazine.com/",
    "securityaffairs":        "https://securityaffairs.com/",
    "schneier":               "https://www.schneier.com/",
    "theregister":            "https://www.theregister.com/",
    "google-online-security": "https://security.googleblog.com/",
    "crowdstrike":            "https://www.crowdstrike.com/blog/",
    "unit42":                 "https://unit42.paloaltonetworks.com/",
    "cisa":                   "https://www.cisa.gov/",
    "aws-security-bulletins": "https://aws.amazon.com/security/security-bulletins/",
    "therecord":              "https://therecord.media/",
    # CyberScoop deliberately absent: it serves an ad interstitial to
    # headless browsers, so the capture is an ad gate rather than the site.
    # Its cards render without a banner, which the template handles.
    "riskybusiness":          "https://news.risky.biz/",
    "joho-todai":             "https://joho-todai.com/",
    # Cloud Security Research
    "wiz":                    "https://www.wiz.io/blog",
    "orca-security":          "https://orca.security/resources/blog/",
    "aqua-security":          "https://blog.aquasec.com/",
    "sysdig":                 "https://sysdig.com/blog/",
    "datadog-security-labs":  "https://securitylabs.datadoghq.com/",
    "permiso":                "https://permiso.io/blog",
    # Threat Intelligence / Research
    "google-threat-intelligence": "https://cloud.google.com/blog/topics/threat-intelligence",
    "cisco-talos":            "https://blog.talosintelligence.com/",
    "sentinellabs":           "https://www.sentinelone.com/labs/",
    "elastic-security-labs":  "https://www.elastic.co/security-labs",
    "fortiguard-labs":        "https://www.fortiguard.com/",
    "recorded-future":        "https://www.recordedfuture.com/blog",
    "huntress":               "https://www.huntress.com/blog",
    "red-canary":             "https://redcanary.com/blog/",
    "zscaler-threatlabz":     "https://www.zscaler.com/blogs/security-research",
    "checkpoint-research":    "https://research.checkpoint.com/",
    "welivesecurity":         "https://www.welivesecurity.com/en/",
    "malwarebytes":           "https://www.malwarebytes.com/blog",
    "volexity":               "https://www.volexity.com/blog/",
    "nviso":                  "https://blog.nviso.eu/",
    "dfir-report":            "https://thedfirreport.com/",
    # AppSec, Supply Chain & Identity
    "snyk":                   "https://snyk.io/blog/",
    "gitguardian":            "https://blog.gitguardian.com/",
    "chainguard":             "https://www.chainguard.dev/unchained",
    "stepsecurity":           "https://www.stepsecurity.io/blog",
    "okta-security":          "https://sec.okta.com/",
    "reversinglabs":          "https://www.reversinglabs.com/blog",
    "jfrog":                  "https://jfrog.com/blog/",
    # Vulnerability Research & Guidance
    "project-zero":           "https://googleprojectzero.blogspot.com/",
    "rapid7":                 "https://www.rapid7.com/blog/",
    "owasp":                  "https://owasp.org/",
    "cloud-security-alliance": "https://cloudsecurityalliance.org/blog/",
    "tenable":                "https://www.tenable.com/blog",
    "qualys":                 "https://blog.qualys.com/",
    "trail-of-bits":          "https://blog.trailofbits.com/",
    "watchtowr":              "https://labs.watchtowr.com/",
}

VIEWPORT_W = 1280
VIEWPORT_H = 720
TIMEOUT_S = 30


def capture_banner(slug: str, url: str, force: bool = False) -> bool:
    """Capture a homepage screenshot and save as a banner image."""
    output = BANNER_DIR / f"{slug}.jpg"
    if output.exists() and not force:
        print(f"  ✔ {slug}.jpg already exists, skipping")
        return True

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Error: playwright not installed - pip install playwright && playwright install chromium")
        return False

    print(f"  📸 Capturing {slug} → {url}")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                viewport={"width": VIEWPORT_W, "height": VIEWPORT_H},
                user_agent=(
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
            )
            page = context.new_page()
            page.set_default_timeout(TIMEOUT_S * 1000)
            page.goto(url, wait_until="domcontentloaded")
            time.sleep(2)  # let JS render

            # Take a viewport-sized screenshot (not full page)
            page.screenshot(path=str(output), full_page=False, type="jpeg", quality=85)
            browser.close()

        # Resize to match resource-preview card dimensions
        try:
            from PIL import Image
            img = Image.open(output)
            img = img.resize((400, 300), Image.LANCZOS)
            img.save(output, "JPEG", quality=85, optimize=True)
        except ImportError:
            pass  # Pillow not available - raw screenshot is fine

        size_kb = os.path.getsize(output) / 1024
        print(f"  ✔ {slug}.jpg ({size_kb:.0f} KB)")
        return True

    except Exception as e:
        print(f"  ✖ {slug} failed: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--force", action="store_true",
                        help="re-capture banners that already exist")
    force = parser.parse_args().force
    print(f"Generating news source banners ({'force' if force else 'skip existing'})…\n")

    ok, fail = 0, 0
    for slug, url in SOURCES.items():
        if capture_banner(slug, url, force):
            ok += 1
        else:
            fail += 1

    print(f"\nDone: {ok} captured, {fail} failed, {len(SOURCES)} total sources")

    # Emit .webp siblings so the <picture><source type="image/webp"> in news.html
    # has something to serve. Matches the convention from tools/generate_webp.py.
    try:
        from PIL import Image
    except ImportError:
        print("\nSkipping .webp generation - Pillow not installed.")
        return

    webp_made = 0
    for jpg in BANNER_DIR.glob("*.jpg"):
        webp = jpg.with_suffix(".webp")
        if webp.exists() and webp.stat().st_mtime >= jpg.stat().st_mtime and not force:
            continue
        with Image.open(jpg) as img:
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGB")
            img.save(webp, "WEBP", quality=82, method=6)
        webp_made += 1
    print(f"WebP siblings: {webp_made} written")


if __name__ == "__main__":
    main()
