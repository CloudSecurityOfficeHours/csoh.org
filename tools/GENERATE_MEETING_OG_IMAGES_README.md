# 🗓️ Meeting OG Card Generator

Generates per-meeting 1200×630 Open Graph cards for every `meetings/YYYY-MM-DD.html` and rewrites each page's `og:image` + `twitter:image` meta tags to point at its own card.

Sister tool to `generate_og_images.py` - same template (`tools/og/template.html`), same Playwright machinery - but driven by the meeting files on disk instead of a hand-curated `PAGES` list.

## Why

Without per-meeting cards, every recap would share the generic `banner.png` (on LinkedIn, Slack and Twitter, and to AI bots). With them, each meeting gets a date-stamped card with its topic teasers, which is much more clickable.

## How it works

For each `meetings/YYYY-MM-DD.html`:

1. Parse the date (from the filename).
2. Extract the topic summary from the `<h2><time>…</time> - …</h2>` line (falls back to the hero subhead).
3. HTML-decode the result so apostrophes and other entities render correctly.
4. Render the OG template with `title` = formatted date (e.g. "May 8, 2026"), `subtitle` = topic summary, `badge` = "Meeting Recap".
5. Save the JPG to `img/og/meetings/YYYY-MM-DD.jpg`.
6. Rewrite the meeting page's `og:image` and `twitter:image` meta tags to the absolute URL of the new card.

## Usage

```bash
# Generate cards for every meeting
python3 tools/generate_meeting_og_images.py

# Generate only specific meetings
python3 tools/generate_meeting_og_images.py --pages meetings/2026-05-08.html

# Regenerate JPGs but don't touch HTML meta tags
python3 tools/generate_meeting_og_images.py --skip-html
```

Requires Playwright + Chromium (`pip install playwright && playwright install chromium`). Idempotent - re-running on a meeting whose card already points at the per-meeting JPG produces no HTML diff.

`--pages` with no file after it means every recap, the same as leaving it out.

## After adding a new meeting

`tools/add_meeting.py` builds `meetings/YYYY-MM-DD.html` from the newest existing recap with the date swapped, so the new page's `og:image` and `twitter:image` already name `img/og/meetings/<new-date>.jpg`. That file does not exist until this tool renders it, and until then the recap's share image is a missing file. To render it:

```bash
python3 tools/generate_meeting_og_images.py --pages meetings/<new-date>.html
```

Then commit the new JPG, together with the page if the tool changed its meta tags.

## Where it runs

- `publish-recaps.yml` runs it for each new recap, and `rebuild-recaps.yml` for each recap it renders again after a reviewer edits the source file. Both pass `--pages`, and both report a failure without stopping, so a run can finish without the JPG.
- [`rebuild_recaps.py --og`](REBUILD_RECAPS_README.md) runs it locally, after the other steps.
- There is no `--check` gate here. `check_docs_consistency.py` reports a recap whose card is missing.
