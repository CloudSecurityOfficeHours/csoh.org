"""Tests for the server: what it serves, what it refuses, and what a save writes.

Run with: python3 tools/edit_site.py --self-test test_server
"""

from __future__ import annotations

import hashlib
import http.client
import json
import re
import threading
import time

from site_editor.gates import Gate
from site_editor.gitflow import Repo
from site_editor.server import Editor, make_server
from site_editor.srcmap import build_map, decode
from site_editor.testutil import make_site, tmp

_servers = []


class Response:
    def __init__(self, status, body):
        self.status, self.text = status, body.decode('utf-8', 'replace')

    @property
    def json(self):
        return json.loads(self.text)


class Site:
    def __init__(self):
        self.t = tmp()
        self.work, env = make_site(self.t)
        (self.t / 'pass.py').write_text('')
        (self.t / 'switch.py').write_text(
            'import sys, pathlib\nsys.exit("about.html holds FAILGATE" if "FAILGATE" in pathlib.Path("about.html").read_text() else 0)\n')
        (self.t / 'fix.py').write_text(
            'import pathlib\np = pathlib.Path("about.html")\np.write_text(p.read_text().replace("FAILGATE", "FIXED"))\n')
        gates = [Gate('pass', 'Always passes', [str(self.t / 'pass.py')], None, 'h'),
                 Gate('switch', 'Fails on FAILGATE', [str(self.t / 'switch.py')], [str(self.t / 'fix.py')], 'h')]
        self.editor = Editor(self.work, Repo(self.work, env), gates)
        self.httpd = make_server(self.editor, 0)
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.editor.start_gates()
        _servers.append(self.httpd)

    def _request(self, method, path, body=None, token='', origin='', host=None):
        headers = {'Host': host or f'127.0.0.1:{self.port}'}
        if token is not None:
            headers['X-Site-Editor-Token'] = token or self.editor.token
        data = None
        if method == 'POST':
            headers['Content-Type'] = 'application/json'
            headers['Origin'] = origin or f'http://127.0.0.1:{self.port}'
            data = json.dumps(body).encode()
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=30)
        conn.request(method, path, body=data, headers=headers)
        r = conn.getresponse()
        out = Response(r.status, r.read())
        self.cache_control = r.getheader('Cache-Control')
        conn.close()
        return out

    def get(self, path, **kw):
        return self._request('GET', path, **kw)

    def post(self, path, body, **kw):
        return self._request('POST', path, body, **kw)

    def save_body(self, page, old, new):
        data = (self.work / page).read_bytes()
        pm = build_map(data.decode('utf-8'), page)
        for r in pm.runs:
            text = decode(pm.source[r.start:r.end])
            if ' '.join(text.split()) == old:
                return {'page': page, 'sha': hashlib.sha256(data).hexdigest(), 'edits': [{'n': r.n, 'old': text, 'new': new}]}
        raise AssertionError(f'no run reads {old!r}')

    def state(self):
        return self.get('/__edit__/api/state').json

    def wait_gates(self):
        for _ in range(200):
            g = self.state()['gates']
            if g['status'] == 'done':
                return g['results']
            time.sleep(0.05)
        raise AssertionError('gates never finished')


def start():
    return Site()


def teardown_module():
    for httpd in _servers:
        httpd.shutdown()
        httpd.server_close()
    _servers.clear()


def test_page_is_annotated_and_file_is_untouched():
    s = start()
    before = (s.work / 'about.html').read_bytes()
    r = s.get('/about.html')
    assert r.status == 200 and s.cache_control == 'no-store'
    assert '<!--ed:0:' in r.text and f'data-token="{s.editor.token}"' in r.text and 'integrity=' not in r.text
    assert f'data-sha="{hashlib.sha256(before).hexdigest()}"' in r.text and 'data-page="about.html"' in r.text
    assert re.sub(r'<!--ed:\d+:[0-9a-f]{8}(:L\d+)?-->', '', r.text).count('About us') == 1
    assert (s.work / 'about.html').read_bytes() == before


