# Resource suggestions open a pull request: design

Date: 2026-12-28. Size: a small change (one tool, one workflow, copy on the pages and docs that describe the form).

## Intent

Every "Add a Resource" button ends at the Resource Suggestion issue form. Today the issue is the whole output: a maintainer reads it, writes the card by hand, opens a pull request, comments and closes the issue. Shawn wants the form to produce the pull request, so his part is to review, edit and merge.

## Goals

- A submitted form becomes a pull request that adds one card to the right `resources-<category>.html` page, with the issue closed by the merge.
- The contributor's side does not change: same form, same two minutes, a GitHub account and nothing else.
- When no card can be built, the issue says why and waits for a maintainer, as it does today.

## Non-goals

- No model in the path. The card carries the submitter's own wording; the maintainer edits it in the pull request.
- No approval and no auto-merge. A person merges every one.
- No change to the count pages, the hub or the preview images in the pull request. Main's pipeline regenerates those after the merge, as it does for the weekly refresh.

## Anti-goals

- Text a stranger typed reaching a shell script, a commit message or page markup unescaped.
- A write credential, or the key that mints one, on the machine while that text or the submitted link is being processed.
- A burst of submissions turning into an unbounded number of open pull requests and the CI runs they start.

## Constraints

- GitHub has no form that opens a pull request, so the issue form stays as the intake and a workflow does the conversion.
- A pull request opened by the `csoh-ci` App is exempt from the Security Impact Review. The conversion therefore has to be safe by construction: repo code only, every field escaped, one page changed, one card added and nothing else.
- GitHub skips every workflow for a push whose head commit message holds a CI-skip marker, and a squash merge builds that message from the pull request's title and body. Submitter text must not carry a marker into either.
- A pull request that waits for review must not commit what main regenerates (counts, search index, SRI stamps).

## Approaches

1. **The form stays and a workflow builds the pull request from the answers, with repo code only.** Chosen. It is the smallest change that does what was asked, it adds no model and no new credential, and the card is predictable from the form.
2. **The same flow with a model drafting the card**, as the weekly refresh does. It would handle "Not sure" and rewrite promotional wording, but a model would read issue text and a web page that the submitter controls, and each submission would spend model quota. It can be added later as a first job in front of the same pull request step.
3. **Send contributors to the do-it-yourself path** (the script, or GitHub's editor from a fork). Nothing to build, but the two-minute path goes away and fewer people finish.

Shawn picked the first.

## Design

**`tools/resource_issue_to_card.py`** reads one issue as JSON and either adds a card to a category page or says why not.

- Parses the issue form's sections by their headings. A body that does not start with the form's first heading is not a submission and is skipped silently, as is a closed issue. A form whose six headings are not there once each and in order, or that holds an HTML comment, is refused as ambiguous: a comment can carry a second form that the rendered issue does not show.
- Cleans each field (control and formatting characters out, whitespace collapsed, length limits) and builds the card with `create_resource_html()` and `insert_card()` from `submit_resource.py`, so there is one card template and it escapes everything.
- Declines, with a reason code and a fixed sentence for the issue, when: the category is "Not sure" and no override was given, a required field is missing or too long, the link is not a public http(s) address or is a link shortener, the link or the name is already on a category page, the link matches `tools/removed_resources.json`, `check_url_safety.py` blocks it, or it does not answer with a 2xx status. The link checks reuse `vet_new_resources.py`, including its control fetch: a network fault is an error, not a decline.
- Writes the pull request title and body and step outputs for the workflow, and gives each address it fetches a wall-clock limit. From the submission the title and body carry the cleaned name, the link and the submitter's login, and both are checked for a CI-skip marker. The title is what a merge can copy into main's commit message, so the name is left out of it when it holds an issue reference, a link or an @mention.
- Has two small modes for the workflow's second job: one answers whether a title and body are text the tool writes for an issue, the other prints the fixed comment for a decline code.
- `--self-test` holds planted cases for the parser, each decline, the escaping, and a check that the tool's category and tag lists still match the issue form.

**`.github/workflows/resource-suggestion-pr.yml`** runs on `issues: opened` for any issue a person opens (the tool decides from the body whether it is the form, because a submitter can replace the pre-filled title), and by hand with an issue number and an optional category (the way to handle "Not sure", or to rebuild a branch that fell behind main).

- Two jobs on two machines, as in `update-resources.yml`. A runner holds the secrets its job names for the whole job, so one job would put the App key on the machine that reads the submission. The first job names no secret and its token only reads. The issue is fetched by number through the API and handed to the tool as a file, so no issue text is interpolated into a script. It stamps the card id and hands on the page, the pull request body and four short values.
- The second job takes the issue number from the event and checks everything it was handed: the page name is one of the eight category pages, its own checkout differs by that page alone and by no more than one card's worth of lines (at most one line replaced: the line that ends the previous card), and the title and body are text the tool writes for that issue.
- At most ten generated pull requests open at once. Past that the issue gets a comment and waits for a maintainer.
- The `csoh-ci` App token is minted only after all of that, limited to contents and pull requests, and used to open `resource-suggestion/issue-<N>` with `Closes #<N>`. Nothing approves it or turns on auto-merge. A pull request closed without merging keeps its branch until someone deletes it.
- Last step: comment on the issue with the pull request link, or with the fixed sentence for the decline code. No file from the first job is posted.

**Copy.** The issue form's intro, `contribute.html`, `contribute-resources.html`, the FAQ entry and the contributing docs say that the form opens a pull request. The workflow and the tool are registered in the docs and gates that list them.

## Left to the builder

Exact wording of comments and copy, the length limits, and the names of the reason codes.
