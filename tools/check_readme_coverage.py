#!/usr/bin/env python3
"""Fail if a catalog doc points at something absent, or misses a page.

A catalog doc is one that sets out to name every page: ARCHITECTURE.md (the
repo map) and README.md (the project tree). tools/README.md and README.md
also list every script. This gate reads those, every other tracked Markdown
doc, the published pages and `.tf` files, and check-broken-links.yml. It
changes nothing. validate-html.yml runs `--check` on every pull request, and
tools/docs_review.py runs it as one of the site gates behind each fix from
the weekly documentation review.

WHY THIS EXISTS
---------------
Blind spots of one shape: a check that cannot see a thing reports the same
"clean" as a check that looked and found nothing.

**lychee never sees a Markdown link.** lychee is the link checker that
check-broken-links.yml runs. It crawls `*.html` and the published `*.tf`, and
that is the whole input list. The docs' hundreds of in-repo links need a gate
of their own.

**A root-only sweep never sees a subdirectory.** `*.html` does not descend, so
coverage has to be derived from what the repo actually contains: **enumerate
by what exists, not by the pattern you were already thinking about.**

**lychee is told not to crawl this repo's own GitHub pages.** Every link
from a published page to `.../csoh.org/blob/main/<path>` or `tree/main/` is
answered by the checkout itself, so `.lychee.toml` excludes them and this
gate resolves them here. Over the network they are the slowest way to learn
the answer: GitHub answers a burst of blob-page requests with 503s, and on a
pull request lychee would test `main` rather than the branch that renamed
the file.

**A count marker inside a code fence renders as literal text.** Fences are
verbatim, so `<!--count:meetings-->109<!--/count-->` in a directory tree is
displayed to every reader on GitHub. Counts in a fence belong to
`MD_PROSE_RULES` in `sync_counts.py` instead.
(A count marker is the pair of HTML comments shown above, which
`sync_counts.py` keeps a number between.)

WHAT IT ASSERTS
---------------
1. Every in-repo Markdown link resolves, across every doc in `tracked_docs()`.
2. Every root page is named in each doc in `CATALOGS`, matches a documented
   `<placeholder>` glob there, or is in `NOT_IN_README` with a reason. An
   entry in `NOT_IN_README` whose page is gone is reported too.
3. Every published subdirectory is documented in each catalog *and* is in
   `check-broken-links.yml`'s input globs. Pages inside them are governed by
   counts rather than enumeration, but a whole directory appearing nowhere is
   how a tree goes uncrawled.
4. No count marker sits inside a code fence, except the documented examples in
   `MARKER_EXAMPLES`.
5. Every link from a published page or published `.tf` file into this repo on
   GitHub (`blob/main/`, `tree/main/`) names a path in the checkout.
6. Every Python script in `tools/` and at the repo root is named in each doc
   in `TOOLS_INDEXES` (tools/README.md and README.md), or is in
   `NOT_IN_TOOLS_INDEX` with a reason. A script listed nowhere is one nobody
   knows to run, and its docstring is the only place its purpose is written
   down.

`CATALOGS` names the documents that list the whole repository:
ARCHITECTURE.md, whose repo map names every root page and page directory, and
README.md, whose project tree does the same with a line on each file.
DEVELOPMENT.md and CONTRIBUTING.md point to those two and owe no coverage
contract. Two lists drift apart in what each omits unless both are checked, so
a document belongs here exactly when it sets out to name every file.

THE SELF-TEST IS NOT OPTIONAL
-----------------------------
Every run, with or without `--check`, starts with `self_test()` and refuses
to report a clean result unless every detector has been shown to fire on
planted bad input and, where it matters, to stay quiet on planted good input.
A failed self-test exits 1 and reports nothing else. A checker that cannot
fail is indistinguishable from a passing repo. **Adding a detector means
adding its planted case.**

    python3 tools/check_readme_coverage.py            # report only
    python3 tools/check_readme_coverage.py --check    # exit 1 on any finding
"""

from __future__ import annotations

