#!/usr/bin/env python3
"""Generate the card thumbnails used by the compact grids.

Renders a CSOH-branded 480x320 (3:2) tile per entry in THUMBS and writes it
to ../img/thumbs/<slug>.jpg at 3x, i.e. 1440x960. The tile is
tools/og/thumb-template.html, loaded in headless Chromium through Playwright
with the entry's icon, accent colour and label in the query string.

Run it by hand after adding or changing an entry. No workflow runs it.

Why this exists separately from generate_og_images.py
-----------------------------------------------------
Those two produce different things for different places, and must not be
conflated.

An OG image is a 1200x630 social embed: a big headline, a subtitle, a
footer, all sized to be read at full width in a Slack or LinkedIn unfurl.
Compact card grids (topics.html and what-practitioners-think.html)
render their thumbnail 197-303px wide. An OG card in that slot gives a 6px
subtitle and a headline that only repeats the <h3> directly beneath it. The
role cards on cloud-security-careers.html use these tiles too. The homepage
shows neither a thumbnail nor an OG card.

A thumbnail at 233px has one job: be recognisable at a glance and say
which topic this is. So these tiles carry a glyph and one category word,
and leave the naming to the card's own heading.

A few tiles double as the cover picture of a topic deck (a slide deck made
from a page) whose page has no hero illustration: EXTRA_PAGES in
tools/build_topic_decks.py names them.

Usage:
    python3 tools/generate_thumbnails.py
    python3 tools/generate_thumbnails.py --slugs iam zero-trust
    python3 tools/generate_thumbnails.py --list

Needs Playwright with Chromium. Which interpreter has it differs by machine;
`python3 -c "import playwright"` tells you whether this one does.

After running, regenerate the WebP siblings and re-stamp SRI:
    python3 tools/generate_webp.py img/thumbs
    python3 update_sri.py

update_sri.py reads only the stylesheets and scripts in its ASSETS list, so
it has something to stamp only when the new card came with a CSS or JS edit.
"""

from __future__ import annotations

import argparse
import sys
import urllib.parse
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(Path(__file__).resolve().parent))
from local_server import find_free_port, serve_repo  # noqa: E402
TEMPLATE_PATH = REPO_ROOT / "tools" / "og" / "thumb-template.html"
OUT_DIR = REPO_ROOT / "img" / "thumbs"

# 3:2. Close to the compact grid's natural box (160px tall at 233px wide),
# so it keeps the grid's vertical rhythm while being a ratio we actually
# author to instead of one that falls out of a crop.
THUMB_VIEWPORT = {"width": 480, "height": 320}
# 3x, not 2x. The compact grid collapses to a single column below 768px, and
# in the ~600-768px band that makes the tile ~613 CSS px wide: 1226 device px
# on a retina screen, which a 960px asset would have to upscale. 1440x960
# covers it and each tile still comes to under 50KB, well under the weight
# of a 1200x630 OG card.
SCALE = 3

