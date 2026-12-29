# Resource Suggestion Pull Requests Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A submitted Resource Suggestion issue form becomes a pull request that adds one card to the right category page.

**Architecture:** A checked-in tool turns one issue (as JSON) into either a card on a `resources-<category>.html` page or a decline with a reason. A workflow on `issues: opened` runs the tool, then mints the `csoh-ci` App token and opens the pull request. No model anywhere.

**Tech Stack:** Python 3.11+ standard library, the repo's existing tools (`submit_resource.py`, `vet_new_resources.py`, `check_url_safety.py`, `commit_markers.py`, `stamp_card_ids.py`), GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-28-resource-suggestion-pr-design.md`

## Global Constraints

- No model in the path, no approval, no auto-merge.
- Submitter text never reaches a `run:` script by `${{ }}` interpolation, never reaches a commit message, and reaches the pull request title and body only as the cleaned resource name, the link and the submitter's login.
- Every string that reaches the pull request title or body passes `commit_markers.ci_skip_marker`.
- The App key is named only in a second job, which checks what the first job hands it before it mints the token, with `permission-contents: write` and `permission-pull-requests: write` only.
- The pull request changes exactly one of the eight category pages, by one appended card. It does not commit counts, the search index or SRI stamps.
- At most 10 generated pull requests open at once (branches named `resource-suggestion/issue-<N>`).
- Authored text follows `docs/EDITORIAL_STANDARDS.md`: no em dash, no en dash, no spaced hyphen as a dash. Comments state the current rule and its reason, with no history.

## Review Focus

- A free-text answer that contains a line such as `### URL`: the form is refused as ambiguous, the second heading does not replace the real field. (Task 1 self-test.)
- A resource name or description holding markup (`<script>`, `"` and `>`): the card shows it as text. (Task 1 self-test.)
- A link the site already lists under a different spelling (`http` vs `https`, `www.`, a trailing slash): declined as already listed. (Task 1 self-test.)
- The network is down in the runner: the job fails with no comment and no decline, so a good link is not reported as dead. (Task 1 self-test for the control fetch.)
- The same issue run twice by hand: the branch is rebuilt on current main and the same pull request is updated, with no second one. (Task 4 dry run reads the branch name; `create-pull-request` owns the rest.)

---

### Task 1: The tool

**Files:**
- Create: `tools/resource_issue_to_card.py`
- Modify: `.github/workflows/lint.yml` (add the tool to the self-test list), `tools/README.md`, `README.md` (tool tables)

**Interfaces:**
- Consumes: `create_resource_html`, `insert_card` from `submit_resource.py`; `find_cards`, `load_removed`, `removed_reason`, `fetch`, `with_retry`, `require_network`, `VetError` from `vet_new_resources.py`; `is_public_web_url` from `generate_preview.py`; `URLSafetyChecker` from `check_url_safety.py`; `ci_skip_marker` from `commit_markers.py`; `CATEGORY_META` from `sync_counts.py`.
- Produces:
  - `FORM_CATEGORIES: dict[str, str | None]`, the form's nine dropdown options mapped to a category id, `"Not sure"` to `None`.
  - `FORM_TAGS: tuple[str, ...]`, the form's 21 checkbox labels.
  - `LIMITS = {"name": 100, "url": 500, "description": 600}`.
  - `class Decline(Exception)` with `.code` and `.detail`.
  - `parse_form(body: str) -> dict[str, str] | None`: sections keyed by heading; `None` when the body lacks `Resource name` or `URL`; raises `Decline("ambiguous-form")` for a repeated known heading.
  - `convert(issue: dict, pages: dict[str, str], removed: list[dict], probe, category: str | None = None) -> Result`, pure apart from `probe`.
  - `Result(outcome, code, page, html, title, pr_body, comment)` where `outcome` is `skip`, `declined` or `card`.
  - CLI: `--issue-json FILE [--category SLUG] [--github-output FILE] [--pr-body FILE] [--comment FILE] [--summary FILE]`, and `--self-test`. Step outputs: `outcome`, `code`, `page`, `title`, `issue`. Exit 0 for any outcome; non-zero when a page or the removed list cannot be read, the grid end is not found, or the control fetch fails.
  - Decline codes: `not-sure`, `missing-field`, `ambiguous-form`, `too-long`, `bad-url`, `shortener`, `already-listed`, `removed`, `blocked`, `did-not-load`, `ci-skip-marker`.