import argparse
import os
import posixpath
import re
import sys
import tempfile
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

REPO = Path(__file__).resolve().parent.parent
README = REPO / "README.md"

# The docs that list the whole site, and so owe a coverage check:
# ARCHITECTURE.md's repo map and README.md's project tree. DEVELOPMENT.md and
# CONTRIBUTING.md point to those and never claim to name every file. Holding
# either of them to this contract would invent findings and teach everyone to
# ignore the gate. Their links are still checked, like every doc's.
CATALOGS = ("ARCHITECTURE.md", "README.md")

GITHUB_BLOB = "https://github.com/CloudSecurityOfficeHours/csoh.org/blob/main/"
GITHUB_TREE = "https://github.com/CloudSecurityOfficeHours/csoh.org/tree/main/"
SITE = "https://csoh.org/"

# Root pages deliberately not named in a catalogue. Keep the reason attached:
# adding a line here should be a decision, not a way to silence the check.
NOT_IN_README: dict[str, str] = {
    "google66d489593949bd4c.html": "Search Console ownership token, not content",
}

# Where every script is listed, and the scripts deliberately left out of those
# lists. tools/README.md and README.md carry the same tables, and each is
# checked on its own, so a script added to one and not the other is reported
# against the one that lacks it. Keep the reason attached here too. An entry
# whose file is gone is inert, so deleting a script does not need this dict
# edited in the same change.
TOOLS_INDEXES = ("tools/README.md", "README.md")
NOT_IN_TOOLS_INDEX: dict[str, str] = {}

# Site URLs that are not files in this repo: directory indexes and redirect
# targets that nginx resolves. Anchored exactly so a typo'd path still fails.
SITE_URL_NOT_A_FILE = {
    "",  # https://csoh.org/ itself
}


def markdown_links(text: str) -> list[str]:
    """Every `](target)` destination in a Markdown document."""
    return [m.group(1).strip() for m in re.finditer(r"\]\(([^)\s]+)[^)]*\)", text)]


def in_repo_targets(text: str, base: str = "") -> set[str]:
    """Link destinations that should correspond to a file in this checkout.

    External hosts are somebody else's problem (lychee's, for the HTML pages).
    What matters here is a link that *claims* to point at this repo.

    `base` is the linking document's own directory, relative to the repo root.
    A relative link resolves against the document, not the root - `tools/`
    docs link to each other as `SYNC_CHROME_README.md` and up as `../CLAUDE.md`.
    Resolving those from the root would report existing files as missing,
    and a check that cries wolf gets muted, which makes it as useless as one
    that never fires.
    """
    out: set[str] = set()
    for raw in markdown_links(text):
        target = raw.split("#", 1)[0]
        if not target:
            continue
        if target.startswith((GITHUB_BLOB, GITHUB_TREE)):
            prefix = GITHUB_BLOB if target.startswith(GITHUB_BLOB) else GITHUB_TREE
            out.add(target[len(prefix):].rstrip("/"))
        elif target.startswith(SITE):
            path = target[len(SITE):].rstrip("/")
            if path not in SITE_URL_NOT_A_FILE:
                out.add(path)
        elif not re.match(r"^[a-z][a-z0-9+.-]*:", target):
            rel = target.rstrip("/")
            if rel:
                # PurePosixPath keeps this platform-independent; os.path.normpath
                # would turn "a/b" into "a\\b" on Windows runners.
                out.add(str(PurePosixPath(posixpath.normpath(posixpath.join(base, rel)))))
    return {t for t in out if t and not t.startswith("..")}


def tracked_docs() -> list[Path]:
    """Markdown docs whose in-repo links are checked.

    Repo root, tools/, and docs/. docs/ is included so a broken link in the
    editorial standard or the agent lessons fails this gate. lychee does not
    crawl Markdown.
    """
    return (
        sorted(REPO.glob("*.md"))
        + sorted((REPO / "tools").glob("*.md"))
        + sorted((REPO / "docs").glob("*.md"))
    )


