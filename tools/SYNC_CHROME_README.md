# Site Chrome Sync

Stamps **one canonical** logo, set of header buttons, nav and footer onto every HTML page in the repo.

There is no templating layer. Each published HTML file carries its own copy of the chrome (the logo, header buttons, nav and footer that every page shares), and this script is what keeps those copies from diverging.

## Quick Start

```bash
python3 tools/sync_chrome.py           # stamp every page in place
python3 tools/sync_chrome.py --check   # write nothing; exit 1 if any page would change
```

Run it from the repo root. It is idempotent: running it twice changes nothing the second time.

`--check` runs in `validate-html.yml`, so a pull request with stale chrome fails there.

## Never hand-edit the nav or footer

This is the rule the script exists to enforce. Edit the `CANON_*` constants in [`sync_chrome.py`](sync_chrome.py) and re-run it:

| Constant | What it controls |
|---|---|
| `CANON_LOGO` | The logo block, the first child of `.header-content` |
| `CANON_NAV_CTA_MOBILE` | The "Get the Zoom link" button shown beside the hamburger on small screens |
| `CANON_HAMBURGER` | The mobile menu button |
| `CANON_THEME_TOGGLE` | The light/dark toggle |
| `CANON_NAV` | The entire `<nav>`: top-level items, dropdowns, and mega-menu columns |
| `CANON_FOOTER` | The entire `<footer>` |

A hand edit changes one copy out of several hundred. The header's width also depends on the logo block's exact shape, so a page with a different logo can wrap its header onto two lines while its neighbours do not.

## How pages drift without a hand edit

A new page is usually made by copying an existing one, and it starts with that page's chrome as it was on the day of the copy. If the source was behind, the copy is behind too, and the next page copied from it inherits the same gap. `tools/add_meeting.py` builds each recap from the previous recap, so it calls this script's `process()` on the page it writes. The `--check` gate covers every other route.

## What it preserves per page

Everything is byte-identical everywhere except two legitimate differences, both applied automatically:

1. **`../` path prefixes** on pages inside a subdirectory. The prefix is derived from how deep the page sits, so a new subdirectory needs nothing here. The two error pages, `404.html` and `403.html`, get a leading `/` instead (`ROOT_ABSOLUTE_PAGES`): an origin serves them in place at whatever path was requested, so a relative link would resolve against that path.
2. **Current-page markers**: `aria-current="page"` on the active link, plus the `active` class on its enclosing dropdown toggle. The mapping from page to dropdown is derived by scanning `CANON_NAV`, so adding a link to a menu column automatically makes that page highlight the right menu.

   The marker is the class and nothing else. `aria-expanded` stays `"false"` in the stamped HTML on every page, including the active one: it reports whether the menu is open *right now*, and on load it is closed. `main.js` (`initDropdownNav`) owns it from there. Stamping `"true"` to mean "current section" would announce the menu as already open to every screen reader.

## Pages covered

Every page returned by `site_pages()` in [`site_pages.py`](site_pages.py): each `.html` file in the repo except the image templates under `tools/`. Run `python3 tools/site_pages.py --dirs` to see the count per directory.

Two pages carry no chrome on purpose and are listed in `NO_CHROME_PAGES`: `countdown.html` (the full-screen pre-session countdown) and `google66d489593949bd4c.html` (Google's site-verification stub, which must stay exactly as Google issued it). The script skips them. Any other page it has to skip is reported as an error in both modes, because a page whose nav or footer can no longer be found would otherwise stop being updated without anyone noticing.

**Adding a new subdirectory of pages?** Its pages are stamped with no further change. To make them highlight a hub page in the nav, add the directory to `active_href_for()`. The other places a new subdirectory has to be registered are listed in [DEVELOPMENT.md → Adding a new page](../DEVELOPMENT.md#adding-a-new-page).

## Output

```
updated=0 unchanged=353 skipped=2
```

The numbers above are an example. `updated=0` on a second run is the check that the first run did its job. If a run reports `updated=N` when you did not change any `CANON_*` constant, a page was hand-edited or copied from a stale source: inspect the diff before committing.

## See also

- [DEVELOPMENT.md → Adding a new page](../DEVELOPMENT.md#adding-a-new-page): the full checklist
- [`SYNC_COUNTS_README.md`](SYNC_COUNTS_README.md): the other site-wide stamper, for numbers rather than chrome
- [CLAUDE.md](../CLAUDE.md): the repo's non-obvious rules and how to check them
