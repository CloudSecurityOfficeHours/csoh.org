#!/usr/bin/env python3
"""Rebuild meeting recaps from their source files.

A recap that is still under review has one Markdown file,
meetings/src/YYYY-MM-DD.md, written by `add_meeting.py --write-source`. It is
the place to change the recap's headline, tags and text. This tool renders
everything generated from it: the recap page, its card on meetings.html,
recaps.xml, the meetings search index, the topic links on the page, the
"From the Friday sessions" blocks on topic pages, the counts and the
glossary usage lists.

    python3 tools/rebuild_recaps.py                 # every recap under review
    python3 tools/rebuild_recaps.py 2026-12-25      # the recaps named
    python3 tools/rebuild_recaps.py --og            # and their social cards

A recap is under review while its page is absent from the base ref
(origin/main). Once the page has merged, the page is the text of record: it
collects hand edits, topic links and recording links that a rebuild from an
old source would undo. So a rebuild with no dates leaves merged recaps alone,
and --prune deletes their source files.

The other modes serve the workflows (see REBUILD_RECAPS_README.md):

    --downstream PAGE...   run only the steps that follow add_meeting.py
    --carry-over REF       copy the sources of unpublished recaps from REF
    --prune                delete the sources of merged recaps
    --edit-links           print a Markdown link to edit each source
    --list-pages           print the page path of each recap under review
    --self-test            run the planted cases; touches nothing in the repo
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import add_meeting  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BASE = "origin/main"
DEFAULT_BRANCH = "publish-meeting-recaps"


SOURCE_NAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})\.md$")
PAGE_RE = re.compile(r"^meetings/(\d{4}-\d{2}-\d{2})\.html$")
REPO_SLUG_RE = re.compile(r"^[\w.-]+/[\w.-]+$")
BRANCH_RE = re.compile(r"^[\w.-]+(?:/[\w.-]+)*$")
# The page <title> is "<headline> - CSOH Recap" inside a 65-character budget;
# add_meeting.py cuts a longer headline at a word boundary.
TITLE_HEADLINE_BUDGET = 52

# What follows add_meeting.py, in the order the steps depend on each other:
# the search index is rebuilt from the rendered pages before the two
# injectors, which score against it, and the glossary usage lists are read
# last, after every step that rewrites a page.
DOWNSTREAM = [
    ("tools/build_meetings_search_index.py", False),
    ("tools/inject_meeting_topic_links.py", True),
    ("tools/inject_session_blocks.py", False),
    ("tools/sync_counts.py", False),
    ("tools/sync_glossary_usage.py", False),
]
OG_STEP = ("tools/generate_meeting_og_images.py", True)


def _is_date(text: str) -> bool:
    try:
        return dt.date.fromisoformat(text).isoformat() == text
    except ValueError:
        return False


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True)


def _require_ref(repo: Path, ref: str) -> None:
    """A ref that does not resolve would make every recap look unmerged."""
    if _git(repo, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}").returncode != 0:
        raise ValueError(f"the git ref {ref!r} does not exist here; fetch it, or name another with --base")


def source_dir(repo: Path) -> Path:
    return repo / "meetings" / "src"


def source_dates(repo: Path) -> list[str]:
    """Dates that have a source file. A file counts only when its name is a
    real date and it is a regular file."""
    directory = source_dir(repo)
    if not directory.is_dir():
        return []
    dates = []
    for path in directory.iterdir():
        m = SOURCE_NAME_RE.match(path.name)
        if m and _is_date(m.group(1)) and path.is_file() and not path.is_symlink():
            dates.append(m.group(1))
    return sorted(dates)


def on_base(repo: Path, base: str, iso: str) -> bool:
    return _git(repo, "cat-file", "-e", f"{base}:meetings/{iso}.html").returncode == 0


def under_review(repo: Path, base: str) -> list[str]:
    """Sources whose recap page has not merged into the base ref."""
    _require_ref(repo, base)
    return [iso for iso in source_dates(repo) if not on_base(repo, base, iso)]


def list_pages(repo: Path, base: str) -> list[str]:
    return [f"meetings/{iso}.html" for iso in under_review(repo, base)]


def edit_links(repo: Path, base: str, slug: str, branch: str) -> list[str]:
    """One Markdown bullet per recap under review, linking to GitHub's editor
    for its source on the pull request branch. The line is built from the
    date alone, so nothing from a recap's text reaches the pull request."""
    if not REPO_SLUG_RE.match(slug):
        raise ValueError(f"{slug!r} is not an owner/name repository")
    if not BRANCH_RE.match(branch):
        raise ValueError(f"{branch!r} is not a branch name this tool will link to")
    return [
        f"- [Edit the {iso} recap](https://github.com/{slug}/edit/{branch}/meetings/src/{iso}.md)"
        for iso in under_review(repo, base)
    ]


