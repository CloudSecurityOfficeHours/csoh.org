#!/usr/bin/env python3
"""
Keep news-archive.html: the cloud headlines from the news page, by month.

news.html holds about a week of stories and drops the oldest each time it is
rebuilt. This copies the headline, link, source and day of each story about
the cloud from news.html into the archive, and removes archived stories more
than KEEP_DAYS older than the newest one. No summary is copied.

    python3 tools/sync_news_archive.py              # write
    python3 tools/sync_news_archive.py --self-test  # planted controls

A story is about the cloud when its headline matches CLOUD_RE. Most of what
the news page carries is general security news, and an archive of all of it
would be too long to read; the pattern is what keeps the page useful, so widen
it with care.

It reads two committed files and no network, and the clock plays no part: the
cut-off is counted from the newest story. A story already in the archive is
never rewritten, so taking one off the site means deleting it from both pages.

Who runs it: the housekeeping job in site-update-deploy.yml, after each push
to main that changes a page, which includes every merged news update. There is
no --check gate, because a pull request that updates the news would always be
one step ahead of the archive. update-news.yml does not run it: that job may
hand over three files and no more, and the limit is a security boundary.

The links are left out of the weekly link crawl (.lychee.toml) and out of
tools/normalize_urls.py. They are a dated record of what was published, most
rot in time, and nobody will edit an old headline. tools/check_all_site_urls.py
still screens every one.

Standard library only.
"""

from __future__ import annotations

import argparse
import html
import re
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import NamedTuple

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

import update_news  # noqa: E402

NEWS, PAGE = "news.html", "news-archive.html"
KEEP_DAYS = 183

CLOUD_RE = re.compile(
    r"\b(?:cloud(?!flare)|cloudtrail|aws|amazon (?:web services|s3|bedrock|eks|ec2)|s3|azure|entra|microsoft 365|m365|"
    r"google cloud|gcp|gke|kubernetes|k8s|containers?|docker|helm|serverless|lambda|terraform|iam|okta|snowflake|"
    r"salesforce|saas|oauth|github|gitlab|npm|pypi|ci/cd|supply[- ]chain)\b", re.IGNORECASE)

START, END = "<!-- news-archive:start -->", "<!-- news-archive:end -->"
REGION_RE = re.compile(rf"([ \t]*{re.escape(START)}\n).*?([ \t]*{re.escape(END)})", re.DOTALL)
ROW_RE = re.compile(r'<li><time datetime="(\d{4}-\d\d-\d\d)">[^<]*</time> <a href="([^"]+)"[^>]*>(.*?)</a> '
                    r'<span class="chain-meta">(.*?)</span></li>')
DATE_SPOTS = (
    re.compile(r'(<time datetime=")\d{4}-\d\d-\d\d(">Last updated <strong>)\d{4}-\d\d-\d\d(</strong>)'),
    re.compile(r'(article:modified_time" content=")\d{4}-\d\d-\d\d(")'),
    re.compile(r'("dateModified": ")\d{4}-\d\d-\d\d(")'),
)


class Story(NamedTuple):
    day: str
    link: str
    title: str
    source: str


class Problem(Exception):
    pass


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def from_news(page: str) -> list[Story]:
    out = []
    for card in update_news.parse_existing_cards(page):
        title = re.sub(r"\s+", " ", card["title"]).strip()
        if CLOUD_RE.search(title):
            out.append(Story(update_news._entry_date(card).date().isoformat(), card["link"], title, card["source"]))
    return out


def from_archive(page: str) -> list[Story]:
    region = REGION_RE.search(page)
    if not region:
        raise Problem(f"{PAGE}: needs one pair of news-archive markers")
    body = region.group(0)
    rows = [Story(d, *(html.unescape(x) for x in rest)) for d, *rest in ROW_RE.findall(body)]
    # A row this cannot read would vanish on the next write.
    if len(rows) != body.count("<li>"):
        raise Problem(f"{PAGE}: {body.count('<li>') - len(rows)} archived row(s) could not be read; nothing was written")
    return rows


def merge(old: list[Story], new: list[Story]) -> list[Story]:
    """Newest first. The archived copy of a story wins over a fresh one."""
    kept: list[Story] = []
    links, titles = set(), set()
    for s in old + new:
        if s.link in links or s.title.lower() in titles:
            continue
        links.add(s.link)
        titles.add(s.title.lower())
        kept.append(s)
    if not kept:
        return []
    cutoff = (max(date.fromisoformat(s.day) for s in kept) - timedelta(days=KEEP_DAYS)).isoformat()
    return sorted((s for s in kept if s.day >= cutoff), key=lambda s: (s.day, s.title.lower()), reverse=True)


