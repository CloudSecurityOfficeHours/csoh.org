# Add Meeting Recap Tool

Publish a new CSOH meeting recap from a saved Apple Notes note.

Every recap on the site is written by this script, whoever starts it. The weekly publish workflow ([`publish-recaps.yml`](../.github/workflows/publish-recaps.yml)) runs it once per new session through [`backfill_zoom_summaries.py`](BACKFILL_ZOOM_SUMMARIES_README.md), with Zoom's summary as the note. [`rebuild_recaps.py`](REBUILD_RECAPS_README.md) runs it again when a reviewer edits a recap that is still in its pull request. This page covers the script itself and running it by hand.

## Quick Start

```bash
python3 tools/add_meeting.py path/to/note.html
```

The script:

1. Parses the note (HTML export from Apple Notes, or markdown/plain text).
2. Finds the meeting date in the `CSOH YYYY-MM-DD` title.
3. Writes a standalone per-meeting page, `meetings/YYYY-MM-DD.html`, using the newest existing meeting page as the template (so CSS/JS hash bumps and other cross-cutting tweaks carry through automatically).
4. Stamps the current nav, header buttons and footer onto the new page by calling `process()` in [`sync_chrome.py`](sync_chrome.py). The template page's nav may be out of date, and without this step every later recap would copy it. `sync_chrome.py --check` in `validate-html.yml` is the gate behind this step.
5. Adds the meeting's card to `meetings.html` in date order, newest first, or replaces the card if that date already has one. It then rebuilds the ItemList JSON-LD and refreshes the count copy on that page.
6. Patches the pager on both neighbouring recaps: the older one gets a "Newer meeting →" link to the new page, and the newer one, if there is one, gets an "← Older meeting" link back. A recap can therefore be added anywhere in the timeline, not only as the newest.
7. Adds a `<url>` entry to `sitemap.xml` if the page is not listed yet, and adds or replaces the page's record in `meetings-search-index.json`.
8. Fixes broken entities common in Apple Notes exports (`&quot` → `"`, `&amp` → `&`).
9. Regenerates `recaps.xml` (the recap RSS feed) by shelling out to [`generate_recaps_rss.py`](generate_recaps_rss.py), so the feed never lags the recap index. Best-effort: a feed that fails to rebuild prints a warning but does not fail the publish, since the recap page itself is already written by that point.
10. Points the "Latest recap" link on `sessions.html` at the newest recap on disk by shelling out to [`sync_latest_recap.py`](sync_latest_recap.py). It reads the newest date from `meetings/`, not the date being published, so replacing an older recap leaves the link alone. Best-effort like the feed; `validate-html.yml` runs the same tool with `--check`, so a link that failed to update fails the PR.

Re-running with the same date is idempotent - the existing page is replaced in place.

## Workflow from an Apple Notes note

1. **In Claude Code**, ask me to dump the note:
   ```
   Fetch the Apple Notes note "CSOH 2026-04-24" and save the raw HTML to /tmp/csoh-2026-04-24.html
   ```
   I'll use the Apple Notes MCP and write the result to a file.
2. **Run the tool**:
   ```bash
   python3 tools/add_meeting.py /tmp/csoh-2026-04-24.html
   ```
3. **Review the diff**, commit, push. Once the push is on `main`, housekeeping (`site-update-deploy.yml`) refreshes the `<lastmod>` dates in `sitemap.xml`.

If you don't have the MCP set up locally, you can also copy/paste the note contents into a plain text file and feed that to the script - see "Input formats" below.

## Input formats

The script accepts two formats and auto-detects:

### Apple Notes HTML export

Looks like this (raw output from the Apple Notes MCP `get_note_content` tool):

```html
<div><h1>CSOH 2026-04-24</h1></div>
<div><b><h2>Quick recap</h2></b></div>
<div>Meeting focused on X. Participants discussed Y and Z. …</div>
<div><b><h2>Topic heading one</h2></b></div>
<div>Body paragraph.</div>
<div><b><h2>Topic heading two</h2></b></div>
<div>Body paragraph.</div>
```

### Markdown / plain text

```markdown
# CSOH 2026-04-24

## Quick recap

Meeting focused on X. Participants discussed Y and Z. …

## Topic heading one

Body paragraph.

## Topic heading two

Body paragraph.
```

## Flags