def unresolved(targets: set[str], exists=None) -> list[str]:
    """Targets with no corresponding path. `exists` is injectable for the self-test."""
    exists = exists or (lambda p: (REPO / p).exists())
    return sorted(t for t in targets if not exists(t))


# A link into this repo on GitHub, as a published page writes it. The path
# stops at a quote, bracket, whitespace, fragment or query, so `#L32-L41` line
# anchors and the closing quote of an href are not part of it.
OWN_REPO_LINK_RE = re.compile(
    r"https://github\.com/CloudSecurityOfficeHours/csoh\.org/(?:blob|tree)/main/"
    r"([^\s\"'<>()#?]+)")


def own_repo_targets(text: str) -> set[str]:
    """Repo paths named by GitHub blob/tree links in a page or .tf file.

    Trailing sentence punctuation is dropped: a URL that ends a comment in a
    .tf file is often followed by a full stop that is not part of the path.
    """
    out = set()
    for m in OWN_REPO_LINK_RE.finditer(text):
        path = unquote(m.group(1)).rstrip(".,;:").rstrip("/")
        if path:
            out.add(path)
    return out


def published_sources() -> list[Path]:
    """What the link crawler reads: every published page and the published .tf."""
    out = sorted(REPO.glob("*.html"))
    for d in published_subdirs():
        out += sorted((REPO / d).glob("*.html"))
    return out + sorted(REPO.glob("infra/terraform/*/*.tf"))


def page_dirs(root: Path) -> list[str]:
    """Directories under root that hold .html files, at any depth, as paths
    relative to root. Hidden directories are not entered at any level, and
    the root-level directories that hold no site pages are not entered at
    all. A nested directory such as breaches/beginner counts in its own
    right: the crawler's globs do not cross a slash, so it needs its own
    input glob and its own line in each catalog."""
    skip = {"tools", "seo-audits", "infra", "docs", "vendor", "dist", "node_modules"}
    out = []
    for here, dirs, files in os.walk(root):
        top = Path(here) == root
        dirs[:] = sorted(d for d in dirs
                         if not d.startswith((".", "__")) and not (top and d in skip))
        if not top and any(f.endswith(".html") for f in files):
            out.append(Path(here).relative_to(root).as_posix())
    return sorted(out)


def published_subdirs() -> list[str]:
    """Directories holding published pages, derived rather than listed."""
    return page_dirs(REPO)


def documented_globs(text: str) -> list[re.Pattern]:
    """`cloud-security-<role>.html` style placeholders that stand for a set.

    A catalog may collapse a family of near-identical pages into one line this
    way, as README.md's project tree does for the career role pages, and name
    the members in the adjacent comment. That is better authoring than a tree
    line per member, so the check has to understand it rather than force the
    tree to be expanded.

    The whole document is searched, so a placeholder written in running prose
    (`resources-<category>.html`) covers its family as well as one in a tree.
    """
    out = []
    for tok in re.findall(r"[a-z0-9-]*<[a-z-]+>[a-z0-9-]*\.html", text):
        out.append(re.compile("^" + re.sub(r"<[a-z-]+>", "[a-z0-9-]+", tok) + "$"))
    return out


def unmentioned_root_pages(text: str, optouts: dict | None = None) -> list[str]:
    optouts = NOT_IN_README if optouts is None else optouts
    globs = documented_globs(text)
    return sorted(
        p.name
        for p in REPO.glob("*.html")
        if p.name not in optouts
        and p.name not in text
        and not any(g.match(p.name) for g in globs)
    )


# Fenced code blocks render their contents verbatim, so a count marker inside
# one is displayed to the reader instead of disappearing. The lines in
# MARKER_EXAMPLES are the exception: they are documentation *showing* the
# syntax, and are supposed to be visible.
#
# Matched by SHAPE, not by the number the marker currently holds:
# sync_counts.py rewrites markers wherever it finds them, fences included, so
# an exemption pinned to a literal value would break the next time the count
# moved. When you exempt something, key the exemption on the part that is
# stable.
MARKER_VALUE_RE = re.compile(r"(<!--count:[A-Za-z0-9_]+-->).*?(<!--/count-->)")


