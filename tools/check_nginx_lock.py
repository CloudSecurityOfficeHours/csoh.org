#!/usr/bin/env python3
"""Check that nginx refuses every file tools/site-publish.filter drops.

Two lists say what is private. `tools/site-publish.filter` keeps a file out of
what is staged for every origin. `nginx.conf` refuses the same kinds of file
when one is requested from the GCP origin. On a correct build the nginx rules
match nothing, because the file is not in the image. They are the second lock,
for the day the filter is loosened by mistake, and a second lock only helps if
it covers what the first one does. Nothing else compares the two lists.

What this does, with no network beyond Docker pulling the nginx image:

  1. Reads the filter and makes at least one sample path for each rule in it:
     `- *.py` gives /x.py and /sub/x.py, `- /tools/` gives a page inside
     /tools/, `- /Dockerfile` gives /Dockerfile. A fixed list adds ordinary
     published files (a page, a stylesheet, an image and so on) and files
     that only look like a dropped one, such as /sub/tools/x.html.
  2. Plants an empty file at every sample path in a scratch folder and stages
     that folder with rsync and the real filter, the way tools/stage_site.sh
     does. What rsync leaves out is what the filter drops. rsync is the judge
     of that, not this script's reading of the rules.
  3. Serves the whole scratch folder, dropped files included, from nginx in
     Docker with the repo's nginx.conf, and requests every sample.

A file the filter drops must be refused (403). A file the filter keeps must be
served (200). Either mismatch fails the check and names the path and the rule.

It refuses to give a verdict when a rule's samples were all staged anyway:
that means the sample does not match its own rule, so the rule went untested.

Usage:
    python3 tools/check_nginx_lock.py              # want exit 0
    python3 tools/check_nginx_lock.py --config /path/to/other-nginx.conf
    python3 tools/check_nginx_lock.py --image nginx:alpine

Control, which must exit 1 and name /Dockerfile: copy nginx.conf, delete the
`location = /Dockerfile` block from the copy, and pass the copy as --config.

Needs: Docker running, and rsync. The image defaults to the one the
Dockerfile's last stage starts from, so the test runs the nginx that ships.

Exit codes: 0 the two lists agree, 1 they do not, 2 the check could not run.
"""
import argparse
import pathlib
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILTER = ROOT / 'tools' / 'site-publish.filter'

# Ordinary published files, plus near misses: paths that resemble a dropped
# one and that the filter keeps. nginx must serve every one of these. The two
# error pages are here because nginx.conf answers a refusal with the site's
# own /403.html; without that file every refusal would read as a 404.
ALWAYS = [
    '/index.html', '/403.html', '/404.html', '/about.html', '/style.css',
    '/main.js', '/robots.txt', '/sitemap.xml', '/csoh.ics', '/notes.txt',
    '/img/x.png', '/fonts/x.woff2', '/breaches/x.html',
    '/infra/terraform/gcp/main.tf',
    '/tools.html', '/toolsx/x.html', '/sub/tools/x.html', '/sub/dist/x.html',
    '/sub/seo-audits/x.html', '/pycache/x.html', '/sub/Dockerfile',
    '/sub/nginx.conf', '/sub/pyproject.toml', '/sub/LICENSE', '/LICENSE.html',
    '/report.txt', '/reports/x.txt',
]


def read_rules(path):
    """Return [(sign, pattern)] for each rule line of an rsync filter file."""
    rules = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if line[:2] in ('+ ', '- '):
            rules.append((line[0], line[2:].strip()))
    return rules


def expand(pattern):
    """Turn one filter pattern into concrete names. `[op]` gives one per letter."""
    m = re.search(r'\[([^\]]+)\]', pattern)
    if m:
        out = []
        for ch in m.group(1):
            out += expand(pattern[:m.start()] + ch + pattern[m.end():])
        return out
    return [pattern.replace('**', 'planted.txt').replace('*', 'x')]


def samples_for(pattern):
    """Sample paths, from the site root, that a filter pattern should match."""
    anchored = pattern.startswith('/')
    is_dir = pattern.endswith('/')
    paths = []
    for name in expand(pattern.strip('/')):
        tail = name + '/planted.html' if is_dir else name
        paths.append('/' + tail)
        if not anchored:
            # No leading slash means "at any depth", so try one level down too.
            paths.append('/sub/' + tail)
    return paths


