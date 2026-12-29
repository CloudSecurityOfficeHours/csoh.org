// chat-resources.html: search with suggestions, and category, contributor
// and date filters, over the cards for links shared in the weekly sessions'
// chat. The page loads this file in place of main.js, so the header controls
// (theme toggle, hamburger, nav dropdowns) and the card tooltips are wired
// here too. An external file because the site's CSP (`script-src 'self'`)
// blocks inline <script>.
document.addEventListener('DOMContentLoaded', function() {
    const searchInput = document.getElementById('searchInput');
    const showAllBtn = document.getElementById('showAllBtn');
    // Select the cards, not their wrappers. Unlinking a dead resource strips
    // its <a class="card-link"> and leaves a bare .resource-card, which a
    // '.card-link' selector cannot see: such a card would match no filter,
    // stay visible under every one, and never reach the search suggestions.
    const cards = document.querySelectorAll('.resource-card');
    const filterBtns = document.querySelectorAll('.filter-btn');
    let activeFilter = null;
    let activeDateFilter = { type: 'none', startDate: null, endDate: null };

    function filterCards() {
        const query = searchInput.value.toLowerCase();
        cards.forEach(function(cardEl) {
            // Hide the wrapper where there is one and the card itself where
            // there is not: hiding a card inside a still-visible anchor would
            // leave an empty clickable tile sitting in the grid.
            var parent = cardEl.parentElement;
            var card = (parent && parent.classList.contains('card-link'))
                ? parent : cardEl;
            var text = cardEl.textContent.toLowerCase();
            var cat = cardEl.dataset.category;
            var person = cardEl.dataset.person;
            var cardDate = cardEl.dataset.date;

            var matchesSearch = !query || text.includes(query);
            var matchesFilter = !activeFilter;

            if (activeFilter) {
                if (activeFilter.startsWith('person-')) {
                    matchesFilter = person === activeFilter;
                } else {
                    matchesFilter = cat === activeFilter;
                }
            }

            var matchesDate = checkDateFilter(cardDate);

            card.classList.toggle('is-hidden', !(matchesSearch && matchesFilter && matchesDate));
        });
    }

    function debounce(func, wait) {
        var timeout;
        return function() {
            var context = this;
            var args = arguments;
            clearTimeout(timeout);
            timeout = setTimeout(function() {
                func.apply(context, args);
            }, wait);
        };
    }

    function initSearchSuggestions() {
        if (!searchInput || searchInput.dataset.suggestionsInit === 'true') {
            return;
        }

        var wrapper = document.createElement('div');
        wrapper.className = 'search-wrapper';
        searchInput.parentNode.insertBefore(wrapper, searchInput);
        wrapper.appendChild(searchInput);

        var dropdown = document.createElement('div');
        dropdown.className = 'search-suggestions';
        dropdown.setAttribute('role', 'listbox');
        dropdown.id = 'searchSuggestions';
        wrapper.appendChild(dropdown);

        searchInput.setAttribute('role', 'combobox');
        searchInput.setAttribute('aria-autocomplete', 'list');
        searchInput.setAttribute('aria-controls', 'searchSuggestions');
        searchInput.setAttribute('aria-expanded', 'false');
        searchInput.dataset.suggestionsInit = 'true';

        var suggestions = buildSuggestionIndex();
        var highlightIndex = -1;

        var debouncedSuggest = debounce(function() {
            var query = searchInput.value.trim().toLowerCase();
            if (query.length < 2) {
                closeSuggestions();
                return;
            }

            var matches = suggestions.filter(function(item) {
                return item.text.toLowerCase().includes(query);
            }).slice(0, 8);

            if (matches.length === 0) {
                closeSuggestions();
                return;
            }

            dropdown.innerHTML = '';
            matches.forEach(function(match) {
                var div = document.createElement('div');
                div.className = 'search-suggestion';
                div.id = 'searchSuggestion-' + dropdown.children.length;
                div.setAttribute('role', 'option');
                div.setAttribute('aria-selected', 'false');
                div.dataset.value = match.text;

                var text = document.createElement('span');
                text.textContent = match.text;

                var type = document.createElement('span');
                type.className = 'suggestion-type';
                type.textContent = match.type;

                div.appendChild(text);
                div.appendChild(type);

                div.addEventListener('mousedown', function(e) {
                    e.preventDefault();
                    searchInput.value = match.text;
                    closeSuggestions();
                    filterCards();
                });

                dropdown.appendChild(div);
            });

            highlightIndex = -1;
            searchInput.removeAttribute('aria-activedescendant');
            dropdown.classList.add('visible');
            searchInput.setAttribute('aria-expanded', 'true');
        }, 100);

        searchInput.addEventListener('input', debouncedSuggest);

        searchInput.addEventListener('keydown', function(e) {
            var items = dropdown.querySelectorAll('.search-suggestion');
            if (!dropdown.classList.contains('visible') || items.length === 0) {
                return;
            }

            if (e.key === 'ArrowDown') {
                e.preventDefault();
                highlightIndex = Math.min(highlightIndex + 1, items.length - 1);
                updateHighlight(items, highlightIndex);
            } else if (e.key === 'ArrowUp') {
                e.preventDefault();
                highlightIndex = Math.max(highlightIndex - 1, 0);
                updateHighlight(items, highlightIndex);
            } else if (e.key === 'Enter' && highlightIndex >= 0) {
                e.preventDefault();
                searchInput.value = items[highlightIndex].dataset.value;
                closeSuggestions();
                filterCards();
            } else if (e.key === 'Escape') {
                closeSuggestions();
            }
        });

        searchInput.addEventListener('blur', function() {
            setTimeout(closeSuggestions, 150);
        });

        function closeSuggestions() {
            dropdown.classList.remove('visible');
            dropdown.innerHTML = '';
            highlightIndex = -1;
            searchInput.setAttribute('aria-expanded', 'false');
            searchInput.removeAttribute('aria-activedescendant');
        }

        // Focus stays in the field while the arrow keys move through the
        // list, so the highlighted option is named to assistive technology
        // through aria-activedescendant and aria-selected, not by class alone.
        function updateHighlight(items, index) {
            items.forEach(function(item) {
                item.classList.remove('highlighted');
                item.setAttribute('aria-selected', 'false');
            });

            if (index >= 0 && index < items.length) {
                items[index].classList.add('highlighted');
                items[index].setAttribute('aria-selected', 'true');
                searchInput.setAttribute('aria-activedescendant', items[index].id);
                items[index].scrollIntoView({ block: 'nearest' });
            } else {
                searchInput.removeAttribute('aria-activedescendant');
            }
        }
    }

    function buildSuggestionIndex() {
        var seen = new Set();
        var suggestions = [];

        cards.forEach(function(card) {
            var titleEl = card.querySelector('h3');
            var title = titleEl ? titleEl.textContent.trim() : '';
            if (title && !seen.has(title.toLowerCase())) {
                seen.add(title.toLowerCase());
                suggestions.push({ text: title, type: 'Resource' });
            }

            card.querySelectorAll('.tag').forEach(function(tagEl) {
                var tag = tagEl.textContent.trim();
                if (tag && !seen.has(tag.toLowerCase())) {
                    seen.add(tag.toLowerCase());
                    suggestions.push({ text: tag, type: 'Tag' });
                }
            });
        });

        return suggestions;
    }

    function checkDateFilter(cardDate) {
        if (activeDateFilter.type === 'none' || cardDate === 'unknown') {
            return true;
        }

        var filterType = activeDateFilter.type;
        var startDate = activeDateFilter.startDate;
        var endDate = activeDateFilter.endDate;

        if (filterType === 'before' && startDate) {
            return cardDate < startDate;
        } else if (filterType === 'after' && startDate) {
            return cardDate > startDate;
        } else if (filterType === 'range' && startDate && endDate) {
            return cardDate >= startDate && cardDate <= endDate;
        }

        return true;
    }

    searchInput.addEventListener('input', filterCards);
    initSearchSuggestions();

    // The filter in force is marked by class for the eye and by aria-pressed
    // for assistive technology; the two always change together.
    function markActiveFilter(active) {
        filterBtns.forEach(function(b) {
            var on = b === active;
            b.classList.toggle('active', on);
            b.setAttribute('aria-pressed', String(on));
        });
    }
    markActiveFilter(null);

    showAllBtn.addEventListener('click', function() {
        searchInput.value = '';
        activeFilter = null;
        markActiveFilter(null);

        activeDateFilter = { type: 'none', startDate: null, endDate: null };
        var dateFilterType = document.getElementById('dateFilterType');
        var singleDateInput = document.getElementById('singleDate');
        var startDateInput = document.getElementById('startDate');
        var endDateInput = document.getElementById('endDate');
        if (dateFilterType) {
            dateFilterType.value = 'none';
            singleDateInput.value = '';
            startDateInput.value = '';
            endDateInput.value = '';
            hideDateControls();
        }

        filterCards();
    });

    filterBtns.forEach(function(btn) {
        btn.addEventListener('click', function() {
            var filter = this.dataset.filter;
            if (activeFilter === filter) {
                activeFilter = null;
                markActiveFilter(null);
            } else {
                activeFilter = filter;
                markActiveFilter(this);
            }
            filterCards();
        });
    });

    // Handle Show All Contributors button
    var showAllContributorsBtn = document.getElementById('showAllContributorsBtn');
    if (showAllContributorsBtn) {
        showAllContributorsBtn.addEventListener('click', function() {
            var allContributorsDiv = document.getElementById('allContributors');
            var nowHidden = allContributorsDiv.classList.toggle('is-hidden');
            this.textContent = nowHidden ? 'Show All Contributors' : 'Hide Additional Contributors';
        });
    }

    // Handle Date Filter
    var dateFilterType = document.getElementById('dateFilterType');
    var startDateContainer = document.getElementById('startDateContainer');
    var endDateContainer = document.getElementById('endDateContainer');
    var singleDateContainer = document.getElementById('singleDateContainer');
    var startDateInput = document.getElementById('startDate');
    var endDateInput = document.getElementById('endDate');
    var singleDateInput = document.getElementById('singleDate');
    var applyDateFilter = document.getElementById('applyDateFilter');
    var clearDateFilter = document.getElementById('clearDateFilter');

    // Visibility here is a class, not element.style.display. The markup ships
    // these controls with .is-hidden because the page is served under
    // `style-src 'self'`, which blocks an inline style="display: none".
    function setDateControlHidden(el, hidden) {
        el.classList.toggle('is-hidden', hidden);
    }

    function hideDateControls() {
        setDateControlHidden(startDateContainer, true);
        setDateControlHidden(endDateContainer, true);
        setDateControlHidden(singleDateContainer, true);
        setDateControlHidden(applyDateFilter, true);
        setDateControlHidden(clearDateFilter, true);
    }

    dateFilterType.addEventListener('change', function() {
        var filterType = this.value;

        hideDateControls();

        if (filterType === 'before' || filterType === 'after') {
            setDateControlHidden(singleDateContainer, false);
            setDateControlHidden(applyDateFilter, false);
            setDateControlHidden(clearDateFilter, false);
        } else if (filterType === 'range') {
            setDateControlHidden(startDateContainer, false);
            setDateControlHidden(endDateContainer, false);
            setDateControlHidden(applyDateFilter, false);
            setDateControlHidden(clearDateFilter, false);
        }
    });

    applyDateFilter.addEventListener('click', function() {
        var filterType = dateFilterType.value;

        if (filterType === 'before' || filterType === 'after') {
            var dateValue = singleDateInput.value;
            if (dateValue) {
                activeDateFilter = {
                    type: filterType,
                    startDate: dateValue,
                    endDate: null
                };
                filterCards();
            }
        } else if (filterType === 'range') {
            var sd = startDateInput.value;
            var ed = endDateInput.value;
            if (sd && ed) {
                activeDateFilter = {
                    type: 'range',
                    startDate: sd,
                    endDate: ed
                };
                filterCards();
            }
        }
    });

    clearDateFilter.addEventListener('click', function() {
        activeDateFilter = { type: 'none', startDate: null, endDate: null };
        dateFilterType.value = 'none';
        singleDateInput.value = '';
        startDateInput.value = '';
        endDateInput.value = '';
        hideDateControls();
        filterCards();
    });

    // Theme toggle. This page loads its own script instead of main.js, so the
    // header controls are wired here and follow main.js's rules.
    //
    // /theme.js has already stamped a stored choice onto <html>. Nothing here
    // stamps data-theme for a visitor with no stored choice: style.css keeps
    // the dark tokens under a prefers-color-scheme media query for
    // :root:not([data-theme]), so leaving the attribute off is what lets the
    // page follow the OS, including a change made while it is open.
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)');

    // The theme in effect: the attribute when the visitor has chosen one,
    // otherwise whatever the media query is following.
    function currentTheme() {
        const attr = document.documentElement.getAttribute('data-theme');
        if (attr === 'dark' || attr === 'light') return attr;
        return prefersDark.matches ? 'dark' : 'light';
    }

    function updateToggleIcon(btn) {
        const isDark = currentTheme() === 'dark';
        // The button holds two SVG icons; data-theme-icon tells style.css
        // which one to show. Its text is never replaced.
        btn.setAttribute('data-theme-icon', isDark ? 'light' : 'dark');
        btn.setAttribute('aria-label', isDark ? 'Switch to light mode' : 'Switch to dark mode');
    }

    const themeToggle = document.querySelector('.theme-toggle');
    if (themeToggle) {
        updateToggleIcon(themeToggle);
        themeToggle.addEventListener('click', function() {
            const next = currentTheme() === 'dark' ? 'light' : 'dark';
            document.documentElement.setAttribute('data-theme', next);
            try {
                localStorage.setItem('theme', next);
            } catch (e) {
                /* Storage can throw when it is blocked. The choice holds for
                   this page and does not persist; the click still works. */
            }
            updateToggleIcon(this);
        });

        // While no choice is stored the page tracks the OS, so the icon does too.
        prefersDark.addEventListener('change', function() {
            if (!document.documentElement.hasAttribute('data-theme')) {
                updateToggleIcon(themeToggle);
            }
        });
    }

    // Hamburger menu toggle. Escape closes the drawer and puts focus back on
    // the button; an open dropdown or suggestion list takes the key first
    // (the listener runs in the capture phase, so it still sees them open).
    const hamburger = document.querySelector('.hamburger');
    if (hamburger) {
        const setNavOpen = function(isOpen) {
            const header = hamburger.closest('.header-content');
            document.body.classList.toggle('nav-open', isOpen);
            if (header) header.classList.toggle('nav-open', isOpen);
            hamburger.setAttribute('aria-expanded', String(isOpen));
            hamburger.textContent = isOpen ? '✕' : '☰';
        };
        hamburger.addEventListener('click', function() {
            setNavOpen(!document.body.classList.contains('nav-open'));
        });
        document.addEventListener('keydown', function(e) {
            if (e.key !== 'Escape' || !document.body.classList.contains('nav-open')) return;
            if (document.querySelector('.has-dropdown.open, [role="combobox"][aria-expanded="true"]')) return;
            setNavOpen(false);
            hamburger.focus();
        }, true);
    }

    // Nav dropdowns: a toggle opens its menu and closes the others, Escape
    // and a click elsewhere close them, and aria-expanded always says which
    // state the menu is in.
    const dropdowns = document.querySelectorAll('.has-dropdown');
    const closeDropdowns = function(except) {
        dropdowns.forEach(function(item) {
            if (item === except) return;
            item.classList.remove('open');
            const toggle = item.querySelector('.dropdown-toggle');
            if (toggle) toggle.setAttribute('aria-expanded', 'false');
        });
    };
    dropdowns.forEach(function(item) {
        const toggle = item.querySelector('.dropdown-toggle');
        if (!toggle) return;

        toggle.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
            const willOpen = !item.classList.contains('open');
            closeDropdowns(item);
            item.classList.toggle('open', willOpen);
            toggle.setAttribute('aria-expanded', String(willOpen));
        });

        const closeAndRefocus = function(e) {
            if (e.key === 'Escape') {
                item.classList.remove('open');
                toggle.setAttribute('aria-expanded', 'false');
                toggle.focus();
            }
        };
        toggle.addEventListener('keydown', closeAndRefocus);
        const menu = item.querySelector('.dropdown-menu');
        if (menu) menu.addEventListener('keydown', closeAndRefocus);
    });
    if (dropdowns.length) {
        document.addEventListener('click', function(e) {
            if (!e.target.closest('.has-dropdown')) closeDropdowns(null);
        });
        document.addEventListener('keydown', function(e) {
            if (e.key === 'Escape') closeDropdowns(null);
        });
    }

    // Resource card tooltips - shows destination URL on hover
    function initTooltips() {
        // Skip on touch devices - no hover available
        if (window.matchMedia('(hover: none) and (pointer: coarse)').matches) return;

        var tooltip = document.createElement('div');
        tooltip.className = 'resource-tooltip';
        tooltip.setAttribute('role', 'tooltip');
        tooltip.setAttribute('aria-label', 'Resource description');
        tooltip.setAttribute('aria-hidden', 'true');
        tooltip.id = 'resourceTooltip';
        document.body.appendChild(tooltip);

        var showTimeout = null;
        var currentCard = null;
        var cachedTw = 360;
        var cachedTh = 60;

        var container = document.getElementById('main-content');
        if (!container) return;

        container.addEventListener('mouseover', function (e) {
            var card = e.target.closest('.resource-card');
            if (!card || card === currentCard) return;

            // Use data-tooltip if present, otherwise show the destination URL
            var link = card.closest('a.card-link');
            var text = card.dataset.tooltip || (link ? link.href : '');
            if (!text) return;

            currentCard = card;
            clearTimeout(showTimeout);

            showTimeout = setTimeout(function () {
                tooltip.textContent = text;
                card.setAttribute('aria-describedby', 'resourceTooltip');
                tooltip.setAttribute('aria-hidden', 'false');
                tooltip.classList.add('visible');
                requestAnimationFrame(function () {
                    cachedTw = tooltip.offsetWidth || 360;
                    cachedTh = tooltip.offsetHeight || 60;
                });
            }, 300);
        });

        container.addEventListener('mousemove', function (e) {
            if (!tooltip.classList.contains('visible') && !showTimeout) return;

            var pad = 12;
            var edge = 8;
            var tw = cachedTw;
            var th = cachedTh;

            var x = e.clientX + pad;
            var y = e.clientY + pad;

            if (x + tw > window.innerWidth - edge) x = e.clientX - tw - pad;
            if (y + th > window.innerHeight - edge) y = e.clientY - th - pad;
            x = Math.max(edge, x);
            y = Math.max(edge, y);

            tooltip.style.left = x + 'px';
            tooltip.style.top = y + 'px';
        });

        container.addEventListener('mouseout', function (e) {
            var card = e.target.closest('.resource-card');
            if (!card) return;

            var related = e.relatedTarget;
            if (related && card.contains(related)) return;

            clearTimeout(showTimeout);
            showTimeout = null;
            currentCard = null;
            tooltip.classList.remove('visible');
            tooltip.setAttribute('aria-hidden', 'true');
            card.removeAttribute('aria-describedby');
        });
    }

    initTooltips();
});
