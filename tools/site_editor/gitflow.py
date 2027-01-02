"""The edit worktree, the list of saved changes, and Push.

Saved edits are ordinary uncommitted changes in a git worktree that only the
editor writes to. Push turns them into one commit on the branch `site-edits`
and one pull request. While that pull request is open, another Push adds a
commit to it. Once it has merged, the next Push moves the new commits onto
the current `origin/main` and opens a new pull request.

Push never touches `main`, and it only runs on the `site-edits` branch.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from site_editor.srcmap import build_map, decode

BRANCH = "site-edits"

# Files the pipeline regenerates on main. A pull request that carries one
# conflicts with main within hours, and can revert what the pipeline wrote.
PIPELINE_FILES = frozenset({"search-index.json", "meetings-search-index.json", "news.html", "feed.xml"})

# Data files that hold a copy of text on the pages. A fixer rewrites one when
# that text changes, and the checks on GitHub fail a pull request that changes
# the text without the file.
DATA_FILES = frozenset({"glossary-usage.json", "kill-chains.json"})

# GitHub skips every workflow when a commit message holds one of these, and a
# squash merge copies the pull request body into the commit message on main.
SKIP_MARKERS = re.compile(r"\[(skip ci|ci skip|no ci|skip actions|actions skip)\]", re.I)
STAMP_LINE = re.compile(r"^[-+](?![-+]).*(\?v=[0-9a-f]|integrity=\"sha)")
REMOVED_LASTMOD = re.compile(r"^-\s*<lastmod>")

MAX_PAIRS = 30
MAX_TEXT = 300

CONFLICT = ("main changed the same lines. Your edits are still saved here as a local commit. "
            "Ask for help merging them.")


class GitError(Exception):
    """Something git or gh refused. The message is shown to the person editing."""


def is_page(rel: str) -> bool:
    return rel.endswith(".html") and not rel.startswith("tools/")


def _collapse(text: str) -> str:
    return re.sub(r"[ \t\n\r\f]+", " ", text).strip(" ")


# One checkout, and the git and gh commands the editor runs in it. `root` is
# the folder they run in. For the Repo the server keeps, that is the folder
# the editor writes to: the edit worktree, or with --here the checkout the
# command was started in. Every command runs with prompts turned off, so a
# missing sign-in fails with a message instead of waiting for input nobody
# can type.
class Repo:
    def __init__(self, root: Path, env: dict[str, str] | None = None) -> None:
        self.root = Path(root)
        self.env = dict(os.environ if env is None else env)
        # GIT_OPTIONAL_LOCKS=0: reading the change list must never hold index.lock while Push adds and commits.
        self.env.update(GH_PROMPT_DISABLED="1", GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0")

    # -- running git and gh ------------------------------------------------

    def _try(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", *args], cwd=self.root, env=self.env, capture_output=True, text=True)

    def git(self, *args: str) -> str:
        p = self._try(*args)
        if p.returncode:
            raise GitError(f"git {args[0]} failed: {(p.stderr or p.stdout).strip()}")
        return p.stdout.strip()

    def gh(self, *args: str) -> str:
        try:
            p = subprocess.run(["gh", *args], cwd=self.root, env=self.env, capture_output=True, text=True)
        except FileNotFoundError:
            raise GitError("The gh command is not installed, so a pull request cannot be opened.") from None
        if p.returncode:
            raise GitError(f"gh could not reach GitHub: {(p.stderr or p.stdout).strip()}")
        return p.stdout.strip()

    def _count(self, *revs: str) -> int:
        return int(self.git("rev-list", "--count", *revs))

    def _has(self, ref: str) -> bool:
        return self._try("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}").returncode == 0

    # -- what has been saved ----------------------------------------------

    def _status(self) -> dict[str, str]:
        """Tracked files with uncommitted changes, as path -> two-letter status."""
        out = self._try("status", "--porcelain=v1", "-z", "--untracked-files=no").stdout
        entries = out.split("\0")
        status: dict[str, str] = {}
        i = 0
        while i < len(entries):
            e = entries[i]
            i += 1
            if len(e) < 4:
                continue
            xy, path = e[:2], e[3:]
            if "R" in xy or "C" in xy:
                i += 1  # the entry after a rename or copy is its old path
            status[path] = xy
        return status

    def changed_files(self) -> list[str]:
        return sorted(self._status())

    def pairs(self, rel: str, base: str = "HEAD") -> dict:
        """What changed in one file since `base`, as before and after text for each edited run.

        The two versions are compared run by run. A fixer can change parts of
        a page that are not runs of visible text; those show up only in the
        line count.
        """
        pairs: list[dict[str, str]] = []
        old = self._try("show", f"{base}:{rel}")
        path = self.root / rel
        if is_page(rel) and old.returncode == 0 and path.is_file():
            a = build_map(old.stdout, rel)
            b = build_map(path.read_bytes().decode("utf-8"), rel)
            if a.ok and b.ok and len(a.runs) == len(b.runs):
                for ra, rb in zip(a.runs, b.runs):
                    before = _collapse(decode(a.source[ra.start:ra.end]))
                    after = _collapse(decode(b.source[rb.start:rb.end]))
                    if before != after:
                        pairs.append({"before": before, "after": after})
        numstat = self._try("diff", "--numstat", base, "--", rel).stdout.split()
        lines = int(numstat[0]) if numstat and numstat[0].isdigit() else 0
        return {"page": rel, "pairs": pairs, "lines": lines}

    def discard(self, rel: str) -> None:
        self.git("checkout", "HEAD", "--", rel)

    def unpushed_commits(self) -> int:
        """Commits made here that are on neither main nor the pushed branch."""
        revs = ["HEAD", "^origin/main"]
        if self._has(f"origin/{BRANCH}"):
            revs.append(f"^origin/{BRANCH}")
        return self._count(*revs)

    def hygiene_problems(self) -> list[str]:
        """Reasons the saved changes must not go into a pull request as they are."""
        problems = []
        for path, xy in sorted(self._status().items()):
            if path in PIPELINE_FILES:
                problems.append(f"{path} is rebuilt on main by the pipeline and must not be in a pull request.")
            elif set(xy.strip()) != {"M"}:      # "M", or "MM" for a page staged by a commit that failed and then saved again
                problems.append(f"{path} was added, deleted or renamed. The editor only changes text.")
            elif path == "sitemap.xml":
                if any(REMOVED_LASTMOD.match(ln) for ln in self._try("diff", "HEAD", "-U0", "--", path).stdout.splitlines()):
                    problems.append("sitemap.xml lost a <lastmod> date. Those dates are set on main after a merge.")
            elif not is_page(path) and path not in DATA_FILES:
                problems.append(f"{path} is not a page of the site, so the editor should not have changed it.")
            elif any(STAMP_LINE.match(ln) for ln in self._try("diff", "HEAD", "-U0", "--", path).stdout.splitlines()):
                problems.append(f"{path} has a changed ?v= or integrity= stamp. The deploy re-stamps those.")
        return problems

    # -- pull requests -----------------------------------------------------

    def open_pr(self) -> dict | None:
        found = json.loads(self.gh("pr", "list", "--head", BRANCH, "--state", "open",
                                   "--json", "number,url", "--limit", "1") or "[]")
        return found[0] if found else None

    def merged_base(self) -> str | None:
        """The tip of the most recently merged pull request from this branch, when HEAD still builds on it.

        Commits up to that tip are already on main (as a squash or a merge),
        so new work is carried over from there and the old commits are left
        behind. The remote branch is not a substitute: it also exists when a
        push succeeded and the pull request was never made, and those commits
        are not on main.
        """
        merged = json.loads(self.gh("pr", "list", "--head", BRANCH, "--state", "merged",
                                    "--json", "headRefOid,mergedAt", "--limit", "10") or "[]")
        for pr in sorted(merged, key=lambda p: p.get("mergedAt") or "", reverse=True):
            oid = pr.get("headRefOid") or ""
            if re.fullmatch(r"[0-9a-f]{40}", oid) and self._has(oid) \
                    and self._try("merge-base", "--is-ancestor", oid, "HEAD").returncode == 0:
                return oid
        return None

    def _pending(self, merged: str | None) -> int:
        """Local commits that are not on main yet, by any route."""
        return self._count("HEAD", "^origin/main", *([f"^{merged}"] if merged else []))

    def sync_to_main(self) -> str:
        """Move a branch with nothing waiting on it to the current main. Returns a line for the terminal."""
        if self._try("fetch", "-q", "origin", "main").returncode:
            return "Offline: showing the last fetched copy."
        files = self.changed_files()
        if files:
            return f"{len(files)} saved change(s) waiting to be pushed."
        try:
            pr = self.open_pr()
            merged = None if pr else self.merged_base()
        except GitError:
            return "Could not ask GitHub about pull requests, so the branch was left as it is."
        if pr:
            return f"Pull request open: {pr['url']}"
        pending = self._pending(merged)
        if pending:
            return f"{pending} local commit(s) waiting to be pushed."
        self.git("checkout", "-q", "-B", BRANCH, "origin/main")
        return "Up to date with main."

    def _rebase(self, *args: str) -> None:
        if self._try("rebase", "-q", *args).returncode:
            self._try("rebase", "--abort")
            raise GitError(CONFLICT)

    def _describe(self) -> tuple[str, str]:
        """The pull request's title and body, from what the branch changes against main."""
        files = [f for f in self.git("diff", "--name-only", "origin/main", "HEAD").splitlines() if f]
        more = len(files) - 1
        title = f"Site edits: {files[0]}" + (f" and {more} more page{'s' if more != 1 else ''}" if more else "")
        out = ["Text edits made in the local site editor.", ""]
        shown = total = 0
        for rel in files:
            info = self.pairs(rel, base="origin/main")
            out.append(f"### {rel}")
            if not info["pairs"]:
                out.append(f"{info['lines']} line(s) changed (no visible text, or updated by a fixer).")
            for pair in info["pairs"]:
                total += 1
                if shown >= MAX_PAIRS:
                    continue
                shown += 1
                # A fenced block, so a handle or issue number in the page's text notifies and links nothing.
                # Backticks typed into a page would end the fence early, so they are shown as apostrophes.
                before, after = ((t[:MAX_TEXT] + ("..." if len(t) > MAX_TEXT else "")).replace("`", "'")
                                 for t in (pair["before"], pair["after"]))
                out += ["```diff", f"- {before}", f"+ {after}", "```"]
            out.append("")
        if total > shown:
            out += [f"{total - shown} more change(s) not listed.", ""]
        out.append("Made with the local site editor (tools/edit_site.py).")
        return title, SKIP_MARKERS.sub(lambda m: f"({m.group(1)})", "\n".join(out))

    def push(self) -> dict:
        """Commit what is saved and get it into a pull request. Returns {"url", "created"}."""
        if self.git("branch", "--show-current") != BRANCH:
            raise GitError(f"Push works only on the {BRANCH} branch of the edit worktree.")
        problems = self.hygiene_problems()
        if problems:
            raise GitError(" ".join(problems))
        files = self.changed_files()
        if not files and self._count("HEAD", "^origin/main") == 0:
            raise GitError("Nothing to push.")
        if files:
            self.git("add", "--", *files)
            self.git("commit", "-q", "-m", f"content: edit {len(files)} page(s) in the site editor", "-m", "\n".join(files))
        if self._try("fetch", "-q", "origin", "main").returncode:
            raise GitError("Could not reach GitHub. Your edits are saved here as a local commit. Push again when you are online.")

        pr = self.open_pr()
        if pr:
            self._try("fetch", "-q", "origin", BRANCH)
            if self._has(f"origin/{BRANCH}") and self._count("HEAD", f"^origin/{BRANCH}") == 0:
                raise GitError("Nothing to push.")
            if self._try("push", "-q", "origin", BRANCH).returncode:
                self._rebase(f"origin/{BRANCH}")
                self.git("push", "-q", "origin", BRANCH)
            return {"url": pr["url"], "created": False}

        merged = self.merged_base()
        if self._pending(merged) == 0:
            raise GitError("Nothing to push.")
        if merged:
            self._rebase("--onto", "origin/main", merged)
        else:
            self._rebase("origin/main")
        if self._try("diff", "--quiet", "origin/main", "HEAD").returncode == 0:
            # The local commits undo each other. The files already equal main, so moving the branch there loses nothing.
            self.git("checkout", "-q", "-B", BRANCH, "origin/main")
            raise GitError("Nothing to push. The saved changes cancel each other out.")
        remote = self.git("ls-remote", "--heads", "origin", BRANCH).split()
        if remote:
            # The branch is left over from an earlier pull request. Replace it, but only if it is still what was just read.
            self.git("push", "-q", f"--force-with-lease={BRANCH}:{remote[0]}", "origin", f"+{BRANCH}")
        else:
            if self._has(f"refs/remotes/origin/{BRANCH}"):
                self.git("update-ref", "-d", f"refs/remotes/origin/{BRANCH}")
            self.git("push", "-q", "origin", BRANCH)

        title, body = self._describe()
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write(body)
        try:
            out = self.gh("pr", "create", "--base", "main", "--head", BRANCH, "--title", title, "--body-file", f.name)
        finally:
            os.unlink(f.name)
        url = next((ln for ln in reversed(out.splitlines()) if ln.startswith("http")), out)
        return {"url": url, "created": True}


