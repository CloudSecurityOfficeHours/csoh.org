# 🔍 Deterministic SEO Audit

Structural SEO audit of every indexable page, plus `robots.txt`, `sitemap.xml`, `manifest.json` and `feed.xml`. Writes a dated Markdown report under `seo-audits/` and appends a row to the Internal SEO audit table in `seo-audits/SCORECARD.md`. No API and no LLM.

SEO is search engine optimization. This audit covers what a script can decide: whether each page carries the structure a search engine reads. Whether a page answers what people search for is the job of the [weekly SEO review](../docs/weekly-seo-review.md), and speed on a real connection is measured by [`check_pagespeed.py`](CHECK_PAGESPEED_README.md).

## What it checks

**Critical**

- `<title>`, meta description, `og:image` or canonical missing
- canonical that is not the page's own URL
- any number of `<h1>` tags other than one
- JSON-LD that does not parse
- no responsive viewport meta
- `noindex` on a page not listed in `NOINDEX_OK`
- a sitemap entry that is not an indexable page
- `robots.txt` that blocks the whole site for any crawler, or does not name the sitemap
- `robots.txt`, `sitemap.xml`, `manifest.json` or `feed.xml` missing, or not parsing

**Warning**

- title outside 30 to 65 characters, or description outside 100 to 165
- a title or description shared with another page
- `og:image` that is the generic `banner.png`
- any missing Open Graph or Twitter Card tag, or missing robots meta
- a heading level skipped on the way down (H1 to H3)
- images with no `width`/`height`, unless their class is in `SIZED_BY_CSS`
- images after the first three that are not lazy-loaded
- a render-blocking script in `<head>`
- HTML over 1 MB before compression, half of the [2 MB Googlebot reads](https://developers.google.com/search/blog/2026/03/crawler-blog-post)
- generic alt text such as "Preview", or no `lang` on `<html>`
- a page no other page links to, or one missing from the sitemap, unless it is in `UNLINKED_OK`

**Opportunity** (reported, not scored)

- no JSON-LD
- more than 5% of images with missing or empty alt

The exceptions are constants at the top of [`run_seo_audit.py`](run_seo_audit.py), each with its reason.

## How it scores

Each check takes points from its category according to the share of pages affected:

    points lost = maximum x sqrt(pages affected / pages audited)

The maximum is 60 for a critical check and 20 for a warning. The square root keeps a problem on a few pages visible while a site-wide one stops at the maximum. Scores round down, so 100 means nothing was found.

There are five categories: Technical, On-Page, Content, Performance, and Mobile & Accessibility. The overall score is their average, rounded down.

Performance and Mobile & Accessibility are each the lower of this audit's own score and the latest mobile PageSpeed score. PageSpeed loads the home page only, so it can lower those scores but cannot vouch for the other pages. The report gives the date of the PageSpeed run and says so when it is stale.

**Changing the checks or the scoring?** Change `METHOD_LABEL` too. It becomes the link text in the scorecard, and a run is only compared with rows that carry the same label, so a stricter audit does not open a false regression issue.

## Self-test

Every run first plants one defect per check in a small synthetic site and exits 2 if any check stays silent, or if the clean site is reported. A new check needs a new row in `plants`.

## Usage

```bash
# Write the report and the scorecard row
python3 tools/run_seo_audit.py

# Print results, write nothing
python3 tools/run_seo_audit.py --dry-run

# Just emit the markdown scorecard row
python3 tools/run_seo_audit.py --quiet

# Planted cases only
python3 tools/run_seo_audit.py --self-test
```

`--quiet` changes what is printed, not what is written: it still writes the report and the scorecard row. Add `--dry-run` to write nothing.

The report is `seo-audits/YYYY-MM-DD.md`. When that day already has one, the next is `YYYY-MM-DD-auto-1.md`, then `-auto-2`, and so on.

Exit codes:

- `0`: no regression, or no earlier row with the same label
- `1`: the overall score dropped by 2 or more points, or critical issues rose
- `2`: the self-test failed, or the arguments were invalid

## Pages covered

Every page from `site_pages()` in [`site_pages.py`](site_pages.py), so a new directory is covered the day it appears. Google's verification stub is left out, and the pages in `NOINDEX_OK` are read for links but not scored.

## When it runs

`.github/workflows/run-seo-audit.yml` runs it every Monday at 14:15 UTC, opens a PR with the report and the scorecard row, and files an issue on a regression. The same workflow runs from the Run workflow button and when a push to `main` changes the script or the workflow. The PR is approved and merged without a person when nothing outside `seo-audits/` changed. That directory is not published, so the merge changes nothing on the live site.

The `self-tests` job in `.github/workflows/lint.yml` runs `--self-test` on every pull request and push to `main`, so a broken check is caught before Monday.

Run it with `--dry-run` locally after changing titles, schema, headings or social cards.

## Requirements

- [Python version and how tools are run](README.md#running-the-tools)
- Standard library only
- Run from the repo root, inside a git checkout.
