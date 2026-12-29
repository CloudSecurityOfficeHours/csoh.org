# `vendor/` - third-party browser libraries, served from our own origin

Everything here is a third-party file that the site loads at runtime. It is
**self-hosted on purpose**: the CSP (`script-src 'self'`) allows no remote
script origins, so a CDN `<script src>` would simply be blocked. Self-hosting
also means a compromise of someone else's CDN cannot change what our visitors
execute.

Every file here is referenced with an `integrity="sha384-..."` attribute.
**After editing anything in this directory you must re-stamp those hashes**, or
browsers will refuse the file and the feature silently dies:

```bash
python3 update_sri.py
```

See `tools/UPDATE_SRI_README.md` for the full story.

## Files

| File | Upstream | License |
| --- | --- | --- |
| `goatcounter-count.js` | <https://www.goatcounter.com> | ISC |
| `minisearch-7.1.2.min.js` | <https://github.com/lucaong/minisearch> | MIT |

## Local modifications

`minisearch-7.1.2.min.js` is unmodified, but it is not a file from the npm
package: it is the minified build jsDelivr generates from the package's
`dist/umd/index.js` (the file's own header says so). That means it cannot be
checked against the registry's integrity value for the tarball. Check it by
its hash instead:

```
shasum -a 256 vendor/minisearch-7.1.2.min.js
e6162fca999680e676640b37cb93c94f460407624ec853e4f26cabc11e0e73a1
```

To re-vendor in a way that can be verified against the registry, take
`dist/umd/index.js` from the npm tarball and minify it locally, or serve it
unminified.

`goatcounter-count.js` is **not**: it carries four local patches, each marked in
the source with a `CSOH LOCAL MODIFICATION` comment. If you ever re-vendor a
newer upstream release, you must re-apply them: a straight overwrite silently
reverts the change and resumes sending data we tell visitors we do not collect.

The two files are also hashed differently. `goatcounter-count.js` is in
`update_sri.py`'s `ASSETS` list, so it gets an `integrity=` and a `?v=` cache-bust
key stamped automatically. `minisearch-7.1.2.min.js` is not: its `integrity=` is
hand-stamped in `search.html` and it carries no `?v=` (the version is in the
filename).

### `goatcounter-count.js`

Four changes. The first three narrow what the analytics beacon transmits, and
the fourth removes a toggle that any link could trigger. None affects page-view
counting.

1. **`q: location.search` → `q: ''`** (in `get_data`)
2. **`return (loc.pathname + loc.search)` → `return loc.pathname`** (in `get_path`)
3. **`data.r = document.referrer` → `data.r = document.referrer.split(/[?#]/)[0]`** (in `get_data`)
4. **The `#toggle-goatcounter` block is removed** (near the end of the file)

**Why.** Upstream sends the full query string to the analytics host, both as a
dedicated `q` field and appended to the `p` (path) field. On this site that
leaks visitor search terms: `/search.html?q=<term>` is a deep-linkable URL
(`search-init.js` reads `params.get('q')` and pre-fills the box), and a page
with an in-page filter, such as `/resources-security-tools.html?q=<term>` or
`/news.html?q=<term>`, pre-fills it the same way (`main.js`). Unpatched, a
shared or bookmarked search URL would send the search term to
`csoh.goatcounter.com`.

The third patch closes the same leak one page later. The beacon's `r` field is
`document.referrer`, and for a same-site navigation the browser reports the
previous page's whole URL. A visitor who opens `/search.html?q=<term>` and
follows a result would send `<term>` in `r` from the page they land on. The
patch sends the referrer without its query string or fragment. It applies to
every referrer, because the site has no use for another site's query string.

The fourth patch removes upstream's opt-out toggle. Opening any page with
`#toggle-goatcounter` set or cleared a `skipgc` flag in localStorage and raised
an `alert()` that quoted the page URL, so a crafted link could put its own text
in a browser dialog on this origin and change stored state. `privacy.html` says
the theme preference is the only thing the site stores. The `filter()` function
still reads `skipgc`, so a browser that already carries the flag stays
uncounted; nothing on the site writes it.

Our published privacy statement says the analytics record "only the page path,
referrer, browser and OS, and screen size, in aggregate" (`privacy.html`). These
patches keep the beacon to that promise.

The related Do Not Track / Global Privacy Control opt-out is **not** here. It
lives in `theme.js`, which sets `window.goatcounter.no_onload = true` before this
deferred script runs, so the vendored file stays closer to upstream. `theme.js`
is the one script every counted page loads, and `tools/add_theme_script.py
--check` fails if a page carries the counter without `theme.js` ahead of it.