def docker_image():
    """The image the Dockerfile's last stage starts from."""
    froms = re.findall(r'^FROM\s+(\S+)', (ROOT / 'Dockerfile').read_text(), re.M)
    if not froms:
        raise SystemExit('check_nginx_lock: no FROM line in the Dockerfile')
    return froms[-1]


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def status(port, path):
    """The HTTP status nginx answers for a path, retried while it starts up."""
    url = f'http://127.0.0.1:{port}' + urllib.parse.quote(path)
    for _ in range(60):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, method='HEAD'), timeout=10) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code
        except OSError:
            time.sleep(0.25)
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--config', default=str(ROOT / 'nginx.conf'), help='nginx config to test (default: the repo\'s)')
    ap.add_argument('--image', default=None, help='nginx image to run (default: the Dockerfile\'s)')
    args = ap.parse_args()
    for tool in ('docker', 'rsync'):
        if not shutil.which(tool):
            print(f'check_nginx_lock: {tool} is not installed; cannot run')
            return 2

    rules = read_rules(FILTER)
    drops = [p for sign, p in rules if sign == '-']
    if not drops:
        print(f'check_nginx_lock: read no drop rule from {FILTER}; cannot run')
        return 2
    rule_of = {}            # sample path -> the rule it was made from
    for sign, pattern in rules:
        if sign == '+' and pattern.endswith('/'):
            continue        # a directory allow rule; the `/**` rule after it has the sample
        for path in samples_for(pattern):
            rule_of.setdefault(path, f'{sign} {pattern}')
    for path in ALWAYS:
        rule_of.setdefault(path, 'no rule (published)')

    work = pathlib.Path(tempfile.mkdtemp(prefix='nginx-lock-'))
    name = f'csoh-nginx-lock-{work.name[-8:].lower().strip("_-") or "run"}'
    try:
        src, dist = work / 'src', work / 'dist'
        dist.mkdir()
        for path in rule_of:
            f = src / path.lstrip('/')
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text('planted\n')
        for p in [src, *src.rglob('*')]:
            p.chmod(0o755 if p.is_dir() else 0o644)   # nginx in the container reads as another user
        r = subprocess.run(['rsync', '-a', f'--filter=merge {FILTER}', f'{src}/', f'{dist}/'],
                           capture_output=True, text=True)
        if r.returncode:
            print('check_nginx_lock: rsync failed:', r.stderr.strip()[:300])
            return 2
        dropped = {p for p in rule_of if not (dist / p.lstrip('/')).is_file()}

        # Every drop rule must have dropped at least one of its own samples.
        untested = [p for p in drops if not any(s in dropped for s in samples_for(p))]
        if untested:
            print('check_nginx_lock: no sample was dropped for these filter rules, so they were not tested:')
            for p in untested:
                print(f'  - {p}')
            return 2

        port = free_port()
        r = subprocess.run(
            ['docker', 'run', '-d', '--rm', '--name', name, '-p', f'127.0.0.1:{port}:80',
             '-v', f'{pathlib.Path(args.config).resolve()}:/etc/nginx/conf.d/default.conf:ro',
             '-v', f'{ROOT / "nginx-security-headers.conf"}:/etc/nginx/conf.d/security-headers.conf:ro',
             '-v', f'{src}:/usr/share/nginx/html:ro', args.image or docker_image()],
            capture_output=True, text=True)
        if r.returncode:
            print('check_nginx_lock: could not start nginx in Docker:', r.stderr.strip()[:300])
            return 2
        try:
            # A control on the server itself: a plain page must be served, or
            # every 403 below could be nginx refusing everything.
            if status(port, '/index.html') != 200:
                logs = subprocess.run(['docker', 'logs', name], capture_output=True, text=True)
                print('check_nginx_lock: nginx did not serve /index.html, so no verdict.')
                print((logs.stderr or logs.stdout).strip()[-400:])
                return 2
            wrong = []
            for path in sorted(rule_of):
                want = 403 if path in dropped else 200
                got = status(port, path)
                if got != want:
                    wrong.append((path, want, got))
        finally:
            subprocess.run(['docker', 'stop', name], capture_output=True)
    finally:
        shutil.rmtree(work, ignore_errors=True)

    for path, want, got in wrong:
        what = 'the filter drops it, nginx must refuse it' if want == 403 else 'the filter publishes it, nginx must serve it'
        print(f'FAIL {path}: want {want}, got {got} ({what}; filter rule: {rule_of[path]})')
    kept = len(rule_of) - len(dropped)
    if wrong:
        print(f'check_nginx_lock: {len(wrong)} of {len(rule_of)} paths answered wrongly. '
              'nginx.conf needs a deny rule for each path the filter drops, and none for a path it publishes.')
        return 1
    print(f'OK: nginx refuses all {len(dropped)} sample paths the filter drops ({len(drops)} rules) '
          f'and serves all {kept} it keeps.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
