# Solo Builder Path Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A branch, committed locally and ready for Shawn's review, that adds the page `cloud-security-for-solo-builders.html`, a fourth door on the home page, a Learn menu entry, four inbound links and the page's registration, and that brings every deck the work touches back in step with its page.

**Architecture:** Static, hand-written HTML. The page is a sibling of `learning-path.html` (same head, chrome and stage cards) with one new component, the step block, styled in `style.css`. A source sheet is written first. It fixes each step's section anchor, kill chain and role, and provider documentation links, and the page and both reviews work from it.

**Tech Stack:** HTML, CSS in `style.css`, the repo's Python tools (Python 3.10, which has Playwright and Pillow), the Google Slides connector for in-place deck edits.

**Spec:** `docs/superpowers/specs/2027-01-01-solo-builder-path-design.md`. Read it first. This plan does not repeat its stage tables.

## Global Constraints

- The reader is a developer who is not a security person. Every term is defined at first use.
- No inline `<script>` or `<style>`, and no `style=` attribute. New CSS goes in `style.css`. A dark rule goes in the `[data-theme="dark"]` branch, followed by `python3 tools/sync_dark_branch.py`.
- No em dashes, en dashes, or spaced hyphens used as dashes, in the page or in any doc this plan writes.
- No ranking of third parties, no prices, no named commercial products. A tool is named only as an example.
- The page carries no commands.
- Provider names and provider facts appear only in the per-stage provider tables, never in a step's How.
- At most five steps in each of stages 1 to 4.
- Kill chain links open `breaches/beginner/<slug>.html`.
- Time is one of: Minutes, About an hour, An afternoon. Cost is one of: Free, Free allowance, Paid.
- Nav and footer change only through `CANON_NAV` in `tools/sync_chrome.py`.
- Every generator that is run is run twice; the second run must change nothing.
- Nothing is pushed and no pull request is opened without Shawn's word. Commits name explicit paths. No commit message holds a CI-skip marker.
- No commit carries what main regenerates: `search-index.json`, `meetings-search-index.json`, `?v=` and `integrity=` stamps, sitemap `<lastmod>` changes to existing entries, next-session dates.
- No new deck file is uploaded and nothing is trashed.

## Review Focus

1. **A phone at 320px with scripts off.** The provider tables must scroll inside their own wrapper, the page must not scroll sideways, and the nav must be reachable. Pinned in the render check (Task 2, run again in Tasks 3 and 9).
2. **Dark mode.** Step labels, step text, links and table cells must clear 4.5:1 on a fresh load under dark emulation. Pinned in the render check.
3. **A reader who arrives on a deep link.** Every contents link, stage card and step id must resolve, and ids must be unique. Pinned in the page check (Task 2).
4. **A provider link that moves or lands on a sign-in page.** Each provider table link is opened in a browser when written and again at the end, and the link normalizer's dry run is read for the new page. Pinned in Tasks 1 and 9.
5. **Site search in the reader's own words.** A search for solo, startup, founder or indie must find the page. Pinned in Task 9.

## Fixed names