def test_root_serves_the_home_page_and_tools_html_is_not_annotated():
    s = start()
    assert 'Welcome' in s.get('/').text and '<!--ed:' in s.get('/').text
    plain = s.get('/tools/template.html')
    assert plain.status == 200 and '<!--ed:' not in plain.text and 'data-token' not in plain.text


def test_only_tracked_files_are_served():
    s = start()
    (s.work / '.env').write_text('SECRET=1')
    (s.work / 'notes.txt').write_text('x')
    got = [s.get(p).status for p in ('/.env', '/notes.txt', '/.git/config', '/../x', '/%2e%2e/origin.git/HEAD', '/style.css?v=1')]
    assert got == [404, 404, 404, 404, 404, 200], got


def test_api_refuses_missing_token_foreign_origin_and_foreign_host():
    s = start()
    good = s.save_body('about.html', 'About us', 'About the group')
    assert s.post('/__edit__/api/save', good, token=None).status == 403
    assert s.post('/__edit__/api/save', good, token='wrong').status == 403
    assert s.post('/__edit__/api/save', good, origin='https://evil.example').status == 403
    assert s.post('/__edit__/api/save', good, origin='null').status == 403
    assert s.post('/__edit__/api/save', good, host='evil.example').status == 403
    assert s.get('/about.html', host='evil.example').status == 403
    assert s.get('/__edit__/api/state', token=None).status == 403
    assert 'About us' in (s.work / 'about.html').read_text()
    assert s.post('/__edit__/api/save', good).status == 200


def test_post_needs_a_json_content_type():
    # A cross-site form can post text/plain without a preflight. It must not reach the API.
    s = start()
    body = json.dumps(s.save_body('about.html', 'About us', 'About the group')).encode()
    conn = http.client.HTTPConnection('127.0.0.1', s.port, timeout=30)
    conn.request('POST', '/__edit__/api/save', body=body, headers={
        'Content-Type': 'text/plain', 'Origin': f'http://127.0.0.1:{s.port}', 'X-Site-Editor-Token': s.editor.token})
    assert conn.getresponse().status == 403
    conn.close()
    assert 'About us' in (s.work / 'about.html').read_text()


def test_save_writes_only_the_edit_and_undo_restores_bytes():
    s = start()
    before = (s.work / 'about.html').read_bytes()
    assert s.post('/__edit__/api/save', s.save_body('about.html', 'About us', 'About the group')).status == 200
    assert (s.work / 'about.html').read_bytes() == before.replace(b'About us', b'About the group')
    st = s.state()
    assert st['changes'][0]['pairs'] == [{'before': 'About us', 'after': 'About the group'}] and st['can_undo']
    assert s.post('/__edit__/api/undo', {}).status == 200
    assert (s.work / 'about.html').read_bytes() == before and not s.state()['can_undo']
    assert s.post('/__edit__/api/undo', {}).status == 409


def test_undo_refuses_when_the_file_moved_on():
    s = start()
    s.post('/__edit__/api/save', s.save_body('about.html', 'About us', 'About the group'))
    p = s.work / 'about.html'
    p.write_text(p.read_text().replace('Contact', 'Reach us'))
    assert s.post('/__edit__/api/undo', {}).status == 409
    assert 'About the group' in p.read_text() and 'Reach us' in p.read_text()


def test_save_refuses_stale_sha():
    s = start()
    body = s.save_body('about.html', 'About us', 'About the group')
    p = s.work / 'about.html'
    p.write_text(p.read_text().replace('Contact', 'Reach us'))
    r = s.post('/__edit__/api/save', body)
    assert r.status == 409 and r.json['code'] == 'stale'
    assert 'About us' in p.read_text()