def carry_over(repo: Path, ref: str) -> list[str]:
    """Copy the sources of unpublished recaps from another branch.

    The weekly run starts from the base branch. A pull request left open
    from an earlier run may hold sources a reviewer has edited; copying them
    in lets the run publish the edited text instead of fetching Zoom's again.
    A recap this checkout already publishes is skipped, and so is a source
    already here."""
    listing = _git(repo, "ls-tree", "--name-only", f"{ref}:meetings/src")
    if listing.returncode != 0:
        return []
    copied = []
    for name in listing.stdout.decode("utf-8", "replace").splitlines():
        m = SOURCE_NAME_RE.match(name)
        if not m or not _is_date(m.group(1)):
            continue
        iso = m.group(1)
        target = source_dir(repo) / f"{iso}.md"
        if (repo / "meetings" / f"{iso}.html").exists() or target.exists():
            continue
        blob = _git(repo, "show", f"{ref}:meetings/src/{iso}.md")
        if blob.returncode != 0:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(blob.stdout)
        copied.append(iso)
    return copied


def prune(repo: Path, base: str) -> list[str]:
    """Delete the sources of recaps whose page has merged into the base ref."""
    _require_ref(repo, base)
    removed = []
    for iso in source_dates(repo):
        if on_base(repo, base, iso):
            (source_dir(repo) / f"{iso}.md").unlink()
            removed.append(iso)
    return removed


def validate_sources(repo: Path, dates: list[str]) -> list[tuple[str, str]]:
    """(path, reason) for each source add_meeting.py would refuse. Run over
    every source before anything is written, so a rebuild either renders all
    of them or changes nothing."""
    errors = []
    for iso in dates:
        rel = f"meetings/src/{iso}.md"
        path = repo / rel
        if not path.is_file():
            errors.append((rel, "there is no source file for this date"))
            continue
        try:
            meeting = add_meeting.parse_note(path)
        except ValueError as exc:
            errors.append((rel, str(exc)))
            continue
        if meeting["date"] != iso:
            errors.append((rel, f"the title names {meeting['date']}, but the file is the source for {iso}"))
    return errors


def keep_social_image(repo: Path, iso: str) -> bool:
    """Point a recap's og:image and twitter:image at its own card.

    add_meeting.py renders a recap from the newest page's markup and leaves
    the image tags as it found them, so a re-rendered recap that is not the
    newest names another recap's card. When this recap has a card, name it.
    The picture itself is redrawn only by --og. True when the page changed."""
    card = f"img/og/meetings/{iso}.jpg"
    page = repo / "meetings" / f"{iso}.html"
    if not (repo / card).is_file() or not page.is_file():
        return False
    import generate_meeting_og_images

    return generate_meeting_og_images.update_html_meta(page, card)


def downstream_commands(pages: list[str], og: bool) -> list[list[str]]:
    """Each step as a script path, relative to the repo, and its arguments."""
    steps = DOWNSTREAM + ([OG_STEP] if og else [])
    return [[script, "--pages", *pages] if takes_pages else [script] for script, takes_pages in steps]


def parse_dates(values: list[str]) -> list[str]:
    for value in values:
        if not _is_date(value):
            raise ValueError(f"{value!r} is not a date in YYYY-MM-DD form")
    return sorted(set(values))


