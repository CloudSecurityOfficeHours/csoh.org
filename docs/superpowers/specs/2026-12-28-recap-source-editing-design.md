# Recap source editing: design

## Intent

A reviewer of the weekly recap pull request can change a recap's headline,
tags, quick recap and topics in one small file, in the browser, and every
generated copy follows.

The recap text is generated into about nine files (the recap page, its card
on meetings.html, recaps.xml, the meetings search index, the social card,
the session blocks on topic pages). The pull request tells the reviewer to
edit "the staged markdown", which exists only on the CI runner.

## Goals

- One file per recap under review: `meetings/src/YYYY-MM-DD.md`.
- The pull request body links straight to GitHub's editor for that file.
- Saving the file rebuilds every generated copy and pushes one commit to the
  pull request branch.
- An edited file survives the next Saturday run while the pull request is
  open.
- The same file and one command work locally.

## Non-goals

- Editing a recap that has merged. Its page is the truth from then on.
- Reconstructing a source file from a published page.
- Changing how Zoom text is cleaned, tagged or flagged.

## Anti-goals

- A source file that holds text the page would not. Email addresses and
  attendee rosters are scrubbed before the file is written.
- A source file left on `main` after its recap merged. A later rebuild from
  it would undo hand edits made to the page.
- Zoom text in the pull request body.

## Approaches

1. **Source file in the pull request, rebuilt by a workflow on save.**
   Chosen: it is the only one that works from a browser or a phone.
2. **Local only.** The same source file, rebuilt by a command on a Mac. Less
   to maintain, but no fix away from the desk. Approach 1 includes it.
3. **A command typed as a pull request comment.** Dropped: a multi-paragraph
   summary does not fit a comment, and a comment trigger runs on input from
   anyone who can comment.

## Design

**Source file.** `add_meeting.py --write-source` writes the parsed, scrubbed
recap to `meetings/src/<date>.md`:

```
# CSOH 2026-12-25

Headline: Holiday Music Meeting Discussion
Tags: Community, AI

## Quick recap

...

## Topic heading

...
```

`Headline:` and `Tags:` are read from the lines under the title heading.
`--headline` and `--tag` on the command line win over the file. Markdown is
not published (`site-publish.filter` drops `*.md`).

**Rebuild tool.** `tools/rebuild_recaps.py` owns the source files:

- no arguments: for each source whose recap page is not on `origin/main`,
  run `add_meeting.py --write-source`, then the downstream chain (meetings
  search index, topic links, session blocks, counts, glossary usage);
- `--downstream PAGE...`: the chain alone, for the publish workflow;
- `--og`: also regenerate the social cards;
- `--carry-over REF`: copy sources for unpublished recaps from another
  branch;
- `--prune`: delete sources whose recap page is on `origin/main`;
- `--edit-links`: print one Markdown link per source under review;
- `--self-test`.

**Publish workflow.** `publish-recaps.yml` carries sources over from an open
pull request branch before the backfill; the backfill reuses a carried
source instead of fetching that date from Zoom; the five downstream steps
become one call to the rebuild tool; merged sources are pruned when the run
has a new recap; the pull request body opens with the edit links.

**Rebuild workflow.** `rebuild-recaps.yml` runs on a push to
`publish-meeting-recaps` that touches `meetings/src/*.md`. It rebuilds,
regenerates the social cards, and pushes one commit with the csoh-ci App
token so the pull request checks run again. It skips pushes made by the App,
and shares the publish workflow's concurrency group so the two never write
the branch at once.

## Builder's calls

- The source is written by `add_meeting.py` after scrubbing, not by the
  backfill before it.
- "Under review" means the recap page is absent from `origin/main`.
- A parse error in an edited source fails the rebuild run with an error
  annotation on the file. Nothing is pushed.
- The loop guard reads `github.actor`. If it ever fails to match, the cost
  is one extra run that changes nothing.
