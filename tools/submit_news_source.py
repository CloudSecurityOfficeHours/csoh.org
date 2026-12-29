#!/usr/bin/env python3
"""
Interactive News Source Submission Tool for CSOH.org.

This script helps contributors add a new RSS/Atom feed to update_news.py with:
- Interactive prompts
- URL safety validation
- Basic feed validation
- Git branch creation and commit
- PR instructions

The interactive run is for a person at a terminal, and no workflow starts
it. (The self-tests job in .github/workflows/lint.yml runs --self-test.) It
needs a clean working tree, because it switches to a new branch named
add-news-source-<name> and commits there. The one file it changes is
update_news.py at the repo root, where it adds a line to the FEEDS list.
It does not give the source a banner image: that takes an entry in
SOURCE_SLUGS in update_news.py and a run of tools/generate_news_banners.py.
The guide is tools/SUBMIT_NEWS_SOURCE_README.md.

The name and URL are written into update_news.py as string literals built by
json.dumps, so a quote or backslash in either stays inside its string. A name
that holds a CI-skip marker is refused, because the name goes into the commit
subject.

Usage:
    python3 tools/submit_news_source.py
    python3 tools/submit_news_source.py --self-test    # planted cases; prompts for nothing, runs no git
"""

import ast
import json
import re
import sys
import urllib.request
from pathlib import Path
from check_url_safety import URLSafetyChecker
from commit_markers import ci_skip_problem
import subprocess

NEWS_SCRIPT = Path(__file__).parent.parent / "update_news.py"
FEEDS_VAR = "FEEDS"


def print_header(text):
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70 + "\n")


def get_input(prompt, required=True):
    while True:
        value = input(f"{prompt}: ").strip()
        if value or not required:
            return value
        print("This field is required. Please try again.\n")


def git_command(args, capture_output=True):
    try:
        result = subprocess.run(
            ["git"] + args,
            capture_output=capture_output,
            text=True,
            check=True,
        )
        return True, result.stdout.strip() if capture_output else ""
    except subprocess.CalledProcessError as exc:
        return False, exc.stderr if capture_output else str(exc)


def check_git_status():
    success, output = git_command(["status", "--porcelain"])
    if not success:
        return False, "Not in a git repository"
    if output:
        return False, "Working directory has uncommitted changes. Please commit or stash them first."
    return True, ""


def validate_feed_url(url):
    if not url.startswith(("http://", "https://")):
        return False, "URL must start with http:// or https://"
    return True, ""


def check_url_safety(url):
    checker = URLSafetyChecker()
    return checker.check_url(url)


