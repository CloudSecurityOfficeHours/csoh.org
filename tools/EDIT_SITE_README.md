# Site Editor

Shows the site in your browser with an **Edit** button. Click any text that comes from a page file, change the words, and save. Saved edits collect on this computer until you push them, and a push opens one pull request holding all of them.

It changes words only. It does not add links, bold text, paragraphs, images or pages, and it never touches the live site: nothing is public until the pull request is merged.

## Quick start

```bash
python3 tools/edit_site.py
```

That opens `http://127.0.0.1:8765/` in your browser and prints three lines: the address, the folder being edited, and where the edit branch stands. Press Ctrl+C in the terminal to stop it. Saved edits stay where they are.

While it runs, the terminal prints one line for each save, undo, discard, fixer run and push, with how it ended. If a button seems to do nothing, that line says whether the request arrived.

| Option | What it does |
|---|---|
| `--no-open` | Start without opening the browser |
| `--port N` | Use another port. If the port is taken, the next free one is used and printed |
| `--worktree PATH` | Keep the edit worktree somewhere other than the default |
| `--here` | Edit the checkout you are standing in. Push is turned off in this mode |
| `--self-test [FILTER]` | Run the tests. Add `--browser` to include the ones that drive a browser |

It needs `git` and `gh` on the PATH, and `gh` signed in, for Push. The first start needs the network once, to fetch `main` and create the edit worktree. After that, viewing, editing and saving work without `gh` or a network connection.

## Where edits are kept

The first start creates a second checkout of the repository beside the main one, in a folder named `csoh-edits`, on a branch named `site-edits`. Every save is written there and nowhere else. The main checkout is shared by other sessions, so edits saved in it would sit among their unfinished work, and a pull request made from it could carry changes that are not yours.

A saved edit is an ordinary uncommitted change in that folder. `git -C ../csoh-edits status` and `git -C ../csoh-edits diff` show exactly what the editor has written.

At each start, when nothing is saved and no pull request is open, the branch is moved to the current `main`, so you always start from what is live. When edits are waiting, or a pull request is open, the branch is left alone and the status line says so.

To remove it, once nothing is waiting to be pushed:

```bash
git worktree remove ../csoh-edits
```

```bash
git branch -D site-edits
```

The next start creates both again.

## Editing

1. Click **Edit** (bottom right). A bar appears along the bottom.
2. Move over the page. Text you can change gets a blue outline. Text you cannot change gets a grey dashed outline and a note saying which tool writes it.
3. Click the text and type. Changed text turns yellow. Enter or a click elsewhere finishes the field, and Escape puts the original text back.
4. Click **Save**, or press Cmd+S. Every changed field on the page is saved together, and the page reloads showing the file as it now is.

While Edit is on, a click on a link or button edits its text. Hold Cmd (Ctrl on Windows and Linux) and click to use the link or button instead. Click **Done** to turn Edit off; it refuses while a change is unsaved.

### What can be edited

Any run of text that sits in a page file between two tags: headings, paragraphs, list items, table cells, link text, button labels, captions, and code samples that no script redraws.

### What cannot

| Text | Why |
|---|---|
| The menu, logo, footer and header buttons | Written onto every page by `sync_chrome.py`. Change its `CANON_*` constants |
| Counts | Derived by `sync_counts.py` |
| Deck links and slide previews | Written by the four `build_*_decks.py` tools |
| Glossary "Used on" lists, recap recording links, the next session date, the latest recap link, the calendar cards | Each is written by its own `sync_*.py` tool |
| The breach timeline's index and the breach deck index | Built from the cards and the deck records |
| The "Find on this page" boxes | Written by `sync_page_finder.py` |
| The attack map on a technical breach page | Copied from the beginner page. Edit it there |
| "Technical version" lines and the previous and next links on breach pages | Written by `sync_beginner_links.py` and `register_kill_chain.py` |
| Everything on `news.html` | Rebuilt from the feeds several times a day |
| Code samples that a script colours after the page loads, as on the how-to guides | What is on screen is the script's redrawn copy, which the editor cannot match to the file. Ask for these in a session |
| Text a script puts on the page, and anything from another site | It is not in the page file |
| The page title in the browser tab, descriptions for search engines, image descriptions, tooltips | They are not visible text between tags. Ask for these in a session |

