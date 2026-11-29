# Site Count Sync

Recomputes every number the site quotes about itself - resource totals, recap totals, breach totals, feed counts, glossary size - from the actual cards and files on disk, and rewrites them wherever they appear.

The site repeats the same counts in a lot of places, and every one of them drifts the moment content is added. This script makes drift impossible to ship.

## Quick Start

```bash
python3 tools/sync_counts.py            # apply fixes, print what changed
python3 tools/sync_counts.py --check    # exit 1 if anything is out of sync (no writes)
```

`--check` is what CI runs, via [`update-counts.yml`](../.github/workflows/update-counts.yml) every Monday at 07:30 UTC.

Typical output is one line of `key=value` pairs (every key in the table below), then `All counts already in sync.` when nothing moved. Run `--check` to see the live numbers. They change as soon as a card or a page is added, so this doc does not freeze them.

## Where the counts come from

Nothing is configured. Each number is derived from the thing it describes:

| Count | Source of truth |
|---|---|
| `resources` | Unique `.resource-card` entries on `resources.html`, deduped by URL |
| `meetings` | `meetings/*.html` files on disk |
| `breaches` | `breaches/*.html` files on disk |
| `review_chains` | Per breach year review (`YEAR_REVIEWS`): distinct `breaches/` pages linked from that review's one chain table |
| `decks` | Entries in the three `tools/decks/**/published.json` records (how-to, breach and topic decks that are published; speaker decks on `presentations.html` are not counted) |
| `feeds` | Length of the `FEEDS` list in `update_news.py` |
| `glossary_terms` | `id="term-…"` anchors in `glossary.html` |
| `ctfs` / `conferences` | `.resource-card` articles on that directory page |
| `long_form` | Root pages that are not utility pages and carry >= 1,500 words of body copy |
| `vendors` / `vendor_categories` | Distinct `<li><strong>` names and `<h2>` sections on `vendor-landscape.html` |
| `og_images` | `img/og/**/*.jpg` on disk |
| `resource_categories` | `<h2>` sections on `resources.html` |
| `workflows` | `*.yml` files in `.github/workflows/` (the `*_README.md` docs there are not workflows) |
| `session_digests` | `what-practitioners-think-about-*.html` (the hub page is the index, not a digest) |
| `cards_per_category` | `.resource-card` entries within each category section (see note below) |
| `sitemap_urls` | `<loc>` entries in `sitemap.xml` |
| `news_banners` | `img/news-banners/*.jpg` (the `.webp` siblings are not counted twice) |
| `faq_pages` | Published pages carrying `"@type": "FAQPage"` |
| `author_card_pages` | Published pages carrying an "About the author" card |
| `schema_types` | Distinct schema.org `@type` values across the site |

`cards_per_category` counts per section rather than deduping site-wide, so the
per-section totals sum to more than `resources`, because a number of entries
are filed under two categories. Both figures are correct; they answer different questions.

## What it rewrites

**1. Managed ItemLists on `resources.html`.** Both structured-data blocks are regenerated from the page's own cards: the standalone `ItemList` enumerates every unique resource in page order, and the `CollectionPage.mainEntity` list enumerates the category sections. `numberOfItems` follows automatically because it is computed, not typed.

**2. Every other ItemList on the site.** These are not regenerated, but the invariant `numberOfItems == number of enumerated ListItems` is enforced. A count can never claim more items than the list actually contains.

**3. `<!--count:...-->` prose markers**, in both HTML pages and Markdown docs. Wrap a number in a marker and it becomes self-maintaining:

```html
Access <!--count:resources_floor-->780+<!--/count--> curated resources.
```

The comment is invisible in rendered HTML *and* in GitHub-rendered Markdown, so `README.md` can use them too - **except inside a fenced code block**, which renders its contents verbatim and will display the marker to the reader. Counts in README.md's directory tree are handled by `MD_PROSE_RULES` instead (see item 4). Available keys:

| Key | Renders as | Example |
|---|---|---|
| `resources` / `resources_floor` | exact / `N+` floored to ten | `485` / `480+` |
| `meetings` / `meetings_floor` | exact / `N+` floored to ten | `107` / `100+` |
| `glossary_terms` / `glossary_terms_floor` | exact / `N+` floored to ten | `317` / `310+` |
| `ctfs` / `ctfs_floor` | exact / `N+` floored to ten | `52` / `50+` |
| `vendors_floor` / `vendor_categories` | `N+` floored to ten / exact | `300+` / `32` |
| `breaches` | exact | `45` |
| `review_chains_2026`, `review_chains_2025`, `review_chains_2024`,<br>`review_chains_2023`, `review_chains_2021_2022` | exact, per year review | `24` |
| `decks` | exact | `150` |
| `feeds` | exact | `62` |
| `conferences` | exact | `26` |
| `long_form_floor` | `N+`, floored to the nearest ten | `80+` |
| `og_images` | exact | `249` |
| `resource_categories` | exact | `6` |
| `workflows` | exact | `21` |
| `session_digests` | exact | `5` |
| `sitemap_urls` | exact | `265` |
| `news_banners` | exact | `58` |
| `faq_pages` | exact | `64` |
| `author_card_pages` | exact | `91` |
| `schema_types` / `schema_types_floor` | exact / `N+` floored to **five** | `39` / `35+` |
| `cat_ctf_floor`, `cat_labs_floor`, `cat_tools_floor`,<br>`cat_certs_floor`, `cat_ai_floor`, `cat_jobs_floor` | `N+` floored to ten, per resources.html category | `100+` |

**When you write a count into a page or a doc, wrap it in a marker.** An unmarked number is one nobody will remember to update.

**4. Count phrases where a marker cannot go** - inside `content="..."` meta/Open Graph attributes and inside JSON-LD, where an HTML comment would render as literal text or break the JSON. These are handled by a short list of deliberately narrow regexes (`HTML_PROSE_RULES`), each of which only ever matches a count already spelled as `<number>+ <phrase>`. `glossary.html` has the most of these, because its `<title>`, meta and Open Graph descriptions, and search placeholder all quote its own size; its `visibleTerms` counter is the one rule that matches a bare number, pinned to that single `<span>`. Adding a new phrasing means adding a rule; the patterns are intentionally not generic.

**5. `llms.txt`** - plain text, so regex rather than markers. Markdown docs get the same treatment via `MD_PROSE_RULES`, for counts that sit inside a fenced code block where a marker would render as literal text - README.md's directory tree is the case that forced this. Same discipline as the HTML rules: each pattern is anchored to the words around the number, never generic.

**6. OG-card text in `generate_og_images.py`.** Meetings, breaches and news sources use the exact count; resources and vendors use a floored `N+`. Glossary terms are left hand-written on purpose. `sync_counts.py` only edits the script; `update-counts.yml` notices that edit and re-renders the count-bearing cards (`index.html`, `resources.html`, `meetings.html`, `breach-lessons.html`, `news.html`, `rss.html`, `vendor-landscape.html`) rather than rebuilding every OG card. A new rule in `og_rules()` needs its page added to that `--pages` list, or the image keeps the old number while the script's text moves on.

## When to run it

- After adding a resource, meeting recap, breach page, glossary term, or news feed.
- Before opening a PR that adds content, so CI doesn't have to correct you.
- Never by hand for the weekly drift - `update-counts.yml` already does that, and its commit is deliberately **not** CI-skipped so the corrected counts actually deploy.

## See also

- [`SYNC_CHROME_README.md`](SYNC_CHROME_README.md) - the other site-wide stamper, for nav and footer rather than numbers
- [DEVELOPMENT.md → Adding a new page](../DEVELOPMENT.md#adding-a-new-page)
