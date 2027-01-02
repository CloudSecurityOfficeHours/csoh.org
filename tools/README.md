# The tools

Every script in this directory, and the two kept at the repo root, with one line on what each does. A script with a `_README.md` beside it has long-form notes there. The rest are documented by the docstring at the top of the file.

`tools/check_readme_coverage.py` fails a pull request when a script is missing from this page, or from the copy of these tables in [README.md](../README.md#the-tools-directory).

## Running the tools

- **From the repo root.** Run a tool as `python3 tools/<name>.py`. Two scripts live at the root itself: `python3 update_news.py` and `python3 update_sri.py`.
- **Python 3.11 or later.** That is the version `pyproject.toml` targets (`target-version = "py311"`), and the linter checks every script against it. The tools that write the recap feed, `add_meeting.py` and `generate_recaps_rss.py`, need 3.13 or later: an older interpreter writes each double quote in `recaps.xml` as `&quot;`, which rewrites feed items nobody edited.
- **Standard library first.** Most tools need nothing installed. The exceptions name what they need in their docstring: the screenshot and image tools need Playwright and Pillow, and the slide deck renderers need python-pptx.
- **Tools import each other by bare module name**, for example `from sync_counts import canonical_counts`. That works because Python puts the directory of the script it was asked to run on its import path. So run a tool as a file, as above, and put a shared helper in `tools/` beside the scripts that use it. To import a tool from a Python prompt or a scratch script, add `tools/` to `sys.path` first.
- **Some files are imported, not run.** `site_pages.py`, `jsonld_safe.py`, `commit_markers.py`, `local_server.py`, `glossary_terms.py`, `card_finder.py`, `deck_notes.py`, `breach_industries.py`, `kill_chain_facets.py` and the `*_deck_render.py` files hold shared code. Started on their own they do nothing, print their usage, or run their self-test. `site_pages.py` is the exception: it prints the list of pages.

## What a run changes

| How it is run | What it does to your files |
|---|---|
| `--check` | Reads only. Exits with a non-zero code when it finds a problem. This is the mode the CI gates use. |
| `--self-test` | Reads only. Runs the tool's planted cases, to prove its checks can fail. |
| `--fix` (`check_docs_consistency.py`, `check_faq_jsonld_parity.py`, `register_kill_chain.py`) | Writes the corrections the tool can derive. |
| No flag, on a generator (`sync_*`, `stamp_*`, `crosslink_*`, `inject_*`, `generate_*`, `build_search_index.py`, `update_*`) | Writes. A generator rewrites the part of each page it owns. |
| No flag, on a `check_*` gate | Reads the site and prints a report. The audits `check_pagespeed.py` and `run_seo_audit.py` also write a scorecard row. |

Three habits keep generators safe:

- **Run a generator twice.** The second run is the only one that reads the first run's output, and it must change nothing. A generator that keeps changing files on each run has a bug.
- **Look at `git status` afterwards.** Some generators touch every page. `crosslink_pages.py` with no arguments rewrites the glossary links on every target page, and `update_sri.py` re-stamps every page that loads a shared asset. Keep the files you meant to change.
- **Leave the pipeline's files to the pipeline.** A pull request should not carry a regenerated `search-index.json`, `meetings-search-index.json`, sitemap dates, or SRI stamps on pages you did not edit. The deploy and the housekeeping workflow rebuild all of them on `main`.

Some tools fetch from the network when they run, among them `check_all_site_urls.py` (unless `--no-resolve` is given), `normalize_urls.py`, `vet_new_resources.py`, `update_news.py`, `sync_calendar.py`, `check_pagespeed.py`, `check_edge_headers.py` and the Zoom tools. Their docstrings say what they contact.

## Every script

### Content ingest (interactive or credentialed)

| Script | What it does | Docs |
|---|---|---|
| `submit_resource.py` | Interactive resource submission: validates the URL, adds the card, commits on a new branch, and offers to push and print the link that opens the pull request | [README](SUBMIT_RESOURCE_README.md) |
| `submit_news_source.py` | Interactive news-source (RSS/Atom feed) submission | [README](SUBMIT_NEWS_SOURCE_README.md) |
| `submit_ctf.py` | Interactive cloud-CTF submission for `ctfs.html` | [README](SUBMIT_CTF_README.md) |
| `add_meeting.py` | Publish a new meeting recap (page + `meetings.html` entry + feeds) | [README](ADD_MEETING_README.md) |
| `edit_site.py` | A local editor for the site's words. Serves a worktree of the site on 127.0.0.1 with an Edit button: click text in the browser, change it, and save it into the page file. Saved edits collect locally, the repo's gates run after each save, and Push opens one pull request for all of them. Its code is in `tools/site_editor/` | [README](EDIT_SITE_README.md) |
| `fetch_zoom_transcript.py` | Pull a VTT transcript from a Zoom cloud recording (Server-to-Server OAuth) | [README](FETCH_ZOOM_TRANSCRIPT_README.md) |
| `backfill_zoom_summaries.py` | Bulk-import every Zoom AI Companion summary on the account | [README](BACKFILL_ZOOM_SUMMARIES_README.md) |
| `rebuild_recaps.py` | Rebuilds a recap under review, and everything generated from it, from its source file `meetings/src/YYYY-MM-DD.md`; also carries sources between runs of the publish workflow and prunes the sources of merged recaps | [README](REBUILD_RECAPS_README.md) |
| `vet_new_resources.py` | Run by `update-resources.yml` after the model has added cards and before the pull request is opened: drops each new card on the `resources-<category>.html` pages whose link is not a public web address, matches `removed_resources.json`, or does not answer with a 2xx status. It never removes a card that was already on the page | docstring |
| `resource_issue_to_card.py` | Run by `resource-suggestion-pr.yml` when someone submits the Resource Suggestion issue form: reads the form's answers, and either adds one card to the matching `resources-<category>.html` page or declines with a reason (a form not laid out as GitHub writes it, category "Not sure", a link that is not a public web address, already listed, on `removed_resources.json`, blocked by `check_url_safety.py`, or not answering with a 2xx status). Every field is escaped. From the submitter, the pull request text it writes carries the cleaned name, the link and their login, and the name is left out of the title when GitHub would act on it there | docstring |

### Generators that stamp pages (run after content changes)

| Script | What it does | Docs |
|---|---|---|
| `sync_chrome.py` | Stamps one canonical nav, header buttons and footer onto every page. `--check` is a gate in CI | [README](SYNC_CHROME_README.md) |
| `sync_counts.py` | Recomputes every count on the site (JSON-LD `numberOfItems`, count markers, OG subtitles) from the real cards. `--check` reports drift and writes nothing; no workflow runs it, so run it yourself | [README](SYNC_COUNTS_README.md) |
| `crosslink_glossary.py` | Adds `id="term-…"` to glossary `<dt>`s and links the other glossary terms a definition mentions, each at most once per sentence | [README](CROSSLINK_GLOSSARY_README.md) |
| `crosslink_pages.py` | Links the first occurrence of each glossary term across the rest of the site | [README](CROSSLINK_PAGES_README.md) |
| `sync_glossary_usage.py` | Lists, under each glossary entry, every page that links to it ("Used on N pages") | docstring |
| `sync_breach_timeline_index.py` | Sorts the breach cards on `breach-timeline.html` by the date each attack was first reported, and renders the search field, industry buttons and kill chain index from them | docstring |
| `breach_industries.py` | The industries a kill chain can be tagged with, their synonyms, and the exact "Industries hit" line on a card | docstring |
| `register_kill_chain.py` | Writes the timeline ItemList, breach pagers and sitemap entries from the card order, and checks every kill chain is registered everywhere | docstring |
| `check_card_finder_js.py` | Runs `card-finder.js` in a browser against a fixture page; run by hand after changing the search script | docstring |
| `build_deck_notes.py` | Builds each published breach, beginner and topic deck's PDF with speaker notes under `slides/`; `--check` fails when one is missing or made from an earlier version of its deck | [`DECKS_README.md`](DECKS_README.md#pdfs-with-speaker-notes) |
| `deck_notes.py` | Where each deck's notes PDF is and whether it is current; imported by the deck tools to write its link | docstring |
| `sync_breach_deck_index.py` | Renders the deck index, search field and cards on `breach-kill-chain-decks.html` from the published breach decks | docstring |
| `sync_beginner_links.py` | Points the breach hub pages (timeline, lessons, threat research, deck page, year-in-review pages) at each kill chain's beginner version, and adds the "Technical version" line to its timeline card | docstring |
| `sync_page_finder.py` | Stamps the "Find on this page" field into the contents box of the long guides it lists and above every kill chain | docstring |
| `sync_attack_maps.py` | Copies the attack map from each beginner kill chain onto its technical page, above the "Find on this page" field | docstring |
| `sync_kill_chain_index.py` | Writes the lists on `breach-kill-chain-index.html` (kill chains by platform, actor, topic and ATT&CK technique) and the "Kill chains on this topic" block on the topic pages | docstring |
| `kill_chain_facets.py` | The hand-written tables behind that index: what each breach ran on, who was behind it, and which labs and how-tos go with which topic page. Add a line here with every new kill chain, lab or how-to | docstring |
| `build_kill_chain_json.py` | Writes `kill-chains.json`, every kill chain as data for download, from the breach pages, the timeline cards and `kill_chain_facets.py`; holds it to `kill-chains.schema.json`; and writes the sample step and the example queries, each with its output, on `breach-kill-chain-data.html`. `--self-test` runs those queries (needs `jq`). `--check` also compares that page's field tables with the schema. Run it after any edit to a breach page, a timeline card or the facet tables | docstring |
| `kill_chain_page.py` | Reads one technical kill chain page into a dictionary: title, steps, techniques, defenses, sources, deck links. Refuses a page that holds text in a place it does not read, so nothing a reader sees can be left out of the data unnoticed. `build_kill_chain_json.py` is its only caller | docstring |
| `json_schema_lite.py` | Checks a JSON document against a JSON Schema using the standard library, and refuses a schema that uses a keyword it does not check. Holds `kill-chains.json` to its schema in CI, where nothing is installed | docstring |
| `sync_whats_new.py` | Writes the list on `whats-new.html`, the short list on the home page and the feed `whats-new.xml` from each page's publication date | docstring |
| `sync_news_archive.py` | Copies cloud headlines from `news.html` into `news-archive.html`, by month, and drops the ones older than its limit | docstring |
| `card_finder.py` | Shared markup for a card finder (search field plus a year-grouped index of a page's cards), used by both index generators above; `card-finder.js` reads everything it needs from this markup | docstring |
| `glossary_terms.py` | Shared headword parsing behind both cross-linkers, so there is one answer to "what strings link to this `<dt>`?" and no second copy to drift | docstring |
| `site_pages.py` | The one list of the site's HTML pages, imported by tools that mean "every page" (`check_csp.py`, `check_svg_dimensions.py`, `check_all_site_urls.py`, `sync_chrome.py`, `sync_counts.py`, `sync_glossary_usage.py`, `sync_attack_maps.py`, `run_seo_audit.py`, `docs_review.py`, `wrap_img_webp.py`). It asks git for every `.html` file outside `tools/`, so a new page directory is covered without being listed anywhere | docstring |
| `jsonld_safe.py` | Writes JSON so it is safe inside `<script type="application/ld+json">`: every `<` becomes the escape `\u003c`, so text that reached a title cannot close the script element or open a comment. Every tool in `tools/` that writes a JSON-LD block uses it; `update_news.py` applies the same escape in its own code | docstring |
| `commit_markers.py` | Finds a CI-skip marker in text that is about to become a commit message. The three submit tools import it and refuse a name that holds one, and `resource_issue_to_card.py` declines a suggestion whose name holds one, because GitHub runs no workflow for such a commit and nothing reports it | docstring |
| `local_server.py` | A throwaway static file server on 127.0.0.1, started by the tools that drive a browser (`check_mobile_layout.py` and the image generators) | docstring |
| `inject_meeting_topic_links.py` | Injects contextual topic-page links into recap bodies | [README](INJECT_MEETING_TOPIC_LINKS_README.md) |
| `inject_session_blocks.py` | Stamps a "From the Friday sessions" block onto topic pages | [README](INJECT_SESSION_BLOCKS_README.md) |
| `update_presentations_schema.py` | Regenerates the `VideoObject` JSON-LD on `presentations.html` | [README](UPDATE_PRESENTATIONS_SCHEMA_README.md) |
| `sync_recap_videos.py` | Carries each recorded session's link and `VideoObject` from its `presentations.html` card onto its recap in `meetings/` | [README](SYNC_RECAP_VIDEOS_README.md) |
| `sync_latest_recap.py` | Points the "Latest recap" link on `sessions.html` (`data-latest-recap`) at the newest recap in `meetings/`; `add_meeting.py` runs it, and `--check` gates it in CI | docstring |
| `sync_next_session.py` | Stamps the next Friday session's date into the visible banner on `index.html` / `sessions.html` and into `sessions.html`'s `Event` JSON-LD, read from `csoh.ics` | docstring |
| `sync_calendar.py` | Renders the next twelve occurrences from the CSOH Google Calendar's public feed into the cards on `calendar.html`, scrubbing join links | [README](SYNC_CALENDAR_README.md) |
| `update_sitemap.py` | Refreshes `<lastmod>` in `sitemap.xml` (does **not** discover new pages) | [README](UPDATE_SITEMAP_README.md) |
| `normalize_urls.py` | Strips tracking parameters, upgrades `http` to `https`, resolves redirects | docstring |
| `update_sri.py` (repo root) | Recomputes SRI hashes + `?v=` cache-bust keys for every shared asset | [README](UPDATE_SRI_README.md) |
| `update_news.py` (repo root) | Pulls <!--count:feeds-->63<!--/count--> RSS feeds into `news.html`, `feed.xml` and the sitemap dates | [README](UPDATE_NEWS_README.md) |

### Generators that build indexes, feeds and images

| Script | What it does | Docs |
|---|---|---|
| `build_search_index.py` | Builds `search-index.json` (one entry per `<section id>`, glossary term and resource card) and `resources-index.json`, the rows the search box on `resources.html` filters | docstring |
| `stamp_card_ids.py` | Stamps a deep-link `id` on every resource card, so a search result lands on the card and not at the top of its category page. Run it after adding a card by hand: `--check` is a gate in CI | docstring |
| `stamp_code_langs.py` | Stamps `data-lang` on every `<div class="code-block"><pre>` block, which drives the language label (rendered from CSS, so it survives JavaScript being off) and the syntax highlighting in `main.js` | docstring |
| `build_meetings_search_index.py` | Builds `meetings-search-index.json` over full recap text | docstring |
| `generate_recaps_rss.py` | Builds `recaps.xml`, the meeting-recap RSS feed | docstring |
| `generate_og_images.py` | 1200×630 social cards for every page in its `PAGES` list: the top-level pages and the pages in `breaches/`, `howto/` and `portfolio/` | docstring |
| `generate_meeting_og_images.py` | 1200×630 social cards for meeting recaps | [README](GENERATE_MEETING_OG_IMAGES_README.md) |
| `generate_thumbnails.py` | 3:2 glyph tiles for the compact card grids (`img/thumbs/`) | docstring |
| `generate_news_banners.py` | Banner images for news sources | docstring |
| `generate_preview.py` | Screenshot previews for resource cards | [README](GENERATE_PREVIEW_README.md) |
| `generate_webp.py` | `.webp` siblings for the JPEG and PNG images in its default image directories, or in the directories named on the command line. `--only-existing` refreshes the siblings that are already committed and creates none | docstring |
| `wrap_img_webp.py` | Wraps `<img>` in `<picture>` with a WebP `<source>` | docstring |

### Slide decks and editorial passes

| Script | What it does | Docs |
|---|---|---|
| `build_howto_decks.py` | Parses the how-to deck outlines in `tools/decks/`, enforces the deck style limits (`--check` in CI), builds `.pptx` files and stamps each guide's deck links and slide preview from `tools/decks/published.json`. Rendering lives in `howto_deck_render.py` | [README](DECKS_README.md) |
| `build_breach_decks.py` | The same for the breach kill chain decks in `tools/decks/breaches/`, with each outline gated against its breach page. Rendering lives in `breach_deck_render.py` | [README](DECKS_README.md#breach-kill-chain-decks) |
| `build_topic_decks.py` | The same for the topic decks in `tools/decks/topics/`, built on the breach deck builder. Rendering lives in `topic_deck_render.py` | [README](DECKS_README.md#topic-outline-format) |
| `build_beginner_decks.py` | The same for the beginner kill chain decks in `tools/decks/beginner/`, built on the breach deck builder with a beginner page model and gate. Rendering lives in `beginner_deck_render.py` | [README](DECKS_README.md#beginner-kill-chain-decks) |
| `deai_segments.py` | Extracts prose segments for a style-only rewrite and applies a rewrite only when a mechanical check proves it changed no markup, link, number, hedge or quote ([EDITORIAL_STANDARDS.md](../docs/EDITORIAL_STANDARDS.md) section 9) | [README](DEAI_SEGMENTS_README.md) |
| `docs_review.py` | Decides which fixes from the weekly documentation review may be applied, applies them one finding at a time behind the site gates, carries open findings from week to week and writes the pull request description | [README](DOCS_REVIEW_README.md) |

### Gates and audits (report or fail, never edit content)

| Script | What it does | Docs |
|---|---|---|
| `check_all_site_urls.py` | Site-wide URL safety scan. Fails on an unsafe link (a blocklisted destination, a scheme other than http(s), an unreadable address) and reports shorteners, suspicious TLDs and phishing-style patterns without failing | [README](CHECK_URL_SAFETY_README.md) |
| `check_url_safety.py` | The single-URL validator `check_all_site_urls.py` is built on | [README](CHECK_URL_SAFETY_README.md) |
| `check_jsonld.py` | Every JSON-LD block must be valid JSON, and every breadcrumb trail must end at its own page and name the same pages as the visible breadcrumb | docstring |
| `check_csp.py` | Nothing in a page that production's Content-Security-Policy would drop: inline script or style, `style=` and `on*=` attributes, `javascript:` URLs, and sources the policy does not list. Reads the policy from `nginx-security-headers.conf` | docstring |
| `check_svg_dimensions.py` | `width`/`height` on every `<svg>` that has a `viewBox` | docstring |
| `check_crosslink_coverage.py` | Every root page is either cross-linked or explicitly opted out. `crosslink_pages.py` skips an unlisted page silently, so without this gate an omission never surfaces | docstring |
| `check_glossary_coverage.py` | Glossary invariants: unique `<dt>` ids, no alias claimed by two entries, anchors resolve, no unreachable entry added by accident | docstring |
| `check_docs_consistency.py` | The mechanical half of the weekly documentation review: visible dates vs JSON-LD, social-card assets, false count claims, glossary orphans. Fixes what is derivable, reports the rest, deletes nothing | [README](DOCS_CONSISTENCY_README.md) |
| `check_readme_coverage.py` | Every in-repo Markdown link in every tracked doc resolves (lychee reads no Markdown); every root page and page directory is named in ARCHITECTURE.md and README.md; every page directory is crawled by the link checker; every link from a published page or `.tf` file into this repo on GitHub names a path that exists; no count marker sits inside a code fence; every script is named in tools/README.md and README.md. Self-tests before reporting, so a broken detector fails loudly | docstring |
| `check_faq_jsonld_parity.py` | FAQPage answers and glossary DefinedTerm names and descriptions must match the visible text they copy, word for word, and every visible glossary term must have a DefinedTerm. The JSON-LD copy is the text a search engine shows, so a correction made only to the visible text never reaches search results. `--fix` regenerates every copy from its page; `--check` for CI. Self-tests before reporting | docstring |
| `check_news_banners.py` | Every news source has an on-disk banner image | docstring |
| `check_news_dates.py` | No publish date in `news.html` or `feed.xml` lies in the future. A future date taken from a feed pins its card to the top slot and re-stamps itself on every news run; `update_news.py` clamps these at ingest, and this gate covers hand edits and restored backups | docstring |
| `check_private_invites.py` | No private join link (Signal group or contact links, private Telegram and WhatsApp invites, Zoom join links) in anything published. Public Discord invites and public `t.me/<name>` channels are allowed. Runs in `validate-html.yml` and both deploy workflows | docstring |
| `add_theme_script.py` | Stamps the deferred `theme.js` tag into every page's `<head>`, above the stylesheet and ahead of every other script. A page that misses it ignores a visitor's stored theme and their Do Not Track or Global Privacy Control signal. `--check` for CI also fails a page that loads the analytics counter without `theme.js` ahead of it, or that hides the nav behind scripts without linking `noscript.css` | docstring |
| `sync_dark_branch.py` | Keeps `style.css`'s two dark branches in step: the `[data-theme="dark"]` toggle branch and the `prefers-color-scheme` system branch, which is what a dark-OS visitor renders through before `main.js` runs (and permanently, with JS off). `--check` for CI | docstring |
| `check_mobile_layout.py` | Mobile layout regression check | docstring |
| `pr_security_triage.py` | Deterministic security triage of an untrusted PR diff, behind `security-impact-review.yml` | docstring |
| `pr_files_to_diff.py` | Rebuilds a unified diff from the paginated pull request files API, with file modes from the git trees API, for PRs too large for GitHub's whole-PR diff. `--self-test` reads its output back through the triage parser | docstring |
| `run_seo_audit.py` | Deterministic structural SEO audit. Writes a report under `seo-audits/` and a scorecard row | [README](RUN_SEO_AUDIT_README.md) |
| `check_pagespeed.py` | Google PageSpeed Insights, mobile and desktop. Writes a scorecard row | [README](CHECK_PAGESPEED_README.md) |
| `check_lighthouse.py` | Lighthouse SEO / a11y / perf threshold check | [README](CHECK_LIGHTHOUSE_README.md) |
| `check_edge_headers.py` | Asserts the live security headers match `rules.tf`. The Cloudflare ruleset ignores changes to its rules after creation, so Terraform cannot catch drift | [README](CHECK_EDGE_HEADERS_README.md) |
| `check_nginx_lock.py` | Asserts that `nginx.conf` refuses every file `tools/site-publish.filter` drops, and serves what it publishes. Makes a sample path from each filter rule, lets rsync and the real filter decide which are dropped, then requests them all from nginx in Docker. Run by hand after changing either file; no workflow runs it | docstring |
| `check_robots_parity.py` | Asserts the live `robots.txt` matches the repo, catching an edge-injected managed `robots.txt`. The last job of the deploy runs it against the edge and each origin | [README](CHECK_ROBOTS_PARITY_README.md) |
| `check_reading_list_staleness.py` | Flags reading-list sources that stopped publishing | [README](CHECK_READING_LIST_STALENESS_README.md) |
| `check_meeting_staleness.py` | Flags a stalled meeting-recap cadence | docstring |
| `check_conference_staleness.py` | Flags conference "Next:" dates that have gone stale | docstring |
| `check_workflow_startup.py` | Reports workflow runs that GitHub rejected before any job started (conclusion `startup_failure`). Such a run has no log and posts nothing, so the workflow cannot report it. Covers every workflow; the daily `watch-startup` job in `pr-preview.yml` keeps the tracking issue. `--check` exits 1 when something needs attention | docstring |

### Build, packaging and other files

| File | What it does |
|---|---|
| `stage_site.sh` | Produces `dist/`, the public file set. The deploy build runs it for the S3 and Azure origins, and the first stage of the `Dockerfile` runs it for the GCP image |
| `prepare_s3_sync.py` | Before `aws s3 sync`, rewinds the mtime of each staged file whose MD5 matches the object's ETag, so unchanged files are not re-uploaded. A same-size edit still uploads. Refuses a `dist/` that is far smaller than the bucket, because the HTML pass deletes missing keys |
| `site-publish.filter` | The rsync filter `stage_site.sh` applies: the one definition of which files are public. It is a deny-list, so anything no rule names is published |
| `url_resolution_cache.json` | CI-seeded redirect cache for `normalize_urls.py` (never commit a local copy) |
| `removed_resources.json` | Resources taken out of the catalog on purpose, each with its reason. `vet_new_resources.py` drops a new card that matches an entry, `resource_issue_to_card.py` declines a suggestion that matches one, and the weekly refresh reads the list before it proposes anything. Add an entry when you remove a card for good |
| `attack_technique_names.json` | The name of each MITRE ATT&CK technique the kill chains cite, keyed by ID and copied from attack.mitre.org. `sync_kill_chain_index.py` and `build_kill_chain_json.py` read it, and each stops with the ID named when a chain cites a technique the file does not hold. `ATTACK_VERSION` in `build_kill_chain_json.py` is the ATT&CK release the names come from: change the two together |
| `awesome-list-submissions.md` | Tracking notes for awesome-list outreach |
| `rotate_secrets.py` | Inventories, audits, and rolls the short tail of long-lived credentials that cannot federate. Everything else in the deploy path is OIDC or App tokens that expire in ~1h; this tail is the part with no forcing function, because nothing breaks and nothing warns as those tokens age. Guide: [ROTATE_SECRETS_README.md](ROTATE_SECRETS_README.md) |

## Writing or changing a tool

- **Write only when the content changed.** Wrap each file write in a comparison with what is already on disk. Housekeeping commits whatever a script changed, so a script that rewrites a file unconditionally produces a commit on `main` for every push.
- **Leave page-level SEO fields alone.** A tool that edits pages changes its own region (cards, a recap, a JSON-LD block, glossary links) and never the `<title>`, the meta description or the `<h1>`.
- **Mean "every page" by importing `site_pages.py`.** A tool with its own list of page directories passes a new directory without reading it, and a clean result from a directory that was never opened looks the same as a real one.
- **Give a check a planted case.** A `--self-test` that feeds the check a known defect, and fails if the check stays silent, is what makes a clean result worth believing.
- **Add the script to this page and to the same table in README.md**, in the group it belongs to. The coverage gate fails until it is listed in both.