def ensure_worktree(start: Path, path: Path | None = None, env: dict[str, str] | None = None) -> Path:
    """The worktree the editor writes to, created on first use beside the main checkout.

    The main checkout is shared by other sessions, so edits saved there would
    sit among their uncommitted work. A worktree of its own keeps a pull
    request to exactly what the editor changed.
    """
    here = Repo(start, env)
    common = Path(here.git("rev-parse", "--path-format=absolute", "--git-common-dir"))
    path = Path(path) if path else common.parent.parent / "csoh-edits"
    if path.exists():
        there = Repo(path, env)
        probe = there._try("rev-parse", "--path-format=absolute", "--git-common-dir")
        if probe.returncode or Path(probe.stdout.strip()) != common:
            raise GitError(f"{path} exists and is not a worktree of this repository. Move it, or pass --worktree.")
        branch = there.git("branch", "--show-current")
        if branch != BRANCH:
            raise GitError(f"{path} is on the branch {branch or '(none)'}, not {BRANCH}.")
        return path
    if here._try("fetch", "-q", "origin", "main").returncode:
        raise GitError("Could not fetch main to create the edit worktree. Check the network and try again.")
    if here._has(f"refs/heads/{BRANCH}"):
        # The branch outlived its worktree. Reuse it as it is, in case it holds commits that were never pushed.
        here.git("worktree", "add", "-q", str(path), BRANCH)
    else:
        here.git("worktree", "add", "-q", "-b", BRANCH, str(path), "origin/main")
    return path