def render(stories: list[Story]) -> str:
    pad, out, month = "        ", [], ""
    for s in stories:
        d = date.fromisoformat(s.day)
        if s.day[:7] != month:
            if month:
                out += [f"{pad}    </ul>", f"{pad}</section>"]
            month = s.day[:7]
            out += [f'{pad}<section id="m-{month}">', f"{pad}    <h2>{d:%B %Y}</h2>", f'{pad}    <ul class="news-archive-list">']
        out.append(f'{pad}        <li><time datetime="{s.day}">{d:%b} {d.day}</time> <a href="{esc(s.link)}" target="_blank" '
                   f'rel="noopener noreferrer">{esc(s.title)}</a> <span class="chain-meta">{esc(s.source)}</span></li>')
    return "\n".join(out + [f"{pad}    </ul>", f"{pad}</section>"])


def updated(news: str, archive: str) -> str:
    stories = merge(from_archive(archive), from_news(news))
    if not stories:
        raise Problem("no story to list")
    page = REGION_RE.sub(lambda m: f"{m.group(1)}{render(stories)}\n{m.group(2)}", archive)
    if page != archive:
        newest = stories[0].day
        page = DATE_SPOTS[0].sub(lambda m: f"{m.group(1)}{newest}{m.group(2)}{newest}{m.group(3)}", page)
        for spot in DATE_SPOTS[1:]:
            page = spot.sub(lambda m: f"{m.group(1)}{newest}{m.group(2)}", page)
    return page


def self_test() -> int:
    failures: list[str] = []

    def expect(ok: bool, what: str) -> None:
        if not ok:
            failures.append(what)

    def news(*cards: tuple[str, str, str]) -> str:
        return "\n".join(update_news.render_card({"title": t, "link": u, "summary": "s", "published": d, "source": "Src & Co"}, "")
                         for t, u, d in cards)

    empty = (f'<meta property="article:modified_time" content="2020-01-01">"dateModified": "2020-01-01"'
             f'<time datetime="2020-01-01">Last updated <strong>2020-01-01</strong></time>\n        {START}\n        {END}\n')
    a = ("Leaky S3 & <b>", "https://a.example/1?x=1&y=2", "Mon, 28 Dec 2026 00:00:00 +0000")
    b = ("Cloudflare names a new office", "https://a.example/2", "Mon, 28 Dec 2026 00:00:00 +0000")
    c = ("Old Azure story", "https://a.example/3", "Mon, 01 Jun 2026 00:00:00 +0000")
    one = updated(news(a, b), empty)
    expect(one.count("<li>") == 1 and "Leaky S3" in one, "the cloud filter is wrong")
    expect("x=1&amp;y=2" in one and "<b>" not in one, "a feed's text or link is not escaped")
    expect("2020-01-01" not in one and one.count("2026-12-28") >= 4, "the page's dates did not move")
    expect(updated(news(a, b), one) == one, "a second run changes the page")
    expect(updated(news(b), one) == one, "a story that left the news page left the archive")
    expect(updated(news((a[0].upper(), a[1], a[2])), one) == one, "an archived story was rewritten")
    expect("Old Azure" not in updated(news(a, c), empty) and "Old Azure" in updated(news(c), empty), "the cut-off is wrong")
    for what, page in (("an unreadable row", one.replace("chain-meta", "other")), ("missing markers", "<main></main>")):
        try:
            updated(news(a), page)
            failures.append(f"{what}: accepted")
        except Problem:
            pass
    for f in failures:
        print(f"SELF-TEST FAILED: {f}", file=sys.stderr)
    if not failures:
        print("self-test OK")
    return 1 if failures else 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Copy cloud headlines from news.html into news-archive.html.")
    ap.add_argument("--self-test", action="store_true", help="run planted controls; writes nothing")
    if ap.parse_args().self_test:
        return self_test()
    path = REPO / PAGE
    have = path.read_text("utf-8")
    try:
        want = updated((REPO / NEWS).read_text("utf-8"), have)
    except Problem as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    if want != have:
        path.write_text(want, "utf-8")
    print(f"{PAGE}: {want.count('<li><time')} stories, {'updated' if want != have else 'no change'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
