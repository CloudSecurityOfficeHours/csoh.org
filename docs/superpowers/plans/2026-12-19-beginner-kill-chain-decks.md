# Beginner Kill Chain Decks Implementation Plan (tooling and Uber pilot)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a third deck family, beginner kill chain decks, on the existing deck builder, make the breach hubs lead with a chain's beginner deck, and take the Uber deck through to publication as the pilot.

**Architecture:** A new `BEGINNER` `DeckKind` in `tools/build_beginner_decks.py` reuses the parser, style limits, mapping, stamping, staleness and CLI of `tools/build_breach_decks.py`, with its own beginner page model and page gate. A new renderer, `tools/beginner_deck_render.py`, reuses `breach_deck_render.py` for every shared layout and `topic_deck_render.py` for the map picture, and adds five beginner layouts. The breach-timeline.html strip (written by `BREACH_HUB`) and the breach-kill-chain-decks.html cards (written by `tools/sync_breach_deck_index.py`) read both mappings, so each strip keeps one writer.

**Tech Stack:** Python 3 standard library for `--check` and `--self-test`; python-pptx, Pillow and Playwright for `--build` and `--self-test-render`; Google Drive and Google Slides connectors for publishing.

**Spec:** `docs/superpowers/specs/2026-12-19-beginner-kill-chain-decks-design.md`. Read it with this plan; the plan argues from it.

**Scope:** tooling, hubs, registrations and the Uber pilot. The remaining 76 decks get their own rollout plan, written right after the pilot and executed at once.

**No stops:** Shawn asked for every deck to be built without prompts. Nothing in this plan or the rollout waits for him: the fact review and the Google render check replace his per-deck approval; upload, the public folder, sharing, `--record` and `--stamp` go ahead unasked; the pull request is opened unasked and never merged. Trashing Drive files still waits for his go.

**Where:** the worktree `/Users/shawn/csoh.org/.claude/worktrees/beginner-decks`, branch `csoh/beginner-decks`. Run everything from there. `python3` (the pyenv shim) has python-pptx and Playwright.

## Global Constraints

