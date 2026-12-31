# Reading List Staleness Check

Monthly health check on the third-party sources we recommend in [cloud-security-reading-list.html](../cloud-security-reading-list.html). For every URL in the newsletters, blogs, podcasts, and YouTube sections, the script discovers the site's RSS or Atom feed and reports the date of the newest entry. Anything older than the threshold (default 180 days) is flagged.

Stdlib-only, no LLM, no API keys. Pairs with `check-broken-links.yml` (which already runs lychee against every link on the site) - that workflow catches dead URLs; this one catches *quiet* sources that are still reachable but no longer publishing.

## Why

The reading list is hand-curated and opinionated - its whole pitch is "only what we'd actually re-recommend right now." Full content automation (auto-adding "trending" blogs or removing inactive ones) would defeat that. But a podcast going dark, or a newsletter author moving on, is information a human curator *wants* surfaced. This script does that, and stops there. **It never edits the reading list.**

## What it checks

Per URL inside `<section id="newsletters|blogs|podcasts|youtube">`:

1. **Fetch the page** with a browser-shaped User-Agent (a lot of CDNs 403 anything scriptier).
2. **Discover the feed**:
   - First, look in `<head>` for `<link rel="alternate" type="application/rss+xml|atom+xml">`. This catches the common case including YouTube channel pages (where the head advertises `/feeds/videos.xml?channel_id=…`).
   - If absent, probe common feed paths (`/feed/`, `/rss.xml`, `/atom.xml`, `/index.xml`, etc.) walking from the URL's own directory up to the site root. Each candidate must respond with content that starts with `<rss`, `<feed`, or `<rdf` to count.
