# Beginner kill chain decks: Uber pilot notes

The Uber beginner deck is the first beginner deck published. It is in the
public "CSOH beginner breach decks" folder, linked from
`breaches/beginner/uber.html`, from its card on `breach-timeline.html` and
from its card on `breach-kill-chain-decks.html`.

## What was published

- Deck: Google Slides `1_8ajcek5M9fQq6XaKfgnbXlYRXO6pbGY48tisR30_cA`,
  "Uber 2022: beginner kill chain", 24 slides, shared view-only with anyone
  who has the link, in the folder `1D28tL4RpPVYrBHi4Oc2YVqqAQNRxVW0f`.
- The first upload, `10N32GUogVcDO2k3NpQjdsXYM4Y84SIR2qLV0jfaXX2o`, came
  before the map and question fixes below. It is still private in the
  staging folder and was never shared. Trashing it is the owner's call.
- `tools/decks/beginner/published.json` holds the Uber entry. `--record`
  run twice changed nothing the second time, and so did
  `sync_breach_deck_index.py`.

## What the pilot changed

Google's render of the first upload found two problems worth fixing before
the other decks:

1. **The map was too small.** It was drawn at about 4 x 4 in under its
   prose, so its labels were unreadable in a room. The beginner renderer now
   puts the prose in a 5.2 in column on the left and the map at full slide
   height on the right when the map is no wider than 1.4 times its height
   (commit 9124125f8). Uber's map is now 5.04 x 5.15 in, and 55 of the 57
   maps grow by 1.20 to 1.27 times. Kaseya and Log4Shell, whose maps are
   wide, keep the stacked layout.
2. **The two discussion questions ran together** as one paragraph, and so
   did the two answers. Outlines now keep a blank line between them, and the
   writing pipeline checks for it before each commit.

The second render confirmed both. The map's labels are still small (about
10 pt box names and 8 pt sub-labels), because they come from the page's own
map. The panel already fills the slide's height, and the next slide (the
route) carries every step in 18 pt text, so this is accepted. Enlarging the
labels would mean redrawing every page's map.

## Checks run

- Every deck tool's `--self-test` and `--check` (beginner 65 and 19 render
  cases, breach 93, topic 51, how-to 70), `sync_breach_deck_index.py
  --check`, `check_faq_jsonld_parity.py --check`, `check_csp.py`,
  `sync_beginner_links.py --check`, `register_kill_chain.py --check`,
  `check_readme_coverage.py --check`, `sync_chrome.py --check`,
  `sync_page_finder.py --check`, `sync_attack_maps.py --check`,
  `sync_breach_timeline_index.py --check`: all pass.
- `check_page.py uber`: 0 findings. Lychee on the beginner page: 142 OK, 0
  errors.
- The three pages rendered on localhost under production's
  Content-Security-Policy, with scripts on and off, in light and dark (12
  combinations). The deck line, the timeline strip (beginner PDF, editable
  copy, technical PDF), the slide preview, the deck list card and both folder
  buttons are visible, and nothing is refused by the policy. In the control,
  a beginner page with no deck reports its line missing.

## Cost and time

These figures are per agent, as the agent tool reports them:

| Stage | Tokens per deck | Time per deck |
|---|---|---|
| Writer (outline from the page) | 230k to 290k | 6 to 11 min |
| Fact review (fresh reviewer) | 200k to 240k | 6 to 9 min |
| Fix round (the writer, resumed) | about 15k more | under 30 s |
| Google render check (one deck, in full) | about 220k | about 7 min |

Writing and review come to about 0.5M tokens a deck, or roughly 38M for 77,
close to the 40M estimate. Publishing runs in batches of four decks per
agent, which spreads one agent's fixed cost across four decks.

Most fact reviews found at least one Critical or Important finding. Most were a hedge dropped on a slide ("Wiz says", "reportedly"),
an attribution stated as fact, or a description the page does not give.
The fix round cleared each one in a single pass.

## Page findings

The writers and the reviewers logged 481 notes on the beginner pages
themselves: wrong glossary targets, claims with no matching source, ATT&CK
IDs a step never describes, and wording a newcomer could misread. The decks
follow the pages as written. The full list is in
[the page findings](2026-12-19-beginner-kill-chain-decks-page-findings.md),
for a separate pass over the pages.

## Known limits, for the final review

- The renderer always labels a why panel "Why it worked", so a step whose
  page says "Why it failed" or "Why it was caught" keeps that reason in the
  notes only.
- Link text renders in Google's default blue. The closing slide's link
  shows `https://`, and a long source link is shortened to its host.
- Short text slides sit at the top and leave the lower part empty, and
  defense cards are a line taller than their text.