- No em dash (U+2014) or en dash (U+2013), as a character or an entity, and no spaced hyphen used as a dash, in anything authored: outlines, pages, docs, code comments, commit messages.
- `--check` and `--self-test` use the standard library only; python-pptx, Pillow and Playwright are imported only on `--build` and `--self-test-render` paths.
- No inline `<style>`, `<script>`, `style=` or `on*=`; a new class goes in `style.css` with its dark rule in the `[data-theme="dark"]` branch, then `python3 tools/sync_dark_branch.py` and `python3 update_sri.py`.
- Readability floor: body text at least 18 pt, small labels at least 14 pt, all text at least 4.5:1 against its own fill.
- Deck length: 16 to 28 slides, counting the 3 generated slides (cover, how to use, closing).
- Speaker notes: at most 220 words a slide.
- Reading level of slide text, and separately of notes: Flesch-Kincaid grade at most 9.5, no sentence over 38 words, measured exactly as `check_page.py` measures the page.
- Facts about the incident come only from the beginner page. Definitions come from the page first, else the site's `glossary.html` entry (spec, "Words the page does not explain").
- No ATT&CK technique ID on any slide except as the label of one of the page's own Primary Sources on the sources slide; in notes, only IDs the page gives (for a step slide, only that step's).
- Commits name their paths (`git add -- <paths>`), never `git add -A` or `git add .`. No CI-skip token in any commit message. End each message with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Uploading, creating the public folder and sharing decks view-only to anyone with the link go ahead without asking (Shawn's instruction). Trashing Drive files waits for his go. Never push to main; the branch is pushed only to open its pull request, which is never merged.
- Run every generator twice; the second run must change nothing. Plant a known defect before believing any clean result, then restore.
- Comments state the current rule, never history or dates.

## Review Focus

1. **A step with two "what happened" paragraphs, or with an HTML comparison figure inside it** (1,062 `step-desc` paragraphs across 503 steps; 175 in-step comparison figures, none SVG). A reader expects every paragraph counted as page text and the comparison read as text, not as a second figure. Pinned by `parse_step_paragraphs_and_comparison` (Task 2).
2. **Defenses that name several steps** ("Steps 2 and 3", "Steps 2, 3 and 5", "Steps 2 to 4": 94 of them). A reader expects the deck's label to match the page's exactly and the gate to accept it. Pinned by `defense_multi_step_label` (Task 2).
3. **Re-stamping from either tool.** Re-publishing a technical deck runs `build_breach_decks.py --record`; it must keep the chain's beginner deck leading the timeline strip, and `build_beginner_decks.py --record` must keep the technical link. Pinned by `timeline_stamp_from_either_tool` (Task 3).
4. **A cross-linking run on beginner pages.** `crosslink_pages.py` wraps words in glossary links and `sync_page_finder.py` rewrites the finder; neither may mark a beginner deck stale. Pinned by `hash_ignores_generated_regions` (Task 2).
5. **Curly quotes and apostrophes.** Headings use curly quotes (the heading face draws a straight one as a closing curly), and "Uber's" carries an apostrophe. A reader expects quoted words checked in both quote styles and apostrophes never read as quotes. Pinned by `quote_curly_and_apostrophe` (Task 2).

---

## File Structure

| Path | Change | Responsibility |
|---|---|---|
| `tools/build_breach_decks.py` | modify | Per-layout field limit; the five beginner layouts in `LAYOUTS`, refused for breach and topic kinds; the timeline strip reading both mappings |
| `tools/build_howto_decks.py` | modify | `CardHub` learns an optional lead deck per card |
| `tools/build_beginner_decks.py` | create | Beginner page model, page gate, reading level, deck line, page hash, `BEGINNER` kind, `--extract`, CLI, self-test |
| `tools/beginner_deck_render.py` | create | Page class, cover, footer, generated-slide words, the five beginner layouts, map picture, `verify_pptx`, `RENDER_CASES` |
| `tools/sync_breach_deck_index.py` | modify | Cards lead with the beginner deck; count line |
| `tools/decks/beginner/published.json` | create | `{}` until the pilot is recorded |
| `tools/decks/beginner/uber.deck` | create | The pilot outline |
| `breaches/beginner/*.html` (77) | modify | Reworded "Ready for the technical version?" sentence; Uber gets its deck line at publish |
| `breach-kill-chain-decks.html`, `breach-timeline.html` | modify | Prose for both deck families; folder buttons; generated strips and cards |
| `.github/workflows/validate-html.yml`, `.gitignore`, `LICENSE`, `CLAUDE.md`, `tools/README.md`, `README.md`, `tools/DECKS_README.md` | modify | Registration and documentation |
| `~/.claude/skills/add-beginner-kill-chain/scripts/{scaffold.py,gates.py}` | modify (outside the repo) | New sentence; beginner deck gate in the skill's gates |
| `docs/superpowers/plans/2026-12-19-beginner-kill-chain-decks-pilot-notes.md` | create | Measured cost, page findings, changes for the batches |

---

### Task 1: Shared builder: per-layout field limits and the beginner layouts

**Files:**
- Modify: `tools/build_breach_decks.py` (`LayoutSpec`, `LAYOUTS`, `slide_findings`, `BREACH.layouts`, `CASES`)
- Modify: `tools/build_topic_decks.py` (no layout change expected; its explicit `layouts` set already excludes the new names; confirm with its self-test)

**Interfaces:**
- Produces: `LayoutSpec.max_field_words: int = MAX_FIELD_WORDS`; `BEGINNER_LAYOUTS: frozenset[str] = frozenset({"step", "ideas", "route", "words", "defenses"})`; five `LAYOUTS` entries:
  - `"step"`: `LayoutSpec({"picture": (1, 1, 1, 1), "why": (0, 1, 1, 1), "word": (0, 3, 2, 2)}, "required", ("stage", "phase"), max_prose_words=35, max_field_words=30)`
  - `"ideas"`: `LayoutSpec({"idea": (2, 5, 2, 2)}, "optional", max_field_words=22)`
  - `"route"`: `LayoutSpec({"point": (3, 8, 1, 1)}, "optional", max_field_words=20)`
  - `"words"`: `LayoutSpec({"word": (3, 8, 2, 2)}, "optional", max_field_words=20)`
  - `"defenses"`: `LayoutSpec({"defense": (2, 4, 3, 3)}, "optional", max_field_words=24)`
- A step slide reuses the `stage:` control line (the page's two-digit step number, "01") and `phase:` (the step's label after "Step N: ", e.g. "Getting a Password"). No new `BSlide` field.

- [ ] **Step 1: Write the failing self-test cases** in `build_breach_decks.py`, added to `CASES`:
  - `layout_field_limit_per_layout`: a `step` slide whose `picture:` field is 30 words has no field finding; at 31 words it has exactly one, naming "the limit is 30". A `stats` slide field of 15 words still reports "the limit is 14".
  - `step_layout_parses`: an outline slide with `layout: step`, `stage: 01`, `phase: Getting a Password`, prose, `picture:`, `why:` and two `word:` lines parses with `s.stage == "01"`, `s.items["word"] == [["Infostealer", "harmful software ..."], [...]]`; a `step` slide with no `picture:` line reports "0 picture lines on a step slide; it takes 1".
  - `beginner_layouts_refused_for_breach`: an outline for the `BREACH` kind naming each of the five layouts fails to parse with an unknown-layout error; the same for `build_topic_decks.TOPIC`.
- [ ] **Step 2: Run them and see them fail.** `python3 tools/build_breach_decks.py --self-test` reports the three cases failing.
- [ ] **Step 3: Implement.** Add the field to `LayoutSpec`, the five entries to `LAYOUTS`, `BEGINNER_LAYOUTS`, use `spec.max_field_words` in `slide_findings`, and set `BREACH.layouts=frozenset(LAYOUTS) - {"figure", "list", "code"} - BEGINNER_LAYOUTS`.
- [ ] **Step 4: Run every deck gate.** Each must pass:
  ```bash
  python3 tools/build_breach_decks.py --self-test && python3 tools/build_breach_decks.py --check
  python3 tools/build_topic_decks.py --self-test && python3 tools/build_topic_decks.py --check
  python3 tools/build_howto_decks.py --self-test && python3 tools/build_howto_decks.py --check
  ```
  Expected: every self-test reports all cases passing; every `--check` exits 0.
- [ ] **Step 5: Commit** `tools/build_breach_decks.py` with "Decks: per-layout field limits and the beginner layouts".

---

### Task 2: The beginner page model and page gate

**Files:**
- Create: `tools/build_beginner_decks.py`
- Create: `tools/decks/beginner/published.json` (contents `{}` and a newline)

**Interfaces:**
- Consumes: `bbd` (`build_breach_decks`) as `build_topic_decks.py` imports it, including `DeckKind`, `BDeck`, `BSlide`, `OutlineError`, `NUMBER_RE`, `TECHNIQUE_RE`, `_normalize_number`, `normalize_url`, `main_text`, `PAGER_RE`, `READING_LEVEL_RE`, `deck_line_re`, `deck_line_html`, `HEADER_OPEN_RE`, `_run_cases`, `_plant`, `arg_parser`, `run_mode`; `btd` (`build_topic_decks`) for `figures(page_html) -> dict[str, Figure]`, `parse_topic_page` and `_wiz_findings`.
- Produces:
  ```python
  BEGINNER_DECK_ATTR = "data-beginner-deck"
  MAP_FIGURE = "pl-map-title"          # every beginner page's map SVG title id
  GRADE_LIMIT = 9.5
  SENTENCE_LIMIT = 38
  TECHNICAL_URL = "https://csoh.org/breaches/{slug}.html"

  @dataclass
  class BStep:
      num: str                 # "01"
      label: str               # phase-lbl text after "Step N: ", icon dropped
      title: str
      text: str                # visible text of the whole step
      techniques: set[str]     # IDs on its plain-pro line
      words: list[tuple[str, str]]   # its "New words" (term, definition)

  @dataclass
  class BeginnerPage:
      path: str
      steps: dict[str, BStep]  # page order
      ideas: list[str]         # primer-name texts, icon dropped, page order
      words: set[str]          # every New words term and idea name, lower-cased
      legend: list[str]        # the map's numbered route
      defenses: list[str]      # def-step labels, page order
      sources: dict[str, str]  # normalized Primary Source href -> its label
      numbers: set[str]
      techniques: set[str]
      links: set[str]
      text: str                # visible main text, whitespace collapsed, quotes straightened

  def parse_beginner_page(html: str, path: str) -> BeginnerPage      # OutlineError when it has no kill chain
  def glossary_terms(root: Path) -> set[str]                          # lower-cased <dt id="term-..."> texts, each also without its parenthesis
  def reading_findings(where: str, texts: list[str]) -> list[str]
  def quote_findings(where: str, texts: list[str], page: BeginnerPage) -> list[str]
  def beginner_page_findings(deck: bbd.BDeck, html: str, today: date | None = None) -> list[str]
  def beginner_page_sha256(html: str) -> str
  def extract_text(html: str, path: str) -> str                       # what --extract prints
  ```

The gate's rules, each one finding per breach, each message starting with the slide's `where` (or `<slug>.deck` for deck-level findings):

| Rule | Applies to |
|---|---|
| `deck.page` must be `breaches/beginner/<slug>.html`; `as-of` not in the future | deck |
| A number in digits not in `page.numbers` (`NUMBER_RE`, `_normalize_number`) | title, promise, every slide's text and notes |
| Quoted words (2 or more words inside `"..."` or `“...”`) not in `page.text` | the same |
| Any technique ID on a slide; exception: a `links` slide row whose label equals a `page.sources` label | slide text |
| In notes, an ID not on the page; on a `step` slide, an ID not in that step's `techniques` | notes |
| `stage:` not in `page.steps`; `phase:` not equal to that step's `label` | step slides |
| Step slides' stages not exactly `list(page.steps)` in order, once each | deck |
| An `idea` name not in `page.ideas`; idea names across `ideas` slides not exactly `page.ideas` in order | ideas slides, deck |
| `point` lines across `route` slides not equal in number to `page.legend` | deck |
| A `word` term (step or words slide), lower-cased, not in `page.words` and not in `glossary_terms(ROOT)` | step and words slides |
| A `defense` label not in `page.defenses`; labels across `defenses` slides not exactly `page.defenses` in order | defenses slides, deck |
| A `figure` slide whose figure is not `MAP_FIGURE`, or whose `caption:` is not `none`; not exactly one figure slide | figure slides, deck |
| A link URL not in `page.sources`, not the technical page URL, and not a csoh.org page that exists in the tree; no `links` slide linking the technical page | links slides, deck |
| No `question` slide or no `answer` slide | deck |
| Grade above `GRADE_LIMIT` or a sentence over `SENTENCE_LIMIT` words, measured over all slide text (prose, bullets, fields; not headings, not link URLs) and, separately, over all notes | deck |
| The Wiz disclosure, via `btd._wiz_findings(deck, btd.parse_topic_page(html, deck.page))` | deck |

`reading_findings` copies `syllables`, `sentences` and the grade formula (`0.39 * words/sentences + 11.8 * syllables/words - 15.59`) from `~/.claude/skills/add-beginner-kill-chain/scripts/check_page.py`, with a comment naming that file as the measure it must match. `beginner_page_sha256` hashes `bbd.main_text` of the page with the pager, the reading-level switch, the `<!-- page-finder -->`...`<!-- /page-finder -->` region and any beginner deck line removed. `extract_text` prints, in order: the summary, the stats, each idea, the legend numbered, each step (number, label, title, all text, words, IDs), each defense with its label, the "Ready for the technical version?" text, and the sources with their labels.

- [ ] **Step 1: Write the failing cases** in `CASES` of the new tool, against a synthetic page `BPAGE` (4 steps, with step 02 carrying two `step-desc` paragraphs and an HTML comparison figure; 4 ideas; a 5-point legend; 5 defenses, one labelled "Steps 2 and 3"; Primary Sources including "MITRE T1078"; step 01's plain-pro carrying T1078) and a clean outline `BOUTLINE` that passes:
  - `parse_synthetic_page`: steps `["01", "02", "03", "04"]`, step 01 label "Getting a Password", `len(legend) == 5`, `defenses[1] == "Steps 2 and 3"`, `steps["01"].techniques == {"T1078"}`.
  - `parse_step_paragraphs_and_comparison`: both paragraphs of step 02 and its comparison text are in `steps["02"].text`; `btd.figures(BPAGE)` has only `MAP_FIGURE`.
  - `parse_real_pages`: every `breaches/beginner/*.html` parses; for each, 4 to 8 steps, 4 to 7 ideas, 3 to 8 legend points, 5 to 7 defenses, `MAP_FIGURE` in its figures; `uber` has 6 steps.
  - `clean_outline_passes`: `beginner_page_findings(BOUTLINE deck, BPAGE) == []`.
  - One case per rule in the table, each planting one defect into `BOUTLINE` with `_plant` (which asserts the plant changed the text) and asserting exactly one finding naming it: `number_not_on_page`, `quote_not_on_page`, `technique_on_slide`, `technique_in_notes_wrong_step`, `step_unknown`, `step_label_wrong`, `steps_out_of_order`, `step_missing`, `idea_unknown`, `ideas_incomplete`, `word_unknown`, `route_count_wrong`, `defense_unknown_label`, `defenses_incomplete`, `figure_not_map`, `map_caption_not_none`, `no_map_slide`, `link_not_a_source`, `no_technical_link`, `no_question_or_answer`, `reading_grade_too_high`, `sentence_too_long`, `wiz_disclosure`, `as_of_future`, `page_mismatch`.
  - Controls that must stay clean: `technique_on_sources_slide_ok` (a links row labelled "MITRE T1078"), `word_from_glossary_ok` (a term only `glossary.html` defines, with a planted glossary in the scratch root), `defense_multi_step_label` ("Steps 2 and 3" passes; "Steps 2 to 3" fails), `quote_curly_and_apostrophe` (a curly-quoted phrase on the page passes, the same phrase altered fails, "Uber's" alone never yields a quote finding).
  - `hash_ignores_generated_regions`: wrapping a word in `<a class="glossary-link" href="../../glossary.html#term-x">`, rewriting the page-finder region, the pager or a deck line leaves `beginner_page_sha256` unchanged; changing one visible word changes it.
- [ ] **Step 2: Run and see them fail.** `python3 tools/build_beginner_decks.py --self-test`: every case fails (module skeleton only).
- [ ] **Step 3: Implement** the page model, the gate and the hash, and `--extract SLUG` (added to `bbd.arg_parser(BEGINNER, ...)` as `build_topic_decks.main` adds its own). Define `BEGINNER` with: `name="beginner"`, `outline_dir=Path("tools")/"decks"/"beginner"`, `mapping_path=.../"published.json"`, `deck_attr=BEGINNER_DECK_ATTR`, `header_keys=("title", "page", "as-of", "promise")`, `page_re=re.compile(r"breaches/beginner/[a-z0-9][a-z0-9-]*\.html")`, `layouts=frozenset({"text", "stats", "step", "ideas", "route", "words", "defenses", "figure", "compare", "question", "answer", "links"})`, `control_keys=frozenset({"layout", "stage", "phase", "figure", "caption"})`, `min_slides=16`, `max_slides=28`, `max_notes_words=220`, `pictures=True`, `page_dir=Path("breaches")/"beginner"`, `pages=` a sorted glob of that folder, `renderer="beginner_deck_render"`, `deck_line_class="u-mt-075"`, `deck_line_place="at the end of inc-header, after the stats"`, `entry_keys=("id", "outline_sha256", "page_sha256", "published")`, `page_state` and `page_changes` on `beginner_page_sha256` as `bbd._page_hash_changes` does for breach pages. `insert_deck_line` and `extra_plan`/`extra_findings` come in Task 3; until then `insert_deck_line` raises `NotImplementedError` and the extras are `None`.
- [ ] **Step 4: Run** `python3 tools/build_beginner_decks.py --self-test` (all pass) and `python3 tools/build_beginner_decks.py --check` (exit 0, no outlines yet). Control: copy `BOUTLINE` into `tools/decks/beginner/zz.deck` with `page: breaches/beginner/uber.html`, run `--check`, see findings, delete it.
- [ ] **Step 5: Run** `python3 tools/build_beginner_decks.py --extract uber` and read it against the page in a browser view: every step, idea, legend point, defense and source present, in page order.
- [ ] **Step 6: Commit** the tool and `published.json` with "Beginner decks: page model and gate".

---

### Task 3: Deck line on beginner pages, and the timeline strip led by the beginner deck

**Files:**
- Modify: `tools/build_howto_decks.py` (`CardHub`)
- Modify: `tools/build_breach_decks.py` (`BREACH_HUB`, `BREACH.extra_plan`, `BREACH.extra_findings`, new `timeline_plan`, `timeline_findings`, `beginner_mapping`)
- Modify: `tools/build_beginner_decks.py` (`insert_deck_line`, `extra_plan`, `extra_findings`)

**Interfaces:**
- Produces, in `build_howto_decks.py`: `CardHub` gains fields `lead_label: str = ""` (link text for the card's own deck when a lead deck takes the strip) and `lead_word: str = ""` (inserted in the lead preview's title); methods gain a keyword `lead: dict[str, str] | None = None` (slug to a well-formed lead presentation id): `stamp(html, mapping, lead=None)`, `findings(html, mapping, lead=None)`, `plan(root, mapping, lead=None)`, `check(root, mapping, lead=None)`. With no `lead`, output is byte-for-byte today's.
- The strip a card gets, by which ids exist (L lead, T the card's own):

  | L | T | `deck-actions` line | preview |
  |---|---|---|---|
  | yes | yes | `<strong>Slides:</strong> <a L/export/pdf>PDF</a> <a L/copy>Editable copy</a> <a T/export/pdf>{lead_label}</a>` | L, titled `Preview of the {short name} {lead_word} slides` |
  | yes | no | `<strong>Slides:</strong> <a L/export/pdf>PDF</a> <a L/copy>Editable copy</a>` | L, as above |
  | no | yes | today's strip | T, today's title |

- Produces, in `build_breach_decks.py`: `BREACH_HUB` with `lead_label="Technical slides (PDF)"`, `lead_word="beginner"`; `BEGINNER_MAPPING = Path("tools") / "decks" / "beginner" / "published.json"` (resolved against `ROOT`, so `_set_root` moves it); `beginner_mapping() -> tuple[dict, str | None]` (the file's JSON, or `{}` when absent, plus a problem string when unreadable); `timeline_plan(technical: dict, beginner: dict) -> tuple[dict[Path, str], list[str]]` and `timeline_findings(technical: dict, beginner: dict) -> list[str]`, both calling `BREACH_HUB` with `lead={slug: id for well-formed ids in beginner}`. `BREACH.extra_plan` is `lambda m: timeline_plan(m, beginner_mapping()[0])` and reports the problem string when there is one; likewise `extra_findings`.
- Produces, in `build_beginner_decks.py`: `insert_deck_line(html: str, pres_id: str) -> str` puts `bbd.deck_line_html(pres_id, indent, BEGINNER)` on its own line immediately before the line that closes `inc-header`, at the indentation of the `inc-stats` line; raises `ValueError` when the page has no `inc-header` opening on its own line or no `inc-stats` inside it. `BEGINNER.extra_plan` is `lambda m: bbd.timeline_plan(bbd.read_mapping(bbd.BREACH)[0], m)`; `extra_findings` likewise.

- [ ] **Step 1: Write the failing cases.**
  - In `build_breach_decks.py`: `hub_strip_lead_and_own` (card for slug `a` with T and L gets exactly the first table row's two lines), `hub_strip_lead_only`, `hub_strip_own_only_unchanged` (no `lead`: the output equals today's for the same mapping), `hub_stamp_idempotent_with_lead` (stamping twice changes nothing; removing L from `lead` restores today's strip), `hub_findings_lead_mismatch` (a strip carrying a different L is reported), `timeline_stamp_from_either_tool` (in a scratch root with both mappings: `stamp_all(BREACH)` then `stamp_all(BEGINNER)` leaves the timeline identical, and a new technical id recorded with `record(..., kind=BREACH)` keeps L leading).
  - In `build_beginner_decks.py`: `stamp_after_stats` (the line lands after `inc-stats`, before `inc-header`'s `</div>`), `stamp_idempotent`, `stamp_remove` (`bbd.stamp_page(html, None, BEGINNER)` removes it), `stamp_refuses_no_header`, `link_findings_missing_line`, `check_page_untouched_marker` (the stamped page contains no `data-breach-deck` and no `pm-link`, which `check_page.py` forbids on beginner pages).
  - Existing `build_howto_decks.py --self-test` cases stay green: the how-to hub never passes `lead`.
- [ ] **Step 2: Run and see the new cases fail.**
- [ ] **Step 3: Implement** the `CardHub` lead, the timeline functions and the beginner deck line.
- [ ] **Step 4: Run all four tools' `--self-test` and `--check`** (`build_howto_decks.py`, `build_breach_decks.py`, `build_topic_decks.py`, `build_beginner_decks.py`): all pass. `git diff --stat breach-timeline.html` is empty after `python3 tools/build_breach_decks.py --stamp` run twice (no beginner deck is published yet, so nothing may change).
- [ ] **Step 5: Commit** the three tools with "Beginner decks: deck line, and the timeline strip leads with the beginner deck".

---

### Task 4: The beginner renderer

**Files:**
- Create: `tools/beginner_deck_render.py`

**Interfaces:**
- Consumes: `breach_deck_render as r` (`_Page`, `RENDERERS`, `render_deck(deck, out, *, page_cls, renderers, cover)`, `cover_text`, `_heading`, `_body`, `_block_h`, `_p`, `_line_h`, `STYLE`, `LOOK`, `contrast`, `_darken_for_white`, `verify_pptx(path, deck, pictures)`), `topic_deck_render as tdr` (`_TopicPage`, `_Context`, `_render_figure`, `render_figure_pngs(page, targets, out)`, `figure_cache()`, `_picture_problems`, `FigureError`), `build_topic_decks.parse_topic_page`, `build_beginner_decks` (`MAP_FIGURE`).
- Produces: `LayoutError = r.LayoutError`; `render_deck(deck, out: Path, page_html: str | None = None, art: dict[str, Path] | None = None) -> Path`; `verify_pptx(path: Path, deck, pictures: bool = True, page_html: str | None = None) -> list[str]`; `RENDER_CASES: list`.
- The page class `_BeginnerPage(tdr._TopicPage)` sets the generated slides' words:
  - `NOTES_LINK = "Beginner kill chain"`, `PAGE_NOUN = "beginner kill chain"`
  - `HOW_TO_INTRO = ("Read it on your own or present it. Every fact about the incident comes from the csoh.org beginner kill chain.", "Each new word is explained before a slide relies on it. The speaker notes are a presenter's script, and the technical version has more detail.")`
  - `CLOSING_HEADING = "Read the beginner kill chain"`, `CLOSING_LEAD = "Every step, comparison and defense in plain words: "`
  - `footer`: the left footer reads `csoh.org/{deck.page} · Beginner`.
- The cover is `r.cover_text` on the dark cover plus a `beginner-label` box above the title reading `BEGINNER`, on the accent fill, text at least 4.5:1 against it.
- Layout renderers (shape names are what the verify and render cases look for):
  - `step`: a full-width band `step-band` reading `STEP {int(stage)} · {PHASE}` in the step's colour; a `step-number` tile; the heading; the prose (`step-text`); a `picture-box` panel with a small `picture-label` "PICTURE IT LIKE THIS" and the analogy; a `why` line with label "WHY IT WORKED" pinned to the bottom as `r._why` pins its box; `word` rows (`word-term` bold, `word-meaning`) between the picture box and the why line. The band colour is one beginner accent per deck position, chosen so white text clears 4.5:1 (*builder's call* which hues, from the site's step colours run through `r._darken_for_white`).
  - `ideas`: one row per idea, name bold over its line, two columns when there are more than three.
  - `route`: a numbered list, the numbers in filled circles like the map's.
  - `words`: rows of term and meaning, two columns when there are more than four.
  - `defenses`: one card per row: the step label as a chip, the "what" in bold, the "how" under it.
  - `figure`: `tdr._render_figure` with a `_Context` built from `parse_topic_page(page_html)` and the map PNG from `render_figure_pngs(ROOT / deck.page, [MAP_FIGURE], figure_cache())`.
  - Every other layout: `r.RENDERERS`.

- [ ] **Step 1: Write the failing render cases** in `RENDER_CASES` (run by `python3 tools/build_beginner_decks.py --self-test-render`):
  - `step_slide_shapes`: rendering the `BOUTLINE` step slide yields shapes named `step-band`, `step-number`, `step-text`, `picture-box`, `picture-label`, `why`, `word-term`; the band text is `STEP 1 · GETTING A PASSWORD`.
  - `step_overflow_reported`: a step slide with every field at its word limit and a two-line heading raises `LayoutError` whose message contains "content would end at" or "in of height left".
  - `footer_says_beginner`: every slide's `footer-left` text ends with "· Beginner".
  - `cover_label_contrast`: the cover has a `beginner-label` shape reading "BEGINNER" whose text contrast against its fill is at least 4.5.
  - `map_picture_alt`: with `art={MAP_FIGURE: <planted 1280x900 PNG>}`, the figure slide holds one picture whose alt text is the page's map SVG title.
  - `generated_words`: the how-to slide's text contains "beginner kill chain"; the closing slide's link target is `https://csoh.org/breaches/beginner/<slug>.html`.
  - `verify_clean_and_planted`: `verify_pptx` on the built sample returns `[]`; after planting a 12 pt run in a body box (reopen, edit, save), it reports the size.
- [ ] **Step 2: Run and see them fail.**
- [ ] **Step 3: Implement** the renderer.
- [ ] **Step 4: Run** `python3 tools/build_beginner_decks.py --self-test-render` (all pass) and `python3 tools/build_topic_decks.py --self-test-render` and `python3 tools/build_breach_decks.py --self-test-render` (still pass).
- [ ] **Step 5: Commit** `tools/beginner_deck_render.py` with "Beginner decks: renderer".

---

### Task 5: The deck list page leads with the beginner deck

**Files:**
- Modify: `tools/sync_breach_deck_index.py`

**Interfaces:**
- Consumes: `build_beginner_decks.BEGINNER`, `bbd.parse_outline_text(text, name, kind)`, `bbd.GENERATED_SLIDES`.
- Produces: `Deck` gains `beginner_id: str | None = None`, `beginner_promise: str = ""`, `beginner_as_of: str = ""`, `beginner_slides: int = 0`. `collect(root)` reads `tools/decks/beginner/published.json` and each listed outline (`tools/decks/beginner/<slug>.deck`); a beginner entry whose slug has no listed technical deck is a finding.
- A card with `beginner_id`: promise from the beginner outline; tags year, platform, `{beginner_slides} slides`, `As of {beginner_as_of}`; actions in this order: "Download the PDF" (beginner), "Make your own copy" (beginner), "Technical slides (PDF)" (technical `export/pdf`), "Read the kill chain" (beginner page), "Technical version" (technical page, `data-technical`); the iframe shows the beginner deck, titled `{title} beginner slide deck`. A card without one is unchanged.
- The count line, by state (`n` listed chains, `b` of them with a beginner deck, `missing` chains with no technical deck):
  - `missing > 0`: today's line.
  - `b == 0`: today's line.
  - `0 < b < n`: `{n} decks, one for every kill chain, newest incident first. {b} of them also have a beginner deck so far.` (with "1 of them also has" for `b == 1`)
  - `b == n`: `{n} kill chains, each with a beginner deck and a technical deck, newest incident first.`

- [ ] **Step 1: Write the failing cases** in the tool's self-test: `card_leads_with_beginner_deck` (the action order and the iframe id above), `card_without_beginner_unchanged` (byte-equal to today's card), `count_line_states` (the four states, exact strings), `beginner_without_technical_reported`, `idempotent_with_beginner` (two syncs, second changes nothing).
- [ ] **Step 2: Run** `python3 tools/sync_breach_deck_index.py --self-test`: the new cases fail.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `--self-test` (all pass) and `python3 tools/sync_breach_deck_index.py --check` (exit 0; nothing published yet, so the page is unchanged).
- [ ] **Step 5: Commit** with "Deck list: cards lead with the beginner deck".

---

### Task 6: Registration and documentation

**Files:**
- Modify: `.github/workflows/validate-html.yml`, `.gitignore`, `LICENSE`, `CLAUDE.md`, `tools/README.md`, `README.md`, `tools/DECKS_README.md`

- [ ] **Step 1: CI.** In `validate-html.yml`, add `tools/build_beginner_decks.py` and `tools/beginner_deck_render.py` to the `paths:` filter beside the other deck tools, and a "Beginner decks" step modelled on the topic deck step (id `beginner-decks`): `--self-test` and `--check` failing the job, and `--stale --published-only` as a warning with the same log handling, files named `check-beginner-decks.log` and `stale-beginner-decks*.log`.
- [ ] **Step 2: `.gitignore`.** Add `/tools/decks/beginner/build/` under a comment naming `build_beginner_decks.py --build`.
- [ ] **Step 3: `LICENSE` clause 3.** Name the beginner decks: "Slide decks made from the how-to guides, the topic pages and the breach kill chains (technical and beginner versions), and the outlines in tools/decks/ they are built from, ...".
- [ ] **Step 4: `CLAUDE.md`.** In "Generated content", a row: "Beginner deck links (`data-beginner-deck`) on breaches/beginner/ pages; a published beginner deck leads its chain's breach-timeline.html strip (`data-breach-hub-deck`), which both deck tools write through `timeline_plan`" | `tools/build_beginner_decks.py --stamp` | "`--check` in `validate-html.yml`; `--stale --published-only` there warns". Extend the `sync_breach_deck_index.py` row: "and every `build_beginner_decks.py --record`".
- [ ] **Step 5: Tool tables.** A row for `build_beginner_decks.py` in `tools/README.md` and in `README.md`'s tools table, pointing at a new `tools/DECKS_README.md` section "Beginner kill chain decks" that documents the outline format (the five layouts with one example each), the gate's rules, `--extract`, the deck line and the timeline strip.
- [ ] **Step 6: Run** `python3 tools/check_readme_coverage.py --check` (exit 0). Control: remove the `tools/README.md` row, see it fail, restore.
- [ ] **Step 7: Commit** the seven files with "Beginner decks: register the gate and document the format".

---

### Task 7: The reworded "Ready for the technical version?" sentence, and the skill

**Files:**
- Modify: `breaches/beginner/*.html` (77)
- Modify (outside the repo): `~/.claude/skills/add-beginner-kill-chain/scripts/scaffold.py`, `~/.claude/skills/add-beginner-kill-chain/scripts/gates.py`

- [ ] **Step 1: Pages.** In the 76 pages carrying it, replace `, and a slide deck you can download.</p>` with `, and its own technical slide deck.</p>`; in `anthropic-gtg-1002.html`, replace `and has a slide deck you can download.` with `and has its own technical slide deck.`. Verify: `git grep -c "slide deck you can download" -- 'breaches/beginner/*.html'` prints nothing, and `git grep -c "its own technical slide deck" -- 'breaches/beginner/*.html' | wc -l` prints 77. The wording goes to Shawn at Stop B (Task 10).
- [ ] **Step 2: Skill.** In `scaffold.py`, the fixed ending becomes `, and its own technical slide deck.`. In `gates.py`, after the breach deck stale check, run `python3 tools/build_beginner_decks.py --check` (a failure fails the gate) and `--stale --published-only` (compared with `--stale-before` the way the breach one is).
- [ ] **Step 3: Run the skill's self-tests** (`python3 check_page.py --self-test`, `python3 render_check.py --self-test` from its `scripts/` folder, with `--repo` pointing at this worktree where they take it) and `ruff check` on `scripts/`. All pass.
- [ ] **Step 4: Run `check_page.py` on all 77 pages** from the worktree (`for s in $(ls breaches/beginner | sed 's/\.html$//'); do python3 ~/.claude/skills/add-beginner-kill-chain/scripts/check_page.py "$s" --repo . --base origin/main >/dev/null || echo "$s"; done`). Compare the failing list with the same loop on a detached worktree of `origin/main`: the two lists must be identical (some pages keep known findings, e.g. mitnick-novell's seven).
- [ ] **Step 5: Run** `python3 tools/build_breach_decks.py --stale --published-only` here and on that `origin/main` worktree: identical output (beginner page edits stale no technical deck).
- [ ] **Step 6: Commit** the 77 pages with "Beginner pages: name the technical slide deck in the hand-off box". The skill folder is in no repository; note its change in the pilot notes.

---

### Task 8: The prose on the deck list page and the timeline

**Files:**
- Modify: `breach-kill-chain-decks.html` (outside the `breach-decks` markers only), `breach-timeline.html` (the "Slides for every kill chain" paragraph only)

What changes (spec, Links, "The prose around the cards"):
- Title, meta description, `og:`/`twitter:` text and `<h1>`: name both families ("beginner and technical slide decks").
- Intro paragraphs: one sentence on the two decks per chain and who each is for; keep Shawn's "Why study breach kill chains" paragraphs, changing only sentences that are no longer true.
- "What every deck contains": split into "A beginner deck" (the shape from the spec's Deck shape table, in plain words) and "A technical deck" (today's list, kept).
- "Presenting a deck": add the beginner deck's points (read the "Picture it like this" box aloud; the questions have answer slides); keep the technical points.
- "How the decks are made": both outline folders on GitHub (`tools/decks/breaches`, `tools/decks/beginner`), both gates, both reviews.
- FAQ: questions that name decks cover both; then `python3 tools/check_faq_jsonld_parity.py --fix` and `--check`.
- The folder buttons stay as they are here; Task 10 adds the beginner folder's button once Shawn has created it.

- [ ] **Step 1: Draft** the changed passages in the site's voice (no em or en dashes, none of the `docs/agent-lessons.md` section 2 tells), keeping every sentence of Shawn's that stays true word for word.
- [ ] **Step 2: Gates.** Run, and pass: `python3 tools/check_faq_jsonld_parity.py --check`, `python3 tools/check_csp.py`, `python3 tools/sync_counts.py --check`, `python3 tools/sync_breach_deck_index.py --check`, `python3 tools/build_breach_decks.py --check`, `python3 tools/sync_beginner_links.py --check`, `python3 tools/sync_chrome.py --check`. Then `python3 tools/crosslink_pages.py` on the two pages only and revert any other page it touched (memory: crosslink site-wide churn).
- [ ] **Step 3: Review.** A fresh agent that did not draft it reads the diff of both pages for accuracy against the spec and the tools, the dash and AI-tell rules, and any lost sentence of Shawn's. Fix what it finds.
- [ ] **Step 4: Commit** the two pages (and the FAQ fix) with "Deck list and timeline: describe the beginner decks".

---

### Task 9: The Uber outline

**Files:**
- Create: `tools/decks/beginner/uber.deck`

The outline follows the spec's Deck shape for Uber's six steps: At a glance (`stats`, the page's three stats); What happened (`text`); Ideas to know first (`ideas`, the page's five, over two slides if needed); the map (`figure`, `figure: pl-map-title`, `caption: none`); the route (`route`, seven points); six `step` slides, plus a `compare` slide after step 02 ("The same login check, two ways") and after step 03 if it fits the length; Words to know (`words`); How it could have been stopped (`defenses`, the page's five over two slides); Talk it over (`question`, `answer`, twice); Want the detail? (`links`, the technical page); Sources (`links`, the page's five Primary Sources). Total within 16 to 28 slides.

- [ ] **Step 1: Write** the outline with a writer agent (Opus) briefed with: the spec; `python3 tools/build_beginner_decks.py --extract uber`; the technical deck `tools/decks/breaches/uber.deck` as a format example only (never as a source); the rules on hedges (keep "likely", "reportedly", "allegedly", "as two security firms reported"), on words (explained no later than first use, page first, glossary second and named in the notes), on reading level, and on ATT&CK codes (notes only, each step's own). Record the agent's token use for the pilot notes.
- [ ] **Step 2: Gate.** `python3 tools/build_beginner_decks.py --check` exits 0, and `python3 tools/build_beginner_decks.py --build uber` prints `built tools/decks/beginner/build/uber.pptx`. Fix and repeat until both pass.
- [ ] **Step 3: Fact review.** A fresh agent (Opus) that did not write the deck compares every slide and every note with the beginner page, and every definition with the page or its named glossary entry. It reports: anything the page does not say; a dropped or weakened hedge or attribution; a word used before it is explained; a definition that does not match its source; a name the page keeps anonymous; reading level, dashes, AI tells. Record its token use.
- [ ] **Step 4: Fix** each confirmed finding in the outline; log any finding about the page itself under "Page findings" in the pilot notes (spec, "When the beginner page is wrong"). Re-run Step 2.
- [ ] **Step 5: Look at the local build.** Convert `build/uber.pptx` slide images (python-pptx render is not visual; use the PDF from LibreOffice if `soffice` exists, else skip to the Google render in Task 10) and check fit and contrast by eye.
- [ ] **Step 6: Commit** `tools/decks/beginner/uber.deck` with "Beginner decks: the Uber pilot outline".

---

### Task 10: Publish the Uber pilot

**Files:**
- Modify: `tools/decks/beginner/published.json`, `breaches/beginner/uber.html`, `breach-timeline.html`, `breach-kill-chain-decks.html`
- Create: `docs/superpowers/plans/2026-12-19-beginner-kill-chain-decks-pilot-notes.md`

- [ ] **Step 0: Upload** `tools/decks/beginner/build/uber.pptx` to the private staging folder "CSOH deck staging (private)" (`1cLxplXUFPiJSZNvbu8l8nGYzz55yghA_`) as a Google Slides file titled "Uber 2022: beginner kill chain".
- [ ] **Step 1: Upload** with the Drive connector's `create_file` (`base64Content: sha256:<hash>:<abs path>`, pptx MIME type, `parentId` the staging folder); confirm with `get_file_metadata` that the file is in staging and owner-only. If the connector refuses the file reference, use the Chrome picker route in memory `breach-deck-workflow`.
- [ ] **Step 2: Render check** in Google's own render: `read_slide_page_thumbnail` LARGE for every slide (at most two checks at once), download, contact-sheet, and check fonts, overflow, the map picture, the step bands and the contrast of every label. Fix in the outline, rebuild and upload again; leave the superseded file in staging and list it in the pilot notes.
- [ ] **Step 3: Publish.** Create the public folder "CSOH beginner breach decks" (once), `share_file` both (`anyoneWithLink`, reader), move the deck (`update_file` `parentId`, or the Slides editor's Move button), and confirm with `get_file_metadata`.
- [ ] **Step 4: Record and stamp.** `python3 tools/build_beginner_decks.py --record uber <PRES_ID>`; run it a second time and see no change. `python3 tools/sync_breach_deck_index.py` twice (the second reports up to date). Check: the Uber card on breach-timeline.html leads with the beginner deck and links the technical PDF; the deck list's Uber card leads with it; `breaches/beginner/uber.html` carries one `data-beginner-deck` line after its stats.
- [ ] **Step 5: Folder buttons.** On breach-kill-chain-decks.html and the timeline's "Slides for every kill chain" paragraph, add a button for the beginner folder beside the existing one, worded "Open the beginner decks folder", and rename the existing one "Open the technical decks folder".
- [ ] **Step 6: Gates.** All pass: every deck tool's `--self-test` and `--check`, `sync_breach_deck_index.py --check`, `check_faq_jsonld_parity.py --check`, `check_csp.py`, `sync_beginner_links.py --check`, `register_kill_chain.py --check`, `check_readme_coverage.py --check`, `sync_chrome.py --check`, and `check_page.py uber`. Then lychee on the beginner page's two deck links (`lychee --config .lychee.toml breaches/beginner/uber.html`): both OK.
- [ ] **Step 7: Verify the pages** on localhost under production's CSP (Playwright `route.fulfill` adding the `content-security-policy` header), with scripts on and off, in light and dark: the beginner page's deck line, the timeline card's strip and preview, and the deck list card all render and their links resolve.
- [ ] **Step 8: Pilot notes.** Write the notes: measured tokens for writing, fact review and render check against the 40M-token estimate scaled to 77; time per stage; page findings; the skill change; what to change in the tooling, the writer brief or the review checklist before the batches.
- [ ] **Step 9: Commit** the mapping, the stamped pages, the deck list, the folder buttons and the pilot notes with "Beginner decks: publish the Uber pilot".
- [ ] **Step 10: Checkpoint.** Apply what the pilot notes say to change (tooling, writer brief, review checklist), then write the rollout plan for the other 76 decks and execute it without stopping. Open the pull request when the rollout is done; never merge it.
