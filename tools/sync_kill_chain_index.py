#!/usr/bin/env python3
"""
Write the kill chain index (breach-kill-chain-index.html) and the "Kill
chains on this topic" block on the topic pages.

The index lists every page in breaches/ four ways: by the platform it ran on,
by who was behind it, by the defense topic it teaches and by the MITRE ATT&CK
technique its steps are mapped to. Each list sits between marker comments
(chain-index-platforms, -actors, -topics, -techniques); the prose around them
is written by hand. The block on a topic page shows the chains that teach the
topic best and the hands-on guides for it, and sits between kill-chains
markers above the author card, or above the FAQ where that comes last. Both
are plain links and need no script.

    python3 tools/sync_kill_chain_index.py              # write
    python3 tools/sync_kill_chain_index.py --check      # exit 1 if any page differs
    python3 tools/sync_kill_chain_index.py --self-test  # planted controls

Where each fact comes from:
    platforms, actors, guides     tools/kill_chain_facets.py, by hand
    short name and way in         the mapping table on breach-lessons.html
    date and order                data-reported on the breach-timeline.html card
    topics                        "Related defense topics" on the chain's page
    techniques                    the technique links on the chain's steps
    technique names               tools/attack_technique_names.json
    beginner page                 whether breaches/beginner/<slug>.html exists

A name opens the chain's beginner page. A chain with no beginner page yet
opens its technical page until one is added.

A chain belongs to a topic when its own page lists the topic page, when the
topic names a platform the chain ran on, or when TOPICS lists the chain as an
extra. The block shows the chains whose pages name the topic earliest in
their own list first, newest first among equals, because a chain that puts
"CI/CD" first is about CI/CD and one that puts it fifth only touches it.

Only a technique link on a step counts. An ID named in a step's prose is
usually there to say the technique does not fit.

When to run it: after adding or renaming a kill chain, adding its beginner
page, changing its topics box, its steps or its row on breach-lessons.html, or
editing either data file. --check and --self-test run in validate-html.yml.

The block stays out of three other tools' way: tools/crosslink_pages.py holds
the marked regions out whole, tools/build_search_index.py drops the block so
that a search for a company finds its own page, and tools/build_topic_decks.py
sees it as a section no deck cites.

Standard library only.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

import kill_chain_facets as facets  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
PAGE = "breach-kill-chain-index.html"
TIMELINE = "breach-timeline.html"
LESSONS = "breach-lessons.html"
NAMES = Path("tools") / "attack_technique_names.json"

# How many chains a topic block shows before it links to the rest.
SHOWN = 5

BLOCK_START, BLOCK_END = "<!-- kill-chains:start -->", "<!-- kill-chains:end -->"
BLOCK_RE = re.compile(rf"[ \t]*{re.escape(BLOCK_START)}.*?{re.escape(BLOCK_END)}\n\n?", re.DOTALL)
# The block goes above the author card, or above the FAQ where nothing but the
# FAQ stands between them. The topic decks count the author card as part of the
# section before it, so a block between those two would mark a deck that cites
# the FAQ as out of date.
ANCHOR_RE = re.compile(r'^[ \t]*(?:<section\b[^>]*\bid="faq"[^>]*>(?:(?!</section>).)*</section>\s*)?<aside class="author-card">',
                       re.MULTILINE | re.DOTALL)

LESSON_ROW_RE = re.compile(
    r'<tr>\s*<td><a href="breaches/(?:beginner/)?([a-z0-9-]+)\.html"[^>]*>(.*?)</a></td>\s*<td>(.*?)</td>', re.DOTALL)
CARD_RE = re.compile(r'<li class="breach-card"[^>]*\bdata-reported="(\d{4})-(\d\d)-(\d\d)"[^>]*>.*?'
                     r'href="breaches/(?:beginner/)?([a-z0-9-]+)\.html"', re.DOTALL)
BOX_RE = re.compile(r'<div class="src-box defense-topics-box">(.*?)</div>\s*</div>', re.DOTALL)
BOX_LINK_RE = re.compile(r'<a class="src-link" href="\.\./([a-z0-9-]+\.html)"')
STEP_LINK_RE = re.compile(r'<a class="mt\b[^"]*"[^>]*>\s*(T\d{4}(?:\.\d{3})?)\b')
CHAIN_RE = re.compile(r'<div class="kill-chain".*?(?=How to Defend Against This Chain|<div class="src-box|</main>)', re.DOTALL)
MONTHS = ("January February March April May June July August September October November December").split()


class Info(NamedTuple):
    slug: str
    name: str        # HTML, as breach-lessons.html writes it
    vector: str      # HTML
    year: str
    month: str
    order: int       # place on the timeline, newest first
    topics: tuple[str, ...]
    techniques: tuple[str, ...]
    beginner: bool   # breaches/beginner/<slug>.html is on disk


class Problem(Exception):
    """The pages do not say enough to build the index. The message is the
    list of what is missing."""


def esc(text: str) -> str:
    return html.escape(text, quote=False)


def load(root: Path, chains: dict[str, facets.Chain]) -> dict[str, Info]:
    """Every chain on disk, newest first."""
    errors: list[str] = []
    lessons = {m[0]: (m[1].strip(), m[2].strip()) for m in LESSON_ROW_RE.findall((root / LESSONS).read_text("utf-8"))}
    cards = {m[3]: (i, m[0], MONTHS[int(m[1]) - 1]) for i, m in
             enumerate(CARD_RE.findall((root / TIMELINE).read_text("utf-8")))}
    disk = sorted(p.stem for p in (root / "breaches").glob("*.html"))
    for slug in sorted(set(chains) - set(disk)):
        errors.append(f"{slug}: has a line in tools/kill_chain_facets.py and no page in breaches/")
    out = []
    for slug in disk:
        page = (root / "breaches" / f"{slug}.html").read_text("utf-8")
        chain, box = CHAIN_RE.search(page), BOX_RE.search(page)
        missing = [what for what, have in (
            ("a line in CHAINS (tools/kill_chain_facets.py)", slug in chains),
            (f"a row in the table on {LESSONS}", slug in lessons),
            (f"a card with data-reported on {TIMELINE}", slug in cards),
            ("a Related defense topics box", box),
            ("a technique link on any step", chain and STEP_LINK_RE.search(chain.group(0))),
        ) if not have]
        if missing:
            errors += [f"{slug}: needs {what}" for what in missing]
            continue
        order, year, month = cards[slug]
        out.append(Info(slug, *lessons[slug], year, month, order,
                        tuple(dict.fromkeys(BOX_LINK_RE.findall(box.group(1)))),
                        tuple(sorted(set(STEP_LINK_RE.findall(chain.group(0))))),
                        (root / "breaches" / "beginner" / f"{slug}.html").is_file()))
    if errors:
        raise Problem("\n".join(errors))
    return {i.slug: i for i in sorted(out, key=lambda i: i.order)}


def members(page: str, topic: facets.Topic, infos: dict[str, Info], chains: dict[str, facets.Chain]) -> list[Info]:
    """The topic's chains, the ones most about it first."""
    ranked = []
    for info in infos.values():
        if page in info.topics:
            place = info.topics.index(page)
        elif info.slug in topic.extra or (topic.platform and topic.platform in chains[info.slug].platforms):
            place = 50
        else:
            continue
        ranked.append((place, info.order, info))
    return [info for _, _, info in sorted(ranked, key=lambda r: r[:2])]


