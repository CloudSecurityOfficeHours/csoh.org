# Kill Chain Data File Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Publish every kill chain as one JSON file with a schema, generated from the pages and gated so the two cannot disagree.

**Architecture:** A parser turns one technical breach page into a dictionary. A builder adds what the page does not hold (timeline order and dates, industries, platform and actor tables, technique names, beginner page and deck links), writes `kill-chains.json`, and checks it against a hand-written schema with a small standard-library validator. The file is committed and a `--check` gate compares it with what the pages produce.

**Tech Stack:** Python 3.10+, standard library only. JSON Schema 2020-12. No new dependency in CI.

**Spec:** `docs/superpowers/specs/2027-01-01-kill-chain-data-and-older-breaches-design.md`

## Global Constraints

- Standard library only in every tool. Nothing is installed in a gate.
- Nothing in `kill-chains.json` is typed by hand. The schema is.
- All text fields are plain: tags removed, entities decoded, runs of whitespace collapsed to one space, paragraphs joined with a blank line.
- No generation time and no `dateModified` in the file.
- Chains are in timeline order, newest first. Output is `json.dumps(doc, indent=2, ensure_ascii=False)` plus a final newline.
- No breach page is edited. Editing one makes its published decks stale.
- Authored text has no em dash, en dash or spaced hyphen used as a dash, in literal or entity form.
- Comments and docs state the current rule and its reason, with no history.
- The pull request must not carry `search-index.json`, `meetings-search-index.json`, sitemap `<lastmod>` changes, or `?v=` and `integrity=` stamps. Run the three commands in `docs/agent-lessons.md` section 4 before opening it; each must print nothing.
- Stage explicit paths. Never `git add -A`.
- Each tool is run twice before its output is trusted, and each check gets a planted defect that it must report.

## Review Focus

1. **A step with no ATT&CK link** (111 of 652 steps). Expect `techniques: []`, not a failure. Test in Task 1.
2. **A detail line with no label** (17 lines). Expect the line kept with `label: null`. Test in Task 1.
3. **Nested markup in text**: glossary links, `no-glossary` spans, `&amp;`, arrows in titles. Expect exact plain text. Test in Task 1.
4. **A technique ID missing from `tools/attack_technique_names.json`.** Expect the build to fail naming the chain and the ID. Test in Task 3.
5. **Housekeeping rewrites a source link on `main`.** Expect the data file regenerated in the same commit, or the next pull request fails a gate it did not break. Covered in Task 5.

---

### Task 1: Page parser

**Files:**
- Create: `tools/kill_chain_page.py`

**Interfaces:**
- Produces: `parse_page(html: str, slug: str) -> dict` and `plain(fragment: str) -> str`. Raises `PageError(slug, message)` when a required part is missing. `python3 tools/kill_chain_page.py --self-test` exits 0 or 1.
- The returned dictionary has exactly these keys:
  - `title` (str): text of `h2.inc-title`.
  - `period` (str): text of `.inc-meta .inc-year`.
  - `severity` (str): text of `.sev-badge`.
  - `providers` (list[str]): text of each `.inc-meta .prov-tag`, in order.
  - `summary` (str): every `p.inc-summary`, joined with a blank line.
  - `stats` (list of `{"value": str, "label": str}`): from each `.inc-stat`. When the `<strong>` text ends with a colon it is the label (colon removed) and the rest is the value. Otherwise the `<strong>` text is the value and the rest is the label.
  - `published` (str): `datePublished` of the `NewsArticle` JSON-LD block, first ten characters.
  - `steps` (list): see below.
  - `defenses` (list of `{"title": str | None, "text": str}`): the `.def-item`s of the `.def-box` whose `h3` contains "How to Defend". `title` is the leading `<strong>` without its final period; `text` is the rest.
  - `notes` (list of `{"title": str, "text": str}`): every other `.def-box`, title from its `h3`, text from its paragraphs.
  - `sources` (list of `{"title": str, "url": str}`): links of the `.src-box` headed "Primary Sources", then any `.pm-link` whose address the box lacks. Leading emoji and a trailing arrow are removed from titles.
  - `topics` (list of `{"title": str, "url": str}`): links of `.defense-topics-box`, addresses made absolute on `https://csoh.org/`.
  - `deck` (`{"slides_pdf": str, "slides_with_notes_pdf": str, "editable_copy": str}` or `None`): the three links of the `[data-breach-deck]` paragraph, addresses absolute.
