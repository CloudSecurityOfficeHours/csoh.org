"""Tests for the change list and Push, against a throwaway repository and a stand-in gh.

Run with: python3 tools/edit_site.py --self-test test_gitflow
"""

from __future__ import annotations

from site_editor.gitflow import BRANCH, GitError, Repo, ensure_worktree
from site_editor.testutil import advance_main, git, make_site, merge_pr, tmp


def edit(work, rel, old, new):
    p = work / rel
    s = p.read_text()
    assert old in s, old
    p.write_text(s.replace(old, new, 1))


def refused(fn):
    try:
        fn()
    except GitError as e:
        return str(e)
    raise AssertionError('no GitError')


def test_changed_files_and_pairs():
    work, env = make_site(tmp())
    repo = Repo(work, env)
    assert repo.changed_files() == []
    edit(work, 'about.html', 'About us', 'About the group')
    assert repo.changed_files() == ['about.html']
    got = repo.pairs('about.html')
    assert got['pairs'] == [{'before': 'About us', 'after': 'About the group'}] and got['lines'] == 1
    repo.discard('about.html')
    assert repo.changed_files() == []


def test_untracked_files_are_not_changes():
    work, env = make_site(tmp())
    (work / 'notes.txt').write_text('x')
    assert Repo(work, env).changed_files() == []


def test_first_push_opens_a_pr_with_one_commit():
    t = tmp()
    work, env = make_site(t)
    repo = Repo(work, env)
    edit(work, 'about.html', 'About us', 'About the group')
    edit(work, 'index.html', 'Welcome', 'Hello')
    assert repo.push() == {'url': 'https://example.test/pr/1', 'created': True}
    assert git(t / 'origin.git', 'rev-list', '--count', 'main..site-edits') == '1'
    assert git(t / 'origin.git', 'log', '-1', '--format=%s', 'site-edits') == 'content: edit 2 page(s) in the site editor'
    assert repo.changed_files() == [] and 'pr create' in (t / 'gh.log').read_text()
    assert (t / 'gh-title.txt').read_text() == 'Site edits: about.html and 1 more page'
    body = (t / 'gh-body.txt').read_text()
    assert 'About the group' in body and 'tools/edit_site.py' in body


def test_second_push_adds_to_the_open_pr():
    t = tmp()
    work, env = make_site(t)
    repo = Repo(work, env)
    edit(work, 'about.html', 'About us', 'About the group')
    repo.push()
    edit(work, 'index.html', 'Welcome', 'Hello')
    assert repo.push() == {'url': 'https://example.test/pr/1', 'created': False}
    assert git(t / 'origin.git', 'rev-list', '--count', 'main..site-edits') == '2'
    assert (t / 'gh.log').read_text().count('pr create') == 1


def test_push_after_merge_starts_from_new_main():
    t = tmp()
    work, env = make_site(t)
    repo = Repo(work, env)
    edit(work, 'about.html', 'About us', 'About the group')
    repo.push()
    merge_pr(t)
    edit(work, 'index.html', 'Welcome', 'Hello')
    assert repo.push()['created'] is True
    assert git(t / 'origin.git', 'rev-list', '--count', 'main..site-edits') == '1'
    assert git(t / 'origin.git', 'diff', '--name-only', 'main', 'site-edits') == 'index.html'


def test_push_retries_after_gh_failure():
    t = tmp()
    work, env = make_site(t)
    repo = Repo(work, env)
    edit(work, 'about.html', 'About us', 'About the group')
    (t / 'gh-fail').write_text('1')
    assert 'gh' in refused(repo.push)
    assert 'About the group' in (work / 'about.html').read_text()
    (t / 'gh-fail').unlink()
    assert repo.push()['created'] is True
    assert git(t / 'origin.git', 'rev-list', '--count', 'main..site-edits') == '1'


def test_push_retries_when_only_pr_creation_failed():
    # The branch reached GitHub but the pull request was never made. The next Push must make it,
    # with the commit still on the branch.
    t = tmp()
    work, env = make_site(t)
    repo = Repo(work, env)
    edit(work, 'about.html', 'About us', 'About the group')
    gh = t / 'bin' / 'gh'
    real = gh.read_text()
    gh.write_text(real.replace('elif args[:2] == ["pr", "create"]:', 'elif args[:2] == ["pr", "create"] and sys.exit(1):\n    pass\nelif False:'))
    refused(repo.push)
    assert git(t / 'origin.git', 'rev-list', '--count', 'main..site-edits') == '1'
    gh.write_text(real)
    assert repo.push()['created'] is True
    assert git(t / 'origin.git', 'rev-list', '--count', 'main..site-edits') == '1'
    assert 'About the group' in git(t / 'origin.git', 'show', 'site-edits:about.html')


