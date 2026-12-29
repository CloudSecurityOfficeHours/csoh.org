"""The notes PDFs: which decks have one, where it is, and whether it is current.

A published deck whose speaker notes carry a script (a breach, beginner or
topic deck) has two PDFs. The slides-only one is Google's own export of the
public deck. The one with speaker notes is built by
tools/build_deck_notes.py, published under slides/ and recorded in
tools/decks/notes.json with the hashes of the deck it was made from. This
module is the part the deck tools share: they call notes_link() when they
write a deck's links, and build_deck_notes.py --check, which CI runs, calls
check(). Standard library only.
"""
from __future__ import annotations

import functools
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECORD = "tools/decks/notes.json"
OUT_DIR = "slides"
# Deck kind -> the mapping its deck tool records published decks in. How-to
# decks are left out: the only note on each of their slides is a link to its
# guide section, so there is no script to offer.
KINDS = {
    "breaches": "tools/decks/breaches/published.json",
    "beginner": "tools/decks/beginner/published.json",
    "topics": "tools/decks/topics/published.json",
}
# What a mapping entry says about the deck's own content. The page hash is left
# out: a page can change without its published deck changing.
SOURCE_KEYS = ("id", "outline_sha256", "cover_sha256")


def pdf_rel(key: str) -> str:
    """The published path of a deck's notes PDF. key is "<kind>/<slug>". A
    chain's two decks get different file names, because a reader may download
    both into one folder."""
    kind, slug = key.split("/", 1)
    word = "-beginner" if kind == "beginner" else ""
    return f"{OUT_DIR}/{kind}/{slug}{word}-slides-with-notes.pdf"


def source_of(entry: dict) -> dict:
    return {k: entry[k] for k in SOURCE_KEYS if k in entry}


def published(root: Path = ROOT) -> dict[str, dict]:
    """Every published deck, "<kind>/<slug>" to its mapping entry."""
    out: dict[str, dict] = {}
    for kind, rel in KINDS.items():
        path = root / rel
        if path.exists():
            for slug, entry in json.loads(path.read_text(encoding="utf-8")).items():
                out[f"{kind}/{slug}"] = entry
    return out


def load_record(root: Path = ROOT) -> dict[str, dict]:
    path = root / RECORD
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def pdf_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@functools.lru_cache(maxsize=None)
def _hrefs() -> dict[str, str]:
    return {e["id"]: "/" + pdf_rel(key) for key, e in load_record().items()}


def notes_href(pres_id: str) -> str | None:
    """The address of the notes PDF made from this presentation, or None. A
    deck re-published under a new id has none until its PDF is rebuilt, so its
    links offer the slides alone rather than another version's notes."""
    return _hrefs().get(pres_id)


def notes_link(pres_id: str, text: str, before: str = "", attrs: str = "") -> str:
    """The link to a deck's notes PDF, after `before`; "" when it has none."""
    href = notes_href(pres_id)
    return f'{before}<a {attrs}href="{href}" download>{text}</a>' if href else ""


def out_of_date(root: Path = ROOT) -> dict[str, str]:
    """Published decks whose notes PDF has to be built, with the reason."""
    record = load_record(root)
    out: dict[str, str] = {}
    for key, entry in published(root).items():
        have = record.get(key)
        if have is None:
            out[key] = "no notes PDF"
        elif {k: have.get(k) for k in SOURCE_KEYS} != {k: entry.get(k) for k in SOURCE_KEYS}:
            out[key] = "notes PDF was made from an earlier version of the deck"
        elif not (root / pdf_rel(key)).is_file():
            out[key] = f"{pdf_rel(key)} is missing"
        elif pdf_sha256(root / pdf_rel(key)) != have.get("pdf_sha256"):
            out[key] = f"{pdf_rel(key)} is not the file that was built"
    return out


def check(root: Path = ROOT) -> list[str]:
    """Every problem with the notes PDFs, one line each."""
    findings = [f"{key}: {why}; run tools/build_deck_notes.py --build {key}"
                for key, why in sorted(out_of_date(root).items())]
    live = published(root)
    findings += [f"{key}: in {RECORD} but not a published deck" for key in sorted(load_record(root)) if key not in live]
    wanted = {pdf_rel(key) for key in live}
    found = sorted(p.relative_to(root).as_posix() for p in (root / OUT_DIR).rglob("*") if p.is_file())
    findings += [f"{rel}: belongs to no published deck" for rel in found
                 if rel not in wanted and not rel.endswith("/.DS_Store")]
    return findings
