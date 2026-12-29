# Weekly documentation review as a pull request: design

## Intent

The weekly documentation review ends in a pull request holding the fixes,
instead of a tracking issue that someone then has to work through by hand.

## Goals

- One pull request a week, `docs-review/weekly`, with every finding that can be
  fixed in the page text already fixed.
- Findings that need a person sit in that pull request's description as a
  checklist and carry over from week to week. Ticking one declines it.
- One bad edit never costs the other fixes.

## Non-goals

- New sections or pages, deletions, tool changes, deck re-publishing.
- Auto-merge. A person reads and merges every one of these pull requests.

## Anti-goals

- A model that reads the web and can also write to the repository.
- A rewrite that changes what a sentence claims.
- An open finding that disappears because no pull request was opened.

## Approaches

1. **Review, fix, check, open: separate jobs, edits passed as data.** Chosen.
   The fixing model returns `{file, old, new}` replacements and never edits a
   file. A script decides what is allowed, so the rules are testable.
2. **Give the reviewing model an edit tool.** Shortest, and it puts web pages
   and page edits in one session. Dropped.
3. **Keep the issue and have a second workflow turn it into a pull request.**
   Keeps the issue the request asked to remove. Dropped.

## Design

| Job | Runs a model | Reads the web | Can write |
|---|---|---|---|
| `mechanical` (push only) | no | no | the date-fix pull request, as before |
| `carry-forward` | no | no | nothing |
| `judgment` | yes | yes | nothing: one report file |
| `fix` | twice: fixer, then checker | no | nothing: returns JSON |
| `open-pr` | no | no | opens the pull request |

**Findings.** `tools/docs_review.py` parses `judgment.md` into findings. A
finding under Accuracy needs a `Source:` line that is not `UNVERIFIED`. One
under Proposed deletions is never sent to the fixer.

**Edits.** Each edit names a page, the exact text to replace (which must occur
once) and its replacement. The script refuses an edit that touches an excluded
page, `<head>`, a script, style, SVG, `<pre>`, header, footer or generated
block; removes a block element; adds an attribute or a link that is neither an
existing page nor quoted in the finding; adds a dash; or holds something shaped
like a credential. A voice edit must also pass `deai_segments.check()`.

**Meaning check.** A second session sees the finding and both versions, not the
fixer's explanation. A finding with no `pass` verdict is not applied.

**Gates.** Findings are applied one at a time. After each, the derived copies
are rebuilt and the site gates run. A finding that breaks a gate is undone and
listed with the gate's message.

**Carry-over.** Each run uploads `docs-review-state`: open findings, applied
edits, declined findings and the pull request number. The next run reads it.
While that pull request is open its edits are applied again to current `main`,
so the refreshed branch keeps them. A run with nothing to edit opens no pull
request, and its list goes to the run summary and into the state.

**First run.** The `seed_issue` input takes over an existing tracking issue's
checklist, and the pull request closes that issue.

## Left to the builder

Prompt wording, limits on the size of a fix, and the pull request's layout.
