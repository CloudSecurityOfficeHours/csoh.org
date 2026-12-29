# `docs_review.py`

The scripted half of the weekly documentation review
(`.github/workflows/weekly-docs-review.yml`). Model sessions read the site and
propose edits. This tool decides which edits are allowed, applies them, and
writes the pull request.

## What you get each Monday

One pull request, `docs-review/weekly`:

- **The diff** holds the fixes. Each passed the rules below, a second session's
  meaning check, and the site gates.
- **"Left for you"** in the description lists what needs a person, with the
  reason. Tick a box to decline an item for good. Unticked items carry over.
- **Published decks** whose page text changed are named, since a deck is
  re-published by hand.

Nothing approves or merges it. A week with nothing to edit opens no pull
request; its list is on the run page and carries over.

The branch is rebuilt on `main` every run. While the pull request is open its
fixes are applied again from the saved state, so waiting a week costs nothing.
Commits you push to the branch yourself are not in that state and are replaced.

To run it now: Actions → Weekly Documentation Review → Run workflow. The
`seed_issue` input takes over the checklist of an issue this workflow opened,
and the pull request closes that issue.

## What an edit may do

An edit is `{file, old, new}`: a page, text that occurs there exactly once, and
its replacement. `vet()` refuses, for the whole finding, an edit that:

- touches a page this review does not own (`EXCLUDED_PAGES`, `meetings/`);
- touches `<head>`, a script, style, SVG or `<pre>`, the header, footer or
  navigation, a byline, or a block between generator markers;
- removes a block element, or changes a comment;
- adds an attribute, or any element outside a short list;
- adds a link that is neither one of our pages nor quoted in the finding;
- adds a dash, a mention of Wiz, or more than 150 words;
- removes more than 60 words;
- holds invisible characters or something shaped like a credential;
- is a voice fix and fails [`deai_segments.check()`](DEAI_SEGMENTS_README.md).

Accuracy findings also need a `Source:` line that is not `UNVERIFIED`, and
proposed deletions are never sent to the fixer.

Markup is compared across the whole page, before and after. Comparing only the
replaced text would miss an edit that begins inside a tag.

## Changing a rule

Add a planted case that must be refused and one that must be allowed, then:

```bash
python3 tools/docs_review.py self-test
```

The same self-test runs in `validate-html.yml`, and in the weekly job before
any fix is applied.

A new gate in `validate-html.yml` that an edit to page text can break belongs in
`GATES` too. Without it the pull request still opens, and fails that check.
