# Site Count Sync

Recomputes every number the site quotes about itself - resource totals, recap totals, breach totals, feed counts, glossary size - from the actual cards and files on disk, and rewrites them wherever they appear.

The site repeats the same counts in a lot of places, and each one goes stale when content is added. This script recomputes all of them, so nobody edits a count by hand.

## Quick Start

```bash
python3 tools/sync_counts.py            # apply fixes, print what changed
python3 tools/sync_counts.py --check    # exit 1 if anything is out of sync (no writes)
```

No workflow runs `--check`. It is a local check, not a CI gate. CI runs the fixer instead:

- [`update-counts.yml`](../.github/workflows/update-counts.yml) runs it on a weekly schedule, on manual dispatch, and on every push to `main` that touches a count source named in its `paths:` list. It commits the result to `main`.
- [`publish-recaps.yml`](../.github/workflows/publish-recaps.yml) runs it when there is a new recap to publish, so the pull request it opens carries the new meeting count. It goes through `tools/rebuild_recaps.py --downstream`, which runs the fixer as one of the steps that follow a new recap. The job that opens the pull request runs the fixer once more in its own checkout, because it does not take the Markdown docs or `tools/generate_og_images.py` from the job that fetched the recaps.
- [`rebuild-recaps.yml`](../.github/workflows/rebuild-recaps.yml) runs it the same way, through `tools/rebuild_recaps.py`, when a recap's source file under `meetings/src/` is pushed to the recap pull request's branch.

Two local tools run it too. `tools/submit_resource.py` runs the fixer after it adds a card. The local site editor (`tools/edit_site.py`) runs `--check` after a save and offers the fixer when it fails.

Typical output is one line of `key=value` pairs (every key in the table below), then `All counts already in sync.` when nothing moved. Run `--check` to see the live numbers. They change as soon as a card or a page is added, so this doc does not freeze them.

## Where the counts come from

Nothing is configured. Each number is derived from the thing it describes:

| Count | Source of truth |
|---|---|
| `resources` | Unique resource cards across the `resources-<category>.html` pages, deduped by URL. `resources.html` is a generated hub and holds no cards. |
| `meetings` | `meetings/*.html` files on disk |
| `breaches` | `breaches/*.html` files on disk. The beginner versions in `breaches/beginner/` are not counted |
| `howto_guides` | `howto/*.html` files on disk |
| `review_chains` | Per breach year review (`YEAR_REVIEWS`): distinct `breaches/` pages linked from that review's one chain table |
| `decks` | Entries in the four `tools/decks/**/published.json` records (how-to, breach, topic and beginner decks that are published; speaker decks on `presentations.html` are not counted) |
| `feeds` | Length of the `FEEDS` list in `update_news.py` |
| `glossary_terms` | `id="term-…"` anchors in `glossary.html` |
| `ctfs` / `conferences` | `.resource-card` entries on that directory page |
| `chat_links` | Distinct URLs the cards on `chat-resources.html` link to. A link shared twice counts once, and a card with no link is not counted |
| `long_form` | Root pages that are not utility pages and carry >= 1,500 words of body copy |
| `vendors` / `vendor_categories` | Distinct `<li><strong>` names and `<h2>` sections on `vendor-landscape.html` |
| `og_images` | `img/og/**/*.jpg` on disk |
| `resource_categories` | `resources-<category>.html` pages on disk, for the categories named in `CATEGORY_META` |
| `workflows` | `*.yml` files in `.github/workflows/` (the `*_README.md` docs there are not workflows) |
| `session_digests` | `what-practitioners-think-about-*.html` (the hub page is the index, not a digest) |
| `cards_per_category` | `.resource-card` entries on each category page (see note below) |
| `sitemap_urls` | `<loc>` entries in `sitemap.xml` |
| `news_banners` | `img/news-banners/*.jpg` (the `.webp` siblings are not counted twice) |
| `faq_pages` | Published pages carrying `"@type": "FAQPage"` |
| `author_card_pages` | Published pages carrying an "About the author" card |
| `schema_types` | Distinct schema.org `@type` values across the site |

`cards_per_category` counts each category page on its own and does not dedupe
site-wide. An entry filed under two categories is counted on both pages, so the
per-category totals sum to more than `resources`. Both figures are correct; they answer different questions.

A "published page" in this table is any page `site_pages()` in
[`site_pages.py`](site_pages.py) returns: every `.html` file in the repo outside
`tools/`, in whatever directory (`html_files()` in the script calls it).
The same set of pages is where markers and ItemLists are rewritten.

## What it rewrites

**1. Managed ItemLists.** The pages in `MANAGED` have a structured-data block regenerated from their own content:

- `resources.html`: the `CollectionPage` block. Its `mainEntity` list enumerates the category pages that exist, and its description carries the floored resource total.
- Each `resources-<category>.html` page: its `ItemList`, one entry per card in page order. This list is not deduped, so `numberOfItems` matches the cards the page shows.
- `cloud-security-reading-list.html`: its `ItemList`, one entry per reading-list card, deduped by URL.

`numberOfItems` follows in each case because it is computed, not typed.

