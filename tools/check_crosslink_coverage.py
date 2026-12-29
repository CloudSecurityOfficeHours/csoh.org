#!/usr/bin/env python3
"""Fail if a root-level page is neither cross-linked nor deliberately excluded.

`crosslink_pages.py` turns the first mention of each glossary term on a page
into a link to its glossary entry. For pages at the repo root it works from an
opt-in `TARGET_PAGES` list. Nothing errors when a page is missing from it (the
page is never visited), so a new page ships with zero glossary cross-links
and nothing anywhere reports it.

This check closes the loop: every `*.html` at the repo root must appear in
either `TARGET_PAGES` or `DELIBERATELY_UNLINKED`. Adding a page to the second
list is a one-line decision with a reason; forgetting both is an error. A
name in either list with no file at the repo root fails too, so the lists
cannot go stale.

Pages in subdirectories are outside this check. `crosslink_pages.py` finds
them by the glob patterns in `SUBDIR_PATTERNS`, and a directory that is not
listed there is not cross-linked and not reported here.

    python3 tools/check_crosslink_coverage.py

It imports both lists from `crosslink_pages.py`, lists the repo root, and
writes nothing. Exits non-zero and names the unaccounted-for pages.

Who runs it: validate-html.yml, on every run, because dropping a name from
`TARGET_PAGES` breaks it with no HTML in the change.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from crosslink_pages import (  # noqa: E402
    DELIBERATELY_UNLINKED,
    TARGET_PAGES,
)

REPO = Path(__file__).resolve().parent.parent


def main() -> int:
    accounted = set(TARGET_PAGES) | set(DELIBERATELY_UNLINKED)
    root_pages = {p.name for p in REPO.glob("*.html")}

    unaccounted = sorted(root_pages - accounted)
    stale = sorted(accounted - root_pages)

    if stale:
        print("Listed but no longer present at the repo root:", file=sys.stderr)
        for name in stale:
            print(f"  {name}", file=sys.stderr)

    if unaccounted:
        print(
            f"\n{len(unaccounted)} root page(s) in neither TARGET_PAGES nor "
            "DELIBERATELY_UNLINKED in tools/crosslink_pages.py:",
            file=sys.stderr,
        )
        for name in unaccounted:
            print(f"  {name}", file=sys.stderr)
        print(
            "\nAdd each to TARGET_PAGES to cross-link it, or to "
            "DELIBERATELY_UNLINKED with a reason if it should stay unlinked.",
            file=sys.stderr,
        )

    if unaccounted or stale:
        return 1

    print(
        f"OK: all {len(root_pages)} root pages accounted for "
        f"({len(TARGET_PAGES)} cross-linked, "
        f"{len(DELIBERATELY_UNLINKED)} deliberately unlinked)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
