#!/usr/bin/env python3
"""Insert the <script defer src="/theme.js"> tag into every page's <head>.

theme.js has to be the first script a page runs: it stamps a visitor's stored
theme onto <html> and carries the analytics opt-out. The tag is deferred, as
it is on every page, and goes immediately above the first /style.css link (the
preload where there is one, the stylesheet link otherwise), which puts it
ahead of every other script tag. update_sri.py stamps the ?v= and integrity
onto it afterwards, exactly as it does for every other shared asset.

Idempotent: a page that already carries the tag is left alone. Run it again
after adding a page; a page that links style.css and has no theme.js tag
ignores a visitor's stored theme.

`--check` writes nothing and also holds every page to the rule theme.js exists
to keep:

- A page that loads the analytics counter (the `data-goatcounter` script) must
  load theme.js ahead of it, in an order the browser guarantees. theme.js
  carries the Do Not Track / Global Privacy Control opt-out, which only works
  if it runs before the counter does. A page that loads the counter without
  it counts visitors the site says it does not count.
- A page that depends on noscript.css must link it inside a <noscript>. The
  file holds the rules that apply only with scripts off: it reveals the nav
  that <body class="js-enabled"> hides behind the hamburger at phone and
  tablet widths, and hides the "Find on this page" field and the empty slide
  preview frames, which do nothing without scripts. The check looks for those
  three things (NOSCRIPT_NEEDS). A page with one of them and no link shows a
  reader without scripts a nav that cannot be opened, a search field that
  does nothing or an empty frame.

`--check` runs `self_test()` first and refuses to report a clean result unless
each detector fires on planted bad input and stays quiet on planted good
input. Adding a detector means adding its planted case.

validate-html.yml runs `--check` ("Assert every page loads theme.js"), so a
pull request with a page that lacks the tag or breaks either rule fails
there. No workflow runs the inserting mode; run it by hand after adding a
page.

Usage:  python3 tools/add_theme_script.py [--check]
"""
import pathlib
import re
import sys

TAG = '    <script defer src="/theme.js"></script>\n'
SKIP_DIRS = {'.claude', '.venv', 'node_modules', '.git', 'dist'}
# Verification stub Google serves as-is; it has no <head> of ours to edit.
SKIP_FILES = {'google66d489593949bd4c.html'}

PRELOAD = re.compile(r'^[ \t]*<link rel="preload" href="/style\.css', re.M)
SHEET = re.compile(r'^[ \t]*<link rel="stylesheet" href="/style\.css', re.M)

COMMENT = re.compile(r'<!--.*?-->', re.S)
SCRIPT_TAG = re.compile(r'<script\b[^>]*>', re.I)
QUOTED = re.compile(r'"[^"]*"|\'[^\']*\'')
THEME_SRC = re.compile(r'\bsrc\s*=\s*["\']/theme\.js(?:\?[^"\']*)?["\']', re.I)
COUNTER_ATTR = re.compile(r'\bdata-goatcounter\s*=', re.I)
ASYNC = re.compile(r'\basync\b', re.I)
DEFER = re.compile(r'\bdefer\b', re.I)


def script_tags(text: str) -> list[tuple[str, str]]:
    """Every <script> start tag outside a comment, in document order.

    Each is returned whole and again with its quoted values emptied, so a word
    inside a value (an integrity hash can spell anything) is never read as an
    attribute name.
    """
    tags = SCRIPT_TAG.findall(COMMENT.sub('', text))
    return [(tag, QUOTED.sub('""', tag)) for tag in tags]


def counter_problems(text: str) -> list[str]:
    """Ways this page's analytics counter could run before theme.js.

    Empty when the page has no counter, or when the browser is bound to run
    theme.js first: theme.js earlier in the document, neither tag `async`
    (async scripts run in whatever order they arrive), and the counter
    deferred whenever theme.js is (a deferred script waits for the parser, so
    a plain one after it runs first).
    """
    tags = script_tags(text)
    counter = next((i for i, (_, bare) in enumerate(tags) if COUNTER_ATTR.search(bare)), None)
    if counter is None:
        return []
    theme = next((i for i, (tag, _) in enumerate(tags) if THEME_SRC.search(tag)), None)
    if theme is None:
        return ['loads the analytics counter without theme.js']
    problems = []
    if theme > counter:
        problems.append('loads theme.js after the analytics counter')
    theme_bare, counter_bare = tags[theme][1], tags[counter][1]
    if ASYNC.search(theme_bare) or ASYNC.search(counter_bare):
        problems.append('loads theme.js or the analytics counter with async')
    elif DEFER.search(theme_bare) and not DEFER.search(counter_bare):
        problems.append('defers theme.js but not the analytics counter')
    return problems


