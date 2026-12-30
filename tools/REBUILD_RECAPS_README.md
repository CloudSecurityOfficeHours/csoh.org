# Rebuild Recaps Tool

Rebuilds a meeting recap, and everything generated from it, from one Markdown file.

A recap's text is generated into many files: the recap page, its card on `meetings.html`, `recaps.xml`, `meetings-search-index.json`, the social card (the picture shown when the page is shared), and the "From the Friday sessions" blocks on topic pages. Editing those by hand leaves them disagreeing with each other. While a recap is under review, edit its source file and let this tool write the rest.

## Editing a recap in its pull request

The weekly publish workflow ([`publish-recaps.yml`](../.github/workflows/publish-recaps.yml)) writes one source file per new recap, `meetings/src/YYYY-MM-DD.md`, and the pull request body links to GitHub's editor for each one.

1. Open the "Edit the YYYY-MM-DD recap" link in the pull request.
2. Change the `Headline:` line, the `Tags:` line, the quick recap or any topic.
3. Commit the change to the `publish-meeting-recaps` branch.

[`rebuild-recaps.yml`](../.github/workflows/rebuild-recaps.yml) then runs this tool, redraws the recap's social card, and pushes one commit with the regenerated files. The pull request checks run again on that commit.

If the rebuild fails, the run's error names the file and the reason, and the branch is left as you pushed it. Fix the file and commit again. To repeat a run without a new commit, use the Actions tab: Rebuild Meeting Recaps, Run workflow, with the `publish-meeting-recaps` branch selected.

The file looks like this (the format is described in [ADD_MEETING_README.md](ADD_MEETING_README.md#the-source-file)):

```
# CSOH 2026-04-24

Headline: Short headline for the card and the page
Tags: AI, Supply Chain

## Quick recap

One paragraph.

## Topic heading one

One paragraph.
```

Rules for an edit:

- Keep the `# CSOH YYYY-MM-DD` title (with the date in the file's name), the `## Quick recap` heading with its text, and at least one topic. Without them the rebuild fails, names the file, and changes nothing.
- The page `<title>` keeps the first 52 characters of the headline, cut at a word boundary. The rebuild warns when a headline is longer.
- Each `##` heading is one topic and its text is one paragraph. To drop a topic, delete its heading and text.
- The first rebuild normalizes the file (one line per paragraph, email addresses removed), so the commit it pushes can touch the file you edited.

## Locally

```bash
python3 tools/rebuild_recaps.py              # every recap under review
python3 tools/rebuild_recaps.py 2026-12-25   # only the recaps named
python3 tools/rebuild_recaps.py --og         # also regenerate the social cards (needs Playwright)
```

Run it with Python 3.13 or later: `add_meeting.py` regenerates `recaps.xml` with the interpreter it is run under, and an older one rewrites unrelated feed items.

## Which recaps it rebuilds

A recap is under review while its page is absent from the base ref, `origin/main` unless `--base` names another. With no dates the tool rebuilds only those.

Once a recap has merged, its page is the text of record. It collects hand edits, topic links and recording links, and a rebuild from an old source file would undo them. So merged recaps are left alone, and their source files are deleted by `--prune`, which the weekly publish workflow runs whenever it publishes a recap. Until then a merged recap's source stays in `meetings/src/` and does nothing.

The tool reads the base ref as the checkout has it. If the ref does not exist the tool stops instead of treating every recap as unmerged, and if it is out of date a recap that merged since looks unmerged and is rebuilt from its source. Run `git fetch origin main` first.

Naming a date rebuilds that recap whether or not it has merged. Do that only for a recap you intend to re-render from its source.

## What it runs

For each source, `add_meeting.py <source> --write-source`, in date order. Every source is parsed first, so a rebuild either renders all of them or changes nothing. Then, once:

| Step | Why it runs here |
|---|---|
| `build_meetings_search_index.py` | The index is rebuilt from the rendered pages, and the two injectors score against it |
| `inject_meeting_topic_links.py --pages <recaps>` | A re-rendered page has lost its topic links |
| `inject_session_blocks.py` | A new headline or text changes the blocks on topic pages |
| `sync_counts.py` | Recap counts appear in prose, JSON-LD and card subtitles |
| `sync_glossary_usage.py` | The usage lists name pages by heading, and validate-html gates on them |
| `generate_meeting_og_images.py --pages <recaps>` | Only with `--og`: the card shows the headline |

## Modes used by the workflows

- `--downstream PAGE...` runs the table above without `add_meeting.py`. The publish workflow uses it after the backfill has written the pages.
- `--carry-over REF` copies the sources of unpublished recaps from another branch. The publish workflow starts from `main`; this brings in the sources from a pull request that is still open, so the backfill publishes the reviewer's text instead of fetching Zoom's again. It never overwrites a file already in the checkout.
- `--take DIR` copies in the recaps another job wrote, and prints the path of each new recap page. The publish workflow fetches from Zoom in one job and opens the pull request in another, which holds the key that can push. This is the check between them. The tool works out on its own checkout which paths a recap run may write: the pages git tracks, `recaps.xml`, `sitemap.xml`, `meetings-search-index.json`, `glossary-usage.json`, and the page, source file and social card of each date that has no recap yet. It reads those paths from `DIR` and nothing else. It refuses a symbolic link, an oversized file, or a file that is not UTF-8 text or a JPEG as its name says, and then writes nothing.
- `--review-notes FILE` prints the lines `backfill_zoom_summaries.py --review-notes` wrote, or fails when a line holds anything but a recap path and that script's own labels.
- `--prune` deletes the sources of recaps that have merged into the base ref.
- `--edit-links` prints one Markdown link per recap under review, built from the date alone, for the pull request body. `--repo OWNER/NAME` and `--branch NAME` set the repository and branch the links point at; the defaults are `$GITHUB_REPOSITORY` (or this repository when it is unset) and `publish-meeting-recaps`.
- `--list-pages` prints the page path of each recap under review.
- `--self-test` runs each mode against a throwaway repository with planted files. It needs git and touches nothing in this repo. Lint runs it.

A file in `meetings/src/` counts as a source only when its name is a real date followed by `.md`.

## Requirements

- [Python version and how tools are run](README.md#running-the-tools)
- Standard library only; git on the path
- `--og` needs Playwright and Chromium, as [GENERATE_MEETING_OG_IMAGES_README.md](GENERATE_MEETING_OG_IMAGES_README.md) describes
