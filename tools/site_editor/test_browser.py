"""Browser tests for the in-page editor, driven through Playwright (Chromium).

Run with: python3 tools/edit_site.py --self-test browser --browser
"""

from __future__ import annotations

import re
import time
from pathlib import Path

from site_editor.gates import Gate
from site_editor.gitflow import Repo
from site_editor.server import Editor, make_server
from site_editor.srcmap import text_hash
from site_editor.test_server import Site

try:
    from playwright.sync_api import sync_playwright
    SKIP_REASON = None
except ImportError:
    SKIP_REASON = 'Playwright is not installed for this Python (see CLAUDE.md, "Playwright and the image generators").'

REPO = Path(__file__).resolve().parent.parent.parent
MARK = re.compile(r'<!--ed:\d+:[0-9a-f]{8}(:L\d+)?-->')
EDITOR_TAG = re.compile(r'<script defer src="/__edit__/editor\.js"[^>]*></script>\n')

_pw = _browser = None
_open = []

CASES = ['', 'a', 'About us', '  wrapped\n      across   lines\t', 'Tom & Jerry', 'caf\u00e9 \u2192 na\u00efve',
         'a\u00a0b', '\u00a0', '\U0001f512 locked', 'x' * 500, '\u4e2d\u6587', 'tab\tand\ffeed']

FIND = '''(text) => {
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = w.nextNode())) {
    if (n.data.replace(/[ \\t\\n\\r\\f]+/g, ' ').trim() !== text) continue;
    const r = document.createRange();
    r.selectNodeContents(n);
    const b = [...r.getClientRects()].find(q => q.width > 2);
    if (b) return {x: b.left + Math.min(b.width / 2, 20), y: b.top + b.height / 2};
  }
  return null;
}'''

RECTS = '''(sel) => [...document.querySelectorAll(sel)].filter(e => !e.closest('#csoh-editor-host') && e.tagName !== 'SCRIPT').map(e => {
  const b = e.getBoundingClientRect();
  return [e.tagName, Math.round(b.left), Math.round(b.top), Math.round(b.width), Math.round(b.height)].join(' ');
})'''


def browser():
    global _pw, _browser
    if _browser is None:
        _pw = sync_playwright().start()
        _browser = _pw.chromium.launch()
    return _browser


def teardown_module():
    global _pw, _browser
    for ctx, httpd in _open:
        ctx.close()
        if httpd:
            httpd.shutdown()
            httpd.server_close()
    _open.clear()
    if _browser:
        _browser.close()
        _pw.stop()
    _pw = _browser = None


class B:
    """One throwaway site, one browser page on it, in edit mode."""

    def __init__(self, path='/about.html', edit=True):
        self.site = Site()
        self.site.wait_gates()
        self.work = self.site.work
        self.base = f'http://127.0.0.1:{self.site.port}'
        self.ctx = browser().new_context(viewport={'width': 1200, 'height': 900})
        _open.append((self.ctx, self.site.httpd))
        self.page = self.ctx.new_page()
        self.errors = []
        self.page.on('pageerror', lambda e: self.errors.append(str(e)))
        self.page.goto(self.base + path)
        self.ready()
        if edit:
            self.page.evaluate('window.__csohEditor.setMode(true)')

    def ready(self):
        self.page.wait_for_function('window.__csohEditor && window.__csohEditor.ready', timeout=10000)

    def click_text(self, text):
        at = self.page.evaluate(FIND, text)
        assert at, f'no text {text!r} on the page'
        self.page.mouse.move(at['x'], at['y'])
        self.page.mouse.click(at['x'], at['y'])

    def type_over(self, text):
        self.page.keyboard.press('ControlOrMeta+a')
        self.page.keyboard.insert_text(text)

    def paste(self, plain, rich=None):
        self.page.evaluate('''([plain, rich]) => {
          const dt = new DataTransfer();
          dt.setData('text/plain', plain);
          if (rich) dt.setData('text/html', rich);
          document.activeElement.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true}));
        }''', [plain, rich])

    def toast(self):
        return self.page.evaluate('window.__csohEditor.lastToast') or ''

    def pending(self):
        return self.page.evaluate('window.__csohEditor.pending().map(p => p.new)')

    def fields(self):
        return self.page.locator('ed-t').count()

    def bar_text(self):
        return self.page.locator('#csoh-editor-host .bar').inner_text()

    def save_and_wait(self, expect_in_file):
        self.page.keyboard.press('ControlOrMeta+s')
        for _ in range(100):
            if expect_in_file in (self.work / 'about.html').read_text():
                break
            time.sleep(0.05)
        else:
            raise AssertionError(f'{expect_in_file!r} never reached the file; toast: {self.toast()!r}')
        self.page.wait_for_function('window.__csohEditor && window.__csohEditor.ready && !document.querySelector("ed-t")', timeout=10000)


