# check_lighthouse.py

Runs [Lighthouse](https://developer.chrome.com/docs/lighthouse) against a representative sample of pages and asserts SEO / accessibility / performance / best-practices thresholds. It prints a pass/fail table and exits non-zero if anything misses its target.

It is a hand tool for checking several pages, or a local preview, before a deploy: no workflow runs it. The weekly automated check is [`check_pagespeed.py`](CHECK_PAGESPEED_README.md), which measures the home page through the PageSpeed Insights API.

## Why

Real audits beat hunches. We've added meta tags, schema, lazy-loading, WebP, resource hints - but a one-line CSS regression or a giant un-optimized image can quietly tank the score. Lighthouse runs the same checks Google Search Console uses, so this is the closest proxy we have to "what does Google think of this page right now."

## Install (once)

```bash
npm install -g lighthouse
```

The script will fall back to `npx --yes lighthouse` if the global binary isn't installed (slower first run).

## Usage

```bash
# Default sample against production
python3 tools/check_lighthouse.py

# Audit local preview
python3 tools/check_lighthouse.py --base http://localhost:8000

# Audit a specific list of pages
python3 tools/check_lighthouse.py --pages / /resources-security-tools.html

# Relax thresholds (default: perf≥80 a11y≥95 best≥90 seo≥95)
python3 tools/check_lighthouse.py --perf 70
```

## Default sample

The default sample picks one of each kind of page:

- `/`: homepage
- `/what-is-cloud-security.html`: pillar page
- `/cspm-vs-cnapp.html`: comparison pillar
- `/resources-security-tools.html`: a resources category page, made of resource cards
- `/cloud-security-certifications.html`: pillar with FAQ schema
- `/breaches/capital-one.html`: per-breach page
- `/github-actions.html`: internal docs page

Pass `--pages` to override. That list is `DEFAULT_SAMPLE` in the script, and the script is the source of truth for it.

## Options

- `--base URL`: the site to audit (default `https://csoh.org`).
- `--pages ...`: the pages to audit, in place of the default sample. Give each one as a path that starts with `/`, which is appended to `--base`, or as a full URL, which is used as it is.
- `--perf N`, `--a11y N`, `--best N`, `--seo N`: the lowest passing score for each category.

The exit code is 0 when every page meets every threshold, 1 when a page misses one or Lighthouse fails on it, and 2 when Lighthouse is not installed. No workflow runs this script, so it is a check you run by hand.

## Output

```
→ https://csoh.org/
  perf= 92 a11y= 98 best= 96 seo=100  ✓
→ https://csoh.org/resources.html
  perf= 78 a11y= 96 best= 96 seo=100  ✗ below: performance

========================================================================
page                                                    perf a11y best  seo
------------------------------------------------------------------------
/                                                         92   98   96  100
/resources.html                                           78   96   96  100 ✗
========================================================================

✗ One or more pages missed thresholds.
```

## Targets and why they're set where they are

- **SEO ≥ 95** - meta tags, structured data, crawlability are non-negotiable. Anything less means we're losing free traffic.
- **Accessibility ≥ 95** - both ethical and an SEO ranking factor; aria/contrast/labels matter.
- **Performance ≥ 80** - strict 90+ would make the card-heavy resource pages noisy. 80 catches major regressions without flagging "many cards = big DOM" as a bug.
- **Best practices ≥ 90** - security headers, no console errors, https everywhere.

Override per-run with `--seo`, `--a11y`, `--perf`, `--best`.
