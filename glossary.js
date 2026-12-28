// glossary.html search - filters dt/dd pairs and section headings
// based on a single search input. Lives in an external file because
// the site's strict CSP (`script-src 'self'`) blocks inline <script>.
(function () {
    const search = document.getElementById('glossarySearch');
    const noResults = document.getElementById('noGlossaryResults');
    const clearBtn = document.getElementById('clearGlossarySearch');
    const countEl = document.getElementById('visibleTerms');
    const lists = Array.from(document.querySelectorAll('.glossary-list'));
    if (!search || !lists.length) return;

    // Build pairs: each <dt> + the run of <dd>s that follow it (until next <dt>).
    const pairs = [];
    lists.forEach(list => {
        const children = Array.from(list.children);
        let current = null;
        children.forEach(node => {
            if (node.tagName === 'DT') {
                if (current) pairs.push(current);
                current = {
                    dt: node,
                    dds: [],
                    list,
                    text: node.textContent.toLowerCase(),
                };
            } else if (node.tagName === 'DD' && current) {
                current.dds.push(node);
                // The "Used on N pages" list names other pages. Matching its
                // text would show a term for every page title containing the
                // query, so it hides and shows with its term but is not searched.
                if (!node.classList.contains('term-usage')) {
                    current.text += ' ' + node.textContent.toLowerCase();
                }
            }
        });
        if (current) pairs.push(current);
        current = null;
    });

    // Track the section headings (h2[id]) so we can hide a whole section
    // when none of its terms match.
    const sectionHeadings = Array.from(document.querySelectorAll('main .content-section h2[id]'));
    const sectionPairs = sectionHeadings.map(h => {
        // The section's pairs are the ones whose list comes after this
        // heading and before the next h2[id].
        const next = sectionHeadings[sectionHeadings.indexOf(h) + 1] || null;
        const docPairs = pairs.filter(p => {
            const after = h.compareDocumentPosition(p.dt) & Node.DOCUMENT_POSITION_FOLLOWING;
            const before = !next || (next.compareDocumentPosition(p.dt) & Node.DOCUMENT_POSITION_PRECEDING);
            return after && before;
        });
        return { heading: h, pairs: docPairs };
    });

    const totalTerms = pairs.length;

    function setHidden(el, hidden) {
        el.classList.toggle('is-hidden', hidden);
    }

    function refresh() {
        const term = search.value.trim().toLowerCase();
        let visible = 0;

        pairs.forEach(p => {
            const match = !term || p.text.includes(term);
            setHidden(p.dt, !match);
            p.dds.forEach(dd => setHidden(dd, !match));
            if (match) visible++;
        });

        // Hide sections (and their h2) where no terms match.
        sectionPairs.forEach(s => {
            const anyVisible = !term || s.pairs.some(p => !p.dt.classList.contains('is-hidden'));
            setHidden(s.heading, !anyVisible);
            // Hide the dl too if entirely empty so the gap collapses.
            const list = s.pairs.length ? s.pairs[0].list : null;
            if (list) {
                const allHidden = s.pairs.every(p => p.dt.classList.contains('is-hidden'));
                setHidden(list, allHidden);
            }
        });

        if (countEl) countEl.textContent = String(visible);
        if (noResults) setHidden(noResults, visible !== 0);
    }

    let timer = null;
    search.addEventListener('input', () => {
        clearTimeout(timer);
        timer = setTimeout(refresh, 100);
    });

    if (clearBtn) {
        clearBtn.addEventListener('click', () => {
            search.value = '';
            refresh();
            search.focus();
        });
    }

    // Esc clears the search.
    search.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && search.value) {
            search.value = '';
            refresh();
        }
    });

    if (countEl) countEl.textContent = String(totalTerms);
    refresh();
})();

// "Used on N pages" lists. The page carries only each closed disclosure; the
// lists come from glossary-usage.json (tools/sync_glossary_usage.py), fetched
// once, when the first one is opened.
(function () {
    const PAGE_RE = /^[a-z0-9_-]+(\/[a-z0-9_-]+)*\.html$/i;
    let loading = null;

    function load() {
        if (!loading) {
            loading = fetch('/glossary-usage.json', { credentials: 'omit' })
                .then(r => {
                    if (!r.ok) throw new Error('glossary-usage.json: HTTP ' + r.status);
                    return r.json();
                })
                .catch(err => {
                    // Forget the failure so that reopening a list tries again.
                    loading = null;
                    throw err;
                });
        }
        return loading;
    }

    function build(data, term) {
        const list = document.createElement('div');
        list.className = 'term-usage-list';
        const pages = (data.terms[term] || []).map(i => data.pages[i])
            .filter(page => page && PAGE_RE.test(page[1]));
        data.groups.forEach((name, group) => {
            const mine = pages.filter(page => page[0] === group);
            if (!mine.length) return;
            const heading = document.createElement('p');
            heading.className = 'term-usage-group';
            heading.textContent = name + ' (' + mine.length + ')';
            const ul = document.createElement('ul');
            mine.forEach(page => {
                const a = document.createElement('a');
                a.href = '/' + page[1];
                a.textContent = page[2];
                const li = document.createElement('li');
                li.appendChild(a);
                ul.appendChild(li);
            });
            list.append(heading, ul);
        });
        return list;
    }

    function fill(details) {
        const dd = details.parentElement;
        let dt = dd.previousElementSibling;
        while (dt && dt.tagName !== 'DT') dt = dt.previousElementSibling;
        if (!dt || details.querySelector('.term-usage-list')) return;
        let status = details.querySelector('.term-usage-status');
        if (!status) {
            status = document.createElement('p');
            status.className = 'term-usage-status';
            status.setAttribute('role', 'status');
            details.appendChild(status);
        }
        status.textContent = 'Loading the list.';
        load().then(data => {
            // Closing and reopening while the file loads calls this twice.
            if (details.querySelector('.term-usage-list')) return;
            const list = build(data, dt.id);
            status.remove();
            details.appendChild(list);
        }).catch(() => {
            status.textContent = 'The list did not load. Close and reopen it to try again.';
        });
    }

    document.querySelectorAll('.term-usage details').forEach(details => {
        details.addEventListener('toggle', () => {
            if (details.open) fill(details);
        });
        // Opened before this script ran.
        if (details.open) fill(details);
    });
})();
