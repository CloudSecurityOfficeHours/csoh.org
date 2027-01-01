#!/usr/bin/env python3
"""
Write kill-chains.json: every breach kill chain on the site, as data.

A kill chain is one breach told step by step, at breaches/<slug>.html. This
tool reads each page with tools/kill_chain_page.py and adds what a page does
not hold:

- the order of the chains, the day each attack was first made public and the
  industries hit, from its card on breach-timeline.html;
- what it ran on and who was behind it, from tools/kill_chain_facets.py;
- the name of each ATT&CK technique, from tools/attack_technique_names.json;
- the beginner page and its deck, when breaches/beginner/<slug>.html exists.

The pages are the text of record and nothing in the file is typed by hand.
The file's shape is kill-chains.schema.json, which is written by hand, and
every run holds the output to it with tools/json_schema_lite.py. A chain the
tool cannot fully describe (a page with no card, a technique with no name, a
chain with no line in the facet tables) stops the run and is named.

The output has no generation time and chains are written one per block in
timeline order, so the file changes only where a chain changed and two pull
requests that touch different chains merge cleanly.

It also writes two things into breach-kill-chain-data.html, so the page that
explains the file never shows old data: one step from the file, between the
kill-chain-sample markers, and each example query with what it prints,
between the kill-chain-example:<name> markers.

    python3 tools/build_kill_chain_json.py              # write
    python3 tools/build_kill_chain_json.py --check      # exit 1 if the file or the page is out of date
    python3 tools/build_kill_chain_json.py --self-test  # planted controls

Run it after any edit to a page in breaches/, to a card on
breach-timeline.html, or to tools/kill_chain_facets.py. `--self-test` and
`--check` run in validate-html.yml.

Standard library only.
"""

from __future__ import annotations

import argparse
import html
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import json_schema_lite  # noqa: E402
import kill_chain_facets as facets  # noqa: E402
import kill_chain_page as page  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
SITE = "https://csoh.org/"
OUTPUT = "kill-chains.json"
SCHEMA = "kill-chains.schema.json"
TIMELINE = "breach-timeline.html"
NAMES = "tools/attack_technique_names.json"
SCHEMA_VERSION = "1.0.0"
# The ATT&CK release whose IDs and names tools/attack_technique_names.json
# holds. Change the two together.
ATTACK_VERSION = "20"
LICENSE = {"name": "CC BY-NC 4.0", "url": "https://creativecommons.org/licenses/by-nc/4.0/"}
HINT = "run python3 tools/build_kill_chain_json.py"
# The page that explains the file shows one step from it, between these
# markers, so a reader sees the real shape. This tool writes that block and
# --check covers it. SAMPLE is the chain and the step number; the sentence
# above the block on the page names the chain.
SAMPLE_PAGE = "breach-kill-chain-data.html"
SAMPLE = ("capital-one", 4)
SAMPLE_RE = re.compile(r"(<!-- kill-chain-sample:start -->).*?(<!-- kill-chain-sample:end -->)", re.S)
# The example queries on that page, as name: (language, what a reader runs).
# This tool writes each command and everything it prints between the page's
# kill-chain-example:<name> markers, so edit a command here and not on the
# page. example_output() works out the output without jq, and the self-test
# runs the commands themselves and compares the two.
EXAMPLES = {
    "technique": ("bash", r'''jq -r '.chains[]
  | select(any(.steps[].techniques[]; .id == "T1552.005"))
  | "\(.reported)  \(.slug)"' kill-chains.json'''),
    "platform": ("bash", r'''jq -r '.chains[]
  | select(any(.platforms[]; .id == "gcp"))
  | "\(.slug): \(.steps[0].title)"' kill-chains.json'''),
    "top-techniques": ("bash", r'''jq -r '[.chains[] | [.steps[].techniques[]] | unique_by(.id)[]]
  | group_by(.id)
  | map({n: length, id: .[0].id, name: .[0].name})
  | sort_by(-.n)[:10][]
  | "\(.n)  \(.id)  \(.name)"' kill-chains.json'''),
    "actors": ("python", r'''import json
from collections import Counter

with open("kill-chains.json", encoding="utf-8") as f:
    doc = json.load(f)

per_group = Counter(chain["actor"]["group_name"] for chain in doc["chains"])
for name, count in per_group.most_common():
    print(count, name)'''),
    "validate": ("python", r'''import json
import jsonschema

with open("kill-chains.json", encoding="utf-8") as f:
    doc = json.load(f)
with open("kill-chains.schema.json", encoding="utf-8") as f:
    schema = json.load(f)

jsonschema.Draft202012Validator(schema).validate(doc)
print("valid:", doc["count"], "chains")'''),
}
# The same page has a table of fields under each of these headings: the
# file's own fields, then the fields of the definition named.
FIELD_TABLES = (("The file", None), ("Each chain", "chain"), ("Each step", "step"))
FIELD_ROW_RE = re.compile(r'<tr><td class="compact-table__key"><code>([^<]+)</code></td><td>[^<]*</td><td>(.*?)</td></tr>', re.S)