def test_nothing_to_push():
    work, env = make_site(tmp())
    assert 'Nothing to push' in refused(Repo(work, env).push)


def test_conflict_is_aborted_and_edits_kept():
    t = tmp()
    work, env = make_site(t)
    repo = Repo(work, env)
    advance_main(t, 'about.html', 'About us', 'About everyone')
    edit(work, 'about.html', 'About us', 'About the group')
    assert 'same lines' in refused(repo.push)
    assert 'About the group' in git(work, 'show', 'HEAD:about.html')
    assert not (work / '.git' / 'rebase-merge').exists() and not (work / '.git' / 'rebase-apply').exists()
    assert git(work, 'branch', '--show-current') == BRANCH


def test_hygiene_refuses_pipeline_files_and_stamps():
    work, env = make_site(tmp())
    repo = Repo(work, env)
    assert repo.hygiene_problems() == []
    (work / 'search-index.json').write_text('{"x": 1}')
    edit(work, 'about.html', 'style.css?v=aaaa1111', 'style.css?v=bbbb2222')
    probs = ' '.join(repo.hygiene_problems())
    assert 'search-index.json' in probs and 'about.html' in probs
    refused(repo.push)
    assert git(work, 'rev-list', '--count', 'origin/main..HEAD') == '0'


def test_hygiene_refuses_removed_sitemap_date_and_other_files():
    work, env = make_site(tmp())
    repo = Repo(work, env)
    edit(work, 'sitemap.xml', '<lastmod>2026-01-01</lastmod>', '')
    edit(work, 'style.css', 'navy', 'red')
    edit(work, 'tools/template.html', 'not a page', 'still not')
    probs = ' '.join(repo.hygiene_problems())
    assert 'sitemap.xml' in probs and 'style.css' in probs and 'tools/template.html' in probs


def test_push_carries_the_data_files_a_fixer_rewrote():
    t = tmp()
    work, env = make_site(t)
    repo = Repo(work, env)
    edit(work, 'about.html', 'About us', 'About the group')
    for name in ('glossary-usage.json', 'kill-chains.json'):
        edit(work, name, '{}', '{"x": 1}')
    assert repo.hygiene_problems() == []
    repo.push()
    assert git(work, 'diff', '--name-only', 'origin/main', 'origin/site-edits').split() == \
        ['about.html', 'glossary-usage.json', 'kill-chains.json']


def test_hygiene_still_refuses_other_json():
    work, env = make_site(tmp())
    repo = Repo(work, env)
    edit(work, 'manifest.json', '{}', '{"x": 1}')
    assert 'manifest.json' in ' '.join(repo.hygiene_problems())


def test_pr_body_neutralises_skip_markers():
    t = tmp()
    work, env = make_site(t)
    repo = Repo(work, env)
    edit(work, 'about.html', 'About us', 'About us [skip ci] and [CI Skip] now')
    repo.push()
    body = (t / 'gh-body.txt').read_text()
    assert '(skip ci)' in body and '(CI Skip)' in body and '[skip ci]' not in body.lower() and '[ci skip]' not in body.lower()
    assert '[' not in git(t / 'origin.git', 'log', '-1', '--format=%B', 'site-edits')


def test_sync_to_main_moves_only_a_clean_tree():
    t = tmp()
    work, env = make_site(t)
    repo = Repo(work, env)
    advance_main(t, 'index.html', 'Welcome', 'Welcome back')
    assert 'Up to date' in repo.sync_to_main() and 'Welcome back' in (work / 'index.html').read_text()
    edit(work, 'about.html', 'About us', 'About the group')
    advance_main(t, 'index.html', 'Welcome back', 'Hi')
    repo.sync_to_main()
    assert 'Welcome back' in (work / 'index.html').read_text() and 'About the group' in (work / 'about.html').read_text()