def test_save_refuses_locked_run_and_untracked_page():
    s = start()
    r = s.post('/__edit__/api/save', s.save_body('about.html', 'Made by', 'x'))
    assert r.status == 409 and r.json['code'] == 'locked' and 'sync_chrome.py' in r.json['error']
    assert s.post('/__edit__/api/save', {'page': 'tools/template.html', 'sha': '', 'edits': []}).status == 404
    assert s.post('/__edit__/api/save', {'page': '../outside.html', 'sha': '', 'edits': []}).status == 404
    assert s.post('/__edit__/api/save', {'page': 'style.css', 'sha': '', 'edits': []}).status == 404
    assert s.post('/__edit__/api/save', ['not', 'an', 'object']).status == 400


def test_discard_restores_one_page():
    s = start()
    s.post('/__edit__/api/save', s.save_body('about.html', 'About us', 'About the group'))
    s.post('/__edit__/api/save', s.save_body('index.html', 'Welcome', 'Hello'))
    assert s.post('/__edit__/api/discard', {'page': 'about.html'}).status == 200
    st = s.state()
    assert [c['page'] for c in st['changes']] == ['index.html'] and st['can_undo']
    assert 'About us' in (s.work / 'about.html').read_text()


def test_gates_rerun_after_save_and_block_push_until_forced():
    s = start()
    assert [g['ok'] for g in s.wait_gates()] == [True, True]
    s.post('/__edit__/api/save', s.save_body('about.html', 'About us', 'About FAILGATE'))
    assert [g['ok'] for g in s.wait_gates()] == [True, False]
    r = s.post('/__edit__/api/push', {'force': False})
    assert r.status == 409 and r.json['gates'][0]['id'] == 'switch'
    assert not (s.t / 'gh.log').exists()
    assert s.post('/__edit__/api/push', {'force': True}).json == {'url': 'https://example.test/pr/1', 'created': True}
    assert s.state()['changes'] == [] and not s.state()['can_undo']


def test_a_gate_failing_before_any_edit_does_not_block_push():
    s = start()
    p = s.work / 'about.html'
    p.write_text(p.read_text().replace('About us', 'About FAILGATE'))
    s.editor.repo.git('commit', '-q', '-am', 'already broken')
    s.editor.repo.git('push', '-q', 'origin', 'HEAD:main')
    s.editor.repo.git('fetch', '-q', 'origin')
    s.editor.baseline = None
    s.editor.start_gates()
    assert [g['was_failing'] for g in s.wait_gates()] == [False, True]
    s.post('/__edit__/api/save', s.save_body('index.html', 'Welcome', 'Hello'))
    assert s.post('/__edit__/api/push', {'force': False}).status == 200


def test_fix_runs_and_changes_join_the_change_set():
    s = start()
    s.wait_gates()
    s.post('/__edit__/api/save', s.save_body('about.html', 'About us', 'About FAILGATE'))
    s.wait_gates()
    assert s.post('/__edit__/api/fix', {'gate': 'switch'}).status == 200
    assert all(g['ok'] for g in s.wait_gates()) and not s.state()['can_undo']
    assert s.state()['changes'][0]['pairs'] == [{'before': 'About us', 'after': 'About FIXED'}]
    assert s.post('/__edit__/api/fix', {'gate': 'pass'}).status == 400


def test_a_dropped_connection_prints_nothing():
    # Browsers drop idle connections all day. That must not put a traceback on the terminal.
    import contextlib
    import io
    import socket
    import struct
    s = start()
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        sock = socket.create_connection(('127.0.0.1', s.port))
        sock.sendall(b'GET /about.html HTTP/1.1\r\nHost: 127.0.0.1:%d\r\n\r\n' % s.port)
        sock.recv(100)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack('ii', 1, 0))  # close with a reset
        sock.close()
        time.sleep(0.3)
    assert err.getvalue() == '', err.getvalue()[-300:]


