# Site Editor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A local web editor that shows csoh.org from a git worktree, lets Shawn click text and change it, saves the change into the page file, and opens one pull request for everything saved.

**Architecture:** A standard-library HTTP server on 127.0.0.1 serves the worktree. For each page it numbers every run of text, records the run's character range in the source, and serves a copy with one HTML comment in front of each run. A script injected into the served copy turns a clicked text node into an editable field and posts `{run number, old text, new text}`; the server patches only the changed characters inside that run's range. Saved edits are uncommitted changes in the worktree; Push commits them, rebases onto `origin/main` when no pull request is open, and calls `gh pr create`.

**Tech Stack:** Python standard library only (`http.server`, `html.parser`, `subprocess`, `hashlib`), plain JavaScript with no build step, `git` and `gh` on PATH, Playwright for the browser tests only.

**Spec:** `docs/superpowers/specs/2026-12-28-site-editor-design.md`

## Global Constraints

- Python must run on 3.10 and lint clean under `ruff` with the repo's `pyproject.toml` (`target-version = "py311"`). Start every module with `from __future__ import annotations`. No third-party imports outside `test_browser.py`.
- Everything lives under `tools/`, which `tools/site-publish.filter` excludes. Nothing in this plan adds a published file, so no `paths:` filter, `ASSETS` entry or `nginx.conf` change is needed.
- No em dash, en dash, or spaced hyphen used as a dash in any comment, doc, message or UI string. Comments state the current rule and its reason, with no history.
- The server binds `127.0.0.1` only. It writes only to tracked `.html` files outside `tools/`. It serves only files `git ls-files` lists.
- A save changes only characters inside the edited run. It never re-serialises a page.
- Tests never contact GitHub: Push tests use a temporary repository, a local bare remote and a stand-in `gh` script on PATH.
- Commits: stage explicit paths, no CI-skip marker in any message, never push.
- Run tools from the repo root as `python3 tools/edit_site.py ...`.

## Review Focus

1. **Typed or pasted `&`, `<`, `>`, a no-break space or non-ASCII text.** It must be written escaped and render exactly as typed. Test: `test_escape_typed_markup` (Task 1).
2. **A run that is hard-wrapped across source lines or contains entities.** Changing one word leaves every other byte of the run and the file identical. Test: `test_minimal_change_keeps_entities_and_wraps` (Task 1).
3. **The file changed between page load and Save (another session, a second tab).** Save is refused, nothing is written, and the typed text stays on screen. Tests: `test_save_refuses_stale_sha` (Task 5), `test_browser_stale_save_keeps_text` (Task 6).
4. **Multi-line or rich text pasted into a run.** It lands as one line of plain text. Test: `test_browser_paste_is_single_line_plain` (Task 6).
5. **Push when `gh` is missing, signed out, or the network is down.** The commit stays local, the message says what failed, and the next Push finishes the job without a second commit. Test: `test_push_retries_after_gh_failure` (Task 4).

---

## File Structure

| File | Responsibility |
|---|---|
| `tools/edit_site.py` | Command line: start the editor, or run the self-test. |
| `tools/site_editor/__init__.py` | Empty package marker. |
| `tools/site_editor/srcmap.py` | Tokenise a page, list text runs with source ranges, annotate the served copy, hash text, apply an edit. |
| `tools/site_editor/locks.py` | The table of generated regions and the tracker that says whether the parser is inside one. |
| `tools/site_editor/gates.py` | The table of the repo's gates and fixers, and running them in parallel. |
| `tools/site_editor/gitflow.py` | The edit worktree, the change list, Discard, and Push. |
| `tools/site_editor/server.py` | HTTP serving, request checks, the JSON API, Undo. |
| `tools/site_editor/static/editor.js` | The in-page editor: hit-testing, editing, the bar and the Changes panel. |
| `tools/site_editor/static/editor.css` | Styles for the editor's own controls (loaded inside its shadow root). |
| `tools/site_editor/selftest.py` | The self-test runner. |
| `tools/site_editor/testutil.py` | Builds a small temporary site with a bare remote and a stand-in `gh`. |
| `tools/site_editor/test_srcmap.py`, `test_locks.py`, `test_gates.py`, `test_gitflow.py`, `test_server.py`, `test_browser.py` | Tests, as functions named `test_*`. |
| `tools/EDIT_SITE_README.md` | How to use the editor. |
| `tools/README.md`, `README.md` | One row each for `edit_site.py` (required by `check_readme_coverage.py`). |

Tests are plain functions that raise `AssertionError`. The repo has no pytest; its convention is `--self-test`.

---

### Task 1: Source map, edit patching, and the self-test runner

**Files:**
- Create: `tools/edit_site.py`, `tools/site_editor/__init__.py`, `tools/site_editor/srcmap.py`, `tools/site_editor/selftest.py`, `tools/site_editor/test_srcmap.py`

**Interfaces:**
- Consumes: nothing. (`locks.LockTracker` arrives in Task 2; until then `build_map` marks nothing locked.)
- Produces:
  - `srcmap.Run` dataclass: `n: int`, `start: int`, `end: int`, `lock: int | None` (index into `PageMap.locks`).
  - `srcmap.PageMap` dataclass: `source: str`, `runs: list[Run]`, `locks: list[str]`, `ok: bool`, `why: str`.
  - `srcmap.build_map(source: str, rel_path: str) -> PageMap`
  - `srcmap.annotate(pm: PageMap) -> str`
  - `srcmap.text_hash(text: str) -> str` (8 lowercase hex digits)
  - `srcmap.decode(src: str) -> str`
  - `srcmap.apply_edits(pm: PageMap, edits: list[dict]) -> str` where each edit is `{"n": int, "old": str, "new": str}`; raises `srcmap.EditError(code, message)` with `code` one of `"locked"`, `"mismatch"`, `"empty"`, `"no-such-run"`, `"read-only"`.
  - `selftest.run(name_filter: str | None, browser: bool) -> int` (exit code).
  - `python3 tools/edit_site.py --self-test [FILTER] [--browser]`.

**Rules the code must follow**