def page_dates(pages: list[str]) -> list[str]:
    dates = []
    for page in pages:
        m = PAGE_RE.match(page)
        if not m or not _is_date(m.group(1)):
            raise ValueError(f"{page!r} is not a recap page (meetings/YYYY-MM-DD.html)")
        dates.append(m.group(1))
    return dates


def _annotate(level: str, rel: str, message: str) -> None:
    """A message the Actions run pins to the file; a plain line elsewhere."""
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::{level} file={rel}::{message}")
    else:
        print(f"{level}: {rel}: {message}", file=sys.stderr)


def _run(script_and_args: list[str]) -> int:
    print(f"\n== {' '.join(script_and_args)}", flush=True)
    return subprocess.call([sys.executable, *script_and_args], cwd=REPO_ROOT)


def run_downstream(pages: list[str], og: bool) -> int:
    if not pages:
        print("No recap pages to refresh.")
        return 0
    for command in downstream_commands(pages, og):
        rc = _run(command)
        if rc != 0:
            print(f"error: {command[0]} exited {rc}", file=sys.stderr)
            return rc
    return 0


def rebuild(dates: list[str], og: bool) -> int:
    if not dates:
        print("No recap is under review, so there is nothing to rebuild.")
        return 0
    errors = validate_sources(REPO_ROOT, dates)
    for rel, reason in errors:
        _annotate("error", rel, reason)
    if errors:
        print("Nothing was rebuilt.", file=sys.stderr)
        return 1
    for iso in dates:
        rel = f"meetings/src/{iso}.md"
        raw = (REPO_ROOT / rel).read_text(encoding="utf-8")
        headline, _ = add_meeting.resolve_headline_and_tags(
            add_meeting.parse_note(REPO_ROOT / rel), raw, None, [])
        if len(headline) > TITLE_HEADLINE_BUDGET:
            _annotate("warning", rel,
                      f"the headline is {len(headline)} characters; the page title keeps "
                      f"the first {TITLE_HEADLINE_BUDGET}")
        rc = _run(["tools/add_meeting.py", rel, "--write-source"])
        if rc != 0:
            _annotate("error", rel, f"add_meeting.py exited {rc}")
            return rc
        keep_social_image(REPO_ROOT, iso)
    return run_downstream([f"meetings/{iso}.html" for iso in dates], og)