- [ ] **Step 1: Write `self_test()` first**, with a fake `probe`, covering: a real past submission body gives a card on the chosen page with the lead tag and the checked tags; a body with no form headings gives `skip`; each decline code above from one planted input; `--category` overrides "Not sure"; markup in the name and description is escaped in the card and absent from the pull request body; `http://www.example.com/a/` is already listed when the page links `https://example.com/a`; the same title on any page is already listed; a failed control fetch raises `VetError`; `FORM_CATEGORIES` and `FORM_TAGS` equal the options read from `.github/ISSUE_TEMPLATE/resource_suggestion.yml`, and the category ids equal `CATEGORY_META`'s keys.
- [ ] **Step 2: Run it and see it fail.** `python3 tools/resource_issue_to_card.py --self-test` exits non-zero.
- [ ] **Step 3: Implement** until the self-test passes. Field cleaning removes Unicode categories Cc and Cf and collapses whitespace. The description is used for both the card's `<p>` and its `data-tooltip`.
- [ ] **Step 4: Control.** Break one rule (drop the duplicate check), confirm the self-test fails, restore.
- [ ] **Step 5: Register and commit.** Add the tool to the self-test loop in `lint.yml` and a row in both tool tables. `ruff check tools/resource_issue_to_card.py`. Commit by path.

### Task 2: The workflow

**Files:**
- Create: `.github/workflows/resource-suggestion-pr.yml`
- Modify: `DEVELOPMENT.md` (Workflows at a Glance), `README.md` (automation section), `SECURITY.md` (workflow credential and untrusted-input tables), `CLAUDE.md` (Workflow security)

**Interfaces:**
- Consumes: the tool's CLI and step outputs from Task 1.
- Produces: branch `resource-suggestion/issue-<N>`, pull request titled from the `title` output, body from the tool's file with `Closes #<N>`.

- [ ] **Step 1: Write the workflow** as the spec's Design section lays it out: triggers `issues: [opened]` and `workflow_dispatch` (inputs `issue`, `category`); concurrency group per issue number; a first job with no secret (checkout, fetch issue by number, run tool, stamp, hand the page and the pull request body on as an artifact) and a second job that holds the App key (checkout, take the page and check what changed, count open generated pull requests, mint token, create pull request, comment). Pin every action to the SHAs `update-resources.yml` uses. Comment it line by line in the style of the other workflows.
- [ ] **Step 2: Lint.** `actionlint .github/workflows/resource-suggestion-pr.yml` and `yamllint .github/workflows/resource-suggestion-pr.yml` both clean; `python3 tools/rotate_secrets.py audit --check` still passes.
- [ ] **Step 3: Docs and commit.** Add the workflow to the four docs, run `python3 tools/sync_counts.py` for the workflow count and keep only the count changes in the docs touched, then `python3 tools/check_readme_coverage.py --check`. Commit by path.

### Task 3: Copy

**Files:**
- Modify: `.github/ISSUE_TEMPLATE/resource_suggestion.yml`, `contribute.html`, `contribute-resources.html`, `faq.html`, `CONTRIBUTING_RESOURCES.md`

- [ ] **Step 1: Edit** each place that says a maintainer adds the card so it says the form opens a pull request that a maintainer reviews. Keep the form's field headings unchanged (the tool parses them).
- [ ] **Step 2: Regenerate and check.** `python3 tools/check_faq_jsonld_parity.py --fix`, then `--check`; `python3 tools/check_csp.py`; `python3 tools/resource_issue_to_card.py --self-test` (the form still matches the tool).
- [ ] **Step 3: Commit by path**, leaving out anything main regenerates.

### Task 4: Verify end to end

- [ ] **Step 1: Dry run on a real issue with the network.** Fetch a past submission with `gh api`, run the tool against it in a scratch copy of the tree, and read the card, the pull request body and the comment.
- [ ] **Step 2: Run the pull request gates locally** on the result: `stamp_card_ids.py --check`, `check_csp.py`, the HTML validator used by `validate-html.yml` on the edited page.
- [ ] **Step 3: Confirm the branch holds nothing main regenerates** with the three commands in `docs/agent-lessons.md`.
- [ ] **Step 4: Fresh review** of the whole branch by a reviewer that has not seen this session.