def topic_anchor(page: str) -> str:
    return "topic-" + page.removesuffix(".html")


def both_links(info: Info, when: str, label: str, tag: str = "") -> str:
    """The name, opening the beginner page, then the date and a link to the
    technical page. A chain with no beginner page yet opens the technical one,
    so a new chain never links to a page that does not exist."""
    left, right = (f"<{tag}>", f"</{tag}>") if tag else ("", "")
    if not info.beginner:
        return (f'{left}<a href="breaches/{info.slug}.html" data-technical>{info.name}</a>{right} '
                f'<span class="chain-meta">{when}, {label}</span>')
    return (f'{left}<a href="breaches/beginner/{info.slug}.html">{info.name}</a>{right} <span class="chain-meta">{when}, '
            f'<a href="breaches/{info.slug}.html" data-technical aria-label="{html.escape(plain(info.name))}, technical version">{label}</a></span>')


def list_links(info: Info) -> str:
    return both_links(info, info.year, "technical")


def plain(fragment: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def chain_list(infos: list[Info], indent: str) -> str:
    return "\n".join([f'{indent}<ul class="chain-list">'] + [f"{indent}  <li>{list_links(i)}</li>" for i in infos] + [f"{indent}</ul>"])


def plural(n: int, word: str = "kill chain") -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


# ---------------------------------------------------------------------------
# The four lists on the index page
# ---------------------------------------------------------------------------

def platforms_html(infos: dict[str, Info], chains: dict[str, facets.Chain], pad: str) -> str:
    out = []
    for key, (label, what) in facets.PLATFORMS.items():
        found = [i for i in infos.values() if key in chains[i.slug].platforms]
        if found:
            out += [f'{pad}<h3 id="platform-{key}">{esc(label)} <span class="chain-count">{plural(len(found))}</span></h3>',
                    f"{pad}<p>{esc(what)}</p>", chain_list(found, pad)]
    return "\n".join(out)


def actors_html(infos: dict[str, Info], chains: dict[str, facets.Chain], pad: str) -> str:
    out = []
    for key, (label, what) in facets.ACTOR_GROUPS.items():
        found = [i for i in infos.values() if chains[i.slug].group == key]
        if not found:
            continue
        out.append(f'{pad}<h3 id="actor-{key}">{esc(label)} <span class="chain-count">{plural(len(found))}</span></h3>')
        if what:
            out.append(f"{pad}<p>{esc(what)}</p>")
        out.append(f'{pad}<ul class="chain-list chain-list-wide">')
        for i in sorted(found, key=lambda i: (chains[i.slug].actor.strip('"').lower(), i.order)):
            c = chains[i.slug]
            lead = f"<strong>{esc(c.actor)}</strong>: " if c.actor else ""
            note = f' <span class="chain-note">{esc(c.note[:1].upper() + c.note[1:])}.</span>' if c.note else ""
            out.append(f"{pad}  <li>{lead}{list_links(i)}{note}</li>")
        out.append(f"{pad}</ul>")
    return "\n".join(out)


def topics_html(infos: dict[str, Info], chains: dict[str, facets.Chain], topics: dict[str, facets.Topic], pad: str) -> str:
    out = []
    for page, topic in sorted(topics.items(), key=lambda t: t[1].label.lower().removeprefix("the ")):
        found = members(page, topic, infos, chains)
        if found:
            label = topic.label[:1].upper() + topic.label[1:]
            out += [f'{pad}<h3 id="{topic_anchor(page)}"><a href="{page}">{esc(label)}</a> '
                    f'<span class="chain-count">{plural(len(found))}</span></h3>',
                    chain_list(sorted(found, key=lambda i: i.order), pad)]
    return "\n".join(out)


def by_technique(infos: dict[str, Info]) -> dict[str, list[Info]]:
    out: dict[str, list[Info]] = defaultdict(list)
    for info in infos.values():
        for tid in info.techniques:
            out[tid].append(info)
    return dict(sorted(out.items()))


def attack_url(tid: str) -> str:
    return f"https://attack.mitre.org/techniques/{tid.replace('.', '/')}/"


def techniques_html(infos: dict[str, Info], names: dict[str, str], pad: str) -> str:
    uses = by_technique(infos)
    unknown = [t for t in uses if t not in names]
    if unknown:
        raise Problem("\n".join(f"{t}: not in {NAMES}; add its name as attack.mitre.org gives it "
                                f"(used by {', '.join(i.slug for i in uses[t])})" for t in unknown))
    top = sorted(uses.items(), key=lambda u: (-len(u[1]), u[0]))[:10]
    out = [f'{pad}<h3 id="techniques-most-used">The ten used most</h3>', f'{pad}<ol class="chain-top">']
    out += [f'{pad}  <li><a href="#{anchor(t)}">{t} {esc(names[t])}</a>: {plural(len(found))}</li>' for t, found in top]
    out += [f"{pad}</ol>", f'{pad}<h3 id="techniques-all">Every technique, in number order</h3>', f'{pad}<dl class="technique-index">']
    for t, found in uses.items():
        links = ", ".join(f'<a href="breaches/{i.slug}.html" data-technical>{i.name}</a>' for i in found)
        out += [f'{pad}  <dt id="{anchor(t)}"><a href="{attack_url(t)}" target="_blank" rel="noopener noreferrer">{t}</a> {esc(names[t])}</dt>',
                f"{pad}  <dd>{links}</dd>"]
    out.append(f"{pad}</dl>")
    return "\n".join(out)


def anchor(tid: str) -> str:
    return tid.lower().replace(".", "-")


def region_re(name: str) -> re.Pattern[str]:
    return re.compile(rf"([ \t]*)<!-- chain-index-{name}:start -->\n.*?<!-- chain-index-{name}:end -->", re.DOTALL)


def render_index(page: str, infos: dict[str, Info], chains: dict[str, facets.Chain], topics: dict[str, facets.Topic],
                 names: dict[str, str]) -> str:
    parts = {
        "platforms": lambda pad: platforms_html(infos, chains, pad),
        "actors": lambda pad: actors_html(infos, chains, pad),
        "topics": lambda pad: topics_html(infos, chains, topics, pad),
        "techniques": lambda pad: techniques_html(infos, names, pad),
    }
    for name, build in parts.items():
        rx = region_re(name)
        if len(rx.findall(page)) != 1:
            raise Problem(f"{PAGE}: needs exactly one pair of chain-index-{name} markers")
        page = rx.sub(lambda m: f"{m.group(1)}<!-- chain-index-{name}:start -->\n{build(m.group(1))}\n"
                                f"{m.group(1)}<!-- chain-index-{name}:end -->", page)
    return page


# ---------------------------------------------------------------------------
# The block on a topic page
# ---------------------------------------------------------------------------

def block_html(page: str, topic: facets.Topic, found: list[Info], guides: list[facets.Guide]) -> str:
    """The block, ending in a blank line, or "" when there is nothing to show."""
    if not found and not guides:
        return ""
    p = "        "
    title = "Kill chains and hands-on practice" if found and guides else ("Kill chains on this topic" if found else "Hands-on practice")
    out = [f"{p}{BLOCK_START}", f'{p}<section class="section topic-chains" id="real-breaches" aria-labelledby="real-breaches-title">', f'{p}  <h2 id="real-breaches-title">{title}</h2>']
    if found:
        shown = found[:SHOWN]
        lead = "Real breaches where this topic mattered, step by step." if len(found) > 1 else "A real breach where this topic mattered, step by step."
        opens = "the plain-language version" + ("" if all(i.beginner for i in shown) else ", where there is one")
        out += [f"{p}  <p>{lead} Each name opens {opens}.</p>", f'{p}  <ul class="topic-chain-list">']
        for i in shown:
            out += [f"{p}    <li>",
                    f'{p}      {both_links(i, f"{i.month} {i.year}", "technical version", "strong")}',
                    f'{p}      <span class="topic-chain-vector">Way in: {i.vector}</span>',
                    f"{p}    </li>"]
        out.append(f"{p}  </ul>")
        more = (f'<a href="{PAGE}#{topic_anchor(page)}">All {plural(len(found))} on {esc(topic.label)}</a>'
                if len(found) > SHOWN else f'<a href="{PAGE}">Every kill chain, by platform, actor, topic and technique</a>')
        out.append(f'{p}  <p class="topic-chain-more">{more}</p>')
    if guides:
        if found:
            out.append(f"{p}  <h3>Try it yourself</h3>")
        out.append(f'{p}  <ul class="topic-practice">')
        out += [f'{p}    <li><span class="practice-kind">{g.kind}</span> <a href="{g.path}">{esc(g.label)}</a></li>' for g in guides]
        out.append(f"{p}  </ul>")
    out += [f"{p}</section>", f"{p}{BLOCK_END}"]
    return "\n".join(out) + "\n\n"


def stamp_block(page_html: str, block: str, name: str = "page") -> str:
    bare = BLOCK_RE.sub("", page_html)
    if BLOCK_START in bare or BLOCK_END in bare:
        raise Problem(f"{name}: a kill-chains marker without its pair")
    if not block:
        return bare
    spots = list(ANCHOR_RE.finditer(bare))
    if len(spots) != 1:
        raise Problem(f"{name}: needs exactly one author card to put the block in front of, and has {len(spots)}")
    at = spots[0].start()
    return bare[:at] + block + bare[at:]


# ---------------------------------------------------------------------------

def plan(root: Path = REPO, chains: dict[str, facets.Chain] = facets.CHAINS, topics: dict[str, facets.Topic] = facets.TOPICS,
         guides: tuple[facets.Guide, ...] = facets.GUIDES, names: dict[str, str] | None = None) -> dict[str, tuple[str, str]]:
    """Every page this tool owns part of: path -> (text on disk, text wanted)."""
    names = names if names is not None else json.loads((root / NAMES).read_text("utf-8"))
    errors = facets.problems(chains, topics, guides)
    errors += [f"{g.path}: in GUIDES and not on disk" for g in guides if not (root / g.path).exists()]
    for page in sorted(set(topics) | {t for g in guides for t in g.topics}):
        if not (root / page).exists():
            errors.append(f"{page}: a topic page that is not on disk")
    if errors:
        raise Problem("\n".join(errors))
    infos = load(root, chains)
    out: dict[str, tuple[str, str]] = {}
    index = (root / PAGE).read_text("utf-8")
    out[PAGE] = (index, render_index(index, infos, chains, topics, names))
    wanted = set(topics) | {t for g in guides for t in g.topics}
    for path in sorted(root.glob("*.html")):
        text = path.read_text("utf-8")
        if path.name in wanted:
            topic = topics.get(path.name)
            found = members(path.name, topic, infos, chains) if topic else []
            block = block_html(path.name, topic or facets.Topic(""), found, [g for g in guides if path.name in g.topics])
            out[path.name] = (text, stamp_block(text, block, path.name))
        elif BLOCK_START in text:
            out[path.name] = (text, stamp_block(text, "", path.name))
    return out


# ---------------------------------------------------------------------------
# Self-test
# ---------------------------------------------------------------------------

def _site(root: Path, **over: str | None) -> None:
    """A small site in `root`. A file given as None is left out."""
    (root / "breaches" / "beginner").mkdir(parents=True)
    def chain(topics: str, steps: str) -> str:
        links = "".join(f'<a class="src-link" href="../{t}.html">x</a>' for t in topics.split())
        techs = "".join(f'<a class="mt mt-ca" href="u">{t} - Whatever</a>' for t in steps.split())
        return (f'<main><div class="kill-chain">{techs}<p>Not T9999</p></div>How to Defend Against This Chain '
                f'<a class="mt" href="u">T8888 - After</a><div class="src-box defense-topics-box"><h4>h</h4>'
                f'<div class="src-links">{links}</div>\n    </div></main>')
    files = {
        "breaches/old-one.html": chain("iam ci-cd", "T1078 T1078.004"),
        "breaches/new-one.html": chain("ci-cd iam", "T1078"),
        "breaches/beginner/old-one.html": "<main></main>",
        "breaches/beginner/new-one.html": "<main></main>",
        LESSONS: "<table>" + "".join(
            f'<tr>\n<td><a href="breaches/beginner/{s}.html">{n}</a></td>\n<td>{v}</td>\n<td>c</td>\n</tr>'
            for s, n, v in (("old-one", "Old &amp; One", "phish"), ("new-one", "New One", "token"))) + "</table>",
        TIMELINE: "".join(f'<li class="breach-card" id="{s}" data-reported="{d}"><a class="x" href="breaches/beginner/{s}.html">t</a></li>'
                          for s, d in (("new-one", "2026-12-01"), ("old-one", "2020-01-31"))),
        PAGE: "\n".join(f"  <!-- chain-index-{r}:start -->\n  <!-- chain-index-{r}:end -->" for r in ("platforms", "actors", "topics", "techniques")),
        "iam.html": '<main>\n<p>x</p>\n\n        <aside class="author-card">a</aside>\n</main>\n',
        "ci-cd.html": '<main>\n        <section class="section" id="faq"><h2>FAQ</h2></section>\n\n        <aside class="author-card">a</aside>\n</main>\n',
        "plain.html": f'<main>\n        {BLOCK_START}\nstale\n        {BLOCK_END}\n\n        <aside class="author-card">a</aside>\n</main>\n',
        "lab.html": "<main></main>",
    } | over
    for name, text in files.items():
        if text is not None:
            (root / name).write_text(text, "utf-8")


def self_test() -> int:
    import tempfile
    C, T, G = facets.Chain, facets.Topic, facets.Guide
    chains = {"old-one": C(("aws",), "crime", "Zed", "claimed"), "new-one": C(("azure", "aws"), "none")}
    topics = {"iam.html": T("identity"), "ci-cd.html": T("CI/CD")}
    guides = (G("lab.html", "A lab", "Lab", ("iam.html",)),)
    names = {"T1078": "Valid Accounts", "T1078.004": "Valid Accounts: Cloud Accounts"}
    failures: list[str] = []

    def expect(ok: bool, what: str) -> None:
        if not ok:
            failures.append(what)

    def build(change: dict[str, str | None] | None = None, **kw: object) -> dict[str, tuple[str, str]]:
        with tempfile.TemporaryDirectory() as d:
            _site(Path(d), **(change or {}))
            return plan(Path(d), **({"chains": chains, "topics": topics, "guides": guides, "names": names} | kw))

    def refused(what: str, needle: str, change: dict[str, str] | None = None, **kw: object) -> None:
        try:
            build(change, **kw)
        except Problem as e:
            expect(needle in str(e), f"{what}: refused for another reason: {e}")
        else:
            failures.append(f"{what}: accepted")

    out = build()
    index, iam, cicd = out[PAGE][1], out["iam.html"][1], out["ci-cd.html"][1]
    expect(iam.index("old-one") < iam.index("new-one"), "a chain that lists the topic first does not lead")
    expect(cicd.index("new-one") < cicd.index("old-one"), "the second topic's order is wrong")
    expect('href="breaches/beginner/old-one.html"' in iam and 'href="breaches/old-one.html" data-technical' in iam,
           "the block does not link both versions")
    expect("A lab" in iam and "A lab" not in cicd, "a guide is on the wrong page")
    expect("January 2020" in iam, "the month is wrong")
    expect("Old &amp; One" in iam and "&amp;amp;" not in iam, "an entity is escaped twice")
    expect("T9999" not in index and "T8888" not in index, "an ID outside the steps' links is indexed")
    expect(index.count('<dt id="t1078-004">') == 1 and "/techniques/T1078/004/" in index, "a sub-technique row is wrong")
    expect("<strong>Zed</strong>" in index and "Claimed." in index, "the actor or its note is missing")
    expect("stale" not in out["plain.html"][1], "a block on a page with nothing to show stays")
    expect(re.search(r"</section>\n +<!-- kill-chains:end -->\n\n +<aside", iam) is not None, "the block is not right before the author card")
    expect(cicd.index(BLOCK_END) < cicd.index('id="faq"'), "the block is between a closing FAQ and the author card")
    expect("Each name opens the plain-language version.</p>" in iam, "the lead is wrong when every chain has a beginner page")
    # A chain whose beginner page is not written yet.
    early = build({"breaches/beginner/new-one.html": None})
    for where in (PAGE, "iam.html"):
        text = early[where][1]
        expect("breaches/beginner/new-one.html" not in text, f"{where} links to a beginner page that is not on disk")
        expect('<a href="breaches/new-one.html" data-technical>New One</a>' in text, f"{where} does not open the technical page instead")
        expect("breaches/beginner/old-one.html" in text, f"{where} drops the beginner link of a chain that has the page")
    expect("version, where there is one.</p>" in early["iam.html"][1], "the lead promises a beginner page that is missing")
    # Stability: the output, read back, is what a second run writes.
    again = build({PAGE: index, "iam.html": iam, "ci-cd.html": cicd, "plain.html": out["plain.html"][1]})
    expect(all(a == b for a, b in again.values()), "a second run changes the pages")
    expect(any(a != b for a, b in build({PAGE: index, "iam.html": iam.replace("phish", "phone")}).values()), "an edited block passes")
    only = {k: v for k, v in chains.items() if k != "new-one"}
    refused("a chain with no line", "new-one: needs a line in CHAINS", chains=only)
    refused("a line with no page", "gone: has a line", chains=chains | {"gone": C(("aws",), "none")})
    refused("a technique with no name", "T1078.004: not in", names={"T1078": "Valid Accounts"})
    refused("a chain missing from the lessons table", "new-one: needs a row", {LESSONS: '<tr><td><a href="breaches/old-one.html">O</a></td><td>v</td></tr>'})
    refused("a chain missing from the timeline", "old-one: needs a card", {TIMELINE: '<li class="breach-card" data-reported="2026-12-01"><a href="breaches/new-one.html"></a>'})
    refused("a page with no author card", "exactly one author card", {"iam.html": "<main></main>"})
    refused("half a marker pair", "without its pair", {"iam.html": f'{BLOCK_START}\n<aside class="author-card">'})
    refused("an index with no markers", "chain-index-platforms", {PAGE: "<main></main>"})
    refused("a guide that is not on disk", "not on disk", guides=(G("no.html", "x", "Lab", ("iam.html",)),))
    # The linker must leave the block alone.
    try:
        import crosslink_pages as cp
        keys, original = cp.load_glossary_terms()
        text = f'<main><p>IAM</p>\n{BLOCK_START}\n<p>IAM and CSPM</p>\n{BLOCK_END}</main>'
        linked, _, _ = cp.crosslink_text(text, "iam.html", cp.build_term_regexes(original), keys)
        expect("<p>IAM and CSPM</p>" in linked, "the glossary linker writes into the block")
        expect("glossary-link" in linked, "control: the linker linked nothing at all")
    except FileNotFoundError:
        failures.append("the glossary could not be read, so the linker check did not run")
    for f in failures:
        print(f"SELF-TEST FAILED: {f}", file=sys.stderr)
    if not failures:
        print("self-test OK")
    return 1 if failures else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].strip())
    ap.add_argument("--check", action="store_true", help="report pages that differ and exit 1; write nothing")
    ap.add_argument("--self-test", action="store_true", help="run planted controls")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    try:
        pages = plan()
    except Problem as e:
        print(f"ERROR: the kill chain index cannot be built:\n{e}", file=sys.stderr)
        return 1
    changed = [name for name, (have, want) in pages.items() if have != want]
    if args.check:
        for name in changed:
            print(f"STALE: {name}", file=sys.stderr)
        if changed:
            print("Run: python3 tools/sync_kill_chain_index.py", file=sys.stderr)
            return 1
        print(f"OK: {len(pages)} pages match")
        return 0
    for name in changed:
        (REPO / name).write_text(pages[name][1], "utf-8")
    print(f"{len(changed)} of {len(pages)} pages written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