def test_browser_hash_matches_python():
    b = B(edit=False)
    assert b.page.evaluate('cases => cases.map(window.__csohEditor.hash)', CASES) == [text_hash(c) for c in CASES]


def test_browser_runs_are_found_and_view_mode_is_inert():
    b = B(edit=False)
    info = b.page.evaluate('({n: window.__csohEditor.runs.length, locked: window.__csohEditor.runs.filter(r => r.lock).length})')
    assert info['n'] >= 6 and info['locked'] == 2, info   # Home in the menu, Made by in the footer
    b.click_text('Contact')
    b.page.wait_for_url('**/index.html')
    assert not b.errors, b.errors


def test_browser_edit_save_reload():
    b = B()
    before = (b.work / 'about.html').read_bytes()
    b.click_text('About us')
    assert b.fields() == 1
    b.type_over('About the group')
    assert 'About the group' not in (b.work / 'about.html').read_text()
    b.save_and_wait('About the group')
    assert b.page.locator('h1').inner_text() == 'About the group'
    assert (b.work / 'about.html').read_bytes() == before.replace(b'About us', b'About the group')
    assert 'Saved' in b.toast() and not b.errors, (b.toast(), b.errors)


def test_browser_edit_inside_a_wrapped_paragraph_changes_one_word():
    b = B()
    before = (b.work / 'about.html').read_bytes()
    b.click_text('We meet weekly & talk shop. Reach us through the')
    b.page.keyboard.press('ControlOrMeta+a')
    b.page.keyboard.insert_text('We meet monthly & talk shop. Reach us through the')
    b.save_and_wait('monthly')
    assert (b.work / 'about.html').read_bytes() == before.replace(b'weekly', b'monthly')


def test_browser_locked_run_shows_reason_and_stays():
    b = B()
    b.click_text('Made by')
    assert 'sync_chrome.py' in b.toast() and b.fields() == 0


def test_browser_script_changed_text_is_not_editable():
    b = B()
    b.click_text('Rewritten by script')
    assert 'added by a script' in b.toast() and b.fields() == 0


def test_browser_link_does_not_navigate_in_edit_mode():
    b = B()
    b.click_text('Contact')
    time.sleep(0.3)
    assert b.page.url.endswith('/about.html') and b.fields() == 1


def test_browser_escape_restores_and_unchanged_field_unwraps():
    b = B()
    b.click_text('About us')
    b.type_over('Something else')
    b.page.keyboard.press('Escape')
    assert b.fields() == 0 and b.pending() == [] and b.page.locator('h1').inner_text() == 'About us'
    b.click_text('About us')
    b.page.keyboard.press('Enter')
    assert b.fields() == 0 and b.page.locator('h1').inner_text() == 'About us'


def test_browser_paste_is_single_line_plain():
    b = B()
    b.click_text('About us')
    b.page.keyboard.press('ControlOrMeta+a')
    b.paste('<b>Line one</b>\nline two', '<b>Line one</b><br>line two')
    assert b.pending() == ['<b>Line one</b> line two'], b.pending()
    assert b.page.locator('ed-t b').count() == 0
    b.save_and_wait('&lt;b&gt;Line one&lt;/b&gt; line two')


def test_browser_stale_save_keeps_text():
    b = B()
    b.click_text('About us')
    b.type_over('About the group')
    with open(b.work / 'about.html', 'a') as f:
        f.write('<!-- another session -->\n')
    b.page.keyboard.press('ControlOrMeta+s')
    b.page.wait_for_function('(window.__csohEditor.lastToast || "").includes("changed")', timeout=5000)
    assert b.pending() == ['About the group'] and 'About us' in (b.work / 'about.html').read_text()


