# Backfill Zoom AI Companion Summaries

Bulk-imports CSOH meeting recaps into [`meetings.html`](../meetings.html) from Zoom's AI Companion meeting summaries. Each recap becomes a page, `meetings/YYYY-MM-DD.html`, and a card on `meetings.html`; the script hands each summary to [`add_meeting.py`](ADD_MEETING_README.md), which does the writing. Complementary to [`fetch_zoom_transcript.py`](fetch_zoom_transcript.py): that tool pulls VTT transcripts one at a time; this one pulls every AI-generated summary on the account in a single batch.

## When you'd use each

| Tool | Source | Content | Good for |
|---|---|---|---|
| `fetch_zoom_transcript.py` | Cloud recording VTT | Raw transcript (speakers + timestamps) | A specific meeting; when you want a rich recap summarized from the verbatim transcript |
| `backfill_zoom_summaries.py` | AI Companion `summary_content` | Zoom's own recap (overview + topic sections) | Bulk backfill across the full history, no per-meeting summarization step |

## This runs weekly in CI

You do not normally run this by hand.
[`.github/workflows/publish-recaps.yml`](../.github/workflows/publish-recaps.yml)
runs it every **Saturday at 15:00 UTC** (07:00 or 08:00 Pacific, depending on daylight saving), the morning after the
Friday session, and opens a PR with the new recaps plus everything downstream
of them: the meetings search index, topic-page links, the "From the Friday
sessions" blocks, counts, glossary usage lists, and per-recap OG cards (the
pictures shown when a recap is shared). The job that runs this script holds the
Zoom credentials and nothing that can push. A second job takes the files it wrote
(`rebuild_recaps.py --take`) and opens the PR.

The PR is **not** auto-merged, unlike the news one. Everything in the "Review
checklist" section below is why: the mechanical cleanup is automated, the
judgement is not. The PR body carries that checklist so it travels with the
work.

Each new recap also gets a source file, `meetings/src/YYYY-MM-DD.md`, and the
PR body links to it. That file is where a recap under review is edited: change
the headline, tags or text there and the page and everything generated from it
are rebuilt. See [REBUILD_RECAPS_README.md](REBUILD_RECAPS_README.md).

Three behaviours of this script that the workflow depends on, and that you should
preserve if you change it:

- **It publishes every unpublished Friday, not just the most recent one.** That
  makes a missed run self-healing, so the workflow needs no retry logic.
- **A date that has a source file is published from that file.** The workflow
  copies the source files of an open recap PR into the checkout before this
  script runs. For those dates the script skips the Zoom fetch and the tag
  inference and runs `add_meeting.py` on the file, so a reviewer's edits
  survive the next run. The chatter guard still reads the file.
  `--replace-existing` means "regenerate from Zoom" and reuses no source file.
- **Exit 2 means "published what it could".** Zoom's history contains at least
  one permanently-empty `summary_content` record (2024-09-13), so a completely
  healthy run still reports one failure and returns 2. The workflow treats 0 and
  2 as success and only fails on other codes. If you change this convention,
  change the workflow with it, or the job will start aborting after writing the
  recaps but before opening the PR.

Run it by hand with the Actions tab's "Run workflow" button after a missed week,
or locally as below when you want to iterate.

## Setup

Requires all the usual Zoom Server-to-Server OAuth credentials (`ZOOM_ACCOUNT_ID`, `ZOOM_CLIENT_ID`, `ZOOM_CLIENT_SECRET` in `.env`) **plus** the summary-specific scopes added to the app:

- `meeting:read:list_summaries:admin`
- `meeting:read:list_meetings:admin`
- `meeting:read:summary:admin`

See [FETCH_ZOOM_TRANSCRIPT_README.md](FETCH_ZOOM_TRANSCRIPT_README.md) for the full one-time Zoom app setup.

## Usage

```bash
# Dry run: list candidate dates + inferred tags, change nothing in the repo
python3 tools/backfill_zoom_summaries.py --dry-run

# Full backfill (skips dates already on the page)
python3 tools/backfill_zoom_summaries.py

# Just the newest N for a quick sample
python3 tools/backfill_zoom_summaries.py --limit 5

# Also replace dates already on the page (clobbers hand-authored content)
python3 tools/backfill_zoom_summaries.py --replace-existing

# Check tag inference and the chatter guard against their planted cases
# (no Zoom access needed)
python3 tools/backfill_zoom_summaries.py --self-test
```

