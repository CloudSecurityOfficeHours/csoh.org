"""Tests for the source map: which text is a run, and what an edit writes.

Run with: python3 tools/edit_site.py --self-test test_srcmap
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from site_editor.srcmap import EditError, annotate, apply_edits, build_map, decode, text_hash

REPO = Path(__file__).resolve().parent.parent.parent
MARK = re.compile(r"<!--ed:\d+:[0-9a-f]{8}(:L\d+)?-->")

SRC = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <title>A page &amp; its title</title>
    <style>p { color: red; }</style>
</head>
<body class="js-enabled">
    <!-- a comment -->
    <h1>Heading &amp; more</h1>
    <p>
        First paragraph with a <a href="x.html">link</a>, <strong>bold</strong> and
        a second line.<br>
        After the break.
    </p>
    <svg viewBox="0 0 1 1"><text>in svg</text><path d="M0 0"/></svg>
    <ul>
        <li>One
        <li>Two &rarr; three
    </ul>
    <script>var s = "<p>not text</p>";</script>
</body>
</html>
"""


def test_runs_skip_head_script_and_whitespace():
    pm = build_map('<html><head><title>T</title></head><body>\n<p>One <a href="#">two</a> three</p>\n'
                   '<script>var x = "<p>no</p>";</script></body></html>', 'a.html')
    assert pm.ok
    assert [pm.source[r.start:r.end] for r in pm.runs] == ['One ', 'two', ' three']


def test_runs_on_a_fuller_page():
    pm = build_map(SRC, 'a.html')
    assert pm.ok, pm.why
    texts = [' '.join(decode(SRC[r.start:r.end]).split()) for r in pm.runs]
    assert texts == ['Heading & more', 'First paragraph with a', 'link', ',', 'bold', 'and a second line.',
                     'After the break.', 'One', 'Two \u2192 three'], texts
    assert [r.n for r in pm.runs] == list(range(len(pm.runs)))


def test_annotate_strips_back_to_source():
    pm = build_map(SRC, 'a.html')
    assert MARK.sub('', annotate(pm)) == SRC
    assert annotate(pm).count('<!--ed:') == len(pm.runs)


def test_text_hash_known_values():
    assert text_hash('') == '811c9dc5'
    assert text_hash('a') == 'e40c292c'
    assert text_hash('  a\n\t b ') == text_hash('a b')
    assert text_hash('a\u00a0b') != text_hash('a b')


def test_minimal_change_keeps_entities_and_wraps():
    src = '<body><p>Tom &amp; Jerry&nbsp;run\n      fast &rarr; far</p></body>'
    pm = build_map(src, 'a.html')
    out = apply_edits(pm, [{'n': 0, 'old': 'Tom & Jerry\u00a0run\n      fast \u2192 far',
                            'new': 'Tom & Jerry\u00a0run\n      quick \u2192 far'}])
    assert out == src.replace('fast', 'quick')


def test_escape_typed_markup():
    pm = build_map('<body><p>plain</p></body>', 'a.html')
    out = apply_edits(pm, [{'n': 0, 'old': 'plain', 'new': 'a < b & c > d\u00a0\u00e9'}])
    assert out == '<body><p>a &lt; b &amp; c &gt; d&nbsp;\u00e9</p></body>'
    assert decode(build_map(out, 'a.html').source[9:-11]) == 'a < b & c > d\u00a0\u00e9'


def test_edge_whitespace_rules():
    pm = build_map('<body><p>\n    Hello <a href="#">x</a>tail</p></body>', 'a.html')
    out = apply_edits(pm, [{'n': 0, 'old': '\n    Hello ', 'new': 'Hi'}, {'n': 2, 'old': 'tail', 'new': '  end  '}])
    assert out == '<body><p>\n    Hi <a href="#">x</a> end </p></body>'


def test_pre_leading_newline_exception():
    pm = build_map('<body><pre>\nline one</pre></body>', 'a.html')
    assert apply_edits(pm, [{'n': 0, 'old': 'line one', 'new': 'line 1'}]) == '<body><pre>\nline 1</pre></body>'


def test_bare_ampersand_cannot_become_an_entity():
    # "R&D" is written with a bare ampersand. Typing after it must not turn it into a reference.
    pm = build_map('<body><p>R&D</p></body>', 'a.html')
    out = apply_edits(pm, [{'n': 0, 'old': 'R&D', 'new': 'R&copy;'}])
    assert decode(out[9:-11]) == 'R&copy;', out


def test_refusals():
    pm = build_map('<body><p>text</p></body>', 'a.html')
    for edit, code in [({'n': 0, 'old': 'other', 'new': 'x'}, 'mismatch'),
                       ({'n': 0, 'old': 'text', 'new': '   '}, 'empty'),
                       ({'n': 9, 'old': 'text', 'new': 'x'}, 'no-such-run')]:
        try:
            apply_edits(pm, [edit])
            raise AssertionError(f'{code} not raised')
        except EditError as e:
            assert e.code == code, (e.code, code)


def test_unchanged_edit_is_byte_identical():
    pm = build_map(SRC, 'a.html')
    r = pm.runs[0]
    same = decode(SRC[r.start:r.end])
    assert apply_edits(pm, [{'n': 0, 'old': same, 'new': same}]) == SRC


def test_broken_markup_is_read_only():
    pm = build_map('<body><p>fine</p></body>', 'a.html')
    pm.ok, pm.why = False, 'planted'
    try:
        apply_edits(pm, [{'n': 0, 'old': 'fine', 'new': 'x'}])
        raise AssertionError('read-only not raised')
    except EditError as e:
        assert e.code == 'read-only'


def test_every_site_page_maps():
    # The real site is the control: every page must tile, and annotate must strip back.
    sys.path.insert(0, str(REPO / 'tools'))
    from site_pages import site_pages
    bad, runs = [], 0
    for p in site_pages():
        s = p.read_bytes().decode('utf-8')
        pm = build_map(s, p.relative_to(REPO).as_posix())
        runs += len(pm.runs)
        if not pm.ok or MARK.sub('', annotate(pm)) != s:
            bad.append(f'{p.name}: {pm.why}')
    assert not bad, bad[:5]
    assert runs > 100000, runs


def test_comment_goes_after_the_newline_a_pre_drops():
    # A browser drops a newline only when it comes straight after <pre>. A comment between the two
    # would keep the newline and add a blank first line, so the comment goes after it.
    src = '<body><pre>\nline one</pre><pre>no newline</pre><p>\nnot pre</p></body>'
    out = annotate(build_map(src, 'a.html'))
    assert re.fullmatch(r'<body><pre>\n<!--ed:0:[0-9a-f]{8}-->line one</pre><pre><!--ed:1:[0-9a-f]{8}-->no newline</pre>'
                        r'<p><!--ed:2:[0-9a-f]{8}-->\nnot pre</p></body>', out), out
    assert MARK.sub('', out) == src


def test_a_page_the_parser_cannot_place_is_read_only():
    # Planted: the parser reports positions the map cannot trust. The map must notice by itself.
    import site_editor.srcmap as m
    real = m._Mapper.getpos
    try:
        m._Mapper.getpos = lambda self: (1, 0)
        pm = build_map('<p>one</p>\n<p>two</p>\n', 'a.html')
    finally:
        m._Mapper.getpos = real
    assert not pm.ok and pm.runs == [] and pm.why
    assert annotate(pm) == '<p>one</p>\n<p>two</p>\n'
    try:
        apply_edits(pm, [{'n': 0, 'old': 'one', 'new': 'x'}])
        raise AssertionError('no EditError')
    except EditError as e:
        assert e.code == 'read-only'