CARD_LINK_RE = re.compile(r"^breaches/(?:beginner/)?([a-z0-9-]+)\.html$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class Problem(Exception):
    """The pages do not say enough to write the file. The message is the
    list of what is missing, one chain per line."""


def _cards(root: Path) -> tuple[list[dict], list[str]]:
    """The timeline's cards in page order (slug, reported, industries), and
    a finding for each card that cannot be used."""
    try:
        tree = page.tree((root / TIMELINE).read_text("utf-8"), TIMELINE)
    except page.PageError as exc:
        raise Problem(str(exc)) from exc
    cards: list[dict] = []
    problems: list[str] = []
    for n, card in enumerate(tree.all("breach-card"), 1):
        slug = next((m.group(1) for a in card.walk() if a.tag == "a"
                     for m in [CARD_LINK_RE.match(a.attrs.get("href") or "")] if m), None)
        if slug is None:
            problems.append(f"{TIMELINE}: card {n} links no breaches/ page")
            continue
        if any(c["slug"] == slug for c in cards):
            problems.append(f"{slug}: has two cards on {TIMELINE}")
            continue
        reported = card.attrs.get("data-reported") or ""
        if not DATE_RE.match(reported):
            problems.append(f"{slug}: its card on {TIMELINE} has no data-reported date (YYYY-MM-DD)")
        industries = card.first("industries-hit")
        listed = page.split_lead(industries, "span", "industries-hit-label")[1] if industries else ""
        cards.append({"slug": slug, "reported": reported,
                      "industries": [name.strip() for name in listed.split(",") if name.strip()]})
    return cards, problems


def _technique_url(technique: str) -> str:
    return f"https://attack.mitre.org/techniques/{technique.replace('.', '/')}/"


def _chain(root: Path, card: dict, facet: facets.Chain, names: dict[str, str]) -> dict:
    """One chain, or Problem naming what it lacks."""
    slug = card["slug"]
    try:
        parsed = page.parse_page((root / "breaches" / f"{slug}.html").read_text("utf-8"), slug)
        decks = [{"level": "technical", **parsed["deck"]}] if parsed["deck"] else []
        beginner = root / "breaches" / "beginner" / f"{slug}.html"
        beginner_url = f"{SITE}breaches/beginner/{slug}.html" if beginner.is_file() else None
        if beginner_url:
            deck = page.parse_deck(beginner.read_text("utf-8"), "data-beginner-deck", beginner_url, f"beginner/{slug}")
            decks += [{"level": "beginner", **deck}] if deck else []
    except page.PageError as exc:
        raise Problem(str(exc)) from exc
    unnamed = sorted({t for step in parsed["steps"] for t in step["techniques"] if t not in names})
    if unnamed:
        raise Problem(f"{slug}: no name in {NAMES} for {', '.join(unnamed)}. Copy each from attack.mitre.org.")
    unknown = [p for p in facet.platforms if p not in facets.PLATFORMS] + (
        [facet.group] if facet.group not in facets.ACTOR_GROUPS else [])
    if unknown:
        raise Problem(f"{slug}: tools/kill_chain_facets.py gives it {', '.join(unknown)}, which its own tables do not list")
    return {
        "slug": slug,
        "title": parsed["title"],
        "url": f"{SITE}breaches/{slug}.html",
        "beginner_url": beginner_url,
        "period": parsed["period"],
        "reported": card["reported"],
        "published": parsed["published"],
        "severity": parsed["severity"],
        "providers": parsed["providers"],
        "industries": card["industries"],
        "platforms": [{"id": p, "name": facets.PLATFORMS[p][0]} for p in facet.platforms],
        "actor": {"group": facet.group, "group_name": facets.ACTOR_GROUPS[facet.group][0],
                  "name": facet.actor or None, "note": facet.note or None},
        "summary": parsed["summary"],
        "stats": parsed["stats"],
        "steps": [{**step,
                   "techniques": [{"id": t, "name": names[t], "url": _technique_url(t)} for t in step["techniques"]],
                   "campaigns": [{**c, "url": f"https://attack.mitre.org/campaigns/{c['id']}/"} for c in step["campaigns"]]}
                  for step in parsed["steps"]],
        "defenses": parsed["defenses"],
        "notes": parsed["notes"],
        "sources": parsed["sources"],
        "topics": parsed["topics"],
        "decks": decks,
    }


def build(root: Path = REPO, chains: dict[str, facets.Chain] = facets.CHAINS) -> dict:
    """The whole document, from the pages under `root`. Raises Problem with
    every chain that cannot be written, not only the first."""
    cards, problems = _cards(root)
    names = json.loads((root / NAMES).read_text("utf-8"))
    out: list[dict] = []
    for card in cards:
        slug = card["slug"]
        if not (root / "breaches" / f"{slug}.html").is_file():
            problems.append(f"{slug}: has a card on {TIMELINE} and no page in breaches/")
        elif slug not in chains:
            problems.append(f"{slug}: has no line in CHAINS (tools/kill_chain_facets.py)")
        elif DATE_RE.match(card["reported"]):
            try:
                out.append(_chain(root, card, chains[slug], names))
            except Problem as exc:
                problems.append(str(exc))
    carded = {card["slug"] for card in cards}
    for path in sorted((root / "breaches").glob("*.html")):
        if path.stem not in carded:
            problems.append(f"{path.stem}: has a page in breaches/ and no card on {TIMELINE}")
    if problems:
        raise Problem("\n".join(problems))
    return {
        "$schema": f"{SITE}{SCHEMA}",
        "schema_version": SCHEMA_VERSION,
        "attack_version": ATTACK_VERSION,
        "license": LICENSE,
        "documentation": f"{SITE}breach-kill-chain-data.html",
        "source": f"{SITE}{TIMELINE}",
        "count": len(out),
        "chains": out,
    }


def render(doc: dict) -> str:
    """The document as the file holds it."""
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def sample_block(doc: dict, sample: tuple[str, int] = SAMPLE) -> str:
    """One step of one chain as the file holds it, as the code block the
    data page shows."""
    slug, number = sample
    chain = next((c for c in doc["chains"] if c["slug"] == slug), None)
    if chain is None:
        raise Problem(f"{SAMPLE_PAGE}: its sample step comes from '{slug}', which is not a kill chain now. "
                      "Change SAMPLE in tools/build_kill_chain_json.py.")
    step = next((s for s in chain["steps"] if s["number"] == number), None)
    if step is None:
        raise Problem(f"{SAMPLE_PAGE}: its sample is step {number} of '{slug}', which has {len(chain['steps'])} steps. "
                      "Change SAMPLE in tools/build_kill_chain_json.py.")
    text = html.escape(json.dumps(step, indent=2, ensure_ascii=False), quote=False)
    return f'<div class="code-block" data-lang="json"><pre>{text}</pre></div>'


def stamp_sample(page_html: str, block: str) -> str:
    """The data page with `block` between its sample markers."""
    if len(SAMPLE_RE.findall(page_html)) != 1:
        raise Problem(f"{SAMPLE_PAGE}: want one pair of kill-chain-sample markers "
                      "(<!-- kill-chain-sample:start --> and <!-- kill-chain-sample:end -->), "
                      f"found {len(SAMPLE_RE.findall(page_html))}")
    return SAMPLE_RE.sub(lambda m: f"{m.group(1)}\n{block}\n{m.group(2)}", page_html)


def example_output(doc: dict, name: str) -> str:
    """What the command EXAMPLES[name] prints for `doc`. Change the two
    together: the self-test fails when they disagree."""
    chains = doc["chains"]
    if name == "technique":
        lines = [f"{c['reported']}  {c['slug']}" for c in chains
                 if any(t["id"] == "T1552.005" for s in c["steps"] for t in s["techniques"])]
    elif name == "platform":
        lines = [f"{c['slug']}: {c['steps'][0]['title']}" for c in chains
                 if any(p["id"] == "gcp" for p in c["platforms"])]
    elif name == "top-techniques":
        counts: Counter[str] = Counter()
        names: dict[str, str] = {}
        for chain in chains:
            used = {t["id"]: t["name"] for s in chain["steps"] for t in s["techniques"]}
            counts.update(used.keys())
            names.update(used)
        top = sorted(counts, key=lambda i: (-counts[i], i))[:10]
        lines = [f"{counts[i]}  {i}  {names[i]}" for i in top]
    elif name == "actors":
        lines = [f"{n} {group}" for group, n in Counter(c["actor"]["group_name"] for c in chains).most_common()]
    elif name == "validate":
        # build() output is held to the schema before this page is written.
        lines = [f"valid: {doc['count']} chains"]
    else:
        raise KeyError(name)
    return "\n".join(lines)


def example_block(doc: dict, name: str) -> str:
    """One example as the data page shows it: the command, then its output."""
    lang, command = EXAMPLES[name]
    return (f'<div class="code-block" data-lang="{lang}"><pre>{html.escape(command, quote=False)}</pre></div>\n'
            "<p>Output:</p>\n"
            f'<div class="code-block code-block--wrap" data-lang="text"><pre>{html.escape(example_output(doc, name), quote=False)}</pre></div>')


def stamp_examples(page_html: str, doc: dict) -> str:
    """The data page with every example between its own markers."""
    found = re.findall(r"<!-- kill-chain-example:([^:]+):start -->", page_html)
    if sorted(found) != sorted(EXAMPLES):
        raise Problem(f"{SAMPLE_PAGE}: want one kill-chain-example block for each of {', '.join(EXAMPLES)}, "
                      f"found {', '.join(found) or 'none'}")
    for name in EXAMPLES:
        start, end = (f"<!-- kill-chain-example:{name}:{side} -->" for side in ("start", "end"))
        before, _, rest = page_html.partition(start)
        old, closed, after = rest.partition(end)
        if not closed or "<!-- kill-chain-example:" in old:
            raise Problem(f"{SAMPLE_PAGE}: the kill-chain-example:{name} block has no end marker of its own")
        page_html = f"{before}{start}\n{example_block(doc, name)}\n{end}{after}"
    return page_html


def _page(root: Path, doc: dict, sample: tuple[str, int]) -> tuple[str, str]:
    """The data page as it is on disk and as it should be."""
    path = root / SAMPLE_PAGE
    if not path.is_file():
        raise Problem(f"{SAMPLE_PAGE} is missing. It explains {OUTPUT} and shows one step from it.")
    on_disk = path.read_text("utf-8")
    return on_disk, stamp_examples(stamp_sample(on_disk, sample_block(doc, sample)), doc)


def _parts(schema: dict, field: dict) -> list[str]:
    """The names of the fields inside an object field, or inside each object
    of a list field. None for a field that has a table of its own."""
    inner = field.get("items", field)
    name = inner.get("$ref", "").rsplit("/", 1)[-1]
    if name:
        inner = {} if name in {define for _, define in FIELD_TABLES} else schema["$defs"][name]
    return list(inner.get("properties", {}))


def table_findings(page_html: str, schema: dict) -> list[str]:
    """Where the field tables on the data page and the schema disagree: a
    field with no row, a row for no field, rows in another order, or a row
    that does not name every part of its field."""
    findings: list[str] = []
    for heading, define in FIELD_TABLES:
        fields = (schema["$defs"][define] if define else schema)["properties"]
        table = re.search(rf"<h3>{re.escape(heading)}</h3>.*?<table\b.*?</table>", page_html, re.S)
        if table is None:
            findings.append(f"{SAMPLE_PAGE}: no table of fields under the heading '{heading}'")
            continue
        rows = FIELD_ROW_RE.findall(table.group(0))
        listed = [key for key, _ in rows]
        for key in fields:
            if key not in listed:
                findings.append(f"{SAMPLE_PAGE}: the '{heading}' table has no row for `{key}`, which {SCHEMA} defines")
        for key in listed:
            if key not in fields:
                findings.append(f"{SAMPLE_PAGE}: the '{heading}' table has a row for `{key}`, which {SCHEMA} does not define")
        if sorted(listed) == sorted(fields) and listed != list(fields):
            findings.append(f"{SAMPLE_PAGE}: the rows of the '{heading}' table are not in the order {SCHEMA} gives the fields")
        for key, cell in rows:
            unnamed = [part for part in _parts(schema, fields.get(key, {})) if f"<code>{part}</code>" not in cell]
            if unnamed:
                findings.append(f"{SAMPLE_PAGE}: the row for `{key}` in the '{heading}' table does not name "
                                + ", ".join(f"`{part}`" for part in unnamed))
    return findings


def _difference(on_disk: str, doc: dict) -> str:
    """Where the file on disk first departs from the document, in words."""
    try:
        old = json.loads(on_disk)
        old_chains = {c["slug"]: c for c in old["chains"]}
    except (ValueError, KeyError, TypeError):
        return f"{OUTPUT} cannot be read as the document the pages produce. {HINT}"
    for chain in doc["chains"]:
        before = old_chains.get(chain["slug"])
        if before is None:
            return f"{OUTPUT} is out of date: the chain '{chain['slug']}' is not in it. {HINT}"
        field = next((key for key in chain if before.get(key) != chain[key]), None) or next(
            (key for key in before if key not in chain), None)
        if field:
            return f"{OUTPUT} is out of date: chain '{chain['slug']}', field '{field}' differs from its page. {HINT}"
    gone = sorted(set(old_chains) - {c["slug"] for c in doc["chains"]})
    if gone:
        return f"{OUTPUT} is out of date: it holds '{gone[0]}', which has no card on {TIMELINE} now. {HINT}"
    if list(old_chains) != [c["slug"] for c in doc["chains"]]:
        return f"{OUTPUT} is out of date: its chains are not in the timeline's order. {HINT}"
    field = next((key for key in doc if key != "chains" and old.get(key) != doc[key]), None)
    if field:
        return f"{OUTPUT} is out of date: the top-level field '{field}' differs. {HINT}"
    return f"{OUTPUT} holds the right data written differently (spacing, key order or an extra key). {HINT}"


def check(root: Path = REPO, chains: dict[str, facets.Chain] = facets.CHAINS,
          sample: tuple[str, int] = SAMPLE) -> list[str]:
    """Why the committed output cannot stand: the pages do not build, the
    result breaks the schema, the file is not what the pages produce, the
    sample step or an example on the data page is not what the file gives, or
    that page's field tables do not list what the schema defines. Empty when everything
    is current."""
    try:
        doc = build(root, chains)
    except Problem as exc:
        return str(exc).splitlines()
    schema = json.loads((REPO / SCHEMA).read_text("utf-8"))
    errors = json_schema_lite.validate(doc, schema)
    if errors:
        return [f"what the pages produce breaks {SCHEMA}: {error}" for error in errors[:20]] + (
            [f"and {len(errors) - 20} more"] if len(errors) > 20 else [])
    problems: list[str] = []
    path = root / OUTPUT
    if not path.is_file():
        problems.append(f"{OUTPUT} is missing. {HINT}")
    elif (on_disk := path.read_text("utf-8")) != render(doc):
        problems.append(_difference(on_disk, doc))
    try:
        before, after = _page(root, doc, sample)
        if before != after:
            problems.append(f"{SAMPLE_PAGE}: the sample step or an example's output, between its kill-chain-sample "
                            f"and kill-chain-example markers, is not what {OUTPUT} gives. {HINT}")
        problems += table_findings(before, schema)
    except Problem as exc:
        problems.append(str(exc))
    return problems


# --- self-test --------------------------------------------------------------

TIMELINE_FIXTURE = """<!DOCTYPE html><html><body><main id="main-content">
<ul class="breach-cards">
<li class="breach-card" id="other-chain" data-reported="2021-07-02">
  <a class="breach-card-link" href="breaches/other-chain.html">
    <h2 class="breach-card-title">Other Co</h2>
  </a>
</li>
<li class="breach-card" id="example" data-reported="2019-07-29">
  <a class="breach-card-link" href="breaches/beginner/example.html">
    <h2 class="breach-card-title">Example Co</h2>
    <p class="industries-hit"><span class="industries-hit-label" data-finder-skip>Industries hit:</span> <span class="no-glossary">Finance, Government</span></p>
  </a>
  <p class="breach-card-alt"><a href="breaches/example.html" data-technical>Technical version</a></p>
</li>
</ul>
</main></body></html>
"""

BEGINNER_FIXTURE = """<!DOCTYPE html><html><body><main id="main-content">
<p data-beginner-deck><a href="https://docs.google.com/presentation/d/BEGINID/export/pdf">slides</a>
<a href="/slides/beginner/example-beginner-slides-with-notes.pdf" download>notes</a>
<a href="https://docs.google.com/presentation/d/BEGINID/copy">copy</a></p>
</main></body></html>
"""

PAGE_FIXTURE = """<!DOCTYPE html><html><body><main id="main-content">
<p>One step as the file holds it:</p>
<!-- kill-chain-sample:start -->
<p>old</p>
<!-- kill-chain-sample:end -->
<p>After.</p>
</main></body></html>
"""
FIXTURE_SAMPLE = ("example", 1)

# A small schema and the three tables a page must hold for it, for the
# planted cases of table_findings().
TINY_SCHEMA = {
    "properties": {"count": {"type": "integer"},
                   "license": {"type": "object", "properties": {"name": {}, "url": {}}},
                   "chains": {"type": "array", "items": {"$ref": "#/$defs/chain"}}},
    "$defs": {"chain": {"properties": {"slug": {"type": "string"},
                                       "sources": {"type": "array", "items": {"$ref": "#/$defs/link"}},
                                       "steps": {"type": "array", "items": {"$ref": "#/$defs/step"}}}},
              "step": {"properties": {"number": {"type": "integer"},
                                      "details": {"type": "array", "items": {"properties": {"label": {}, "value": {}}}}}},
              "link": {"properties": {"title": {}, "url": {}}}},
}
TINY_TABLES = """<h3>The file</h3>
<div class="table-scroll">
<table class="compact-table">
<tbody>
<tr><td class="compact-table__key"><code>count</code></td><td>integer</td><td>How many.</td></tr>
<tr><td class="compact-table__key"><code>license</code></td><td>object</td><td>A <code>name</code> and a <code>url</code>.</td></tr>
<tr><td class="compact-table__key"><code>chains</code></td><td>list</td><td>Every chain.</td></tr>
</tbody>
</table>
</div>
<h3>Each chain</h3>
<table class="compact-table">
<tbody>
<tr><td class="compact-table__key"><code>slug</code></td><td>string</td><td>Its name.</td></tr>
<tr><td class="compact-table__key"><code>sources</code></td><td>list of objects</td><td>Each a <code>title</code> and a <code>url</code>.</td></tr>
<tr><td class="compact-table__key"><code>steps</code></td><td>list of objects</td><td>The next table covers one step.</td></tr>
</tbody>
</table>
<h3>Each step</h3>
<table class="compact-table">
<tbody>
<tr><td class="compact-table__key"><code>number</code></td><td>integer</td><td>From 1.</td></tr>
<tr><td class="compact-table__key"><code>details</code></td><td>list of objects</td><td>Each a <code>label</code> and a <code>value</code>.</td></tr>
</tbody>
</table>
"""
# (what is wrong, text to find in TINY_TABLES, its replacement, words the finding must hold)
TABLE_PLANTS = [
    ("a field with no row",
     '<tr><td class="compact-table__key"><code>slug</code></td><td>string</td><td>Its name.</td></tr>\n', "", "slug"),
    ("a row for a field the schema does not define",
     "<code>number</code></td>", "<code>ordinal</code></td>", "ordinal"),
    ("a part of a field the row does not name", "Each a <code>label</code> and a <code>value</code>.", "Each a <code>label</code>.", "value"),
    ("a part named in a linked definition that the row does not name",
     "Each a <code>title</code> and a <code>url</code>.", "Each a <code>title</code>.", "url"),
    ("a table that is missing", "<h3>Each step</h3>", "<h3>One step</h3>", "Each step"),
    ("rows out of the schema's order",
     '<tr><td class="compact-table__key"><code>count</code></td><td>integer</td><td>How many.</td></tr>\n'
     '<tr><td class="compact-table__key"><code>license</code></td><td>object</td><td>A <code>name</code> and a <code>url</code>.</td></tr>\n',
     '<tr><td class="compact-table__key"><code>license</code></td><td>object</td><td>A <code>name</code> and a <code>url</code>.</td></tr>\n'
     '<tr><td class="compact-table__key"><code>count</code></td><td>integer</td><td>How many.</td></tr>\n', "order"),
]

FIXTURE_CHAINS = {
    "example": facets.Chain(("aws",), "people", "A former employee", "named in the indictment"),
    "other-chain": facets.Chain(("packages", "cicd"), "none"),
}
FIXTURE_NAMES = {"T1595": "Active Scanning", "T1552.005": "Unsecured Credentials: Cloud Instance Metadata API"}


def _fixture_page() -> str:
    """PAGE_FIXTURE with a field table for each part of the real schema."""
    schema = json.loads((REPO / SCHEMA).read_text("utf-8"))
    tables = ""
    for heading, define in FIELD_TABLES:
        fields = (schema["$defs"][define] if define else schema)["properties"]
        rows = "".join(f'<tr><td class="compact-table__key"><code>{key}</code></td><td>x</td><td>'
                       + " ".join(f"<code>{part}</code>" for part in _parts(schema, prop)) + "</td></tr>\n"
                       for key, prop in fields.items())
        tables += f'<h3>{heading}</h3>\n<table class="compact-table">\n<tbody>\n{rows}</tbody>\n</table>\n'
    markers = "".join(f"<!-- kill-chain-example:{name}:start -->\n<!-- kill-chain-example:{name}:end -->\n" for name in EXAMPLES)
    return PAGE_FIXTURE.replace("<p>After.</p>\n", "<p>After.</p>\n" + markers + tables)


def run_example(name: str, folder: Path) -> str | None:
    """What EXAMPLES[name] really prints, run in `folder`, or None when this
    machine lacks the program it needs."""
    lang, command = EXAMPLES[name]
    if lang == "bash":
        if not shutil.which("jq"):
            return None
        argv = ["bash", "-c", command]
    else:
        if "import jsonschema" in command and not importlib.util.find_spec("jsonschema"):
            return None
        argv = [sys.executable, "-c", command]
    done = subprocess.run(argv, cwd=folder, capture_output=True, text=True, encoding="utf-8", timeout=120)
    return done.stdout.rstrip("\n") if done.returncode == 0 else f"exit {done.returncode}: {done.stderr.strip()}"


def _site(tmp: Path) -> Path:
    """A two-chain site. `example` is the parser's own fixture page and has a
    beginner page; `other-chain` is the same page with no deck and no
    beginner page."""
    (tmp / "breaches" / "beginner").mkdir(parents=True)
    (tmp / "tools").mkdir()
    (tmp / TIMELINE).write_text(TIMELINE_FIXTURE, "utf-8")
    (tmp / "breaches" / "example.html").write_text(page.FIXTURE, "utf-8")
    (tmp / "breaches" / "other-chain.html").write_text(page.FIXTURE_NO_DECK, "utf-8")
    (tmp / "breaches" / "beginner" / "example.html").write_text(BEGINNER_FIXTURE, "utf-8")
    (tmp / NAMES).write_text(json.dumps(FIXTURE_NAMES), "utf-8")
    (tmp / SAMPLE_PAGE).write_text(_fixture_page(), "utf-8")
    return tmp


def self_test() -> int:
    failures: list[str] = []

    def expect(what: str, got, want) -> None:
        if got != want:
            failures.append(f"{what}:\n      got  {json.dumps(got, ensure_ascii=False)}\n      want {json.dumps(want, ensure_ascii=False)}")

    def refused(what: str, change, *must_say: str) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _site(Path(tmp))
            change(root)
            try:
                build(root, FIXTURE_CHAINS)
            except Problem as exc:
                missing = [part for part in must_say if part not in str(exc)]
                if missing:
                    failures.append(f"{what}: refused, but the message lacks {missing}: {exc}")
            except Exception as exc:  # noqa: BLE001 - any failure here is a failed test
                failures.append(f"{what}: raised {type(exc).__name__}, not Problem: {exc}")
            else:
                failures.append(f"{what}: accepted")

    schema = json.loads((REPO / SCHEMA).read_text("utf-8"))
    chain_schema = schema["$defs"]["chain"]["properties"]
    expect("the schema's platform ids are the facet table's",
           chain_schema["platforms"]["items"]["properties"]["id"]["enum"], list(facets.PLATFORMS))
    expect("the schema's actor groups are the facet table's",
           chain_schema["actor"]["properties"]["group"]["enum"], list(facets.ACTOR_GROUPS))
    # `platforms` and `actor` come from tools/kill_chain_facets.py, which a
    # person keeps for the kill chain index. The schema must say so, and must
    # not say they are read from the chain's page.
    for what, described in (("platforms", chain_schema["platforms"]["description"]),
                            ("actor", chain_schema["actor"]["description"]),
                            ("actor.name", chain_schema["actor"]["properties"]["name"]["description"])):
        if "kill chain index" not in described or re.search(r"\bpage (says|gives)\b", described):
            failures.append(f"the schema's description of `{what}` must say it comes from the kill chain index, "
                            f"not from the page: {described!r}")
    for what in ("platforms", "actor"):
        if f"`{what}`" not in chain_schema["url"]["description"]:
            failures.append(f"the schema's description of `url` must name `{what}` among the fields not read from the page")

    expect("the small tables match the small schema", table_findings(TINY_TABLES, TINY_SCHEMA), [])
    for what, find, replace, must_say in TABLE_PLANTS:
        assert find in TINY_TABLES, f"self-test plant for '{what}' found nothing to change"
        found = table_findings(TINY_TABLES.replace(find, replace), TINY_SCHEMA)
        if not any(must_say in finding and SAMPLE_PAGE in finding for finding in found):
            failures.append(f"table_findings, {what}: want a finding that names the page and '{must_say}', got {found}")

    with tempfile.TemporaryDirectory() as tmp:
        root = _site(Path(tmp))
        try:
            doc = build(root, FIXTURE_CHAINS)
            text = render(doc)
        except Exception as exc:  # noqa: BLE001
            doc, text = None, ""
            failures.append(f"the fixture site did not build: {type(exc).__name__}: {exc}")
        if doc is not None:
            first, second = doc["chains"]
            expect("chains follow the timeline's card order", [c["slug"] for c in doc["chains"]], ["other-chain", "example"])
            expect("count", doc["count"], 2)
            expect("top-level keys, in order", list(doc),
                   ["$schema", "schema_version", "attack_version", "license", "documentation", "source", "count", "chains"])
            expect("reported comes from the card", [first["reported"], second["reported"]], ["2021-07-02", "2019-07-29"])
            expect("industries come from the card", [first["industries"], second["industries"]], [[], ["Finance", "Government"]])
            expect("a chain with no beginner page", first["beginner_url"], None)
            expect("a chain with a beginner page", second["beginner_url"], "https://csoh.org/breaches/beginner/example.html")
            expect("a chain with no deck", first["decks"], [])
            expect("decks, technical then beginner", second["decks"], [
                {"level": "technical",
                 "slides_pdf": "https://docs.google.com/presentation/d/DECKID/export/pdf",
                 "slides_with_notes_pdf": "https://csoh.org/slides/breaches/example-slides-with-notes.pdf",
                 "editable_copy": "https://docs.google.com/presentation/d/DECKID/copy"},
                {"level": "beginner",
                 "slides_pdf": "https://docs.google.com/presentation/d/BEGINID/export/pdf",
                 "slides_with_notes_pdf": "https://csoh.org/slides/beginner/example-beginner-slides-with-notes.pdf",
                 "editable_copy": "https://docs.google.com/presentation/d/BEGINID/copy"}])
            expect("platforms carry their names", first["platforms"], [
                {"id": "packages", "name": facets.PLATFORMS["packages"][0]}, {"id": "cicd", "name": facets.PLATFORMS["cicd"][0]}])
            expect("an actor nobody has named", first["actor"],
                   {"group": "none", "group_name": facets.ACTOR_GROUPS["none"][0], "name": None, "note": None})
            expect("a named actor", second["actor"],
                   {"group": "people", "group_name": facets.ACTOR_GROUPS["people"][0],
                    "name": "A former employee", "note": "named in the indictment"})
            expect("techniques carry names and addresses", second["steps"][0]["techniques"], [
                {"id": "T1595", "name": "Active Scanning", "url": "https://attack.mitre.org/techniques/T1595/"},
                {"id": "T1552.005", "name": "Unsecured Credentials: Cloud Instance Metadata API",
                 "url": "https://attack.mitre.org/techniques/T1552/005/"}])
            expect("a campaign carries its name and address", second["steps"][2]["campaigns"],
                   [{"id": "C0057", "name": "3CX Supply Chain Attack", "url": "https://attack.mitre.org/campaigns/C0057/"}])
            expect("a headline figure carries its whole line and its two parts", second["stats"][2],
                   {"text": "Threat actor: A former employee", "lead": "Threat actor", "rest": "A former employee"})
            expect("a note with no heading of its own", second["notes"][0]["title"], None)
            expect("two sources at one address are both kept",
                   [s["title"] for s in second["sources"] if s["url"] == "https://example.com/krebs"],
                   ["KrebsOnSecurity", "Figure 1 in the same post"])
            expect("the page's own fields pass through", [second[k] for k in ("title", "period", "published", "url")],
                   [page.EXPECTED["title"], page.EXPECTED["period"], page.EXPECTED["published"],
                    "https://csoh.org/breaches/example.html"])
            expect("the fixture document satisfies the schema", json_schema_lite.validate(doc, schema), [])
            if not json_schema_lite.validate({**doc, "generated": "2027-01-01"}, schema):
                failures.append("a document with an extra top-level key satisfies the schema")
            expect("render twice gives the same bytes", render(build(root, FIXTURE_CHAINS)), text)
            if not text.endswith("}\n") or "\\u" in text or "\u2192" not in text:
                failures.append("render: want a final newline and characters written as themselves, not escaped")
            expect("render parses back to the document", json.loads(text) if text else None, doc)

            # The sample step on the data page.
            try:
                block = sample_block(doc, FIXTURE_SAMPLE)
                stamped = stamp_sample(PAGE_FIXTURE, block)
            except Exception as exc:  # noqa: BLE001
                block = stamped = ""
                failures.append(f"the sample block did not build: {type(exc).__name__}: {exc}")
            if block:
                opening, closing = '<div class="code-block" data-lang="json"><pre>', "</pre></div>"
                if not (block.startswith(opening) and block.endswith(closing)):
                    failures.append(f"sample block: want one json code block, got {block[:60]!r} ... {block[-20:]!r}")
                if "Rules &amp; defaults" not in block or "Rules & defaults" in block:
                    failures.append("sample block: an ampersand in the step must be written as an entity")
                inner = block[len(opening):-len(closing)]
                expect("the sample block holds the step as the file holds it",
                       json.loads(html.unescape(inner)), second["steps"][0])
                expect("the sample block is indented like the file", inner.splitlines()[1][:3], '  "')
                if block not in stamped or "<p>old</p>" in stamped or "<p>After.</p>" not in stamped:
                    failures.append("stamp_sample: want the block between the markers and the rest of the page kept")
                expect("stamp_sample keeps both markers", [stamped.count("kill-chain-sample:start"),
                                                           stamped.count("kill-chain-sample:end")], [1, 1])
                expect("stamping twice changes nothing", stamp_sample(stamped, block), stamped)
            for what, bad_page in (("no markers", PAGE_FIXTURE.replace("<!-- kill-chain-sample:start -->", "")),
                                   ("two blocks", PAGE_FIXTURE.replace("<p>After.</p>", PAGE_FIXTURE[PAGE_FIXTURE.index("<!-- kill"):PAGE_FIXTURE.index("<p>After")]))):
                try:
                    stamp_sample(bad_page, "x")
                except Problem as exc:
                    if SAMPLE_PAGE not in str(exc):
                        failures.append(f"stamp_sample, {what}: the message does not name the page: {exc}")
                except Exception as exc:  # noqa: BLE001
                    failures.append(f"stamp_sample, {what}: raised {type(exc).__name__}, not Problem")
                else:
                    failures.append(f"stamp_sample, {what}: accepted")
            for what, bad_sample, must_say in (("a chain that is not in the file", ("nope", 1), "nope"),
                                               ("a step the chain does not have", ("example", 9), "9")):
                try:
                    sample_block(doc, bad_sample)
                except Problem as exc:
                    if must_say not in str(exc):
                        failures.append(f"sample_block, {what}: the message lacks {must_say!r}: {exc}")
                except Exception as exc:  # noqa: BLE001
                    failures.append(f"sample_block, {what}: raised {type(exc).__name__}, not Problem")
                else:
                    failures.append(f"sample_block, {what}: accepted")

            (root / OUTPUT).write_text(text, "utf-8")
            stale_page = check(root, FIXTURE_CHAINS, FIXTURE_SAMPLE)
            if not (len(stale_page) == 1 and SAMPLE_PAGE in stale_page[0]):
                failures.append(f"check with a current file and an old sample on the page: want one finding naming the page, got {stale_page}")
            stamped_site = stamp_examples(stamp_sample(_fixture_page(), block), doc) if block else ""
            expect("stamping the examples twice changes nothing", stamp_examples(stamped_site, doc), stamped_site)
            (root / SAMPLE_PAGE).write_text(stamped_site.replace("valid: 2 chains", "valid: 1 chains"), "utf-8")
            old_output = check(root, FIXTURE_CHAINS, FIXTURE_SAMPLE)
            if not (len(old_output) == 1 and "kill-chain-example" in old_output[0]):
                failures.append(f"check with an old example output: want one finding naming the markers, got {old_output}")
            for what, mark in (("no start marker", "<!-- kill-chain-example:actors:start -->"),
                               ("no end marker", "<!-- kill-chain-example:actors:end -->")):
                try:
                    stamp_examples(stamped_site.replace(mark, ""), doc)
                except Problem as exc:
                    if "actors" not in str(exc):
                        failures.append(f"stamp_examples, {what}: the message does not name the block: {exc}")
                else:
                    failures.append(f"stamp_examples, {what}: accepted")
            (root / SAMPLE_PAGE).write_text(stamped_site, "utf-8")
            expect("check on a current file and page", check(root, FIXTURE_CHAINS, FIXTURE_SAMPLE), [])
            (root / SAMPLE_PAGE).write_text(stamped_site.replace("<code>lead</code>", "<code>value</code>"), "utf-8")
            untold = check(root, FIXTURE_CHAINS, FIXTURE_SAMPLE)
            if not (len(untold) == 1 and "stats" in untold[0] and "lead" in untold[0]):
                failures.append(f"check with a field table that leaves out a part of `stats`: want one finding naming both, got {untold}")
            (root / SAMPLE_PAGE).unlink()
            gone = check(root, FIXTURE_CHAINS, FIXTURE_SAMPLE)
            if not (len(gone) == 1 and SAMPLE_PAGE in gone[0]):
                failures.append(f"check with no data page: want one finding naming it, got {gone}")
            (root / SAMPLE_PAGE).write_text(stamped_site, "utf-8")
            example = root / "breaches" / "example.html"
            example.write_text(example.read_text("utf-8").replace("She built a tool.", "She built a scanner."), "utf-8")
            stale = check(root, FIXTURE_CHAINS, FIXTURE_SAMPLE)
            if not (stale and "example" in stale[0] and "steps" in stale[0]):
                failures.append(f"check after a page edit: want the chain and the field named, got {stale}")
            (root / OUTPUT).unlink()
            if not check(root, FIXTURE_CHAINS, FIXTURE_SAMPLE):
                failures.append("check with no file on disk: reported nothing")

    refused("a technique with no name", lambda root: (root / NAMES).write_text(json.dumps({"T1595": "Active Scanning"}), "utf-8"),
            "example", "T1552.005", NAMES)
    refused("a page with no card", lambda root: (root / "breaches" / "third.html").write_text(page.FIXTURE, "utf-8"),
            "third", TIMELINE)
    refused("a card with no page", lambda root: (root / "breaches" / "other-chain.html").unlink(), "other-chain", "no page")
    refused("a card with no date",
            lambda root: (root / TIMELINE).write_text(TIMELINE_FIXTURE.replace(' data-reported="2021-07-02"', ""), "utf-8"),
            "other-chain", "data-reported")
    refused("a chain missing from the facet tables",
            lambda root: FIXTURE_CHAINS.pop("example") and None, "example", "kill_chain_facets.py")
    FIXTURE_CHAINS["example"] = facets.Chain(("aws",), "people", "A former employee", "named in the indictment")
    refused("a page the parser refuses",
            lambda root: (root / "breaches" / "example.html").write_text(page.FIXTURE.replace('class="inc-title"', 'class="x"'), "utf-8"),
            "example", "inc-title")
    refused("two problems are reported together",
            lambda root: ((root / NAMES).write_text("{}", "utf-8"), (root / "breaches" / "third.html").write_text(page.FIXTURE, "utf-8")),
            "T1595", "third")

    # The commands a reader copies, run on the committed file. That file is
    # large enough to show a wrong tie order or count; the fixture is not.
    real = json.loads((REPO / OUTPUT).read_text("utf-8"))
    not_run = []
    for name in EXAMPLES:
        printed = run_example(name, REPO)
        if printed is None:
            not_run.append(name)
        else:
            expect(f"the output of the '{name}' example", example_output(real, name), printed)
        if not example_output(real, name):
            failures.append(f"the '{name}' example prints nothing for {OUTPUT}, so it shows a reader nothing")
    if os.environ.get("CI") and not shutil.which("jq"):
        failures.append("jq is not installed on this runner, so the jq examples were not run")

    if failures:
        print("build_kill_chain_json.py self-test FAILED:")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print(f"build_kill_chain_json.py self-test OK (a two-chain site, its data page, 11 refusals, {len(TABLE_PLANTS)} table plants, "
          f"{len(EXAMPLES) - len(not_run)} of {len(EXAMPLES)} example queries run)")
    if not_run:
        print(f"  not run, because jq or jsonschema is not installed here: {', '.join(not_run)}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].strip())
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="exit 1 if the file is out of date or invalid")
    mode.add_argument("--self-test", action="store_true", help="run the planted controls")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if args.check:
        problems = check()
        for problem in problems:
            print(problem)
        print(f"{OUTPUT}: {'current' if not problems else 'not current'}")
        return 1 if problems else 0
    try:
        doc = build()
    except Problem as exc:
        print(exc)
        print(f"{OUTPUT}: not written")
        return 1
    errors = json_schema_lite.validate(doc, json.loads((REPO / SCHEMA).read_text("utf-8")))
    if errors:
        for error in errors[:20]:
            print(f"breaks {SCHEMA}: {error}")
        print(f"{OUTPUT}: not written, {len(errors)} schema errors")
        return 1
    try:
        before, after = _page(REPO, doc, SAMPLE)
    except Problem as exc:
        print(exc)
        print(f"{OUTPUT}: not written")
        return 1
    text, path = render(doc), REPO / OUTPUT
    changed = not path.is_file() or path.read_text("utf-8") != text
    if changed:
        path.write_text(text, "utf-8")
    if before != after:
        (REPO / SAMPLE_PAGE).write_text(after, "utf-8")
    steps = sum(len(chain["steps"]) for chain in doc["chains"])
    print(f"{OUTPUT}: {doc['count']} chains, {steps} steps, {'written' if changed else 'unchanged'}")
    print(f"{SAMPLE_PAGE}: sample step and examples {'written' if before != after else 'unchanged'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