### Flags

- `--dry-run`: print the plan and change nothing in the repo. It still signs in to Zoom, fetches each summary and stages it under `/tmp/csoh-backfill/` (see below).
- `--limit N` - process at most N dates (useful to preview quality on a small sample).
- `--replace-existing` - regenerate entries that are already on the page. Off by default to preserve hand-authored content.
- `--months-back N` - how far back to scan (default 60).
- `--target-hour H` / `--hour-slack MINS` - Pacific time target for the Friday filter (defaults: 7:00 PT, 90-minute slack).
- `--env-file PATH` - use a non-default `.env`.
- `--review-notes PATH` - write one Markdown bullet per published recap that the chatter guard flagged (see below). The file is rewritten on every run, empty when nothing was flagged. `publish-recaps.yml` puts its contents at the top of the PR body, after `rebuild_recaps.py --review-notes` has checked that every line has this exact form. If you change the form (`review_note()`), change that check with it.
- `--self-test`: run the planted cases and exit. They cover tag inference, the chatter guard, and the run plan (which dates are fetched and which are taken from a source file). Needs no credentials and contacts nothing.

## How it selects the summary per date

Zoom's AI Companion often produces multiple `summary_content` records for one Friday - if the host stopped and restarted the recording, each instance has its own summary. The script picks the **longest-duration** candidate per date. If that one has empty content (can happen for very short fragments), it falls back to the next-longest.

## What it does to `meetings.html`

For each selected date, the script:

1. Fetches the full summary content from Zoom (`summary_overview`, `summary_details`, formatted `summary_content` markdown).
2. Infers 1-4 topical tags by matching the overview + topic headings against the keywords in `TAG_RULES`, as whole words, for the existing tag vocabulary (AI, Supply Chain, Vulnerabilities, Conferences, Governance, Guest Speaker, Community, etc.).
3. Prepends `# CSOH YYYY-MM-DD` so `add_meeting.py` can parse it.
4. Runs `add_meeting.py --tag … --write-source` with each inferred tag, which also writes the recap's source file. (`--write-source` is left off in one case: `--replace-existing` regenerating a published recap that has no source file.)
5. Each new meeting lands in the list in date order. The year and tag filter buttons are built from the cards by `meetings.js` when the page loads, so a new tag gets its button without further work.

`add_meeting.py` writes more than `meetings.html`: the recap page, the pager links on the neighbouring recaps, `sitemap.xml`, `meetings-search-index.json`, `recaps.xml` and the "Latest recap" link on `sessions.html`. [ADD_MEETING_README.md](ADD_MEETING_README.md) has the full list.

## What gets stripped before publishing

Zoom's raw `summary_content` contains material that should never reach a public
page. `build_markdown()` removes three classes of it:

1. **The "Next steps" section and its per-attendee subsections.** Zoom emits
   `## Next steps` followed by one `### <FirstName>` block per attendee, each
   holding bullets that link to private `tasks.zoom.us` action-item URLs. These
   name individuals against to-dos and are meaningless to a reader. The heading
   strip alone cannot reach the subsections (its match stops at the first `###`),
   so `_strip_action_item_sections()` removes any subsection whose body contains
   a `tasks.zoom.us` link. That URL appears nowhere else in a summary, so it is a
   reliable key.
2. **Music and "AI gave up" subsections.** When the host screen-shares music or
   the room is quiet, Zoom's summarizer produces sections describing song lyrics
   or announcing that no substantive discussion occurred. `NOISE_TITLE_RE` and
   `NOISE_BODY_RE` match these by heading and body phrasing.
3. **The redundant `## Summary` divider.**

If a new flavor of noise shows up, add a phrase to the relevant regex rather than
editing the published HTML, so the fix applies to every future backfill.

## What gets flagged instead of stripped

Zoom sometimes narrates the call rather than the discussion: the host's
screen-share music, attendees who could not hear, a wrong microphone, who flew in
overnight, a reminder that the meeting is being recorded. This lands mostly in the
quick recap, which the strippers above never touch, and it shares sentences with
the real opening, so no rule can cut it without leaving half-sentences or an empty
recap that looks finished.

