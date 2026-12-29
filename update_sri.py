#!/usr/bin/env python3
"""Update SRI (Subresource Integrity) hashes in HTML files.

SRI is the browser check behind an integrity="sha384-..." attribute: the
browser hashes the script or stylesheet it downloaded and refuses the file
when the hash differs from the one in the page.

Calculates SHA-384 SRI hashes for the shared JS/CSS assets listed in ASSETS
below and stamps the integrity attribute on every HTML file (rglob, all
subdirectories). It also appends a ?v=<hash> cache-busting query to each asset
URL and strips any stale crossorigin attribute.

The ?v= key is not cosmetic: nginx.conf serves every *.css / *.js with
`expires 1y; Cache-Control: public, immutable`, so an asset referenced without
one is pinned in browser caches for a year and edits to it never reach
returning visitors. Any shared asset a page links to belongs in ASSETS.

Run it with no options after editing an asset:

    python3 update_sri.py

It reads the assets and rewrites the pages in place, and a second run changes
nothing. Until it runs, a local preview drops the edited file, because the
pages still carry the hash of the previous copy.

Who else runs it: deploy.yml (in its build job and again in the job that
builds the GCP image), deploy-qa.yml and pr-preview.yml each stamp their own
checkout before they build, so the pages they publish match the assets beside
them. Housekeeping (site-update-deploy.yml) runs it after a push to main and
commits the result. check-mobile-layout.yml stamps its checkout before it
renders pages.

A new asset needs a line in ASSETS and an entry in the `paths:` filters of
deploy.yml and site-update-deploy.yml. tools/UPDATE_SRI_README.md explains
the rest.
"""

import argparse
import hashlib
import base64
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple


# Shared assets to stamp, as (repo-relative path, tag name, URL attribute).
# The served URL is the path with a leading slash; the SRI/cache-bust keys
# are the bare filename.
ASSETS: List[Tuple[str, str, str]] = [
    ('style.css', 'link', 'href'),
    ('main.js', 'script', 'src'),
    # Deferred, in <head>, ahead of every other script. It turns the analytics
    # counter off for a visitor who sends Do Not Track or Global Privacy
    # Control, and it stamps data-theme from localStorage so a visitor
    # whose stored theme differs from their OS preference gets the right one
    # before the toggle is interactive. Deferred to avoid blocking the parser;
    # the CSS media-query default handles the no-preference case without JS,
    # so the only visible effect of deferring is a brief flash for the minority
    # of users who have manually set a theme that differs from their OS setting.
    ('theme.js', 'script', 'src'),
    ('chat-resources.js', 'script', 'src'),
    ('breach-timeline.css', 'link', 'href'),
    ('meetings.js', 'script', 'src'),
    ('glossary.js', 'script', 'src'),
    # The card finder (search field + index above a page's cards) on
    # breach-kill-chain-decks.html and breach-timeline.html.
    ('card-finder.js', 'script', 'src'),
    # "Find on this page": in the contents box of the long guides that
    # tools/sync_page_finder.py lists, and above the chain on every page in
    # breaches/.
    ('page-finder.js', 'script', 'src'),
    ('404.js', 'script', 'src'),
    # resources.html hub: cross-category search, and forwarding of a
    # /resources.html#card-<slug> deep link to the category page that holds
    # the card.
    ('resources-hub.js', 'script', 'src'),
    # Rules that apply only when JavaScript is off. Referenced from a
    # <noscript> link rather than an inline block, because CSP drops
    # inline <style>. See the file's own header.
    ('noscript.css', 'link', 'href'),
    # countdown.html: stand-alone session countdown (its own styles and clock logic).
    ('countdown.css', 'link', 'href'),
    ('countdown.js', 'script', 'src'),
    # /search.html's UI + lazy-loaded MiniSearch initializer.
    ('search.css', 'link', 'href'),
    ('search-init.js', 'script', 'src'),
    # GoatCounter's analytics loader, vendored from https://gc.zgo.at/count.js
    # and served first-party (/vendor/) so the strict CSP (script-src 'self')
    # needs no remote script origin. Our copy carries local privacy patches,
    # listed in vendor/README.md. To pick up an upstream update, re-vendor the
    # file, re-apply those patches, and rerun this script.
    #
    # vendor/minisearch-7.1.2.min.js is not listed on purpose: its version is
    # in its filename, so it needs no ?v= key, and search.html carries its
    # integrity value by hand.
    ('vendor/goatcounter-count.js', 'script', 'src'),
]


def upsert_attr(tag: str, attr: str, value: str) -> str:
    """Set or replace an HTML attribute on a single tag string."""
    attr_pattern = re.compile(rf'(\s{re.escape(attr)}\s*=\s*)(["\']).*?\2', re.IGNORECASE)
    if attr_pattern.search(tag):
        return attr_pattern.sub(rf'\1"{value}"', tag, count=1)

    closing = re.search(r'\s*/?>\s*$', tag)
    if not closing:
        return tag

    insert_at = closing.start()
    return f'{tag[:insert_at]} {attr}="{value}"{tag[insert_at:]}'


