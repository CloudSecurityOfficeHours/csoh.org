"""Tests for the gate runner. The runner is tested on tiny planted scripts; the real table is checked for existence and a green baseline.

Run with: python3 tools/edit_site.py --self-test test_gates
"""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from site_editor.gates import GATES, Gate, run_fix, run_gates

REPO = Path(__file__).resolve().parent.parent.parent


def make_scripts(files: dict[str, str]) -> Path:
    root = Path(tempfile.mkdtemp(prefix='site-editor-gates-'))
    for name, body in files.items():
        (root / name).write_text(body)
    return root


def test_run_gates_reports_pass_fail_and_baseline():
    root = make_scripts({'ok.py': 'print("fine")', 'bad.py': 'import sys; print("line 7 is wrong"); sys.exit(1)'})
    gs = [Gate('a', 'A', ['ok.py'], None, 'h'), Gate('b', 'B', ['bad.py'], ['ok.py'], 'h'),
          Gate('c', 'C', ['missing.py'], None, 'h')]
    res = {r.id: r for r in run_gates(root, gs, baseline={'a': True, 'b': False, 'c': True})}
    assert (res['a'].ok, res['b'].ok, res['c'].ok) == (True, False, False)
    assert 'line 7 is wrong' in res['b'].output and res['b'].fixable and res['b'].was_failing
    assert not res['c'].was_failing and not res['a'].fixable


def test_results_keep_table_order_and_stderr():
    root = make_scripts({'ok.py': '', 'err.py': 'import sys; sys.stderr.write("to stderr"); sys.exit(2)'})
    gs = [Gate('z', 'Z', ['err.py'], None, 'h'), Gate('a', 'A', ['ok.py'], None, 'h', warn_only=True)]
    res = run_gates(root, gs)
    assert [r.id for r in res] == ['z', 'a']
    assert 'to stderr' in res[0].output and res[1].warn_only and not res[0].was_failing


def test_a_gate_that_hangs_is_a_failure():
    root = make_scripts({'slow.py': 'import time; time.sleep(30)'})
    res = run_gates(root, [Gate('s', 'S', ['slow.py'], None, 'h')], timeout=1)
    assert not res[0].ok and 'did not finish' in res[0].output


def test_run_fix_runs_only_known_fixers():
    root = make_scripts({'fix.py': 'open("fixed.txt", "w").write("1")', 'ok.py': ''})
    gs = [Gate('a', 'A', ['ok.py'], ['fix.py'], 'h'), Gate('b', 'B', ['ok.py'], None, 'h')]
    run_fix(root, 'a', gs)
    assert (root / 'fixed.txt').exists()
    for bad in ('b', 'zzz'):
        try:
            run_fix(root, bad, gs)
            raise AssertionError('not refused')
        except ValueError:
            pass


def test_gate_ids_are_unique_and_every_script_exists():
    assert len({g.id for g in GATES}) == len(GATES) > 20
    for g in GATES:
        for argv in (g.check, g.fix or []):
            if argv:
                assert (REPO / argv[0]).is_file(), argv[0]
        assert g.label and g.help


def test_real_gates_pass_on_a_clean_checkout():
    # Control for the table itself: each command must be runnable and green here.
    dirty = subprocess.run(['git', 'status', '--porcelain', '--', '*.html'], cwd=REPO, capture_output=True, text=True)
    if dirty.stdout.strip():
        print('     (skipped: pages have uncommitted changes)')
        return
    failing = [f'{r.id}: {r.output[-200:]}' for r in run_gates(REPO) if not r.ok and not r.warn_only]
    assert not failing, failing


def test_mirror_gates_carry_their_fixers():
    # A renamed card leaves its deck strip and its page's list for search engines out of step.
    # Each of these has a tool that repairs it, so the panel must offer it.
    fix = {g.id: g.fix for g in GATES}
    for kind in ('howto', 'breach', 'topic', 'beginner'):
        assert fix[f'{kind}-decks'] == [f'tools/build_{kind}_decks.py', '--stamp'], kind
    assert fix['counts'] == ['tools/sync_counts.py']
    # A changed step on a breach page leaves the downloadable data file behind.
    assert fix['kill-chain-data'] == ['tools/build_kill_chain_json.py']


def test_private_invite_check_is_a_gate():
    # Opening a pull request is publication. A private meeting link must be caught before that, not by CI after.
    g = {g.id: g for g in GATES}['private-invites']
    assert g.check == ['tools/check_private_invites.py', '--check'] and not g.warn_only and g.must_pass
