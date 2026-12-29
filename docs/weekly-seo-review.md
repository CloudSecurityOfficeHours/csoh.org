# Weekly SEO review

The procedure for the scheduled agent session that reviews a few pages in depth
each week for SEO (search engine optimization). The structural audit is
separate: `run-seo-audit.yml` runs `tools/run_seo_audit.py` and owns the
scores. This review covers what a script cannot judge, and it does not score
anything.

No workflow in `.github/workflows/` starts this review, and the repo does not
hold the session's schedule or its own prompt (the "routine" in step 6). Those
are set up where the session is scheduled.

It is an audit. Do not fix what you find, and change nothing outside
`seo-audits/`.

## 1. Pick three pages

Take them from this pool:

- **Pillar:** `index.html`, `cloud-security-best-practices.html`,
  `cloud-security-certifications.html`, `what-is-cloud-security.html`,
  `shared-responsibility-model.html`, `cspm-vs-cnapp.html`, `learning-path.html`,
  `kevin-mitnick.html`, `breach-timeline.html`, `github-actions.html`
- **Hub:** `resources.html`, `conferences.html`, `ctfs.html`, `glossary.html`,
  `meetings.html`, `news.html`, `faq.html`, `threat-research.html`,
  `presentations.html`, `sessions.html`

Read the `**Pages Reviewed**` line of each `seo-audits/*-review.md`. Take pages
that have never been reviewed first, in the order above, then the ones reviewed
longest ago. If Search Console data is available (step 3), one of the three can
instead be the page with the most impressions and a weak click rate.

## 2. Read each page in full

Read the whole file, not a script's summary of it. For each page, answer:

- **Search intent.** What would someone type to land here? Does the title promise
  it, and do the first two paragraphs answer it?
- **Content.** What would that reader still have to look up elsewhere? Is
  anything out of date? Name the source for any factual correction, or mark it
  `UNVERIFIED`.
- **Overlap.** Does another page on the site compete for the same search?
- **Internal links.** Which related pages should link here and don't? Which links
  use vague text?
- **Structured data.** Does the JSON-LD type fit, and does it state only what the
  page shows?

Quote the text each finding is about, and grep for the quote before you write it
down. Check `docs/agent-lessons.md` for settled decisions, and do not raise them
again.

## 3. Use Search Console data if it is there

If the session has a tool that reads Search Console for csoh.org, compare the
last 28 days with the 28 before. Report the queries and pages that moved most,
pages with many impressions and few clicks, and pages Google has not indexed.
If there is no such tool, write "Search Console: not connected" and move on.
Never estimate rankings or traffic.

## 4. Check the structural audit ran

Read the newest rows of both tables in `seo-audits/SCORECARD.md`: the Internal
SEO audit table, which `run-seo-audit.yml` appends to, and the PageSpeed
Insights table, which `check-pagespeed.yml` appends to. Both run on Mondays.
The review runs before Monday's workflows, so the newest rows should be about
a week old. If either is more than 8 days old, its workflow has stopped: report
that first.

## 5. Write the report

Save `seo-audits/YYYY-MM-DD-review.md`, using the UTC date:

```markdown
# SEO Review - YYYY-MM-DD

**Pages Reviewed**: a.html, b.html, c.html
**Search Console**: summary, or not connected
**Structural audit**: latest score and its date

## Do first

The one to three changes most worth making, each with its page and reason.

## a.html

Findings, each with the quoted text and a suggested change.
```

Do not add a row to `SCORECARD.md`.

## 6. Commit and notify

Stage only the new report and commit it as `chore: weekly SEO review`. Put no
CI-skip marker in the message: the deploy filters already ignore `seo-audits/`.
Push the way the routine's own prompt says to.

Send a notification when "Do first" names something worth acting on, a workflow
has stopped, or the review could not run. Otherwise stay quiet.
