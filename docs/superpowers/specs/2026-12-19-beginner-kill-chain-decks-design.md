# Beginner kill chain slide decks: design

## Intent

Every beginner kill chain page (`breaches/beginner/<slug>.html`, 77 today)
gets its own slide deck, written at that page's reading level and built
from that page. These are a second set of decks. They are not the 77
technical decks (`tools/decks/breaches/`) in simpler words, and they do not
replace them.

Why (the designer's reading, which Shawn did not correct): since
2026-12-19 the beginner page is the default way into every kill chain from
the breach hub pages (`tools/sync_beginner_links.py`). But the only deck a
beginner reader is offered is the technical one, which is written for
practitioners: ATT&CK technique chips, background explainer slides, and
facts the beginner page leaves out on purpose. A newcomer, or someone
teaching newcomers, should get slides at the same level as the page they
came from.

A beginner deck has to work in the same two ways a technical deck does:

- **As a teaching artifact.** Someone reads the PDF alone. A Google Slides
  PDF export has no speaker notes, so anything the reader must know is on a
  slide.
- **As a presentation.** Someone presents it, to a class, a meetup or a
  team new to security, with the notes as their script.

## Decisions Shawn made (2026-12-19)

- **One deck per beginner page, built from that page**, separate from the
  technical decks.
- **Hand-written outlines, one per deck** (approach A below), each with its
  own fact review. Shawn chose this over generating a draft from the page
  and editing it, and over generating the deck with no writer, knowing the
  hand-written route costs most (estimated at roughly 40M tokens for 77
  decks, from the topic decks' measured cost).
- **The hubs lead with the beginner deck**, with the technical deck linked
  beside it (option (a) of three: the others were both decks side by side,
  or the hubs left on the technical decks).
- **The deck shape** sketched to him (below): cover, how to use this deck,
  at a glance, what happened, ideas to know first, the map, the steps (what
  happened, "Picture it like this", why it worked), words to know, how it
  could have been stopped, talk it over, want the detail, sources, closing.
- **No ATT&CK codes on slides.** A step's technical name and code appear in
  its speaker notes only, the way the page puts them in a closing line.
- **The same kind of gate as the technical decks**: every number, quote and
  step must be on the beginner page; the site's writing rules apply.
- **Licence CC BY-NC 4.0**, as for every other deck.
- **On the beginner page**: a "Slides:" line in the header, as the
  technical pages have. The "Ready for the technical version?" box, which
  today ends "and a slide deck you can download" (meaning the technical
  deck), is reworded to name the technical deck.
- **Publishing**: a new Drive folder for these decks; every upload goes to
  the private staging folder first; uploading, sharing publicly and
  trashing each wait for Shawn's go.
- **Rollout**: Uber (`breaches/beginner/uber.html`) is the pilot, then the
  rest in batches of 9, one branch and one pull request per batch.

Everything below that is not in this list is the designer's proposal.
Items marked *builder's call* are left to the builder.

## Goals

- One deck per beginner page, from a hand-written outline in the repo.
- Slides a newcomer can read alone: plain words, each new word explained
  no later than the slide that first uses it, the page's own analogies.
- A presenter's script in the notes of every slide.
- Published as Google Slides, view-only to anyone with the link, with a
  PDF link and a "make your own copy" link on the beginner page.
- A CI gate that ties each outline to its beginner page.
- A report of which published decks need review because their page
  changed.
- The hub pages offer the beginner deck first wherever one is published.

## Non-goals

- **No background explainer slides.** The technical decks carry them for
  concepts the technical page names but does not explain. A beginner page
  already explains every term it uses ("ideas to know first" and each
  step's "New words"), so a beginner deck explains only what its page
  explains, in the page's words. A concept the page does not explain stays
  out of the deck. *Designer's call.*
- **No facts from the technical page, its deck, or the sources.** The
  beginner page is the only source of facts about the incident. Where a
  reader wants more, the "Want the detail?" slide sends them to the
  technical page. The one second source is for what words mean, not what
  happened (see Words the page does not explain).
- **No change to the technical decks**, their outlines or their mapping.
- **No new viewer on beginner pages.** The beginner page gets a link line,
  as the technical pages have; the slide preview stays on the hubs.
- **No URL changes**, and no structured data for decks.
- **No deck step in the add-beginner-kill-chain skill yet.** New beginner
  pages made after the rollout will lack a deck until that is added; adding
  it is a follow-up for Shawn to decide once the pilot shows the cost.

## Anti-goals (failure even if everything else works)

- **A slide that says more than the beginner page**, or less carefully.
  Beginner pages keep their hedges in plain words: "likely bought",
  "reportedly took admin control", "allegedly linked to the LAPSUS$ group",
  "as two security firms reported". Shortening a sentence for a slide is
  exactly where those words fall out; the technical pilot dropped hedges
  and attributions this way and still passed every gate.
- **A technical deck in a friendlier font.** ATT&CK codes on slides,
  jargon the page does not define, or technical detail the beginner page
  deliberately leaves out (exact command lines, malware family names the
  page does not use, the full list of systems the technical page gives).
- **A word a newcomer meets before it is explained.** The PDF reader has
  no notes and no glossary link to click.
- **Slides harder to read than the page.** Beginner pages are held to a
  Flesch-Kincaid grade of 9.5 or lower and no sentence over 38 words
  (`check_page.py` in the add-beginner-kill-chain skill).
- **Naming anyone the page keeps anonymous.**
- **Breaking the site's writing rules** (`docs/agent-lessons.md` section
  2): no em or en dashes, no spaced hyphen used as a dash, none of the
  listed AI tells, no ranking of third parties, and the Wiz disclosure
  where the page carries it.
- **Slides that do not read on a phone.**
- **A deck link that points at the wrong deck**: a beginner page linking
  the technical deck as its own, a hub card whose beginner deck belongs to
  another chain, or a "Want the detail?" link that breaks when the
  technical deck is re-published.

## Approaches considered

All three were put to Shawn with the measurements behind them: across the
77 pages a step's "what happened" text runs about 120 words (median),
"Picture it like this" about 47, "Why it worked" about 31, and step titles
about 15. That is well over the decks' 40-words-of-prose-per-slide rule,
so word-for-word copying does not fit a slide.

- **A. Hand-write every deck (chosen).** A writer picks what goes on each
  slide, shortens it, and writes the notes and the questions; each deck
  gets its own fact review against the page. Most teaching control, and
  the most cost: about what the topic decks took (roughly 415k tokens a
  deck to draft and review, plus about 150k for a render check), so
  roughly 40M tokens for 77. Shortening is where hedges are lost, which
  the gate and the fact review have to catch.
- **B. Generate each deck from the page, no writer.** Near-zero writing
  cost and no drift, but wordy slides that read like the page chopped up,
  no presenter script, no questions. Shawn turned this down for the
  technical decks.
- **C. Generate a first draft from the page, then a writer edits it.** The
  designer's recommendation (cheaper review, every fact starting in the
  page's own words), estimated at about half of A. Not chosen.

## Constraints

- **Reuse the deck pipeline.** `tools/build_breach_decks.py` exposes a
  `DeckKind` seam: what differs between deck families (outline folder,
  mapping file, deck-line attribute, layouts, page parser, page gate,
  stamping, slide limits). `tools/build_topic_decks.py` adds the topic
  family on it. The beginner family is a third `DeckKind`.
  `tools/breach_deck_render.py` is the renderer; the topic renderer
  (`tools/topic_deck_render.py`) already places a page's SVG figure as a
  picture (`layout: figure`, keyed by the figure's id or SVG title), which
  the map slide needs.
- **Keep every existing gate green.** `build_breach_decks.py` reads
  `tools/decks/breaches/*.deck` and validates every key in that folder's
  `published.json` against a technical page, so beginner outlines and
  their mapping must live in a folder of their own.
- **The gate runs without python-pptx**, in `validate-html.yml`, like the
  other deck gates.
- **The beginner pages are judged by the add-beginner-kill-chain skill's
  scripts** (`~/.claude/skills/add-beginner-kill-chain/scripts/`, which is
  in no repository and is edited in place). `check_page.py` fixes the
  order of the page's sections, compares the header with the technical
  page, and requires the "Ready for the technical version?" box
  (`plain-next`) to link the technical page. `scaffold.py` writes the
  sentence "and a slide deck you can download". The deck line and the
  reworded sentence must pass `check_page.py` on all 77 pages, `scaffold.py`
  must write the new sentence, and the skill's self-tests must pass after
  the edit. 76 pages carry the sentence word for word; anthropic-gtg-1002
  words it differently ("and has a slide deck you can download") and needs
  a hand edit.
- **One writer per hub strip.** Today `BREACH_HUB` in
  `build_breach_decks.py` writes each breach-timeline.html card's deck
  strip (`data-breach-hub-deck`) from the technical mapping, and
  `tools/sync_breach_deck_index.py` writes breach-kill-chain-decks.html
  from it. Under option (a) each strip depends on both mappings. Each must
  still have exactly one tool writing it, or two `--stamp` runs undo each
  other.
- **Every timeline card keeps exactly one technical href** (on its
  "Technical version" line). `register_kill_chain.py`,
  `build_breach_decks.py` and `sync_breach_deck_index.py` find cards by
  it.
- **Tools rewrite beginner pages without changing their content**:
  `crosslink_pages.py` and `sync_glossary_usage.py` (glossary links),
  `sync_page_finder.py` (the "Find on this page" field), the pager. The
  page hash a deck records must leave those out, as the technical
  `page_sha256` leaves out the pager and the reading-level switch, or every
  cross-linking run marks decks stale.
- **CSP**: no inline styles or scripts; any new class goes in `style.css`
  with its dark-mode rule in the `[data-theme="dark"]` branch, then
  `sync_dark_branch.py` and `update_sri.py`.
- **Readability floor**, as for the breach decks: body text at least
  18 pt, small labels at least 14 pt, about 40 words of prose per slide,
  4.5:1 contrast for all text against its own fill.
- **Approvals**: uploading, sharing publicly and trashing Drive files each
  need Shawn's explicit go; commit locally; push only when he says so; a
  batch is one branch and one pull request, which Claude opens and never
  merges.
- **Drive**: each public deck folder holds exactly the decks its
  `published.json` lists. Upload routes and Google Slides quirks are in
  memory (`breach-deck-workflow`, `topic-decks-rollout`): Slides ignores
  no-wrap and recolours hyperlinked runs, so check Google's own render.

## Design

### Files (names are the builder's call; the separation is not)

- `tools/decks/beginner/<slug>.deck`: one outline per beginner page, named
  by the page's slug.
- `tools/decks/beginner/published.json`: slug to `{id, published,
  outline_sha256, page_sha256}`.
- `tools/build_beginner_decks.py`: the beginner `DeckKind` (parser,
  beginner page model, page gate, stamping, mapping, CLI and self-test),
  importing the shared machinery from `build_breach_decks.py` as
  `build_topic_decks.py` does. Standard library only.
- Rendering: new layouts go in the renderer the builder judges cleanest
  (extend `breach_deck_render.py`, or a `beginner_deck_render.py` beside
  it). *Builder's call.*
- Documentation: a README section beside the existing deck READMEs.
  *Builder's call where.*

### Deck shape

Every beginner deck follows this order, so a reader can move between
them. One slide per step makes the length depend on the step count (4 to
8 on today's pages): about 17 slides for a 4-step page, about 24 for an
8-step page. That is more than the "12 to 20" first sketched to Shawn,
because the sketch did not count the step slides; the builder sets the
exact limits from the pilot.

| # | Slide | What it carries |
|---|---|---|
| 1 | Cover (generated) | The incident's short name (as the timeline card's preview title uses it), a one-sentence promise in plain words, a visible "Beginner" label, "Reflects the csoh.org beginner kill chain as of <date>", attribution, licence |
| 2 | How to use this deck (generated) | Read alone or present it; every fact comes from the beginner page; the notes are a script; the technical version has more detail |
| 3 | At a glance | The page's 2 to 4 header stats as stat tiles, hedges kept |
| 4 | What happened | The page summary cut to about 40 words; the full summary in the notes |
| 5 | Ideas to know first | The page's 4 to 7 ideas, each its name and one plain line; two slides if they do not fit |
| 6 | The whole attack on one map | The page's map figure as a picture |
| 7 | The route, number by number | The map's numbered route, shortened, so a PDF reader can follow the numbers without notes (may share slide 6 if it fits) |
| 8 to N | One slide per step | Step number and a short headline; two or three short lines of what happened; the "Picture it like this" analogy in its own box; one "Why it worked" line; the step's new words explained on the slide if the slide uses them. A step whose page carries a comparison figure ("The same login check, two ways") may get a second slide redrawing it with native shapes |
| N+1 | Words to know | The page's new words and ideas, one short line each, in the order the deck meets them; at most two slides |
| N+2 | How it could have been stopped | Each of the page's defenses against the step(s) it names, as the page ties them; two slides if needed |
| N+3, N+4 | Talk it over | Two or three questions a newcomer can answer from the deck, then an answer slide (a PDF reader never sees the notes) |
| N+5 | Want the detail? | What the technical page adds (as the page's own "Ready for the technical version?" box lists it), the technical page's address, and that it has its own slide deck |
| N+6 | Sources | The page's Primary Sources |
| last | Closing (generated) | The beginner page's address, attribution, licence |

Rules for every slide:

- Every slide's footer shows the beginner page's csoh.org address, a
  "Beginner" marker and the slide number.
- **Speaker notes on every slide**, a script in the page's plain words,
  ending with the page address. A step slide's notes end with the page's
  own closing line for that step ("On the technical page this step is
  <phase>. <ID> <name>"); that is the only place an ATT&CK code appears.
- **The "Want the detail?" slide links the technical page, not the
  technical deck**, so re-publishing a technical deck (which gives it a new
  presentation ID) never breaks a beginner deck. The technical page
  carries its deck's link. *Designer's call.*
- Discussion answers say only what the page says.

### Words the page does not explain

*Designer's call, from the builder check.* Beginner pages use some words
before their "Ideas to know first" box, or never define them in words and
rely on a glossary link instead (on Uber: "admin" and "password vault" in
the summary, "passkeys" in a defense). A rough count found about 53 such
glossary-linked terms across 28 pages. A PDF reader cannot click a
glossary link, and Shawn's slide order puts "At a glance" and "What
happened" before "Ideas to know first". So:

- **Every term is explained no later than the slide that first uses it.**
  On a slide before "Ideas to know first", that is a few plain words
  inline ("the password vault, where the company kept its most powerful
  logins"). Later slides use the ideas and step words as the page
  defines them.
- **The page's own definition comes first** (its ideas and "New words").
  Where the page has none, the site's own glossary entry
  (`glossary.html`, the one the page links) is the second source, for the
  word's meaning only, never for anything about the incident. The notes
  name the glossary as the source of that definition.
- **Names stay names.** A product, company or group the page only names
  (Slack, SentinelOne, LAPSUS$) can be named without a definition; where
  the page or the glossary describes it ("Slack, Uber's work chat app"),
  the slide may use that description.
- **A word with neither a page nor a glossary definition is reworded** in
  the page's plain terms, or left in the notes, as long as no fact or
  hedge is lost. The fact review checks this.

The fact review checks every definition against the page or the named
glossary entry. The order of slides stays as Shawn chose it.

### When the beginner page is wrong

*Designer's call, from the builder check.* A deck can never say more
than its page, so it cannot correct it. When the writer or the fact
review finds a beginner page wrong, loosely hedged or unclear, the deck
stays faithful to the page as it stands, and the finding is logged for
Shawn: in the pilot notes, or in the batch pull request's description
under its own heading. A page changes only on Shawn's go, in its own
commit, re-running `check_page.py`, `sync_attack_maps.py` if the map
changed, and the deck gate. Deck batches never carry page edits of their
own, so no batch can stale or conflict with another's decks.

### Look

Same palette, fonts, slide size and readability floor as the breach
decks, so the families read as one set. A beginner deck must be told from
a technical one at a glance, in a thumbnail and in a PDF: the cover's
"Beginner" label and the footer marker do that. The analogy box echoes the
page's "Picture it like this" panel. Exact look: *builder's call*, within
the contrast floor.

### Outline format

The breach outline format (header `title:`, `page:`, `as-of:`,
`promise:`; `== heading` per slide; a `layout:` line; typed lines; a
`notes:` block), with `page:` naming `breaches/beginner/<slug>.html` and
new layouts where the beginner slides need them (for example a step
layout with `analogy:` and `why:` lines, an ideas layout, a words layout,
and the figure layout for the map). Exact syntax: *builder's call*, as
long as slide text and notes stay readable in a diff, because the fact
review reads outlines as well as renders.

### The gate (`--check`, in CI)

It fails on:

- a parse error, a style limit, the deck length range, or the notes word
  cap;
- a step slide naming a step the page does not have, or steps out of the
  page's order, or a page step with no slide;
- a number written in digits, on a slide or in the notes, that is not on
  the beginner page (the breach gate's number normalization);
- quoted words (straight or curly quotes) that are not on the page word
  for word;
- any ATT&CK technique ID on a slide; in the notes, any ID the page does
  not give for that step;
- a source URL that is not among the page's Primary Sources, or a link to
  a csoh.org page that does not exist;
- a figure that is not one of the page's figures, or a deck with no map
  slide;
- slide text above grade 9.5 Flesch-Kincaid, or a sentence over 38 words,
  measured the way `check_page.py` measures the page (copy the measure
  into the repo tool; the skill folder is not in the repository and CI
  cannot read it);
- the site's dash and spaced-hyphen rules, and the Wiz disclosure where
  the page carries one;
- a mapping, page-stamping or hub-strip mismatch, as for the other deck
  families.

Each detector gets a planted control in `--self-test` that must be
reported. Term order (a new word on a slide before the slide that explains
it) and dropped hedges are left to the fact review; a gate for term order
is welcome if the builder finds a reliable one.

### Keeping decks in step with pages

- **Outline drift fails CI.** A beginner page edit that removes a number,
  quote, step or source a deck uses turns `--check` red until the outline
  is fixed in the same change.
- **A page change since publish is reported, not failed.** `--stale`
  compares a hash of the page's visible main text, leaving out the deck
  line, the reading-level switch, the "Find on this page" field, the pager
  and glossary link markup (exact exclusions: *builder's call*, proven by
  a cross-linking run that leaves every hash unchanged). It never fails
  CI, because re-publishing needs Shawn's go. `validate-html.yml` runs it
  as a warning, as it does for the other families.

### Links

- **Beginner page.** One line written by `--stamp`, at the end of the
  page's `inc-header` after the stats (exact place: *builder's call*,
  within `check_page.py`'s section order): the PDF link, the copy link,
  "copying needs a Google account", and the CC BY-NC 4.0 licence, worded
  as the technical deck line is, with its own attribute (for example
  `data-beginner-deck`).
- **"Ready for the technical version?" box.** "and a slide deck you can
  download" becomes wording that names the technical deck, the same on
  every page (for example "and its own slide deck"). This can land on all
  77 pages in the pilot's pull request, because every technical deck is
  already published. Wording: *builder's call*, run past Shawn with the
  pilot.
- **breach-timeline.html cards (option a).** Where a chain's beginner deck
  is published, its card's strip shows the beginner deck: PDF, editable
  copy and the closed slide preview, plus a link to the technical deck's
  PDF. Where only the technical deck is published, the strip is as it is
  today. One tool writes the strip, reading both mappings; extending
  `BREACH_HUB` so it stays the only writer is the designer's
  recommendation. *Builder's call*, within "one writer".
- **breach-kill-chain-decks.html.** Each card leads with the beginner deck
  (its links, slide count and preview) and keeps the technical deck's
  links beside it. The line above the list says whether every chain has a
  beginner deck yet, the way it now says whether every chain has a deck.
  `sync_breach_deck_index.py` stays the only writer and reads both
  mappings. Card layout: *builder's call*.
- **The prose around the cards** (*designer's call, from the builder
  check*). Leading with the beginner deck makes the decks page's own text
  wrong, because it describes only the technical decks: the title, "What
  every deck contains" (ATT&CK on every stage, background slides, the
  defense matrix, hunting markers), "Presenting a deck", "How the decks
  are made" (which links `tools/decks/breaches` on GitHub), the FAQ and its
  JSON-LD, and the "Every deck, in one folder" button. The timeline's
  intro also says "Every deck is also in one Google Drive folder". The
  pilot's pull request rewrites that text to describe both families
  (what a beginner deck contains and how it differs, presenting either
  one, both outline folders, both Drive folders), keeping Shawn's wording
  wherever it stays true. The FAQ goes through
  `check_faq_jsonld_parity.py --fix`. This link is the reason the new
  beginner folder is shared publicly.
- **Technical pages**: unchanged. Their reading-level switch leads to the
  beginner page, which carries the beginner deck.

### Other registrations

- `LICENSE` clause 3: widen to the beginner decks and their outlines.
- `CLAUDE.md` "Generated content" table: a row for the beginner deck line
  and the hub strips.
- `tools/README.md` and the tool tables in `README.md` (gated by
  `check_readme_coverage.py`).
- `.gitignore`: the beginner build folder.
- `validate-html.yml`: `--check`, and a non-failing
  `--stale --published-only`.
- The add-beginner-kill-chain skill: `check_page.py` accepts the deck line
  and the reworded box; `scaffold.py` writes the new sentence; its
  self-tests pass.
- lychee reports both new deck links OK on the pilot page.

### Publishing

The breach deck steps, unchanged in substance:

1. Build locally (`--build`) and fix anything the build reports as
   overflowing.
2. Upload to the private staging folder, as a Google Slides file titled so
   it is told from the technical deck in Drive (for example
   "<Name>: beginner kill chain"; *builder's call*).
3. Render check in Google's own render (LARGE thumbnails, contact sheets):
   fonts, overflow, the map picture, contrast.
4. A fresh fact review, by an agent that did not write the deck, of every
   slide and every note against the beginner page: hedges, attributions,
   anonymity, term order, reading level, anything the page does not say.
5. Shawn reviews and approves (for the pilot; see Rollout for batches).
6. On his go: share with anyone who has the link, move into the beginner
   deck folder, `--record`, `--stamp`, `sync_breach_deck_index.py` twice,
   run the gates, commit.

The new public folder ("CSOH beginner breach decks") is created and shared
view-only with anyone who has the link on Shawn's go, before the pilot
deck moves into it.

### Rollout

1. **Pilot: Uber.** Tooling, the Uber deck, the hub changes, the prose
   around the hub cards and the reworded box on all 77 pages, through
   Shawn's approval and publication. A pilot-notes document records the
   measured cost of the deck (writing, review, render check) against the
   40M-token estimate, the page findings, and what to change before the
   batches.
2. **The pilot stops for Shawn** (*designer's call, from the builder
   check*). The work is committed locally on its branch. Shawn's go is
   asked for: uploading the deck to the private staging folder; after the
   render check and fact review, approving the deck itself; creating and
   publicly sharing the beginner folder and the deck; and pushing (to
   main or as a pull request, as he says). Batch 1 starts only after he
   has seen the pilot notes, cost included, and said go.
3. **A rollout plan**, written after the pilot, carrying what it learned.
4. **Batches of 9**, short chains first (4- and 5-step pages), each batch
   one branch and one pull request opened without asking and never merged
   by Claude. Each deck has its own writer, its own independent fact
   review and its own render check. A batch's uploads and public sharing
   wait for Shawn's go.

## Left to the builder

- File and tool names, within the separation above.
- The outline syntax for each new layout, and the renderer internals.
- The visual template, within the look, contrast and readability rules.
- The deck-line markup and its exact place in the header.
- Which tool writes each hub strip, within "one writer per strip".
- The page hash's exclusions, within "a cross-linking run changes no
  hash".
- The exact slide-count limits, from the pilot.
- The reworded "Ready for the technical version?" sentence, shown to
  Shawn with the pilot.
- Tests beyond one planted control per gate detector.
