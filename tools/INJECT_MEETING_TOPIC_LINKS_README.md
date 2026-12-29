# 🔗 Meeting → Topic Page Link Injector

Wraps the first occurrence of cloud-security topic keywords in each meeting recap with a link to the matching topic page (e.g. `disaster recovery` → `../backup-dr.html`).

It gives each recap a few links into the topic pages, so a reader can go from what a session discussed to the guide on that subject.

## How it works

For each `meetings/YYYY-MM-DD.html`:

1. Find the recap body, the `<article class="section meeting-page">` element. Nothing outside it (nav, footer and so on) is touched, and a page without that element is skipped.
2. Walk the `TOPIC_KEYWORDS` table in order. Each row names one topic page and the keywords that point to it, most specific first. An earlier row wins when two topics could claim the same text.
3. For each row, take the first keyword that has a usable match. A match is usable when it is a whole word (upper or lower case), it is not already inside an `<a>` element, and it is not inside an HTML tag.
4. Wrap that match in `<a href="../<topic>.html">…</a>`. The linked text keeps the capitalization the recap used.
5. Link each topic page once per meeting at most.
6. Give a meeting no more than `MAX_LINKS_PER_MEETING` topic links, counting the ones already on the page.

A keyword in `DENYLIST` is never linked. The list holds short generic tokens (`AWS`, `IAM`, `S3` and the like) that would match too much.

## Usage

```bash
# Dry run across every meeting: prints what would change, writes nothing
python3 tools/inject_meeting_topic_links.py --dry-run

# Apply across every meeting
python3 tools/inject_meeting_topic_links.py

# Apply to specific meetings
python3 tools/inject_meeting_topic_links.py --pages meetings/2026-05-08.html
```

The tool is idempotent: a second run over the same pages changes nothing. To confirm, run `--dry-run` after an apply. It should list no meeting.

[`rebuild_recaps.py`](REBUILD_RECAPS_README.md) runs the tool with `--pages`, in two workflows: `publish-recaps.yml` on each new recap page, and `rebuild-recaps.yml` on each recap it renders again after a reviewer edits its source file. For a recap you publish by hand with `add_meeting.py`, run it yourself. There is no `--check` gate for these links.

`--pages` with no file after it means every recap.

## Tuning

Edit the `TOPIC_KEYWORDS` list in the script to add new phrases or new topic pages. Earlier rows win when multiple topics match the same keyword. `MAX_LINKS_PER_MEETING` caps inserts per file. `DENYLIST` blocks specific tokens entirely.

## When to run

- After a batch of new meetings is added.
- After topic-page reorganization (e.g. you split or renamed a topic page).
- After updating `TOPIC_KEYWORDS` if you want previously-skipped meetings to get a second pass.
