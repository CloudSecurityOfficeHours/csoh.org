# Recap Source Editing Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A recap under review is edited in one file, `meetings/src/YYYY-MM-DD.md`, and every generated copy is rebuilt from it, in CI on save or locally with one command.

**Architecture:** `add_meeting.py` writes and reads the source file. A new tool, `tools/rebuild_recaps.py`, owns the set of source files and the downstream chain. `publish-recaps.yml` calls that tool and links the files from the pull request body; a new `rebuild-recaps.yml` runs it when a source file is pushed to the pull request branch.

**Tech Stack:** Python standard library, git, GitHub Actions. Tests are each tool's `--self-test` with planted cases, the convention in `tools/`.

**Spec:** `docs/superpowers/specs/2026-12-28-recap-source-editing-design.md`

## Global Constraints

- Source path: `meetings/src/YYYY-MM-DD.md`. Pull request branch: `publish-meeting-recaps`. Base ref: `origin/main`.
- A source file holds only text the page would hold: it is written after `clean_text()` and the roster guards.
- A filename counts as a source only when it matches `^\d{4}-\d{2}-\d{2}\.md$`.
- No Zoom text in the pull request body or in workflow annotations.
- No CI-skip token in any commit message. No em dashes, en dashes or spaced hyphens used as dashes in prose.
- Comments and docs state the current rule and its reason, with no history.
- Workflow actions are pinned by commit SHA, copied from `publish-recaps.yml`.
- Stage explicit paths. Do not push.

## Review Focus

1. An edited source with no `## Quick recap` section: the rebuild exits non-zero, names the file, and writes nothing. (Task 2 self-test, Task 6 control.)
2. A headline holding `<`, `&` and quotes: it survives the source round trip unchanged and is escaped on the page. (Task 1 self-test.)
3. A filename on the pull request branch that is not a date (`../x.md`, `notes.md`): carry-over, prune and edit links ignore it. (Task 2 self-test.)
4. A source saved with CRLF line endings, an empty `Headline:`, or `Tags:` with stray commas and repeats: parsed as LF, default headline, de-duplicated tags. (Task 1 self-test.)
5. A topic paragraph that starts with `Headline:`: it stays topic text. (Task 1 self-test.)

---

### Task 1: Source file in `add_meeting.py`

**Files:**
- Modify: `tools/add_meeting.py`, `tools/ADD_MEETING_README.md`

**Interfaces:**
- Produces: `SOURCE_DIR: Path` (`MEETINGS_DIR / "src"`); `source_path(iso: str) -> Path`; `parse_source_meta(raw: str) -> tuple[str | None, list[str] | None]` (headline, tags; `None` when the line is absent or empty); `render_source(meeting: dict, headline: str) -> str`; CLI flag `--write-source`.

- [ ] **Step 1: Write the failing self-test** `_source_self_test() -> int`, called from `run_self_test()`. Cases:
  - round trip: for a meeting with tags `["AI", "Supply Chain"]`, headline `Tom & "Jerry" <b>`, `parse_markdown_note(render_source(m, hl))` returns the same date, recap and topics, and `parse_source_meta` returns the same headline and tags;
  - `render_source` is stable: rendering the re-parsed meeting gives the same text;
  - CRLF input parses the same as LF;
  - `Headline:` with nothing after it gives `None`; `Tags: AI,, ai , AI,Community` gives `["AI", "ai", "Community"]` (exact-match de-duplication, order kept);
  - a topic body starting `Headline: not meta` leaves the headline `None` and keeps the body;
  - a recap containing an email address is written as `one attendee`.
- [ ] **Step 2: Run** `python3 tools/add_meeting.py --self-test`. Expected: fails on the missing functions.
- [ ] **Step 3: Implement.** `parse_source_meta` reads only lines between the `# CSOH <date>` heading and the next heading, matching `^(Headline|Tags):\s*(.*)$` case-insensitively. `render_source` layout: title, blank, `Headline:`, `Tags:` (comma and space separated, no month tag), then `## Quick recap` and one `## <heading>` per topic, each followed by a blank line, the text on one line, and a blank line. In `main()`: file headline and tags apply when `--headline` or `--tag` are not given; with `--write-source`, write `source_path(iso)` (creating `SOURCE_DIR`) and print its path.
- [ ] **Step 4: Run** the self-test. Expected: every line starts with a check mark, exit 0.
- [ ] **Step 5: Document** `--write-source` and the file format in `tools/ADD_MEETING_README.md`.
- [ ] **Step 6: Commit** `tools/add_meeting.py tools/ADD_MEETING_README.md`.

### Task 2: `tools/rebuild_recaps.py`

