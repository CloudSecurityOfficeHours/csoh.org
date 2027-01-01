"""The repo's own checks, run after an edit, and the fixers that repair what an edit put out of step.

Some visible text has a copy elsewhere: an FAQ answer is repeated in the
structured data search engines read, a card's title is the source of its
link id, a beginner page's attack map is copied onto the technical page.
Editing the text leaves the copy behind, and the gate that compares the two
then fails in CI. The editor runs the same gates straight after a save so
that is known at once, and offers the repo's fixer where one exists.

A gate with no fixer needs a person: a slide deck outline that quotes the
old wording has to be changed by hand, and a published deck re-published.

The table lists gates that read pages and finish in a few seconds. Gates
that need the network or a browser are left to CI.
"""

from __future__ import annotations

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

TIMEOUT = 180  # seconds; the slowest gate takes about ten
WORKERS = 8
TAIL_LINES = 40


@dataclass(frozen=True)
class Gate:
    id: str
    label: str
    check: list[str]          # arguments after the Python interpreter, relative to the worktree root
    fix: list[str] | None
    help: str
    warn_only: bool = False   # reported, but never blocks Push
    must_pass: bool = False   # blocks Push with no way past: the finding must not reach a public pull request


@dataclass
class GateResult:
    id: str
    label: str
    ok: bool
    output: str
    fixable: bool
    help: str
    warn_only: bool
    was_failing: bool         # already failing before any edit, so not caused by one
    must_pass: bool = False


_OUTLINE = ("A slide deck is out of step with its page. The fixer rewrites the deck links on the pages, which is all "
            "a renamed card needs. A finding that names a .deck file means the deck quotes the old wording: "
            "that outline line in tools/decks/ has to change too, and the fixer does not do that.")
_STALE = "A published deck no longer matches its page and needs re-publishing."


# The gate for a sync_*.py tool: `--check` is the check, and the tool run
# with no arguments is the fixer. The id is the file name without "sync_"
# and ".py", with hyphens.
def _sync(tool: str, label: str, what: str, fixable: bool = True) -> Gate:
    fix = [f"tools/{tool}"] if fixable else None
    return Gate(tool.removesuffix(".py").replace("sync_", "").replace("_", "-"), label,
                [f"tools/{tool}", "--check"], fix, f"{what} They are written by tools/{tool}.")


