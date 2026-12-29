#!/usr/bin/env python3
"""Edit the site's text in a browser, on this machine.

Starts a small web server on 127.0.0.1 that shows the site from a git
worktree (a second checkout of this repository, in its own folder beside
the main one). An Edit button on every page lets you click a piece of text
and change it. Save writes the change into the page file. Push opens one
pull request holding everything saved since the last one. Ctrl+C stops the
server; saved edits stay in the worktree.

    python3 tools/edit_site.py               # edit in the csoh-edits worktree
    python3 tools/edit_site.py --here        # edit the checkout you are in
    python3 tools/edit_site.py --self-test   # run the planted cases
    python3 tools/edit_site.py --self-test srcmap --browser

This file only reads the command line. `--self-test` goes to
tools/site_editor/selftest.py and everything else to
tools/site_editor/server.py. tools/EDIT_SITE_README.md is the guide.
"""

from __future__ import annotations

import argparse
import sys


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--self-test", nargs="?", const="", default=None, metavar="FILTER",
                    help="run the tests whose module.name contains FILTER (all when omitted)")
    ap.add_argument("--browser", action="store_true", help="with --self-test: also run the Playwright tests")
    ap.add_argument("--here", action="store_true", help="edit the checkout this command runs in")
    ap.add_argument("--worktree", metavar="PATH", help="where the edit worktree lives (default: ../csoh-edits)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-open", action="store_true", help="do not open a browser window")
    args = ap.parse_args()

    if args.self_test is not None:
        from site_editor import selftest
        return selftest.run(args.self_test or None, args.browser)

    from site_editor import server
    return server.main(args)


if __name__ == "__main__":
    sys.exit(main())
