/* The first script on every page that links style.css (the stand-alone
 * countdown.html does not): loaded with `defer` from <head>, ahead of every
 * other script the page runs. tools/add_theme_script.py inserts the tag. It
 * does two things that have to happen before the scripts after it run.
 *
 * 1. Analytics opt-out. A visitor whose browser sends Do Not Track or Global
 *    Privacy Control is not counted at all. Setting no_onload before
 *    /vendor/goatcounter-count.js runs stops the page-view beacon and the
 *    click-event binding without modifying the vendored script (see its
 *    `if (!goatcounter.no_onload)` guard). The check lives here because this
 *    is the one script every counted page loads: a page that does not load
 *    main.js still has to honour the signal. tools/add_theme_script.py --check
 *    fails if a page carries the counter without this file ahead of it.
 */
(function () {
    var dnt = navigator.doNotTrack || window.doNotTrack || navigator.msDoNotTrack;
    if (navigator.globalPrivacyControl === true || dnt === '1' || dnt === 'yes') {
        window.goatcounter = window.goatcounter || {};
        window.goatcounter.no_onload = true;
    }
})();

/* 2. Theme stamp. Stamps data-theme on <html> from localStorage.
 *
 * `defer` means this runs after the document is parsed but before
 * DOMContentLoaded, so it is not a parser-blocking resource.
 *
 * style.css handles the no-preference case without JavaScript: the dark tokens
 * live under `@media (prefers-color-scheme: dark) { :root:not([data-theme]) }`,
 * so a visitor who has never touched the toggle paints correctly with no JS.
 * This file is for the visitor whose stored choice differs from their OS; they
 * may see a brief flash of the wrong theme before defer fires, but the window
 * is very short (the file is small and cached with `immutable` after first load).
 *
 * Deliberately does nothing when there is no stored preference: leaving the
 * attribute off is what lets the media query keep control, so a visitor who
 * changes their OS theme with the page open still follows it.
 *
 * main.js owns the toggle button and re-reads the same key; it does not need
 * to repeat this initial stamp, though doing it twice would be harmless.
 */
(function () {
    try {
        var saved = localStorage.getItem('theme');
        if (saved === 'dark' || saved === 'light') {
            document.documentElement.setAttribute('data-theme', saved);
        }
    } catch (e) {
        /* Storage can throw in private mode or with cookies blocked. The media
           query is a perfectly good fallback, so there is nothing to do. */
    }
})();