**Files:**
- Create: `tools/rebuild_recaps.py`, `tools/REBUILD_RECAPS_README.md`
- Modify: `.github/workflows/lint.yml` (self-test list), `tools/README.md`, `README.md` (tools table and "Adding a New Meeting Recap")

**Interfaces:**
- Consumes: `add_meeting.SOURCE_DIR`, `add_meeting.py --write-source`.
- Produces: CLI as in the spec (`[DATE...]`, `--downstream PAGE...`, `--og`, `--carry-over REF`, `--prune`, `--edit-links`, `--base REF` default `origin/main`, `--branch NAME` default `publish-meeting-recaps`, `--self-test`). Functions, each taking `repo: Path`: `source_dates(repo) -> list[str]`; `on_base(repo, base, iso) -> bool` (`git cat-file -e <base>:meetings/<iso>.html`); `under_review(repo, base) -> list[str]`; `carry_over(repo, ref) -> list[str]`; `prune(repo, base) -> list[str]`; `edit_links(repo, base, slug, branch) -> list[str]`; `downstream_commands(pages: list[str], og: bool) -> list[list[str]]`.

- [ ] **Step 1: Write the failing self-test.** It builds a throwaway git repository in a temp directory with a `base` branch holding `meetings/2026-01-02.html` and a `pr` branch holding sources for `2026-01-02`, `2026-01-09` and a file `notes.md`. Assertions:
  - `under_review` is `["2026-01-09"]`;
  - `prune` deletes only `2026-01-02.md`; with the plant removed (no merged source) it deletes nothing;
  - `carry_over(repo, "pr")` on the base checkout writes only `2026-01-09.md`, and returns `[]` for a ref that does not exist;
  - `edit_links` gives exactly `- [Edit the 2026-01-09 recap](https://github.com/o/r/edit/publish-meeting-recaps/meetings/src/2026-01-09.md)`;
  - `downstream_commands(["meetings/2026-01-09.html"], og=False)` names, in order: `build_meetings_search_index.py`, `inject_meeting_topic_links.py --pages meetings/2026-01-09.html`, `inject_session_blocks.py`, `sync_counts.py`, `sync_glossary_usage.py`; with `og=True` it ends with `generate_meeting_og_images.py --pages ...`;
  - a date argument that is not `YYYY-MM-DD` is refused.
- [ ] **Step 2: Run** `python3 tools/rebuild_recaps.py --self-test`. Expected: fails.
- [ ] **Step 3: Implement.** Rebuild runs `add_meeting.py <source> --write-source` in ascending date order, stops at the first non-zero exit and prints `::error file=<source>::` when `GITHUB_ACTIONS` is set, then runs `downstream_commands`. `--downstream` with no pages and a rebuild with no sources under review both print a line and exit 0. A headline over 52 characters prints a warning naming the length.
- [ ] **Step 4: Run** the self-test. Expected: exit 0.
- [ ] **Step 5: Register.** Add the tool to the `self-tests` loop in `lint.yml`; add its row to `tools/README.md` and the README tools table; add an "editing a recap under review" bullet to README's "Adding a New Meeting Recap"; write `tools/REBUILD_RECAPS_README.md`.
- [ ] **Step 6: Run** `python3 tools/check_readme_coverage.py --check` and `ruff check tools/rebuild_recaps.py tools/add_meeting.py`. Expected: both pass.
- [ ] **Step 7: Commit** the files above.

### Task 3: The backfill reuses a carried source

**Files:**
- Modify: `tools/backfill_zoom_summaries.py`, `tools/BACKFILL_ZOOM_SUMMARIES_README.md`

**Interfaces:**
- Consumes: `add_meeting.source_path`, `--write-source`.

- [ ] **Step 1: Write the failing self-test case** for `plan_dates(candidates: set[str], on_page: set[str], sources: set[str], replace_existing: bool) -> list[tuple[str, bool]]` (date, reuse-source): a source for an unpublished date is reused; a source whose date has no Zoom candidate is still planned; with `replace_existing` nothing is reused; a published date with a source is skipped.
- [ ] **Step 2: Run** `python3 tools/backfill_zoom_summaries.py --self-test`. Expected: fails.
- [ ] **Step 3: Implement** `plan_dates` and use it in `main()`. A reused date skips the Zoom fetch and tag inference, runs `add_meeting.py <source> --write-source` with no `--tag`, and still goes through `chatter_findings`. A fetched date runs `add_meeting.py` with `--write-source` added. `--limit` applies to the planned list.
- [ ] **Step 4: Run** the self-test. Expected: exit 0.
- [ ] **Step 5: Update the README**: replace the "staged markdown is at /tmp" guidance for fixing a recap with the source file and the rebuild.
- [ ] **Step 6: Commit.**

