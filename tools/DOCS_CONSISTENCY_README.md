# `check_docs_consistency.py`

The mechanical half of the weekly documentation review. The judgment half lives
in `.github/workflows/weekly-docs-review.yml` and
[`docs_review.py`](DOCS_REVIEW_README.md); the standard both check against is
[`docs/EDITORIAL_STANDARDS.md`](../docs/EDITORIAL_STANDARDS.md).

```bash
python3 tools/check_docs_consistency.py            # list findings
python3 tools/check_docs_consistency.py --check    # CI gate, exit 1 on fixable drift
python3 tools/check_docs_consistency.py --fix      # apply
python3 tools/check_docs_consistency.py --report r.md
```

`--report -` prints the Markdown report instead of writing a file. `--check`
and `--fix` cannot be combined. The only thing `--fix` writes is a date in a
page's byline, and nothing else in the repository changes.

What runs it:

- `validate-html.yml` runs `--check` on every pull request, and on a push to
  `main` that changes a file the workflow reads.
- `weekly-docs-review.yml` runs `--fix` in its `mechanical` job when a push to
  `main` changes this script, `docs_review.py`, `deai_segments.py`, the
  standard or the workflow file, and opens a pull request
  (`docs-review/mechanical`) with whatever that fixed.
- `docs_review.py`, in the weekly run, calls `--fix` after each finding it
  applies, `--check` as one of its site gates, and `--report` to copy the
  "needs a human" list into the weekly pull request's description.

## Why it exists

Most documentation defects need no judgment. Paying a model to rediscover them
every week costs tokens, phrases the same problem differently each time, produces
site-wide PRs too large to review before `main` moves on, and buries the findings
that actually need a person. So anything decidable lives here, and the weekly
model pass covers accuracy, neutrality, member temperature, reading level, and
voice (§9 of the standard).

## Fixable vs reported

The distinction drives the exit code, and it is the whole design.

**Fixable** means wrong *and* the correct value is derivable from something
already in the repo. `--fix` applies it; `--check` fails CI so it cannot
accumulate.

**Reported** means wrong or suspicious, but the right answer is not in the repo:
a real authoring date, a missing image, whether a glossary term earns its place.
These never auto-apply and never fail CI - a gate that failed on something CI
cannot fix would block every push until a human intervened, which is how a gate
gets disabled rather than satisfied.

**Nothing here deletes.** The script rewrites values in place and does nothing
else. Removal is a human decision every time, and the weekly workflow asserts
this from the outside as well.

## The checks

| Check | Class | What it catches |
|---|---|---|
| `date-visible-vs-jsonld` | fixable | `Last updated <date>` disagreeing with the page's own JSON-LD `dateModified` |
| `date-attr-text` | fixable | `<time datetime>` disagreeing with the date printed beside it |
| `em-dash` | reported | Em-dashes in prose. Rewrite the sentence. A spaced hyphen is not a substitute, so `--fix` does not insert one. |
| `date-incoherent` | reported | `datePublished` after `dateModified` |
| `date-placeholder` | reported | January 1 `datePublished` - the unfilled template |
| `og-asset-missing` | reported | `og:image` / `twitter:image` naming a file that does not exist |
| `count-drift` | reported | A prose inventory number that is false |
| `glossary-orphan` | reported | A term in linkable prose that carries no glossary link |
| `dead-tool-ref` | reported | A doc naming a `tools/*.py` that no longer exists |
| `security-txt` | reported | `security.txt` missing, different from its `.well-known/` copy, without a readable `Expires:` line, expired, expiring within 60 days, or dated more than a year ahead |

## Things that look like bugs and are not

Four deliberate narrowings. They are the reason the output is worth reading.

**Body `<time>` elements are not page dates.** Only the `<p class="page-meta">`
byline makes a claim about the page itself. `conferences.html` and
`threat-research.html`, for example, use `<time>` for session and conference
dates.

**`Published X` with a later `dateModified` is not a defect.** An article
published in July and edited in August is exactly that. Rewriting the label on
this basis is an editorial choice, not a correction.

**`datePublished` is when the write-up was authored.** For a breach page that is
the date the page was first committed (`git log --follow --diff-filter=A`), not
the incident date, which belongs in the page text. A January 1 value is flagged
as a template nobody filled in. The check reads the page-level JSON-LD
`datePublished`, not a nested item such as a news article on `news.html`. A
page that git shows was first committed on that January 1 is not flagged. In a
shallow clone git cannot tell, so the page is flagged there. `--self-test` runs
the planted cases for this rule.

**`N+` is a floor, and count claims are reported rather than fixed.** "300+
glossary terms" with 317 live is true. A number in prose carries context a regex
cannot read: a sentence about OG images in `img/og/meetings/` counts image
*files*, not recaps, and "fixing" it to the recap count would write a confident
falsehood. So these are reported, never resynced.

## Known exceptions

`COUNT_EXCEPTIONS` records numbers that look like inventory claims and are not:
RSA's ~600 exhibitors on `conferences.html`, the sentence in this file's Notes
about vendors listed under more than one category, a market statistic quoted
in a recap, a news card that scores someone else's vendors, and a Unit 42 news
blurb whose recap verb follows that vendor name, not a meeting-recap count.
Same idea as `UNREACHABLE` in `check_glossary_coverage.py`: a silently skipped
false positive gets rediscovered by the next reader, while one listed with a
reason is an argument you can disagree with. Add to it rather than widening a
regex.

A category page (`resources-<category>.html`) is not an exception. Its
description states that category's card count, and `sync_counts.py` already
owns the sentence through `HTML_PAGE_PROSE_RULES` (`cat_<alias>`), because a
marker comment cannot sit inside a `content` attribute. The checker compares
that sentence to the category count. The site-wide resources floor answers a
different question, and a category total that disagrees with the floor is not
drift. A category total that disagrees with its own cards still is.

## Notes

- Imports `canonical_counts()` and `display_values()` from `sync_counts.py`
  rather than recomputing. If you add a count there, this picks it up.
- Skips `<script>`, `<style>`, and fenced code blocks for prose checks. An
  em-dash in vendored JS or a code sample is not prose.
- **Git cannot tell you when a page's content last changed.** Site-wide SRI and
  chrome sweeps touch every file at once, so every page shares a last-commit
  date. That is why `dateModified` is treated as authoritative and why the
  weekly workflow filters sweep commits out of its review slice.
- Vendor counts are derivable even though `vendor-landscape.html` has no card
  markup. `sync_counts.vendor_landscape()` counts the
  `<li><strong>Name</strong>` entries inside the category sections, skipping the
  sentence-shaped caveats and deduplicating the 24 vendors that appear under
  more than one category.