def test_browser_dash_warning_and_empty_block():
    b = B()
    b.click_text('About us')
    b.type_over('A \u2014 B')
    assert 'dashes' in b.bar_text()
    b.type_over('   ')
    assert b.page.locator('#csoh-editor-host .save').is_disabled()
    assert 'emptied' in b.bar_text()


def test_browser_cannot_leave_edit_mode_with_unsaved_changes():
    b = B()
    b.click_text('About us')
    b.type_over('About the group')
    b.page.locator('#csoh-editor-host .toggle').click()
    assert 'Save or discard' in b.toast() and b.pending() == ['About the group']
    b.page.locator('#csoh-editor-host .discard').click()
    assert b.pending() == [] and b.page.locator('h1').inner_text() == 'About us'


def test_browser_changes_panel_lists_saved_edits_and_pushes():
    b = B()
    b.click_text('About us')
    b.type_over('About the group')
    b.save_and_wait('About the group')
    b.page.locator('#csoh-editor-host .changes').click()
    panel = b.page.locator('#csoh-editor-host .panel')
    panel.get_by_text('About the group').wait_for(timeout=5000)
    assert 'about.html' in panel.inner_text() and 'All checks pass' in panel.inner_text()
    panel.locator('.push').click()
    panel.get_by_text('https://example.test/pr/1').wait_for(timeout=15000)
    assert (b.site.t / 'gh-title.txt').read_text() == 'Site edits: about.html'


def strip(html_text):
    return EDITOR_TAG.sub('', MARK.sub('', html_text))


def compare(ctx, url, selector):
    """Load `url` as the editor serves it and again with the editor's additions removed. Returns both measurements."""
    out = []
    for plain in (False, True):
        page = ctx.new_page()
        errors = []
        page.on('pageerror', lambda e, errors=errors: errors.append(str(e)))
        page.route('**/*', lambda route: route.continue_() if '127.0.0.1' in route.request.url else route.abort())
        if plain:
            def handler(route):
                resp = route.fetch()
                route.fulfill(response=resp, body=strip(resp.text()))
            page.route(url, handler)
        page.goto(url, wait_until='load')
        page.wait_for_timeout(600)
        out.append((page.evaluate(RECTS, selector), errors))
        page.close()
    return out


def test_browser_layout_unchanged_by_comments():
    b = B(edit=False)
    (with_ed, e1), (plain, e2) = compare(b.ctx, b.base + '/about.html', 'body *')
    assert len(with_ed) > 10 and with_ed == plain, [x for x in zip(with_ed, plain) if x[0] != x[1]][:5]
    assert e1 == e2 == []
    # Control: the comparison must be able to see a difference.
    assert strip('<pre>\n<!--ed:0:00000000-->x</pre>') == '<pre>\nx</pre>'


def test_browser_real_pages_render_the_same():
    editor = Editor(REPO, Repo(REPO), gate_list=[], can_push=False)
    httpd = make_server(editor, 0)
    import threading
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    ctx = browser().new_context(viewport={'width': 1200, 'height': 900})
    _open.append((ctx, httpd))
    first = lambda pattern: sorted(p.relative_to(REPO).as_posix() for p in REPO.glob(pattern))[0]  # noqa: E731
    pages = ['index.html', 'about.html', 'glossary.html', 'faq.html', 'breach-timeline.html', 'topics.html',
             first('breaches/*.html'), first('breaches/beginner/*.html'), first('howto/*.html'), first('meetings/2*.html')]
    bad = []
    for rel in pages:
        (with_ed, e1), (plain, e2) = compare(ctx, f'http://127.0.0.1:{editor.port}/{rel}', 'main *')
        if len(with_ed) < 20:
            bad.append(f'{rel}: only {len(with_ed)} elements measured')
        elif with_ed != plain:
            diff = [x for x in zip(with_ed, plain) if x[0] != x[1]]
            bad.append(f'{rel}: {len(diff)} boxes differ, first {diff[0]}')
        if e1 != e2:
            bad.append(f'{rel}: script errors differ: {e1[:2]} vs {e2[:2]}')
    assert not bad, bad


def test_browser_panel_lists_a_non_page_change_without_a_link():
    b = B()
    css = b.work / 'style.css'
    before = css.read_bytes()
    css.write_bytes(before + b'/* fixer */\n')
    b.page.locator('#csoh-editor-host .changes').click()
    panel = b.page.locator('#csoh-editor-host .panel')
    panel.get_by_text('style.css').wait_for(timeout=5000)
    assert panel.locator('a').count() == 0 and 'not a page' in panel.inner_text()
    b.page.once('dialog', lambda d: d.accept())
    panel.get_by_role('button', name='Discard file').click()
    panel.get_by_text('Nothing saved yet.').wait_for(timeout=5000)
    assert css.read_bytes() == before


