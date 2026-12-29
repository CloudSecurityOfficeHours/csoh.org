#!/usr/bin/env python3
"""Keep CI-skip markers out of commit messages built from text someone typed.

GitHub skips every workflow for a push when the head commit's message holds
one of a handful of bracketed markers, anywhere in the message (CLAUDE.md,
"Never put a CI-skip token in a commit message", lists them). Nothing fails
and no run appears: the change sits in the branch unchecked and, on main,
undeployed.

This file is shared code. Other tools import it, and it reads and writes no
file. Who imports it:

  * submit_resource.py, submit_ctf.py and submit_news_source.py build a commit
    subject from a name typed at a prompt. They call ci_skip_problem() and
    turn away a name that holds a marker before it gets there.
  * resource_issue_to_card.py writes a pull request title and body from an
    issue form anyone can file. A merge can copy the title into main's commit
    message, so it calls ci_skip_marker() on both.

The match is wider than GitHub's own (any letter case, any spacing inside the
brackets), because a refused name costs a contributor a retype and a missed
marker costs a silent skip.

Usage:
    from commit_markers import ci_skip_problem, ci_skip_marker
    python3 tools/commit_markers.py --self-test

As a command it has one job, `--self-test`: planted markers that must be
found and ordinary names that must be allowed. The `self-tests` job in
lint.yml runs it on every pull request and every push to main. Started any
other way it prints this text and exits 2.
"""

from __future__ import annotations

import re
import sys

_CI_SKIP = re.compile(
    r"\[\s*(?:skip\s+ci|ci\s+skip|no\s+ci|skip\s+actions|actions\s+skip)\s*\]",
    re.IGNORECASE,
)


def ci_skip_marker(text: str) -> str | None:
    """The CI-skip marker in `text` as it was written, or None."""
    found = _CI_SKIP.search(text or "")
    return found.group(0) if found else None


def ci_skip_problem(text: str, what: str = "name") -> str | None:
    """Why `text` cannot go into a commit message, or None when it can."""
    marker = ci_skip_marker(text)
    if marker is None:
        return None
    return (f'The {what} contains "{marker}". GitHub reads that as an instruction to skip '
            f"every workflow for the commit, so it cannot go into a commit message. "
            f"Leave it out of the {what}.")


def self_test() -> int:
    """Planted cases both ways."""
    failed = 0

    def check(ok: bool, what: str) -> None:
        nonlocal failed
        failed += not ok
        print(f"  {'ok  ' if ok else 'FAIL'} {what}")

    words = [("skip", "ci"), ("ci", "skip"), ("no", "ci"), ("skip", "actions"), ("actions", "skip")]
    for first, second in words:
        marker = f"[{first} {second}]"
        check(ci_skip_marker(f"CloudGoat {marker}") == marker, f"found at the end of a name: {marker}")
        check(ci_skip_marker(f"{marker.upper()} CloudGoat") == marker.upper(), f"found in capitals: {marker.upper()}")
        spaced = f"[ {first}  {second} ]"
        check(ci_skip_marker(f"Cloud {spaced} Goat") == spaced, f"found with extra spacing: {spaced}")
    check(ci_skip_problem("flAWS [skip ci]") is not None and "[skip ci]" in ci_skip_problem("flAWS [skip ci]"),
          "the refusal names the marker it found")
    check("feed name" in ci_skip_problem("News [no ci]", what="feed name"),
          "the refusal names the field it was given")

    for name in ("CloudGoat", "OWASP EKS Goat", "CI/CD Goat", "Skip the CI queue", "No CI needed",
                 "[beta] Kubernetes Goat", "GitHub Actions Goat [2026]", "skip ci", "(skip ci)",
                 "[skipci]", "[skip-ci]", "[skip ci", "skip ci]", "[skip the ci]", "Thunder CTF [archived]", ""):
        check(ci_skip_marker(name) is None and ci_skip_problem(name) is None, f"control, allowed: {name!r}")
    check(ci_skip_marker(None) is None, "control: no text at all is not a marker")

    print("self-test:", "FAILED" if failed else "all cases handled")
    return 1 if failed else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        sys.exit(self_test())
    print(__doc__)
    sys.exit(2)