def test_discard_restores_a_changed_file_that_is_not_a_page():
    # A fixer can change the sitemap or a README. Those appear in the change list, so they must be discardable too.
    s = start()
    css = s.work / 'style.css'
    before = css.read_bytes()
    css.write_bytes(before + b'/* fixer */\n')
    assert s.post('/__edit__/api/discard', {'page': 'style.css'}).status == 200
    assert css.read_bytes() == before
    assert s.post('/__edit__/api/discard', {'page': 'style.css'}).status == 404      # nothing to discard now
    (s.work / 'notes.txt').write_text('mine')
    assert s.post('/__edit__/api/discard', {'page': 'notes.txt'}).status == 404
    assert s.post('/__edit__/api/discard', {'page': '../origin.git/HEAD'}).status == 404
    assert (s.work / 'notes.txt').read_text() == 'mine'


def test_each_action_is_logged_for_the_terminal():
    # The page can fail to show what happened. The terminal must say whether a request arrived and how it ended.
    s = start()
    lines = []
    s.editor.log = lines.append
    s.wait_gates()
    s.post('/__edit__/api/save', s.save_body('about.html', 'About us', 'About the group'))
    s.post('/__edit__/api/save', s.save_body('about.html', 'Made by', 'x'))
    s.post('/__edit__/api/push', {'force': False})
    s.post('/__edit__/api/push', {'force': False})
    assert lines == [
        'save about.html: 1 edit(s) written',
        'save about.html: refused (The menu, logo and footer are the same on every page. They are written by tools/sync_chrome.py.)',
        'push: started',
        'push: pull request opened https://example.test/pr/1',
        'push: started',
        'push: refused (Nothing to push.)',
    ], lines


def test_an_unexpected_error_reaches_the_page_and_the_terminal():
    s = start()
    lines = []
    s.editor.log = lines.append
    s.wait_gates()
    s.post('/__edit__/api/save', s.save_body('about.html', 'About us', 'About the group'))

    def boom():
        raise RuntimeError('boom')
    s.editor.repo.push = boom
    r = s.post('/__edit__/api/push', {'force': False})
    assert r.status == 500 and 'boom' in r.json['error'], (r.status, r.text)
    assert lines[-1] == 'push: failed (RuntimeError: boom)', lines
    assert s.state()['changes'], 'the server must keep answering after an error'


def _raw(port, *chunks, wait=0.6):
    """Send each chunk on one connection, reading what comes back after each. Returns (bytes, closed_by_server)."""
    import socket
    sock = socket.create_connection(('127.0.0.1', port))
    sock.settimeout(wait)
    out, closed = b'', False
    for chunk in chunks:
        try:
            sock.sendall(chunk)
        except OSError:
            closed = True
            break
        try:
            while True:
                got = sock.recv(65536)
                if not got:
                    closed = True
                    break
                out += got
        except TimeoutError:
            pass
        except OSError:
            closed = True
        if closed:
            break
    sock.close()
    return out, closed