**2. Every other ItemList on the site.** These are not regenerated, but the invariant `numberOfItems == number of enumerated ListItems` is enforced. A count can never claim more items than the list actually contains.

**3. `<!--count:...-->` prose markers**, in published HTML pages and in Markdown docs at the repo root and in `tools/`. A marker in a Markdown file anywhere else is not read. Wrap a number in a marker and it becomes self-maintaining:

```html
Access <!--count:resources_floor-->930+<!--/count--> curated resources.
```

The comment is invisible in rendered HTML and in GitHub-rendered Markdown, so a doc can use markers too. The exception is a fenced code block, which renders its contents verbatim and would show the marker to the reader. `check_readme_coverage.py --check` fails on a marker inside a fence; the example above is the one it exempts (`MARKER_EXAMPLES` in that script). A count that has to sit inside a fence belongs to `MD_PROSE_RULES` instead (see item 5).

The keys are the ones `display_values()` returns. Run `--check` to see the value each count holds today:

| Key | Renders as |
|---|---|
| `resources` / `resources_floor` | exact / `N+` floored to ten |
| `meetings` / `meetings_floor` | exact / `N+` floored to ten |
| `glossary_terms` / `glossary_terms_floor` | exact / `N+` floored to ten |
| `ctfs` / `ctfs_floor` | exact / `N+` floored to ten |
| `vendors` / `vendors_floor` | exact / `N+` floored to ten |
| `schema_types` / `schema_types_floor` | exact / `N+` floored to **five** |
| `long_form_floor` | `N+` floored to ten |
| `chat_links_floor` | `N+` floored to ten |
| `cat_<alias>` / `cat_<alias>_floor` | exact / `N+` floored to ten, for one resource category. The aliases are the values of `CATEGORY_ALIASES`: `ctf`, `labs`, `tools`, `certs`, `ai`, `jobs`, `news`, `github`. |
| `review_chains_<key>` | exact, for one breach year review. The keys are those of `YEAR_REVIEWS`, for example `review_chains_2026`. |
| `breaches`, `howto_guides`, `decks`, `feeds`, `conferences`, `vendor_categories`, `og_images`, `resource_categories`, `workflows`, `session_digests`, `sitemap_urls`, `news_banners`, `faq_pages`, `author_card_pages` | exact |

A marker whose key is not in `display_values()` is left as it is, so a misspelled key keeps its hand-typed number and `sync_counts.py` does not report it.

**When you write a count into a page or a doc, wrap it in a marker.** An unmarked number is one nobody will remember to update.

**4. Count phrases where a marker cannot go**: inside `<title>`, inside `content="..."` meta and Open Graph attributes, and inside JSON-LD, where an HTML comment would render as literal text or break the JSON. These are handled by a short list of deliberately narrow regexes (`HTML_PROSE_RULES`). Each one is pinned to the words around the number, so it can match only the sentence it was written for. `glossary.html` and `breach-lessons.html` have several each, because the title, the descriptions and (on the glossary) the search placeholder and the `visibleTerms` counter all quote the page's own size.

`HTML_PAGE_PROSE_RULES` holds the rules that are keyed by filename. Every `resources-<category>.html` page states its own card count in a description that is worded the same on all of them, so only the filename says which count applies.

Adding a new phrasing means adding a rule; the patterns are intentionally not generic.

**5. `llms.txt`** is plain text, so it gets regexes and not markers. Markdown docs get the same treatment through `MD_PROSE_RULES`, for the two places in a doc where a marker cannot go:

- inside a fenced code block, such as a directory tree, where the marker would render as literal text;
- inside a heading, where the marker would change the heading's anchor on GitHub. The `## News Sources (N feeds)` heading in [`UPDATE_NEWS_README.md`](UPDATE_NEWS_README.md) is owned this way.

Same discipline as the HTML rules: each pattern is anchored to the words around the number, never generic. A count in a fence or a heading that no rule matches is not maintained.

**6. OG-card text in `generate_og_images.py`.** Meetings, breaches and news sources use the exact count; resources and vendors use a floored `N+`. Glossary terms are left hand-written on purpose. `sync_counts.py` only edits the script; `update-counts.yml` notices that edit and re-renders the count-bearing cards (`index.html`, `resources.html`, `meetings.html`, `breach-lessons.html`, `news.html`, `rss.html`, `vendor-landscape.html`) rather than rebuilding every OG card. A new rule in `og_rules()` needs its page added to that `--pages` list, or the image keeps the old number while the script's text moves on.

## When to run it

- Locally, after adding a resource, meeting recap, breach page, glossary term or news feed, when you want your preview and your diff to show the new numbers. No CI gate checks counts on a pull request.
- Not for drift on `main`. `update-counts.yml` runs the fixer there, and its commit carries no CI-skip marker, so the corrected counts deploy.
- A count whose source is not in that workflow's `paths:` list is not corrected by the push that changed it. It is corrected by the next run that something else starts, and by the weekly run at the latest.

## See also

- [`SYNC_CHROME_README.md`](SYNC_CHROME_README.md) - the other site-wide stamper, for nav and footer rather than numbers
- [DEVELOPMENT.md → Adding a new page](../DEVELOPMENT.md#adding-a-new-page)