- Each step: `number` (int, from `.step-num`), `phase` (str: text of the nearest `.phase-lbl` before it, emoji removed), `title`, `description` (every `p.step-desc`, joined with a blank line), `techniques` (list of IDs such as `T1552.005`, from links to `attack.mitre.org/techniques/`, in order, no repeats), `campaigns` (list of IDs from links to `attack.mitre.org/campaigns/`), `details` (list of `{"label": str | None, "value": str}` from `.step-code` split on `<br>`; the `span.hl` text without its colon is the label), `tags` (text of each `.stag`).

- [ ] **Step 1: Write the self-test first.** One fixture page written inline in the tool, small and covering each shape: two summary paragraphs, both stat shapes, a step with two techniques, a step with none, a step with a campaign link, a detail line with no label, a glossary link and a `no-glossary` span inside a title, `&amp;` in a tag, a second `.def-box`, a `.pm-link` missing from the source box. Assert the whole returned dictionary against a literal. Add refusals: a page with no `.inc-title`, a step with no `.step-title`, and a step before any `.phase-lbl` must each raise `PageError`.
- [ ] **Step 2: Run it and see it fail.** `python3 tools/kill_chain_page.py --self-test; echo $?` prints 1.
- [ ] **Step 3: Implement `parse_page` and `plain`** with `html.parser.HTMLParser`, walking elements by class. Regular expressions over card or step markup must allow attributes on the tag.
- [ ] **Step 4: Run the self-test.** Expect 0.
- [ ] **Step 5: Run over every real page.** `python3 tools/kill_chain_page.py --all` parses each `breaches/*.html`, prints one line of totals, and exits 1 on any `PageError`. Expect 84 pages, 652 steps, 111 steps with no technique, 17 detail lines with no label, 413 stats. A different total means the parser dropped something: find it before going on.
- [ ] **Step 6: Commit** `tools/kill_chain_page.py`.

### Task 2: Schema and validator

**Files:**
- Create: `kill-chains.schema.json`
- Create: `tools/json_schema_lite.py`

**Interfaces:**
- Produces: `validate(instance, schema: dict) -> list[str]`, each error as `"<json pointer>: <message>"`, empty when valid. Raises `Unsupported(keyword)` when the schema uses a keyword the validator does not implement, so the schema cannot rely on a rule nothing checks.
- Keywords implemented: `type` (one name or a list), `properties`, `required`, `additionalProperties` (false only), `items`, `enum`, `const`, `pattern`, `minLength`, `minItems`, `minimum`, `uniqueItems`, `$ref` to `#/$defs/<name>`, `$defs`. Annotations ignored: `$schema`, `$id`, `title`, `description`, `examples`.
- The schema: `$id` is `https://csoh.org/kill-chains.schema.json`. Every object sets `additionalProperties: false` and lists every key as required; a value that can be absent is typed `["string", "null"]` or `["object", "null"]`. Every property has a `description` a reader can use without the page. Patterns: `slug` `^[a-z0-9]+(-[a-z0-9]+)*$`, dates `^\d{4}-\d{2}-\d{2}$`, technique IDs `^T\d{4}(\.\d{3})?$`, campaign IDs `^C\d{4}$`, `schema_version` `^\d+\.\d+\.\d+$`, every address `^https://`.
- Document shape, top level: `$schema`, `schema_version` (`"1.0.0"`), `attack_version`, `license` (`{"name": "CC BY-NC 4.0", "url": "https://creativecommons.org/licenses/by-nc/4.0/"}`), `documentation` (`https://csoh.org/breach-kill-chain-data.html`), `source` (`https://csoh.org/breach-timeline.html`), `count`, `chains`.
- Chain shape: the keys of Task 1's dictionary, except that `deck` becomes `decks` (list of `{"level": "technical" | "beginner", "slides_pdf", "slides_with_notes_pdf", "editable_copy"}`) and each technique becomes `{"id", "name", "url"}`; plus `slug`, `url`, `beginner_url` (string or null), `reported`, `industries` (list[str]), `platforms` (list of `{"id", "name"}`), `actor` (`{"group", "group_name", "name", "note"}`, the last two string or null).