NOSCRIPT_BLOCK = re.compile(r'<noscript\b[^>]*>(.*?)</noscript>', re.S | re.I)
NOSCRIPT_SHEET = re.compile(
    r'<link\b(?=[^>]*\brel\s*=\s*["\']stylesheet["\'])[^>]*\bhref\s*=\s*["\']/noscript\.css(?:\?[^"\']*)?["\']', re.I)
# Each thing on a page that noscript.css has a rule for. The lookarounds keep
# a longer class name (js-enabled-x, page-finder-input) from counting.
NOSCRIPT_NEEDS = [
    ('<body class="js-enabled">, which hides the nav behind the hamburger',
     re.compile(r'<body\b[^>]*\bclass\s*=\s*"[^"]*(?<![\w-])js-enabled(?![\w-])', re.I)),
    ('a "Find on this page" field',
     re.compile(r'\bclass\s*=\s*"[^"]*(?<![\w-])page-finder(?![\w-])', re.I)),
    ('a slide preview iframe that has only a data-src',
     re.compile(r'<iframe\b[^>]*\bdata-src\s*=', re.I)),
]


def noscript_problems(text: str) -> list[str]:
    """What on this page needs noscript.css while the page does not link it.

    Empty when nothing on the page depends on the file, or when a stylesheet
    link to it sits inside a <noscript> (anywhere else it would apply with
    scripts on too).
    """
    text = COMMENT.sub('', text)
    needs = [what for what, pattern in NOSCRIPT_NEEDS if pattern.search(text)]
    if not needs:
        return []
    if any(NOSCRIPT_SHEET.search(block) for block in NOSCRIPT_BLOCK.findall(text)):
        return []
    return [f'has {what}, but no <noscript> link to /noscript.css' for what in needs]


def self_test() -> list[str]:
    """Prove each detector fires on planted input and passes planted good input.

    A detector that has stopped firing would report every page as clean, so a
    silent one is reported as an error in its own right.
    """
    theme = '<script defer src="/theme.js?v=0" integrity="sha384-x"></script>'
    counter = '<script data-goatcounter="https://example.test/count" src="/vendor/goatcounter-count.js" defer></script>'
    cases = [
        ('counter with theme.js ahead of it, both deferred', theme + counter, None),
        ('page with no counter', '<script src="/main.js" defer></script>', None),
        ('plain theme.js ahead of a deferred counter',
         '<script src="/theme.js"></script>' + counter, None),
        ('an integrity value that spells async',
         '<script defer src="/theme.js" integrity="sha384-a+async/b"></script>' + counter, None),
        ('counter with no theme.js', counter, 'without theme.js'),
        ('theme.js only inside a comment', '<!-- ' + theme + ' -->' + counter, 'without theme.js'),
        ('theme.js after the counter', counter + theme, 'after the analytics counter'),
        ('async counter', theme + counter.replace(' defer>', ' async>'), 'with async'),
        ('async theme.js', theme.replace('<script defer', '<script async') + counter, 'with async'),
        ('deferred theme.js, plain counter', theme + counter.replace(' defer>', '>'), 'defers theme.js but not'),
    ]
    bad = []
    for name, html, expected in cases:
        found = counter_problems(html)
        if expected is None and found:
            bad.append(f'counter check flagged good input ({name}): {found}')
        if expected is not None and not any(expected in f for f in found):
            bad.append(f'counter check missed planted input ({name})')

    sheet = '<noscript><link rel="stylesheet" href="/noscript.css?v=0" integrity="sha384-x"></noscript>'
    js_body = '<body class="js-enabled home-page">'
    finder = '<div class="page-finder" role="search"><input class="page-finder-input"></div>'
    frame = '<iframe data-src="https://example.test/embed" title="t"></iframe>'
    cases = [
        ('js-enabled body with the link', sheet + js_body, None),
        ('finder field and preview frame with the link', sheet + js_body + finder + frame, None),
        ('page with nothing that needs the file', '<body><iframe src="https://example.test/"></iframe></body>', None),
        ('longer class names only', '<body class="js-enabled-later"><p class="page-finder-status"></p></body>', None),
        ('js-enabled body, no link', js_body, 'js-enabled'),
        ('link outside a noscript',
         '<link rel="stylesheet" href="/noscript.css">' + js_body, 'js-enabled'),
        ('link only inside a comment', '<!-- ' + sheet + ' -->' + js_body, 'js-enabled'),
        ('noscript holding some other stylesheet',
         '<noscript><link rel="stylesheet" href="/other.css"></noscript>' + js_body, 'js-enabled'),
        ('finder field, no link', '<body>' + finder + '</body>', 'Find on this page'),
        ('preview frame, no link', '<body>' + frame + '</body>', 'data-src'),
    ]
    for name, html, expected in cases:
        found = noscript_problems(html)
        if expected is None and found:
            bad.append(f'noscript check flagged good input ({name}): {found}')
        if expected is not None and not any(expected in f for f in found):
            bad.append(f'noscript check missed planted input ({name})')
    return bad


