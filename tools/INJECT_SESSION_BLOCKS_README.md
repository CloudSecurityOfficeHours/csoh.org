# From the Friday sessions: topic page blocks

Stamps a "From the Friday sessions" block onto topic pages, listing the most
recent meeting recaps where the community discussed that topic.

## Why

A search visitor landing on `vulnerability-management.html` finds a reference
article and leaves. What CSOH has that no reference article has is 100+ recaps of
practitioners arguing about that same topic on a live call. This block turns a
static page into evidence that a community is still working the problem, and
gives the reader a reason to show up on Friday.

It is the mirror image of [`inject_meeting_topic_links.py`](INJECT_MEETING_TOPIC_LINKS_README.md),
which links **out of** a recap **into** a topic page. This one links **out of** a
topic page **into** recaps. Running both creates the loop.

## How it works

1. Display copy (date, headline, summary) is parsed from the curated cards in
   `meetings.html`, so the blurb a reader sees matches the recap index.
2. Scoring text is the full lowercased recap body from
   `meetings-search-index.json`.
3. For each topic page in `TOPIC_KEYWORDS`, every recap is scored by counting
   keyword occurrences. A recap needs `MIN_SCORE` (2) hits to count, which keeps
   out recaps that mention a term once in passing.
4. Recaps listed in `INELIGIBLE` are dropped here regardless of score. See
   *Ineligible recaps* below.
5. Each surviving recap gets a blurb. See *What the blurb says* below.
6. The `MAX_RECAPS` (4) most recent qualifying recaps are rendered.
7. A page with fewer than 2 qualifying recaps gets no block, and a block it
   already carries is removed. A block with one weak entry is worse than no
   block, and a stale one keeps showing entries the current rules reject.

## What the blurb says

The curated card summary in `meetings.html` describes the **whole meeting**. On a
page about one topic that is frequently filler: a session that spent forty minutes
debriefing Black Hat can have a summary that opens with small talk. The recap
*selection* is right, but the display copy would be off-topic, under a heading
promising the community worked the topic through.

So the blurb is chosen in this order:

1. The card summary, if it already names the topic.
2. Otherwise a passage quoted from the recap page's own `<h3>`/`<p>` sections -
   the highest-scoring section body, trimmed to whole sentences near
   `EXCERPT_CHARS` (280), **starting at the first sentence that names the topic**.
   Anchoring on the keyword rather than the paragraph's opening is what makes
   "the copy we display mentions the topic" true rather than merely likely.
3. If no section names the topic at all, the recap is **dropped from this page**.
   It came up in scattered asides, which is not what the heading claims.

Details worth keeping:

- Sections are ranked on their **body** text alone. A section matching only in
  its heading has no sentence to quote, and the heading is never displayed.
- **Meetup logistics are never quoted.** Sentences containing a `LOGISTICS`
  phrase ("breakfast", "planned to attend", "booth crawl", ...) are dropped
  before a section is scored or excerpted, and a card summary containing one
  is not used as-is. Venue names appear in "who's going, where's breakfast" at
  least as often as in a debrief, so without this `conferences.html` would
  invite readers to a Black Hat breakfast weeks after it happened. Add a phrase
  there rather than narrowing a page's keywords.
- **Small talk is never quoted either.** `ASIDES` ("casual conversation",
  "humorous anecdote", "personal updates", ...) is dropped the same way. A recap
  that opens "The meeting began with casual conversation about Thanksgiving ...
  before transitioning into ... network security solutions" names the topic in
  the same sentence as the holiday; quoting it puts the holiday under the
  heading.
- **A job title is not a topic.** A keyword followed by a word in `ROLE_NOUNS`
  ("a network security engineer", "data security roles") is not counted, in
  the whole-recap score or in a passage. It says who was on the call, not what
  the call discussed.
- **Naming a cloud is not discussing its security.** A hit on a name in
  `PLATFORM_NAMES` ("gcp", "google cloud", "azure") counts only in a sentence
  that also matches `SECURITY_CONTEXT` (security, governance, IAM, encryption,
  attack, breach, and so on). "Saubhagya is using GCP" and "the site runs on
  Azure, GCP, and AWS" name the cloud, not its security, and the provider pages'
  heading promises the second.