The lock table is `tools/site_editor/locks.py`. It cannot be proven complete, which is why the checks below run after every save: an edit to text that a tool owns shows up there as a failing check.

### Rules for the text itself

- Typed `&`, `<` and `>` are saved as text. Typing `<b>` shows the characters `<b>`; it does not make anything bold.
- Pasted text arrives as one line of plain text.
- A field cannot be emptied. Removing a whole sentence means removing its tags too, which is a job for a session.
- The site style uses no em or en dashes. The bar warns when one is typed, and the writing check fails on it.

## What a save writes

Only the characters you changed. The page is not rebuilt or reformatted: every other byte of the file, including line breaks, indentation and entities such as `&amp;`, stays as it was. One changed word is a one-line diff.

A save is refused, and nothing is written, when the file changed after the page loaded (another session or another tab edited it). Your typing stays on screen so you can copy it, reload, and make the edit again.

## The Changes panel

**Changes** in the bar opens a panel with three parts.

**Saved on this Mac** lists every changed file with the old and new wording of each edit. **Discard page** throws away every saved change to that one file. This cannot be undone.

**Checks** shows the result of the repository's own gates, the same ones the pull request will face. They start by themselves after every save, undo, discard and fixer, and take about ten seconds.

**Undo last save** puts the file back, byte for byte, as it was before the most recent save. It steps back through the saves made since the editor started. Running a fixer or pushing clears that history.

### What the checks mean

A check that was already failing before you edited anything is listed apart and never blocks a push. The editor learns which those are the first time it runs the checks with nothing saved. Started with edits waiting, it has no such run to compare with, and every failing check counts as caused by the edits.