def main() -> int:
    check = '--check' in sys.argv
    root = pathlib.Path(__file__).resolve().parent.parent
    changed, already, skipped = [], 0, []
    counted, counter_bad = 0, []
    dependent, noscript_bad = 0, []

    if check:
        broken = self_test()
        if broken:
            print('SELF-TEST FAILED: this checker cannot be trusted.', file=sys.stderr)
            for b in broken:
                print(f'  {b}', file=sys.stderr)
            return 1

    for f in sorted(root.rglob('*.html')):
        rel = f.relative_to(root)
        if SKIP_DIRS.intersection(rel.parts[:-1]) or f.name in SKIP_FILES:
            continue
        text = f.read_text(encoding='utf-8')
        if check:
            if any(COUNTER_ATTR.search(bare) for _, bare in script_tags(text)):
                counted += 1
            counter_bad += [f'{rel}: {problem}' for problem in counter_problems(text)]
            bare = COMMENT.sub('', text)
            if any(pattern.search(bare) for _, pattern in NOSCRIPT_NEEDS):
                dependent += 1
            noscript_bad += [f'{rel}: {problem}' for problem in noscript_problems(text)]
        if '/theme.js' not in text and 'style.css' not in text:
            continue  # not one of ours
        if '/theme.js' in text:
            already += 1
            continue
        m = PRELOAD.search(text) or SHEET.search(text)
        if not m:
            skipped.append(str(rel))
            continue
        if not check:
            f.write_text(text[:m.start()] + TAG + text[m.start():], encoding='utf-8')
        changed.append(str(rel))

    if skipped:
        print('No style.css link found in: ' + ', '.join(skipped), file=sys.stderr)
    if check:
        if changed:
            print(f'{len(changed)} page(s) missing the theme.js tag: '
                  + ', '.join(changed[:5]) + ('...' if len(changed) > 5 else ''),
                  file=sys.stderr)
        if counter_bad:
            print(f'{len(counter_bad)} analytics counter problem(s); the opt-out in '
                  'theme.js has to run before the counter:', file=sys.stderr)
            for line in counter_bad:
                print(f'  {line}', file=sys.stderr)
        if noscript_bad:
            print(f'{len(noscript_bad)} noscript.css problem(s); without the link the nav '
                  'cannot be reached with scripts off:', file=sys.stderr)
            for line in noscript_bad:
                print(f'  {line}', file=sys.stderr)
        if changed or counter_bad or noscript_bad:
            return 1
        print(f'✓ theme.js tag present on all {already} pages')
        print(f'✓ theme.js runs ahead of the analytics counter on all {counted} pages that load it')
        print(f'✓ noscript.css linked in a <noscript> on all {dependent} pages that depend on it')
        return 0

    print(f'inserted={len(changed)} already-present={already} skipped={len(skipped)}')
    if changed:
        print('Now run: python3 update_sri.py')
    return 1 if skipped else 0


if __name__ == '__main__':
    sys.exit(main())
