#!/usr/bin/env python3
"""Wrap <img> tags in <picture> with a WebP <source> for transparent WebP delivery.

An origin is one of the places Cloudflare fetches the site from. Our
object-storage origins (S3, Azure Blob) can't do Accept-based content
negotiation (choosing a format from the browser's Accept header), so we can't
transparently swap a .jpg for its .webp at the edge on Cloudflare's free
plan. Instead we serve WebP the origin-agnostic way: a
<picture><source type="image/webp"> in the HTML. WebP-capable browsers fetch the
~30% smaller .webp; everything else falls back to the original <img>.

Eligibility for wrapping:
  - <img> src is a local .jpg/.jpeg/.png (skips data:, http(s):, protocol-rel,
    SVG, and anything with a query string),
  - a .webp sibling already exists on disk (run tools/generate_webp.py first),
  - the <img> is NOT already inside a <picture> (idempotent - re-runs are safe).

The <source srcset> reuses the img's exact src path with the extension swapped,
so it resolves from the same location (absolute "/img/..", page-relative
"img/..", or "../banner.png").

Pair this with `picture { display: contents }` in style.css so the wrapper is
layout-neutral (the <img> keeps behaving as the flex/grid child it was).

Usage:
    python3 tools/wrap_img_webp.py --dry-run          # report only, change nothing
    python3 tools/wrap_img_webp.py                    # every page on the site
    python3 tools/wrap_img_webp.py news.html faq.html # specific files

File arguments are paths from the repo root. With none, it reads every page
tools/site_pages.py returns. It rewrites pages in place and ends by listing
the most-referenced local images it left bare because they have no .webp
sibling.

When it runs: housekeeping (site-update-deploy.yml, the workflow that tidies
up after a push to main) runs it over the card pages it captures preview
images for (its "Wrap previews" step names them), after generate_webp.py has
made siblings for the new images. Anywhere else, run it by hand after
generate_webp.py.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_pages import site_pages  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent

IMG_RE = re.compile(r"<img\b[^>]*>", re.DOTALL | re.IGNORECASE)
PICTURE_RE = re.compile(r"<picture\b.*?</picture>", re.DOTALL | re.IGNORECASE)
SRC_RE = re.compile(r'\bsrc\s*=\s*"([^"]+)"', re.IGNORECASE)
LOCAL_IMG_EXT_RE = re.compile(r"^(?P<base>.+)\.(?P<ext>jpe?g|png)$", re.IGNORECASE)


def webp_for(src: str, html_path: Path) -> str | None:
    """If `src` is a local raster image whose .webp sibling exists on disk,
    return the .webp src string to use in the <source>; else None."""
    if src.startswith(("http://", "https://", "//", "data:", "#")):
        return None
    m = LOCAL_IMG_EXT_RE.match(src)
    if not m:
        return None  # not .jpg/.jpeg/.png, or has a query string/fragment
    webp_src = m.group("base") + ".webp"

    if src.startswith("/"):
        fs = REPO_ROOT / src.lstrip("/")
    else:
        fs = html_path.parent / src
    webp_fs = (fs.parent / (fs.stem + ".webp")).resolve()
    return webp_src if webp_fs.is_file() else None


# Wrap the eligible <img> tags on one page. Returns how many were wrapped
# and a count, per src, of local raster images skipped for lack of a .webp.
def process(path: Path, dry_run: bool) -> tuple[int, Counter]:
    s = path.read_text(encoding="utf-8")
    picture_spans = [(m.start(), m.end()) for m in PICTURE_RE.finditer(s)]
    wrapped = 0
    skipped_no_webp: Counter = Counter()

    def in_existing_picture(pos: int) -> bool:
        return any(a <= pos < b for a, b in picture_spans)

    def replace(m: re.Match) -> str:
        nonlocal wrapped
        tag = m.group(0)
        if in_existing_picture(m.start()):
            return tag
        sm = SRC_RE.search(tag)
        if not sm:
            return tag
        src = sm.group(1)
        webp_src = webp_for(src, path)
        if not webp_src:
            # Report a local raster with no .webp sibling. A remote image
            # (a YouTube thumbnail, say) has no sibling to generate, so it
            # is not something this report can ask anyone to fix.
            remote = src.startswith(("http://", "https://", "//", "data:"))
            if not remote and LOCAL_IMG_EXT_RE.match(src):
                skipped_no_webp[src] += 1
            return tag
        wrapped += 1
        return f'<picture><source srcset="{webp_src}" type="image/webp">{tag}</picture>'

    new = IMG_RE.sub(replace, s)
    if not dry_run and new != s:
        path.write_text(new, encoding="utf-8")
    return wrapped, skipped_no_webp


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*", help="specific HTML files (default: all source HTML)")
    ap.add_argument("--dry-run", action="store_true", help="report only; write nothing")
    args = ap.parse_args()

    if args.files:
        paths = [REPO_ROOT / p for p in args.files]
    else:
        paths = site_pages()

    total, files_changed = 0, 0
    all_skipped: Counter = Counter()
    for p in sorted(paths):
        if not p.exists():
            print(f"  - skip (missing): {p}")
            continue
        wrapped, skipped = process(p, args.dry_run)
        all_skipped.update(skipped)
        if wrapped:
            files_changed += 1
            total += wrapped
            print(f"  {'would wrap' if args.dry_run else '✓'} {p.relative_to(REPO_ROOT)}: {wrapped}")

    verb = "Would wrap" if args.dry_run else "Wrapped"
    print(f"\n{verb} {total} <img> across {files_changed} file(s).")
    if all_skipped:
        print(f"\nLocal images with NO .webp sibling (skipped, {sum(all_skipped.values())} refs):")
        for src, n in all_skipped.most_common(20):
            print(f"  {n:4}  {src}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