`chatter_findings()` matches these shapes with `CHATTER_RULES` and returns rule
labels. The recap still publishes; the run prints a `[review YYYY-MM-DD]` line, and
with `--review-notes` the date and labels go into a warning at the top of the
publish PR. The PR names labels only and never quotes Zoom's text. Rewrite a
flagged recap in its source file, `meetings/src/YYYY-MM-DD.md`, and let
[`rebuild_recaps.py`](REBUILD_RECAPS_README.md) render it.

Zoom's text is staged at `/tmp/csoh-backfill/csoh-YYYY-MM-DD.md` on its way to
`add_meeting.py`. That copy is the input before the email and roster guards, so
it is not the file to edit and it never leaves the machine. The script creates
that directory readable by you alone (mode 0700) and writes each file with mode
0600. If anything else is at that path (a symlink, a file, a directory owned by
another user) the run stops before staging anything: remove it and run again.

Keep the rules narrow. A recap about a music-streaming breach, audio deepfakes, an
AI project that writes song lyrics, or Session Manager recording is real content,
and `CHATTER_CASES` holds those as controls beside the planted chatter. Run
`--self-test` after any edit.

## Review checklist after a run

The strippers handle structure. These need a human:

- **Headline.** Without `--headline`, `add_meeting.py` uses the first topic
  heading, which is often generic ("Cloud Security Office Hours Meeting"). The
  page `<title>` budget truncates the headline at 52 characters at a word
  boundary, so write a short, specific one on the `Headline:` line of the
  source file.
- **Names.** Zoom's transcription mis-hears guest speakers and companies
  (observed: "Tumeric" for Tumeryk, "Rohit Velia" for Rohit Valia). Verify any
  guest speaker or vendor name against a public source before publishing.
- **Sensitive claims.** Summaries state contested things as fact. A recap that
  says a report "falsely accused" a company, or that an experiment "broke out and
  hacked" a service, is repeating an allegation. Reframe as allegation, note that
  claims are untested, and do not attribute critical opinions about a named
  company to a named community member.

## Caveats

- **AI transcription quirks.** Summaries are generated from Zoom's transcription, which occasionally mis-hears names (`Axi` → `XZ`, `Cisa` → `CISA`, `Psi Ops` → `Psy Ops`, etc.). Spot-check a few entries after a big backfill and apply targeted fixes with `sed` or an editor pass.
- **Tag inference is rule-based.** Simple keyword matching, not an LLM. Some meetings will land with only 1-2 tags where a richer set would fit. Edit by hand after the fact, or extend `TAG_RULES` in the script.
- **Keywords match whole words.** A substring test would fire short keywords inside unrelated words: "rsa" in "conversation" would tag Conferences, and "ai" in "said" would tag AI. A keyword also matches its plural, and a space or hyphen inside one matches any run of spaces or hyphens, or none ("def con" finds "DEF CON", "Def-Con" and "DEFCON"). Other inflections need their own entry ("welcomed", "patching"). Run `--self-test` after editing `TAG_RULES`; most of its controls are words that contain a keyword without being one.
- **Whole words are not the same as the right sense.** "sector" is not a Conferences keyword: it would stand for SecTor, but recaps use the word in "tech sector" and "cybersecurity sector". "RSA" is a keyword, because bare "RSA" is how the recaps usually name the conference, but it can mean the cipher (the 2024-11-22 recap). Check a Conferences tag before trusting it.
- **Date selection assumes ~7am PT Friday.** Meetings scheduled elsewhere (different time, different day, one-off sessions) won't match the filter. The meeting's Zoom topic also has to contain "Cloud Security Office Hours".
- **Scope of published content.** The script changes the repo only through `add_meeting.py`: the recap pages, `meetings.html` and the other files listed under "What it does to `meetings.html`", plus each recap's source file. It doesn't commit, doesn't push. Review with `git diff` and commit yourself.

## Requirements

- [Python version and how tools are run](README.md#running-the-tools)
- Python 3.13 or later when it publishes: `add_meeting.py` regenerates `recaps.xml` with the interpreter it is run under, and an older one writes each double quote in the feed's text as `&quot;`, which rewrites every feed item that holds one.
- Standard library only (`zoneinfo` does the US/Pacific conversion)
- An active Zoom Server-to-Server OAuth app with the three summary scopes listed above
