# Site editor: design

## Intent

Shawn browses csoh.org in his own browser, presses Edit, clicks any text and
changes it. Save keeps the change on his Mac. Push opens one pull request
holding every change saved since the last one.

Why (the designer's reading, which Shawn did not correct): fixing wording as
he reads the site should not mean finding the line in a long HTML file or
asking an agent.

## Decisions Shawn made (2026-12-28)

- **Save writes locally and accumulates.** Nothing leaves the Mac on Save.
- **Push opens a pull request with all accumulated changes.** It never pushes
  to `main`.
- The rest of the design below was offered as a whole and accepted as "this
  sounds good". Each point marked *(designer's call)* was not discussed.

## Goals

- Every piece of text that is written in a page file can be edited where it
  is displayed, and the saved change is those characters and nothing else.
- Text a tool writes is shown as locked, with the name of what owns it.
- A saved change that breaks one of the site's gates is reported at once,
  with a one-click fixer where the repo has one.

## Non-goals

- Adding or removing links, bold, paragraphs, cards or pages. Words only.
- Deleting a piece of text entirely. An edit must leave at least one
  visible character, so the run of text keeps its place in the file.
- Editing text that is not shown as page text: the `<title>`, meta
  descriptions, alt text, tooltips, JSON-LD, and text inside SVG.
- Editing on the live site, or from another machine.

## Anti-goals

- A save that reformats a file, re-serialises the DOM, or touches a
  generated region.
- Anything reachable from the network, or from another web page open in the
  same browser.
- A pull request that carries files the pipeline regenerates on `main`
  (search indexes, sitemap dates, SRI stamps, `news.html`, `feed.xml`).

## Approaches

1. **Map each run of text to its place in the source file, and patch only
   that range.** Chosen. The server parses the page, numbers every run of
   text between tags, and remembers where each one starts and ends in the
   file. An edit replaces the changed characters inside one range. The diff
   is the words that changed.
2. **Make the whole page editable and write the browser's DOM back.** The
   browser's serialisation rewrites entities, attribute quoting and
   whitespace across the file, and it includes whatever scripts added at
   run time (card icons, counts, search results). Every generator gate
   would fail.
3. **A browser extension on live csoh.org that files a pull request through
   the GitHub API.** Needs a token held in the browser, cannot show the
   edit in place until a deploy, and the live site's CSP blocks an injected
   script. It also cannot run the repo's gates.

## How it works

### Starting it *(designer's call)*

`python3 tools/edit_site.py` starts a server on `127.0.0.1` and opens the
home page. The editor keeps its edits in its own git worktree,
`../csoh-edits` beside the main checkout, on the branch `site-edits`. The
main checkout is shared by several sessions, so edits saved there would mix
with other uncommitted work and a pull request could not be limited to the
editor's changes. On start, when the worktree holds no saved edits and no
open pull request, it is moved to the current `origin/main`. `--here` edits
the checkout the tool was started from instead, for development and tests.

### Mapping text to the file

- The server tokenises the page with `html.parser.HTMLParser`
  (`convert_charrefs=False`) and records the character range of every run
  of text between tags. A run is skipped when it is whitespace only, or
  sits inside `head`, `script`, `style`, `title`, `textarea`, `select`,
  `svg`, `math`, `template`, `noscript`, `iframe` or `object`.
- The tokens must tile the file exactly (their source slices joined equal
  the file). A page that fails this is served read-only with the reason.
- The served copy carries one HTML comment before each run,
  `<!--ed:N:HASH-->` or `<!--ed:N:HASH:L<k>-->` for a locked run. A comment
  matches no CSS selector, so the page renders as production does. The file
  on disk never contains them.
- HASH is a 32-bit hash of the decoded, whitespace-collapsed text. The
  editor script compares it with the text node it finds after the comment.
  A mismatch means a script changed the text, and that run is not editable.
  Text with no comment (added by a script, or inside an iframe from another
  site) is not editable either.

### Locks

A run is locked when it sits in a region a tool owns. The table lives in one
place with the owner and a sentence saying what to do instead:

- the menu, logo, header buttons and footer (`tools/sync_chrome.py`)
- `<!--count:...-->` spans (`tools/sync_counts.py`)
- regions between `page-finder`, `breach-index`, `breach-decks` and
  `calendar:events` markers
- `attack-map` regions on technical breach pages (edit the beginner page)
- deck strips and previews (`data-*-deck`), `.term-usage`,
  `.meeting-recording`, `[data-next-session]`, `[data-latest-recap]`,
  `.breach-card-alt`, `nav.incident-pager`
- all of `news.html`

The lock table cannot be proven complete by reading it. The gates below are
the control: an edit inside a generated region that the table missed fails
that generator's `--check` straight after the save.

### Editing in the page

- A floating Edit button. While it is on, hovering editable text outlines
  it, hovering locked text shows a padlock and the reason, and a plain
  click edits instead of following a link. Cmd-click passes the click
  through to the page (open a link in a new tab, open a `<details>`).
  Option-click is not used because browsers treat it as a download.
- A click wraps that one text node in an editable element
  (`contenteditable="plaintext-only"`). Only the run being edited and runs
  with unsaved changes are wrapped, so the page's layout is not disturbed.
- Enter finishes a run, Escape restores it, Cmd+S saves. An em dash or en
  dash is flagged as it is typed, because the site's style bans them.
- A bar shows the count of unsaved changes on the page with Discard and
  Save, and a Changes button.

### Save

The browser sends the page path, the file's SHA-256 as served, and for each
edit the run number, the original text and the new text. The server:

1. refuses if the file's hash differs (another session edited it) or a run
   is locked or its original text does not match the source;
2. finds the common prefix and suffix of old and new text and replaces only
   the middle, in source coordinates, so entities and line breaks outside
   the change stay as written;
3. escapes `&`, `<`, `>` and writes a no-break space as `&nbsp;`;
4. keeps the source's own leading and trailing whitespace on the run;
5. writes the file atomically and keeps the previous bytes for Undo;
6. starts the gates in the background.

Saved edits are uncommitted changes in the edit worktree.

### Gates

Every `--check` gate that reads pages runs after a save, in parallel. A
failing gate is listed in the Changes panel in plain words. Where the repo
has a fixer (`check_faq_jsonld_parity.py --fix`, `sync_attack_maps.py`,
`stamp_card_ids.py`, `register_kill_chain.py --fix` and the other `sync_*`
generators) the panel offers to run it, and what the fixer writes joins the
accumulated changes. A gate with no fixer (a deck outline that quotes the
old wording) is reported with the file to change.

### Changes panel

Lists each changed page with before and after text, the gate results, Undo
last save, Discard for one page, and Push.

### Push

1. Run the gates. A failure is shown, and Push continues only on a second
   confirmation.
2. Refuse if the change set includes a file the pipeline regenerates, a
   removed sitemap date, or an SRI stamp line.
3. Stage the changed pages by explicit path and make one commit.
4. If `site-edits` has an open pull request, push the commit to it.
   Otherwise rebase the new commit onto the current `origin/main`, push
   the branch and run `gh pr create`. A rebase conflict is aborted and
   reported; the commit stays local and nothing is lost.
5. Show the pull request's URL.

The pull request body lists each page with its before and after text.

### Safety *(designer's call)*

- Binds to `127.0.0.1` only.
- Every API request must carry a per-launch random token in a header, a
  `Host` naming the local address, and on POST an `Origin` equal to the
  editor's own. Another site open in the browser can neither read the
  token nor send the header.
- Serves only files git tracks in the worktree, and writes only to tracked
  `.html` pages outside `tools/`.

## Where it lives

- `tools/edit_site.py`: the command.
- `tools/site_editor/`: `srcmap.py` (ranges and patching), `locks.py`,
  `gates.py`, `gitflow.py`, `server.py`, `selftest.py`, and
  `static/editor.js`, `static/editor.css`.
- `tools/EDIT_SITE_README.md`: how to use it.
- `/tools/` is excluded by `tools/site-publish.filter`, so none of it is
  published.

## Testing

`python3 tools/edit_site.py --self-test` covers, with planted cases:

- every page of the site tiles exactly and its comments strip back to the
  original bytes;
- an edit changes only the intended characters, with entities, edge
  whitespace and neighbouring runs intact;
- stale hashes, locked runs, mismatched originals and empty edits are
  refused;
- requests without the token, with a foreign `Origin` or `Host`, and paths
  outside the tracked set are refused;
- Push against a temporary repository with a local bare remote and a
  stand-in `gh`: first push opens a pull request, a second adds to it, and
  after a merge the next starts from the new `main`.

In a browser (Playwright): edit, save, reload and see the change; a locked
run refuses; a script-changed run refuses; the page's computed layout with
the comments present matches the page served plain.

A sweep run once during the build changes one unlocked run in each kind of
page and reads which gates fail, to find generated regions the lock table
missed.

## Left to the builder

The wording of messages, the look of the bar and panel, port choice, and
how the gates are batched.