### Task 4: `publish-recaps.yml`

**Files:**
- Modify: `.github/workflows/publish-recaps.yml`

- [ ] **Step 1:** Before the backfill step add "Carry over edited recap sources": `git fetch origin publish-meeting-recaps` tolerated when the branch is absent, then `python3 tools/rebuild_recaps.py --carry-over origin/publish-meeting-recaps`.
- [ ] **Step 2:** Replace the five downstream steps (search index through glossary usage) with one step running `python3 tools/rebuild_recaps.py --downstream "${PAGE_ARGS[@]}"`, keeping the `PAGES` environment hand-off and the array split.
- [ ] **Step 3:** After it add "Remove sources of merged recaps": `python3 tools/rebuild_recaps.py --prune`, under the same `count != '0'` condition, so a week with no recap opens no pull request.
- [ ] **Step 4:** In "Identify new recaps" write an `edit` output from `python3 tools/rebuild_recaps.py --edit-links`, with a random delimiter, and put it at the top of the pull request body under "Edit a recap". Rewrite the warning text and the closing paragraph of the checklist to name the edit link and the rebuild instead of the staged markdown.
- [ ] **Step 5: Run** `actionlint .github/workflows/publish-recaps.yml`, `zizmor .github/workflows/publish-recaps.yml`, `yamllint .github/workflows/publish-recaps.yml`. Expected: no new findings against the same commands on `origin/main`'s copy.
- [ ] **Step 6: Commit.**

### Task 5: `rebuild-recaps.yml` and its registration

**Files:**
- Create: `.github/workflows/rebuild-recaps.yml`
- Modify: `DEVELOPMENT.md` (Workflows at a Glance), `README.md` (the sentence naming unlisted workflows), `SECURITY.md` (workflow auth table), `ARCHITECTURE.md` (repo map), `CLAUDE.md` (Generated content table), count markers via `tools/sync_counts.py`

- [ ] **Step 1: Write the workflow.** Triggers: `push` to `publish-meeting-recaps` with `paths: ['meetings/src/*.md']`, and `workflow_dispatch`. `permissions: contents: read`. `concurrency: group: publish-recaps`, `cancel-in-progress: false`. One job, `runs-on: ubuntu-24.04`, `timeout-minutes: 20`, `if: github.ref == 'refs/heads/publish-meeting-recaps' && github.actor != 'csoh-github-ci[bot]'`. Steps: mint the App token with `permission-contents: write` only; checkout `ref: publish-meeting-recaps` with that token and `fetch-depth: 0`; set up Python; `python3 tools/rebuild_recaps.py`; the OG step from `publish-recaps.yml` with `continue-on-error: true`, its pages taken from `--edit-links`-independent output (`python3 tools/rebuild_recaps.py --list-pages`); commit and push when `git status --porcelain` is non-empty, message `content: rebuild meeting recaps from edited sources`.
- [ ] **Step 2: Run** `actionlint`, `zizmor` and `yamllint` on the file. Expected: clean.
- [ ] **Step 3: Register.** Add the row to DEVELOPMENT.md and SECURITY.md, name it in README's unlisted-workflows sentence, add `meetings/src/` and the workflow to ARCHITECTURE.md, add the Generated content row to CLAUDE.md, run `python3 tools/sync_counts.py` and keep only the workflow-count changes.
- [ ] **Step 4: Run** `python3 tools/rotate_secrets.py audit --check`, `python3 tools/check_readme_coverage.py --check`, `python3 tools/sync_counts.py --check`. Expected: all pass.
- [ ] **Step 5: Commit.**

### Task 6: End-to-end check in a throwaway worktree

- [ ] **Step 1:** `git worktree add <scratchpad>/e2e HEAD`. In it, write a note for a date after the newest recap and publish it with `add_meeting.py --write-source` plus `rebuild_recaps.py`.
- [ ] **Step 2: Control.** `git grep -c` the original headline: record every file that holds it.
- [ ] **Step 3:** Change `Headline:` and one sentence of the quick recap in the source, run `python3 tools/rebuild_recaps.py`. Expected: the old headline is in no tracked or new file; the new one is in each file from Step 2.
- [ ] **Step 4:** Run the rebuild again. Expected: `git status --porcelain` output is identical to after Step 3 and `git diff` is unchanged.
- [ ] **Step 5: Plant.** Delete the `## Quick recap` heading. Expected: non-zero exit naming the file, and no file changed since Step 4. Restore.
- [ ] **Step 6:** `./tools/stage_site.sh <scratchpad>/dist` and confirm `meetings/src` is absent from it; control: `meetings/<date>.html` is present.
- [ ] **Step 7:** Remove the worktree.