def fetch_feed(url, timeout=15):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (CSOH News Bot; +https://csoh.org)",
            "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def looks_like_feed(text):
    lower = text.lower()
    return "<rss" in lower or "<feed" in lower or "<rdf:rdf" in lower


# Both functions below read the FEEDS list in update_news.py as text, by its
# square brackets: parse_existing_feeds() takes everything up to the first
# closing bracket, and insert_feed() counts brackets line by line to find the
# list's last line, then writes the new entry on a line of its own above it.
# A square bracket in a comment or a name inside that list would throw both
# off.
def parse_existing_feeds(text):
    match = re.search(rf"{FEEDS_VAR}\s*=\s*\[(.*?)\]", text, re.DOTALL)
    if not match:
        return [], []
    block = match.group(1)
    names = re.findall(r"\"name\"\s*:\s*\"([^\"]+)\"", block)
    urls = re.findall(r"\"url\"\s*:\s*\"([^\"]+)\"", block)
    return names, urls


def insert_feed(text, name, url):
    lines = text.splitlines(keepends=True)
    start_idx = None
    depth = 0
    for i, line in enumerate(lines):
        if start_idx is None and re.search(rf"^{FEEDS_VAR}\s*=\s*\[", line):
            start_idx = i
            depth += line.count("[") - line.count("]")
            continue
        if start_idx is not None:
            depth += line.count("[") - line.count("]")
            if depth == 0:
                # update_news.py is Python that runs in CI. json.dumps writes
                # each value as one string literal whatever it contains; for
                # plain text that is the text between double quotes.
                insert_line = (f"    {{\"name\": {json.dumps(name, ensure_ascii=False)}, "
                               f"\"url\": {json.dumps(url, ensure_ascii=False)}}},\n")
                lines.insert(i, insert_line)
                return "".join(lines)
    raise ValueError("Could not locate FEEDS list in update_news.py")


def create_branch_and_commit(source_name):
    # The name goes into the commit subject. See commit_markers.py.
    problem = ci_skip_problem(source_name)
    if problem:
        return False, problem
    slug = re.sub(r"[^a-z0-9]+", "-", source_name.lower()).strip("-")
    branch_name = f"add-news-source-{slug}"[:60]

    success, output = git_command(["checkout", "-b", branch_name])
    if not success:
        return False, f"Failed to create branch: {output}"

    success, output = git_command(["add", "update_news.py"])
    if not success:
        return False, f"Failed to stage changes: {output}"

    commit_message = f"Add news source: {source_name}"
    success, output = git_command(["commit", "-m", commit_message])
    if not success:
        return False, f"Failed to commit: {output}"

    return True, branch_name


def main():
    print_header("CSOH News Source Submission Tool")

    print("This tool will help you add a new news source feed.")
    print("It will validate the feed URL and prepare a PR.")

    print("\n" + "=" * 70 + "\n")

    git_ok, git_msg = check_git_status()
    if not git_ok:
        print(f"Error: {git_msg}")
        print("Please resolve this before continuing.")
        return 1

    if not NEWS_SCRIPT.exists():
        print(f"Error: Could not find {NEWS_SCRIPT}")
        return 1

    while True:
        source_name = get_input("Source name (e.g., AWS Security Blog)")
        problem = ci_skip_problem(source_name)
        if not problem:
            break
        print(f"Error: {problem}\n")

    while True:
        feed_url = get_input("Feed URL (RSS or Atom)")
        valid, msg = validate_feed_url(feed_url)
        if not valid:
            print(f"Error: {msg}\n")
            continue

        safety = check_url_safety(feed_url)
        if not safety["safe"]:
            print("Error: URL failed safety checks:")
            for err in safety.get("errors", []):
                print(f"  - {err}")
            retry = input("Try a different URL? (y/n): ").strip().lower()
            if retry == "y":
                continue
            return 1

        if safety.get("warnings"):
            print("Warning: URL has warnings:")
            for warn in safety["warnings"]:
                print(f"  - {warn}")
            proceed = input("Proceed anyway? (y/n): ").strip().lower()
            if proceed != "y":
                continue

        print("Checking that the feed looks valid...")
        try:
            feed_text = fetch_feed(feed_url)
        except Exception as exc:
            print(f"Warning: Could not fetch feed: {exc}")
            proceed = input("Proceed anyway? (y/n): ").strip().lower()
            if proceed != "y":
                continue
            break

        if not looks_like_feed(feed_text):
            print("Warning: Feed does not look like RSS or Atom.")
            proceed = input("Proceed anyway? (y/n): ").strip().lower()
            if proceed != "y":
                continue
        break

    with open(NEWS_SCRIPT, "r", encoding="utf-8") as f:
        news_text = f.read()

    existing_names, existing_urls = parse_existing_feeds(news_text)
    existing_names_lower = {name.lower() for name in existing_names}
    existing_urls_lower = {url.lower() for url in existing_urls}
    if source_name.lower() in existing_names_lower:
        print("Error: This source name already exists in FEEDS.")
        return 1
    if feed_url.lower() in existing_urls_lower:
        print("Error: This feed URL already exists in FEEDS.")
        return 1

    updated_text = insert_feed(news_text, source_name, feed_url)

    with open(NEWS_SCRIPT, "w", encoding="utf-8") as f:
        f.write(updated_text)

    print("Updated update_news.py with the new feed.")

    success, branch_name = create_branch_and_commit(source_name)
    if not success:
        print(branch_name)
        print("The change was written but git operations failed.")
        return 1

    print(f"Created branch: {branch_name}")
    print("Committed changes.")

    print("\nNext steps:")
    print(f"1. Push your branch: git push origin {branch_name}")
    print("2. Create a PR: https://github.com/CloudSecurityOfficeHours/csoh.org/pulls")
    print("3. Include source name and feed URL in the PR description")

    auto_push = input("Push now? (y/n): ").strip().lower()
    if auto_push == "y":
        success, output = git_command(["push", "-u", "origin", branch_name])
        if success:
            print("Push successful.")
            print("Create your PR here:")
            print(f"https://github.com/CloudSecurityOfficeHours/csoh.org/compare/{branch_name}?expand=1")
        else:
            print(f"Push failed: {output}")

    print_header("Submission Complete")
    print("Thank you for contributing to CSOH.")
    return 0


def self_test():
    """Planted cases both ways. Prompts for nothing; git is stubbed; no file is written."""
    failed = 0

    def check(ok, what):
        nonlocal failed
        failed += not ok
        print(f"  {'ok  ' if ok else 'FAIL'} {what}")

    source = 'import os\n\nFEEDS = [\n    {"name": "First Blog", "url": "https://first.example.com/feed"},\n]\n\nOTHER = [1]\n'

    def feeds(text):
        """The FEEDS list of a script, read by Python's own parser (nothing is executed)."""
        tree = ast.parse(text)
        for node in tree.body:
            if isinstance(node, ast.Assign) and node.targets[0].id == FEEDS_VAR:
                return ast.literal_eval(node.value), len(tree.body)
        return None, len(tree.body)

    plain = insert_feed(source, "AWS Security Blog", "https://aws.amazon.com/blogs/security/feed/")
    check('    {"name": "AWS Security Blog", "url": "https://aws.amazon.com/blogs/security/feed/"},\n' in plain,
          "control: an ordinary name and URL give the line format unchanged")
    check(feeds(plain)[0] == [{"name": "First Blog", "url": "https://first.example.com/feed"},
                              {"name": "AWS Security Blog", "url": "https://aws.amazon.com/blogs/security/feed/"}],
          "control: the new feed is appended to the list")

    statements = feeds(source)[1]
    for label, name, url in (
        ("a double quote that would close the string",
         'Blog"}, {"name": "x", "url": __import__("os").environ["HOME"]}, {"name": "y', "https://example.com/feed"),
        ("a backslash before the closing quote", "Blog\\", "https://example.com/feed"),
        ("a quote in the URL", "Blog", 'https://example.com/feed"}]\nimport subprocess\nX = [{"a": "b'),
        ("a line break", "Blog\nimport subprocess", "https://example.com/feed"),
        ("non-ASCII text", "Caf" + chr(0xE9) + " S" + chr(0xE9) + "curit" + chr(0xE9), "https://example.com/feed"),
    ):
        try:
            got, count = feeds(insert_feed(source, name, url))
        except (SyntaxError, ValueError):
            got, count = None, -1
        check(count == statements and got is not None and len(got) == 2 and got[1] == {"name": name, "url": url},
              f"{label}: one feed is added, holding the text as typed, and the script gains no statement")

    calls = []

    def stub(args, capture_output=True):
        calls.append(args)
        return False, "stubbed"

    module = globals()
    real_git = module["git_command"]
    module["git_command"] = stub
    try:
        for marked in ("AWS Blog [skip ci]", "Blog [CI SKIP]", "[no ci] Blog", "Blog [skip actions]", "Blog [actions skip]"):
            calls.clear()
            ok, message = create_branch_and_commit(marked)
            check(not ok and "skip" in message.lower() and not calls,
                  f"a name holding a CI-skip marker is refused before any git command: {marked}")
        calls.clear()
        ok, message = create_branch_and_commit("CI/CD Weekly [beta]")
        check(calls == [["checkout", "-b", "add-news-source-ci-cd-weekly-beta"]] and message == "Failed to create branch: stubbed",
              "control: an ordinary name goes on to create its branch")
    finally:
        module["git_command"] = real_git

    print("self-test:", "FAILED" if failed else "all cases handled")
    return 1 if failed else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        sys.exit(self_test())
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nCancelled by user")
        sys.exit(1)
