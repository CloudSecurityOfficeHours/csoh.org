# ⏱ PageSpeed Insights Checker

Runs Google PageSpeed Insights against `csoh.org` (mobile + desktop in parallel) and appends a row to `seo-audits/SCORECARD.md`.

## Why

The internal SEO audit (the structural one tracked at the top of SCORECARD.md) is measured from inside the codebase. PSI is the only way to capture the synthetic-lab signal Google actually surfaces - Lighthouse Performance/Accessibility/Best Practices/SEO scores plus the lab-measured Core Web Vitals (LCP, CLS, TBT, FCP, Speed Index). Running it after every meaningful change keeps the second half of SCORECARD.md current.

## One-time setup: API key

The PSI v5 API rejects unauthenticated requests (anonymous quota = 0). A free API key takes ~30 seconds:

1. Go to [console.cloud.google.com/apis/credentials](https://console.cloud.google.com/apis/credentials).
2. Create a new project if needed, then **Create Credentials → API key**.
3. Restrict the key to "PageSpeed Insights API" (optional but recommended).
4. Export it:

```bash
export PSI_API_KEY=AIza…
# Or stash it in your shell profile so it sticks
```

No quota cost for typical hobby use - the default per-project quota is 25,000 queries/day.

## Usage

```bash
# Default: hit https://csoh.org/ on mobile + desktop, append a SCORECARD row
python3 tools/check_pagespeed.py

# Different URL (any page on the site)
python3 tools/check_pagespeed.py --url https://csoh.org/glossary.html

# Print results, don't touch the scorecard
python3 tools/check_pagespeed.py --dry-run

# Just the markdown row (useful for piping into a PR comment / CI summary)
python3 tools/check_pagespeed.py --quiet

# Write the row to a file and leave the scorecard alone
python3 tools/check_pagespeed.py --dry-run --row-file row.txt

# Append a row written that way, after checking it (no key, no request)
python3 tools/check_pagespeed.py --take row.txt
```

Output is the four 0-100 category scores per strategy plus a one-line Core Web Vitals summary for the Notes column. The Notes column also carries Google's real-user figures for the site (CrUX, the Chrome User Experience Report) when Google has enough traffic data to publish them, and the ID of each Lighthouse audit that kept Accessibility, Best Practices or SEO below 100.

### Flags

- `--url URL`: the page to test (default `https://csoh.org/`).
- `--api-key KEY`: the PSI API key. The default is the `PSI_API_KEY` environment variable. With neither set, the script exits 2 before it makes a request.
- `--dry-run`: print the results and leave `seo-audits/SCORECARD.md` unchanged.
- `--quiet`: print only the Markdown row. It still appends the row to the scorecard, so add `--dry-run` when you only want the row.
- `--row-file FILE`: also write the row to `FILE`.
- `--take FILE`: append the row in `FILE` to the scorecard. It must be one line in the form this script writes, dated today or yesterday (UTC), with a note that holds no link, mention or markup. Anything else is refused with exit code 1 and nothing is written.
- `--self-test`: run the planted rows for `--take`. Lint runs it.

## When to run

[`check-pagespeed.yml`](../.github/workflows/check-pagespeed.yml) runs it every Monday at 14:00 UTC, from the Run workflow button, and when a push to `main` changes the script or the workflow. Its first job reads the key from the `PSI_API_KEY` repository secret, runs PSI and hands over one row. Its second job holds the key that can push. It checks the row with `--take`, opens a pull request with it, and opens an issue when a score regressed against the previous row (the thresholds are in the workflow). [`run_seo_audit.py`](RUN_SEO_AUDIT_README.md) runs 15 minutes later and reads the newest PageSpeed rows: its Performance and Mobile & Accessibility scores are the lower of its own figure and PageSpeed's.

By hand:

- After any change that could affect rendering (CSS, JS, images, layout-shift sources, render-blocking resources).
- Weekly is fine for steady-state monitoring - the score moves slowly absent code changes.
- Pair with a Google Search Console check so you see both the synthetic lab data (PSI) and the real-user CrUX data side by side.

## Requirements

- [Python version and how tools are run](README.md#running-the-tools)
- Standard library only
- A free PSI API key in `$PSI_API_KEY`