- [ ] **Step 1: Write the validator's self-test.** For each implemented keyword, one instance that passes and one that fails with the pointer named. A schema using `oneOf` must raise `Unsupported`. A `$ref` to a missing definition must raise.
- [ ] **Step 2: Run it and see it fail.**
- [ ] **Step 3: Implement `validate`.**
- [ ] **Step 4: Run the self-test.** Expect 0.
- [ ] **Step 5: Write `kill-chains.schema.json`** to the shapes above.
- [ ] **Step 6: Cross-check once against the reference implementation**, outside the repo and outside CI: in a scratch virtual environment install `jsonschema`, and confirm it and `json_schema_lite` agree on a valid document and on ten planted defects (a missing key, an extra key, a wrong type, a bad pattern at each level). Record nothing in the repo; report the result.
- [ ] **Step 7: Commit** both files.

### Task 3: Builder and data file

**Files:**
- Create: `tools/build_kill_chain_json.py`
- Create: `kill-chains.json`

**Interfaces:**
- Consumes: `kill_chain_page.parse_page`, `json_schema_lite.validate`, `register_kill_chain.read_chains(timeline_html)` (slugs in card order), `kill_chain_facets.CHAINS`, `.PLATFORMS`, `.ACTOR_GROUPS`, `tools/attack_technique_names.json`.
- Produces: `build(root: Path) -> dict`, `render(doc: dict) -> str`. Command line: no flag writes `kill-chains.json`; `--check` exits 1 when the file on disk differs from `render(build(root))` or the document fails the schema, printing the first differing chain; `--self-test` exits 0 or 1.
- `reported` and `industries` come from the chain's card on `breach-timeline.html` (`data-reported`, and the comma list in `.industries-hit`; an absent list is `[]`).
- `beginner_url` is set when `breaches/beginner/<slug>.html` is tracked. The beginner deck is read from that page's `[data-beginner-deck]` paragraph.
- `ATTACK_VERSION` is a constant. Set it only after Step 5 confirms it.
- Every problem is collected and printed together, each naming its chain. A technique ID with no name, a chain with no line in `CHAINS`, and a page with no timeline card are problems.

- [ ] **Step 1: Write the self-test.** A two-chain site in a temporary directory (timeline, two pages, one beginner page, a names file). Assert chain order follows the cards, `beginner_url` is null for the chain without one, and `render` is byte-identical on a second run. Refusals: a technique ID missing from the names file fails naming chain and ID; a page with no card fails; a document with an extra key fails the schema.
- [ ] **Step 2: Run it and see it fail.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the self-test, then build twice.** `python3 tools/build_kill_chain_json.py && cp kill-chains.json /tmp/a && python3 tools/build_kill_chain_json.py && cmp kill-chains.json /tmp/a` prints nothing. `--check` exits 0.
- [ ] **Step 5: Settle `ATTACK_VERSION`.** Download MITRE's released STIX bundle for the version the site says it follows (`docs/agent-lessons.md`: v19) into a new empty scratch directory, and compare every ID and name in `tools/attack_technique_names.json` with it. If all match, the constant is that version. If any differ, list them, try the next release, and report what was found. Do not guess.
- [ ] **Step 6: Controls.** Each must make `--check` exit 1, then be restored from a scratch copy: change one word in a step description of one page; delete one source link; add a key by hand to `kill-chains.json`.
- [ ] **Step 7: Spot-check three chains by eye** against their pages (capital-one, 3cx-x-trader for the campaign link, and the page with a second `.def-box`): step count, technique IDs, source count, stats.
- [ ] **Step 8: Commit** the tool and `kill-chains.json`.

### Task 4: Publish the two files

**Files:**
- Modify: `tools/site-publish.filter` (two `+ /` lines beside the other JSON names, and the comment that lists them)
- Modify: `nginx.conf` (two `location =` blocks copied from `glossary-usage.json`, and the comment that lists them)
- Modify: `.github/workflows/deploy.yml` (`paths:`)
- Modify: `CLAUDE.md` ("Registering a new asset": the count and list of named JSON files)

- [ ] **Step 1: Make the three edits.**
- [ ] **Step 2: Prove the allow-list was extended, not opened.** Run the two blocks under "Before deploying, prove the allow-list was extended" in `CLAUDE.md` for both file names. Both files must be staged, and `zz-plant.json` must not be. Remove the plant even if staging fails.
- [ ] **Step 3: Run the path filter diff** from `CLAUDE.md` ("Diff the published set against the patterns"). Expect exactly one uncovered file, `search-index.json`. Control: touch a planted file in the staged directory and see it reported.
- [ ] **Step 4: `python3 tools/check_nginx_lock.py`** if Docker is running. If it is not, say so in the report; an exact `location =` beats the regex deny regardless of order.
- [ ] **Step 5: Commit.**