# (slug, icon, accent, label)
#
# The slug is the output file name. The icon names a glyph in the ICONS map
# in tools/og/thumb-template.html; a name that is not in the map draws the
# cloud-check glyph and reports nothing, so look at the JPG after adding one.
# The label is the one category word printed on the tile.
#
# The accent is what separates one tile from the next at thumbnail size, so
# neighbours in the grid should not share one. Provider accents echo each
# vendor's own brand hue; the rest are chosen to stay distinct from their
# immediate neighbours in the layout. Every one of these clears 4.5:1 against
# the tile's dark gradient.
#
# To add a card: append a tuple, run this script with --slugs <slug>, then
# point the card's <img> at img/thumbs/<slug>.jpg with class
# "resource-preview resource-preview--thumb".
THUMBS = [
    # ── Topic tiles. The ones down to cspm-vs-cnapp are on topics.html (see
    # its block below).
    ("what-is-cloud-security",     "cloud-check",     "#38bdf8", "Start here"),
    ("shared-responsibility",      "split-panel",     "#2dd4bf", "Foundations"),
    ("aws-security",               "layers",          "#ff9d2e", "AWS"),
    ("azure-security",             "cube",            "#4aa3f0", "Azure"),
    ("gcp-security",               "globe",           "#7dd37d", "GCP"),
    ("iam",                        "key",             "#a78bfa", "Identity"),
    ("zero-trust",                 "shield-keyhole",  "#22d3ee", "Architecture"),
    # "Compare", not "Tooling": neighbouring tiles already use "Tools", and two
    # near-identical labels a few cards apart is exactly the ambiguity a
    # thumbnail is supposed to remove.
    ("cspm-vs-cnapp",              "panels",          "#34d399", "Compare"),

    # No page's markup names the tiles in this group. "careers" is the one
    # in use: it is the deck cover for some of the career pages (EXTRA_PAGES
    # in tools/build_topic_decks.py). A run with no --slugs still renders
    # them all. `git grep -F "img/thumbs/<slug>."` shows whether one is in
    # use.
    ("labs",                       "flask",           "#4ade80", "Labs"),
    ("tools",                      "wrench",          "#fbbf24", "Tools"),
    ("certifications",             "award",           "#facc15", "Certs"),
    ("ai-security",                "chip",            "#c084fc", "AI"),
    ("jobs",                       "briefcase",       "#60a5fa", "Jobs"),
    ("newsletters",                "envelope",        "#fb923c", "Newsletters"),
    ("github-projects",            "code",            "#a78bfa", "GitHub"),
    ("degree-programs",            "cap",             "#818cf8", "Education"),
    ("careers",                    "route",           "#38bdf8", "Careers"),
    ("home-lab",                   "rack",            "#2dd4bf", "Home lab"),
    ("about",                      "users",           "#f87171", "About"),

    # ── what-practitioners-think.html: the eight digests ───────────────────
    ("digest-ai-security",         "bubble-chip",     "#c084fc", "AI security"),
    ("digest-breaking-in",         "door-in",         "#38bdf8", "Breaking in"),
    ("digest-vuln-management",     "bug",             "#fb7185", "Vuln mgmt"),
    ("digest-supply-chain",        "links",           "#fb923c", "Supply chain"),
    ("digest-regulation",          "scales",          "#94a3b8", "Regulation"),
    ("digest-conferences",         "mic",             "#f472b6", "Conferences"),
    ("digest-human-risk",          "user-alert",      "#34d399", "Human risk"),
    ("digest-identity",            "key",             "#fbbf24", "Identity"),

    # topics.html. Eight cards reuse tiles above: what-is-cloud-security,
    # shared-responsibility, cspm-vs-cnapp, aws-security, azure-security,
    # gcp-security, iam, zero-trust. Accents differ from each card's grid
    # neighbours. The label is the category word; the card heading names
    # the page.
    ("cnapp-to-ai-app",            "spark",           "#c084fc", "Platform"),
    ("cloud-security-best-practices", "checklist",    "#fbbf24", "Practice"),
    ("vendor-landscape",           "compass",         "#fb923c", "Vendors"),
    ("glossary",                   "book",            "#60a5fa", "Glossary"),
    ("faq",                        "help",            "#f472b6", "FAQ"),
    ("cloud-security-comparison",  "columns",         "#818cf8", "Versus"),
    ("containers",                 "box",             "#2dd4bf", "Containers"),
    ("kubernetes",                 "hex",             "#a78bfa", "Cluster"),
    ("serverless",                 "bolt",            "#fbbf24", "Functions"),
    ("service-mesh-security",      "nodes",           "#818cf8", "Mesh"),
    ("software-supply-chain", "links", "#fbbf24", "Supply chain"),
    ("cloud-security-metrics", "checklist", "#38bdf8", "Metrics"),
    ("ci-cd",                      "chevrons",        "#fb7185", "Pipeline"),
    ("landing-zones",              "blueprint",       "#4ade80", "Zones"),
    ("non-human-identity",         "bot",             "#fb923c", "Machines"),
    ("data-security",              "database",        "#38bdf8", "Data"),
    ("network-security",           "share",           "#34d399", "Network"),
    ("api-security",               "code",            "#f472b6", "APIs"),
    ("saas-security",              "apps",            "#facc15", "SaaS"),
    ("threat-modeling",            "tree",            "#fb7185", "Threats"),
    ("human-risk",                 "user-alert",      "#60a5fa", "People"),
    ("vulnerability-management",   "bug",             "#4ade80", "Vulns"),
    ("backup-dr",                  "vault",           "#ff9d2e", "Backup"),
    ("cloud-logging",              "scroll",          "#22d3ee", "Logs"),
    ("working-a-finding",          "flag",            "#ff9d2e", "Findings"),
    ("cloud-soc",                  "eye",             "#a78bfa", "SOC"),
    ("detection-engineering",      "crosshair",       "#f472b6", "Detect"),
    ("incident-response",          "alert",           "#facc15", "Response"),
    ("cloud-pentesting",           "terminal",        "#7dd37d", "Pentest"),
    ("grc",                        "scales",          "#c084fc", "GRC"),
    ("compliance-frameworks",      "award",           "#4aa3f0", "Frameworks"),
    ("ai-learning",                "cap",             "#38bdf8", "Learn"),
    ("ai-ml-security",             "chip",            "#c084fc", "Models"),
    ("mcp-security",               "plug",            "#fbbf24", "MCP"),
    ("cloud-deployment",           "upload",          "#60a5fa", "Deploy"),
    ("github-actions",             "workflow",        "#f87171", "Actions"),
    ("terraform",                  "blocks",          "#34d399", "Terraform"),
    ("version-control",            "branch",          "#fb7185", "Git"),
    # topics.html: the two comparison cards after CSPM vs CNAPP.
    ("cspm-vs-cwpp",               "split-panel",     "#fbbf24", "Posture"),
    ("cnapp-vs-xdr",               "crosshair",       "#f472b6", "XDR"),

    # Deck covers for pages with no hero illustration and no topics.html
    # card (EXTRA_PAGES in tools/build_topic_decks.py). "careers", above, is
    # one more.
    ("how-csoh-org-is-secured",    "shield-keyhole",  "#4ade80", "This site"),
    ("breach-lessons",             "links",           "#fb7185", "Lessons"),
    ("breach-year-in-review",      "scroll",          "#fb923c", "Year in review"),

    # cloud-security-careers.html: the role cards, in page order. Accents
    # differ from each card's neighbours in the two-column grid.
    ("cloud-security-engineer", "shield-keyhole", "#38bdf8", "Generalist"),
    ("cloud-security-detection-engineer", "crosshair", "#f472b6", "Detection"),
    ("cloud-security-soc-analyst", "eye", "#34d399", "Triage"),
    ("cloud-security-ai-security-engineer", "chip", "#c084fc", "AI"),
    ("cloud-security-leader", "compass", "#38bdf8", "Leadership"),
    ("cloud-security-incident-responder", "alert", "#facc15", "Response"),
    ("cloud-security-penetration-tester", "terminal", "#7dd37d", "Offense"),
    ("cloud-security-cnapp-analyst", "panels", "#22d3ee", "Posture"),
    ("cloud-security-iam-architect", "key", "#a78bfa", "Identity"),
    ("cloud-security-appsec-engineer", "code", "#fb7185", "AppSec"),
    ("cloud-security-grc-engineer", "scales", "#fbbf24", "GRC"),
    ("cloud-security-platform-engineer", "blocks", "#2dd4bf", "Platform"),
    ("cloud-security-architect", "blueprint", "#818cf8", "Architect"),
    ("cloud-security-sales-engineer", "briefcase", "#ff9d2e", "Pre-sales"),
    ("cloud-security-customer-success-engineer", "users", "#4ade80", "Post-sale"),
]




