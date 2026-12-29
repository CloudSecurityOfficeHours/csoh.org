"""Runs the editor's tests: every function named test_* in the test modules.

The repo has no test runner; its tools prove themselves with --self-test.
This is the same idea for a package: plain functions that raise
AssertionError, run in order, with a non-zero exit on any failure. A run
that finds no tests fails too, because "0 failures" from an empty run reads
as a pass.

    python3 tools/edit_site.py --self-test            # every test in MODULES
    python3 tools/edit_site.py --self-test srcmap     # names holding "srcmap"
    python3 tools/edit_site.py --self-test --browser  # test_browser as well

A test's name is "<module>.<function>", so a filter can pick a whole module
or one test. test_browser drives Chromium through Playwright. A module that
sets SKIP_REASON (test_browser does when Playwright is not installed) is
skipped and says why.
"""

from __future__ import annotations

import importlib
import traceback

MODULES = ["test_srcmap", "test_locks", "test_gates", "test_gitflow", "test_server"]
BROWSER_MODULES = ["test_browser"]


def run(name_filter: str | None, browser: bool) -> int:
    ran = failed = 0
    for mod_name in MODULES + (BROWSER_MODULES if browser else []):
        full = f"site_editor.{mod_name}"
        try:
            mod = importlib.import_module(full)
        except ModuleNotFoundError as e:
            if e.name == full:
                continue  # a listed test module this checkout does not have
            raise
        skip = getattr(mod, "SKIP_REASON", None)
        if skip:
            print(f"SKIP {mod_name}: {skip}")
            continue
        for name, fn in vars(mod).items():
            if not name.startswith("test_") or not callable(fn):
                continue
            if name_filter and name_filter not in f"{mod_name}.{name}":
                continue
            ran += 1
            try:
                fn()
                print(f"ok   {mod_name}.{name}")
            except Exception as e:  # a test may fail by any exception, and each must be reported
                failed += 1
                last = traceback.extract_tb(e.__traceback__)[-1]
                print(f"FAIL {mod_name}.{name}: {type(e).__name__}: {e} ({last.filename.rsplit('/', 1)[-1]}:{last.lineno})")
        teardown = getattr(mod, "teardown_module", None)
        if teardown:
            teardown()
    if not ran:
        print("No tests ran. Refusing to report a pass on nothing.")
        return 1
    print(f"{ran - failed} of {ran} passed.")
    return 1 if failed else 0