GATES: list[Gate] = [
    Gate("chrome", "Menu and footer", ["tools/sync_chrome.py", "--check"], None,
         "The menu or footer differs from the shared copy in tools/sync_chrome.py."),
    Gate("faq", "FAQ and glossary data for search engines", ["tools/check_faq_jsonld_parity.py", "--check"],
         ["tools/check_faq_jsonld_parity.py", "--fix"],
         "A question or answer was changed, and the copy search engines read still has the old words."),
    Gate("card-ids", "Card link ids", ["tools/stamp_card_ids.py", "--check"], ["tools/stamp_card_ids.py"],
         "A card's title changed, so the id that search results link to no longer matches it."),
    _sync("sync_recap_videos.py", "Recap recording links", "Recording links on recaps come from presentations.html."),
    _sync("sync_latest_recap.py", "Latest recap link", "The latest recap link on sessions.html is out of step."),
    _sync("sync_glossary_usage.py", "Glossary \"used on\" lists", "The lists of pages using each glossary term are out of step."),
    Gate("howto-decks", "How-to slide decks", ["tools/build_howto_decks.py", "--check"],
         ["tools/build_howto_decks.py", "--stamp"], _OUTLINE),
    Gate("breach-decks", "Breach slide decks", ["tools/build_breach_decks.py", "--check"],
         ["tools/build_breach_decks.py", "--stamp"], _OUTLINE),
    Gate("topic-decks", "Topic slide decks", ["tools/build_topic_decks.py", "--check"],
         ["tools/build_topic_decks.py", "--stamp"], _OUTLINE),
    Gate("beginner-decks", "Beginner slide decks", ["tools/build_beginner_decks.py", "--check"],
         ["tools/build_beginner_decks.py", "--stamp"], _OUTLINE),
    _sync("sync_breach_deck_index.py", "Breach deck index", "The deck index is built from the deck records and page titles."),
    _sync("sync_breach_timeline_index.py", "Breach timeline index", "The timeline's index is built from its cards."),
    _sync("sync_page_finder.py", "Find-on-this-page boxes", "The find-on-this-page boxes are out of step.", fixable=False),
    _sync("sync_attack_maps.py", "Attack map copies", "A beginner page's attack map was changed and the technical page still has the old copy."),
    _sync("sync_beginner_links.py", "Beginner page links", "Links from the breach hub pages are out of step."),
    Gate("kill-chains", "Breach page registration", ["tools/register_kill_chain.py", "--check"],
         ["tools/register_kill_chain.py", "--fix"],
         "A breach card's name changed, and the timeline's list or a page's previous and next links still use the old one."),
    Gate("kill-chain-data", "Kill chain data file", ["tools/build_kill_chain_json.py", "--check"],
         ["tools/build_kill_chain_json.py"],
         "A breach page or its timeline card changed, and kill-chains.json, the copy of every kill chain "
         "that people download, still has the old text."),
    Gate("counts", "Counts and resource lists", ["tools/sync_counts.py", "--check"], ["tools/sync_counts.py"],
         "A count, or a resource page's list of card names for search engines, differs from what "
         "tools/sync_counts.py derives from the pages."),
    Gate("docs", "Writing rules", ["tools/check_docs_consistency.py", "--check"], None,
         "The text breaks a writing rule, most often a dash."),
    Gate("private-invites", "Private meeting links", ["tools/check_private_invites.py", "--check"], None,
         "A page holds a private invite link, such as a meeting link with its passcode. A pull request is "
         "public, so take the link out before pushing.", must_pass=True),
    Gate("csp", "Content security policy", ["tools/check_csp.py"], None,
         "A page holds something production's security policy would block."),
    Gate("jsonld", "Structured data", ["tools/check_jsonld.py"], None, "A page's structured data is not valid."),
    Gate("code-langs", "Code block labels", ["tools/stamp_code_langs.py", "--check"], None,
         "A code block's language label is out of step."),
    Gate("stale-howto", "Published how-to decks", ["tools/build_howto_decks.py", "--stale", "--published-only"], None,
         _STALE, warn_only=True),
    Gate("stale-breach", "Published breach decks", ["tools/build_breach_decks.py", "--stale", "--published-only"], None,
         _STALE, warn_only=True),
    Gate("stale-topic", "Published topic decks", ["tools/build_topic_decks.py", "--stale", "--published-only"], None,
         _STALE, warn_only=True),
    Gate("stale-beginner", "Published beginner decks", ["tools/build_beginner_decks.py", "--stale", "--published-only"],
         None, _STALE, warn_only=True),
]


def _run(root: Path, argv: list[str], timeout: int) -> tuple[bool, str]:
    if not (root / argv[0]).is_file():
        return False, f"{argv[0]} is not in this checkout."
    try:
        p = subprocess.run([sys.executable, *argv], cwd=root, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, f"{argv[0]} did not finish within {timeout} seconds."
    lines = (p.stdout + p.stderr).strip().splitlines()
    return p.returncode == 0, "\n".join(lines[-TAIL_LINES:])


def run_gates(root: Path, gates: list[Gate] | None = None, baseline: dict[str, bool] | None = None,
              timeout: int = TIMEOUT) -> list[GateResult]:
    """Run every gate's check in `root`, several at a time, and return results in table order.

    `baseline` maps gate id to whether it passed before any edit. A gate
    that was already failing is marked so, and is not blamed on the edit.
    """
    gates = GATES if gates is None else gates
    baseline = baseline or {}
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        outcomes = list(pool.map(lambda g: _run(root, g.check, timeout), gates))
    return [GateResult(g.id, g.label, ok, out, g.fix is not None, g.help, g.warn_only,
                       was_failing=baseline.get(g.id, True) is False, must_pass=g.must_pass)
            for g, (ok, out) in zip(gates, outcomes)]


def run_fix(root: Path, gate_id: str, gates: list[Gate] | None = None, timeout: int = TIMEOUT) -> str:
    """Run one gate's fixer and return what it printed. Only fixers named in the table can be run."""
    gate = next((g for g in (GATES if gates is None else gates) if g.id == gate_id), None)
    if gate is None or gate.fix is None:
        raise ValueError(f"No fixer for {gate_id!r}.")
    return _run(root, gate.fix, timeout)[1]
