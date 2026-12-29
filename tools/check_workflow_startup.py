#!/usr/bin/env python3
"""Report workflow runs that GitHub rejected before any job started.

GitHub ends a run with the conclusion `startup_failure` when it refuses to
start the workflow, for example because an Actions policy does not allow its
trigger. Such a run has no jobs and no log and posts no comment, so the
workflow cannot report on itself. This checker reads the repository's run
list from outside and writes a markdown report meant for a tracking issue.

The `watch-startup` job in .github/workflows/pr-preview.yml runs it once a
day, and when that workflow is started by hand. The job hands the report to
the sticky-issue action, which keeps one GitHub issue labeled
`workflow-startup`: opened when the report says ACTION NEEDED, rewritten with
each new report while it does, and closed when the report reads OK. A finding
is that issue and never a failed run: the job fails only when this tool exits
2, which means the run list could not be read or trusted. The tool itself
reads the run list through the GitHub API and writes the report, and changes
nothing else.

It reads every workflow, because one listing of the repository's runs covers
them all. security-impact-review.yml is the reason it exists: that workflow
depends on an Actions policy (CLAUDE.md, "The security review needs an
Actions policy"), and each run rejected there is a pull request event that
got no review.

What the report holds:

  * every run of the last LOOKBACK_DAYS days whose conclusion is
    `startup_failure`, grouped by workflow file and trigger, each linked to
    its run page. The API gives the conclusion and never the reason; the
    reason is an annotation on that page.
  * for each group, whether the newest run on that trigger was rejected too.
    Triggers are judged apart because an Actions policy allows events one by
    one: a manual run that starts says nothing about `pull_request_target`.
  * each workflow in EXPECT_RUNS that has no run at all in the window. A
    disabled workflow produces no run to reject, and that silence reads the
    same as a quiet week.

The report says ACTION NEEDED while the newest run of any group is a
rejection, while any rejection is younger than RECENT_HOURS, or while an
expected workflow has no run. The second rule is what makes one rejected run
between two daily checks show up at all.

The run list is read whole, newest first, with no filter, and the conclusion
is matched here. The API's `created` and `status` filters are searches, and
the search leaves out some rejected runs, so a filtered listing can come back
clean while rejected runs exist.

A run list with nothing in it is not a healthy result. This repository
starts dozens of runs a day, so an empty answer means the listing failed,
and the tool exits 2 without a verdict.

Exit codes: 0 when a report was written, whatever it says (the tracking
issue is the signal, as with the staleness checkers); 1 with --check when
the report says ACTION NEEDED; 2 when the run list could not be read or
trusted.

Usage:
    python3 tools/check_workflow_startup.py                 # report to stdout
    python3 tools/check_workflow_startup.py --check         # exit 1 on ACTION NEEDED
    python3 tools/check_workflow_startup.py --output startup.md
    python3 tools/check_workflow_startup.py --repo owner/name   # another repo
    python3 tools/check_workflow_startup.py --self-test     # planted cases, no network

Without `--repo` it reads $GITHUB_REPOSITORY, and DEFAULT_REPO when that is
unset. Needs the `gh` CLI, signed in locally or given GH_TOKEN in CI.
Standard library only. The `self-tests` job in lint.yml runs `--self-test`
on every pull request and every push to main.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REPO = "CloudSecurityOfficeHours/csoh.org"

# How far back runs are read and listed.
LOOKBACK_DAYS = 7
# A rejection this young is reported even when a later run on the same
# trigger started. It has to be longer than the gap between two scheduled
# checks, or a single rejected run is never reported. The check is daily,
# GitHub starts scheduled runs hours late, and one run can be missed
# outright, so the gap to cover is more than two days.
RECENT_HOURS = 72
# Rows listed per workflow trigger. The count and the time span above the
# table always cover every rejected run.
ROWS_PER_GROUP = 30

# The literal the tracking-issue step looks for. pr-preview.yml passes the
# same string as `stale-marker`; the self-test fails when the two differ,
# because a marker that stops matching reads every report as healthy.
ACTION_MARKER = "Status:** ACTION NEEDED"
HOST_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "pr-preview.yml"

# The listing is asked for nothing but a page number. Adding `created=`,
# `status=` or any other filter turns it into a search that leaves out some
# rejected runs; the self-test fails if a filter appears here.
RUNS_ENDPOINT = "repos/{repo}/actions/runs?per_page={per_page}&page={page}"
PER_PAGE = 100
# Pages read before giving up, set far above a week of this repository's
# runs. Past it the tool refuses a verdict rather than judge part of a list.
MAX_PAGES = 40

REJECTED = "startup_failure"
# Run states in which GitHub has answered: it accepted the workflow or
# refused it. A queued run has done neither yet.
ANSWERED = {"completed", "in_progress"}

SECURITY_REVIEW = ".github/workflows/security-impact-review.yml"

# Workflows that run every week whatever else happens, with what to tell the
# reader when one has no run in the window.
EXPECT_RUNS = {
    SECURITY_REVIEW: (
        "Scheduled jobs open pull requests here every week, and every pull "
        "request starts this workflow, so a window without a single run means "
        "it is not being triggered. Check that the workflow is enabled "
        "(Actions, Security Impact Review) and that its `pull_request_target` "
        "trigger is still in the file."
    ),
}

# Advice appended to a workflow's section.
NOTES = {
    SECURITY_REVIEW: (
        "Each run above is a pull request event that got no security review. "
        "Check the Actions policy first: CLAUDE.md, \"The security review "
        "needs an Actions policy\". Once the workflow starts again, run it by "
        "hand (Actions, Security Impact Review, Run workflow, with the PR "
        "number) for every pull request that was opened or updated in that "
        "span by anyone other than the owner or the CI App."
    ),
}

# Everything below that reaches the report is checked against one of these.
# A pull request from a fork chooses its own branch name, title and workflow
# file names, and the report becomes the body of an issue, where a mention
# or a link written by a stranger would be live.
REPO_RE = re.compile(r"^[A-Za-z0-9._-]{1,100}/[A-Za-z0-9._-]{1,100}$")
PATH_RE = re.compile(r"^(?:\.github/workflows|dynamic)/[A-Za-z0-9._/-]{1,200}$")
WORD_RE = re.compile(r"^[a-z_]{1,40}$")
WITHHELD_PATH = "(workflow path withheld: unexpected characters)"
WITHHELD_WORD = "(unrecognised)"


class CannotJudge(Exception):
    """The run list could not be read, or cannot be trusted to be whole."""


@dataclass(frozen=True)
class Run:
    id: int
    path: str
    event: str
    status: str
    conclusion: str
    created: dt.datetime

    @property
    def order(self) -> tuple[dt.datetime, int]:
        return (self.created, self.id)


@dataclass
class Group:
    """The rejected runs of one workflow file on one trigger."""
    path: str
    event: str
    rejected: list[Run]            # newest first
    newest: Run                    # newest answered run on this trigger

    @property
    def still_rejected(self) -> bool:
        return self.newest.conclusion == REJECTED


@dataclass
class Verdict:
    now: dt.datetime
    total: int
    workflows: int
    groups: list[Group] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    recent: bool = False

    @property
    def rejected(self) -> int:
        return sum(len(g.rejected) for g in self.groups)

    @property
    def action_needed(self) -> bool:
        return self.recent or bool(self.missing) or any(g.still_rejected for g in self.groups)


# --------------------------------------------------------------------------
# Reading what the API returned
# --------------------------------------------------------------------------

def safe_word(value: object) -> str:
    """An event or conclusion name, or a placeholder when it is not one."""
    return value if isinstance(value, str) and WORD_RE.match(value) else WITHHELD_WORD


def id_and_time(item: object) -> tuple[int, dt.datetime]:
    """A run's id and creation time, or CannotJudge when either is unreadable."""
    if not isinstance(item, dict):
        raise CannotJudge(f"a run entry is not an object: {type(item).__name__}")
    run_id = item.get("id")
    if not isinstance(run_id, int) or isinstance(run_id, bool) or run_id <= 0:
        raise CannotJudge("a run entry has no numeric id")
    try:
        created = dt.datetime.strptime(str(item.get("created_at")), "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise CannotJudge(f"run {run_id} has no readable created_at") from None
    return run_id, created.replace(tzinfo=dt.timezone.utc)


def parse_runs(raw: list) -> list[Run]:
    """Turn API run objects into Runs. Only checked fields are kept."""
    runs = []
    for item in raw:
        run_id, created = id_and_time(item)
        path = item.get("path")
        runs.append(Run(
            id=run_id,
            path=path if isinstance(path, str) and PATH_RE.match(path) else WITHHELD_PATH,
            event=safe_word(item.get("event")),
            status=safe_word(item.get("status")),
            conclusion=safe_word(item.get("conclusion")),
            created=created,
        ))
    return runs


def judge(runs: list[Run], now: dt.datetime) -> Verdict:
    """Apply the rules in the module docstring to the runs inside the window."""
    runs = [r for r in runs if r.created >= now - dt.timedelta(days=LOOKBACK_DAYS)]
    if not runs:
        raise CannotJudge(
            f"no run in the last {LOOKBACK_DAYS} days. An empty run list is a failed "
            "listing, not a healthy repository"
        )

    by_trigger: dict[tuple[str, str], list[Run]] = {}
    for r in runs:
        by_trigger.setdefault((r.path, r.event), []).append(r)

    groups = []
    for (path, event), members in by_trigger.items():
        rejected = sorted((r for r in members if r.conclusion == REJECTED),
                          key=lambda r: r.order, reverse=True)
        if not rejected:
            continue
        answered = [r for r in members if r.status in ANSWERED] or rejected
        groups.append(Group(path, event, rejected, max(answered, key=lambda r: r.order)))
    groups.sort(key=lambda g: (not g.still_rejected, -g.rejected[0].created.timestamp(), g.path, g.event))

    seen = {r.path for r in runs}
    young = now - dt.timedelta(hours=RECENT_HOURS)
    return Verdict(
        now=now,
        total=len(runs),
        workflows=len(seen),
        groups=groups,
        missing=sorted(p for p in EXPECT_RUNS if p not in seen),
        recent=any(r.created >= young for g in groups for r in g.rejected),
    )


# --------------------------------------------------------------------------
# The report
# --------------------------------------------------------------------------

def stamp(when: dt.datetime) -> str:
    return when.strftime("%Y-%m-%d %H:%M")


def plural(n: int, noun: str) -> str:
    return f"{n} {noun}" if n == 1 else f"{n} {noun}s"


def build_report(v: Verdict, repo: str) -> str:
    if not REPO_RE.match(repo):
        raise CannotJudge(f"not a repository name: {repo!r}")
    status = "ACTION NEEDED" if v.action_needed else "OK"
    lines = [
        "# Workflow runs rejected at startup",
        "",
        f"- **Checked:** {stamp(v.now)} UTC",
        f"- **Window:** the {LOOKBACK_DAYS} days before that, "
        f"{plural(v.total, 'run')} of {plural(v.workflows, 'workflow')}",
        f"- **Rejected at startup:** {plural(v.rejected, 'run')}",
        f"- **Status:** {status}",
        "",
    ]

    if v.groups:
        lines += [
            "GitHub ends a run as `startup_failure` when it refuses the workflow "
            "before any job starts. The run has no jobs and no log, and the API "
            "gives that conclusion without the reason. The reason is an annotation "
            "at the top of the run's page, so open a run below to read it.",
            "",
        ]
    else:
        lines += ["No run in the window was rejected at startup.", ""]

    for g in v.groups:
        lines += [f"## `{g.path}` on `{g.event}`", ""]
        if g.still_rejected:
            lines.append("**Still rejected.** The newest run on this trigger did not start.")
        else:
            state = g.newest.conclusion if g.newest.status == "completed" else "in progress"
            lines.append(
                f"**Started since.** A later run on this trigger ({stamp(g.newest.created)} UTC, "
                f"`{state}`) was accepted."
            )
        first, last = g.rejected[-1].created, g.rejected[0].created
        span = (f"at {stamp(last)} UTC" if len(g.rejected) == 1
                else f"from {stamp(first)} to {stamp(last)} UTC")
        lines += ["", f"{plural(len(g.rejected), 'rejected run')} in the window, {span}. Newest first:", "",
                  "| Created (UTC) | Run |", "|---|---|"]
        for r in g.rejected[:ROWS_PER_GROUP]:
            lines.append(f"| {stamp(r.created)} | [{r.id}](https://github.com/{repo}/actions/runs/{r.id}) |")
        hidden = len(g.rejected) - ROWS_PER_GROUP
        if hidden > 0:
            lines += ["", f"The {plural(hidden, 'older rejected run')} in the window "
                          f"{'is' if hidden == 1 else 'are'} not listed."]
        if g.path in NOTES:
            lines += ["", NOTES[g.path]]
        lines.append("")

    for path in v.missing:
        lines += [f"## `{path}` has no run in the window", "", EXPECT_RUNS[path], ""]

    lines.append(
        f"This report reads ACTION NEEDED while the newest run on any workflow trigger is "
        f"a rejection, while any run was rejected in the last {RECENT_HOURS} hours, or while "
        f"a workflow that runs every week has no run in the window."
    )
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------
# Fetching the run list
# --------------------------------------------------------------------------

PageFn = Callable[[str, int], dict]

# Only these fields leave the API response. Titles, branch names and actor
# names are dropped before this process reads them.
SLIM = "{total_count, runs: [.workflow_runs[] | {id, path, event, status, conclusion, created_at}]}"


def gh_page(repo: str, page: int) -> dict:
    """One page of the repository's runs, newest first, through the gh CLI."""
    endpoint = RUNS_ENDPOINT.format(repo=repo, per_page=PER_PAGE, page=page)
    detail = ""
    for attempt in range(3):
        if attempt:
            time.sleep(5 * attempt)
        try:
            p = subprocess.run(["gh", "api", endpoint, "--jq", SLIM],
                               capture_output=True, text=True, timeout=120)
        except FileNotFoundError:
            raise CannotJudge("the gh CLI is not installed") from None
        except subprocess.TimeoutExpired:
            detail = "timed out"
            continue
        if p.returncode == 0:
            try:
                return json.loads(p.stdout)
            except json.JSONDecodeError:
                detail = "the answer was not JSON"
                continue
        said = (p.stderr or p.stdout).strip().splitlines()
        detail = said[-1][:200] if said else "no output"
    raise CannotJudge(f"could not list the runs (page {page}): {detail}")


def fetch_runs(repo: str, now: dt.datetime, page_fn: PageFn) -> list[dict]:
    """Every run created inside the window, or CannotJudge when some may be missing.

    Pages are read newest first until one holds no run inside the window.
    """
    cutoff = now - dt.timedelta(days=LOOKBACK_DAYS)
    found: dict[int, dict] = {}
    for page in range(1, MAX_PAGES + 1):
        data = page_fn(repo, page)
        runs = data.get("runs") if isinstance(data, dict) else None
        count = data.get("total_count") if isinstance(data, dict) else None
        if not isinstance(runs, list) or not isinstance(count, int) or isinstance(count, bool):
            raise CannotJudge(f"page {page} of the run listing has an unexpected shape")
        if not runs:
            return list(found.values())          # the end of the repository's history
        if len(runs) < PER_PAGE and page * PER_PAGE < count:
            raise CannotJudge(
                f"page {page} of the run listing came back short ({len(runs)} of {PER_PAGE}) "
                f"with {count} runs counted, so some may be missing"
            )
        inside = False
        for item in runs:
            run_id, created = id_and_time(item)
            # A run that starts while pages are being read moves the rest down
            # by one, which repeats a run across two pages. Keying on the id
            # keeps one copy.
            found[run_id] = item
            inside = inside or created >= cutoff
        if not inside:
            return list(found.values())
    raise CannotJudge(
        f"the window still had runs after {MAX_PAGES} pages of {PER_PAGE}. "
        "Raise MAX_PAGES if the repository now starts that many"
    )


def assess(repo: str, now: dt.datetime, page_fn: PageFn = gh_page) -> Verdict:
    if not REPO_RE.match(repo):
        raise CannotJudge(f"not a repository name: {repo!r}")
    return judge(parse_runs(fetch_runs(repo, now, page_fn)), now)


# --------------------------------------------------------------------------
# Self-test
# --------------------------------------------------------------------------

def self_test() -> int:
    """Planted cases both ways. The fetcher is replaced, so nothing is contacted."""
    failed = 0

    def check(ok: bool, what: str) -> None:
        nonlocal failed
        failed += not ok
        print(f"  {'ok  ' if ok else 'FAIL'} {what}")

    now = dt.datetime(2026, 3, 10, 6, 0, tzinfo=dt.timezone.utc)
    repo = "example-org/example-repo"
    review = SECURITY_REVIEW
    other = ".github/workflows/validate-html.yml"
    ids = iter(range(1000, 100000))
    # The conclusion as GitHub writes it, spelled out here and not taken from
    # REJECTED, so a change to that constant fails these cases.
    planted_rejection = "startup_failure"

    def mk(path: str, event: str, conclusion: object, hours_ago: float,
           status: str = "completed", **extra: object) -> dict:
        created = now - dt.timedelta(hours=hours_ago)
        return {"id": next(ids), "path": path, "event": event, "status": status,
                "conclusion": conclusion, "created_at": created.strftime("%Y-%m-%dT%H:%M:%SZ"), **extra}

    def verdict(raw: list[dict]) -> Verdict:
        return judge(parse_runs(raw), now)

    def top(v: Verdict) -> Group:
        """The first group, or a blank one, so a detector that goes silent fails its cases one by one."""
        blank = Run(0, "", "", "", "", now)
        return v.groups[0] if v.groups else Group("", "", [blank], blank)

    def refuses(fn: Callable[[], object]) -> bool:
        try:
            fn()
        except CannotJudge:
            return True
        return False

    # Background traffic: the review ran and was accepted, so EXPECT_RUNS is met.
    healthy = [mk(review, "pull_request_target", "skipped", 30),
               mk(review, "pull_request_target", "success", 20),
               mk(other, "push", "success", 10),
               mk(other, "push", "failure", 9),
               mk(other, "pull_request", "cancelled", 8),
               mk(other, "pull_request", "action_required", 7)]

    # 1. A rejected run that is the newest on its trigger.
    v = verdict(healthy + [mk(review, "pull_request_target", planted_rejection, 3)])
    report = build_report(v, repo)
    check(v.action_needed and v.rejected == 1 and top(v).still_rejected,
          "a startup_failure that is the newest run on its trigger is reported as still rejected")
    check(ACTION_MARKER in report and "**Still rejected.**" in report,
          "its report carries the marker the tracking issue step looks for")
    check(f"](https://github.com/{repo}/actions/runs/{top(v).rejected[0].id})" in report,
          "the rejected run is linked to its run page")
    check(NOTES[review] in report, "the security review's section says what to do about the gap")

    # 2. Control: nothing rejected.
    v = verdict(healthy)
    report = build_report(v, repo)
    check(not v.action_needed and v.rejected == 0 and not v.groups,
          "control: skipped, success, failure, cancelled and action_required runs pass")
    check(ACTION_MARKER not in report and "- **Status:** OK" in report
          and "No run in the window was rejected at startup." in report,
          "control: a healthy report reads OK and does not carry the marker")
    check(not verdict(healthy + [mk(other, "push", "failure", 1)]).rejected,
          "control: an ordinary failure is not a startup failure")

    # 3. An empty list is refused, with or without old runs outside the window.
    check(refuses(lambda: verdict([])), "an empty run list is refused, not passed as healthy")
    check(refuses(lambda: verdict([mk(review, "pull_request_target", "success", 24 * LOOKBACK_DAYS + 1)])),
          "a list whose only runs are older than the window is refused the same way")

    # 4. Rejected, then a later run on the same trigger started.
    young = healthy + [mk(review, "pull_request_target", planted_rejection, RECENT_HOURS - 1),
                       mk(review, "pull_request_target", "skipped", 2)]
    v = verdict(young)
    report = build_report(v, repo)
    check(v.action_needed and not top(v).still_rejected and "**Started since.**" in report,
          "a rejection younger than RECENT_HOURS is reported even after a later run started")
    old = healthy + [mk(review, "pull_request_target", planted_rejection, RECENT_HOURS + 1),
                     mk(review, "pull_request_target", "skipped", 2)]
    v = verdict(old)
    report = build_report(v, repo)
    check(not v.action_needed and v.rejected == 1 and ACTION_MARKER not in report
          and "**Started since.**" in report,
          "control: an older rejection followed by a normal start reads OK and stays listed")

    # 5. Triggers are judged apart.
    split = healthy[2:] + [mk(review, "pull_request_target", planted_rejection, RECENT_HOURS + 20),
                           mk(review, "workflow_dispatch", "success", 2)]
    v = verdict(split)
    check(v.action_needed and top(v).still_rejected and top(v).event == "pull_request_target",
          "a manual run that started does not clear a rejection on pull_request_target")

    # 6. A queued run has not been accepted yet. healthy[2:] leaves out the
    # review's accepted runs, so the planted run is the only later one.
    queued = healthy[2:] + [mk(review, "pull_request_target", planted_rejection, RECENT_HOURS + 20),
                            mk(review, "pull_request_target", None, 1, status="queued")]
    check(verdict(queued).action_needed and top(verdict(queued)).still_rejected,
          "a later run that is only queued does not count as a start")
    running = healthy[2:] + [mk(review, "pull_request_target", planted_rejection, RECENT_HOURS + 20),
                             mk(review, "pull_request_target", None, 1, status="in_progress")]
    v = verdict(running)
    check(not v.action_needed and "`in progress`" in build_report(v, repo),
          "control: a later run that is in progress does count as a start")

    # 7. Any workflow is covered, not only the security review.
    v = verdict(healthy + [mk(other, "schedule", planted_rejection, RECENT_HOURS + 30)])
    check(v.action_needed and top(v).path == other and NOTES[review] not in build_report(v, repo),
          "a rejected run of another workflow is reported, without the security review's note")

    # 8. An expected workflow with no run at all.
    v = verdict(healthy[2:])
    report = build_report(v, repo)
    check(v.action_needed and v.missing == [review] and v.rejected == 0,
          "the security review having no run in the window is reported, not read as healthy")
    check(ACTION_MARKER in report and f"## `{review}` has no run in the window" in report
          and EXPECT_RUNS[review] in report,
          "its report carries the marker and says what to check")

    # 9. Text a stranger controls never reaches the report.
    hostile = healthy + [
        mk("`.github/workflows/x.yml` @everyone [see](https://evil.example/)", "pull_request", planted_rejection, 2,
           head_branch="@victim", display_title="<img src=x onerror=alert(1)>", name="# Urgent"),
        mk(other, "push`\n# Heading @everyone", planted_rejection, 2),
        mk(review, "pull_request_target", planted_rejection, 5),
        mk(review, "pull_request_target", "ok](https://evil.example/) @everyone", 1),
    ]
    v = verdict(hostile)
    report = build_report(v, repo)
    check(v.rejected == 3 and v.action_needed, "runs with a hostile path or event are still counted")
    check(not any(s in report for s in ("@everyone", "@victim", "evil.example", "<img", "Urgent", "# Heading")),
          "no planted mention, link, tag or heading from a run's fields is in the report")
    check(WITHHELD_PATH in report and f"on `{WITHHELD_WORD}`" in report and f"UTC, `{WITHHELD_WORD}`)" in report,
          "a placeholder stands where a path, an event and a conclusion were refused")
    outside_code = re.sub(r"`[^`\n]*`", "", report)
    check(outside_code.count("](") == 3 and outside_code.count(f"](https://github.com/{repo}/actions/runs/") == 3,
          "the only links are the three run links this tool built")
    check(refuses(lambda: build_report(v, "example-org/repo](https://evil.example/")),
          "a repository name that is not one is refused before a link is built from it")

    # 10. Entries the API should never return.
    check(refuses(lambda: verdict(healthy + [{"path": other, "event": "push", "created_at": "2026-03-10T00:00:00Z"}])),
          "a run without a numeric id is refused")
    check(refuses(lambda: verdict(healthy + [mk(other, "push", "success", 1) | {"created_at": "yesterday"}])),
          "a run without a readable created_at is refused")

    # 11. Long lists are cut per trigger, and the count still covers them all.
    many = healthy + [mk(review, "pull_request_target", planted_rejection, 1 + n) for n in range(ROWS_PER_GROUP + 5)]
    v = verdict(many)
    report = build_report(v, repo)
    check(v.rejected == ROWS_PER_GROUP + 5 and report.count("/actions/runs/") == ROWS_PER_GROUP
          and "The 5 older rejected runs in the window are not listed." in report,
          "a long list shows ROWS_PER_GROUP rows and says how many it left out")

    # 12. The fetcher: paging, repeats, and listings that are not whole.
    asked: list[int] = []

    def pages(*chunks: list[dict], total: int | None = None) -> PageFn:
        count = sum(len(c) for c in chunks) if total is None else total

        def page_fn(_repo: str, page: int) -> dict:
            asked.append(page)
            return {"total_count": count, "runs": chunks[page - 1] if page <= len(chunks) else []}
        return page_fn

    def full(first_hours_ago: float, step: float = 0.01) -> list[dict]:
        """A full page of accepted runs, newest first, starting that long ago."""
        return [mk(other, "push", "success", first_hours_ago + n * step) for n in range(PER_PAGE)]

    week = 24 * LOOKBACK_DAYS
    planted = mk(review, "pull_request_target", planted_rejection, 30)
    page1, page2 = full(1), [planted] + full(40)[1:]
    straddle = full(week - 0.5)                    # starts inside the window, ends outside it
    outside, never = full(week + 5), full(week + 50)

    asked.clear()
    got = fetch_runs(repo, now, pages(page1, page2, straddle, outside, never))
    check(asked == [1, 2, 3, 4] and planted in got,
          "pages are read until one holds no run inside the window, and no further")
    v = assess(repo, now, pages(page1, page2, straddle, outside, never))
    check(v.rejected == 1 and v.total < 3 * PER_PAGE and v.total > 2 * PER_PAGE,
          "end to end: a rejection planted on the second page comes out of assess(), "
          "and runs older than the window are dropped")
    repeat = page1[-1:] + page2[:-1]
    check(len(fetch_runs(repo, now, pages(page1, repeat, outside))) == 2 * PER_PAGE + PER_PAGE - 1,
          "a run repeated across two pages is kept once")
    check(refuses(lambda: fetch_runs(repo, now, pages(page1, page2[:50], outside, total=5000))),
          "a page that comes back short before the end of the listing is refused")
    check(len(fetch_runs(repo, now, pages(page1, page2[:50]))) == PER_PAGE + 50,
          "control: a short last page is the end of the listing, not an error")
    check(refuses(lambda: fetch_runs(repo, now, lambda *_: {"workflow_runs": page1})),
          "an answer in an unexpected shape is refused")
    check(refuses(lambda: fetch_runs(repo, now, lambda *_: {"total_count": 10 ** 6, "runs": full(1)})),
          "a window that never ends is refused after MAX_PAGES, not cut short")
    check(refuses(lambda: assess(repo, now, pages())),
          "end to end: a listing with no runs at all is refused")
    check(refuses(lambda: assess(repo, now, pages(outside, never))),
          "end to end: a listing with no run inside the window is refused")
    check(refuses(lambda: assess("not a repo", now, pages(page1))), "a repository name that is not one is refused")

    query = RUNS_ENDPOINT.partition("?")[2]
    check(sorted(part.partition("=")[0] for part in query.split("&")) == ["page", "per_page"],
          "the run listing is asked for without a filter, which would leave rejected runs out")

    # 13. The marker written here is the marker the workflow passes on.
    try:
        host = HOST_WORKFLOW.read_text(encoding="utf-8")
    except OSError:
        host = ""
    check(f"stale-marker: '{ACTION_MARKER}'" in host and "tools/check_workflow_startup.py" in host,
          f"{HOST_WORKFLOW.relative_to(REPO_ROOT)} runs this tool and passes ACTION_MARKER as its stale-marker")

    print("self-test:", "FAILED" if failed else "all cases handled")
    return 1 if failed else 0


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY") or DEFAULT_REPO,
                        help="owner/name to read (default: $GITHUB_REPOSITORY, else %(default)s)")
    parser.add_argument("--output", default=None, help="write the report to this file (default: stdout)")
    parser.add_argument("--check", action="store_true", help="exit 1 when the report says ACTION NEEDED")
    parser.add_argument("--self-test", action="store_true", help="run the planted cases and exit; contacts nothing")
    args = parser.parse_args()

    if args.self_test:
        return self_test()

    try:
        verdict = assess(args.repo, dt.datetime.now(dt.timezone.utc))
        report = build_report(verdict, args.repo)
    except CannotJudge as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
    else:
        sys.stdout.write(report)
    print(
        f"{plural(verdict.total, 'run')} read, {verdict.rejected} rejected at startup, "
        f"{len(verdict.missing)} expected workflow(s) without a run: "
        f"{'ACTION NEEDED' if verdict.action_needed else 'OK'}",
        file=sys.stderr,
    )
    return 1 if args.check and verdict.action_needed else 0


if __name__ == "__main__":
    sys.exit(main())