def marker_shape(line: str) -> str:
    """A marker line with its rendered value removed, for stable comparison."""
    return MARKER_VALUE_RE.sub(r"\1\2", line.strip())


MARKER_EXAMPLES = {
    marker_shape("Access <!--count:resources_floor-->480+<!--/count--> curated resources."),
}


def visible_markers(text: str) -> list[str]:
    """Count markers inside a code fence, where they render as literal text."""
    fence, out = False, []
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fence = not fence
            continue
        if fence and "<!--count:" in line and marker_shape(line) not in MARKER_EXAMPLES:
            out.append(line.strip()[:90])
    return out


def stale_optouts() -> list[str]:
    return sorted(n for n in NOT_IN_README if not (REPO / n).exists())


def undocumented_subdirs(text: str) -> list[str]:
    return sorted(d for d in published_subdirs() if f"{d}/" not in text)


def uncrawled_subdirs() -> list[str]:
    """Published subdirectories missing from the link crawler's input globs."""
    wf = REPO / ".github" / "workflows" / "check-broken-links.yml"
    if not wf.exists():
        return []
    globs = wf.read_text(encoding="utf-8")
    return sorted(d for d in published_subdirs() if f"./{d}/*.html" not in globs)


def tool_scripts() -> list[str]:
    """Python scripts a reader can run or import: tools/*.py and root *.py.

    The globs do not descend, so the modules of a package under tools/
    (tools/site_editor/) are not checked one by one.
    """
    return sorted(p.name for p in list((REPO / "tools").glob("*.py")) + list(REPO.glob("*.py")))


def unindexed_tools(text: str, scripts: list[str] | None = None, optouts: dict | None = None) -> list[str]:
    """Scripts the tools index does not name.

    A name counts only when it is written as inline code, `like_this.py`. A bare
    substring match would let a longer file name vouch for a shorter one
    inside it, and the shorter script would never be reported.
    """
    scripts = tool_scripts() if scripts is None else scripts
    optouts = NOT_IN_TOOLS_INDEX if optouts is None else optouts
    return sorted(s for s in scripts if s not in optouts and f"`{s}`" not in text)


