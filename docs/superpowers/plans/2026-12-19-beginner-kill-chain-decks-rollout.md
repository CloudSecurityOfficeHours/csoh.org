# Beginner kill chain decks: rollout notes

All 77 beginner pages under `breaches/beginner/` now have a plain-language
slide deck, written from that page alone, published view-only in the Drive
folder "CSOH beginner breach decks", and linked from the page, from its card
on `breach-timeline.html` and from its card on `breach-kill-chain-decks.html`.
The technical decks are unchanged and still linked beside them. The home
page's deck count includes the beginner decks.

The pilot (Uber) is described in
[the pilot notes](2026-12-19-beginner-kill-chain-decks-pilot-notes.md). What
the writers and reviewers found wrong on the beginner pages themselves is in
[the page findings](2026-12-19-beginner-kill-chain-decks-page-findings.md).

## How each deck was made

1. A writer agent wrote the outline from the beginner page, following the
   writer brief, and ran the outline gate (`--check` plus a fit check).
2. A fresh fact reviewer compared the outline with the page, line by line.
   The writer applied every Critical, Important and Minor finding as written.
3. The outline was committed alone, then built.
4. A publisher agent uploaded the build to the private staging folder, read
   every slide as Google renders it, held the deck if anything was cut off or
   wrong, and otherwise shared it view-only with anyone who has the link and
   moved it into the public folder.
5. `--record`, `--stamp`, the deck list sync and the home page count ran in
   one place, and each group of recorded decks was committed with them.

No deck was held at the render check.

## Measured cost

Per agent, as the agent tool reported it:

| Stage | Tokens | Time |
|---|---|---|
| Writer, one deck | 230k to 290k | 6 to 11 min |
| Fact review, one deck | 200k to 240k | 6 to 9 min |
| Publisher, four decks | 260k to 300k | 15 to 43 min |
| Final whole-branch review | about 230k | about 9 min |
| Fix wave and its re-review | about 275k | about 3 min |

Writing and review came to about 0.5M tokens a deck. Publishing in batches
of four cost about 70k a deck.

## Decisions taken without stopping

Shawn asked for the whole set to be built without prompts. These are the
calls made on his behalf, each with what it costs if it was wrong.

**Approval and publishing**

- The fact review and Google's render check replaced his approval of each
  deck. Decks went public in the beginner folder without a stop. If wrong:
  decks were public before he saw them; any can be unshared.
- One pull request is opened and never merged; nothing is pushed to main.
- Trashing Drive files still waits for him. The superseded first Uber upload
  (`10N32GUogVcDO2k3NpQjdsXYM4Y84SIR2qLV0jfaXX2o`) is still private in the
  staging folder.
- Publishing ran in batches of four decks per agent, up to eight agents at
  once. Recording, stamping and the deck list stayed in one place. If wrong:
  Slides quota errors, which the brief retries.
- Render checks read large slide thumbnails rather than a PDF export,
  because the Drive export arrives as one inline block too large to read.

**How the work ran**

- Tasks 3 to 8 ran in parallel worktrees and were cherry-picked back after
  review. Writing started on the whole backlog as soon as the outline gate
  existed, without waiting for the pilot to publish; what the pilot taught
  was applied to every outline before it was built.
- Writers wrote to a scratch folder; only fact-reviewed outlines entered
  `tools/decks/beginner/`, so a half-written outline never failed another
  task's `--check`.
- Fact-review fixes went back to the writer word for word. A second review
  ran only when a fix rewrote more than the named lines. Minor findings were
  applied too, since the fact review is each deck's only gate.

**What the gate checks**

- The reading level is measured on text the writer composes, not on labels,
  terms, figures or compare cells copied from the page: a deck cannot fix a
  hard word in the page's own figure. If wrong: a hard compare cell passes;
  the fact review still reads it.
- The page model asserts the ranges measured on the 77 pages (4 to 8 steps,
  3 to 8 legend entries, 5 to 7 defenses) and reports a page outside them
  rather than widening the range.
- Every detector has a planted case in the self-test.
- A step's why panel is always labelled "Why it worked". A page's "Why it
  failed" or "Why it was caught" reason stays in the notes, and the gate now
  refuses a why panel on such a step.

**What the decks say**

- The defenses slide uses the page's own heading ("How This Could Have Been
  Stopped" on 75 pages, "How to Limit the Damage" on the others).
- A page with more than 16 primary sources lists the 15 the story relies on
  most, and the last row links the beginner page for the rest. If wrong: a
  reader is one click from a dropped source.
- The "What happened" notes may quote the page's summary word for word,
  "this page" included; "this story" in its place is also accepted.
- The map's labels render at about 10 pt and 8 pt in Google's render. They
  are accepted: the map already fills the slide's height, the labels come
  from the page's own map, and the next slide gives every step in 18 pt
  text. If wrong: a room cannot read the labels; enlarging them means
  redrawing every page's map.
- The size levels let a long step slide put its words under the prose and
  the analogy beside the why. 11 of the first 18 decks needed it to stay at
  18 pt or more.

## Deferred, with the final review's verdict

The final whole-branch review found one issue to fix before merge (the home
page count left out the beginner decks) and three small ones (a wrong class
in DECKS_README, the why-label guard above, and two sentences on the deck
list page that named technical-only slides). All four are fixed. These stay
deferred:

- `--extract` always prints "How it could have been stopped" as the
  defenses heading; it should print the page's own heading. Next to fix.
- `_csoh_page_exists` checks the filesystem rather than `site_pages()`.
- Defense pairing compares lines within one label only, and tries every
  order (bounded by four defenses a slide).
- The level loop in the renderer tests `==` where `>=` is safer; no caller
  can trigger it today.
- A long prose column beside a map has no stacked fallback; the renderer
  raises rather than overflowing.
- Small cosmetic items: a duplicated gap constant, a stale comment in the
  renderer, an unused assignment, one naming inconsistency in
  `build_howto_decks.py`, and a few loose sentences on the deck list page.
- In the add-beginner-kill-chain skill (outside this repo), `gates.py`
  treats a crashed `--stale` run as clean. It should fail when the output
  has no summary line.
- `crosslink_pages.py` puts glossary links inside SVG `<text>` on
  `breach-timeline.html`. This predates this work.