- Parse with `html.parser.HTMLParser(convert_charrefs=False)`. Convert each callback's `getpos()` to a character offset. A run is a maximal sequence of consecutive `handle_data` / `handle_entityref` / `handle_charref` callbacks; it starts at the first one's offset and ends at the offset of the next non-text token, or at end of file.
- Verify every token against the source as it arrives: data with `source.startswith(data, off)`, a start tag with `get_starttag_text()`, an end tag with `</`, a comment with `<!--`, an entity with `&` + name, a character reference with `&#` + name. Any failure, or an offset that goes backwards, sets `ok=False` and `why` to a sentence naming the line.
- Keep an element stack. Void elements (`area base br col embed hr img input link meta source track wbr`) are not pushed. An end tag pops to the nearest matching open tag and is ignored when there is none.
- A run is recorded only when it has a non-whitespace character, `<body>` has opened, and no open element is in `SKIP_TAGS = {script, style, title, textarea, select, svg, math, template, noscript, iframe, object}`. Whitespace here and everywhere in this module means `" \t\n\r\f"` only, so a no-break space counts as text.
- Runs are numbered from 0 in document order.
- `annotate` inserts `<!--ed:N:HASH-->`, or `<!--ed:N:HASH:Lk-->` for a locked run, immediately before each run. `HASH = text_hash(decode(run source))`.
- `text_hash`: collapse each whitespace sequence to one space, strip spaces from both ends, then FNV-1a 32-bit over the UTF-16 code units (offset basis `0x811c9dc5`, prime `0x01000193`).
- `decode`: `html.unescape`, then `\r\n` to `\n`.
- `apply_edits` applies edits from the highest run number down so earlier ranges stay valid. For one edit:
  1. Split the run's source into units: an entity or character reference that `html.unescape` changes is one unit, `\r\n` is one unit decoding to `\n`, anything else is one character.
  2. The decoded run must equal `old`. One exception: when the decoded run starts with `\n` and `old` equals the rest, prefix `new` with `\n` (browsers drop a newline straight after `<pre>`). Otherwise raise `mismatch`.
  3. Edge whitespace: where the decoded run has leading whitespace, the result keeps exactly that and drops any the browser sent; where it has none, leading whitespace in `new` becomes one space. The same at the trailing edge.
  4. If nothing but whitespace is left, raise `empty`.
  5. Find the common prefix and common suffix of decoded old and new, shrink each to whole units, and replace only the source between them with the escaped middle of `new`.
  6. Escape `&` as `&amp;`, `<` as `&lt;`, `>` as `&gt;`, U+00A0 as `&nbsp;`. Everything else is written as is.

- [ ] **Step 1: Write the runner and the failing tests**

`selftest.run` imports each `test_*.py` module in the package that exists (skipping `test_browser` unless `browser` is true), runs every function whose name starts with `test_` and contains `name_filter`, prints `ok   name` or `FAIL name: message`, then a count. It returns 1 on any failure and 1 when zero tests ran.

`test_srcmap.py`, with `SRC` a small page holding a `<head>` with `<title>`, a `<script>` in the body, a paragraph with a link, and the runs the tests name:

```python
def test_runs_skip_head_script_and_whitespace():
    pm = build_map('<html><head><title>T</title></head><body>\n<p>One <a href="#">two</a> three</p>\n<script>var x = "<p>no</p>";</script></body></html>', 'a.html')
    assert pm.ok
    assert [pm.source[r.start:r.end] for r in pm.runs] == ['One ', 'two', ' three']

def test_annotate_strips_back_to_source():
    pm = build_map(SRC, 'a.html')
    assert re.sub(r'<!--ed:\d+:[0-9a-f]{8}(:L\d+)?-->', '', annotate(pm)) == SRC
    assert annotate(pm).count('<!--ed:') == len(pm.runs)

def test_text_hash_known_values():
    assert text_hash('') == '811c9dc5'
    assert text_hash('a') == 'e40c292c'
    assert text_hash('  a\n\t b ') == text_hash('a b')
    assert text_hash('a\u00a0b') != text_hash('a b')

def test_minimal_change_keeps_entities_and_wraps():
    src = '<body><p>Tom &amp; Jerry&nbsp;run\n      fast &rarr; far</p></body>'
    pm = build_map(src, 'a.html')
    out = apply_edits(pm, [{'n': 0, 'old': 'Tom & Jerry\u00a0run\n      fast \u2192 far', 'new': 'Tom & Jerry\u00a0run\n      quick \u2192 far'}])
    assert out == src.replace('fast', 'quick')

def test_escape_typed_markup():
    pm = build_map('<body><p>plain</p></body>', 'a.html')
    out = apply_edits(pm, [{'n': 0, 'old': 'plain', 'new': 'a < b & c > d\u00a0\u00e9'}])
    assert out == '<body><p>a &lt; b &amp; c &gt; d&nbsp;\u00e9</p></body>'
    assert decode(build_map(out, 'a.html').source[9:-11]) == 'a < b & c > d\u00a0\u00e9'

def test_edge_whitespace_rules():
    pm = build_map('<body><p>\n    Hello <a href="#">x</a>tail</p></body>', 'a.html')
    out = apply_edits(pm, [{'n': 0, 'old': '\n    Hello ', 'new': 'Hi'}, {'n': 2, 'old': 'tail', 'new': '  end  '}])
    assert out == '<body><p>\n    Hi <a href="#">x</a> end </p></body>'

def test_pre_leading_newline_exception():
    pm = build_map('<body><pre>\nline one</pre></body>', 'a.html')
    assert apply_edits(pm, [{'n': 0, 'old': 'line one', 'new': 'line 1'}]) == '<body><pre>\nline 1</pre></body>'

def test_refusals():
    pm = build_map('<body><p>text</p></body>', 'a.html')
    for edit, code in [({'n': 0, 'old': 'other', 'new': 'x'}, 'mismatch'),
                       ({'n': 0, 'old': 'text', 'new': '   '}, 'empty'),
                       ({'n': 9, 'old': 'text', 'new': 'x'}, 'no-such-run')]:
        try:
            apply_edits(pm, [edit]); raise AssertionError(f'{code} not raised')
        except EditError as e:
            assert e.code == code

def test_unchanged_edit_is_byte_identical():
    pm = build_map(SRC, 'a.html')
    r = pm.runs[0]
    assert apply_edits(pm, [{'n': 0, 'old': decode(SRC[r.start:r.end]), 'new': decode(SRC[r.start:r.end])}]) == SRC

def test_every_site_page_maps():
    # The real site is the control: every page must tile, and annotate must strip back.
    from site_pages import site_pages
    bad = []
    for p in site_pages():
        s = p.read_bytes().decode('utf-8')
        pm = build_map(s, p.name)
        if not pm.ok or re.sub(r'<!--ed:\d+:[0-9a-f]{8}(:L\d+)?-->', '', annotate(pm)) != s:
            bad.append(f'{p.name}: {pm.why}')
    assert not bad, bad[:5]
```

`test_every_site_page_maps` adds `tools/` to `sys.path` to import `site_pages`.

- [ ] **Step 2: Run the tests and see them fail**

Run: `python3 tools/edit_site.py --self-test srcmap`
Expected: failures naming `build_map` (not defined).

- [ ] **Step 3: Implement `srcmap.py` to the rules above**

- [ ] **Step 4: Run the tests and see them pass**

Run: `python3 tools/edit_site.py --self-test srcmap`
Expected: every line `ok`, exit code 0. If `test_every_site_page_maps` names pages, read the first one's `why` and fix the tokeniser, not the test.

- [ ] **Step 5: Lint and commit**

```bash
ruff check tools/edit_site.py tools/site_editor
git add -- tools/edit_site.py tools/site_editor
git commit -m "tools: site editor source map and edit patching"
```

