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

rebuild-recaps.yml runs it with no arguments when a push to the recap pull
request's branch (publish-meeting-recaps) changes a source file, and commits
what it wrote back to that branch. The tool writes by running add_meeting.py
on each source and then the scripts in DOWNSTREAM. It only reads from git;
the workflow does the commit and the push.

A recap is under review while its page is absent from the base ref
(origin/main, or the ref named with --base). Once the page has merged, the
page is the text of record: it collects hand edits, topic links and recording
links that a rebuild from an old source would undo. So a rebuild with no
dates leaves merged recaps alone, and --prune deletes their source files.

The other modes serve the workflows (see REBUILD_RECAPS_README.md). The
weekly publish-recaps.yml uses --carry-over and --downstream in the job that
reads Zoom, and --take, --review-notes, --prune and --edit-links in the job
that opens the pull request. rebuild-recaps.yml uses --list-pages, and Lint
runs --self-test:

    --downstream PAGE...   run only the steps that follow add_meeting.py
    --carry-over REF       copy the sources of unpublished recaps from REF
    --take DIR             copy in the recaps another job wrote; print the new pages
    --review-notes FILE    print the backfill's review notes; refuse any other text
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


# Whole-site files a new recap changes besides the HTML pages.
TAKE_DATA = ("recaps.xml", "sitemap.xml", "meetings-search-index.json", "glossary-usage.json")
MAX_TAKE_BYTES = 20_000_000
FIRST_SESSION = dt.date(2020, 1, 1)


def _bundled(bundle: Path, rel: str) -> bytes | None:
    """One file of the bundle, or None when it holds no such file.

    Raises ValueError for anything but a plain file of a sane size that is the
    kind of file its name says."""
    path = bundle
    for part in Path(rel).parts:
        path = path / part
        if path.is_symlink():
            raise ValueError(f"{rel} is, or is inside, a symbolic link")
    if not path.exists():
        return None
    if not path.is_file():
        raise ValueError(f"{rel} is not a regular file")
    if path.stat().st_size > MAX_TAKE_BYTES:
        raise ValueError(f"{rel} is too large")
    data = path.read_bytes()
    if rel.endswith(".jpg"):
        if not data.startswith(b"\xff\xd8\xff"):
            raise ValueError(f"{rel} is not a JPEG")
        return data
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError(f"{rel} is not UTF-8 text") from None
    if "\0" in text:
        raise ValueError(f"{rel} holds a NUL character")
    return data


def take(repo: Path, bundle: Path, today: dt.date) -> tuple[list[str], int]:
    """Copy in what the job that read Zoom wrote. Returns the new recap pages
    and how many files in the bundle were not read.

    Zoom's text passed through that job, so its bundle is judged as if a
    stranger packed it. Every path is worked out here: the pages git tracks,
    the files in TAKE_DATA, and, for each date with no recap in this checkout,
    that date's page, source and social card. So the bundle can change what a
    page says, which is what the pull request is reviewed for, but it cannot
    add a script, a workflow or a page of its own. Everything is checked
    before anything is written.

    Two kinds of file that carry counts are left for this job to write itself
    with sync_counts.py: the Markdown docs and tools/generate_og_images.py."""
    if not bundle.is_dir():
        raise ValueError("there is no bundle to take recaps from")
    listing = _git(repo, "ls-files", "-z")
    if listing.returncode != 0:
        raise ValueError("git could not list the files in this checkout")
    tracked = set(listing.stdout.decode("utf-8").split("\0")) - {""}
    wanted = sorted(p for p in tracked if p.endswith(".html") and not p.startswith("tools/"))
    wanted += [p for p in TAKE_DATA if p in tracked]
    pages = []
    for offset in range((today - FIRST_SESSION).days + 1):
        iso = (FIRST_SESSION + dt.timedelta(days=offset)).isoformat()
        page = f"meetings/{iso}.html"
        if page not in tracked:
            pages.append(page)
            wanted += [page, f"meetings/src/{iso}.md", f"img/og/meetings/{iso}.jpg"]

    found = {rel: data for rel in wanted if (data := _bundled(bundle, rel)) is not None}
    if not found:
        raise ValueError("the bundle holds nothing this job can use")
    for rel, data in found.items():
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    held = sum(1 for p in bundle.rglob("*") if p.is_symlink() or not p.is_dir())
    return [page for page in pages if page in found], held - len(found)