def remove_attr(tag: str, attr: str) -> str:
    """Remove an HTML attribute from a single tag string."""
    attr_pattern = re.compile(rf'\s{re.escape(attr)}\s*=\s*(["\']).*?\1', re.IGNORECASE)
    return attr_pattern.sub('', tag)


def calculate_sri_hash(file_path: Path) -> str:
    """Calculate SHA-384 SRI hash for a file.

    Args:
        file_path: Path to the file to hash

    Returns:
        SRI hash in the format: sha384-{base64_hash}
    """
    sha384 = hashlib.sha384()
    with open(file_path, 'rb') as f:
        sha384.update(f.read())

    hash_bytes = sha384.digest()
    hash_b64 = base64.b64encode(hash_bytes).decode('ascii')
    return f"sha384-{hash_b64}"


def calculate_cache_bust(file_path: Path) -> str:
    """Calculate a short hash for cache-busting query param.

    Returns:
        First 8 hex characters of the file's SHA-256 hash.
    """
    sha256 = hashlib.sha256()
    with open(file_path, 'rb') as f:
        sha256.update(f.read())
    return sha256.hexdigest()[:8]


def update_html_file(html_path: Path, hashes: Dict[str, str],
                     cache_busts: Dict[str, str]) -> bool:
    """Update SRI hashes and cache-bust params in an HTML file.

    Args:
        html_path: Path to the HTML file
        hashes: Dictionary mapping file names to their SRI hashes
        cache_busts: Dictionary mapping file names to cache-bust strings

    Returns:
        True if file was modified, False otherwise
    """
    with open(html_path, 'r', encoding='utf-8') as f:
        content = f.read()

    original_content = content

    for rel_path, tag, attr in ASSETS:
        name = rel_path.rsplit('/', 1)[-1]
        if name not in hashes:
            continue

        # Match the asset however it is referenced today: bare, ./-relative,
        # or absolute, with or without an existing ?v= key.
        ref = r'(?:\.?/)?' + re.escape(rel_path)
        tag_pattern = re.compile(
            rf'<{tag}\b[^>]*\b{attr}=(["\']){ref}(?:\?[^"\']*)?(\1)[^>]*>',
            re.IGNORECASE,
        )
        url = '/' + rel_path

        def replace(match: re.Match, name=name, attr=attr, ref=ref, url=url) -> str:
            tag_str = match.group(0)
            tag_str = re.sub(
                rf'({attr}=["\']){ref}(?:\?[^"\']*)?(["\'])',
                rf'\g<1>{url}?v={cache_busts[name]}\2',
                tag_str,
                flags=re.IGNORECASE,
            )
            tag_str = upsert_attr(tag_str, 'integrity', hashes[name])
            tag_str = remove_attr(tag_str, 'crossorigin')
            return tag_str

        content = tag_pattern.sub(replace, content)

    if content != original_content:
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return True

    return False


def main():
    # This tool takes no options. Parsing anyway makes --help print what it
    # does instead of doing it, and turns a mistyped flag into an error.
    argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    ).parse_args()
    repo_root = Path(__file__).parent

    files_to_hash = {
        rel_path.rsplit('/', 1)[-1]: repo_root / rel_path
        for rel_path, _tag, _attr in ASSETS
    }

    print("Calculating SRI hashes...")
    hashes = {}
    cache_busts = {}
    missing_files = []

    for name, path in files_to_hash.items():
        if not path.exists():
            missing_files.append(str(path))
            continue

        sri_hash = calculate_sri_hash(path)
        hashes[name] = sri_hash
        cache_busts[name] = calculate_cache_bust(path)
        print(f"  {name}: {sri_hash} (v={cache_busts[name]})")

    if missing_files:
        print(f"Error: Required files not found: {', '.join(missing_files)}", file=sys.stderr)
        return 1

    # rglob descends into everything under the repo root, and that root can
    # also hold .claude/worktrees/, where each concurrent session keeps a full
    # checkout of the site. Stamping those would be wrong twice over: it
    # dirties a tree someone else is working in, and the integrity value
    # would come from this checkout's assets, not theirs. Nothing would
    # error; the run would only report a larger file count.
    #
    # Each worktree carries its own copy of this script and stamps itself,
    # so skipping them loses nothing. .venv and node_modules are here for the
    # same reason: not ours to rewrite.
    skip_dirs = {'.claude', '.venv', 'node_modules', '.git', 'dist'}
    html_files = [
        f for f in repo_root.rglob('*.html')
        if not skip_dirs.intersection(f.relative_to(repo_root).parts[:-1])
    ]

    if not html_files:
        print("Warning: No HTML files found", file=sys.stderr)
        return 0

    print(f"\nUpdating {len(html_files)} HTML files...")
    modified_count = 0
    for html_path in sorted(html_files):
        if update_html_file(html_path, hashes, cache_busts):
            print(f"  ✓ Updated: {html_path.name}")
            modified_count += 1
        else:
            print(f"  - Unchanged: {html_path.name}")

    print(f"\n✓ Done! Modified {modified_count} of {len(html_files)} files.")
    return 0


if __name__ == '__main__':
    sys.exit(main())
