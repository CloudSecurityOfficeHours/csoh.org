# Slide decks: start here

The site publishes slide decks made from its own pages. This document says
how to write, build, publish and update one. Each kind of page has its own
deck tool, and the tools work the same way, so read this section first and
then the section for the kind of deck in hand.

| Decks | Made from | Tool | Outlines and mapping |
|---|---|---|---|
| [How-to](#how-to-slide-decks) | a guide in `howto/` | `tools/build_howto_decks.py` | `tools/decks/` |
| [Breach kill chain](#breach-kill-chain-decks) | a kill chain page in `breaches/`: one breach told stage by stage | `tools/build_breach_decks.py` | `tools/decks/breaches/` |
| [Topic](#topic-decks) | a teaching page in the repository root | `tools/build_topic_decks.py` | `tools/decks/topics/` |
| [Beginner kill chain](#beginner-kill-chain-decks) | a page in `breaches/beginner/`: the same breach in plain language | `tools/build_beginner_decks.py` | `tools/decks/beginner/` |

The words this document uses:

- **Slug**: a page's file name without `.html`. It names the page's deck
  everywhere: the outline, the mapping entry and the built file.
- **Outline**: `<slug>.deck`, a plain-text file holding the deck's words. It
  is the source the slides are built from.
- **Mapping**: `published.json`, in the same directory as the outlines. It
  has one entry per published deck: the deck's Google Slides id, the date,
  and a hash of the outline and, outside the how-to decks, of the page it was
  checked against. `--record` writes it.
- **Deck line**: what `--stamp` writes on the deck's own page: a line of
  links to the published deck, with a closed slide preview under it on a
  how-to or topic page. It carries the family's attribute: `data-howto-deck`,
  `data-breach-deck`, `data-topic-deck` or `data-beginner-deck`.
- **Hub** and **strip**: a hub is a page that lists other pages as cards. The
  strip is the two lines `--stamp` writes at the end of a page's card there,
  the deck's links and a closed preview: `data-howto-hub-deck` on
  `cloud-security-how-to.html`, `data-breach-hub-deck` on
  `breach-timeline.html`, and `data-topic-hub-deck` on `topics.html` and
  `cloud-security-careers.html`.
- **Stale**: a published deck whose outline changed after `--record`, or,
  outside the how-to decks, whose page did. The public slides still show the
  old text.
- **CI**: the checks GitHub runs on every pull request. The deck checks are
  steps in `.github/workflows/validate-html.yml`: `--self-test` and `--check`
  of each deck tool, of `build_deck_notes.py` and of
  `sync_breach_deck_index.py`, where a finding fails the run, and each deck
  tool's `--stale --published-only`, which warns and never fails.

The work on one deck runs in this order. `SLUG` is the page's slug, and
`PRES_ID` is the id in the published deck's Google Slides address, the part
after `/presentation/d/`.

1. Write or edit the outline, and run the tool's `--check` until it reports
   no finding.
2. Run `--build SLUG`. It writes `<slug>.pptx` into the `build/` directory
   beside the outlines, which git ignores.
3. Upload, inspect, review and share the deck by hand.
   [Publishing a deck](#publishing-a-deck) gives the steps, and each family's
   section says what differs.
4. Run `--record SLUG PRES_ID`. It writes the mapping entry and stamps the
   pages.
5. For a breach, beginner or topic deck, run
   `python3 tools/build_deck_notes.py --build` and then the deck tool's
   `--stamp`, so the links offer the PDF with speaker notes (see
   [PDFs with speaker notes](#pdfs-with-speaker-notes)).
6. For a breach or beginner deck, run
   `python3 tools/sync_breach_deck_index.py` (see
   [The deck list page](#the-deck-list-page)).
7. Run `--check` again and commit every file these steps changed: the
   outline, the mapping, the pages and, when step 5 applied, the PDF and
   `tools/decks/notes.json`.

Nothing under `tools/` is published with the site. What a reader sees is the
deck line, the strip, the list on `breach-kill-chain-decks.html` and the PDFs
under `slides/`.

# How-to slide decks

Each guide in `howto/` can have a slide deck, written as a plain-text outline
in `tools/decks/`, built into a .pptx, published to Google Slides, and linked
from the top of the guide, under its "Last updated" line. Outlines, the
mapping file and build output live under `tools/`, which never ships. The
published changes are the slides line and closed slide preview on each guide
page and the deck strip on the guide's card on
`cloud-security-how-to.html` (see [The guides hub](#the-guides-hub)).

```bash
python3 tools/build_howto_decks.py --self-test    # run the built-in cases
python3 tools/build_howto_decks.py --check        # CI gate
python3 tools/build_howto_decks.py --build SLUG [SLUG ...]   # render outlines to tools/decks/build/
python3 tools/build_howto_decks.py --self-test-render        # run the renderer cases
python3 tools/build_howto_decks.py --stale [--published-only]  # decks changed since publish
python3 tools/build_howto_decks.py --status       # outline and publish state
python3 tools/build_howto_decks.py --stamp        # rewrite guide links from the mapping
python3 tools/build_howto_decks.py --record SLUG PRES_ID
```

`--build` and `--self-test-render` need python-pptx (`pip install
python-pptx`); every other mode uses the standard library only, so CI runs
`--self-test` and `--check` without it. Paths resolve from the repository
root, so the tool reads the same tree from any working directory. A mode that
finds no outlines or no guide pages exits 1 rather than report on nothing.

## Outline format

An outline is `tools/decks/<slug>.deck`, where `<slug>` is the guide's file
name without `.html`. Files starting with `_` are fragments, not decks.

```text
title: <deck title>
guide: howto/<slug>.html
promise: <one sentence>

== <slide heading>
section: <guide heading text>
Prose lines join into one paragraph; a blank line ends it.
- A bullet
```lang
code, kept verbatim
```
credit: <source and licence>

== include: _fragment.deck
```

- The header holds exactly `title`, `guide` and `promise`, each once.
- `== include:` splices a fragment's slides in place. It names the fragment
  by its bare file name (`_name.deck`, no directory part), so it can only
  read a file in `tools/decks/`. A fragment has no header and cannot include
  another.
- `section:` must match an h2 or h3 on the guide.
- A code excerpt must be a contiguous run of whole lines from one `<pre>`
  block on the guide.
- An empty code block, `section:`, `credit:` or bullet is a parse error.
- Write a slide's prose before its bullets. The renderer draws every
  paragraph above every bullet, so `--check` reports prose that follows a
  bullet rather than let it move on the slide.
- Limits: 12 to 22 slides counting the generated cover and closing slides, at
  most 40 words of prose and 12 code rows per slide, at most 12 words in a
  heading, no U+2013 or U+2014, and no spaced hyphen used as a dash.
- Code rows are visual rows: a line longer than 84 columns wraps at spaces
  inside the code box and counts as the rows it wraps to (a single word longer
  than 84 columns is split across rows). Copying a wrapped line from the slide
  gives the original line, because the wrap is display only.
- The renderer prints the guide's own language label (the code block's
  `data-lang`, uppercased as the site shows it) as a tab on each code box, so
  the how-to-follow slide's "paste BASH blocks" applies; a block the guide
  leaves unlabelled gets no tab. That includes `data-lang="text"` blocks,
  which the site also draws without a label. An excerpt from inside a heredoc
  shows the file it writes on its tab, as written, in place of the label.

The limits keep slides readable but do not guarantee that a slide fits.
`--build` is the layout check. It refuses an outline with any style or guide
finding. The renderer estimates every element's height and refuses a slide
whose content would end below the bottom limit. A heading or cover title
gets the lines Google Slides wraps it to, measured in Space Grotesk Bold with
its kerning (`heading_rows` in `tools/breach_deck_render.py`), when that is
more than the character count gives, so a heading within 46 characters that
Slides still wraps pushes the slide down a line rather than printing its
second line over the text below. The renderer then reopens the saved file
and verifies the slide count and size, font sizes, footers and speaker notes,
that no shape ends below the limit, and that no slide holds an en or em dash.
A deck that fails either step has no .pptx left in `tools/decks/build/`.

## What the flags do

- `--check` parses every outline, applies the style limits, and compares each
  slide's code and section with its guide. It validates
  `tools/decks/published.json`: every key names an outline and a guide page,
  and every entry has exactly `id` (a Google Drive file id), `published` (a
  `YYYY-MM-DD` date) and `outline_sha256`. It compares every `howto/*.html`
  page with the mapping: a mapped page must hold exactly the two deck lines
  `--stamp` writes (the slides line, then its closed preview panel), right
  after the page-meta line at the top of `<main>`; an unmapped page must hold
  no deck markup; and no page may link a Google Slides deck anywhere else. It
  compares the guides hub with the mapping the same way. It exits 1 on any
  finding. CI runs it after `--self-test`.
- `--stale` lists each published deck whose outline, with includes spliced
  in, no longer matches the hash recorded at publish (or is missing, or no
  longer parses), and each outline never published. `--published-only` leaves out the never-published ones. The last
  line is a `stale check:` summary. It exits 0 whether or not decks are
  stale, because re-publishing needs the owner's go and a failure would block
  work nobody else can unblock; it exits 1 only when it cannot read the
  outlines, the guide pages or the mapping. CI runs it with
  `--published-only` as a step that never fails and reports each stale deck
  as a warning and in the job summary.
- `--status` lists each guide with whether it has an outline and a published
  deck. A guide without a deck is never blocked.
- `--stamp` rewrites every guide page and the guides hub from the mapping: it
  removes every deck line, then writes the slides line and its closed
  preview panel right after the page-meta line at the top of `<main>` of each
  mapped page, and the deck strip on each mapped guide's hub card. The
  preview is the panel a topic page carries: its iframe has no `src` until a
  reader opens it. It plans every file before writing any. When a page holds
  deck markup that is not a whole line (a `<p data-howto-deck>` missing its
  `</p>`, or written inline after other markup), has no page-meta line alone
  on its line in `<main>`, or the mapping has a finding, it lists every
  problem and writes nothing.
- `--record` checks that the slug has an outline that parses and the id is a
  Drive file id, writes today's date and the outline's current sha256 into the mapping,
  then stamps every page as `--stamp` does. If any of that fails it writes
  neither the mapping nor any page.

`published.json` maps each slug to `{"id", "published", "outline_sha256"}`.
The hash covers the outline with includes spliced in, so a change to a shared
fragment flags every deck that uses it.

Editing the outline of a published deck, or a fragment it includes, makes
that deck stale: the public slides and their PDF keep the old text until the
owner re-publishes it, so tell the owner the deck needs re-publishing.

## The guides hub

Each guide card on `cloud-security-how-to.html` whose guide has a published
deck ends with two lines carrying `data-howto-hub-deck`: a `.deck-actions`
strip with the PDF and editable copy links, and a closed `.deck-preview`
written the same way as a topic page's, so a closed preview requests
nothing from Google. Nothing else in the card changes: it keeps its plain
`<div class="resource-card">`, so every tool that reads resource cards
still sees it, and CSS finds a decked card by the strip's attribute. A
guide card is one whose h3 links a page in `howto/`, and it ends at the
first `</div>` line at its own indent. `--check` fails a card that
disagrees with the mapping, a published guide with no card on the hub, the
attribute anywhere but a card's strip, and any other Google Slides link on
the page. The cross-linker skips both lines.

The hub is a `CardHub` in `build_howto_decks.py`: a page, the strip
attribute, the card's element and class, and patterns for the slug and
title each card names. `build_breach_decks.py` declares the breach timeline
as another (see the breach `--stamp` notes), so both hubs share one tested
reader and writer.

## Publishing a deck

1. Build the .pptx locally.
2. Upload it privately to the "CSOH deck staging (private)" folder in the
   owning account's Drive, never straight to "CSOH how-to decks" (see
   [Public deck folders](#public-deck-folders)), and confirm the file's owner
   is the expected account.
3. Export the PDF, render its pages, and inspect them for overflow, font
   substitution and broken code boxes. Fix the outline or template and repeat.
4. Fact review: compare every slide with the guide and report anything the
   guide does not say. Fix and repeat until clean.
5. The owner reviews the private deck and approves it.
6. On the owner's go, share it publicly (anyone with the link), move it into
   "CSOH how-to decks", then run `--record SLUG PRES_ID`, run `--check`, and
   commit.

Uploading, sharing publicly and deleting superseded copies each need the
owner's explicit go.

## Re-publishing gives a new ID

Updating a Drive file's metadata cannot replace a deck's contents, so a
changed deck is uploaded as a new file with a new ID. Run `--record` with the
new ID; the guide page is the stable address, and its links are rewritten from
the mapping. Delete the superseded copy only on the owner's OK. PDFs already
passed around cannot be recalled.

## PDFs with speaker notes

A reader downloads a breach, beginner or topic deck as slides only or with its
speaker notes. The slides-only PDF is Google's export of the public deck.
Google gives its notes layout no address, so `build_deck_notes.py` makes the
other one: a portrait page per slide, the slide above its notes, both as text.
It is published at `slides/<breaches|beginner|topics>/`, as
`<slug>-slides-with-notes.pdf`, or `<slug>-beginner-slides-with-notes.pdf` for
a beginner deck, so a chain's two PDFs can sit in one download folder. How-to
decks have none, because the only note on each slide is a link to its guide
section.

After `--record`, for a new deck or a changed one:

```bash
python3 tools/build_deck_notes.py --build   # every PDF that is missing or out of date
```

then run that deck tool's `--stamp` (and `sync_breach_deck_index.py` for a
breach or beginner deck), and commit the PDF and `tools/decks/notes.json` with
the mapping. The links look a deck's PDF up by presentation id, so until it is
built a deck with a new id offers its slides alone.

`--build` also takes decks by name, written `KIND/SLUG` with the kind as the
directory under `slides/` spells it (`--build topics/ai-learning`). A named
deck is built whether or not its PDF is out of date.

Where a deck has the PDF, every place that links its slides links the PDF
beside them: the deck line ("download the PDF (slides only or with speaker
notes)"), the strip on a hub card ("PDF with notes"; "Technical slides with
notes (PDF)" for the technical deck on a timeline card a beginner deck leads)
and the deck's card on `breach-kill-chain-decks.html`.

- It reads the published deck, not the outline, so share and record the deck
  first. It downloads the deck's public PDF and .pptx exports from Google, so
  it needs the network and a deck shared with anyone who has the link, as
  well as `pypdf`, `python-pptx` and Playwright's Chromium.
- Each PDF is checked as it is built: every page must hold its slide's text,
  its notes and the links of both. Notes shrink from 11.5 to 9 pt to fit under
  the slide, and a build whose notes still do not fit fails by slide number.
- `tools/decks/notes.json` records, for each PDF, the id and hashes of the
  deck it was made from and the hash of the file. The page hash is left out,
  because a page can change without its published deck changing.
- `--check` compares hashes only and downloads nothing. It fails for a deck
  with no PDF, a PDF made from an earlier version of its deck (the deck was
  recorded again, under a new id or under the same id with a changed outline
  or cover), a PDF file that is missing or is not the file that was built, a
  `notes.json` entry for a deck that is not published, and a file under
  `slides/` that no published deck owns. CI runs it after `--self-test`, so a
  pull request that records a deck without rebuilding its PDF fails there.

## What Google Slides does to an uploaded deck

A deck is built as a .pptx and converted by Google Slides on upload. These are the conversion behaviours the renderers and the publishing steps depend on:

- **Shapes and fonts convert as drawn.** Rectangles, rounded rectangles, ovals, chevrons, block arrows and text boxes keep their geometry, and the deck fonts (Space Grotesk, Source Sans 3, Source Code Pro) are kept.
- **Google ignores a text frame's no-wrap setting.** A label has to be wide enough on its own, which is why the renderers size labels from measured glyph widths with a margin.
- **Every hyperlinked run is drawn in Google's link blue with an underline**, whatever colour the .pptx sets. Hyperlink only text that should look like a link.
- **Pictures survive the import.** A picture placed with python-pptx keeps its size and aspect ratio, and its alt text becomes the image's description in Slides.
- **Check Google's render, not the .pptx.** Read each slide's thumbnail from the Slides API and review the images side by side for overflow, mid-word breaks and blurred pictures.
- **Public links behave differently signed out.** For a deck shared with anyone who has the link, `/export/pdf` returns a PDF with one page per slide, and `/copy` redirects to Google sign-in. The link checker reports both as working.

## Licence

Decks are CC BY-NC 4.0; the guides stay CC BY-NC-ND 4.0. The first and last
slides carry the attribution "Cloud Security Office Hours, csoh.org" and the
licence.

# Breach kill chain decks

Each breach kill chain page in `breaches/` can have a slide deck, written as a
plain-text outline in `tools/decks/breaches/`, built into a .pptx, published to
Google Slides and linked from the page's header. Outlines, the mapping file and
build output live under `tools/`, which never ships. The published changes
are the deck line on the breach page, the deck strip on the chain's card on
`breach-timeline.html`, the deck's card on `breach-kill-chain-decks.html` (see
[The deck list page](#the-deck-list-page)) and its PDF with speaker notes
under `slides/breaches/` (see
[PDFs with speaker notes](#pdfs-with-speaker-notes)).

```bash
python3 tools/build_breach_decks.py --self-test    # run the built-in cases
python3 tools/build_breach_decks.py --check        # CI gate
python3 tools/build_breach_decks.py --build SLUG [SLUG ...]   # render outlines to tools/decks/breaches/build/
python3 tools/build_breach_decks.py --self-test-render        # run the renderer cases
python3 tools/build_breach_decks.py --stale [--published-only]  # decks changed since publish
python3 tools/build_breach_decks.py --status       # outline and publish state
python3 tools/build_breach_decks.py --stamp        # rewrite breach page links from the mapping
python3 tools/build_breach_decks.py --record SLUG PRES_ID
```

`--build` and `--self-test-render` need python-pptx (`pip install
python-pptx`); every other mode uses the standard library only, so CI runs
`--self-test` and `--check` without it. Outlines live in a subdirectory so
`build_howto_decks.py`, which does not recurse into `tools/decks/`, never reads
them.

## Breach outline format

An outline is `tools/decks/breaches/<slug>.deck`, where `<slug>` is the breach
page's file name without `.html`.

```text
title: VAPOR PANDA / ARTEX
page: breaches/<slug>.html
as-of: YYYY-MM-DD
promise: <one sentence>

== <slide heading>
layout: stage
stage: 04
phase: Credential Access
technique: T1552.005 | Cloud Instance Metadata API
fact: Queried | the cloud Instance Metadata Service
Prose lines join into one paragraph; a blank line ends it.
notes:
Speaker notes run to the next "== " line. Every slide has them.
```

- The header holds exactly `title`, `page`, `as-of` and `promise`, each once.
- A slide's first line is `layout: <name>`; `text` when absent. `stage:`,
  `stages:`, `phase:`, `source: name | url` and `credit:` are control lines,
  each at most once per slide. Typed lines are `key: field | field`, and every
  field is non-empty.
- Notes are required on every slide. There are no includes and no code fences.
- A non-background slide says nothing its page does not: every number,
  technique ID, stage and link must appear on the page. A version, IPv4
  address or CIDR (`8.4.28`, `10.0.0.0/8`) is one number, compared whole.
- A `stage` slide's techniques must be on that stage of the page, which
  counts every ATT&CK link in the stage header and every technique tag. Its
  `phase:` must name the stage's phase label. The name in a `phase-lbl`, and
  in a `phase:` line, is the text before its first colon or its first spaced
  hyphen (`" - "`), whichever comes first, with markup and emoji removed and
  every leading character that is not a letter or digit dropped:
  `🔀 Execution and Privilege Escalation: Containers` gives `Execution and
  Privilege Escalation`, `₿ Impact: Coins taken` gives `Impact`, and
  `Reconnaissance - Open Source Intelligence` gives `Reconnaissance`. A hyphen
  inside a word stays (`Cross-Site Scripting`). Some pages write a label as a
  name, a spaced hyphen and a subtitle, and the gate reads that form so those
  pages stay as written. A `phase:` line is held to the dash rule, so for such
  a label it gives the name alone or the name, a colon and the subtitle. A
  `flow` step's tactic follows the same rule.
- A chain too long for a slide per stage groups its stages by phase on
  `stage-group` slides. `stages:` lists 2 to 6 two-digit stage numbers in
  ascending order and `phase:` names the phase they share; both are required.
  A `stage-group` slide takes no `stage:` line, and no other layout takes
  `stages:`. Each `row: NN | what happened` is one listed stage, one row per
  stage in the listed order; up to three `technique:` lines give the chips;
  the prose is the "why it matters" line, and it has to be true of every
  stage in the group. The gate requires every listed stage to be on the page
  under the slide's phase label, every technique to be on one of the listed
  stages, and the rows to name exactly the listed stages. The band reads
  `<PHASE> · STAGES 03, 04 AND 05`, and each row shows its stage number on a
  tile in the phase colour. When the rows do not fit, `--build` raises a
  `LayoutError` naming the slide; split the group into two slides of the same
  phase.
- A stage the page maps to no technique (a detection or response stage)
  still gets a `stage` slide, with no `technique:` line and no chip row; in a
  `flow` step its technique is `-`, and the box shows no ID.
- A `flow` slide holds 3 to 8 steps, so a chain of more than eight stages
  takes two or more flow slides, each a run of consecutive stages.
- A `background` slide names its source on the slide, and its `source:` URL
  is on an allowed host or a subdomain of one: `csoh.org`,
  `attack.mitre.org`, `owasp.org`, `cheatsheetseries.owasp.org`,
  `learn.microsoft.com`, `docs.aws.amazon.com`, `cloud.google.com`,
  `kubernetes.io`, `www.rfc-editor.org`, `datatracker.ietf.org` and
  `docs.oasis-open.org` (`BACKGROUND_HOSTS` in the tool). Its slide text and
  notes are not held to the page, so its notes can give the URL of any second
  source its `credit:` line names.
- Limits: 18 to 36 slides counting the generated cover, how-to-use and
  closing slides, at most 40 words of prose per slide, 14 words per typed
  field, 12 in a heading and 220 in the notes, no U+2013 or U+2014, and no
  spaced hyphen used as a dash.

| Layout | Typed lines |
|---|---|
| `text`, `background`, `question`, `answer` | none; prose and bullets (`question` takes prose only, `background` needs `source:`) |
| `stats` | `stat` 2 to 4: `value \| label \| detail` |
| `stage` | `technique` 0 to 3: `id \| name`; `fact` 1 to 5: `label \| value`; needs `stage:` and `phase:` |
| `stage-group` | `technique` 0 to 3: `id \| name`; `row` 2 to 6: `NN \| what happened`, one per listed stage; needs `stages:` and `phase:` |
| `checklist` | `check` 2 to 7 |
| `links` | `link` 1 to 8: `name \| url` |
| `flow` | `step` 3 to 8: `NN \| tactic \| short title \| technique id or -` |
| `layers` | `layer` 2 to 5: `tier label \| box ...` (1 to 3 boxes) |
| `timeline` | `event` 2 to 6: `when \| what` |
| `compare` | `col` 2 or 3: `heading \| line ...` (1 to 4 lines) |
| `table` | `row` 2 to 7, 2 to 4 fields each, the first row the header |
| `bars` | `bar` 2 to 4: `number \| label` |
| `matrix` | `columns` once, 2 to 8 fields; `row` 2 to 8: `label \| mark ...` |

## Breach deck gate and publishing

- `--check` parses every outline, applies the style limits and compares each
  slide with its breach page. It validates `tools/decks/breaches/published.json`:
  every key names an outline and a breach page, and every entry has exactly
  `id` (a Google Drive file id), `outline_sha256`, `page_sha256` and
  `published` (a `YYYY-MM-DD` date). It compares every `breaches/*.html` page
  with the mapping: a mapped page must hold exactly one deck line
  (`data-breach-deck`), the one `--stamp` writes, right after the last
  `pm-link` line in `inc-header`; an unmapped page must hold no deck markup;
  and no page may link a Google Slides deck anywhere else. It exits 1 on any
  finding, and when it finds no outlines it says nothing was checked and exits 1.
- A deck is stale when its outline or its page changed since `--record`. The
  page hash covers the text of the page's `<main>` with the deck line, the
  page finder, the attack map, the prev/next pager and the reading-level
  switch removed. A deck restates none of those, so stamping a deck line,
  rewriting the finder or the map, glossary cross-linking, nav or footer
  edits, and a new chain changing its neighbours' pagers do not flag a
  deck; a changed sentence does. `--stale` prints one line per
  reason: the outline changed (the public deck needs re-publishing) or the
  page changed (review the deck against the page). It exits 0 whether or not
  decks are stale, and CI reports each as a warning.
- `--build SLUG` writes `tools/decks/breaches/build/<slug>.pptx`. It first
  removes that deck's old build, refuses an outline with any finding
  `--check` reports for it, then reopens the saved file and verifies it: the
  slide count and size, shape kinds, font sizes, the contrast of every run,
  footers, speaker notes, type labels and background credits, no autofit, no
  en or em dash, and no shape below the bottom limit or off the side of the
  slide. A deck that fails any step leaves no
  .pptx. A `LayoutError` names the slide (`<slug>.deck:<line>`) whose content
  would end below the room it has; trim that slide's text. It also names a
  stat value too wide to fit its tile on one line, measured glyph by glyph in
  the wider of Space Grotesk Bold and Arial Bold with a margin, since Google
  Slides wraps whatever does not fit; shorten the value and move the rest
  into its label or detail, keeping any hedge ("~$2.85B" becomes "$2.85B"
  with "approximately" in the label or detail). It names any word (text
  with no space in it) wider than the box it sits in, because Google Slides
  breaks such a word mid-word rather than at a hyphen: move a long name,
  address or hash to a wider box such as the caption, or say it in words.
  A table column is first widened to hold its widest word. And it names a
  timeline label that wraps past three lines (the when) or eight (the
  what); timeline lines are counted from measured glyph widths, so a label
  that wraps in Google Slides has its lines reserved. Slide headings and the
  cover title are counted the same way, in Space Grotesk Bold alone with its
  kerning, the way Google Slides sets them, and get the more of that and the
  character count's lines; Slides wraps a heading line that reaches its
  box's width, and the count holds a line fitting only when it leaves 0.4 pt
  free (`HEADING_WRAP_SLACK_PT`). A heading that takes two lines moves the
  slide down, so the `LayoutError` for a full slide can come from the
  heading; shorten it.
- `--stamp` removes every deck line and writes one after the last `pm-link`
  line of each mapped page, and decks each published chain's card on
  `breach-timeline.html`, planning every file before writing any. A decked
  card keeps its `<li class="breach-card">` and its link unchanged; after
  the link come two lines carrying `data-breach-hub-deck`, the deck's PDF
  links and editable copy link and a closed slide preview titled with the
  incident's name (the card title before `" - "`). Where the chain has a
  published beginner deck, that deck leads the strip (see
  [Beginner gate, staleness and the deck line](#beginner-gate-staleness-and-the-deck-line)).
  `--check` fails a card that disagrees with the mapping, a published chain
  with no card, and any other Google Slides link on the timeline. The card
  finder searches only the card's meta, title, summary and industries, so
  the strip never matches a search.
  `--record` refuses an outline with any finding `--check` reports, and
  otherwise writes the id, both hashes and today's date, then stamps. A
  refused record writes neither the mapping nor any page.
- The glossary cross-linker (`tools/crosslink_pages.py`) never links inside a
  deck line: a `<p>` or `<details>` carrying `data-breach-deck`,
  `data-howto-deck`, `data-topic-deck` or one of their `-hub-` forms is one
  of its skip zones, because each tool's `--check` requires a deck line to be
  exactly the text its `--stamp` writes. A beginner page's deck line
  (`data-beginner-deck`) needs no skip zone: the cross-linker does not visit
  `breaches/beginner/`.

Publishing follows the how-to steps (see
[Public deck folders](#public-deck-folders)): build, upload privately to the
staging folder, export and inspect the PDF, fact-review
against the page, get the owner's approval, then on the owner's go share it
publicly, move it into the "CSOH breach decks" folder, run
`--record SLUG PRES_ID`, run `python3 tools/build_deck_notes.py --build` and
then `--stamp` so the links offer the PDF with speaker notes (see
[PDFs with speaker notes](#pdfs-with-speaker-notes)), run
`python3 tools/sync_breach_deck_index.py` (see
[The deck list page](#the-deck-list-page)), run each tool's `--check` and
commit. Uploading, sharing publicly and deleting superseded copies each need
the owner's explicit go. A changed deck is uploaded as a new
file with a new ID, and the breach page's link is rewritten from the mapping.

Breach decks are CC BY-NC 4.0 and the pages stay CC BY-NC-ND 4.0. The first
and last slides carry "Cloud Security Office Hours, csoh.org" and the licence.

## Public deck folders

`cloud-security-how-to.html`, `breach-kill-chain-decks.html`,
`breach-timeline.html` and `topics.html` each open with a callout
(`.deck-folder`) whose button links a Google Drive folder holding every deck
of that kind: "CSOH how-to decks", "CSOH breach decks" (from both breach
pages) and "CSOH topic decks". The two breach pages carry a second button
beside the first (`.deck-folder-buttons`), for "CSOH beginner breach decks",
which holds the beginner decks. All four folders are shared view-only with
anyone who has the link, so anything placed in them is public
at once and appears in the folder a reader is browsing. A deck that
has not passed its render check and review must never be there.

So new and replacement decks are uploaded to the private "CSOH deck staging
(private)" folder. After the checks and the owner's go, share the deck with
anyone who has the link, then move it into its public folder (the Drive
connector's `update_file` with `parentId`; a file the connector uploaded can
be moved). A superseded deck goes to the trash, not to the public folder.
Each public folder should hold exactly the decks in its `published.json`.

## The deck list page

`breach-kill-chain-decks.html` lists every published breach deck, one card
each, between its `<!--breach-decks:start-->` and `<!--breach-decks:end-->`
markers. A chain with a published beginner deck leads its card with that
deck and links the technical deck's PDF beside it. Above the cards sits a
card finder (`tools/card_finder.py`, `card-finder.js`, shared with
`breach-timeline.html`): a search field, a button for each industry the
listed decks carry, and an index of the decks grouped by the year each
attack was first reported. Each entry opens the kill chain, not the card:
its beginner page with a "Technical" link beside it, or its technical page
when the chain has no beginner version. The field ships hidden and the
script reveals it and filters the index and the cards together, so without
scripts the index still works and no dead search box shows.
`tools/sync_breach_deck_index.py` renders all of it from the breach and
beginner mappings (`tools/decks/breaches/published.json` and
`tools/decks/beginner/published.json`), each deck's outline (title, promise,
as-of date, and the slide count with the three generated slides added),
`tools/decks/notes.json` (which decks have a PDF with speaker notes to link)
and the deck's card on `breach-timeline.html` (its place in the order, its
incident year, the year the attack was first reported, its platform tag and
its industries line). Run it after every `--record` of a breach or beginner
deck, after `build_deck_notes.py --build`, after a beginner page is added and
after the timeline's cards change, in the same commit:

```bash
python3 tools/sync_breach_deck_index.py              # rewrite the list
python3 tools/sync_breach_deck_index.py --check      # CI gate
python3 tools/sync_breach_deck_index.py --self-test  # planted controls
```

`--check` fails when the list is out of step, when a mapped deck has no
outline, no breach page or no card on the timeline, and when a beginner deck
has no beginner page or its chain has no listed technical deck. The generated
text sits in headings, links and `no-glossary` spans, so `crosslink_pages.py`
never edits it; the self-test asserts that against the real glossary.

# Topic decks

Each teaching page carded on `topics.html` can have a slide deck, written as a
plain-text outline in `tools/decks/topics/`, built into a .pptx, published to
Google Slides and linked from the deck line under the page's `page-meta` line
(the date and author line at the top of `<main>`), which has a closed slide
preview under it. The page's card on `topics.html` carries the same links,
and each deck has a PDF with speaker notes under `slides/topics/` (see
[PDFs with speaker notes](#pdfs-with-speaker-notes)). The
page set is every root-level card on `topics.html` less `EXCLUDED` in
`tools/build_topic_decks.py` (`glossary.html`, `faq.html` and
`vendor-landscape.html`), so a new topic card shows up in `--status` without a
code change, followed by the pages `EXTRA_PAGES` names.

`EXTRA_PAGES` holds teaching pages with no `topics.html` card that take a deck
all the same: the careers hub, the career role pages, the Getting Started
pages in the Careers menu, `breach-lessons.html`, the five breach
year-in-review pages and `how-csoh-org-is-secured.html`. Each entry gives the
`img/thumbs/` tile its cover shows when the page has no hero illustration, or
`None` when it has one. These pages get the deck line like any topic page. No
`topics.html` card names them, so they get no strip there; the role pages get
one on the careers hub (see the deck line notes below). `--check` reports an
entry whose page or tile is missing, a page `topics.html` already cards or
`EXCLUDED` names, a page with neither a hero nor a tile, and a page with no
one-line `page-meta` paragraph in its `<main>`, which the deck line follows (a
`page-meta` wrapped over several lines does not count; join it).

The topic tool is the breach tool's machinery run with a different
`DeckKind`: the parser, style limits, mapping, stamping, staleness and build
loop live once in `tools/build_breach_decks.py`, and every function that reads
a kind-specific value takes a `kind`. `tools/topic_deck_render.py` draws every
layout but `figure` and `code` through `tools/breach_deck_render.py`, and adds
the `figure` layout, the `code` layout (drawn with the how-to renderer's code
box), the cover art and the topic wording of the generated slides.

```bash
python3 tools/build_topic_decks.py --self-test    # run the built-in cases
python3 tools/build_topic_decks.py --check        # CI gate
python3 tools/build_topic_decks.py --extract SLUG [--sections ID,ID]   # the page as text, for drafting and review
python3 tools/build_topic_decks.py --build SLUG [SLUG ...]   # render outlines to tools/decks/topics/build/
python3 tools/build_topic_decks.py --self-test-render        # run the renderer cases
python3 tools/build_topic_decks.py --stale [--published-only]  # decks whose outline or cited sections changed
python3 tools/build_topic_decks.py --status       # outline and publish state, and the pages with no deck by design
python3 tools/build_topic_decks.py --stamp        # rewrite topic page deck lines from the mapping
python3 tools/build_topic_decks.py --record SLUG PRES_ID
```

`--self-test` and `--check` use the standard library only, so CI runs them
without python-pptx, Pillow or Playwright. `--build` needs python-pptx and
Pillow, plus Playwright with Chromium to render the page's diagrams;
`--self-test-render` needs the same. `--check` exits 1 when there are no
outlines.

## Reading a page: `--extract`

`--extract SLUG` prints the page's `<main>` as text: the page title as
`# <h1> {#top}`, then each h2 as `## <text> {#id}` and each h3 as `### <text>`,
paragraphs as single lines, list items as `- ` lines, table rows as
`| a | b |`, a link's URL in parentheses after its text except for glossary
links, each `<pre>` where it sits between two lines of three backticks, line
for line as a reader sees it (entities decoded, indentation kept, trailing
spaces dropped), and each diagram where it sits as
`[figure #id] <title>: <description> (caption: <caption>)`. The table of
contents, the page finder, the `page-meta` line and the deck line are left
out, and so are the labels inside an SVG. With `--sections a,b` it prints the
heading list and then only those sections. Drafters and reviewers read this,
never the page's HTML or images.

## Topic outline format

What differs from the breach format:

```text
title: <deck title>
page: <slug>.html
as-of: YYYY-MM-DD
promise: <one sentence>

== <slide heading>
layout: figure
section: supply-chain
figure: cluster-supply-chain
At most 25 words of prose on a figure slide.
notes:
Speaker notes, on every slide.
```

- `page:` names a page from the topic page set.
- Every slide carries `section: <id>` or `section: <id> | <id>`: one or two
  ids, so the gate and the review stay scoped to the part of the page the
  slide draws on. Three or more is a parse error naming the line. An id is
  the `id` of the `<section>` that wraps an h2 in `<main>`. An h2 with no such
  section gets a slug of its text (`Where next` is `where-next`). The text
  above the first h2 is section `top`. The ids are the `{#id}` marks in the
  extract.
- Control lines are `layout`, `section`, `figure`, `caption`, `source` and
  `credit`; there is no `stage`, `stages` or `phase`.
- Layouts: `text`, `stats`, `checklist`, `list`, `links`, `layers`,
  `timeline`, `compare`, `table`, `bars`, `matrix`, `question`, `answer`,
  `figure` and `code`, with the breach layouts' typed lines. There is no
  `stage`, `stage-group`, `flow` or `background`.
- A `list` slide takes 2 to 7 `item:` lines and draws each with a dot where a
  `checklist` draws a tick box, so pitfalls and anti-patterns do not read as
  things to do. Like `check:` lines, items are typed fields, not prose.
- A `figure` slide has one `figure: <id>` line naming one of the page's
  diagrams, which must sit in a section the slide cites; its id is the
  `[figure #id]` in the extract (the figure's own `id`, or its SVG
  `<title>`'s id where the figure has none). The builder places the page's
  `<figcaption>` under the picture. Each figure appears at most once per
  deck, and a deck whose page has a diagram has at least one `figure`
  slide.
- A `figure` slide may carry one `caption: <text>` line, and the builder
  then prints that text under the picture instead of the whole caption.
  Use it to drop a sentence that points at the page ("the cards above",
  "the next section"), which points at nothing on a slide. The text is one
  or more whole sentences of the figure's caption (the `(caption: ...)` in
  the extract), each word for word and in the page's order; a sentence ends
  at `.`, `?` or `!` followed by a space or the end, and runs of whitespace
  count as one space. `caption: none` prints no caption, for a caption
  whose every sentence points at the page. `--check` reports any other
  text, naming the `caption:` line; an empty `caption:` line, or one on
  another layout, is a parse error. Breach outlines take no `caption:` line.
- A `code` slide shows an excerpt of one of the page's code blocks, written
  as a how-to outline writes one: a fence line of three backticks (a
  language after them is allowed and ignored), the excerpt, then a line that
  is exactly three backticks. Write the prose above the fence and `notes:`
  below it:

  ````text
  == Pin the CLI and the providers
  layout: code
  section: anatomy
  The terraform block pins versions and says where state lives.
  ```hcl
  terraform {
    required_version = ">= 1.6.0"
  ```
  notes:
  Speaker notes.
  ````

  The excerpt is whole, consecutive lines of one `<pre>` in a section the
  slide cites: copy them from between the backtick lines in the extract,
  indentation included. `--check` reports an excerpt that joins two blocks,
  skips or shortens a line, or holds a line the page does not, and names the
  section when the lines are a block in a section the slide does not cite;
  each such finding names the fence's line. Trailing spaces do not count.
  No other layout takes a fence, a slide has at most one, and a fence that
  is empty, never closed or inside the notes is a parse error. Breach
  outlines still have no code fences.
- Every number, technique ID and link in a slide's text and notes appears in
  the sections it cites. The title and promise, which the cover shows, are
  held to the whole page.
- On a page that carries "(disclosure: the site's author works at Wiz)", the
  first slide that shows Wiz carries the disclosure on the slide, where the
  audience sees it. A `figure` slide shows its picture's text and the caption
  it prints too, and a `code` slide its code, so a diagram or an excerpt that
  names Wiz makes its slide one that shows Wiz. The notes never count for
  this: they are not shown, and the PDF leaves them out. A title or promise
  that names Wiz carries it in the title or the promise. Separately, notes
  that name Wiz before any slide shows it carry the disclosure too, for the
  presenter who reads them out.
- Limits: 15 to 30 slides counting the generated cover, how-to-use and
  closing slides; at most 40 words of prose per slide (25 on a `figure`
  slide), 14 per typed field, 12 in a heading and 300 in the notes; at most
  12 code rows on a `code` slide, counted as the how-to decks count them (a
  line longer than 84 columns wraps at spaces and counts the rows it takes);
  no U+2013 or U+2014 and no spaced hyphen used as a dash. `--check`'s dash
  rule does not read code, which is the page's as written; `--build` still
  refuses an en or em dash on any slide.

## Topic gate, staleness and the deck line

- `--check` reports every finding above, naming the outline line, and
  validates `tools/decks/topics/published.json`: every entry has exactly
  `id`, `outline_sha256`, `page_sha256`, `cover_sha256` (the cover's art),
  `sections` (each cited section id mapped to its hash) and `published`.
- A section's hash covers its extract text, link URLs included, and the SVG
  markup of its figures, so a redrawn diagram changes it while the
  `page-meta` date, the deck line, the nav, a glossary link, the linker's
  `<tspan class="no-glossary">` marker on a figure label and the `<svg>`
  tag's `role` (`img`, or `group` on a figure that holds links) do not.
  `--stale` names the cited sections that changed or are no longer on the
  page; a change to a section no slide cites leaves the deck current, so a
  re-review reads only the named sections. The cover's art sits outside
  `<main>`, so it has its own hash: a redrawn hero, or on a page without one
  a changed tile image or alt text, makes the deck stale too.
- The deck line is `<p class="page-meta" data-topic-deck>` with the breach
  deck line's link text, alone on its line right after the page's
  `page-meta` line at the top of `<main>`. Under it, also alone on its line,
  `--stamp` writes the preview: `<details class="deck-preview"
  data-topic-deck>` holding the deck's `/embed` viewer in a `.deck-frame`.
  It starts closed, and its iframe has no `src`, only a `data-src` naming
  the viewer, because with scripts off a browser loads every iframe at page
  load, closed panel and `loading="lazy"` or not. `main.js` copies
  `data-src` into `src` when the panel opens, so nothing loads from Google
  until a reader opens it, with scripts on or off. With scripts off,
  `noscript.css` hides the empty frame and the panel's `<noscript>` holds a
  `.deck-preview-link` to the same viewer. `--check` wants exactly those two
  lines, in that order, for the mapping's id, and any other Google Slides
  link or embed on the page is a finding. `--stamp` and `--record` write
  both and plan every page before writing any, as the breach tool does. The
  glossary cross-linker skips both lines.
- `topics.html` shows the same deck on the topic's card. A card with a deck
  is a `<div class="resource-card resource-card--topic-deck">` holding the
  card's link (its picture, h3 and p unchanged), then two lines carrying
  `data-topic-hub-deck`: a `.deck-actions` strip with the PDF, the PDF with
  speaker notes where the deck has one ("PDF with notes") and the editable
  copy link, and a closed `.deck-preview` written the same way as the
  page's, so a closed card preview requests nothing either. A card whose
  topic has no deck stays a plain `<a class="card-link">` card. `--stamp`
  and `--record` write every card from the mapping, in the same plan as the
  topic pages, and `--check` fails a card that disagrees with it or any
  other Google Slides link on the page. The cross-linker skips both lines
  here too.
- `cloud-security-careers.html` does the same for the role pages it cards,
  with the same card markup in both forms. The tool reads this hub whenever
  `EXTRA_PAGES` names a page, writes it in the same plan as `topics.html`,
  and holds it to the same `--check` rules. Both hubs are an `_Hub` in
  `build_topic_decks.py` (the page, a pattern for each card form and a
  writer), run through one reader and writer.
- The careers hub is a topic page too, so it carries its own deck line under
  its `page-meta` line as well as the strips on its cards. The page check
  reads the `data-topic-deck` line and the hub check reads the
  `data-topic-hub-deck` lines, each ignoring the other's; a Slides link that
  is neither fails both. `--stamp` writes the hub's own line and its cards
  in one pass.

## Topic build

`--build SLUG` writes `tools/decks/topics/build/<slug>.pptx`, refusing an
outline with any `--check` finding, and verifies the saved file as the breach
build does, with pictures allowed. Diagrams render with Playwright: the page
loads from the working tree through a routed origin with `integrity`
attributes stripped, a light colour scheme and device scale 2, and each
figure's `<svg>` is screenshotted. The render stops when `style.css` did not
load, and a picture of one colour is refused as blank. The hero illustration,
which article pages hide, is shown for its screenshot on a panel the colour of
the cover. PNGs are cached in `tools/decks/topics/build/figures/<slug>/`
under the hash of their SVG markup, so an unchanged figure is never rendered
again. The hero's key also covers `style.css` and the CSS that reveals it,
because the stylesheet draws the hero as well. Delete that directory to render
everything afresh.

- A `figure` slide shows its heading, its prose, then the picture on a white
  panel, scaled to fit with its aspect ratio kept and never past 1.5 image
  pixels per point of its width, with its caption under it. When the
  room left is too small, a `LayoutError` names the slide; shorten the
  heading or the prose.
- A `code` slide shows its heading, its prose, then the how-to decks' code
  box (`code_box` in `tools/howto_deck_render.py`, so both families draw the
  same box): the excerpt in Source Code Pro at 16 pt on the dark panel, with
  a 12 pt tab on its top edge carrying what the how-to build prints for the
  same excerpt: the block's `data-lang` uppercased, nothing for a block
  labelled `text` or not labelled at all, or the file a heredoc writes. The
  limits do not guarantee a fit: under a one-line heading, 12 code rows
  leave room for about 35 words of prose, and a heading that wraps takes
  more. So `--build` is the layout check here too: a `LayoutError` names the
  slide whose code would end below the room it has; shorten the heading, the
  prose or the excerpt.
- The cover shows the page's hero illustration beside the title, or, on a
  page without one, the image on its `topics.html` card.
- Every picture carries alt text: the SVG's `<title>` for a figure, the
  hero's label, or the card image's `alt`.
- Verification also checks that the cover carries the art, each `figure`
  slide its one picture and the caption it prints, and no other slide a
  picture, and that every picture has the expected alt text, its image's
  aspect ratio, enough pixels, no crop and more than one colour. It checks
  that each `code` slide carries one code box holding its excerpt line for
  line, at exactly the how-to code sizes, with the expected tab or none, and
  that no other slide carries a code box.

Publishing follows the breach steps, ending in the "CSOH topic decks" Drive
folder: build, upload privately to the staging folder, check every picture in
Google's render, fact-review the slides against the sections they cite, get
the owner's approval, then on the owner's go share it publicly, move it into
"CSOH topic decks", run `--record SLUG PRES_ID`, run
`python3 tools/build_deck_notes.py --build` and then `--stamp` so the links
offer the PDF with speaker notes (see
[PDFs with speaker notes](#pdfs-with-speaker-notes)), run both tools'
`--check` and commit. Topic decks are CC BY-NC 4.0 and the pages stay CC BY-NC-ND 4.0.

# Beginner kill chain decks

Each page in `breaches/beginner/` can have a slide deck, written as a
plain-text outline in `tools/decks/beginner/`, built into a .pptx, published
to Google Slides and linked from one line at the end of the page's
`inc-header`. A chain with a published beginner deck leads with it on the
breach hubs; its technical deck stays linked beside it. Each deck has a PDF
with speaker notes under `slides/beginner/` (see
[PDFs with speaker notes](#pdfs-with-speaker-notes)).

The beginner tool is the breach tool's machinery run with a different
`DeckKind`: the parser, style limits, mapping, stamping, staleness and build
loop live once in `tools/build_breach_decks.py`, and every function that
reads a kind-specific value takes a `kind`. `tools/build_beginner_decks.py`
adds the beginner page model, the page gate, the reading-level check and the
deck line. `tools/beginner_deck_render.py` draws every shared layout through
`breach_deck_render.py` and the map through `topic_deck_render.py`, and adds
the five beginner layouts.

```bash
python3 tools/build_beginner_decks.py --self-test    # run the built-in cases
python3 tools/build_beginner_decks.py --check        # CI gate
python3 tools/build_beginner_decks.py --extract SLUG  # the page as text, for drafting and review
python3 tools/build_beginner_decks.py --build SLUG [SLUG ...]   # render outlines to tools/decks/beginner/build/
python3 tools/build_beginner_decks.py --self-test-render        # run the renderer cases
python3 tools/build_beginner_decks.py --stale [--published-only]  # decks whose outline or page changed
python3 tools/build_beginner_decks.py --status       # outline and publish state
python3 tools/build_beginner_decks.py --stamp        # rewrite deck lines and hub strips from the mapping
python3 tools/build_beginner_decks.py --record SLUG PRES_ID
```

`--self-test`, `--check` and `--extract` use the standard library only, so CI
runs them without python-pptx, Pillow or Playwright. `--build` and
`--self-test-render` need python-pptx and Pillow, plus Playwright with
Chromium to render the map. While no outline is written and no deck is
published, `--check` gates only the deck markup on the site: no beginner page
may carry a deck line, and the timeline's strips must match the mappings. It
exits 0 when that holds. `--stale` with no outlines exits 1, which the CI
step reports as a warning and never as a failure.

## Reading a page: `--extract`

`--extract SLUG` prints a beginner page's parts in page order: the title, the
page path and the technical page's URL, the summary, the stats, the ideas to
know first, the map's numbered route (the legend), then each step as
`## Step N: <label>` with its title, all its text, its new words, its closing
line and its ATT&CK IDs, each defense with its step label, the "Ready for the
technical version?" box, and the Primary Sources with their labels. Drafters
and reviewers read this, never the page's HTML. The facts on a slide come
only from it.

## Beginner outline format

An outline is `tools/decks/beginner/<slug>.deck`, where `<slug>` is the
beginner page's file name without `.html`.

```text
title: Uber
page: breaches/beginner/uber.html
as-of: YYYY-MM-DD
promise: <one plain sentence>

== <slide heading>
layout: step
stage: 01
phase: Getting a Password
What happened, in prose.
picture: Picture a door code copied and put up for sale.
why: A password works for whoever types it.
word: Infostealer | harmful software that copies saved passwords.
notes:
The script, ending with the page's own line for the step.
```

- The header holds exactly `title`, `page`, `as-of` and `promise`, each once.
  `page:` must be `breaches/beginner/<slug>.html` for the outline's slug.
- Control lines are `layout`, `stage`, `phase`, `figure` and `caption`.
  Layouts: `text`, `stats`, `step`, `ideas`, `route`, `words`, `defenses`,
  `figure`, `compare`, `question`, `answer` and `links`. The five beginner
  layouts are refused in breach and topic outlines.
- Every slide has notes. A step slide's `stage:` is the page's two-digit step
  number and its `phase:` is the step's label after "Step N: ".

| Layout | Typed lines | Example |
|---|---|---|
| `step` | `picture` once, `why` 0 to 1, `word` 0 to 3: `term \| meaning`; prose required (35 words, 30 per field); needs `stage:` and `phase:` | `picture: Picture a door code copied and put up for sale.` |
| `ideas` | `idea` 2 to 5: `name \| one plain line` (22 words per field) | `idea: VPN \| A secure connection that puts an outside computer on the company network.` |
| `route` | `point` 3 to 8 (20 words each) | `point: The worker approves one prompt.` |
| `words` | `word` 3 to 8: `term \| meaning` (20 words per field) | `word: MFA fatigue \| sending prompts until a worn-out person approves one.` |
| `defenses` | `defense` 2 to 4: `step label \| what \| how` (24 words per field) | `defense: Steps 2 and 3 \| Use a login check that cannot be worn down. \| Matching a number on the screen stops a flood of prompts.` |

`figure` takes `figure: pl-map-title` and `caption: none`; the route slide
carries the map's legend. The shared layouts keep their breach format.
Limits: 16 to 28 slides counting the generated cover, how-to-use and closing
slides, notes of at most 220 words, no U+2013 or U+2014 and no spaced hyphen
used as a dash.

## Beginner gate, staleness and the deck line

- `--check` parses every outline, applies the style limits and holds each deck
  to its beginner page. Every number in digits and every quoted phrase of two
  or more words (straight or curly double quotes, an apostrophe never a
  quote) is on the page. The title and promise, which the cover shows, are
  held to it too.
- No ATT&CK technique ID shows on a slide except as the label of one of the
  page's Primary Sources, on the row that links it. Notes give only IDs the
  page gives, and a step slide's notes only that step's.
- There is one step slide per page step, in the page's order, each `phase:`
  the step's label. The `ideas` and `defenses` slides carry the page's ideas
  and defenses, all of them, in order; a defense label reads exactly as the
  page's, including "Steps 2 and 3" and "Steps 2 to 4". The route slides have
  as many `point:` lines as the map legend.
- A `word:` is a term the page defines (its ideas and New words) or a
  `glossary.html` term. The one `figure` slide shows the map with no caption.
  Every link is a Primary Source, the technical page or a csoh.org page in the
  tree, and a `links` slide links the technical page. There is a `question`
  slide and an `answer` slide.
- Slide text and, separately, notes read at Flesch-Kincaid grade 9.5 or
  lower with no sentence over 38 words, measured as the
  add-beginner-kill-chain skill's `check_page.py` measures a page. The Wiz
  disclosure rule is the topic decks'.
- `tools/decks/beginner/published.json` maps each slug to exactly `id`,
  `outline_sha256`, `page_sha256` and `published`, and `--check` validates it.
  The page hash covers the page's visible `<main>` text without its deck line,
  reading-level switch, page finder, pager or glossary link markup, so a
  cross-linking run or a finder rewrite never marks a deck stale. `--stale`
  prints one line per reason: the outline changed (the public deck needs
  re-publishing) or the page changed (review the deck against the page).
- The deck line is `<p class="u-mt-075" data-beginner-deck>` worded
  like the technical deck line, alone on its line at the end of the page's
  `inc-header`, after the stats. `--check` wants exactly one for a mapped
  page, none for an unmapped one, and no other Google Slides link on the page.
  The glossary cross-linker leaves it alone, because it does not visit
  `breaches/beginner/`.
- On `breach-timeline.html`, a chain with a published beginner deck shows the
  beginner deck's PDF, editable copy and closed preview in its card's
  `data-breach-hub-deck` strip, plus "Technical slides (PDF)" for the
  technical deck. Both deck tools write the strip through one function,
  `timeline_plan`, so re-stamping from either tool keeps the same strip and
  the strip has one writer. `breach-kill-chain-decks.html` leads each card
  with the beginner deck and is rewritten by `tools/sync_breach_deck_index.py`
  after every `--record`.

## Beginner build

`--build SLUG` writes `tools/decks/beginner/build/<slug>.pptx`, refusing an
outline with any `--check` finding, and verifies the saved file as the breach
build does, with the map picture allowed. On the map slide the prose sits in
a 5.2 in column on the left and the map fills the slide's height on the
right, when the map is no wider than 1.4 times its height; a wider map, a
slide with no prose, or one with a caption keeps the stacked layout of the
other decks. The body text is at least 18 pt,
small labels at least 14 pt, and every run reaches 4.5:1 against its own
fill. A `LayoutError` names the slide whose content would end below the room
it has; shorten that slide's text. Publishing follows the breach steps (see
[Public deck folders](#public-deck-folders)), ending in the "CSOH beginner
breach decks" folder: build, upload privately to the staging folder, check every
picture in Google's render, fact-review the slides against the page's
`--extract`, then share it publicly, move it into the public folder, run
`--record SLUG PRES_ID`, run `python3 tools/build_deck_notes.py --build` and
then `--stamp` so the links offer the PDF with speaker notes (see
[PDFs with speaker notes](#pdfs-with-speaker-notes)), run
`python3 tools/sync_breach_deck_index.py`, run each tool's `--check` and
commit.