def test_browser_toast_does_not_cover_the_panel():
    b = B()
    b.page.locator('#csoh-editor-host .changes').click()
    b.click_text('Made by')     # a locked run: raises a notice
    boxes = b.page.evaluate('''() => {
      const r = document.querySelector('#csoh-editor-host').shadowRoot;
      const box = (s) => { const q = r.querySelector(s).getBoundingClientRect(); return [q.left, q.top, q.right, q.bottom]; };
      return {toast: box('.toast'), panel: box('.panel')};
    }''')
    t, p = boxes['toast'], boxes['panel']
    assert t[2] <= p[0] or t[0] >= p[2] or t[3] <= p[1] or t[1] >= p[3], boxes


def _open_panel_with_one_saved_edit():
    b = B()
    b.click_text('About us')
    b.type_over('About the group')
    b.save_and_wait('About the group')
    b.page.locator('#csoh-editor-host .changes').click()
    b.page.locator('#csoh-editor-host .panel .push').wait_for()
    b.page.wait_for_function('''() => document.querySelector('#csoh-editor-host').shadowRoot.querySelector('.panel-body').innerText.includes('All checks pass')''')
    return b


def test_browser_panel_is_not_rebuilt_while_nothing_changes():
    # The panel polls for check results. Rebuilding it on every poll replaces the buttons under the
    # pointer, closes an opened Output section, and drops a click that is in progress.
    b = _open_panel_with_one_saved_edit()
    button = b.page.locator('#csoh-editor-host .panel .push').element_handle()
    time.sleep(3.5)     # more than two polls
    assert button.evaluate('el => el.isConnected'), 'the Push button was replaced while nothing changed'


def test_browser_a_slow_click_on_push_still_pushes():
    b = _open_panel_with_one_saved_edit()
    box = b.page.locator('#csoh-editor-host .panel .push').bounding_box()
    x, y = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
    b.page.mouse.move(x, y)
    b.page.mouse.down()
    time.sleep(2)       # a poll lands while the button is held
    b.page.mouse.up()
    b.page.locator('#csoh-editor-host .panel').get_by_text('https://example.test/pr/1').wait_for(timeout=15000)


def test_browser_push_shows_progress_at_once_and_cannot_be_pressed_twice():
    b = _open_panel_with_one_saved_edit()
    (b.site.t / 'slow.py').write_text('import time\ntime.sleep(3)\n')
    b.site.editor.gates = [Gate('slow', 'Slow check', [str(b.site.t / 'slow.py')], None, 'h')]
    # Progress must not depend on another round trip: hold every state request from here on.
    b.page.route('**/__edit__/api/state', lambda route: None)
    b.page.locator('#csoh-editor-host .panel .push').click()
    panel = b.page.locator('#csoh-editor-host .panel')
    panel.get_by_text('Running the checks').wait_for(timeout=1000)
    assert panel.locator('.push').is_disabled()
    b.page.unroute('**/__edit__/api/state')
    panel.get_by_text('https://example.test/pr/1').wait_for(timeout=20000)
    assert (b.site.t / 'gh.log').read_text().count('pr create') == 1


def test_browser_push_offers_no_way_past_a_check_that_must_pass():
    b = _open_panel_with_one_saved_edit()
    (b.site.t / 'fail.py').write_text('import sys\nsys.exit(1)\n')
    panel = b.page.locator('#csoh-editor-host .panel')
    b.site.editor.gates = [Gate('soft', 'Soft check', [str(b.site.t / 'fail.py')], None, 'h')]
    panel.locator('.push').click()
    panel.get_by_text('Open the pull request anyway').wait_for(timeout=10000)    # control: an ordinary check can be passed
    b.site.editor.gates = [Gate('hard', 'Hard check', [str(b.site.t / 'fail.py')], None, 'h', must_pass=True)]
    panel.locator('.push').click()
    panel.get_by_text('has to pass').wait_for(timeout=10000)
    assert panel.get_by_text('Open the pull request anyway').count() == 0