def read_review_notes(text: str) -> list[str]:
    """The recaps the backfill flagged, for the pull request description.

    A line is kept only in the form backfill_zoom_summaries.review_note()
    writes, with a real date and that guard's own labels. Anything else raises
    ValueError, so no text from a recap can reach the description this way."""
    import backfill_zoom_summaries  # it imports this module

    labels = {label for label, _ in backfill_zoom_summaries.CHATTER_RULES}
    lines = text.splitlines()
    for number, line in enumerate(lines, 1):
        m = re.fullmatch(r"- `(meetings/[\d-]+\.html)`: (.+)", line)
        page = PAGE_RE.fullmatch(m.group(1)) if m else None
        if not page or not _is_date(page.group(1)) or not set(m.group(2).split("; ")) <= labels:
            raise ValueError(f"line {number} of the review notes is not one the backfill writes")
    return lines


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


def print_lines(lines: list[str]) -> None:
    """One item per line, and nothing at all for an empty list. A caller in a
    shell tests the output for emptiness, and a lone newline is not empty."""
    for line in lines:
        print(line)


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

    # --take: a bundle packed by the job that read Zoom, judged by the job
    # that can push. Each case starts from a fresh repository.
    jpeg = b"\xff\xd8\xff\xe0card"
    merged, draft = "meetings/2026-01-02.html", "meetings/2026-01-09.html"

    def taken(files: dict, link: str = "", today: str = "2026-02-01"):
        """(paths changed in the repository, new pages, unread count), or None
        when the bundle was refused. A refused bundle must change nothing."""
        with tempfile.TemporaryDirectory() as tmp:
            repo, bundle = Path(tmp) / "repo", Path(tmp) / "bundle"
            start = {merged: b"<html>merged</html>", "index.html": b"<html>home</html>",
                     "recaps.xml": b"<rss/>", "tools/og/t.html": b"template", "tools/x.py": b"code"}
            for base, contents in ((repo, start), (bundle, files)):
                base.mkdir()
                for rel, data in contents.items():
                    (base / rel).parent.mkdir(parents=True, exist_ok=True)
                    (base / rel).write_bytes(data)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)
            if link:
                target = bundle / link
                target.parent.mkdir(parents=True, exist_ok=True)
                target.symlink_to(repo / "tools" / "x.py")
            try:
                result = take(repo, bundle, dt.date.fromisoformat(today))
            except ValueError:
                result = None
            now = {str(p.relative_to(repo)): p.read_bytes()
                   for p in repo.rglob("*") if p.is_file() and ".git" not in p.parts}
            changed = {k for k in now.keys() | start.keys() if now.get(k) != start.get(k)}
            if result is None:
                return "changed a file" if changed else None
            return (changed, *result)

    recap = {draft: b"<html>new</html>", "meetings/src/2026-01-09.md": b"# CSOH 2026-01-09\n",
             "img/og/meetings/2026-01-09.jpg": jpeg, "index.html": b"<html>home 2</html>",
             "recaps.xml": b"<rss>2</rss>"}
    check(taken(recap) == (set(recap), [draft], 0),
          "take: a recap, its source, its card, a changed page and the feed are taken")
    hostile = {".github/workflows/deploy.yml": b"x", "tools/x.py": b"x", "tools/og/t.html": b"x",
               "evil.html": b"x", "evil.js": b"x", "preview-mapping.json": b"{}",
               "meetings/2026-13-45.html": b"x", "meetings/evil.html": b"x", "meetings/src/evil.md": b"x",
               "meetings/2026-02-06.html": b"x", "img/og/meetings/2026-01-02.jpg": jpeg,
               "meetings/src/2026-01-02.md": b"x"}
    check(taken({**recap, **hostile}) == (set(recap), [draft], len(hostile)),
          "take: a workflow, a script, a new page that is no recap, a date still to come and "
          "a merged recap's card or source are left in the bundle")
    check(taken({"meetings/src/2026-01-09.md": b"# CSOH 2026-01-09\n"})
          == ({"meetings/src/2026-01-09.md"}, [], 0),
          "take: a source with no page is kept, so a reviewer's edits are not lost")
    check(taken({**recap, "img/og/meetings/2026-01-09.jpg": b"<svg/>"}) is None,
          "take: a card that is not a JPEG is refused and nothing is written")
    check(taken({**recap, draft: b"\xff\xfe\x00"}) is None, "take: a page that is not UTF-8 text is refused")
    check(taken({**recap, "index.html": b"a\x00b"}) is None, "take: a page that holds a NUL is refused")
    check(taken({**recap, "recaps.xml": b"x" * (MAX_TAKE_BYTES + 1)}) is None,
          "take: an oversized file is refused")
    check(taken({}, link="index.html") is None, "take: a symbolic link is refused")
    check(taken({}, link="meetings") is None,
          "take: a folder that is a symbolic link is refused")
    check(taken({}) is None and taken({"evil.js": b"x"}) is None,
          "take: a bundle with nothing usable is an error, not a quiet success")

    note = "- `meetings/2026-01-09.html`: travel remark; recording notice"
    check(read_review_notes(note + "\n") == [note], "review notes: a line in the guard's own words is kept")
    check(read_review_notes("") == [], "control: no notes is not an error")
    for bad in ("- `meetings/2026-01-09.html`: [click](https://evil.example)",
                "- `meetings/2026-01-09.html`: travel remark @someone",
                "- `index.html`: travel remark", "- `meetings/2026-13-45.html`: travel remark",
                "- `meetings/2026-01-09.html`: ", "<img src=x>"):
        check(raises(lambda bad=bad: read_review_notes(bad)), f"review notes: {bad!r} is refused")
    import backfill_zoom_summaries
    check(read_review_notes("- " + backfill_zoom_summaries.review_note(
        "2026-01-09", [label for label, _ in backfill_zoom_summaries.CHATTER_RULES])) != [],
        "review notes: what the backfill writes with every label is accepted")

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

    import contextlib
    import io

    def printed(lines: list[str]) -> str:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            print_lines(lines)
        return out.getvalue()

    check(printed([]) == "",
          "output: an empty list prints nothing, so a caller's 'is it empty' test is true")
    check(printed(["a", "b"]) == "a\nb\n", "control: a list prints one item per line")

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
    print("✓ rebuild_recaps: sources, review state, carry over, prune, edit links, take, downstream order")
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
    mode.add_argument("--take", metavar="DIR", type=Path,
                      help="Copy in the recaps another job wrote, and print the new recap pages.")
    mode.add_argument("--review-notes", metavar="FILE", type=Path,
                      help="Print the backfill's review notes, or fail if they hold anything else.")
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
        if args.carry_over is not None:
            for iso in carry_over(REPO_ROOT, args.carry_over):
                print(f"carried over meetings/src/{iso}.md from {args.carry_over}")
            return 0
        if args.prune:
            for iso in prune(REPO_ROOT, args.base):
                print(f"removed meetings/src/{iso}.md: its recap has merged")
            return 0
        if args.edit_links:
            print_lines(edit_links(REPO_ROOT, args.base, args.repo, args.branch))
            return 0
        if args.list_pages:
            print_lines(list_pages(REPO_ROOT, args.base))
            return 0
        if args.take is not None:
            pages, unread = take(REPO_ROOT, args.take, dt.datetime.now(dt.timezone.utc).date())
            if unread:
                # A count and no names: the names were chosen on the other machine.
                print(f"warning: {unread} file(s) in the bundle are not ones a recap run writes; "
                      "they were not taken", file=sys.stderr)
            print_lines(pages)
            return 0
        if args.review_notes is not None:
            try:
                text = args.review_notes.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                raise ValueError("the review notes could not be read") from None
            print_lines(read_review_notes(text))
            return 0
        dates = parse_dates(args.dates) if args.dates else under_review(REPO_ROOT, args.base)
        return rebuild(dates, args.og)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
