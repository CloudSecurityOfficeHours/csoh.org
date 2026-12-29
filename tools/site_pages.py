#!/usr/bin/env python3
"""The one list of the site's HTML pages, for tools that read every page.

A gate that keeps its own list of page directories passes a new directory
without reading it, and "0 problems" from a directory that was never opened
looks the same as a clean one. Tools that mean "every page" import
site_pages() instead, so a new directory is covered the day it appears.

A page is any .html file in the repo, tracked or newly created, except:

  - files git ignores (other worktrees under .claude/, build output), and
  - tools/, whose .html files are image templates rendered locally and never
    served.

Run it to see the list:

    python3 tools/site_pages.py            # one path per line
    python3 tools/site_pages.py --dirs     # page count per directory

It reads the file list from git and changes nothing. To see which tools use
it:

    grep -l site_pages tools/*.py

A tool that reads pages and is not in that output keeps its own list of
pages or directories, and a new page directory has to be added to it by hand
("A new page subdirectory has to be registered in several places" in
CLAUDE.md names them).
"""

from __future__ import annotations

import subprocess
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

# Directories whose .html files are not pages of the site.
NOT_PAGES = ("tools/",)


def site_pages() -> list[Path]:
    """Every page of the site as an absolute path, sorted.

    Asks git for tracked files plus untracked ones it does not ignore, so a
    page that exists but is not committed yet is still checked, and the full
    site copies in nested worktrees are not.
    """
    out = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "*.html"],
        cwd=REPO, capture_output=True, text=True, check=True,
    ).stdout
    rels = sorted({r for r in out.split("\0") if r and not r.startswith(NOT_PAGES)})
    # A file deleted from disk but not yet from the index is still listed.
    pages = [REPO / r for r in rels if (REPO / r).is_file()]
    if not pages:
        raise SystemExit("ERROR: site_pages() found no pages; refusing to report on nothing")
    return pages


if __name__ == "__main__":
    pages = site_pages()
    if sys.argv[1:] == ["--dirs"]:
        counts = Counter(p.parent.relative_to(REPO).as_posix() for p in pages)
        for d, n in sorted(counts.items()):
            print(f"{n:5d}  {'(root)' if d == '.' else d + '/'}")
        print(f"{len(pages):5d}  total")
    else:
        for p in pages:
            print(p.relative_to(REPO).as_posix())