- `--headline "Short headline"`: the short headline shown on the card and in the page's `<h2>`. The default is the first topic heading.
- `--tag "Foo"` - topical tag for the filter bar (repeatable). Example: `--tag AI --tag Conferences --tag "Supply Chain"`. A month tag (`YYYY-MM`) is always added automatically from the meeting date.
- `--write-source`: also write the recap to `meetings/src/YYYY-MM-DD.md`. That file is where a recap under review is edited; see [The source file](#the-source-file).
- `--meetings-file path/to/meetings.html`: accepted, but it has no effect. The script always reads and writes the `meetings.html` at the repo root, so do not rely on this flag to test against a copy.
- `--self-test`: runs the planted cases and exits. They cover the attendee-roster guard, the email scrub, the escaping for JSON-LD, backslashes in recap text, and the source file reading back as written. It needs no note path and publishes nothing.

### Tag conventions

Tags appear as filter buttons on `meetings.html`. Keep them short, Title Case, and reuse existing ones when possible so the filter bar stays tidy. Tags currently in use:

`AI`, `Anniversary`, `Community`, `Conferences`, `Education`, `GitHub Actions`, `Governance`, `Guest Speaker`, `Industry News`, `Insider Threats`, `Passwords`, `SBOM`, `Supply Chain`, `Vulnerabilities`.

Add new ones sparingly - each one creates a new filter button.

## The source file

With `--write-source` the script writes the recap it parsed to `meetings/src/YYYY-MM-DD.md`:

```
# CSOH 2026-04-24

Headline: Short headline for the card and the page
Tags: AI, Supply Chain

## Quick recap

One paragraph.

## Topic heading one

One paragraph.
```

The file is written after the cleanup in [What the script removes or escapes](#what-the-script-removes-or-escapes), so it holds the text the page holds. It is itself a valid note: run `add_meeting.py` on it and the page is rendered from it again.

Under the `Tags:` line the script also writes an HTML comment that repeats these rules for whoever opens the file. It is not recap text: everything under the `# CSOH` heading other than the `Headline:` and `Tags:` lines is ignored.

- `Headline:` and `Tags:` are read only from the lines under the `# CSOH` heading. The same words lower down are recap text.
- `--headline` and `--tag` on the command line win over the file. With neither, the headline is the first topic heading and the recap has no topical tags.
- An empty `Headline:` or `Tags:` line counts as absent.
- A note whose first line is a Markdown heading is read as Markdown even when its text mentions HTML tags.

The weekly publish workflow writes one for each new recap, and [`rebuild_recaps.py`](REBUILD_RECAPS_README.md) rebuilds a recap and everything downstream of it from an edited file. Markdown is not published (`tools/site-publish.filter` drops `*.md`).

## Expected structure

The note must contain:

- An `<h1>` (or `# ...`) with the exact pattern `CSOH YYYY-MM-DD` somewhere.
- An `<h2>` (or `## ...`) titled **Quick recap** followed by the recap paragraph.
- One or more `<h2>` subsections, each followed by a paragraph. In Markdown a topic heading can be `##` or `###`.

An empty `<h2>Summary</h2>` placeholder (as produced by some Apple Notes transcription tools) is ignored. A `Summary` section that has text is read as the quick recap when no `Quick recap` section came before it.

## What the script removes or escapes

Recap text comes from a transcript summary, so the script does not trust it:

- **Email addresses** are replaced with "one attendee" (Zoom shows some people by their address). Names in any script are covered. `@csoh.org` addresses are kept.
- **A participant roster** is dropped, with a warning. It is recognised after a horizontal rule (`--- **Attendees:** ...`, with a colon or a dash), as a bold label with a colon, as a bare capitalised `Attendees:` or `Participants:` at the start of a sentence when a list of names follows, and as a whole section headed `Attendees` or `Participants` whose body is a list of names. The label can also be `Attendee list`, `Participant list` or `In attendance`, and in each case it may carry a count such as `(14)`. The guard deletes the rest of the paragraph, so it is biased toward missing a roster: a lower-case "attendees:" in the middle of a sentence is prose and is left alone, and `Present:` is never treated as a roster. The comment above `ROSTER_RE` in the script is the full rule.
- **Markup characters** are escaped for HTML where the text is shown, and separately for JSON-LD through `tools/jsonld_safe.py`.
- **Backslashes** (a Windows path, a regular expression) are written as they stand.

`python3 tools/add_meeting.py --self-test` runs planted cases for each of these, with controls that must come through untouched, and publishes nothing.

## What doesn't happen automatically

The weekly publish workflow and the rebuild workflow ([`rebuild-recaps.yml`](../.github/workflows/rebuild-recaps.yml)) do the first four items below for the recaps they handle. They are listed here for a recap published by hand with this script alone.

- **OG card generation.** The new page is copied from the newest recap with the date swapped, so its `og:image` already names `img/og/meetings/YYYY-MM-DD.jpg`. That picture does not exist until it is drawn: run `python3 tools/generate_meeting_og_images.py --pages meetings/YYYY-MM-DD.html` to render the per-meeting 1200×630 card (the picture shown when the page is shared). See [GENERATE_MEETING_OG_IMAGES_README.md](GENERATE_MEETING_OG_IMAGES_README.md).
- **Topic-page link injection.** Optional pass to wrap cloud-security keywords in the recap body with links to topic pages (e.g. "disaster recovery" → `../backup-dr.html`). Run `python3 tools/inject_meeting_topic_links.py --pages meetings/YYYY-MM-DD.html`. See [INJECT_MEETING_TOPIC_LINKS_README.md](INJECT_MEETING_TOPIC_LINKS_README.md).
- **"From the Friday sessions" block refresh.** The reverse of the above: topic pages carry a block listing the most recent recaps that discussed that topic. Those lists are recency-ordered, so a new recap should displace the oldest entry on any topic it covers, and they go stale until refreshed. Run:

  ```bash
  python3 tools/build_meetings_search_index.py && python3 tools/inject_session_blocks.py
  ```

  **Why rebuild the index first.** `add_meeting.py` does insert a record for the new recap into `meetings-search-index.json`, so the injector will see it either way. The catch is that the record is built from the *parsed note*, while `build_meetings_search_index.py` rebuilds from the *rendered pages*. Any hand-edit you make to a recap page after publishing (and the review checklist in [BACKFILL_ZOOM_SUMMARIES_README.md](BACKFILL_ZOOM_SUMMARIES_README.md) tells you to make several: headline, mis-transcribed names, sensitive framing) leaves the index holding the pre-edit text. Since scoring runs against that text, a recap can be selected or skipped on wording you already removed. Rebuilding is fast and always safe, so just do it first. See [INJECT_SESSION_BLOCKS_README.md](INJECT_SESSION_BLOCKS_README.md).
- **Counts and glossary usage lists on other pages.** The number of recaps appears on other pages, and the glossary lists the pages that use each term. Run `python3 tools/sync_counts.py` and then `python3 tools/sync_glossary_usage.py`; `validate-html.yml` fails a pull request whose usage lists are out of date. One command runs this step and the two before it in the order they depend on each other: `python3 tools/rebuild_recaps.py --downstream meetings/YYYY-MM-DD.html`. See [REBUILD_RECAPS_README.md](REBUILD_RECAPS_README.md#what-it-runs).
- **Commits and pushes.** Stage and commit the changes yourself. The script never touches git. Affected files: `meetings/YYYY-MM-DD.html` (new), `meetings.html`, `meetings-search-index.json`, `recaps.xml`, `sitemap.xml`, `sessions.html`, the neighbouring meeting pages whose pagers were patched, and `meetings/src/YYYY-MM-DD.md` when `--write-source` was given. If you also ran the passes above, add the pages they touched.
- **Removing meetings.** To remove a stale meeting, delete `meetings/YYYY-MM-DD.html`, the matching card in `meetings.html`, the search-index record, and the sitemap entry. Fix the pager on neighboring meeting pages by hand. If it was the newest recap, run `python3 tools/sync_latest_recap.py` so `sessions.html` stops linking it.
- **Renaming/redating.** If you got the date wrong, delete the old page and re-run the tool with the corrected note.

## Requirements

- [Python version and how tools are run](README.md#running-the-tools)
- Python 3.13 or later for this script: it regenerates `recaps.xml` with the interpreter it is run under, and an older one writes each double quote in the feed's text as `&quot;`, which rewrites every feed item that holds one.
- Standard library only
- Run from the repo root or anywhere - the script resolves `meetings.html` relative to its own location.
