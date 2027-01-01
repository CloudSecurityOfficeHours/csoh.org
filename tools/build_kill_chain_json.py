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

    python3 tools/build_kill_chain_json.py              # write
    python3 tools/build_kill_chain_json.py --check      # exit 1 if the file is out of date or invalid
    python3 tools/build_kill_chain_json.py --self-test  # planted controls

Run it after any edit to a page in breaches/, to a card on
breach-timeline.html, or to tools/kill_chain_facets.py. `--self-test` and
`--check` run in validate-html.yml.

Standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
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
                   "campaigns": [{"id": c, "url": f"https://attack.mitre.org/campaigns/{c}/"} for c in step["campaigns"]]}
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


def check(root: Path = REPO, chains: dict[str, facets.Chain] = facets.CHAINS) -> list[str]:
    """Why the file on disk cannot stand: the pages do not build, the result
    breaks the schema, or the file is not what the pages produce. Empty when
    it is current."""
    try:
        doc = build(root, chains)
    except Problem as exc:
        return str(exc).splitlines()
    errors = json_schema_lite.validate(doc, json.loads((REPO / SCHEMA).read_text("utf-8")))
    if errors:
        return [f"what the pages produce breaks {SCHEMA}: {error}" for error in errors[:20]] + (
            [f"and {len(errors) - 20} more"] if len(errors) > 20 else [])
    path = root / OUTPUT
    if not path.is_file():
        return [f"{OUTPUT} is missing. {HINT}"]
    on_disk = path.read_text("utf-8")
    return [] if on_disk == render(doc) else [_difference(on_disk, doc)]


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

FIXTURE_CHAINS = {
    "example": facets.Chain(("aws",), "people", "A former employee", "named in the indictment"),
    "other-chain": facets.Chain(("packages", "cicd"), "none"),
}
FIXTURE_NAMES = {"T1595": "Active Scanning", "T1552.005": "Unsecured Credentials: Cloud Instance Metadata API"}


def _site(tmp: Path) -> Path:
    """A two-chain site. `example` is the parser's own fixture page and has a
    beginner page; `other-chain` is the same page with no deck and no
    beginner page."""
    (tmp / "breaches" / "beginner").mkdir(parents=True)
    (tmp / "tools").mkdir()
    (tmp / TIMELINE).write_text(TIMELINE_FIXTURE, "utf-8")
    (tmp / "breaches" / "example.html").write_text(page.FIXTURE, "utf-8")
    (tmp / "breaches" / "other-chain.html").write_text(page.FIXTURE.replace(" data-breach-deck", ""), "utf-8")
    (tmp / "breaches" / "beginner" / "example.html").write_text(BEGINNER_FIXTURE, "utf-8")
    (tmp / NAMES).write_text(json.dumps(FIXTURE_NAMES), "utf-8")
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
            expect("a campaign carries its address", second["steps"][2]["campaigns"],
                   [{"id": "C0057", "url": "https://attack.mitre.org/campaigns/C0057/"}])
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

            (root / OUTPUT).write_text(text, "utf-8")
            expect("check on a current file", check(root, FIXTURE_CHAINS), [])
            example = root / "breaches" / "example.html"
            example.write_text(example.read_text("utf-8").replace("She built a tool.", "She built a scanner."), "utf-8")
            stale = check(root, FIXTURE_CHAINS)
            if not (stale and "example" in stale[0] and "steps" in stale[0]):
                failures.append(f"check after a page edit: want the chain and the field named, got {stale}")
            (root / OUTPUT).unlink()
            if not check(root, FIXTURE_CHAINS):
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

    if failures:
        print("build_kill_chain_json.py self-test FAILED:")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print("build_kill_chain_json.py self-test OK (a two-chain site, 7 refusals)")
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
        print(f"{OUTPUT}: {'current' if not problems else f'{len(problems)} problems'}")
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
    text, path = render(doc), REPO / OUTPUT
    changed = not path.is_file() or path.read_text("utf-8") != text
    if changed:
        path.write_text(text, "utf-8")
    steps = sum(len(chain["steps"]) for chain in doc["chains"])
    print(f"{OUTPUT}: {doc['count']} chains, {steps} steps, {'written' if changed else 'unchanged'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