def self_test() -> list[str]:
    """Prove every detector fires on planted input.

    Each assertion below is the failure this file was written to catch. If one
    of them stops firing, the detector is broken and a clean run means nothing
    - so that is reported as an error in its own right rather than as success.
    """
    bad: list[str] = []

    doc = f"[a]({GITHUB_BLOB}tools/__missing__.py) [b]({SITE}__missing__.html) [c](./__missing__)"
    found = in_repo_targets(doc)
    if len(found) != 3:
        bad.append(f"link extractor found {len(found)} of 3 planted in-repo targets")
    if len(unresolved(found)) != 3:
        bad.append("link resolver did not flag three targets that cannot exist")

    # A real, existing path must NOT be reported - a detector that flags
    # everything is as useless as one that flags nothing.
    if unresolved(in_repo_targets(f"[ok]({GITHUB_BLOB}README.md)")):
        bad.append("link resolver flagged README.md, which exists")

    # External links must be ignored rather than resolved against the repo.
    if in_repo_targets("[x](https://example.com/nope.html)"):
        bad.append("link extractor treated an external host as an in-repo path")

    # Relative links resolve against the linking document, not the repo root.
    # Resolved from the root, every link between two tools/ docs is reported
    # as missing, so both directions are pinned: sideways within the
    # directory, and up out of it.
    if in_repo_targets("[a](SYNC_CHROME_README.md)", base="tools") != {"tools/SYNC_CHROME_README.md"}:
        bad.append("relative link did not resolve against the document's own directory")
    if in_repo_targets("[a](../CLAUDE.md)", base="tools") != {"CLAUDE.md"}:
        bad.append("parent-relative link did not resolve out of the document's directory")
    if unresolved(in_repo_targets("[a](sync_chrome.py)", base="tools")):
        bad.append("tools/sync_chrome.py reported missing from a tools-relative link")

    if not unmentioned_root_pages(""):
        bad.append("root-page sweep found nothing against an empty document")
    if unmentioned_root_pages(" ".join(p.name for p in REPO.glob("*.html"))):
        bad.append("root-page sweep flagged pages that were all mentioned")

    if not undocumented_subdirs(""):
        bad.append("subdirectory sweep found nothing against an empty document")

    if not published_subdirs():
        bad.append("no published subdirectories discovered - the glob is wrong")

    # A directory of pages inside another one is found too, and the places
    # that never hold site pages are not.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for rel in ("a/x.html", "a/b/y.html", "a/b/c/notes.txt", "tools/og/t.html",
                    ".hidden/z.html", "a/.cache/w.html", "img/pic.png"):
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text("", encoding="utf-8")
        if page_dirs(root) != ["a", "a/b"]:
            bad.append(f"page directory walk found {page_dirs(root)}, not ['a', 'a/b']")

    # A `<placeholder>` token must stand in for the family it names, and must
    # not swallow unrelated pages - a glob that matches everything would hide
    # exactly the gap this check exists to find.
    globs = documented_globs("- cloud-security-<role>.html # 12 role pages")
    if not (len(globs) == 1 and globs[0].match("cloud-security-architect.html")):
        bad.append("placeholder glob did not expand to match its own family")
    if globs and globs[0].match("index.html"):
        bad.append("placeholder glob matched an unrelated page")

    # Own-repo GitHub links: .lychee.toml excludes them from the crawl, so
    # this detector is the only thing that would notice one going stale.
    page = (f'<a href="{GITHUB_BLOB}__missing__.html">x</a> '
            f'<a href="{GITHUB_BLOB}resources.html#L32-L41">y</a> '
            f'see {GITHUB_TREE}infra/terraform/. '
            '<a href="https://github.com/someone/else/blob/main/__missing__.md">z</a>')
    found = own_repo_targets(page)
    if found != {"__missing__.html", "resources.html", "infra/terraform"}:
        bad.append(f"own-repo link extractor found {sorted(found)}, not the three planted links")
    if unresolved(found) != ["__missing__.html"]:
        bad.append("own-repo link resolver did not flag exactly the one missing file")
    sources = published_sources()
    if not any(p.suffix == ".tf" for p in sources) or not any(p.parent != REPO for p in sources):
        bad.append("published-source sweep missed the .tf files or the subdirectory pages")

    fenced = "```\n├── x.html  # <!--count:meetings-->9<!--/count--> recaps\n```"
    if not visible_markers(fenced):
        bad.append("visible-marker check missed a marker inside a code fence")
    if visible_markers("A <!--count:meetings-->9<!--/count--> outside any fence"):
        bad.append("visible-marker check flagged a marker in ordinary prose")
    # The documented syntax examples must stay exempt whatever number they
    # currently carry: sync_counts.py rewrites markers inside fences too, so
    # the value in these lines moves on its own. Plant two different values;
    # both have to pass. An exemption pinned to one value fails Validate HTML
    # on the next commit that moves the count.
    for value in ("480+", "500+"):
        example = (
            "```\nAccess <!--count:resources_floor-->"
            + value
            + "<!--/count--> curated resources.\n```"
        )
        if visible_markers(example):
            bad.append(f"visible-marker check flagged a documented syntax example ({value})")
    # ...but the exemption must not become a blanket pass for any fenced marker.
    if not visible_markers("```\nAccess <!--count:meetings-->9<!--/count--> curated resources.\n```"):
        bad.append("visible-marker exemption is too broad - it matched a different marker")

    # Tools index: a script named nowhere must be reported, a listed one must
    # not, a longer name must not vouch for a shorter one inside it, and an
    # opt-out must be honoured.
    if unindexed_tools("", scripts=["a.py"], optouts={}) != ["a.py"]:
        bad.append("tools-index sweep missed a script that is named nowhere")
    if unindexed_tools("| `a.py` | does a thing |", scripts=["a.py"], optouts={}):
        bad.append("tools-index sweep flagged a script that is listed")
    if unindexed_tools("| `xa.py` | does a thing |", scripts=["a.py"], optouts={}) != ["a.py"]:
        bad.append("tools-index sweep let a longer script name vouch for a shorter one")
    if unindexed_tools("", scripts=["a.py"], optouts={"a.py": "reason"}):
        bad.append("tools-index sweep ignored an opt-out")
    if not tool_scripts():
        bad.append("no tool scripts discovered - the glob is wrong")

    return bad


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true",
                    help="exit 1 on any finding (for CI)")
    args = ap.parse_args()

    broken = self_test()
    if broken:
        print("SELF-TEST FAILED - this checker cannot be trusted:", file=sys.stderr)
        for b in broken:
            print(f"  {b}", file=sys.stderr)
        print("\nFix the checker before believing any result from it.", file=sys.stderr)
        return 1

    broken_links = []
    link_total = 0
    for doc in tracked_docs():
        rel = doc.relative_to(REPO)
        targets = in_repo_targets(doc.read_text(encoding="utf-8"), base=str(rel.parent) if str(rel.parent) != "." else "")
        link_total += len(targets)
        broken_links += [f"{rel}: {t}" for t in unresolved(targets)]
    uncovered, undocumented = [], []
    for name in CATALOGS:
        doc = (REPO / name).read_text(encoding="utf-8")
        uncovered += [f"{name}: {p}" for p in unmentioned_root_pages(doc)]
        undocumented += [f"{name}: {d}/" for d in undocumented_subdirs(doc)]

    visible = []
    for doc in tracked_docs():
        visible += [f"{doc.relative_to(REPO)}:{m}" for m in visible_markers(
            doc.read_text(encoding="utf-8"))]

    own_links, own_total = [], 0
    for src in published_sources():
        targets = own_repo_targets(src.read_text(encoding="utf-8", errors="ignore"))
        own_total += len(targets)
        own_links += [f"{src.relative_to(REPO)}: {t}" for t in unresolved(targets)]

    unindexed = []
    for name in TOOLS_INDEXES:
        index = REPO / name
        index_text = index.read_text(encoding="utf-8") if index.exists() else ""
        unindexed += [f"{name}: {s}" for s in unindexed_tools(index_text)]

    findings: list[tuple[str, list[str]]] = [
        ("Markdown links pointing at files that do not exist", broken_links),
        ("GitHub links from published pages to paths not in this repo", own_links),
        ("Root pages named nowhere in a catalog doc", uncovered),
        ("Entries in NOT_IN_README that no longer exist", stale_optouts()),
        ("Published subdirectories not documented in a catalog doc", undocumented),
        ("Published subdirectories not crawled by check-broken-links.yml", uncrawled_subdirs()),
        ("Count markers inside a code fence (they render as literal text)", visible),
        ("Scripts not named in a tools index", unindexed),
    ]

    total = sum(len(v) for _, v in findings)
    print(f"Self-test passed ({len(published_subdirs())} published subdirectories: "
          f"{', '.join(published_subdirs())})")
    print(f"Checked {link_total} in-repo links across {len(tracked_docs())} Markdown docs, "
          f"and {len(list(REPO.glob('*.html')))} root pages against {', '.join(CATALOGS)}.")
    print(f"Checked {own_total} links into this repo on GitHub across "
          f"{len(published_sources())} published pages and .tf files.")
    print(f"Checked {len(tool_scripts())} scripts against {', '.join(TOOLS_INDEXES)}.")

    for label, items in findings:
        if items:
            print(f"\n{label}:", file=sys.stderr)
            for i in items:
                print(f"  {i}", file=sys.stderr)

    if total:
        print(f"\n{total} finding(s).", file=sys.stderr)
        return 1 if args.check else 0

    print("No findings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