def test_sync_to_main_after_a_merge_and_with_an_open_pr():
    t = tmp()
    work, env = make_site(t)
    repo = Repo(work, env)
    edit(work, 'about.html', 'About us', 'About the group')
    repo.push()
    tip = git(work, 'rev-parse', 'HEAD')
    repo.sync_to_main()
    assert git(work, 'rev-parse', 'HEAD') == tip  # an open pull request keeps the branch where it is
    merge_pr(t)
    assert 'Up to date' in repo.sync_to_main()
    assert git(work, 'rev-parse', 'HEAD') == git(work, 'rev-parse', 'origin/main')
    assert 'About the group' in (work / 'about.html').read_text()


def test_ensure_worktree_creates_reuses_and_refuses():
    t = tmp()
    work, env = make_site(t)
    git(work, 'checkout', '-q', 'main', env=env)
    path = ensure_worktree(work, t / 'edits', env)
    assert path == t / 'edits' and git(path, 'branch', '--show-current', env=env) == BRANCH
    assert (path / 'about.html').exists()
    assert ensure_worktree(work, t / 'edits', env) == path
    (t / 'plain').mkdir()
    (t / 'plain' / 'x').write_text('x')
    try:
        ensure_worktree(work, t / 'plain', env)
        raise AssertionError('a plain directory was accepted')
    except GitError:
        pass


def test_push_refuses_any_other_branch():
    # With --here the editor runs in an ordinary checkout. Push must not commit to, or push, that branch.
    t = tmp()
    work, env = make_site(t)
    git(work, 'checkout', '-q', '-b', 'feature', env=env)
    edit(work, 'about.html', 'About us', 'About the group')
    assert BRANCH in refused(Repo(work, env).push)
    assert git(work, 'rev-list', '--count', 'origin/main..HEAD') == '0'
    assert not (t / 'gh.log').exists()


def test_push_after_a_failed_commit_and_another_save():
    # A commit that fails leaves the page staged. A later save to it then shows as staged and changed ("MM"),
    # which is still only a text change and must push.
    t = tmp()
    work, env = make_site(t)
    repo = Repo(work, env)
    p = work / 'about.html'
    p.write_text(p.read_text().replace('About us', 'About the group'))
    git(work, 'add', '--', 'about.html', env=env)
    p.write_text(p.read_text().replace('Contact', 'Reach us'))
    assert git(work, 'status', '--porcelain', env=env).startswith('MM about.html')
    assert repo.hygiene_problems() == []
    assert repo.push()['created']
    assert 'Reach us' in git(work, 'show', 'HEAD:about.html', env=env) and 'About the group' in git(work, 'show', 'HEAD:about.html', env=env)


def test_push_with_commits_that_cancel_out_says_so():
    # Save, a failed push, then undo and push again: the branch has commits and no difference from main.
    t = tmp()
    work, env = make_site(t)
    repo = Repo(work, env)
    p = work / 'about.html'
    before = p.read_text()
    p.write_text(before.replace('About us', 'About the group'))
    (t / 'gh-fail').write_text('')
    try:
        repo.push()
        raise AssertionError('no GitError')
    except GitError:
        pass
    (t / 'gh-fail').unlink()
    p.write_text(before)
    try:
        repo.push()
        raise AssertionError('no GitError')
    except GitError as e:
        assert 'Nothing to push' in str(e), str(e)


def test_start_keeps_a_commit_that_was_never_pushed():
    # A failed push leaves a local commit and a clean tree. Moving the branch to main at the next start would drop it.
    t = tmp()
    work, env = make_site(t)
    repo = Repo(work, env)
    p = work / 'about.html'
    p.write_text(p.read_text().replace('About us', 'About the group'))
    (t / 'gh-fail').write_text('')
    try:
        repo.push()
    except GitError:
        pass
    (t / 'gh-fail').unlink()
    assert repo.changed_files() == [] and repo.unpushed_commits() == 1
    assert 'waiting to be pushed' in repo.sync_to_main()
    assert 'About the group' in git(work, 'show', 'HEAD:about.html', env=env)


def test_reading_the_change_list_never_takes_the_index_lock():
    # The page polls the change list while Push runs git add and git commit. A status that takes
    # index.lock would make that commit fail now and then.
    t = tmp()
    work, env = make_site(t)
    assert Repo(work, env).env['GIT_OPTIONAL_LOCKS'] == '0'