def test_an_unread_body_is_never_parsed_as_the_next_request():
    # A refused POST whose body is left in the socket would be read as a new request, with whatever
    # Host, Origin and token the body carries. The connection must close instead.
    s = start()
    token = s.editor.token
    own = f'127.0.0.1:{s.port}'
    before = (s.work / 'about.html').read_bytes()
    save = json.dumps(s.save_body('about.html', 'About us', 'Owned')).encode()
    smuggled = [
        f'GET /about.html HTTP/1.1\r\nHost: {own}\r\n\r\n'.encode(),
        (f'POST /__edit__/api/save HTTP/1.1\r\nHost: {own}\r\nOrigin: http://{own}\r\nX-Site-Editor-Token: {token}\r\n'
         f'Content-Type: application/json\r\nContent-Length: {len(save)}\r\n\r\n').encode() + save,
    ]
    heads = [
        'POST /__edit__/api/save HTTP/1.1\r\nHost: evil.example\r\nContent-Type: application/json\r\nContent-Length: 2100000\r\n\r\n',
        f'POST /__edit__/api/save HTTP/1.1\r\nHost: {own}\r\nContent-Length: abc\r\n\r\n',
        f'POST /__edit__/api/save HTTP/1.1\r\nHost: {own}\r\nContent-Length: 5\r\nContent-Length: 0\r\n\r\n',
        f'POST /__edit__/api/save HTTP/1.1\r\nHost: {own}\r\nTransfer-Encoding: chunked\r\n\r\n',
        f'GET /nope HTTP/1.1\r\nHost: {own}\r\nContent-Length: 400\r\n\r\n',
    ]
    for head in heads:
        for inner in smuggled:
            out, closed = _raw(s.port, head.encode(), inner)
            assert out[:9] == b'HTTP/1.1 ' and out[9:10] == b'4', (head, out[:40])
            assert closed and out.count(b'HTTP/1.1 ') == 1 and token.encode() not in out, (head, out[:80])
    assert (s.work / 'about.html').read_bytes() == before
    # Control: a well-formed request with a body it declares is still answered.
    assert s.post('/__edit__/api/save', s.save_body('about.html', 'About us', 'About the group')).status == 200


def test_a_request_with_two_host_headers_is_refused():
    s = start()
    for hosts in (f'Host: 127.0.0.1:{s.port}\r\nHost: evil.example', f'Host: evil.example\r\nHost: 127.0.0.1:{s.port}'):
        out, _ = _raw(s.port, f'GET /about.html HTTP/1.1\r\n{hosts}\r\n\r\n'.encode())
        assert out.startswith(b'HTTP/1.1 403') and s.editor.token.encode() not in out, out[:60]


def test_pages_cannot_be_framed_by_another_site():
    # A page on another origin could frame the editor and steer clicks onto Push.
    s = start()
    conn = http.client.HTTPConnection('127.0.0.1', s.port, timeout=30)
    for path in ('/about.html', '/style.css', '/__edit__/editor.js', '/nope'):
        conn.request('GET', path, headers={'Host': f'127.0.0.1:{s.port}'})
        r = conn.getresponse()
        r.read()
        assert r.getheader('Content-Security-Policy') == "frame-ancestors 'self'" and r.getheader('X-Frame-Options') == 'SAMEORIGIN', path
    conn.close()


def test_malformed_requests_get_an_answer_not_a_dropped_connection():
    s = start()
    good = s.save_body('about.html', 'About us', 'About the group')
    assert s.post('/__edit__/api/save', {**good, 'edits': ['not an object']}).status == 400
    assert s.post('/__edit__/api/save', {**good, 'edits': [{'n': 'x', 'old': 1, 'new': None}]}).status == 400
    assert 'About us' in (s.work / 'about.html').read_text()


def test_a_token_header_that_is_not_ascii_is_refused_not_a_crash():
    s = start()
    out, _ = _raw(s.port, (f'GET /__edit__/api/state HTTP/1.1\r\nHost: 127.0.0.1:{s.port}\r\nX-Site-Editor-Token: caf\u00e9\r\n\r\n').encode('latin-1'))
    assert out.startswith(b'HTTP/1.1 403'), out[:60]


def test_a_check_that_must_pass_cannot_be_forced():
    # Some findings must never reach a public pull request, whatever the person clicks.
    s = start()
    s.wait_gates()
    (s.t / 'fail.py').write_text('import sys\nprint("private link found")\nsys.exit(1)\n')
    s.editor.gates = [Gate('private-invites', 'Private links', [str(s.t / 'fail.py')], None, 'h', must_pass=True)]
    s.post('/__edit__/api/save', s.save_body('about.html', 'About us', 'About the group'))
    for force in (False, True):
        r = s.post('/__edit__/api/push', {'force': force})
        assert r.status == 409 and r.json['forceable'] is False, (force, r.status, r.text)
    assert not (s.t / 'gh.log').exists() or 'pr create' not in (s.t / 'gh.log').read_text()