---

### Task 2: Locks

**Files:**
- Create: `tools/site_editor/locks.py`, `tools/site_editor/test_locks.py`
- Modify: `tools/site_editor/srcmap.py` (feed the tracker, fill `Run.lock` and `PageMap.locks`, raise `locked` in `apply_edits`)

**Interfaces:**
- Consumes: the parser callbacks in `srcmap.build_map`.
- Produces: `locks.LockTracker(rel_path: str)` with `on_start(tag: str, attrs: dict[str, str | None]) -> None`, `on_end(tag: str) -> None`, `on_comment(text: str) -> None`, `current() -> str | None` (the reason sentence, or `None`). `PageMap.locks` holds each distinct reason once; `Run.lock` indexes it.

**The lock table** (`rel_path` is the page's path from the repo root, with forward slashes):

| Match | Reason shown |
|---|---|
| page is `news.html` | "The news page is rebuilt several times a day from other sites' feeds by update_news.py, so an edit here would be overwritten." |
| inside `nav` with `id="site-nav"`, `footer`, an element whose class list has `logo`, `nav-cta`, `hamburger` or `theme-toggle` | "The menu, logo and footer are the same on every page. They are written by tools/sync_chrome.py." |
| between `<!--count:NAME-->` and `<!--/count-->` | "This number is kept up to date by tools/sync_counts.py." |
| between `<!-- page-finder -->` and `<!-- /page-finder -->` | "The find-on-this-page box is written by tools/sync_page_finder.py." |
| between `<!--breach-index:start-->` and `<!--breach-index:end-->` | "This index is written by tools/sync_breach_timeline_index.py from the cards below it." |
| between `<!--breach-decks:start-->` and `<!--breach-decks:end-->` | "This list is written by tools/sync_breach_deck_index.py." |
| between `<!-- calendar:events:start -->` and `<!-- calendar:events:end -->` | "These sessions come from the public calendar, through tools/sync_calendar.py." |
| between `<!-- attack-map -->` and `<!-- /attack-map -->`, only when `rel_path` matches `^breaches/[^/]+\.html$` | "This map is copied from the beginner version of this page. Edit it there." |
| inside an element with any of `data-howto-deck`, `data-howto-hub-deck`, `data-breach-deck`, `data-breach-hub-deck`, `data-topic-deck`, `data-topic-hub-deck`, `data-beginner-deck` | "Slide deck links are written by the deck tools (tools/build_*_decks.py)." |
| inside an element with class `term-usage` | "This list is written by tools/sync_glossary_usage.py." |
| inside an element with class `meeting-recording` | "The recording link is written by tools/sync_recap_videos.py from presentations.html." |
| inside an element with `data-next-session` | "The next session date is written by tools/sync_next_session.py from the calendar." |
| inside an element with `data-latest-recap` | "This link is written by tools/sync_latest_recap.py." |
| inside an element with class `breach-card-alt` | "This line is written by tools/sync_beginner_links.py." |
| inside `nav` with class `incident-pager` | "The previous and next links are written when a page is added (tools/register_kill_chain.py, tools/add_meeting.py)." |

Comment matching ignores surrounding spaces. The tracker keeps its own element stack with the same void-element and pop rules as `srcmap`.

- [ ] **Step 1: Write the failing tests**

```python
def reason(src, path='a.html', run=0):
    pm = build_map(src, path)
    r = pm.runs[run]
    return None if r.lock is None else pm.locks[r.lock]

def test_chrome_is_locked_and_breadcrumb_is_not():
    assert 'sync_chrome.py' in reason('<body><nav id="site-nav" aria-label="Main"><ul><li><a href="x">Learn</a></li></ul></nav></body>')
    assert 'sync_chrome.py' in reason('<body><footer><p>Made by</p></footer></body>')
    assert reason('<body><nav class="breadcrumb-nav"><ol><li>Home</li></ol></nav></body>') is None

def test_count_marker_locks_only_the_number():
    src = '<body><p>Access <!--count:resources_floor-->890+<!--/count--> curated resources.</p></body>'
    assert [reason(src, run=i) is not None for i in range(3)] == [False, True, False]

def test_attack_map_locked_on_technical_page_only():
    src = '<body><!-- attack-map --><div><p>Step</p></div><!-- /attack-map --><p>after</p></body>'
    assert 'beginner' in reason(src, 'breaches/uber-2022.html')
    assert reason(src, 'breaches/beginner/uber-2022.html') is None
    assert reason(src, 'breaches/uber-2022.html', run=1) is None

def test_attribute_and_class_locks():
    assert 'deck' in reason('<body><p class="page-meta" data-topic-deck>Slides</p></body>')
    assert 'sync_glossary_usage.py' in reason('<body><dl><dd class="term-usage">Used on 3 pages</dd></dl></body>')
    assert 'incident-pager' not in (reason('<body><nav class="reading-level">Beginner</nav></body>') or '')
    assert reason('<body><nav class="incident-pager" aria-label="x"><a href="y">Next</a></nav></body>') is not None

def test_news_page_is_all_locked():
    pm = build_map('<body><h1>News</h1><p>Item</p></body>', 'news.html')
    assert all(r.lock is not None for r in pm.runs)

def test_locked_run_refuses_edit_and_is_marked():
    src = '<body><footer><p>Made by</p></footer></body>'
    pm = build_map(src, 'a.html')
    assert re.search(r'<!--ed:0:[0-9a-f]{8}:L0-->', annotate(pm))
    try:
        apply_edits(pm, [{'n': 0, 'old': 'Made by', 'new': 'x'}]); raise AssertionError('not refused')
    except EditError as e:
        assert e.code == 'locked'

def test_real_pages_have_locked_chrome():
    # Control on the real site: the tracker must see the menu on a page that has one.
    pm = build_map((REPO / 'about.html').read_text(encoding='utf-8'), 'about.html')
    assert sum(r.lock is not None for r in pm.runs) > 50
    assert sum(r.lock is None for r in pm.runs) > 20
```

- [ ] **Step 2: Run and see them fail**

Run: `python3 tools/edit_site.py --self-test locks`
Expected: failures (no `locks` module; runs have `lock=None`).

- [ ] **Step 3: Implement `LockTracker` and wire it into `build_map` and `apply_edits`**

- [ ] **Step 4: Run and see them pass, with Task 1's tests still green**

Run: `python3 tools/edit_site.py --self-test`
Expected: all `ok`.

- [ ] **Step 5: Lint and commit**

```bash
ruff check tools/site_editor
git add -- tools/site_editor/locks.py tools/site_editor/test_locks.py tools/site_editor/srcmap.py
git commit -m "tools: site editor locks for generated regions"
```

---

### Task 3: Gates

**Files:**
- Create: `tools/site_editor/gates.py`, `tools/site_editor/test_gates.py`

**Interfaces:**
- Produces:
  - `gates.Gate` dataclass: `id: str`, `label: str`, `check: list[str]`, `fix: list[str] | None`, `help: str`, `warn_only: bool = False`.
  - `gates.GateResult` dataclass: `id`, `label`, `ok: bool`, `output: str` (last 40 lines), `fixable: bool`, `help: str`, `warn_only: bool`, `was_failing: bool`.
  - `gates.GATES: list[Gate]`
  - `gates.run_gates(root: Path, gates: list[Gate] | None = None, baseline: dict[str, bool] | None = None) -> list[GateResult]`: runs every check with `sys.executable`, cwd `root`, up to 8 at a time, 180 second timeout each. A timeout or a missing script is a failure whose output says so. `was_failing` is true when `baseline[id]` is false.
  - `gates.run_fix(root: Path, gate_id: str, gates: list[Gate] | None = None) -> str`: runs the fixer, returns its output, raises `ValueError` for an unknown or unfixable id.

**The gate table.** Arguments are relative to the worktree root, after `sys.executable`.

| id | check | fix | label |
|---|---|---|---|
| `chrome` | `tools/sync_chrome.py --check` | none | Menu and footer |
| `faq` | `tools/check_faq_jsonld_parity.py --check` | `tools/check_faq_jsonld_parity.py --fix` | FAQ and glossary data for search engines |
| `card-ids` | `tools/stamp_card_ids.py --check` | `tools/stamp_card_ids.py` | Card link ids |
| `recap-videos` | `tools/sync_recap_videos.py --check` | `tools/sync_recap_videos.py` | Recap recording links |
| `latest-recap` | `tools/sync_latest_recap.py --check` | `tools/sync_latest_recap.py` | Latest recap link |
| `glossary-usage` | `tools/sync_glossary_usage.py --check` | `tools/sync_glossary_usage.py` | Glossary "used on" lists |
| `howto-decks` | `tools/build_howto_decks.py --check` | none | How-to slide deck outlines |
| `breach-decks` | `tools/build_breach_decks.py --check` | none | Breach slide deck outlines |
| `topic-decks` | `tools/build_topic_decks.py --check` | none | Topic slide deck outlines |
| `beginner-decks` | `tools/build_beginner_decks.py --check` | none | Beginner slide deck outlines |
| `deck-index` | `tools/sync_breach_deck_index.py --check` | `tools/sync_breach_deck_index.py` | Breach deck index |
| `timeline-index` | `tools/sync_breach_timeline_index.py --check` | `tools/sync_breach_timeline_index.py` | Breach timeline index |
| `page-finder` | `tools/sync_page_finder.py --check` | none | Find-on-this-page boxes |
| `attack-maps` | `tools/sync_attack_maps.py --check` | `tools/sync_attack_maps.py` | Attack map copies |
| `beginner-links` | `tools/sync_beginner_links.py --check` | `tools/sync_beginner_links.py` | Beginner page links |
| `kill-chains` | `tools/register_kill_chain.py --check` | `tools/register_kill_chain.py --fix` | Breach page registration |
| `counts` | `tools/sync_counts.py --check` | none | Counts |
| `docs` | `tools/check_docs_consistency.py --check` | none | Writing rules |
| `csp` | `tools/check_csp.py` | none | Content security policy |
| `jsonld` | `tools/check_jsonld.py` | none | Structured data |
| `code-langs` | `tools/stamp_code_langs.py --check` | none | Code block labels |
| `stale-howto` | `tools/build_howto_decks.py --stale --published-only` | none | Published how-to decks now out of date (warn only) |
| `stale-breach` | `tools/build_breach_decks.py --stale --published-only` | none | Published breach decks now out of date (warn only) |
| `stale-topic` | `tools/build_topic_decks.py --stale --published-only` | none | Published topic decks now out of date (warn only) |
| `stale-beginner` | `tools/build_beginner_decks.py --stale --published-only` | none | Published beginner decks now out of date (warn only) |

`help` for a deck-outline gate: "A slide deck quotes the old wording. The gate's output names the outline line to change in tools/decks/." For a stale gate: "The published deck no longer matches the page and needs re-publishing." For `docs`: "The text breaks a writing rule, most often a dash." For the rest, one plain sentence naming the tool.

- [ ] **Step 1: Write the failing tests** (they use a temporary directory holding three tiny scripts, not the real gates)

```python
def test_run_gates_reports_pass_fail_and_baseline():
    root = make_scripts({'ok.py': 'print("fine")', 'bad.py': 'import sys; print("line 7 is wrong"); sys.exit(1)'})
    gs = [Gate('a', 'A', ['ok.py'], None, 'h'), Gate('b', 'B', ['bad.py'], ['ok.py'], 'h'), Gate('c', 'C', ['missing.py'], None, 'h')]
    res = {r.id: r for r in run_gates(root, gs, baseline={'a': True, 'b': False, 'c': True})}
    assert (res['a'].ok, res['b'].ok, res['c'].ok) == (True, False, False)
    assert 'line 7 is wrong' in res['b'].output and res['b'].fixable and res['b'].was_failing
    assert not res['c'].was_failing

def test_run_fix_runs_only_known_fixers():
    root = make_scripts({'fix.py': 'open("fixed.txt", "w").write("1")', 'ok.py': ''})
    gs = [Gate('a', 'A', ['ok.py'], ['fix.py'], 'h'), Gate('b', 'B', ['ok.py'], None, 'h')]
    run_fix(root, 'a', gs)
    assert (root / 'fixed.txt').exists()
    for bad in ('b', 'zzz'):
        try:
            run_fix(root, bad, gs); raise AssertionError('not refused')
        except ValueError:
            pass

def test_every_real_gate_script_exists():
    for g in GATES:
        for argv in (g.check, g.fix or []):
            if argv:
                assert (REPO / argv[0]).is_file(), argv[0]

def test_real_gates_pass_on_a_clean_checkout():
    # Control for the table itself: each command must be runnable and green here.
    if subprocess.run(['git', 'status', '--porcelain', '--', '*.html'], cwd=REPO, capture_output=True, text=True).stdout.strip():
        return
    failing = [r.id for r in run_gates(REPO) if not r.ok and not r.warn_only]
    assert not failing, failing
```

- [ ] **Step 2: Run and see them fail**

Run: `python3 tools/edit_site.py --self-test gates`

- [ ] **Step 3: Implement `gates.py`** with `concurrent.futures.ThreadPoolExecutor`.

- [ ] **Step 4: Run and see them pass**

Run: `python3 tools/edit_site.py --self-test gates`
Expected: all `ok`. If `test_real_gates_pass_on_a_clean_checkout` names a gate, run that gate's command by hand and read its output before changing the table.

- [ ] **Step 5: Lint and commit**

```bash
ruff check tools/site_editor
git add -- tools/site_editor/gates.py tools/site_editor/test_gates.py
git commit -m "tools: site editor gate runner"
```

---

### Task 4: Worktree, change list and Push

**Files:**
- Create: `tools/site_editor/gitflow.py`, `tools/site_editor/testutil.py`, `tools/site_editor/test_gitflow.py`

**Interfaces:**
- Consumes: `srcmap.build_map`, `srcmap.decode`.
- Produces:
  - `gitflow.BRANCH = "site-edits"`
  - `gitflow.GitError(message)`
  - `gitflow.Repo(root: Path, env: dict[str, str] | None = None)` with:
    - `changed_files() -> list[str]`: tracked files with uncommitted changes, sorted.
    - `pairs(rel: str) -> dict`: `{"page": rel, "pairs": [{"before": str, "after": str}], "lines": int}`. `pairs` compares the runs of `HEAD:rel` and the working file by run number when the counts match, with whitespace collapsed, and is empty when they do not. `lines` is the added-line count from `git diff --numstat`.
    - `discard(rel: str) -> None`: `git checkout HEAD -- rel`.
    - `unpushed_commits() -> int`: commits on HEAD that are on neither `origin/main` nor `origin/site-edits`.
    - `hygiene_problems() -> list[str]`: one sentence per problem, empty when clean.
    - `sync_to_main() -> str`: a one-line status for the terminal.
    - `push() -> dict`: `{"url": str, "created": bool}`; raises `GitError`.
  - `gitflow.ensure_worktree(start: Path, path: Path | None = None) -> Path`: returns the edit worktree, creating it with `git worktree add -B site-edits <path> origin/main` after `git fetch origin main`. The default path is `csoh-edits` beside the main checkout, found from `git rev-parse --path-format=absolute --git-common-dir`. An existing directory that is not a worktree of this repository on `site-edits` raises `GitError`.
  - `testutil.make_site(tmp: Path) -> tuple[Path, dict[str, str]]`: creates `tmp/origin.git` (bare), `tmp/work` (a clone on `site-edits` cut from `origin/main`, with `index.html`, `about.html`, `sitemap.xml` and `search-index.json` committed and pushed to `main`), and `tmp/bin/gh`, a script that appends its arguments to `tmp/gh.log`, answers `pr list` from `tmp/gh-open.json` (default `[]`), answers `pr create` by printing `https://example.test/pr/1` and writing an open pull request into `gh-open.json`, and exits 1 for everything when `tmp/gh-fail` exists. Returns the work path and an `env` with `tmp/bin` first on PATH and git author variables set.
  - `testutil.merge_pr(tmp: Path) -> None`: squash-merges `site-edits` into `main` in the bare remote, deletes the remote branch and empties `gh-open.json`.

**Rules for `push`**

1. `hygiene_problems()` must be empty, else raise with the sentences joined. Problems are: a changed file that is not a tracked `.html` page outside `tools/` and is not `sitemap.xml`; any of `search-index.json`, `meetings-search-index.json`, `news.html`, `feed.xml`; a removed `<lastmod>` line in `sitemap.xml`; a changed line in a page matching `\?v=[0-9a-f]` or `integrity="sha`.
2. If there are changed files, stage them by explicit path and commit. Subject: `content: edit N page(s) in the site editor`. Body: the changed paths, one per line. With no changed files and no unpushed commits, raise "Nothing to push."
3. `git fetch origin main`. Ask `gh pr list --head site-edits --state open --json number,url --limit 1`.
4. A pull request is open: `git push origin site-edits`. If that is rejected, `git rebase origin/site-edits` after fetching it, then push again. Return its URL with `created=False`.
5. None is open: if `refs/remotes/origin/site-edits` exists and is an ancestor of HEAD, `git rebase --onto origin/main origin/site-edits`; otherwise `git rebase origin/main`. Then, if `git ls-remote --heads origin site-edits` is empty, delete the local remote-tracking ref and `git push origin site-edits`; otherwise `git push --force-with-lease origin site-edits`. Then `gh pr create --base main --head site-edits --title T --body-file F` and return the URL it prints with `created=True`.
6. Any rebase that stops is aborted with `git rebase --abort` and raises `GitError("main changed the same lines. Your edits are still saved here as a local commit. Ask for help merging them.")`.
7. Title: `Site edits: about.html` for one page, `Site edits: about.html and 2 more pages` for several. Body: for each page a heading and its before and after text as a list, at most 30 pairs in all and 300 characters each, then the line `Made with the local site editor (tools/edit_site.py).` In the body, replace `[` with `(` and `]` with `)` inside any of `[skip ci]`, `[ci skip]`, `[no ci]`, `[skip actions]`, `[actions skip]`, matched case-insensitively, because a squash merge copies the body into a commit message on `main`.
8. Every `git` and `gh` call uses `env`, `GH_PROMPT_DISABLED=1` and `GIT_TERMINAL_PROMPT=0`.

**Rules for `sync_to_main`:** fetch `origin main` (a failure returns "Offline: showing the last fetched copy."). When the tree has no changed files, no pull request is open, and `unpushed_commits()` is 0, run `git checkout -B site-edits origin/main` and return "Up to date with main." Otherwise change nothing and say how many saved changes or which pull request is waiting.

- [ ] **Step 1: Write the failing tests**

```python
def edit(work, rel, old, new):
    p = work / rel; s = p.read_text(); assert old in s; p.write_text(s.replace(old, new, 1))

def test_changed_files_and_pairs():
    work, env = make_site(tmp()); repo = Repo(work, env)
    assert repo.changed_files() == []
    edit(work, 'about.html', 'About us', 'About the group')
    assert repo.changed_files() == ['about.html']
    assert repo.pairs('about.html')['pairs'] == [{'before': 'About us', 'after': 'About the group'}]
    repo.discard('about.html')
    assert repo.changed_files() == []

def test_first_push_opens_a_pr_with_one_commit():
    t = tmp(); work, env = make_site(t); repo = Repo(work, env)
    edit(work, 'about.html', 'About us', 'About the group'); edit(work, 'index.html', 'Welcome', 'Hello')
    out = repo.push()
    assert out == {'url': 'https://example.test/pr/1', 'created': True}
    assert git(t / 'origin.git', 'rev-list', '--count', 'main..site-edits') == '1'
    assert git(t / 'origin.git', 'show', '--stat', '--format=%s', 'site-edits').splitlines()[0] == 'content: edit 2 page(s) in the site editor'
    assert repo.changed_files() == [] and 'pr create' in (t / 'gh.log').read_text()

def test_second_push_adds_to_the_open_pr():
    t = tmp(); work, env = make_site(t); repo = Repo(work, env)
    edit(work, 'about.html', 'About us', 'About the group'); repo.push()
    edit(work, 'index.html', 'Welcome', 'Hello')
    assert repo.push() == {'url': 'https://example.test/pr/1', 'created': False}
    assert git(t / 'origin.git', 'rev-list', '--count', 'main..site-edits') == '2'
    assert (t / 'gh.log').read_text().count('pr create') == 1

def test_push_after_merge_starts_from_new_main():
    t = tmp(); work, env = make_site(t); repo = Repo(work, env)
    edit(work, 'about.html', 'About us', 'About the group'); repo.push(); merge_pr(t)
    edit(work, 'index.html', 'Welcome', 'Hello')
    assert repo.push()['created'] is True
    assert git(t / 'origin.git', 'rev-list', '--count', 'main..site-edits') == '1'
    assert git(t / 'origin.git', 'diff', '--name-only', 'main', 'site-edits') == 'index.html'

def test_push_retries_after_gh_failure():
    t = tmp(); work, env = make_site(t); repo = Repo(work, env)
    edit(work, 'about.html', 'About us', 'About the group'); (t / 'gh-fail').write_text('1')
    try:
        repo.push(); raise AssertionError('no error')
    except GitError:
        pass
    assert 'About the group' in (work / 'about.html').read_text()
    (t / 'gh-fail').unlink()
    assert repo.push()['created'] is True
    assert git(t / 'origin.git', 'rev-list', '--count', 'main..site-edits') == '1'

def test_conflict_is_aborted_and_edits_kept():
    t = tmp(); work, env = make_site(t); repo = Repo(work, env)
    advance_main(t, 'about.html', 'About us', 'About everyone')
    edit(work, 'about.html', 'About us', 'About the group')
    try:
        repo.push(); raise AssertionError('no error')
    except GitError as e:
        assert 'same lines' in str(e)
    assert 'About the group' in git(work, 'show', 'HEAD:about.html')
    assert not (work / '.git' / 'rebase-merge').exists()

def test_hygiene_refuses_pipeline_files_and_stamps():
    work, env = make_site(tmp()); repo = Repo(work, env)
    (work / 'search-index.json').write_text('{"x": 1}')
    edit(work, 'about.html', 'style.css?v=aaaa1111', 'style.css?v=bbbb2222')
    probs = ' '.join(repo.hygiene_problems())
    assert 'search-index.json' in probs and 'about.html' in probs
    try:
        repo.push(); raise AssertionError('no error')
    except GitError:
        pass
    assert git(work, 'rev-list', '--count', 'origin/main..HEAD') == '0'

def test_pr_body_neutralises_skip_markers():
    t = tmp(); work, env = make_site(t); repo = Repo(work, env)
    edit(work, 'about.html', 'About us', 'About us [skip ci] now')
    repo.push()
    body = (t / 'gh-body.txt').read_text()
    assert '(skip ci)' in body and '[skip ci]' not in body

def test_sync_to_main_moves_only_a_clean_tree():
    t = tmp(); work, env = make_site(t); repo = Repo(work, env)
    advance_main(t, 'index.html', 'Welcome', 'Welcome back')
    assert 'Up to date' in repo.sync_to_main() and 'Welcome back' in (work / 'index.html').read_text()
    edit(work, 'about.html', 'About us', 'About the group'); advance_main(t, 'index.html', 'Welcome back', 'Hi')
    repo.sync_to_main()
    assert 'Welcome back' in (work / 'index.html').read_text() and 'About the group' in (work / 'about.html').read_text()
```

`tmp()`, `git()` and `advance_main()` are helpers in `testutil.py`. The stand-in `gh` copies the `--body-file` content to `tmp/gh-body.txt`.

- [ ] **Step 2: Run and see them fail**

Run: `python3 tools/edit_site.py --self-test gitflow`

- [ ] **Step 3: Implement `testutil.py` and `gitflow.py`**

- [ ] **Step 4: Run and see them pass**

Run: `python3 tools/edit_site.py --self-test gitflow`
Expected: all `ok`. Then confirm the tests left the real repository alone: `git status --short` prints nothing new and `git branch --list site-edits` prints nothing.

- [ ] **Step 5: Lint and commit**

```bash
ruff check tools/site_editor
git add -- tools/site_editor/gitflow.py tools/site_editor/testutil.py tools/site_editor/test_gitflow.py
git commit -m "tools: site editor worktree, change list and push"
```

---

### Task 5: Server and API

**Files:**
- Create: `tools/site_editor/server.py`, `tools/site_editor/test_server.py`
- Modify: `tools/edit_site.py` (start the server)

**Interfaces:**
- Consumes: `srcmap`, `gates.run_gates`, `gates.run_fix`, `gitflow.Repo`, `gitflow.ensure_worktree`.
- Produces:
  - `server.Editor(root: Path, repo: Repo, gate_list: list[Gate] | None = None)`: holds the token, the undo stack, the gate state and one lock around every write.
  - `server.make_server(editor: Editor, port: int = 0) -> ThreadingHTTPServer`, bound to `127.0.0.1`.
  - `python3 tools/edit_site.py [--here] [--worktree PATH] [--port N] [--no-open]`. Default port 8765, the next free one when taken. It prints the URL, the worktree path and `sync_to_main()`'s line, and opens the browser unless `--no-open`.

**Request rules**

- Every request: `Host` must be `127.0.0.1:PORT` or `localhost:PORT`, else 403.
- `/__edit__/api/*`: header `X-Site-Editor-Token` must equal the token, else 403. POST also needs `Origin` equal to `http://127.0.0.1:PORT` or `http://localhost:PORT` and `Content-Type: application/json`, else 403.
- Files: strip the query string; `/` means `index.html`; a path is served only when it is in `git ls-files` for the worktree (the list is re-read on a miss). Anything else is 404. No directory listings. Every response carries `Cache-Control: no-store`.
- `/__edit__/editor.js` and `/__edit__/editor.css` come from `tools/site_editor/static/`.

**Serving a page.** For a tracked `.html` outside `tools/`: read bytes, `sha = sha256(bytes)`, `pm = build_map(text, rel)`, then send `annotate(pm)` (the plain source when `pm.ok` is false) with two changes made to the served copy only: every ` integrity="..."` attribute is removed (a stale local SRI stamp would otherwise drop the stylesheet), and this tag is inserted before `</head>`:

```html
<script defer src="/__edit__/editor.js" data-token="TOKEN" data-page="REL" data-sha="SHA" data-locks='JSON list of reasons' data-readonly="WHY or empty"></script>
```

**API** (all JSON)

| Method and path | Body | Result |
|---|---|---|
| GET `/__edit__/api/state` | | `{"branch", "changes": [Repo.pairs(...)], "gates": {"status": "idle" or "running" or "done", "results": [GateResult as dict]}, "can_undo": bool, "unpushed": int}` |
| POST `/__edit__/api/save` | `{"page", "sha", "edits": [{"n", "old", "new"}]}` | 200 `{"ok": true}`; 409 `{"error", "code"}` with code `stale` when the file's hash differs, or the `EditError` code |
| POST `/__edit__/api/undo` | `{}` | restores the bytes from before the last save; 409 when the file has changed since that save |
| POST `/__edit__/api/discard` | `{"page"}` | `Repo.discard`, and drops that page from the undo stack |
| POST `/__edit__/api/fix` | `{"gate"}` | runs the fixer, clears the undo stack, reruns the gates |
| POST `/__edit__/api/push` | `{"force": bool}` | 200 `{"url", "created"}`; 409 `{"error", "gates": [...]}` when a gate that was passing at startup now fails and `force` is false; 409 `{"error"}` for a `GitError` |

- Save writes through a temporary file in the same directory and `os.replace`. The page path must be a tracked `.html` outside `tools/`.
- The gates run once at startup to record the baseline, and again after every save, undo, discard and fix. A run started before a later write is thrown away.
- Push runs the gates first and waits for them. Warn-only gates and gates with `was_failing` never block.

- [ ] **Step 1: Write the failing tests** (each starts a server on port 0 over `make_site`, with a gate list of one always-passing and one switchable script)

```python
def test_page_is_annotated_and_file_is_untouched():
    s = start(); before = (s.work / 'about.html').read_bytes()
    body = s.get('/about.html').text
    assert '<!--ed:0:' in body and 'data-token="' in body and 'integrity=' not in body
    assert (s.work / 'about.html').read_bytes() == before

def test_only_tracked_files_are_served():
    s = start(); (s.work / '.env').write_text('SECRET=1'); (s.work / 'notes.txt').write_text('x')
    assert [s.get(p).status for p in ('/.env', '/notes.txt', '/.git/config', '/../x', '/style.css?v=1')] == [404, 404, 404, 404, 200]

def test_api_refuses_missing_token_foreign_origin_and_foreign_host():
    s = start(); good = s.save_body('about.html', 'About us', 'About the group')
    assert s.post('/__edit__/api/save', good, token=None).status == 403
    assert s.post('/__edit__/api/save', good, origin='https://evil.example').status == 403
    assert s.post('/__edit__/api/save', good, host='evil.example').status == 403
    assert s.get('/about.html', host='evil.example').status == 403
    assert 'About us' in (s.work / 'about.html').read_text()
    assert s.post('/__edit__/api/save', good).status == 200

def test_save_writes_only_the_edit_and_undo_restores_bytes():
    s = start(); before = (s.work / 'about.html').read_bytes()
    assert s.post('/__edit__/api/save', s.save_body('about.html', 'About us', 'About the group')).status == 200
    assert (s.work / 'about.html').read_bytes() == before.replace(b'About us', b'About the group')
    assert s.state()['changes'][0]['pairs'] == [{'before': 'About us', 'after': 'About the group'}]
    assert s.post('/__edit__/api/undo', {}).status == 200
    assert (s.work / 'about.html').read_bytes() == before and not s.state()['can_undo']

def test_save_refuses_stale_sha():
    s = start(); body = s.save_body('about.html', 'About us', 'About the group')
    (s.work / 'about.html').write_text((s.work / 'about.html').read_text().replace('Contact', 'Reach us'))
    r = s.post('/__edit__/api/save', body)
    assert r.status == 409 and r.json['code'] == 'stale'
    assert 'About us' in (s.work / 'about.html').read_text()

def test_save_refuses_locked_run_and_untracked_page():
    s = start()
    assert s.post('/__edit__/api/save', s.save_body('about.html', 'Made by', 'x')).json['code'] == 'locked'
    assert s.post('/__edit__/api/save', {'page': 'tools/x.html', 'sha': '', 'edits': []}).status in (403, 404)

def test_gates_rerun_after_save_and_block_push_until_forced():
    s = start(); s.wait_gates()
    s.post('/__edit__/api/save', s.save_body('about.html', 'About us', 'About FAILGATE'))
    assert [g['ok'] for g in s.wait_gates()] == [True, False]
    r = s.post('/__edit__/api/push', {'force': False})
    assert r.status == 409 and r.json['gates'][0]['id'] == 'switch'
    assert s.post('/__edit__/api/push', {'force': True}).json['url'] == 'https://example.test/pr/1'

def test_fix_runs_and_changes_join_the_change_set():
    s = start(); s.wait_gates()
    s.post('/__edit__/api/save', s.save_body('about.html', 'About us', 'About FAILGATE'))
    s.wait_gates(); s.post('/__edit__/api/fix', {'gate': 'switch'})
    assert all(g['ok'] for g in s.wait_gates()) and not s.state()['can_undo']
```

The switchable gate fails while `about.html` contains `FAILGATE`; its fixer replaces that word with `FIXED`.

- [ ] **Step 2: Run and see them fail**

Run: `python3 tools/edit_site.py --self-test server`

- [ ] **Step 3: Implement `server.py` and the start-up path in `edit_site.py`**

- [ ] **Step 4: Run and see them pass, then the whole suite**

Run: `python3 tools/edit_site.py --self-test`
Expected: all `ok`.

- [ ] **Step 5: Lint and commit**

```bash
ruff check tools/edit_site.py tools/site_editor
git add -- tools/edit_site.py tools/site_editor/server.py tools/site_editor/test_server.py
git commit -m "tools: site editor server and API"
```

---

### Task 6: The in-page editor

**Files:**
- Create: `tools/site_editor/static/editor.js`, `tools/site_editor/static/editor.css`, `tools/site_editor/test_browser.py`

**Interfaces:**
- Consumes: the script tag's `data-*` attributes and the API from Task 5; the comment format from Task 1. `editor.js` computes the same hash as `srcmap.text_hash`.
- Produces: for tests, `window.__csohEditor = {runs, pending(), setMode(on), save()}`.

**Behaviour**

- On load, walk comment nodes under `<body>`. For each `ed:N:HASH[:Lk]` whose next sibling is a text node hashing to `HASH`, record a run `{n, lock, comment, node, orig}`. Anything else is not editable.
- All controls live in one host element appended to `<html>`, inside a shadow root that loads `editor.css`. The page's own DOM gains nothing until a run is clicked.
- A round **Edit** button, bottom right. Edit mode is remembered in `sessionStorage` so it survives a reload and a followed link.
- In edit mode:
  - Pointer move: find the text node under the pointer with `document.caretPositionFromPoint`, falling back to `caretRangeFromPoint`, and accept it only when the pointer is inside one of the node's client rects. Draw outline boxes over those rects: blue for editable, grey with a padlock and the lock's reason for locked.
  - Click (capture phase): when Cmd or Ctrl is held, do nothing so the page handles it. Otherwise prevent the default and stop propagation. On an editable run, re-check the hash, then wrap the text node in `<ed-t contenteditable="plaintext-only">` (plain `true` where that value is unsupported), focus it and put the caret where the click landed. On a locked run, show its reason. On text with no run, show: "This text is added by a script or comes from another site, so there is nothing in the page file to edit."
  - In a field: Enter and line breaks are blocked, Escape restores the original text, pasted text is inserted plain with each line break turned into one space, Cmd+S saves.
  - A field whose text equals the original is unwrapped on blur. A changed one stays wrapped and highlighted.
  - A field holding U+2014 or U+2013 is marked and the bar says "The site style does not use em or en dashes." A field with no visible character blocks Save with "Text cannot be emptied here."
- The bar, shown in edit mode: the hint "Click text to edit. Cmd-click to use a link or button.", the unsaved count, **Discard**, **Save**, and **Changes (N)** where N is the number of saved pages.
- Save posts the pending edits. On 200 it stores the scroll position, reloads, and shows "Saved". On an error it shows the server's message and leaves every field as typed.
- Leaving edit mode or the page with unsaved edits is blocked with a prompt to save or discard (`beforeunload` for navigation).
- A page served read-only shows the reason in the bar and makes nothing editable.
- **Changes** opens a panel that polls `/__edit__/api/state`: each page with its before and after text and a **Discard page** button; gate results as "Checking", "All checks pass", or a list of failures with the label, help text, the output in a collapsed block, and **Run fixer** when fixable (a gate that was failing before any edit is listed apart, as not caused by these edits); **Undo last save**; and **Push**, which shows the pull request link on success, the error on failure, and asks for a second click ("Open the pull request anyway") when gates block it.

- [ ] **Step 1: Write the failing browser tests** (`test_browser.py`; each starts the Task 5 test server over `make_site` and drives Chromium through Playwright; the module is skipped with a printed notice when Playwright is not importable)

```python
def test_browser_hash_matches_python():
    # 12 strings including entities, a no-break space, an astral character and wrapped whitespace.
    assert page.evaluate('s => window.__csohEditor.hash(s)', CASES) == [text_hash(c) for c in CASES]

def test_browser_edit_save_reload():
    click_text('About us'); type_over('About the group'); press('Meta+s')
    assert 'About the group' in (work / 'about.html').read_text()
    assert page.locator('h1').inner_text() == 'About the group'
    assert before_bytes.replace(b'About us', b'About the group') == (work / 'about.html').read_bytes()

def test_browser_locked_run_shows_reason_and_stays():
    click_text('Made by')
    assert 'sync_chrome.py' in toast() and page.locator('ed-t').count() == 0

def test_browser_script_changed_text_is_not_editable():
    # make_site's about.html has a script that rewrites one paragraph's text node on load.
    click_text('Rewritten by script')
    assert 'added by a script' in toast() and page.locator('ed-t').count() == 0

def test_browser_link_does_not_navigate_in_edit_mode():
    click_text('Contact'); assert page.url.endswith('/about.html') and page.locator('ed-t').count() == 1

def test_browser_paste_is_single_line_plain():
    click_text('About us'); select_all(); paste('<b>Line one</b>\nline two')
    assert pending() == ['<b>Line one</b> line two']
    save(); assert '&lt;b&gt;Line one&lt;/b&gt; line two' in (work / 'about.html').read_text()

def test_browser_stale_save_keeps_text():
    click_text('About us'); type_over('About the group'); touch_file(work / 'about.html')
    save(); assert 'changed' in toast() and pending() == ['About the group']

def test_browser_dash_warning_and_empty_block():
    click_text('About us'); type_over('A \u2014 B'); assert 'dashes' in bar_text()
    type_over('   '); assert save_disabled()

def test_browser_layout_unchanged_by_comments():
    # Control: the same page served plain by http.server and by the editor must lay out identically.
    assert rects(plain_url) == rects(editor_url)

def test_browser_real_pages_render_the_same():
    # Against the real checkout: index.html, about.html, glossary.html, faq.html, breach-timeline.html,
    # one breaches/ page, one breaches/beginner/ page, one howto/ page, one meetings/ page.
    # For each: no console error that the plain copy does not also have, and equal bounding boxes
    # for every element under <main>.
```

- [ ] **Step 2: Run and see them fail**

Run: `python3 tools/edit_site.py --self-test browser --browser`

- [ ] **Step 3: Write `editor.js` and `editor.css`**

- [ ] **Step 4: Run and see them pass, then the whole suite with the browser**

Run: `python3 tools/edit_site.py --self-test --browser`
Expected: all `ok`.

- [ ] **Step 5: Look at it.** Start `python3 tools/edit_site.py --here --no-open --port 8765`, open `http://127.0.0.1:8765/about.html` in the browser pane, take a screenshot in edit mode with one field changed and the Changes panel open, in light and dark. Restore any edit with `git checkout -- about.html`.

- [ ] **Step 6: Commit**

```bash
git add -- tools/site_editor/static tools/site_editor/test_browser.py
git commit -m "tools: site editor in-page editing"
```

---

### Task 7: Lock sweep, docs and registration

**Files:**
- Create: `tools/EDIT_SITE_README.md`
- Modify: `tools/README.md`, `README.md` (one row each for `edit_site.py`), `tools/site_editor/locks.py` and `test_locks.py` (only if the sweep finds a missed region)

- [ ] **Step 1: Sweep for generated regions the lock table missed.** In a scratch copy of the checkout (never this worktree's tracked files without restoring them), for each of these pages change every fifth unlocked run by appending ` x`, run `gates.run_gates`, record which gates fail, then restore the page: `index.html`, `about.html`, `faq.html`, `glossary.html`, `topics.html`, `sessions.html`, `meetings.html`, `presentations.html`, `breach-timeline.html`, `breach-kill-chain-decks.html`, `cloud-security-how-to.html`, `cloud-security-careers.html`, `resources.html`, `resources-security-tools.html`, `calendar.html`, one `breaches/` page, its `breaches/beginner/` page, one `howto/` page, one `meetings/` page. For each failing gate, bisect to the runs that cause it and decide: a generated region (add a lock and a planted test), a mirror the fixer repairs (confirm the fixer turns the gate green), or a deck outline (expected, reported by the gate). Write the outcome of each into the README's "What the checks mean" section.

- [ ] **Step 2: Write `tools/EDIT_SITE_README.md`**: starting it, the edit worktree and how to remove it, what can and cannot be edited, Save, Undo, Changes, the checks and fixers, Push and what happens after a merge, the safety rules, the self-test.

- [ ] **Step 3: Add the index rows and run the doc gate**

Run: `python3 tools/check_readme_coverage.py --check`
Expected: exit 0. Control: remove the row from `tools/README.md`, confirm the gate names `edit_site.py`, restore the row.

- [ ] **Step 4: Full verification**

```bash
python3 tools/edit_site.py --self-test --browser
ruff check tools/edit_site.py tools/site_editor
python3 tools/check_docs_consistency.py --check
./tools/stage_site.sh "$SCRATCH/dist" && find "$SCRATCH/dist" -path '*site_editor*' -o -name 'edit_site.py' | wc -l
```

Expected: all tests `ok`, ruff clean, the docs gate exits 0, and the last command prints 0 (nothing of the editor is staged for publishing).

- [ ] **Step 5: Commit**

```bash
git add -- tools/EDIT_SITE_README.md tools/README.md README.md tools/site_editor
git commit -m "docs: site editor guide and tool index rows"
```
