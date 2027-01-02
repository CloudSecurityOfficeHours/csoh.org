"""A small throwaway site for the tests: a git repository, a local bare remote, and a stand-in gh.

Nothing here touches the real repository or GitHub. The stand-in gh is a
script placed first on PATH that records how it was called and answers the
three calls the editor makes: list open pull requests, list merged ones,
and create one.
"""

from __future__ import annotations

import atexit
import json
import os
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path

ABOUT = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <title>About</title>
    <link rel="stylesheet" href="/style.css?v=aaaa1111" integrity="sha384-AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA">
</head>
<body>
    <nav id="site-nav" aria-label="Main"><ul><li><a href="index.html">Home</a></li></ul></nav>
    <main>
        <h1>About us</h1>
        <p>
            We meet weekly &amp; talk shop. Reach us through the
            <a href="index.html">Contact</a> page.
        </p>
        <p id="scripted">Original scripted</p>
        <pre>
first line</pre>
    </main>
    <footer><p>Made by</p></footer>
    <script>
        for (const n of document.getElementById('scripted').childNodes) {
            if (n.nodeType === 3) { n.data = 'Rewritten by script'; }
        }
    </script>
</body>
</html>
"""

INDEX = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Home</title><link rel="stylesheet" href="/style.css?v=aaaa1111"></head>
<body>
    <main>
        <h1>Welcome</h1>
        <p>Read <a href="about.html">about the group</a>.</p>
    </main>
    <footer><p>Made by</p></footer>
</body>
</html>
"""

SITEMAP = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>https://example.test/</loc>
    <lastmod>2026-01-01</lastmod>
  </url>
</urlset>
"""

FAKE_GH = r'''#!/usr/bin/env python3
import json, pathlib, sys
T = pathlib.Path(__file__).resolve().parent.parent
args = sys.argv[1:]
with open(T / "gh.log", "a") as f:
    f.write(" ".join(args) + "\n")
if (T / "gh-fail").exists():
    sys.stderr.write("gh: could not reach GitHub\n")
    sys.exit(1)
def opt(name):
    return args[args.index(name) + 1] if name in args else None
if args[:2] == ["pr", "list"]:
    f = T / ("gh-merged.json" if opt("--state") == "merged" else "gh-open.json")
    print(f.read_text() if f.exists() else "[]")
elif args[:2] == ["pr", "create"]:
    (T / "gh-body.txt").write_text(pathlib.Path(opt("--body-file")).read_text())
    (T / "gh-title.txt").write_text(opt("--title"))
    (T / "gh-open.json").write_text(json.dumps([{"number": 1, "url": "https://example.test/pr/1"}]))
    print("https://example.test/pr/1")
else:
    sys.exit(2)
'''


_made: list[Path] = []


def _remove_made() -> None:
    for path in _made:
        shutil.rmtree(path, ignore_errors=True)


def tmp() -> Path:
    """A scratch folder that is removed when the test run ends."""
    if not _made:
        atexit.register(_remove_made)
    _made.append(Path(tempfile.mkdtemp(prefix="site-editor-test-")).resolve())
    return _made[-1]


def git(cwd: Path, *args: str, env: dict[str, str] | None = None) -> str:
    p = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=env or _env(cwd))
    if p.returncode:
        raise AssertionError(f"git {' '.join(args)} failed: {p.stderr.strip()}")
    return p.stdout.strip()


def _env(anywhere: Path, bin_dir: Path | None = None) -> dict[str, str]:
    """An environment cut off from the user's git settings, so signing and hooks cannot reach a test."""
    env = dict(os.environ)
    env.update(GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.test",
               GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.test",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    if bin_dir:
        env["PATH"] = f"{bin_dir}{os.pathsep}{env['PATH']}"
    return env


def make_site(t: Path) -> tuple[Path, dict[str, str]]:
    """Build t/origin.git, t/work (on site-edits, cut from origin/main) and t/bin/gh. Returns (work, env)."""
    (t / "bin").mkdir()
    gh = t / "bin" / "gh"
    gh.write_text(FAKE_GH)
    gh.chmod(gh.stat().st_mode | stat.S_IXUSR)
    env = _env(t, t / "bin")

    git(t, "init", "-q", "--bare", "-b", "main", "origin.git", env=env)
    work = t / "work"
    work.mkdir()
    git(work, "init", "-q", "-b", "main", env=env)
    for name, body in {"about.html": ABOUT, "index.html": INDEX, "sitemap.xml": SITEMAP,
                       "search-index.json": "{}\n", "glossary-usage.json": "{}\n",
                       "kill-chains.json": "{}\n", "manifest.json": "{}\n", "style.css": "h1 { color: navy; }\n"}.items():
        (work / name).write_text(body)
    (work / "tools").mkdir()
    (work / "tools" / "template.html").write_text("<body><p>not a page</p></body>\n")
    git(work, "add", "-A", env=env)
    git(work, "commit", "-q", "-m", "site", env=env)
    git(work, "remote", "add", "origin", str(t / "origin.git"), env=env)
    git(work, "push", "-q", "-u", "origin", "main", env=env)
    git(work, "checkout", "-q", "-B", "site-edits", "origin/main", env=env)
    return work, env


def _clone(t: Path) -> Path:
    c = tmp()
    git(c, "clone", "-q", str(t / "origin.git"), "c")
    return c / "c"


def advance_main(t: Path, rel: str, old: str, new: str) -> None:
    """Someone else changes a page on main."""
    c = _clone(t)
    s = (c / rel).read_text()
    assert old in s, old
    (c / rel).write_text(s.replace(old, new, 1))
    git(c, "commit", "-q", "-am", "main moves")
    git(c, "push", "-q", "origin", "main")


def merge_pr(t: Path) -> None:
    """Squash-merge site-edits into main on the remote, delete the branch, and record the merge for gh."""
    c = _clone(t)
    head = git(c, "rev-parse", "origin/site-edits")
    git(c, "merge", "-q", "--squash", "origin/site-edits")
    git(c, "commit", "-q", "-m", "Site edits (squashed)")
    git(c, "push", "-q", "origin", "main")
    git(c, "push", "-q", "origin", "--delete", "site-edits")
    (t / "gh-open.json").write_text("[]")
    (t / "gh-merged.json").write_text(json.dumps([{"headRefOid": head, "mergedAt": "2026-12-28T00:00:00Z"}]))