3. **Parse the feed** with `xml.etree.ElementTree`, then take the newest `<pubDate>` / `<updated>` / `<published>` across all entries. Dates are parsed via `email.utils.parsedate_to_datetime` (RFC 822, what RSS uses) and `datetime.fromisoformat` (ISO 8601, what Atom uses) and normalized to UTC.
4. **Check again** when the page or feed could not be read for a reason that can clear by itself: an HTTP 5xx, 429, 408 or 425 answer, or a failed connection (DNS, a timeout, a connection closed early). Every source in that state is checked again after 30, then 90, then 180 seconds (`RECHECK_WAITS`), and the report records the last answer. An entry that took more than one attempt says how many. No round starts later than 9 minutes into the run (`RECHECK_DEADLINE`): the workflow stops the job at 15 minutes, and a stopped job posts no report. HTTP 403, 404 and 410 are the server's settled answer and are not checked again. A run takes under a minute when every source answers, and up to about ten when some have to be checked again.
5. **Read a YouTube channel's Videos page** when its feed still fails after step 4. YouTube's feed server can fail one channel's feed for longer than those rounds last while the channel's Videos page loads. That page lists the channel's uploads and words the age of each ("8 days ago", "3 months ago"), and the script takes the newest. It is the only page read: the Videos page states no dates, and a video's watch page, which does, is not served to every network (a hosted runner is answered HTTP 429, or a page with the video's details left out).
   - The page rounds an age down, so "3 months ago" covers every age from three months up to four. The entry is classified by the oldest date that wording allows, with a month counted as 31 days and a year as 366.
   - The entry's line in the report gives the wording, the most days it allows and what the feed answered. It prints no date, because the page gave none.
   - The feed also lists live streams and Shorts, which the Videos page does not. Both effects make an age read this way older than the feed's would be and never newer, so check a "stale" verdict reached this way by hand. At the default threshold "5 months ago" is listed as stale, because it allows up to 186 days.
   - The page counts only when it names the channel the feed is pinned to, in its canonical link or its data. It is requested in English (`?hl=en`), the language the wording is read in.
   - When the page gives no age the entry stays under "Unreachable or unparseable". The run log says what the page gave.
6. **Classify** the URL into one of:
   - **Stale**: feed parsed; newest entry older than `--max-age-days`
   - **No feed**: page loaded but no feed could be discovered
   - **Unreachable or unparseable**: page or feed returned an error on its last attempt (HTTP 4xx/5xx, DNS, decode failure), or the feed loaded and held no date that could be read. When an entry here failed in the way step 4 checks again, the heading carries a note saying that such a failure describes the moment of the request and not the source.
   - **Healthy**: feed parsed and newest entry within the threshold

The books, people, and papers sections are intentionally excluded - they're one-shot links with no feed to check.

### What comes from other people's sites

The pages on the list are ours to choose. The feed address in a page's `<head>` is chosen by that page, and the report is posted as a GitHub issue, so:

- A discovered feed address is used only when it is an `http`/`https` URL with a host. A `file:`, `ftp:` or other address is passed over (the next feed link, or the fallback probe, is used instead), and `fetch()` opens nothing but `http`/`https`, redirects included.
- A response body is read up to 50 MB.
- Every URL written into the report has the characters that could end a Markdown link or start new markup percent-encoded (`md_url`): whitespace, brackets, parentheses, quotes, backslash, backtick, pipe. A URL made of ordinary URL characters is written unchanged.
- Error text is written as a one-line code span (`md_code`), where a mention, a link or HTML is shown and not acted on.

## Usage

```bash
# Default: 180-day threshold, write report to stdout
python3 tools/check_reading_list_staleness.py

# Tighter threshold
python3 tools/check_reading_list_staleness.py --max-age-days 90

# Write to a file (what the workflow does)
python3 tools/check_reading_list_staleness.py --output staleness.md

# Gate CI on staleness (exit 1 if anything is stale)
python3 tools/check_reading_list_staleness.py --exit-on-stale

# Check the feed-address, check-again, channel-page and report rules against planted cases (contacts nothing)
python3 tools/check_reading_list_staleness.py --self-test
```

**Audit a different HTML file** (default `cloud-security-reading-list.html`):
```bash
python3 tools/check_reading_list_staleness.py --input some-other-page.html
```

Exit codes:

- `0` - script ran successfully
- `1` - only with `--exit-on-stale`: at least one feed is stale
- `2` - couldn't read the reading list HTML

## When to run

- **Locally**: any time you're considering an edit to the reading list, to see which entries are due for a refresh.
- **Automated**: `.github/workflows/check-reading-list-staleness.yml` runs it on the **1st of each month at 07:00 UTC**, on demand, and on a push to `main` that changes this script or the workflow. The workflow uploads the markdown report as an artifact and opens (or refreshes) a sticky GitHub issue labeled `reading-list-staleness` with the contents. "Sticky" means one issue that is rewritten in place, run after run. Close the issue when you've made your decisions. The next run opens a new one with that run's report, whether or not anything is flagged. If your decisions include an edit to this script, push the edit before you close the issue: that push starts a run, and a run that finds no open issue opens a new one.

## Known limitations

- **Bot-protected sites** (Cloudflare 403, Datadog labs, etc.) come back as "unreachable" no matter what User-Agent the script uses. A headless browser would fix it but is overkill for a monthly report. If the site's *feed* endpoint is open even when the page isn't, add it to `FEED_OVERRIDES` (below) - the override reads the feed directly and skips the blocked page fetch.
- **Sites with non-standard feed URLs** that don't advertise the feed in `<head>` (`wiz.io/blog` → `/feed/rss.xml`, for example) come back as "no feed discovered." The fix for a recurring offender is `FEED_OVERRIDES` - a small per-URL `{page: feed}` map at the top of the script - not more discovery heuristics. Keys must match the href exactly as it appears in the reading list; verify the feed returns parseable, dated entries before adding it. The map at the top of the script is the list of overrides, and each entry's comment says why it is there.
- **A page that advertises the wrong feed** passes this check for as long as that other feed publishes. A podcast page on a news site can name the site's news feed in its `<head>` (therecord.media/podcast does), so the show could stop and the card would still read as healthy. When a card is one show or one blog on a larger site, check that the feed in the report is that show's own, and pin it in `FEED_OVERRIDES` if it is not.
- **YouTube** feeds are limited to the most recent 15 videos - fine for staleness, but you can't infer overall posting volume from them.
- **YouTube's feed endpoint** (`/feeds/videos.xml`) can answer a share of its requests with HTTP 503 for minutes or hours while the channel pages load normally. The same feed then reads on one request and fails on the next. Checking again (step 4 above) covers a short spell, and in a long one the age of the newest upload is read from the channel's Videos page (step 5). A channel is listed as unreachable with `HTTP 503` and its attempt count only when that page gave no age either, which is not a sign that it stopped publishing: run the workflow again later.
- The default 180-day threshold is generous on purpose. Annual conference channels (fwd:cloudsec, DEF CON) will trip it once a year between events; that's a feature, not a bug.

## Requirements

- [Python version and how tools are run](README.md#running-the-tools)
- Standard library only
- Run from the repo root.
