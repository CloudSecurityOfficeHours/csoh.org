/* resources.html hub behaviour. The hub lists the resource categories; the
   cards themselves are on the resources-<category>.html pages. This file adds
   a search across every category, and forwards a link to the hub that names
   a card (#card-<slug>) or a category (?category=) to the page that holds it.

   Why a separate file rather than an inline <script>: the production CSP is
   `script-src 'self'` with no 'unsafe-inline', no nonce and no hash, so an
   inline block is dropped by the browser. localhost sends no CSP at all, so
   an inline version would work in every local check and exist only as a
   production bug. See CLAUDE.md.

   The search and the #card- forwarding read resources-index.json, one compact
   row per card (keys s, p, n, t: slug, page, name, text) that
   tools/build_search_index.py writes beside search-index.json.
   The full search index is several megabytes and would be an absurd thing to
   fetch in order to answer a redirect; this one is fetched lazily, and only
   when something actually needs it. */
(function () {
    'use strict';

    var INDEX_URL = '/resources-index.json';
    var MAX_RESULTS = 60;
    var cards = null;
    var loading = null;

    // Index fields are concatenated into a navigation URL. A page path of
    // "//host/..." becomes "///host/...", which browsers treat as a
    // protocol-relative URL and leave the origin. Resolve against this
    // origin and refuse anything that does not stay here. The whole URL is
    // returned rather than its path: a path can itself begin with "//"
    // ("/.//host/x" parses to one on this origin), and navigating to
    // "//host/x" leaves the site.
    function sameOriginRef(ref) {
        var url;
        try {
            url = new URL(ref, window.location.origin);
        } catch (e) {
            return '';
        }
        if (url.origin !== window.location.origin) return '';
        return url.href;
    }

    function load() {
        if (cards) return Promise.resolve(cards);
        if (loading) return loading;
        loading = fetch(INDEX_URL, { credentials: 'same-origin' })
            .then(function (r) {
                if (!r.ok) throw new Error('resources-index.json: HTTP ' + r.status);
                return r.json();
            })
            .then(function (data) {
                cards = (data && data.cards) || [];
                return cards;
            })
            .catch(function (err) {
                // Leave `cards` null so a later attempt can retry rather than
                // caching the failure as "no resources exist".
                loading = null;
                throw err;
            });
        return loading;
    }

    /* ---- forwarding old /resources.html#card-<slug> links ---------------- */
    function forwardHash() {
        var hash = window.location.hash || '';
        if (hash.indexOf('#card-') !== 0) return;
        var slug = hash.slice('#card-'.length);
        if (!slug) return;
        load().then(function (rows) {
            for (var i = 0; i < rows.length; i++) {
                if (rows[i].s === slug) {
                    // replace() so Back returns where the reader came from
                    // rather than bouncing through the hub again.
                    var dest = sameOriginRef('/' + rows[i].p + '#card-' + slug);
                    if (dest) window.location.replace(dest);
                    return;
                }
            }
        }).catch(function () { /* stay on the hub; the categories are right there */ });
    }

    /* ---- forwarding old /resources.html?category=<name> links ------------ */
    // Bookmarks, search results and other sites still carry the old
    // ?category= form; without this they land on the hub with the filter
    // silently ignored.
    var CATEGORY_PAGES = {
        'ctf': 'resources-ctf-challenges.html',
        'lab': 'resources-labs-training.html',
        'tool': 'resources-security-tools.html',
        'certification': 'resources-certifications.html',
        'ai-security': 'resources-ai-security.html',
        'job': 'resources-job-search.html',
        'newsletter': 'resources-newsletters.html',
        'github': 'resources-github-projects.html'
    };

    function forwardCategory() {
        var params = new URLSearchParams(window.location.search);
        var key = params.get('category');
        // Own keys only. CATEGORY_PAGES is a plain object, so a bare lookup
        // also finds the names every object inherits ("constructor",
        // "toString") and would redirect to their string form.
        if (!Object.prototype.hasOwnProperty.call(CATEGORY_PAGES, key)) return;
        window.location.replace('/' + CATEGORY_PAGES[key]);
    }

    /* ---- cross-category search ------------------------------------------ */
    var input = document.getElementById('resourceSearch');
    var results = document.getElementById('searchResults');
    var grid = document.getElementById('searchResultsGrid');
    var heading = document.getElementById('searchResultsHeading');
    var none = document.getElementById('noResults');
    var categories = document.getElementById('categoryGrid');

    function esc(t) {
        var d = document.createElement('div');
        d.textContent = t == null ? '' : String(t);
        return d.innerHTML;
    }

    function render(matches, term) {
        grid.textContent = '';
        for (var i = 0; i < matches.length; i++) {
            var c = matches[i];
            var dest = sameOriginRef('/' + c.p + '#card-' + c.s);
            if (!dest) continue;
            var a = document.createElement('a');
            a.className = 'card-link';
            a.href = dest;
            a.innerHTML =
                '<div class="resource-card">' +
                '<h3>' + esc(c.n) + '</h3>' +
                '<p>' + esc((c.t || '').slice(0, 160)) + '…</p>' +
                '</div>';
            grid.appendChild(a);
        }
        var n = matches.length;
        heading.textContent = n
            ? n + (n === MAX_RESULTS ? '+' : '') + ' result' + (n === 1 ? '' : 's') +
              ' for “' + term + '”'
            : 'No results for “' + term + '”';
        none.classList.toggle('is-hidden', n !== 0);
        results.classList.remove('is-hidden');
        categories.classList.add('is-hidden');
    }

    function clear() {
        results.classList.add('is-hidden');
        categories.classList.remove('is-hidden');
        grid.textContent = '';
    }

    function search(term) {
        var q = term.trim().toLowerCase();
        if (q.length < 2) { clear(); return; }
        load().then(function (rows) {
            var out = [];
            for (var i = 0; i < rows.length && out.length < MAX_RESULTS; i++) {
                var r = rows[i];
                if ((r.n + ' ' + r.t).toLowerCase().indexOf(q) !== -1) out.push(r);
            }
            render(out, term.trim());
        }).catch(function () {
            heading.textContent = 'Search is unavailable right now. Browse by category below.';
            none.classList.add('is-hidden');
            results.classList.remove('is-hidden');
            categories.classList.remove('is-hidden');
        });
    }

    if (input && results && grid && heading && none && categories) {
        var timer = null;
        input.addEventListener('input', function () {
            var v = input.value;
            clearTimeout(timer);
            timer = setTimeout(function () { search(v); }, 150);
        });
        // Warm the index on first focus so the first keystroke feels instant.
        input.addEventListener('focus', function () { load().catch(function () {}); },
                               { once: true });
    }

    forwardCategory();
    forwardHash();
    window.addEventListener('hashchange', forwardHash);
}());
