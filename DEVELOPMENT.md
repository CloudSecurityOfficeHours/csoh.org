# Local Development Guide

This guide covers working on [csoh.org](https://csoh.org) on your own machine: running the site, changing a page or a shared file, adding a page, and what happens after a change is merged.

New to the repository? Read [ARCHITECTURE.md](ARCHITECTURE.md) first. It explains how the parts fit together and lists where every file lives. To suggest content without setting anything up, see [CONTRIBUTING.md](CONTRIBUTING.md).

---

## Prerequisites

| Tool | Required for | Install |
|------|-------------|---------|
| **Git** | Cloning the repo, creating branches | [git-scm.com](https://git-scm.com) |
| **Python 3** | Running the local server and automation tools. The scripts in `tools/` need 3.11 or later, and the ones that write the recap feed need 3.13 ([tools/README.md](tools/README.md#running-the-tools)) | [python.org](https://python.org) |
| **Web browser** | Previewing changes | Any modern browser (Chrome, Firefox, Safari, Edge) |

That's it. No Node.js, no build tools, no package manager. The site is pure HTML/CSS/JS.

---

## Quick Start

```bash
# 1. Clone the repo
git clone https://github.com/CloudSecurityOfficeHours/csoh.org.git
cd csoh.org

# 2. Start the local server
python3 -m http.server 8091

# 3. Open http://localhost:8091 in your browser
```

You should see the full site running locally. Any file you edit shows up when you refresh the page. If you plan to open a pull request and do not have write access, fork the repository on GitHub first and clone your fork instead.

### Run it the way production serves it

`python3 -m http.server` sends no security headers. Production sends a strict Content-Security-Policy (CSP), a header that tells the browser to ignore any script or style written inside a page. So something the policy blocks works in the quick preview and breaks only after deploy.

To see the site under the real policy, run the container the Google Cloud origin runs (this needs Docker):

```bash
docker compose up --build
```

Then open <http://localhost:8080>. It is the same nginx image and the same header file, `nginx-security-headers.conf`. Stop it with Ctrl+C.

`python3 tools/check_csp.py` finds most of what the policy would drop without a browser, and CI runs it on every pull request.

---

## Making Changes

### Typical Workflow

```bash
# Create a branch for your change
git checkout -b fix/typo-on-security-tools-page

# Edit files with your preferred editor
# Preview at http://localhost:8091

# Stage the file you changed, by name, and commit
git add resources-security-tools.html
git commit -m "fix: correct typo in AWS CloudTrail description"

# Push and create a PR
git push -u origin fix/typo-on-security-tools-page
```

Stage files by name. `git add .` also stages whatever a generator rewrote, and a pull request should not carry those files (see [Changing a page](#changing-a-page)).

### Branch Naming Conventions

| Type | Pattern | Example |
|------|---------|---------|
| Bug fix | `fix/short-description` | `fix/broken-link-on-sessions` |
| New resource | `resource/resource-name` | `resource/aws-security-hub` |
| New feature | `feat/short-description` | `feat/add-search-filters` |
| Kill chain | `kill-chain/incident-name-year` | `kill-chain/okta-breach-2023` |
| Content update | `content/short-description` | `content/update-session-times` |

### Changing a page

Find the file in the [repo map](ARCHITECTURE.md#repo-map). Most of a page is yours to edit. Some parts are written by a tool, and a hand edit there is overwritten or fails a gate:

| Part of a page | Owned by | After you change its source |
|---|---|---|
| Menu, footer, header buttons | `tools/sync_chrome.py` (edit its `CANON_*` constants) | Run it. `--check` is a CI gate |
| Numbers inside `<!--count:...-->` markers, and `numberOfItems` in JSON-LD | `tools/sync_counts.py` | Run it after adding or removing cards |
| The `id` on a resource card | `tools/stamp_card_ids.py` | Run it after adding a card |
| FAQ and glossary JSON-LD | `tools/check_faq_jsonld_parity.py --fix` | Run it after editing a visible FAQ answer or a glossary entry |
| `data-lang` on a code block | `tools/stamp_code_langs.py` | Run it after adding a code block |
| Glossary links and "Used on" lists | `tools/crosslink_pages.py`, `tools/sync_glossary_usage.py` | See [tools/CROSSLINK_GLOSSARY_README.md](tools/CROSSLINK_GLOSSARY_README.md) |

[CLAUDE.md, Generated content](CLAUDE.md#generated-content) is the full list, with the gate for each.

Three more rules:

- **Some files are generated whole.** `news.html`, `feed.xml`, `resources.html`, the search indexes and the cards on `calendar.html` are rewritten by automation. Change the source instead: the `FEEDS` list in `update_news.py`, a card on a `resources-<category>.html` page, the page text the index is built from.
- **Nothing inline.** The CSP drops an inline `<script>`, a `<style>` block and a `style="..."` attribute. Put styles in a stylesheet and behaviour in a script file ([CLAUDE.md, CSP, styling and SRI](CLAUDE.md#csp-styling-and-sri)).
- **Leave the pipeline's files out of a pull request.** The deploy and the housekeeping workflow rebuild `search-index.json`, `meetings-search-index.json`, the `<lastmod>` dates in `sitemap.xml` and the SRI stamps on `main`. A copy committed from a branch goes stale before review and conflicts. Run a generator to check your work, then restore its output with `git checkout origin/main -- <file>`.

### Changing a shared asset

A shared asset is a stylesheet or script that many pages load, such as `style.css` or `main.js`.

1. Edit the file.
2. Run `python3 update_sri.py`. Every page names the asset's SRI hash (a fingerprint of its content), and the browser refuses a file that does not match. Without this step the local preview is unstyled, or the script does nothing.
3. For dark mode, write rules in the `[data-theme="dark"]` branch of `style.css` only, then run `python3 tools/sync_dark_branch.py` and `python3 update_sri.py` again. The first writes the matching system dark-mode block, and the `dark-branch` lint job fails when the two differ.
4. Keep styles in the stylesheet. A `style="..."` attribute or an inline `<style>` block is dropped by the CSP in production.
5. Check light mode, dark mode, and mobile, tablet and desktop widths, on the pages listed under [Common Pages to Check](#common-pages-to-check).
6. In a pull request, commit only the asset (`git add style.css`). The deploy re-stamps the hashes on every page, so leave the restamped pages out. A maintainer pushing straight to `main` can commit them.

A new asset file has to be registered before it ships: [CLAUDE.md, Registering a new asset](CLAUDE.md#registering-a-new-asset). Third-party files live in `vendor/`, and one of them carries local changes, so read [vendor/README.md](vendor/README.md) before replacing any.

### Common recipes

| To | Go to |
|---|---|
| Add a resource | [CONTRIBUTING_RESOURCES.md](CONTRIBUTING_RESOURCES.md), or run `python3 tools/submit_resource.py` |
| Add a CTF | [CONTRIBUTING_CTFS.md](CONTRIBUTING_CTFS.md), or run `python3 tools/submit_ctf.py` |
| Add a news source | [tools/SUBMIT_NEWS_SOURCE_README.md](tools/SUBMIT_NEWS_SOURCE_README.md) |
| Add a breach kill chain | [CONTRIBUTING_KILL_CHAINS.md](CONTRIBUTING_KILL_CHAINS.md) |
| Add a glossary term | [tools/CROSSLINK_GLOSSARY_README.md](tools/CROSSLINK_GLOSSARY_README.md#adding-a-new-glossary-term) |
| Publish a meeting recap | [tools/ADD_MEETING_README.md](tools/ADD_MEETING_README.md) |
| Edit a recap that is still in its pull request | [tools/REBUILD_RECAPS_README.md](tools/REBUILD_RECAPS_README.md). Edit its source file, `meetings/src/YYYY-MM-DD.md`, and the workflow regenerates the pages |
| Change the wording of a page from the browser | [tools/EDIT_SITE_README.md](tools/EDIT_SITE_README.md), or run `python3 tools/edit_site.py` |
| Add a recorded presentation | Add a card to `presentations.html` with the date, title, speaker, description, topic tags and video link. Housekeeping regenerates the `VideoObject` schema and carries the link onto that session's recap. When the session already has a recap page, run `python3 tools/sync_recap_videos.py` before you push: its `--check` is a gate in `validate-html.yml` |
| Build or change a slide deck | [tools/DECKS_README.md](tools/DECKS_README.md) |
| Add a page | [Adding a new page](#adding-a-new-page), below |
| Find what a script does | [tools/README.md](tools/README.md) |

---

## Testing Your Changes

### Visual Testing

After starting the local server (`python3 -m http.server 8091`), check these:

| What to test | How |
|-------------|-----|
| **Light mode** | Default appearance at `http://localhost:8091` |
| **Dark mode** | Click the moon/sun toggle in the header |
| **Mobile layout** | Open DevTools (F12) and toggle device toolbar (Ctrl+Shift+M / Cmd+Shift+M) |
| **Tablet layout** | Set device toolbar to 768px width |
| **Links** | Click any links you added or changed |

### Common Pages to Check

If you changed a shared file, look at pages that exercise different parts of it:

- `http://localhost:8091/index.html`: the homepage and the hero
- `http://localhost:8091/resources.html`: the hub and its search across every category
- `http://localhost:8091/resources-security-tools.html`: a card page, with the in-page filter, tags and tooltips
- `http://localhost:8091/glossary.html`: live search and cross-links (its own script)
- `http://localhost:8091/meetings.html`: recap index, year and tag filters and full-text search (its own script)
- `http://localhost:8091/breaches/capital-one.html`: a kill chain page, one directory down
- `http://localhost:8091/howto/` (any guide): code blocks, copy buttons and exercise controls

### Automated Checks (run by CI on your PR)

`validate-html.yml` runs the gates below on every pull request, plus the W3C's HTML checker (the Nu Html Checker, a Java program the workflow downloads at a pinned version) over every tracked `.html` file except the Google verification stub. The HTML checker, the SVG gate and the JSON-LD gate are skipped when a pull request changes no `.html` file. A gate reads files and exits with a non-zero code when it finds a problem. Each takes about a second, so run the ones that cover what you touched, or all of them:

```bash
python3 tools/check_csp.py                           # nothing production's CSP would drop
python3 tools/check_svg_dimensions.py                # width/height on every <svg> with a viewBox
python3 tools/check_jsonld.py                        # JSON-LD parses; breadcrumbs match the page
python3 tools/check_crosslink_coverage.py            # every root page is cross-linked or opted out
python3 tools/check_glossary_coverage.py             # glossary ids, aliases and anchors
python3 tools/check_docs_consistency.py --check      # visible dates against JSON-LD
python3 tools/check_faq_jsonld_parity.py --check     # FAQ and glossary JSON-LD match the page
python3 tools/check_readme_coverage.py --check       # doc links, the repo map and README tree, the tool tables
python3 tools/stamp_code_langs.py --check            # every code block is labelled
python3 tools/stamp_card_ids.py --check              # every resource card has its id
python3 tools/sync_recap_videos.py --check           # recording links on recaps
python3 tools/sync_latest_recap.py --check           # the "Latest recap" link
python3 tools/sync_glossary_usage.py --check         # glossary "Used on" lists
python3 tools/build_howto_decks.py --check           # slide deck outlines and deck links
python3 tools/build_breach_decks.py --check
python3 tools/build_topic_decks.py --check
python3 tools/build_beginner_decks.py --check
python3 tools/build_deck_notes.py --check            # the deck PDFs with speaker notes
python3 tools/sync_breach_deck_index.py --check      # the breach deck list
python3 tools/sync_kill_chain_index.py --check       # the kill chain lists by platform, actor and topic
python3 tools/build_kill_chain_json.py --check       # kill-chains.json matches the breach pages
python3 tools/sync_whats_new.py --check              # the what's new lists and whats-new.xml
python3 tools/sync_breach_timeline_index.py --check  # the breach timeline index
python3 tools/sync_page_finder.py --check            # the "Find on this page" field
python3 tools/sync_attack_maps.py --check            # the attack map on each technical kill chain page
python3 tools/sync_beginner_links.py --check         # breach hub links open the beginner versions
python3 tools/register_kill_chain.py --check         # every kill chain is registered everywhere
python3 tools/check_private_invites.py --check       # no private invite links
python3 tools/add_theme_script.py --check            # the theme.js tag on every page
python3 tools/sync_chrome.py --check                 # nav and footer match the canonical copy
python3 tools/check_news_dates.py --check            # no future dates in the news
```

CI also runs each tool's `--self-test`, which feeds the tool planted defects to prove its checks can fail. The workflow file is the list of record; if this block and the workflow differ, the workflow is right.

Two other workflows check a pull request with tools you can run yourself:

```bash
# URL safety (check-url-safety.yml). --no-resolve checks each URL as written
# and finishes in seconds. Without it the script follows every external URL's
# redirects over the network, which takes several minutes.
python3 tools/check_all_site_urls.py --no-resolve

# One URL
python3 tools/check_url_safety.py "https://example.com/resource"

# Mobile layout (check-mobile-layout.yml). Needs Playwright.
python3 tools/check_mobile_layout.py
```

`check_docs_consistency.py --check` fails only on what it can fix itself; run
`--fix` and commit the result. Everything else it finds is reported to the
weekly documentation review pull request for a human, and nothing it does
ever deletes a file. See [docs/EDITORIAL_STANDARDS.md](docs/EDITORIAL_STANDARDS.md)
for the standard it enforces.

`check_faq_jsonld_parity.py --check` fails when a FAQPage answer or a glossary
DefinedTerm name or description differs from the visible text it copies, or
when a visible glossary term has no DefinedTerm at all. That copy is what a
search engine shows, and it is generated rather than written: edit the visible
FAQ or the `<dt>`/`<dd>`, run `python3 tools/check_faq_jsonld_parity.py --fix`
(which also adds the DefinedTerm for a new term), and commit the result. Run
it with no flags first to see what `--fix` will change, including any
JSON-LD-only claim it is about to drop.

Three more checks are not pull request gates, but are worth running if you touched what they cover:

```bash
python3 tools/check_news_banners.py    # housekeeping runs it: every news source has a banner
python3 tools/sync_counts.py --check   # no workflow runs this; update-counts.yml runs the fixer on main
python3 tools/check_edge_headers.py    # the deploy runs it: the live security headers match rules.tf
```

The last one reads the **live site**, not the working tree, so it reports whatever is deployed now. See [tools/CHECK_EDGE_HEADERS_README.md](tools/CHECK_EDGE_HEADERS_README.md).

### Linting (run by `lint.yml` on every PR and on push to `main`)

```bash
# One-time install (Homebrew on macOS; Linux: apt or pip equivalents)
brew install actionlint ruff yamllint shellcheck

# Lint GitHub Actions YAML + the inline shell inside each `run:` block
actionlint

# Lint Python (the housekeeping scripts in tools/ and the repo root)
ruff check .
ruff check --fix .   # auto-fix the easy stuff (unused imports, whitespace, etc.)

# Lint every YAML file (config in .yamllint.yml)
yamllint .

# The generated dark-mode block in style.css matches the toggle branch
python3 tools/sync_dark_branch.py --check

# Every secret a workflow names is in the rotation registry
python3 tools/rotate_secrets.py audit --check

# A tool's planted cases, after you change that tool (the job runs all of them)
python3 tools/normalize_urls.py --self-test
```

Configs: `pyproject.toml` (ruff) and `.yamllint.yml` (yamllint). Every command should exit 0 before opening a PR. The sixth job, `self-tests`, runs the `--self-test` of each tool listed in `lint.yml`: mostly the tools that handle text from outside the repository, plus a few checks on the repo's own files.

---

## How it runs

### Workflows at a Glance

Every workflow has its own header banner. If you just want to know "what runs when, and what does it touch," this is the one-screen version. Group by purpose, not alphabetical. Times are UTC; the auto-merge column shows whether the workflow can push to `main` without human review.

**Content automation (writes to site)**

| Workflow | When | What it does | Auto-merges? |
| --- | --- | --- | --- |
| [`update-news.yml`](.github/workflows/update-news.yml) | every 3h | Pulls <!--count:feeds-->63<!--/count--> RSS/Atom feeds, rewrites `news.html`, `feed.xml`, `sitemap.xml`; opens a PR | Yes, if diff is news files only |
| [`update-calendar.yml`](.github/workflows/update-calendar.yml) | every 6h | Renders the CSOH Google Calendar's public iCalendar feed into the event cards on `calendar.html` (`tools/sync_calendar.py`) in a job with no secret; a second job checks the cards and opens a PR | Yes, if diff is `calendar.html` only |
| [`update-resources.yml`](.github/workflows/update-resources.yml) | Mon 14:00 | `claude-code-action` adds 2-3 fresh entries to each `resources-*.html` category page, `tools/vet_new_resources.py` drops any new card whose link does not load or is on `tools/removed_resources.json`, and a second job, which holds the write token and takes only those pages from the first, opens a PR. The model runs on a tool allowlist with no interpreter on it | Yes, unless the model also changed other files |
| [`resource-suggestion-pr.yml`](.github/workflows/resource-suggestion-pr.yml) | an issue is opened by a person; manual by issue number | In a job with no secret, `tools/resource_issue_to_card.py` builds one card from the Resource Suggestion form's answers for the matching `resources-*.html` category page, or declines. A second job checks that result, then opens a PR that closes the issue, or comments with the reason | No. A human reviews, edits and merges |
| [`normalize-urls.yml`](.github/workflows/normalize-urls.yml) | 1st of month, 08:00 | Strips tracking params, upgrades `http` to `https`, follows redirects; opens a PR | No. A human approves and merges |
| [`site-update-deploy.yml`](.github/workflows/site-update-deploy.yml) | push to `main` on site files | Chained housekeeping commits: SRI hashes, URL safety, normalization, sitemap, preview images for resource cards. Two jobs with no secret follow the links and capture the previews; a third checks what they produced and commits | N/A (commits directly) |
| [`update-counts.yml`](.github/workflows/update-counts.yml) | Mon 07:30; push to `main` that changes a count source or the counting tool | Recomputes every site count (JSON-LD `numberOfItems`, OG-card subtitles) from the real cards and refreshes the count share-cards | N/A (commits directly) |
| [`publish-recaps.yml`](.github/workflows/publish-recaps.yml) | Sat 15:00 | Pulls the Zoom AI Companion summary of every Friday session that is not on the site yet, and a second job, which holds the write token, opens a PR adding each recap under `meetings/`, with a source file `meetings/src/YYYY-MM-DD.md` for the reviewer to edit | No. A human merges |
| [`rebuild-recaps.yml`](.github/workflows/rebuild-recaps.yml) | push to `publish-meeting-recaps` that changes `meetings/src/*.md` | Re-renders the recap pull request from an edited source file (`tools/rebuild_recaps.py`) and pushes one commit to that branch | N/A (commits to the pull request branch) |

**Deploy and promotion**

`main` is production and deploys the moment anything lands on it. `qa` is a
staging copy on a second Cloud Run service. Neither one gates the other:
promotion is a deliberate button press. See "The deploy pipeline, end to end"
below for the full walk-through.

| Workflow | When | What it does | Auto-merges? |
| --- | --- | --- | --- |
| [`deploy.yml`](.github/workflows/deploy.yml) | push to `main` on published files | Validates, builds from one commit, fans out to publish active/active to AWS (S3+CloudFront), GCP (Cloud Run, Trivy-scanned container), and Azure (Blob `$web`); keyless OIDC per cloud, `environment: production`. The final `purge-cloudflare` job clears the edge, then asserts the live site against the repo: SRI hashes, the security headers (via `tools/check_edge_headers.py`) and `robots.txt` (via `tools/check_robots_parity.py`) | N/A (direct deploy) |
| [`deploy-qa.yml`](.github/workflows/deploy-qa.yml) | push to `qa` | Same container build, one origin. Deploys to the QA Cloud Run service as `csoh-deployer-qa` under `environment: qa`. **Deliberately has no `paths:` filter** (see the note below) | N/A (direct deploy) |
| [`promote-qa.yml`](.github/workflows/promote-qa.yml) | manual only | Fast-forwards `main` to `qa` after checking that `main` is an ancestor of `qa` and that *this exact commit* had a green QA deploy. Landing on `main` is what triggers the production deploy | N/A (manual) |
| [`pr-preview.yml`](.github/workflows/pr-preview.yml) | PR opened/updated from a branch in this repo (not forks, not bots); approval, changes-requested review, or close; daily sweep | Builds the PR head with no credentials, then tags a zero-traffic revision `pr-<n>` on the `csoh-site-preview` Cloud Run service as `csoh-deployer-preview` under `environment: pr-preview`, and posts the URL as a sticky comment. Removes the tag on approval, changes requested, or close; the sweep catches closed PRs it missed. Images go to `csoh-previews`, never `csoh-containers`. The daily run also carries `watch-startup`, which runs `tools/check_workflow_startup.py` and keeps a sticky issue labeled `workflow-startup` for any workflow run GitHub rejected before a job started | N/A |

**PR quality gates (block or warn)**

| Workflow | When | What it does | Blocks PR? |
| --- | --- | --- | --- |
| [`security-impact-review.yml`](.github/workflows/security-impact-review.yml) | PR opened/updated by anyone other than the owner or `csoh-ci` | Two layers over the PR diff: `tools/pr_security_triage.py` applies fixed rules and sets the verdict, then a Claude Code pass writes an advisory narrative that *cannot* change it. Posts one sticky comment. Uses `pull_request_target` so it runs before the fork-approval gate. Read that file's header before touching it | Run goes red; not a required check |
| [`lint.yml`](.github/workflows/lint.yml) | every PR, and push to `main` | Six jobs in parallel: `actionlint`, `ruff`, `yamllint`, the workflow-secret audit (`tools/rotate_secrets.py audit --check`), the dark-mode mirror check (`tools/sync_dark_branch.py --check`) and the `--self-test` of each tool the job lists, mostly the tools that handle text from outside the repository | Yes |
| [`validate-html.yml`](.github/workflows/validate-html.yml) | every PR; push to `main` when HTML, Markdown, or a gate's inputs change; Mon 07:00 | Far more than its name suggests. W3C HTML5 validation, plus the repo gates: the CSP check, SVG dimensions, JSON-LD, crosslink and glossary coverage, docs consistency, FAQ parity, README coverage, code-block languages, card ids, recap videos, the latest-recap link, glossary usage lists, the deck builders (how-to, breach, topic and beginner) and the decks' notes PDFs, the breach indexes and kill chain registration, the kill chain lists and data file, the what's new lists, the page finder, the attack maps, the beginner links on the breach hubs, private invites, theme.js, the nav and footer, and news dates. The workflow file is the list of record | Yes, with PR comment |
| [`check-url-safety.yml`](.github/workflows/check-url-safety.yml) | every PR + Mon 06:30 | URL safety scan: fails on an unsafe link: a destination on the blocklist (redirects are followed first), a scheme other than http(s), or an address that cannot be read. Shortener domains, lookalike hostnames, throwaway TLDs and raw-IP hosts are listed in the report and do not fail the check | Yes |
| [`check-mobile-layout.yml`](.github/workflows/check-mobile-layout.yml) | every PR, push to `main` on html/css/js + Mon 07:20 | Drives Playwright/Chromium at one phone-sized viewport (390x844) and fails on overflow, tap-target, and layout regressions | Yes |
| [`check-broken-links.yml`](.github/workflows/check-broken-links.yml) | PRs on `**.html`/`**.tf` + Mon 06:00 | Lychee crawl of every link, including the published Terraform comments. Findings go to the weekly tracking issue and nothing is posted on the PR. A broken link never fails the job; a crawl that *did not run* always does | No. Link rot is everywhere |

**Periodic audits (report-only, never edits the site)**

| Workflow | When | What it does | Where the report lands |
| --- | --- | --- | --- |
| [`check-pagespeed.yml`](.github/workflows/check-pagespeed.yml) | Mon 14:00 | Google PageSpeed Insights (mobile + desktop). Scores light mode, home page only | A second job, which holds the write token, checks the row and opens a PR that appends it to `seo-audits/SCORECARD.md`, approved and merged without a person when it changes nothing outside `seo-audits/`; opens issue on regression |
| [`run-seo-audit.yml`](.github/workflows/run-seo-audit.yml) | Mon 14:15 | Structural SEO check across every indexable page (counted at runtime) | Opens a PR with a dated report under `seo-audits/` and a new row in `seo-audits/SCORECARD.md`, approved and merged the same way; opens issue on regression |
| [`weekly-docs-review.yml`](.github/workflows/weekly-docs-review.yml) | Mon 15:00 | Reviews a capped list of pages (`CAP` in the workflow) for accuracy, neutrality, and tone: a short always-reviewed list, this week's share of a rotation that reaches every page of the site, and the most recently changed pages for as long as there is room. The run log says how many weeks one pass over the site takes. Every accuracy finding must end in a `Source:` line. Read that line first: it is the triage signal | Opens or refreshes one PR, `docs-review/weekly`, with the fixes that passed a meaning check and the site gates. What needs a person is a checklist in its description and carries over; tick an item to decline it. Never auto-merged |
| [`check-reading-list-staleness.yml`](.github/workflows/check-reading-list-staleness.yml) | 1st of month, 07:00 | Feed staleness check on `cloud-security-reading-list.html`, with retries and a YouTube Videos-page fallback | Opens or refreshes a sticky issue labeled `reading-list-staleness` |
| [`check-meeting-staleness.yml`](.github/workflows/check-meeting-staleness.yml) | Mon 15:00 | Checks the newest meeting recap isn't older than the threshold | Opens or refreshes a sticky issue labeled `meeting-staleness` |
| [`check-conference-staleness.yml`](.github/workflows/check-conference-staleness.yml) | 1st of month, 14:00 | Flags "Next:" dates on `conferences.html` that have already passed | Opens or refreshes a sticky issue labeled `conference-staleness` |

A few rules to know before you touch a workflow:

- **App token and PAT.** Writes (push, pull request, approve, merge) use a `csoh-ci` GitHub App installation token, not the built-in `GITHUB_TOKEN`, because an App token can start other workflows on the pull requests it creates. `CSOH_PAT` is a separate fine-grained token used only to approve the bot's own pull requests, since GitHub blocks self-approval. [SECURITY.md, CI/CD Authentication](SECURITY.md#cicd-authentication) has the full model.
- **Auto-merge checks the diff.** A workflow that merges its own pull request first checks that the diff touches only a known set of files. Anything else stays open for a human.
- **Actions are pinned to a commit SHA**, with the version as a trailing comment. Do not replace a SHA with a tag.
- **`permissions:` is `contents: read`** unless a step really uses the built-in token for more. Tokens that write are passed to the one step that needs them.
- **`persist-credentials: false`** on any checkout that is handed a write-scoped token, so the token is not left on disk for later steps to read.
- **Cloud credentials and model jobs** have their own rules: [CLAUDE.md, Workflow security](CLAUDE.md#workflow-security). In short, a job reaches a cloud only by declaring an `environment:`, and the three workflows that run a model over untrusted input declare none, pass `github_token: ${{ github.token }}` and hold no `id-token: write`.

### The deploy pipeline, end to end

**Production.** Push to `main` → `deploy.yml` runs `validate` → `build` → three
publish jobs in parallel → `purge-cloudflare`. The build happens **once** and is
handed to AWS and Azure as an artifact; GCP builds its own container from a
fresh checkout, which is why a file missing from the artifact shows up on two
origins out of three rather than failing cleanly. Cloudflare load-balances
across all three, so a partial publish surfaces as a URL that works on roughly
one request in three. When you change what gets published, verify against
production and request it enough times to land on every origin.

**QA.** Push to `qa` → `deploy-qa.yml` builds the same container and deploys it
to a second Cloud Run service behind `qa.csoh.org`. QA is deliberately outside
the load-balancer pool, and its Cloudflare Access gate is not a secrecy
boundary: the origin's `*.run.app` hostname is publicly reachable. Work on QA
in the `../csoh-qa` worktree (create it once with `git worktree add ../csoh-qa qa`); do not `git switch qa` in the main checkout.

**Promotion.** Actions → *Promote QA to production* fast-forwards `main` to
`qa`, which triggers the production deploy. It refuses if `main` has commits
`qa` does not, and it requires a green QA deploy for that exact commit, which
is why `deploy-qa.yml` has no `paths:` filter. A filtered-out commit produces no
QA run and is therefore unpromotable.

**What the deploy does, job by job.**

- `validate` is the narrow check that a commit is safe to publish: a search for merge-conflict markers, the CSP, SVG-dimension and JSON-LD gates, and the private-invite gate. `validate-html.yml` runs the full set, but it is a separate workflow, so it cannot hold a deploy back. `validate` runs side by side with `build`. The publish jobs wait for both, so a bad commit fails here and not on one origin out of three.
- `build` regenerates the search index and runs `tools/stage_site.sh` to produce `dist/`, the public file set that `tools/site-publish.filter` defines. `dist/` is uploaded as an artifact with `include-hidden-files: true`.
- `publish-aws` assumes an IAM role through OIDC. `tools/prepare_s3_sync.py` rewinds the mtime of files whose MD5 matches the object already in the bucket, so `aws s3 sync` skips them and uploads only what changed. The sync runs assets first: one pass uploads everything except HTML, then a full pass with `--delete` uploads the HTML and removes objects that are gone. A page therefore never arrives before the asset version it names, which would let the edge cache old bytes under the new `?v=` key. The job then invalidates CloudFront.
- `publish-azure` logs in with an Entra federated credential (OIDC) and runs `az storage blob sync` into the `$web` static-website container, in the same order: assets first, then a full sync that uploads the HTML and prunes.
- `publish-gcp` builds the `Dockerfile` from a fresh checkout. Its first stage runs the same `tools/stage_site.sh`. The job scans the image with Trivy and fails on a fixable HIGH or CRITICAL finding, pushes the image to Artifact Registry and deploys a Cloud Run revision. The scan runs before the push and the deploy, so a failing image is never published. When the commit's image is already in Artifact Registry (a QA promotion or a rerun), the job pulls and scans that image instead of building one. The deploy names the image by digest, so the bytes that were scanned are the bytes that run. Authentication is Workload Identity Federation, with no stored key.
- `purge-cloudflare` runs only after all three origins are updated. It clears the edge cache, then checks the live site against the repo: it re-derives every versioned asset's SRI hash from what the edge and each origin serve, runs `tools/check_edge_headers.py` to compare the security headers at the edge, at the CloudFront origin and at the Cloud Run origin with `infra/terraform/cloudflare/rules.tf`, and runs `tools/check_robots_parity.py` to compare the served `robots.txt` with the repo's copy, at the edge and at each origin. Any mismatch fails the deploy. The header check exists because the Cloudflare ruleset carries `ignore_changes = [rules]`, so a header edit can pass `terraform apply` and change nothing. The `robots.txt` check exists because a Cloudflare dashboard setting can add a managed block ahead of the origin's file, and Terraform does not declare that setting.

**What housekeeping does, in order.** `site-update-deploy.yml` starts on the same push. The parts that touch other sites run first, in two jobs that hold no secret: `check-links` runs the safety scan (step 2) and follows the redirects for step 3, and `capture-previews` makes the images for step 10. The `commit-housekeeping` job holds the key that can push. It takes their results as untrusted data ([SECURITY.md](SECURITY.md#outside-content-with-no-model-update-newsyml-and-normalize-urlsyml) says how) and commits to `main` after each step whose script changed something:

1. Re-stamps SRI hashes and `?v=` cache-bust keys (`update_sri.py`).
2. Scans every URL for safety (`tools/check_all_site_urls.py`). An unsafe URL stops every step but the first.
3. Normalizes URLs: strips tracking parameters, upgrades `http` to `https`, resolves redirects (`tools/normalize_urls.py`).
4. Regenerates the `VideoObject` JSON-LD on `presentations.html` (`tools/update_presentations_schema.py`) and carries each recording onto its recap (`tools/sync_recap_videos.py`).
5. Stamps the next session date (`tools/sync_next_session.py`).
6. Rebuilds the meetings search index (`tools/build_meetings_search_index.py`).
7. Copies the cloud headlines on `news.html` into `news-archive.html` and drops the ones past its cut-off (`tools/sync_news_archive.py`).
8. Refreshes `<lastmod>` dates in `sitemap.xml` from git history (`tools/update_sitemap.py`).
9. Checks that every news source has a banner image (`tools/check_news_banners.py`).
10. Generates preview images for new cards (`tools/generate_preview.py`), optimizes them, writes their WebP siblings and records them in `preview-mapping.json`. It then points each card's image at the mapped file and adds the image to a card that has none. `tools/wrap_img_webp.py` wraps a card image in `<picture>` once its WebP sibling exists.

**The deploy and housekeeping run at the same time, and the deploy does not wait.** Both start on the same push, in different concurrency groups. Housekeeping commits carry a CI-skip marker, so whatever housekeeping generates misses the publish that triggered it. The deploy therefore derives what it can for itself: its build re-stamps SRI, regenerates the meetings search index and the presentations `VideoObject` schema, and stamps the next session date before staging, so `dist/` is consistent whichever workflow finishes first. `tools/update_sitemap.py` is deliberately not run in the deploy. It reads commit dates from `git log`, and on the deploy's shallow checkout every path would resolve to the same commit, so every date would come back identical: a plausible wrong answer, not an error. It stays in housekeeping, where the clone is already deep, and its output ships with the next deploy. New preview images are the one thing the deploy cannot regenerate, so when housekeeping pushes previews its `redeploy-for-previews` job starts `deploy.yml`.

**Three things about this pipeline fail without an error.** CLAUDE.md has each rule with its reason and a command that checks it:

1. A deploy path filter that does not cover a published file. The push looks fine and the change waits for an unrelated commit ([Path filters must cover everything `stage_site.sh` publishes](CLAUDE.md#path-filters-must-cover-everything-stage_sitesh-publishes)).
2. A file the publish filter should exclude and does not. `tools/site-publish.filter` is a deny-list, so anything no rule names is public on all three origins ([How each origin gets its files](CLAUDE.md#how-each-origin-gets-its-files)).
3. A fix made by housekeeping. Its commits do not start a deploy, so what it fixes reaches production only with the next real deploy ([Never put a CI-skip token in a commit message](CLAUDE.md#never-put-a-ci-skip-token-in-a-commit-message)).

### How Key Features Work

**Dark Mode**
- CSS: Uses `[data-theme="dark"]` selectors in `style.css` to override colors
- CSS: A matching `@media (prefers-color-scheme: dark)` block handles a dark operating system before any script runs. That block is generated from the `[data-theme="dark"]` rules by `tools/sync_dark_branch.py`, so write dark rules in the toggle branch only
- JS: Toggle button in `main.js` sets `data-theme` attribute on the `<html>` element
- Preference is saved to `localStorage`
- JS: `theme.js` is a separate script, the first one in `<head>`, above the stylesheet. It reads that `localStorage` value and stamps `data-theme` for a visitor whose stored choice differs from their operating system. It also carries the Do Not Track and Global Privacy Control opt-out for analytics, which is why it comes ahead of every other script
- The tag is deferred, so it does not block rendering. The cost is that such a visitor can see the operating system's theme for a moment before the stamp lands. A visitor who never used the toggle is not affected: the `prefers-color-scheme` block needs no script
- It is a file and not a few lines in the page because the CSP drops an inline `<script>` (see below), and it is not part of `main.js` because `chat-resources.html` loads the analytics counter without `main.js`. `tools/add_theme_script.py` stamps the tag into every page and `validate-html.yml` gates on `--check`, so a new page cannot ship without it

**Hover Tooltips** (the `resources-*.html` category pages)
- Each `.resource-card` has a `data-tooltip` attribute with an extended 2-3 sentence description
- A single reusable `<div class="resource-tooltip">` is appended to `<body>` by `initTooltips()` in `main.js`
- Event delegation on `#main-content` (mouseover/mousemove/mouseout) with a 300ms show delay
- Tooltip positions near the cursor and flips direction when close to viewport edges
- Hidden on touch devices via `@media (hover: none) and (pointer: coarse)`
- Dark mode styled via `[data-theme="dark"] .resource-tooltip`
- Tooltip text is NOT used by the in-page filter, but `build_search_index.py` *does* index it (`TOOLTIP_RE` in `emit_card_docs`), so a term that appears only in a tooltip is findable from site search and not from the box on the page itself
- The tooltip is mouse-only: `initTooltips()` binds mouseover/mousemove/mouseout and nothing else, and `aria-describedby` is set only while hovering. Touch users are excluded by CSS on purpose, keyboard users by omission. The `data-tooltip` text on every category page is downloaded with the page, and only pointer users can read it

**Search & Filtering** (two different mechanisms)
- *On a category page*: `main.js` reads that page's cards from the DOM and filters on title, description and tags. The input keeps `id="searchInput"` precisely so this existing code attaches with no change
- *On the `resources.html` hub*: there are no cards to filter, so `resources-hub.js` searches **across every category** by fetching `resources-index.json` (a compact row per card, loaded lazily on first focus) and rendering matches. Its input is `#resourceSearch`, deliberately a different id so `main.js`'s card filter does not bind to a page with no cards
- `resources-hub.js` also forwards old `/resources.html#card-<slug>` deep links to whichever category page now holds that card, using the same file. A fragment never reaches the server, so this cannot be a redirect
- All client-side, no server needed

**Code Blocks** (every page that carries one)
- The markup is `<div class="code-block" data-lang="..."><pre>...</pre></div>`. `tools/stamp_code_langs.py` classifies each block and writes the `data-lang`; `validate-html.yml` gates on `--check`, so a new block cannot ship unlabelled
- The **language label is CSS**, not an element: `.code-block[data-lang]::before` renders `attr(data-lang)`. A reader with JavaScript off still sees whether a block is shell or a policy file. Only the copy button needs script. Same reasoning as the `<noscript>` nav fallback: localhost and a modern browser are not the only ways this site gets read
- `initCodeBlocks()` in `main.js` adds the copy button and runs `highlightCode()`, a dependency-free highlighter covering bash, yaml, json, rego, hcl, sql, python, xml, cedar, yara, and cel, plus the SIEM query languages of the `howto/` detection guides: spl, kql, esql, eql, yara-l, sumo logic, and datadog. Its `CODE_LANGS` list must stay in step with the stamper's `KNOWN`, and `--check` fails on a language `main.js` cannot render. `KNOWN` also holds labels `main.js` shows without colouring: text, regex, logs insights, cloud logging, cql, vql, jmespath, condition and cloud siem
- The SIEM languages are all pipelines of `|`, which would otherwise fall through to bash, and several share commands (`| where`, `| sort`, `| lookup`), so each is recognised only by something no other language here writes: `summarize` or `project` for KQL, capitalised `| STATS` after a `FROM` for ES|QL, `_sourceCategory=` or `| json` for Sumo Logic, `index=` or `| stats` for SPL, an `events:` section for YARA-L (tested before YARA, which would claim it), a bare lower-case command (`filter`, `stats`, `fields`) on the first line for CloudWatch Logs Insights, and `log_id(` or a `jsonPayload.`/`protoPayload.` comparison for the Cloud Logging query language. A shell command that carries a query (`curl ... -d 'index=x | stats count'`) stays bash. `--check` classifies planted blocks (`SELF_TEST`) before the real pages and refuses a verdict if any comes back wrong. When changing a rule, diff every existing block's classification before and after
- Copy puts the exact code on the clipboard with none of the button's own text in it. Highlighting alters no character of any block
- The copy button sits in the header bar. Blocks with no bar (`data-lang="text"`, the `<br>` shape and `pre.code-block`) reserve an empty band across the top instead, so the button never covers code at any width or scroll position. The bar, the band and the button share one height, `--cb-bar` (44px on touch devices). The band is dropped where there is no button: with JavaScript off, and in print. To check, intersect each button's rect with `Range.getClientRects()` over the block's text, character by character, at 375 and 1280, with and without touch emulation
- **Do not add a regex heuristic to the classifier.** Every version of one also matched shell scripts, scanner output, and a directory tree. The exceptions are named in `OVERRIDES` instead, keyed by a hash of their content, so editing such a block fails `--check` loudly rather than silently dropping its override
- Code blocks **scroll** rather than wrap, since wrapped code misrepresents it. Inline `<code>` in prose does break, which is a separate rule: without it a long dotted path overflows a 375px viewport
- The older `<br>`-based blocks are deliberately unstamped: some of them are not code at all (an email template, a resume line, a feed URL), so a language label would be a lie. They still get a copy button

**Reading Aids** (`main.js`, all progressive enhancement)
- `initHeadingAnchors()` adds a linkable anchor to each section heading
- `initTocScrollSpy()` highlights the current section in a page's table of contents
- `initBackToTop()` adds the back-to-top control
- `initExerciseControls()` adds one button that opens or closes every exercise answer on the `howto/` guides
- All four enhance markup that already worked without them; none is required for the page to be readable

**SRI Hashes & Cache Busting**
- Every tag that loads a shared CSS or JS file carries `integrity="sha384-..."`, a fingerprint of the file. The browser refuses a file that does not match
- A query string such as `?v=d2217342` changes when the file changes, so browsers and the edge cache fetch the new copy
- `update_sri.py` writes both. The deploy runs it on every build, and housekeeping commits the result on `main`
- To work on an asset locally, see [Changing a shared asset](#changing-a-shared-asset). [tools/UPDATE_SRI_README.md](tools/UPDATE_SRI_README.md) has the details, and [vendor/README.md](vendor/README.md) covers the third-party files, one of which is patched

**Site-wide Search** (`search.html`, MiniSearch)
- `tools/build_search_index.py` walks every root page and each page directory at deploy time and emits one entry per `<section id="…">`, one per glossary `<dt id="term-…">` and one per resource card to `search-index.json`. The same run writes `resources-index.json`, the file the hub's search box reads
- The index ships with the static site; `search-init.js` loads it when the search field gets focus, which the script gives it as the page opens (a keystroke or a `?q=` link also starts the load), and feeds it into [MiniSearch](https://lucaong.github.io/minisearch/) (self-hosted at `vendor/minisearch-*.min.js` with SRI)
- `search-synonyms.json` provides acronym ↔ expansion mappings (`NHI ↔ non-human identity`, `CIEM ↔ cloud infrastructure entitlement management`, etc.), expanded at both index-time and query-time so `NHI` matches docs that only spell out "non-human identity" and vice versa
- Results return with section anchors (`iam.html#nhi`), grouped by URL, with a "+ N more sections on this page" sublist when multiple sections of one page match
- `search.css`, `search-init.js`, and the vendored MiniSearch are external files (not inline) because the site's strict Content-Security-Policy blocks inline styles and scripts; CSP is `script-src 'self'` with no `unsafe-eval`, no `unsafe-inline`, no `wasm-unsafe-eval`
- The search page has a 60-second `Cache-Control` cap so CSS tweaks propagate fast during iteration
- To add a new acronym/alias: edit `search-synonyms.json`, run `python3 tools/build_search_index.py`, ship

**Scheduled content**

Content that arrives on a timer is documented beside the tool that fetches it:

- News: [tools/UPDATE_NEWS_README.md](tools/UPDATE_NEWS_README.md)
- The session calendar: [tools/SYNC_CALENDAR_README.md](tools/SYNC_CALENDAR_README.md)
- Meeting recaps: [tools/ADD_MEETING_README.md](tools/ADD_MEETING_README.md) and [tools/BACKFILL_ZOOM_SUMMARIES_README.md](tools/BACKFILL_ZOOM_SUMMARIES_README.md)
- The weekly resources bot: the header of `.github/workflows/update-resources.yml`. It adds cards to the `resources-<category>.html` pages only: nothing else the model writes reaches the pull request, and auto-merge is off when it wrote anything else. `tools/vet_new_resources.py` drops a new card whose link does not load or that matches `tools/removed_resources.json`, so a resource you remove for good needs an entry there
- Reading list staleness: [tools/CHECK_READING_LIST_STALENESS_README.md](tools/CHECK_READING_LIST_STALENESS_README.md)

---

## SEO Conventions

The site is written to be found by people searching for cloud security topics, and the conventions below keep it that way. `tools/run_seo_audit.py` checks the mechanical ones every week (title and description, canonical, heading order, the social card, JSON-LD validity, page weight, sitemap agreement). The rest are checked by review, so follow them when adding pages or editing existing ones.

### Page metadata

- **`<title>`**: the pattern is `Topic - Cloud Security Office Hours` (or `Topic - CSOH` on shorter pages). Front-load the topic, keep it between 30 and 65 characters, the range the SEO audit accepts.
- **`<meta name="description">`**: 100 to 165 characters, the range the SEO audit accepts (Google truncates near 155, so put the point first). Front-load "cloud security" + the page's distinct angle. Don't pad.
- **Canonical**: every page must have `<link rel="canonical" href="https://csoh.org/PAGE.html">`.
- **Open Graph / Twitter Card**: set both `og:title`/`og:description` and `twitter:title`/`twitter:description`. The OG description has no length rule, but keep it tight.

### Headings

- **One `<h1>` per page.** Place it inside the hero (`<section class="hero hero--compact">` or `<section class="hero">`). The hero CSS already styles both `h1` and `h2` identically, so use `<h1>`.
- **The `<h1>` must include cloud-security keywords**, for example `Cloud Security Resources`, not `Resources`. The page title should match what someone would Google.
- **Do NOT put `<h1>` in the logo.** The logo is `<div class="logo-title">CSOH</div>` (a div, not a heading), the same on every page. Don't change this back to `<h1>`.
- **Subsequent headings** are `<h2>` (section heads), then `<h3>` (subsections). Don't skip levels. TOC blocks (`<div class="toc">`) must use `<h2>`, never `<h3>`, since they sit directly under the page `<h1>`.

### Images

Every `<img>` needs descriptive attributes, because search engines and Core Web Vitals both care:

- **`alt`**: descriptive, never `alt="Preview"` or generic placeholders. For card thumbnails generated by `submit_resource.py` / `submit_ctf.py` / `update_news.py`, the alt is derived from the resource name automatically. If you hand-author a card, follow the same pattern: `alt="Resource Name preview"`.
- **`loading="lazy"`** on every below-the-fold image. The only exceptions are hero images (`class="hero-img"`), which should use `loading="eager"` so the LCP isn't deferred.
- **`decoding="async"`** on every image, including hero images.
- **`width` / `height`** attributes on hero images and any image with a known intrinsic size, to prevent CLS. Card preview images carry neither: CSS `aspect-ratio` reserves their box.
- **OG / social-card images** (`og:image`, `twitter:image`) must be the per-page `img/og/<page>.jpg` (1200×630), never `banner.png` (1200×400, wrong aspect ratio for social cards).

### Adding a new page

When you add a new HTML page, do all of the following. The gates catch some omissions, not all of them:

1. Copy an existing page that's structurally similar (e.g., `what-is-cloud-security.html` for an article-style pillar page; `resources-security-tools.html` for a card directory).
2. Write a meta description of 100 to 165 characters, front-loaded with cloud-security keywords.
3. Use a `Topic - Cloud Security Office Hours` title.
4. Set `<link rel="canonical" href="https://csoh.org/yourpage.html">`.
5. Add a `BreadcrumbList` JSON-LD block naming the same pages, in the same order, as the visible `<nav class="breadcrumb-nav">` (`Home > Your Page`, or `Home > Parent > Your Page`). `check_jsonld.py` fails the build when the two differ; the labels may.
6. Add a single keyword-rich `<h1>` in the hero.
7. **Add the page to `sitemap.xml`** (a new `<url>` block). `update_sitemap.py` only refreshes `<lastmod>` for entries already in the sitemap. It does not discover new pages.
8. **Add the page to the nav** (`<ul class="dropdown-menu">` or mega-menu column) through `tools/sync_chrome.py`, never by hand. Every page carries its own copy of the nav, and the script stamps them all from one definition. Pick the right slot:

   - **Learn** (3-column mega-menu):
     - **Foundations**: orientation pages (what-is, shared responsibility, CSPM vs CNAPP, best practices, vendor landscape, glossary, FAQ)
     - **By Cloud**: AWS / Azure / GCP hubs and the AWS-vs-Azure-vs-GCP comparison
     - **The subject**: learning path, solo builder path, how-to hub, IAM, workloads, detection & response, logging & telemetry, working a finding, software supply chain
     - Everything else (workloads, domains, governance, AI, and the dogfooded site-build pages) lives on `topics.html`, reached by the menu's "Browse every topic" row. Site-build pages are listed under `topics.html#build`. Those the nav links directly, "How We Deploy" and "How We Secure It", sit in the Community menu's Connect column.
   - **Resources** (dropdown): catalog filters, CTFs, reading list, chat resources, contribute
   - **Threat Intel** (dropdown): news, threat research, breach kill chains, the kill chain index, kill chain slide decks, year in review only. Practice pages (Cloud SOC, detection, IR, pentesting) and CTFs stay on `topics.html` / Resources.
   - **Careers** (3-column mega-menu): Getting Started / Engineering Roles / Specialist & Field Roles
   - **Community** (4-column mega-menu): Live / Archive / Session Digests / Connect

   Session-digest pages (`what-practitioners-think-*.html`) are one column under Community ("Session Digests"), with the hub page as `mega-featured`.

   The canonical nav **and** footer are generated by `tools/sync_chrome.py`. Edit `CANON_NAV` / `CANON_FOOTER` there, then run `python3 tools/sync_chrome.py` from the repo root. It regenerates `<nav>` and `<footer>` on every page of the site (every `.html` file that `tools/site_pages.py` lists, at the repo root and in each page directory), handles `../` prefixes for subdirectories, re-applies `aria-current="page"` + active dropdown state per file, and is idempotent. `python3 tools/sync_chrome.py --check` is a gate in `validate-html.yml`, so a hand edit to a nav or footer fails the pull request.
9. **Add the page to `TARGET_PAGES` in `tools/crosslink_pages.py`** so glossary terms get linked on it, or to `DELIBERATELY_UNLINKED` in the same file if it should carry none. `tools/check_crosslink_coverage.py` fails the pull request when a root page is in neither. Then link the new page only: a bare run of the script rewrites every target page, so keep your page and revert the rest, or import the module and call `crosslink_page()` on it.
   Only root-level pages are listed explicitly; `breaches/*.html`, `meetings/*.html` and `howto/*.html` are discovered through `SUBDIR_PATTERNS`. `portfolio/` and `homelab/` are deliberately **not** cross-linked, and neither is `breaches/beginner/`, whose pages link each term by hand where they define it. If you add another subdirectory, decide deliberately and add its glob there.
10. **If your new page has external `card-link` URLs** (resource cards with screenshots), add it to `card_pages()` in `tools/generate_preview.py`, and to the housekeeping workflow (`site-update-deploy.yml`): the page list of its "Wrap previews that now have a WebP sibling" step and the `git add` line of its "Commit and push preview images" step. Preview images are then generated for those URLs after merge. A new `resources-<category>.html` page needs none of this: each of those places already matches `resources-*.html`.
11. **Add the page to the `PAGES` list in `tools/generate_og_images.py`** with a short title, subtitle, and badge, then run `python3 tools/generate_og_images.py --pages yourpage.html`. This produces a 1200×630 social-card JPG at `img/og/yourpage.jpg` and points the page's `og:image`/`twitter:image` meta tags at it. The page needs those two tags already: the tool changes existing tags and adds none. Without this step the page falls back to `banner.png` (1200×400, wrong aspect ratio).
12. **Check the page is searchable.** The deploy rebuilds `search-index.json` on every build, so a pull request must not carry a regenerated copy. To check that your page is indexed, run the builder, look, and restore the file:
    ```bash
    python3 tools/build_search_index.py
    git checkout origin/main -- search-index.json
    ```
    Root-level pages are picked up automatically (minus `EXCLUDE_FILES`); `breaches/`, `breaches/beginner/`, `meetings/`, `howto/`, `portfolio/`, and `homelab/` are indexed page-level via `SUBDIR_TYPES` (`howto/`, `portfolio/`, and `homelab/` use type `guide`, which the search UI labels "Guide"). `portfolio/` and `homelab/` are still deliberately **not** glossary-cross-linked.
13. **Re-sync the site chrome, the counts and the What's New lists**:
    ```bash
    python3 tools/sync_chrome.py     # nav + header buttons + footer
    python3 tools/sync_counts.py     # numberOfItems, count markers, OG subtitles
    python3 tools/sync_whats_new.py  # whats-new.html, the home page's short list, whats-new.xml
    ```
    `sync_chrome.py --check` is a gate in `validate-html.yml`. So is `sync_whats_new.py --check`: a page that carries `datePublished` in its structured data is an entry in those lists, so commit the files the tool rewrote. No workflow runs `sync_counts.py --check`: `update-counts.yml` runs the fixer on `main`, weekly and when a count source changes. Run it yourself when your page adds or removes cards, so the pull request shows the right numbers.
14. Add the page to the repo map in `ARCHITECTURE.md` and to the project tree in `README.md`. `tools/check_readme_coverage.py` fails the pull request until the page is named in both. If readers will visit the page, also describe it in `README.md`: a row in the matching Featured Guides table and an entry under Website Pages. No gate checks that part.
15. Leave SRI stamps to the deploy, which re-stamps every page. Run `python3 update_sri.py` only when your local preview needs it, and keep the restamped pages out of the pull request.
16. **Run the gates** listed under [Automated Checks](#automated-checks-run-by-ci-on-your-pr) before you push.
17. **Verify structural SEO**: run `python3 tools/run_seo_audit.py --dry-run` and check the new page doesn't introduce critical issues or warnings. The weekly cron will catch any regression on Monday and open a tracking issue, but local verification on your PR is faster.

### Cross-linking

- Inside the body of educational pages, link to the glossary, CTFs, breach kill chains, and pillar pages with **keyword-rich anchor text** ("cloud security CTF challenges", not "click here").
- The hub-and-spoke pattern matters for SEO: `what-is-cloud-security.html` is the hub; pillar pages, glossary, CTFs, breach kill chains, certifications, and learning path are spokes that link back to the hub. Don't break this when refactoring.

### Tracking SEO performance

Three signals, from inside the repo outward:

- **The structural audit.** `tools/run_seo_audit.py` checks every indexable page each week and writes a report and a scorecard row under `seo-audits/`. See [tools/RUN_SEO_AUDIT_README.md](tools/RUN_SEO_AUDIT_README.md).
- **PageSpeed Insights.** `tools/check_pagespeed.py` records lab scores for the homepage each week in the same scorecard. It scores light mode on the homepage only. See [tools/CHECK_PAGESPEED_README.md](tools/CHECK_PAGESPEED_README.md).
- **Google Search Console.** Real search and real-user data, outside the repo. It is described below.

#### Google Search Console

<https://search.google.com/search-console> → property `csoh.org` (verified via `google66d489593949bd4c.html` in the repo root).

Four reports to check on a recurring cadence:

| Report | Path | Cadence | What to do |
|---|---|---|---|
| **Performance** | Reports → Performance → Search results | Weekly | Set comparison to "Last 28 days vs previous period." Sort queries by impressions. Pages in positions 5-15 with cloud-security terms = your low-hanging-fruit list for content tweaks. High impressions + low CTR = improve title/meta description. |
| **Pages (Indexing)** | Indexing → Pages | After every deploy | Confirm nothing landed in "Page with redirect" (an edge redirect rule catching a live page) or "Crawled - currently not indexed." Anything in "Excluded by 'noindex' tag" should match what we deliberately noindex (`chat-resources.html`). |
| **Sitemaps** | Indexing → Sitemaps | One-time submit | Submit `https://csoh.org/sitemap.xml` once. After that GSC shows submitted-vs-indexed gap automatically. |
| **Core Web Vitals** | Experience → Core Web Vitals | Monthly | Real Chrome user data (CrUX). LCP < 2.5s, INP < 200ms, CLS < 0.1. This is the data the codebase audit can't see: only real users generate it. |

**Set up GSC email alerts** under Settings → Email preferences. GSC will email you when coverage drops or new errors appear.

After every deploy that touches HTML structure or the redirect rules in `infra/terraform/cloudflare/rules.tf`, spot-check live URLs in the **URL Inspection** tool (top search bar in GSC): paste a URL, click "Request Indexing" if you want Google to re-crawl sooner than its default cadence (~days).

#### When the signals disagree

- **Codebase scorecard says 100, PSI says a category dropped** → something at the live-site layer is being injected or rewritten that the source HTML doesn't reflect. Common culprits: Cloudflare Browser Insights injecting a beacon script (keep it disabled); Cloudflare's "Managed robots.txt" appending `Content-Signal:` directives Lighthouse's parser doesn't recognize.

- **Codebase scorecard says 100, GSC says traffic dropped** → something at the server/CDN/redirect layer is undoing what the HTML claims, for example a stale edge redirect sending visitors away from a page whose HTML carries the right canonical.

Always trust the live-site signals (PSI + GSC) over the codebase scorecard. The codebase scorecard tells you what *should* be true; PSI and GSC tell you what *is* true.

---

## Troubleshooting

**Server won't start: `Address already in use`**
```bash
# Use a different port
python3 -m http.server 8092
```

**Changes not showing up**
- Hard refresh: Ctrl+Shift+R (Windows/Linux) or Cmd+Shift+R (Mac)
- Or open in an incognito/private window

**Python not found**
- Try `python` instead of `python3`
- Install from [python.org](https://python.org) if needed

**Git push rejected**
- Make sure you're on a feature branch, not `main`
- Pull latest: `git pull origin main` then rebase your branch

**The site is unstyled, or a script does nothing, after you edited a shared file**
- The page still names the old SRI hash, so the browser refused the file. Run `python3 update_sri.py` and reload
- The browser console shows the reason: an `integrity` error names the file

**It works locally and breaks in production**
- The quick preview sends no Content-Security-Policy. Run `python3 tools/check_csp.py`, or preview with `docker compose up --build` (see [Run it the way production serves it](#run-it-the-way-production-serves-it))

---

## Need Help?

- **How the parts fit:** [ARCHITECTURE.md](ARCHITECTURE.md)
- **Contributing guide:** [CONTRIBUTING.md](CONTRIBUTING.md)
- **Rules that fail silently:** [CLAUDE.md](CLAUDE.md)
- **Mailing list:** [Sign up](https://csoh.kit.com/39feb4f397) to get the Friday Zoom link and bring questions live