| Thing | Value |
|---|---|
| Page | `cloud-security-for-solo-builders.html` |
| `<h1>` | Cloud Security for Solo Builders |
| `<title>` | `Cloud Security for Solo Builders - CSOH` (the site's title form, as on the other root pages) |
| Section ids, in order | `how-to-use`, `not`, `roadmap-overview`, `stage-1`, `stage-2`, `stage-3`, `stage-4`, `stage-5`, `platforms`, `where-next` |
| Stage headings | Stage 1: Day one, the accounts you own. Stage 2: Before the first deploy. Stage 3: Before the first customer's data. Stage 4: Before the first security questionnaire. Stage 5: Staying current. |
| Stage cards | `pillar-card pillar-card-stage1` to `pillar-card-stage5`, inside `pillar-grid`, each linking `#stage-N` |
| Step block | `<article class="path-step" id="step-SLUG">` holding one `<h3>` and one `<dl class="path-step__parts">` |
| Step parts, in order | `<dt>` texts: Do this, Why, How, Go deeper, Time and cost. Go deeper is left out when the source sheet has no page for the step. |
| Provider table | `<div class="table-scroll"><table class="compact-table compact-table--full">`, one per stage, columns Step, AWS, Azure, Google Cloud. Stage 2 adds a GitHub column, because its steps are about the build system and the site's pipeline how-tos use GitHub Actions. |
| What can wait | `<h3>What can wait</h3>` and a `<ul>`, last in each of stages 1 to 4 |
| Nav entry | `<li class="mega-featured"><a href="cloud-security-for-solo-builders.html">Solo Builder Path<span class="mega-tag">Building your own product</span></a></li>`, directly after the Learning Path entry |
| Door | kicker "Building your own product", heading "Secure it as you build", action line "Start the builder path" |
| Source sheet | `docs/superpowers/plans/2027-01-01-solo-builder-path-sources.md` |
| Scratch folder `$W` | `/private/tmp/claude-502/s/675165472892/scratchpad/solo-path`. It belongs to one session. A later session uses its own scratchpad and rewrites the two scratch scripts from their contracts below. |

## File map

- Create: `cloud-security-for-solo-builders.html`, `img/og/cloud-security-for-solo-builders.jpg`, the source sheet.
- Modify for the page: `style.css` (step block, door grid, and the generated dark mirror if a dark rule is added).
- Modify for registration: `sitemap.xml`, `README.md`, `ARCHITECTURE.md`, `llms.txt`, `tools/crosslink_pages.py`, `tools/check_mobile_layout.py`, `tools/generate_og_images.py`, and what `tools/sync_whats_new.py` and `tools/sync_glossary_usage.py` write.
- Modify for entry points: `index.html`, `tools/sync_chrome.py` and every page it stamps.
- Modify for inbound links: `learning-path.html`, `cloud-security-best-practices.html`, `landing-zones.html`, `cloud-deployment.html`.
- Modify for decks: `tools/decks/topics/published.json`, and where a deck's text changes, its `.deck` outline, `slides/topics/<slug>-slides-with-notes.pdf` and `tools/decks/notes.json`.

## Render procedure

Used wherever a task says "render". A `style.css` edit makes every page's SRI stamp stale, and a browser then drops the stylesheet.

1. Commit the task's work first.
2. Run `python3 update_sri.py`.
3. Render.
4. Confirm that only stamps changed, then discard them:

```bash
git diff -U0 | grep -E '^[-+]' | grep -vE '^(\+\+\+|---)' | grep -vE '\?v=[0-9a-f]|integrity="sha'
```

Expected: no output. Then `git checkout -- .`

---

### Task 1: Baseline and the source sheet

**Files:**
- Create: `docs/superpowers/plans/2027-01-01-solo-builder-path-sources.md`
- Scratch: `$W/stale-before.txt`, `$W/check_sources.py`

**Interfaces:**
- Produces: the source sheet. Per stage, a step table with columns `id | Do this | Go deeper | Chain | Role | Support | Time | Cost`, and a provider table with columns `id | AWS | AWS doc | Azure | Azure doc | Google Cloud | Google Cloud doc | checked` (stage 2 adds `GitHub | GitHub doc`). `id` is the step's `SLUG`. `Go deeper` is `page.html#anchor` or `none`. `Chain` is a slug or `none`. `Role` is `way-in`, `limits` or blank. `Support` names the heading on the chain's technical page that backs the role. `checked` is the date the links were opened.
- Produces: `$W/stale-before.txt`, read by Task 7.

- [ ] **Step 1: Put the branch on current main**

Run: `git fetch origin main && git rebase origin/main && mkdir -p "$W/shots"`
Expected: a clean rebase (the branch holds only docs commits).

- [ ] **Step 2: Record which decks are stale before any page is edited**

```bash
for k in topic howto breach beginner; do python3 tools/build_${k}_decks.py --stale --published-only; done > "$W/stale-before.txt" 2>&1
```

Expected when this plan was written: the topic list names `learning-path` (sections `beginner`, `intermediate`) and `cloud-security-resume-guide`; the other three kinds name none. Believe the file, not this sentence.

- [ ] **Step 3: Write `$W/check_sources.py` and watch it fail**

It reads the sheet and exits 1, naming each failure, unless: stages 1 to 4 each have one to five steps; every `Go deeper` anchor is an `id` in the named page; every chain has both `breaches/<slug>.html` and `breaches/beginner/<slug>.html` and a role; every doc link's host is one of `docs.aws.amazon.com`, `aws.amazon.com`, `learn.microsoft.com`, `cloud.google.com`, `docs.cloud.google.com`, `support.google.com`, `docs.github.com`; every provider row has a `checked` date.

Run: `python3 "$W/check_sources.py"`
Expected: FAIL, no steps found.

- [ ] **Step 4: Fill in the sheet**

Start from the candidates in the spec's stage tables and keep at most five per stage. For each step:
- Find the closest section of the candidate page and record its anchor. A page that has no section this reader could use gets `none`.
- Open the chain's technical page. `way-in` needs the chain's opening move to be this step's gap (the opening-move column of the table on `breach-lessons.html` is the quick check). `limits` needs the control to be named in the page's "How to Defend Against This Chain" section. Neither: try the next candidate, then record `none`.
- For each provider cell, open that provider's documentation page in a browser, and record what the thing is called there and the page's address. Never write a name or an address from memory.

- [ ] **Step 5: Run the check, then prove it can fail**

Run: `python3 "$W/check_sources.py"`
Expected: PASS. Then change one anchor to `#nope`, confirm the run fails and names it, and restore the anchor.

- [ ] **Step 6: Commit**

```bash
git add -- docs/superpowers/plans/2027-01-01-solo-builder-path-sources.md
git commit -m "Add the source sheet for the solo builder path" -- docs/superpowers/plans/2027-01-01-solo-builder-path-sources.md
```

### Task 2: Page skeleton, step block and registration

**Files:**
- Create: `cloud-security-for-solo-builders.html`, `img/og/cloud-security-for-solo-builders.jpg`
- Modify: `style.css`, `sitemap.xml`, `README.md`, `ARCHITECTURE.md`, `llms.txt`, `tools/crosslink_pages.py`, `tools/check_mobile_layout.py`, `tools/generate_og_images.py`, `whats-new.html`, `whats-new.xml`, `index.html`
- Scratch: `$W/check_path_page.py`, `$W/render_check.py`

**Interfaces:**
- Consumes: the source sheet.
- Produces: `python3 "$W/check_path_page.py" [--final]` and `python3 "$W/render_check.py" PAGE...`, used by every later task.

- [ ] **Step 1: Write `$W/check_path_page.py` and watch it fail**

It exits 1, naming each failure, unless all of these hold for the page:
- every `article.path-step` has an `id` starting `step-`, one `<h3>`, and a `dl.path-step__parts` whose `<dt>` texts are the step parts in the fixed order;
- stages 1 to 4 each hold at most five steps;
- every `href="#..."` on the page resolves, and every `id` is unique;
- every link into `breaches/` points into `breaches/beginner/`;
- each How `<dd>` holds one `<ol>` of two to five items, and nothing else;
- no How `<dd>` holds an external link or any of the words AWS, Azure, Google Cloud, GCP, GitHub;
- every external link in a provider table is an address in the source sheet;
- the text of `<main>` holds no U+2014, no U+2013, no spaced hyphen, and no `$` followed by a digit;
- Time and cost `<dd>` texts use only the fixed values.

With `--final` it also requires each of stages 1 to 4 to hold at least one step, and the page's step ids to equal the sheet's.

Run: `python3 "$W/check_path_page.py"`
Expected: FAIL, the page does not exist.

- [ ] **Step 2: Create the page from `learning-path.html`**

Keep the head's script and stylesheet tags byte for byte. Change the title, description, keywords, canonical and `hreflang` addresses, Open Graph and Twitter tags, article tags, and set every date to today. Point `og:image` and `twitter:image` at `https://csoh.org/img/og/cloud-security-for-solo-builders.jpg`. Keep the `HowTo` structured data with five `HowToStep` entries, one per stage, and `datePublished` today. In `<main>`: the `page-meta` line with no deck lines and no deck preview, an opening info box, the contents list, then one `<section>` per id in the fixed order, each with its `<h2>` and no body yet, then the author card. The five stage cards are the body of `roadmap-overview`. Drop the sibling's `page-photo` images.

The opening names the reader in the words they would search for: a solo founder, an indie developer, a startup of one or two people.

- [ ] **Step 3: Style the step block**

Add one block to `style.css` for `.path-step` and `.path-step__parts`: labels in a narrow left column from 640px up, stacked below that, label text small and bold. Use existing colour tokens only, so no dark rule is needed. If a colour that is not a token is unavoidable, add its dark rule and run `python3 tools/sync_dark_branch.py`.

Run: `python3 tools/sync_dark_branch.py --check`
Expected: exit 0.

- [ ] **Step 4: Register the page**

- `sitemap.xml`: a `<url>` block after the learning path's, `<lastmod>` today, `monthly`, priority `0.8`.
- `README.md`: a row in each guide table that lists the learning path, a `###` description entry beside the learning path's, and a line in the project tree.
- `ARCHITECTURE.md`: the page's name in the bullet that lists `learning-path.html`.
- `llms.txt`: a line after the learning path's.
- `tools/crosslink_pages.py`: the page in `TARGET_PAGES`, after `learning-path.html`.
- `tools/check_mobile_layout.py`: the page in `DEFAULT_PAGES`, after `learning-path.html`.
- `tools/generate_og_images.py`: a tuple `("cloud-security-for-solo-builders.html", "Cloud Security for Solo Builders", <one line>, "Builder Path")`, then `python3 tools/generate_og_images.py --pages cloud-security-for-solo-builders.html`. Confirm the image is 1200 by 630. Do not make a `.webp` for it.
- `python3 tools/sync_whats_new.py`, twice.
- `tools/sync_beginner_links.py` is left alone. It works from a fixed list of breach hub pages, every chain already has a beginner version, and the page check holds this page's links to that form.

- [ ] **Step 5: Run the gates a new page can trip**

```bash
for c in "tools/check_csp.py" "tools/check_jsonld.py" "tools/check_crosslink_coverage.py" "tools/check_glossary_coverage.py" "tools/check_docs_consistency.py --check" "tools/check_readme_coverage.py --check" "tools/sync_whats_new.py --check" "tools/add_theme_script.py --check" "tools/sync_chrome.py --check" "tools/check_svg_dimensions.py"; do sh -c "python3 $c" >/dev/null 2>&1; echo "$? $c"; done
```

Expected: every line starts with `0`. Control: remove the page's name from `ARCHITECTURE.md`, confirm `check_readme_coverage.py` exits 1, and restore it.

- [ ] **Step 6: Write `$W/render_check.py`**

It serves the repo with `tools/local_server.py`, adds production's `content-security-policy` header (read from `nginx-security-headers.conf`) to every page response through `route.fulfill`, and loads each named page fresh in eight settings: scripts on and off, light and dark (browser-level colour scheme emulation), 320px and 1280px wide. In each it asserts `document.styleSheets.length > 0`, no sideways scroll of the document, and no console error that mentions `Content Security Policy` or `Integrity`. At 320px with scripts off it asserts that a nav link is visible. In dark and in light it computes contrast for `.path-step dt`, `.path-step dd`, `.path-step a` and provider table cells against their blended background and requires 4.5:1. It saves a full-page screenshot per setting to `$W/shots/`. It runs the same assertions on `learning-path.html` as the known-good control. With `--plant CSS` it appends that CSS to the `style.css` it serves and strips `integrity` from the HTML it serves, so a planted defect can be shown to fail.

- [ ] **Step 7: Commit, then render**

Commit the page, `style.css`, the image and every registration file by path. Then follow the render procedure with:

Run: `python3 "$W/render_check.py" cloud-security-for-solo-builders.html`
Expected: PASS in all eight settings for both pages. Control: run it again with `--plant ':root{--text-color:#999}'` and confirm the contrast assertion fails.

### Task 3: Stage 1 and the pilot read

**Files:**
- Modify: `cloud-security-for-solo-builders.html`

**Interfaces:**
- Consumes: the source sheet's stage 1 rows, `check_path_page.py`, `render_check.py`.

- [ ] **Step 1: Write `how-to-use`, `not` and stage 1**

`how-to-use` says: work in stage order; stop at a stage whose event has not happened; each step says what to do and how, and its links are for going deeper; where the reader on a hosting or backend platform should look (`#platforms`). `not` says what the path is not, per the spec, and ends by pointing the reader who works for a company and wants a security career to the learning path. Stage 1 gets a one-line goal, its steps from the sheet in the step block, its provider table, and "What can wait". Each Why states its chain's role in words: "how the attacker got in" or "what would have limited it". Each "What can wait" item names what would end the wait and links to the site's page on the subject.

- [ ] **Step 2: Run the page check**

Run: `python3 "$W/check_path_page.py"`
Expected: PASS.

- [ ] **Step 3: Pilot read by a fresh agent**

Dispatch one general-purpose agent with this brief and nothing else about the project: "You are a web developer who has shipped an app and has never done security work. Read only the sections `how-to-use`, `not` and `stage-1` of the file at PATH. List every word or phrase you would have to look up, and every step you could not start on today and why. Do not suggest rewrites." Fix what it reports, and run the page check again.

- [ ] **Step 4: Commit, then render**

Run: `python3 "$W/render_check.py" cloud-security-for-solo-builders.html`
Expected: PASS. Look at the 320px and 1280px screenshots in both themes.

### Task 4: The home page door and the Learn menu entry

**Files:**
- Modify: `index.html`, `style.css`, `README.md`, `tools/sync_chrome.py`, and every page `sync_chrome.py` stamps

- [ ] **Step 1: Add the door**

In `index.html`, a fourth `a.door-card` in third place, with the fixed kicker, heading and action line, and a body of one or two sentences. In `style.css`, change `.door-grid` to two columns above 800px (two by two), keep one column at 800px and below, and rewrite the comment above it to state the rule as it now is. In `README.md`, rewrite the line that lists the doors.

- [ ] **Step 2: Add the nav entry**

Add the fixed nav entry to `CANON_NAV`. Run `python3 tools/sync_chrome.py` twice; the second run must change nothing.

Run: `python3 tools/sync_chrome.py --check`
Expected: exit 0.

- [ ] **Step 3: Commit, then render both door layouts**

Render `index.html` as committed (two by two). Then, in the working tree only, switch `.door-grid` to four columns above 1100px and two columns from 801px to 1100px, and render again to a second folder. Discard that edit. Open the Learn menu at 1280px and at the hamburger width and screenshot it.

Run: `python3 "$W/render_check.py" index.html`
Expected: PASS for both layouts. Check by eye that the doors share the page's centre line and that no door is stretched.

- [ ] **Step 4: Stop for Shawn**

Send him the stage 1 screenshots and both door layouts (light and dark, phone and desktop). Ask two things: whether the step shape is right, and which door layout he wants. Apply his answers and commit before going on.

### Task 5: Stages 2 to 4

**Files:**
- Modify: `cloud-security-for-solo-builders.html`

- [ ] **Step 1: Write stages 2, 3 and 4** in the shape Shawn approved in Task 4, from the source sheet, each with its goal line, steps, provider table and "What can wait". Stage 4's insurance and legal step is two or three sentences and gives no product or legal advice.

- [ ] **Step 2: Run the page check**

Run: `python3 "$W/check_path_page.py"`
Expected: PASS.

- [ ] **Step 3: Commit**

### Task 6: Stage 5, the platforms section, the close, and glossary links

**Files:**
- Modify: `cloud-security-for-solo-builders.html`, `glossary.html`, `glossary-usage.json`

- [ ] **Step 1: Write stage 5, `platforms` and `where-next`**

Stage 5 follows the spec: the monthly review, the quarterly check, the events that mean "re-read the stage above", the Friday session, and the question the routine answers. `platforms` says which steps carry over unchanged to a hosting or backend platform and what to look for in that platform's settings, and names no platform. `where-next` links the best practices page, the how-to guides, the kill chain timeline, and the learning path for the reader who wants a career.

- [ ] **Step 2: Bring the structured data and the contents list in step** with the final headings.

- [ ] **Step 3: Add glossary links to this page only**

Call `crosslink_page()` from `tools/crosslink_pages.py` on this page alone, with the patterns and term map that its `main()` builds. Read every link it added and remove any that mislinks a word. Then run `python3 tools/sync_glossary_usage.py` twice.

Run: `python3 tools/sync_glossary_usage.py --check && git status --short`
Expected: exit 0, and no page changed other than this one, `glossary.html` and `glossary-usage.json`.

- [ ] **Step 4: Run the page check in full**

Run: `python3 "$W/check_path_page.py" --final`
Expected: PASS. Report the word count of `<main>`.

- [ ] **Step 5: Commit**

### Task 7: Inbound links and the decks they touch

**Files:**
- Modify: `learning-path.html`, `cloud-security-best-practices.html`, `landing-zones.html`, `cloud-deployment.html`, `tools/decks/topics/published.json`, and for a deck whose text changes: its outline in `tools/decks/topics/`, its notes PDF in `slides/topics/`, `tools/decks/notes.json`

**Interfaces:**
- Consumes: `$W/stale-before.txt`. The helper scripts in `/Users/shawn/.claude/projects/-Users-shawn-csoh-org/deck-tools/` (`mark_reviewed.py`, `dl.py`, `inplace_cmp.py`, `inplace_plan.py`), run from the repo root.

- [ ] **Step 1: Add the four links**

One sentence each: near the top of `learning-path.html` for the reader building a product; in `cloud-security-best-practices.html`; in the `when-not` section of `landing-zones.html`; in the section of `cloud-deployment.html` on copying the setup. Each deck's entry in `tools/decks/topics/published.json` lists the section ids it cites; where a spot outside them reads as well, use it. Commit.

- [ ] **Step 2: List what this work made stale**

```bash
for k in topic howto breach beginner; do python3 tools/build_${k}_decks.py --stale --published-only; done > "$W/stale-after.txt" 2>&1
diff "$W/stale-before.txt" "$W/stale-after.txt"
```

The decks to fix are every deck the diff adds or changes, plus any deck that was already stale for a page edited in Step 1. A deck is recorded whole, so it cannot be cleared for the new sentence alone.

- [ ] **Step 3: For each such deck, decide whether a slide or a note has to change**

Print the changed sections as the deck tool sees them, now and at the commit that last recorded the deck, and compare. That commit is the newest one to `tools/decks/topics/published.json` whose diff touches the deck's entry; check it out in a temporary worktree.

Run: `python3 tools/build_topic_decks.py --extract SLUG --sections ID,ID`

Read the deck's outline against the difference. A slide or note has to change when it states something the page no longer says, or quotes a sentence that was reworded.

- [ ] **Step 4: A deck that needs no change**

Run: `python3 /Users/shawn/.claude/projects/-Users-shawn-csoh-org/deck-tools/mark_reviewed.py SLUG`
Expected: `reviewed 1`. It keeps the deck's id and publish date, and refuses if the outline or cover differs from the published one.

- [ ] **Step 5: A deck whose text has to change**

Edit the outline. Then:

```bash
python3 tools/build_topic_decks.py --check
python3 tools/build_topic_decks.py --build SLUG
```

Download the live deck with `dl.py`, list the differences from the build with `inplace_cmp.py`, and make the replacement pairs with `inplace_plan.py`. Send the pairs in one Slides connector `update_presentation` call with `requiredRevisionId`; every reply must report one occurrence changed. Download again; `inplace_cmp.py` must report no differences. If a cited figure changed, compare the pictures too. Then:

```bash
python3 tools/build_topic_decks.py --record SLUG PRESENTATION_ID
python3 tools/build_deck_notes.py --build topics/SLUG
python3 tools/build_topic_decks.py --stamp
python3 tools/build_deck_notes.py --check
```

`PRESENTATION_ID` is the deck's existing id from `published.json`. The link does not change. The notes build needs `pypdf`: check with `python3 -c 'import pypdf'`, and if it is missing, tell Shawn before installing anything.

- [ ] **Step 6: Confirm and commit**

Run the Step 2 loop again.
Expected: the only decks still listed are ones that were in `stale-before.txt` and whose page this work did not edit. Name those in the hand-over. Commit the mapping, outlines, PDFs and `notes.json` by path.

### Task 8: Fact check and developer read

**Files:**
- Modify: `cloud-security-for-solo-builders.html`, the source sheet

- [ ] **Step 1: Fact check by a fresh agent**

Brief: the page path, the source sheet path, and the rule for kill chain roles from the spec. It opens every provider link and every cited chain's technical page, and reports each claim the source does not support, marked Important or Minor. It reads the page's text with a script, not from memory, and sends no personal details in any request.

- [ ] **Step 2: Fix, and repeat with a new agent until a pass reports nothing Important.** A kill chain citation that does not hold is dropped, and its row in the sheet set to `none`.

- [ ] **Step 3: Developer read by two fresh agents**

The Task 3 brief, for the whole page, once as a developer on AWS, Azure or Google Cloud and once as a developer on a hosting platform who has never opened a cloud console. Each then opens every "Go deeper" link and reports any that lands somewhere they could not use.

- [ ] **Step 4: Fix, then re-run**

Run: `python3 "$W/check_path_page.py" --final && python3 "$W/check_sources.py"`
Expected: PASS for both. Repeat Task 6 Step 3 if prose changed. Commit.

### Task 9: Final checks and hand-over

- [ ] **Step 1: Rebase, then every gate**

Run `git fetch origin main && git rebase origin/main`. A conflict in a generated file is resolved by running its generator again (`tools/sync_chrome.py`, `tools/sync_whats_new.py`, `tools/sync_glossary_usage.py`), never by picking a side.

Then run each `python3 tools/...` line from `.github/workflows/validate-html.yml`, and `python3 tools/sync_dark_branch.py --check`.
Expected: exit 0 for each. The stale-deck steps there only warn; their lists must match Task 7 Step 6.

The workflow's Nu HTML Checker step needs a jar that is not on this machine. Do not download it unasked. Say in the hand-over that the new page has not been through that checker and will be when a pull request opens.

- [ ] **Step 2: Render everything**

Run: `python3 "$W/render_check.py" cloud-security-for-solo-builders.html index.html learning-path.html cloud-security-best-practices.html landing-zones.html cloud-deployment.html`
Expected: PASS. Also run `python3 tools/check_mobile_layout.py`.

- [ ] **Step 3: Search finds the page**

Run `python3 tools/build_search_index.py`, then assert that for each of solo, startup, founder and indie some entry in `search-index.json` whose `url` starts `/cloud-security-for-solo-builders.html` holds the word in its `title`, `heading` or `text`.
Expected: four hits. Then `git checkout origin/main -- search-index.json`.

- [ ] **Step 4: Links**

Open each provider table link in a browser again. Run `python3 tools/normalize_urls.py` with no `--apply` (a dry run) and read what it proposes for this page; replace any link it would turn into a redirect or a sign-in address with a stable one. If `lychee` is installed, run it over the new page with `--config .lychee.toml`.

- [ ] **Step 5: Nothing main regenerates is in the branch**

```bash
git fetch -q origin main
git diff --name-only origin/main...HEAD -- search-index.json meetings-search-index.json news.html feed.xml
git diff origin/main...HEAD -- sitemap.xml | grep -E '^-[[:space:]]*<lastmod>'
git diff origin/main...HEAD -- '*.html' | grep -E '^[-+].*(\?v=[0-9a-f]|integrity="sha)'
```

Expected: no output from any of the three. The new page's own head shows as added lines that match the sibling's stamps; if the third command lists them, confirm they are byte for byte the sibling's and nothing else.

- [ ] **Step 6: Hand over**

Tell Shawn: committed and ready to push; the word count; which steps ended with no kill chain; which decks were marked reviewed and which were edited in place; which decks are still stale and why; and that the branch is neither pushed nor opened as a pull request.