def run_self_test() -> int:
    """Each mode against a throwaway repository with planted files."""
    import tempfile

    failures = []

    def check(ok: bool, what: str) -> None:
        print(f"  {'ok  ' if ok else 'FAIL'}  {what}")
        if not ok:
            failures.append(what)

    def raises(fn) -> bool:
        try:
            fn()
        except ValueError:
            return True
        return False

    good = "# CSOH {d}\n\nHeadline: A headline\nTags: AI\n\n## Quick recap\n\nReal recap.\n\n## IAM\n\nReal topic.\n"

    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)

        def git(*args: str) -> None:
            subprocess.run(
                ["git", "-c", "user.name=self-test", "-c", "user.email=self-test@example.invalid",
                 "-c", "commit.gpgsign=false", *args],
                cwd=repo, check=True, capture_output=True)

        def put(rel: str, text: str) -> None:
            path = repo / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

        # `base` holds a merged recap and the source it was reviewed from.
        git("init", "-q", "-b", "base")
        put("meetings/2026-01-02.html", "<html>merged</html>")
        put("meetings/src/2026-01-02.md", good.format(d="2026-01-02"))
        git("add", "-A")
        git("commit", "-q", "-m", "base")
        # `pr` adds a recap under review, plus files that are not sources.
        git("checkout", "-q", "-b", "pr")
        put("meetings/2026-01-09.html", "<html>under review</html>")
        put("meetings/src/2026-01-09.md", good.format(d="2026-01-09"))
        put("meetings/src/notes.md", "not a recap")
        put("meetings/src/2026-13-45.md", "not a date")
        put("meetings/src/2026-01-16.md.bak", "not a source name")
        git("add", "-A")
        git("commit", "-q", "-m", "pr")

        check(source_dates(repo) == ["2026-01-02", "2026-01-09"],
              "sources: only files named for a real date count")
        check(under_review(repo, "base") == ["2026-01-09"],
              "under review: the recap whose page is not on the base ref")
        check(raises(lambda: under_review(repo, "no-such-ref")),
              "under review: a base ref that does not exist is an error, not 'nothing merged'")
        check(list_pages(repo, "base") == ["meetings/2026-01-09.html"],
              "list pages: the page of each recap under review")
        check(edit_links(repo, "base", "o/r", "publish-meeting-recaps") == [
            "- [Edit the 2026-01-09 recap]"
            "(https://github.com/o/r/edit/publish-meeting-recaps/meetings/src/2026-01-09.md)"],
            "edit links: one link per recap under review, to its source on the branch")
        check(raises(lambda: edit_links(repo, "base", "o/r) [x](http://evil.example", "b")),
              "edit links: a repository name that is not owner/name is refused")

        check(validate_sources(repo, ["2026-01-09"]) == [],
              "control: a well-formed source has no errors")
        put("meetings/src/2026-01-09.md", good.format(d="2026-01-09").replace("## Quick recap", "## Recap"))
        errors = validate_sources(repo, ["2026-01-09"])
        check(len(errors) == 1 and errors[0][0] == "meetings/src/2026-01-09.md" and "Quick recap" in errors[0][1],
              "validate: a source with no Quick recap section is named with the reason")
        put("meetings/src/2026-01-09.md", good.format(d="2026-01-08"))
        errors = validate_sources(repo, ["2026-01-09"])
        check(len(errors) == 1 and "2026-01-08" in errors[0][1],
              "validate: a source whose title names another date is refused")
        check(len(validate_sources(repo, ["2026-01-23"])) == 1,
              "validate: a date with no source file is an error")
        git("checkout", "-q", "--", "meetings/src/2026-01-09.md")

        check(prune(repo, "base") == ["2026-01-02"] and not (repo / "meetings/src/2026-01-02.md").exists(),
              "prune: the source of a merged recap is deleted")
        check((repo / "meetings/src/2026-01-09.md").exists() and (repo / "meetings/src/notes.md").exists(),
              "control: prune keeps the source under review and files that are not sources")
        check(prune(repo, "base") == [], "control: a second prune finds nothing")

        git("checkout", "-q", "--", ".")
        git("checkout", "-q", "base")
        check(carry_over(repo, "pr") == ["2026-01-09"]
              and (repo / "meetings/src/2026-01-09.md").read_text(encoding="utf-8") == good.format(d="2026-01-09"),
              "carry over: the source of an unpublished recap is copied from the other branch")
        check(sorted(p.name for p in (repo / "meetings/src").iterdir()) == ["2026-01-02.md", "2026-01-09.md"],
              "control: carry over leaves out other files and the recap this checkout already publishes")
        put("meetings/src/2026-01-09.md", "local edit")
        check(carry_over(repo, "pr") == []
              and (repo / "meetings/src/2026-01-09.md").read_text(encoding="utf-8") == "local edit",
              "carry over: a source already in the checkout is not overwritten")
        check(carry_over(repo, "no-such-ref") == [],
              "carry over: no such branch means there is nothing to carry")

        # add_meeting.py renders a recap from the newest page's markup, social
        # image included, so a re-rendered recap can name another recap's card.
        head = ('<meta property="og:image" content="https://csoh.org/img/og/meetings/2026-01-02.jpg">\n'
                '<meta name="twitter:image" content="https://csoh.org/img/og/meetings/2026-01-02.jpg">\n')
        put("meetings/2026-01-09.html", head)
        check(not keep_social_image(repo, "2026-01-09")
              and (repo / "meetings/2026-01-09.html").read_text(encoding="utf-8") == head,
              "control: a recap with no card of its own keeps the image it has")
        put("img/og/meetings/2026-01-09.jpg", "jpg")
        check(keep_social_image(repo, "2026-01-09")
              and (repo / "meetings/2026-01-09.html").read_text(encoding="utf-8").count(
                  "https://csoh.org/img/og/meetings/2026-01-09.jpg") == 2,
              "social image: a re-rendered recap points at its own card when it has one")
        check(not keep_social_image(repo, "2026-01-09"), "control: a second pass changes nothing")

    names = [[Path(c[0]).name, *c[1:]] for c in downstream_commands(["meetings/2026-01-09.html"], og=False)]
    check(names == [
        ["build_meetings_search_index.py"],
        ["inject_meeting_topic_links.py", "--pages", "meetings/2026-01-09.html"],
        ["inject_session_blocks.py"],
        ["sync_counts.py"],
        ["sync_glossary_usage.py"],
    ], "downstream: the steps and their order")
    with_og = downstream_commands(["meetings/2026-01-09.html"], og=True)
    check([Path(with_og[-1][0]).name, *with_og[-1][1:]]
          == ["generate_meeting_og_images.py", "--pages", "meetings/2026-01-09.html"] and len(with_og) == 6,
          "downstream: --og adds the social cards last")
    check(all((REPO_ROOT / c[0]).is_file() for c in with_og),
          "downstream: every step names a script that exists")

    check(parse_dates(["2026-01-09", "2026-01-02"]) == ["2026-01-02", "2026-01-09"],
          "dates: arguments are checked and put in order")
    check(raises(lambda: parse_dates(["../../etc/passwd"])) and raises(lambda: parse_dates(["2026-13-45"])),
          "dates: an argument that is not a real date is refused")
    check(raises(lambda: page_dates(["meetings/2026-01-09.html", "index.html"])),
          "pages: a path that is not a recap page is refused")
    check(page_dates(["meetings/2026-01-09.html"]) == ["2026-01-09"],
          "control: a recap page path is accepted")

    print()
    if failures:
        for f in failures:
            print(f"  FAIL: {f}", file=sys.stderr)
        return 1
    print("✓ rebuild_recaps: sources, review state, carry over, prune, edit links, downstream order")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Rebuild meeting recaps from meetings/src/.",
        epilog="With no mode flag, rebuilds the recaps named, or every recap under review.")
    parser.add_argument("dates", nargs="*", metavar="YYYY-MM-DD",
                        help="Recaps to rebuild (default: every recap under review).")
    parser.add_argument("--og", action="store_true",
                        help="Also regenerate the social cards (needs Playwright).")
    parser.add_argument("--base", default=DEFAULT_BASE,
                        help=f"Ref that holds merged recaps (default: {DEFAULT_BASE}).")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--downstream", nargs="*", metavar="PAGE",
                      help="Run only the steps after add_meeting.py, for these recap pages.")
    mode.add_argument("--carry-over", metavar="REF",
                      help="Copy the sources of unpublished recaps from REF.")
    mode.add_argument("--prune", action="store_true",
                      help="Delete the sources of recaps that have merged into the base ref.")
    mode.add_argument("--edit-links", action="store_true",
                      help="Print a Markdown link to edit each source under review.")
    mode.add_argument("--list-pages", action="store_true",
                      help="Print the page path of each recap under review.")
    mode.add_argument("--self-test", action="store_true",
                      help="Run the planted cases and exit; touches nothing in the repo.")
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "CloudSecurityOfficeHours/csoh.org"),
                        help="owner/name for --edit-links (default: $GITHUB_REPOSITORY).")
    parser.add_argument("--branch", default=DEFAULT_BRANCH,
                        help=f"Pull request branch for --edit-links (default: {DEFAULT_BRANCH}).")
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()
    try:
        if args.downstream is not None:
            page_dates(args.downstream)
            return run_downstream(args.downstream, args.og)
        if args.carry_over:
            for iso in carry_over(REPO_ROOT, args.carry_over):
                print(f"carried over meetings/src/{iso}.md from {args.carry_over}")
            return 0
        if args.prune:
            for iso in prune(REPO_ROOT, args.base):
                print(f"removed meetings/src/{iso}.md: its recap has merged")
            return 0
        if args.edit_links:
            print("\n".join(edit_links(REPO_ROOT, args.base, args.repo, args.branch)))
            return 0
        if args.list_pages:
            print("\n".join(list_pages(REPO_ROOT, args.base)))
            return 0
        dates = parse_dates(args.dates) if args.dates else under_review(REPO_ROOT, args.base)
        return rebuild(dates, args.og)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
