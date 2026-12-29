# Weekly Documentation Review Pull Request Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The weekly review opens one pull request with its fixes applied, and lists what is left in the description.

**Architecture:** `tools/docs_review.py` owns every decision a script can make: parsing findings, vetting edits, applying them behind the site gates, carrying state, writing the pull request body. `weekly-docs-review.yml` runs the two models and hands their output to that tool as data.

**Tech Stack:** Python standard library, git, GitHub Actions, `claude-code-action` with `--json-schema`. Tests are the tool's `self-test` with planted cases, the convention in `tools/`.

**Spec:** `docs/superpowers/specs/2026-12-28-docs-review-pull-request-design.md`

## Global Constraints

- Branch `docs-review/weekly`, base `main`, never auto-merged, nothing deleted.
- The jobs that run a model hold a read-only token, no `id-token: write`, no `environment:`, no `Bash(...)` entry.
- The `csoh-ci` token is minted only in `open-pr` and `mechanical`, after every other step.
- Model text reaches a shell only through files or `env:`, never through `${{ }}` in a script.
- Actions are pinned by the commit SHAs already used in the repo.
- No em dash, en dash or spaced hyphen used as a dash. No CI-skip token in a commit message.
- Comments and docs state the current rule and its reason, with no history.

## Review Focus

1. The fixer returns broken or missing JSON: every finding stays open and the run still reports. (Task 1)
2. Text to replace that occurs twice, or no longer occurs: that finding stays open with the reason, the rest apply. (Task 1)
3. A finding whose text holds `@name`, `fixes #12` or an HTML comment: the description notifies nobody and closes nothing. (Task 1)
4. Last week's pull request is still open, merged, or closed unmerged: its edits are kept, dropped, dropped. (Task 1)
5. A gate that already fails on `main`: it is ignored and named, not blamed on every fix. (Task 1)

---

### Task 1: `tools/docs_review.py`

**Files:** Create `tools/docs_review.py`, `tools/DOCS_REVIEW_README.md`. Modify `tools/README.md`, `README.md` (index rows).

**Interfaces:**
- `parse_findings(md: str) -> list[Finding]`; `Finding(id, key, category, text)`; `key` ignores checkbox state, spacing and the not-re-checked mark.
- `vet(finding, edits, root) -> list[str]`: reasons to refuse, empty when allowed.
- CLI: `carry --state DIR --pr-json F --out DIR`, `packet JUDGMENT --out F`, `extract EXECUTION --out F`, `review-packet PACKET FIXES --out F`, `apply --judgment F --fixes F --verdicts F --carry DIR --out DIR`, `finalize --out DIR --pr N`, `self-test`.
- `apply` writes `pr-body.md`, `state.json`, `summary.md` and `has_changes` to `$GITHUB_OUTPUT`.

- [ ] Write the self-test cases for the spec's edit rules and the five Review Focus lines; run, expect failures.
- [ ] Implement until `python3 tools/docs_review.py self-test` passes; `ruff check tools/docs_review.py` is clean.
- [ ] Break one rule at a time in a copy and confirm the self-test fails.
- [ ] Commit.

### Task 2: the workflow

**Files:** Modify `.github/workflows/weekly-docs-review.yml`, `.github/workflows/validate-html.yml` (self-test step).

- [ ] Rebuild the jobs as in the spec's table; remove the issue job and `issues: write`.
- [ ] `actionlint`, `yamllint .` and `zizmor` report nothing new against `main`.
- [ ] Commit.

### Task 3: the documents

**Files:** Modify `docs/EDITORIAL_STANDARDS.md` (sections 4, 7, 8), `SECURITY.md`, `DEVELOPMENT.md`, `README.md`, `CLAUDE.md`, `docs/agent-lessons.md`, `tools/DOCS_CONSISTENCY_README.md`, `tools/check_docs_consistency.py` (docstring).

- [ ] No document still says the findings go to a tracking issue: `git grep -n 'tracking issue'` shows only the other checkers.
- [ ] `check_readme_coverage.py --check`, `check_docs_consistency.py --check` and `sync_counts.py --check` pass.
- [ ] Commit.

### Task 4: prove it on the open issue

- [ ] Run both prompts locally on issue 2382's findings and read every edit.
- [ ] Open the workflow pull request, dispatch the workflow on its branch with `seed_issue`, and read the result.
