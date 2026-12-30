# Session Calendar Automation

## How does the calendar page stay current?

The [Calendar page](https://csoh.org/calendar.html) is rendered **automatically from the CSOH Google Calendar**. Nobody edits the page; the organisers edit the calendar in Google, and the site catches up within six hours. In plain English:

1. **GitHub Actions** runs `tools/sync_calendar.py` on a schedule ([`update-calendar.yml`](../.github/workflows/update-calendar.yml), every 6 hours), whenever a maintainer presses "Run workflow", and on a push to `main` that changes the script or the workflow.
2. The script fetches the calendar's **public iCalendar feed**. iCalendar (`.ics`) is the plain-text format every calendar app speaks; Google publishes one for any calendar marked public, and it contains the weekly series as one entry plus a note for any week that was moved, cancelled or edited.
3. The script **expands the series** into the next twelve occurrences, up to six months out, applying the skipped weeks, the moved weeks and the cancellations the same way a calendar app would. It does this with the Python standard library alone, so the CI job installs nothing.
4. It **scrubs anything that must not be published**, in the title, the description and the location alike. The Zoom link is deliberately behind the mailing list, so a link to any meeting host (Zoom, Meet, Teams, Webex and the rest) becomes "(Zoom link via the CSOH mailing list)" whether it is written with `https://`, without it, or as an app link (`zoommtg:`). Description lines that look like dial-in details ("Meeting ID", "Passcode", "PW: 424242") or carry a number shaped like a meeting ID are dropped, a location holding any of those is replaced whole, and email addresses outside csoh.org are removed. Other links are kept and made clickable. An event's own URL field is linked only when it is an `http` or `https` address.
5. It **checks what it is about to write**. The page is merged with no human reading it, so every rendered card is tested for text that still looks like join details: a meeting host name, a `pwd=` parameter, a passcode or meeting ID label followed by digits, or a meeting-ID-shaped number outside a link. If any card fails, the run stops with an error and writes nothing. The error names the event's date and the kind of text, never the text, because the job log is public. Fix the calendar entry and the next run publishes it. A shortened link (bit.ly and the like) that leads to a join page cannot be recognised by its shape, so do not paste one into the calendar.
6. It writes the result as ordinary HTML cards between the two marker comments in `calendar.html`, grouped by month. Each card is titled by its date, with the time under it in Pacific first and Eastern alongside. The weekly series is the Friday Zoom session: its own name is left off its cards, since it would repeat on nearly every one, and each of its cards links to the mailing-list sign-up that sends the Zoom link (the page's "Get the Zoom link" button). A one-off, another series, or a week whose title was edited in Google keeps its name. The series is matched by name, so a "this and following events" edit, which splits it under a new UID, still counts as one series. If two differently named weekly series are ever on the calendar, the renderer can't tell which is the Zoom session, so every card keeps its name, none gets the link, and the run prints a warning. Nothing outside the markers is touched: the page's title, description and prose are hand-written.
7. If the page changed, a **second job** takes it with `--take` and opens a pull request. The job that read the feed holds no secret; the second one holds the key that can push, so it trusts nothing it is handed. It refuses a page that differs from its own outside the markers, or that holds an element, an attribute or a kind of link between them that the renderer never writes. If the only file in the diff is `calendar.html`, it is approved and merged automatically; anything else waits for a human.
8. The merge is a push to `main`, which runs the normal deploy to the three origins.

The page is static on purpose. A Google Calendar embed is an iframe from a third party, which the site's Content Security Policy forbids, and it would send every visitor to Google. Rendering in CI gives readers the same information as a page of the site, with no script and no tracker. Readers who want the live calendar in their own app use the subscribe links on the page, which point at the same feed.

## Running it by hand

```sh
python3 tools/sync_calendar.py --self-test     # prove the parser, the scrubber and --take
python3 tools/sync_calendar.py                 # fetch the live feed, rewrite calendar.html if it moved
python3 tools/sync_calendar.py --check         # exit 1 if calendar.html is stale, write nothing
python3 tools/sync_calendar.py --ics feed.ics  # render from a saved feed instead of the network
python3 tools/sync_calendar.py --now 2026-12-01T09:00:00-08:00   # reproduce a run from another instant
python3 tools/sync_calendar.py --limit 6       # render this many occurrences instead of LIMIT
python3 tools/sync_calendar.py --take page.html # take the cards from a calendar.html another job rendered
```

`--limit` changes one run only. The scheduled workflow passes no flags, so its next run renders `LIMIT` occurrences again. To change the number for good, edit `LIMIT` in the script.

`--check` is deliberately not a CI gate. The page goes stale every Friday on its own, with no commit to blame, so a gate on it would fail weekly for a reason nobody caused. Freshness comes from the scheduled workflow instead, the same arrangement as `sync_next_session.py`.

## What the self-test proves

The self-test is run in CI before every render (and by `lint.yml`, with the other tools' self-tests) and refuses a clean verdict unless every planted case is handled:

- a weekly series with one week removed by `EXDATE`;
- an instance moved to another day (`RECURRENCE-ID`), which renders once, at the new time, tagged "Rescheduled";
- an instance edited in place at the same time, which keeps its "Weekly" tag;
- a cancelled instance, which does not render;
- a monthly "first Tuesday" series bounded by `COUNT`;
- an all-day event, anchored to the date rather than to midnight Eastern;
- a one-off event whose description carries a Zoom join URL, a meeting ID, a passcode and an outside email address, none of which reach the page;
- join details in the other spellings a pasted invitation takes (a link with no scheme, a `zoommtg:` link, "ID:" and "PW:" lines, a bare meeting number), in the title, the description and the location, none of which reach the page; with controls that must be published as written (a public event link with a long numeric id, a talk title about passcodes, a street address, a location that only says "Zoom");
- an event URL field that is a `javascript:` or app-scheme address, which is not linked, and an `https` one, which is;
- a title that still looks like join details after scrubbing, which stops the run, leaves the page untouched and is reported by date and kind only;
- each card's icon tile showing its own day of the month;
- cards titled by their date, the weekly series' name left off, and every other name kept; with two weekly series planted, both keep their names;
- the Zoom sign-up link on every weekly card, moved and edited weeks included, and on no other card; a split series still linked throughout; with two weekly series planted, no card linked;
- stamping that is a no-op on the second run, a planted stale card that `--check` reports, and a page without markers that is refused;
- pages handed to `--take`: the renderer's own output is taken, and an edit outside the markers, a script, an event handler, a `javascript:` link, a join link, unclosed tags and a symbolic link are each refused.

## Changing what is rendered

| To change | Edit |
| --- | --- |
| Which calendar is read | `CALENDAR_ID` in `tools/sync_calendar.py`, and the subscribe links on `calendar.html` |
| How many occurrences, how far ahead | `LIMIT` and `HORIZON_DAYS` |
| The timezones shown | `SITE_TZ` (first) and `SECOND_TZ` |
| Which hosts count as private join links | `PRIVATE_HOSTS` and `PRIVATE_LINE_RE` |
| What stops a run as "still looks like join details" | `LEAK_SHAPES` |
| How often it runs | the `cron` line in `update-calendar.yml` |

The card markup reuses the site's existing `resource-grid`, `resource-card`, `resource-card-icon`, `article-date`, `card-action` and `tag` classes. The one addition is `resource-card-icon--date` in `style.css`, which sets the day of the month in the heading face; the tile's background is the same in both themes, so it has no dark-mode rule. The renderer writes each card's icon tile itself, showing the day of the month, rather than leaving it to `main.js`, which skips any card that already has one.