Many checks fail because a second copy of the text you changed is now out of step. Those have a **Run fixer** button, which runs the tool that owns the copy. Whatever the fixer changes joins your saved changes and goes into the same pull request. The exception is a file that is not a page, such as `glossary-usage.json`, which the glossary fixer also rewrites. It is listed with a **Discard file** button, and Push refuses while it is in the list (step 2 under [Push](#push)).

| Check | Typical cause | What to do |
|---|---|---|
| Glossary "used on" lists | A page heading changed. The glossary lists pages by heading | Run fixer |
| FAQ and glossary data for search engines | A question, answer or definition changed. Search engines read a copy | Run fixer |
| Card link ids | A card's title changed. Its link id is made from the title | Run fixer. Links elsewhere to the old id stop landing on the card |
| Counts and resource lists | A resource card's title changed. Search engines read a list of the titles | Run fixer |
| Recap recording links | A talk's title changed on `presentations.html` | Run fixer |
| Breach page registration, breach deck index | A breach card's title changed | Run fixer |
| Breach timeline index | A card's title, date or industries changed | Run fixer. If it still fails, the output names a value that is not allowed, such as an industry that is not on the list |
| Attack map copies | A beginner page's attack map changed | Run fixer |
| Kill chain data file | Text on a breach page, or its card on the timeline, changed. `kill-chains.json`, the file people download, holds a copy | Run fixer. It rewrites `kill-chains.json`, which is not a page, so Push refuses while that file is in the list. Getting the file into the pull request is a job for a session |
| Slide decks (how-to, breach, topic, beginner) | A card's title changed, or a deck quotes wording that changed | Run fixer. A finding that still names a `.deck` file needs that outline line changed in `tools/decks/`, which is a job for a session |
| Code block labels | A code sample with a hand-set language label changed | Needs its entry in `stamp_code_langs.py` updated, in a session |
| Writing rules | A dash, or another style rule | Change the text |
| Private meeting links | A page holds a private invite link, such as a meeting link with its passcode | Take the link out. This check has no way past it, because a pull request is public |
| Published decks (a warning, never blocks) | A published slide deck now differs from its page | Tell whoever publishes the decks |

The panel lists more checks than this table: Menu and footer, Latest recap link, Find-on-this-page boxes, Beginner page links, Content security policy and Structured data. Each guards text the editor locks or markup it cannot change, so a failure there after a text edit is unexpected. Read the output under the check, and use **Run fixer** where the panel offers one. The full table is `GATES` in `tools/site_editor/gates.py`.

## Push

**Push: open a pull request** does these in order:

1. Runs the checks again and waits for them. If a check fails that passed before your edits, it stops and shows which. **Open the pull request anyway** is there for when you want the pull request up regardless; its checks on GitHub will then fail the same way. The private meeting links check is the exception: it has to pass.
2. Refuses if the saved changes include something a pull request must not carry: a file the pipeline rebuilds on `main`, a changed `?v=` or `integrity=` stamp, a file that is not a page (`sitemap.xml` is allowed, unless it lost a `<lastmod>` date), or an added, deleted or renamed file.
3. Makes one commit of everything saved.
4. If a pull request from `site-edits` is open, pushes to it. The new commit joins that pull request.
5. Otherwise moves your commits onto the current `main`, pushes, and opens a new pull request. Its description lists each edit as old wording and new wording.

After a pull request is merged, the next Push starts a new one from the current `main`. Nothing needs cleaning up in between.

If Push fails part way (no network, `gh` signed out), the commit stays on this computer and the message says what failed. Press Push again once the cause is fixed; no second commit is made.

If `main` changed the same lines you edited, Push stops and says so. Your edits are still saved as a local commit in `csoh-edits`. Merging them is a job for a session.

The editor never pushes to `main` and never merges anything.

## Safety

- It listens on `127.0.0.1` only, so nothing outside this computer can reach it.
- It answers only requests addressed to its own local address, so a web page that points its own name at `127.0.0.1` gets nothing.
- Saving, undoing, discarding, running a fixer and pushing all need a random token made at start-up. The token is written into the pages the editor serves, which no other site can read.
- A request it refuses ends its connection, and a request whose length is missing, repeated or too long is refused, so nothing sent after a refused request is read as a new one.
- Its pages cannot be shown in a frame by another site.
- It serves only files that git tracks. An untracked `.env` in the folder is not reachable.
- It writes only to tracked `.html` pages outside `tools/`. Fixers are the repository's own tools and write what they always write.
- The pages you see differ from the files in three ways: one comment in front of each run of text, the editor's script tag, and no `integrity=` hashes on stylesheet and script tags (a local checkout's hashes can be behind its files, and the browser would then drop the stylesheet). None of these is ever written to a file.

Everything is under `tools/`, which `tools/site-publish.filter` keeps out of the published site.

## Tests

```bash
python3 tools/edit_site.py --self-test
```

```bash
python3 tools/edit_site.py --self-test --browser
```

The first takes about half a minute. The second adds the tests that drive Chromium through Playwright and takes about a minute. A word after `--self-test` runs only the tests whose name contains it, for example `--self-test gitflow`.

The tests build a small throwaway site with its own git remote and a stand-in for `gh`. They never contact GitHub and never touch this repository's branches. One test maps every real page of the site and checks that removing the editor's comments gives back the file exactly. Another runs the real checks on this checkout and expects them to pass; it is skipped while a page has uncommitted changes.

## Layout

| File | Holds |
|---|---|
| `tools/edit_site.py` | The command line |
| `tools/site_editor/srcmap.py` | Finding each run of text in a page file, and applying an edit to it |
| `tools/site_editor/locks.py` | The table of text that tools own |
| `tools/site_editor/gates.py` | The table of checks and fixers |
| `tools/site_editor/gitflow.py` | The edit worktree, the change list, and Push |
| `tools/site_editor/server.py` | The web server and its API |
| `tools/site_editor/static/` | The script and styles that run in the page |
| `tools/site_editor/test_*.py`, `selftest.py`, `testutil.py` | Tests |

When a new generator starts writing a region of the pages, add the region to `locks.py` and its `--check` to `gates.py`, each with a test.