- **Keywords match whole words.** A keyword never matches inside a longer word,
  and a short single-word keyword (five characters or fewer, such as "eks",
  "aks", "gcp", "entra") also needs a word end, allowing a plural. So "eks" does
  not match "weeks", "aks" does not match "breaks", and "entra" does not match
  "central". Longer keywords keep their suffixes open, so "red team" still
  matches "red teaming".
- Anchors are unwrapped from quoted passages. A recap's links are written for a
  page one directory down (`../glossary.html`) and are auto-inserted, so a
  paragraph pulled onto `incident-response.html` could easily contain a link
  back to `incident-response.html`. Unwrapping sidesteps both.

## Ineligible recaps

`INELIGIBLE` maps a recap date to why it may never be echoed onto a topic page.

The recap page itself stays exactly where it is. The archive is an accurate
record of what was said on the call, and the archive is not the problem: what is
wrong is auto-promoting a recap onto a technical reference page under a heading
saying the community worked *this topic* through, where a reader reads it as
CSOH's position. `docs/EDITORIAL_STANDARDS.md` §3 puts party politics off-topic
"including when they arrive indirectly through an auto-surfaced session recap."

Scoring cannot catch these. A session that spent its first ten minutes on an
election and its next hour on incident response scores high on "incident
response" precisely because the technical half was real.

Filtering happens in `pick()`, not at load time, so an ineligible recap still
counts toward the "browse all N recaps" total in the block's footer.

## Usage

```bash
# Report what would change, write nothing
python3 tools/inject_session_blocks.py --dry-run

# Apply to every topic page in the map
python3 tools/inject_session_blocks.py

# Limit to specific pages
python3 tools/inject_session_blocks.py --pages iam.html kubernetes.html
```

`--pages` with no page after it means every topic page.

Idempotent. The block is delimited by `<!-- SESSION_BLOCK_START -->` and
`<!-- SESSION_BLOCK_END -->` and replaced whole on every run, so re-running after
new meetings land just refreshes the list. Placement is before the
`<aside class="author-card">` if the page has one, else before `</main>`.

## When to run

- After adding meeting recaps (the lists are recency-ordered, so they go stale).
- After adding a new topic page, once you add it to `TOPIC_KEYWORDS`.

The recap workflows run it for you. [`rebuild_recaps.py`](REBUILD_RECAPS_README.md)
calls it in the weekly `publish-recaps.yml`, and in `rebuild-recaps.yml` when a
reviewer edits a recap that is still in its pull request. Both rebuild
`meetings-search-index.json` first, because scoring reads it.

`add_meeting.py` does not call it. After publishing a recap by hand, rebuild
the index and then run this tool:

```bash
python3 tools/build_meetings_search_index.py
python3 tools/inject_session_blocks.py
```

There is no `--check` gate for these blocks.

## Tuning

Edit `TOPIC_KEYWORDS`. Two failure modes to watch:

- **Keywords too specific: the page gets skipped.** The map shares many
  phrases with the table in `inject_meeting_topic_links.py`, which is tuned for
  prose linking, and those phrases are often narrower than how people actually
  talk on a call. "azure sentinel" and "okta" match zero recaps; "azure"
  matches plenty. Check real frequency before assuming a topic has no coverage.
- **Keywords too generic: junk matches.** Avoid bare tokens that appear in nearly
  every session. A bare cloud name belongs in `PLATFORM_NAMES` so it counts only
  beside a security subject. A keyword of six characters or more still matches a
  longer word that starts with it ("stride" matches "strides").

Pages currently skipped for thin coverage are listed in the run output. That is
working as intended, not a bug to fix by loosening keywords until something
matches.

## Note on escaping

Display fields are lifted verbatim out of `meetings.html`, and quoted passages
out of the recap pages under `meetings/`. Both are already HTML-escaped. They
interpolate raw by design. Escaping them again renders entities as literal text
(`CISA&#x27;s`).