def main() -> int:
    parser = argparse.ArgumentParser(description="Generate compact-card thumbnails.")
    parser.add_argument("--slugs", nargs="*",
                        help="Subset of slugs to regenerate (default: all)")
    parser.add_argument("--list", action="store_true",
                        help="Print the slug/icon/accent table and exit")
    args = parser.parse_args()

    if args.list:
        for slug, icon, accent, label in THUMBS:
            print(f"{slug:26} {icon:16} {accent}  {label}")
        return 0

    if not TEMPLATE_PATH.exists():
        print(f"missing template: {TEMPLATE_PATH}", file=sys.stderr)
        return 1

    targets = THUMBS
    if args.slugs:
        targets = [t for t in THUMBS if t[0] in args.slugs]
        missing = set(args.slugs) - {t[0] for t in targets}
        if missing:
            print(f"unknown slug(s): {', '.join(sorted(missing))}", file=sys.stderr)
            return 1

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Install playwright: pip install playwright && playwright install chromium\n"
              "On this machine Playwright lives under /usr/bin/python3.",
              file=sys.stderr)
        return 2

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    port = find_free_port()
    server = serve_repo(port)
    template_url = f"http://127.0.0.1:{port}/tools/og/thumb-template.html"
    w, h = THUMB_VIEWPORT["width"], THUMB_VIEWPORT["height"]
    print(f"🎨 Generating {len(targets)} thumbnails at {w * SCALE}x{h * SCALE}...\n")

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            context = browser.new_context(
                viewport=THUMB_VIEWPORT,
                device_scale_factor=SCALE,
            )
            page = context.new_page()

            for slug, icon, accent, label in targets:
                params = urllib.parse.urlencode(
                    {"icon": icon, "accent": accent, "label": label})
                page.goto(f"{template_url}?{params}", wait_until="networkidle")
                page.wait_for_timeout(90)

                out_path = OUT_DIR / f"{slug}.jpg"
                page.screenshot(
                    path=str(out_path),
                    type="jpeg",
                    quality=90,
                    full_page=False,
                    clip={"x": 0, "y": 0, "width": w, "height": h},
                )
                kb = out_path.stat().st_size / 1024
                print(f"  ✓ img/thumbs/{slug}.jpg  ({icon}, {accent}, {kb:.0f} KB)")
        finally:
            browser.close()

    server.shutdown()
    print(f"\nGenerated {len(targets)} thumbnails in {OUT_DIR.relative_to(REPO_ROOT)}/.")
    print("Next: python3 tools/generate_webp.py img/thumbs && python3 update_sri.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
