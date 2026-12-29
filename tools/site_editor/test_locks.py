"""Tests for locks: text a tool owns must be marked, and refuse an edit.

Run with: python3 tools/edit_site.py --self-test test_locks
"""

from __future__ import annotations

import re
from pathlib import Path

from site_editor.srcmap import EditError, annotate, apply_edits, build_map

REPO = Path(__file__).resolve().parent.parent.parent


def reason(src, path='a.html', run=0):
    pm = build_map(src, path)
    r = pm.runs[run]
    return None if r.lock is None else pm.locks[r.lock]


def test_chrome_is_locked_and_breadcrumb_is_not():
    assert 'sync_chrome.py' in reason('<body><nav id="site-nav" aria-label="Main"><ul><li><a href="x">Learn</a></li></ul></nav></body>')
    assert 'sync_chrome.py' in reason('<body><footer><p>Made by</p></footer></body>')
    assert 'sync_chrome.py' in reason('<body><div class="logo"><a href="/" class="logo-link"><div class="logo-title">CSOH</div></a></div></body>')
    assert reason('<body><nav class="breadcrumb-nav"><ol><li>Home</li></ol></nav></body>') is None


def test_lock_ends_with_its_element():
    src = '<body><footer><p>Made by</p></footer><p>after</p></body>'
    assert reason(src, run=0) is not None and reason(src, run=1) is None
    # A void element with a locked class must not lock what follows it.
    assert reason('<body><img class="logo" src="x.png"><p>after</p></body>') is None


def test_count_marker_locks_only_the_number():
    src = '<body><p>Access <!--count:resources_floor-->890+<!--/count--> curated resources.</p></body>'
    assert [reason(src, run=i) is not None for i in range(3)] == [False, True, False]


def test_marker_regions():
    for opener, closer, word in [('<!-- page-finder -->', '<!-- /page-finder -->', 'sync_page_finder.py'),
                                 ('<!--breach-index:start-->', '<!--breach-index:end-->', 'sync_breach_timeline_index.py'),
                                 ('<!--breach-decks:start-->', '<!--breach-decks:end-->', 'sync_breach_deck_index.py'),
                                 ('<!-- calendar:events:start -->', '<!-- calendar:events:end -->', 'sync_calendar.py')]:
        src = f'<body>{opener}<div><p>inside</p></div>{closer}<p>after</p></body>'
        assert word in (reason(src, run=0) or ''), opener
        assert reason(src, run=1) is None, closer


def test_attack_map_locked_on_technical_page_only():
    src = '<body><!-- attack-map --><div><p>Step</p></div><!-- /attack-map --><p>after</p></body>'
    assert 'beginner' in reason(src, 'breaches/uber-2022.html')
    assert reason(src, 'breaches/beginner/uber-2022.html') is None
    assert reason(src, 'breaches/uber-2022.html', run=1) is None


def test_attribute_and_class_locks():
    assert 'deck' in reason('<body><p class="page-meta" data-topic-deck>Slides</p></body>')
    assert 'sync_glossary_usage.py' in reason('<body><dl><dd class="term-usage">Used on 3 pages</dd></dl></body>')
    assert 'sync_recap_videos.py' in reason('<body><p class="meeting-recording"><a href="x">Watch</a></p></body>')
    assert 'sync_next_session.py' in reason('<body><p class="next-session__when" data-next-session>Friday</p></body>')
    assert 'sync_latest_recap.py' in reason('<body><a href="m.html" data-latest-recap>Latest</a></body>')
    assert 'sync_beginner_links.py' in reason('<body><p class="breach-card-alt"><a href="x" data-technical>Technical version</a></p></body>')
    assert reason('<body><nav class="reading-level">Beginner</nav></body>') is None
    assert reason('<body><nav class="incident-pager" aria-label="x"><a href="y">Next</a></nav></body>') is not None
    # A class that only contains a locked name as a substring is not locked.
    assert reason('<body><p class="logo-strip-note">Partners</p></body>') is None


def test_news_page_is_all_locked():
    pm = build_map('<body><h1>News</h1><p>Item</p></body>', 'news.html')
    assert pm.runs and all(r.lock is not None for r in pm.runs)
    assert all(r.lock is None for r in build_map('<body><h1>News</h1></body>', 'meetings/news.html').runs)


def test_locked_run_refuses_edit_and_is_marked():
    src = '<body><footer><p>Made by</p></footer></body>'
    pm = build_map(src, 'a.html')
    assert re.search(r'<!--ed:0:[0-9a-f]{8}:L0-->', annotate(pm))
    try:
        apply_edits(pm, [{'n': 0, 'old': 'Made by', 'new': 'x'}])
        raise AssertionError('not refused')
    except EditError as e:
        assert e.code == 'locked' and 'sync_chrome.py' in e.message


def test_real_pages_have_locked_chrome():
    # Control on the real site: the tracker must see the menu on a page that has one.
    pm = build_map((REPO / 'about.html').read_text(encoding='utf-8'), 'about.html')
    assert sum(r.lock is not None for r in pm.runs) > 50
    assert sum(r.lock is None for r in pm.runs) > 20