### Task 5: Gate, fixers and housekeeping

**Files:**
- Modify: `.github/workflows/validate-html.yml` (a step after "Assert the kill chain lists", same shape: the three self-tests, then `--check`, collected into one status)
- Modify: `tools/docs_review.py` (`FIXERS` gains `['build_kill_chain_json.py']`; `GATES` gains `['build_kill_chain_json.py', '--check']`)
- Modify: `.github/workflows/site-update-deploy.yml` (in `commit-housekeeping`, after the step that applies the link map to pages: run the builder and `git add kill-chains.json` when it changed)

- [ ] **Step 1: Read each file's existing pattern and follow it.** In `docs_review.py`, check whether its self-test asserts the lists; update the planted cases if so.
- [ ] **Step 2: Run** `python3 tools/docs_review.py self-test` and expect 0.
- [ ] **Step 3: Rehearse the housekeeping step locally.** Change one source address in a scratch copy of the repo, run the step's commands, and confirm `kill-chains.json` is the only extra file staged and `--check` passes afterwards.
- [ ] **Step 4: Lint the workflows** with `actionlint` if installed; otherwise parse both with `yaml.safe_load`.
- [ ] **Step 5: Commit.** The commit message must not contain a CI-skip marker.

### Task 6: The data page and its links

**Files:**
- Create: `breach-kill-chain-data.html` (copy head, chrome and footer from `breach-kill-chain-index.html`)
- Create: `img/og/breach-kill-chain-data.jpg` (add its tuple to `tools/generate_og_images.py` and run it)
- Modify: `breach-timeline.html`, `breach-kill-chain-index.html`, `breach-kill-chain-decks.html` (one sentence linking the data page, outside every generated marker)
- Modify: `tools/sync_chrome.py` (`active_href_for`: the page highlights `breach-timeline.html`; it is not added to the nav)
- Modify: `sitemap.xml`, `tools/crosslink_pages.py` (`TARGET_PAGES`), `llms.txt`, `README.md`, `ARCHITECTURE.md`, `tools/README.md`, `CLAUDE.md` (a row in the Generated content table)

**Page content:** what the file is and who it is for; the two download links; the licence; a table of every field with its type and meaning, generated by hand from the schema's descriptions; how versions change; two worked queries with `jq` (chains that use a given technique; chains by platform with their first step); a note that the pages are the text of record and how to report an error. The chain count sits inside the `breaches` count marker, so `sync_counts.py` owns it. Code blocks declare a language. No inline style or script.

- [ ] **Step 1: Write the page and register it** in the files above. Run `tools/sync_chrome.py`, `tools/crosslink_pages.py` for this page only (call `crosslink_page()` on it, or revert every other file the script touched), `tools/sync_whats_new.py`, `tools/sync_counts.py`, `update_sri.py`.
- [ ] **Step 2: Test both queries** against the real `kill-chains.json` and paste only output that was produced.
- [ ] **Step 3: Run every gate in `validate-html.yml`** locally, reading the commands from the file (split each at its first redirection). Run the HTML validator differentially against the merge base. Each generator twice.
- [ ] **Step 4: Render under production's CSP** with Playwright (copy the live header from `curl -sI https://csoh.org/`), scripts on and off, light and dark, at 375 and 1280 pixels wide. Plant an inline `<style>` and confirm the check reports it. Take a full-page screenshot and look at it.
- [ ] **Step 5: Restore what the pipeline regenerates** (`search-index.json`, stamps) from `origin/main`, then run the three commands from `docs/agent-lessons.md` section 4.
- [ ] **Step 6: Commit.**

### Task 7: Review and pull request

- [ ] **Step 1: One fresh reviewer reads the whole branch** against the spec and this plan, with the code and no summary of it.
- [ ] **Step 2: Fix what it finds, re-run the gates.**
- [ ] **Step 3: Push the branch and open the pull request.** The body lists what was verified and how, what could not be verified here (nginx without Docker, the three origins until deploy), and the production check to run after merge: twelve requests for each file, wanting twelve 200s.
