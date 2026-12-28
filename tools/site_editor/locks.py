"""Which text on a page a tool owns, and so must not be edited by hand.

A generator rewrites its part of a page on its next run, so a hand edit
there is lost, and until then it fails that generator's --check gate. The
editor shows such text as locked and says what owns it.

Every rule lives in this file. The table cannot be proven complete by
reading it: a generated region with no rule here is editable, and the
gates the editor runs after each save are what catch an edit made in one.
When a gate fails after an edit to text that looked hand-written, add the
rule here and a planted case in test_locks.py.

A rule matches an element (everything inside it is locked), a pair of
HTML comments (everything between them), or a whole page.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

CHROME = "The menu, logo and footer are the same on every page. They are written by tools/sync_chrome.py."
DECKS = "Slide deck links are written by the deck tools (tools/build_*_decks.py)."


@dataclass(frozen=True)
class ElementRule:
    """Locks an element and everything in it. Given fields must all match; classes and attrs match on any one."""
    reason: str
    tag: str | None = None
    id: str | None = None
    classes: tuple[str, ...] = ()
    attrs: tuple[str, ...] = ()

    def matches(self, tag: str, attrs: dict[str, str | None]) -> bool:
        if self.tag and tag != self.tag:
            return False
        if self.id and attrs.get("id") != self.id:
            return False
        if self.classes and not set((attrs.get("class") or "").split()) & set(self.classes):
            return False
        if self.attrs and not any(a in attrs for a in self.attrs):
            return False
        return True


ELEMENT_RULES = (
    ElementRule(CHROME, tag="nav", id="site-nav"),
    ElementRule(CHROME, tag="footer"),
    ElementRule(CHROME, classes=("logo", "nav-cta", "hamburger", "theme-toggle")),
    ElementRule(DECKS, attrs=("data-howto-deck", "data-howto-hub-deck", "data-breach-deck", "data-breach-hub-deck",
                              "data-topic-deck", "data-topic-hub-deck", "data-beginner-deck")),
    ElementRule("This list is written by tools/sync_glossary_usage.py.", classes=("term-usage",)),
    ElementRule("The recording link is written by tools/sync_recap_videos.py from presentations.html.",
                classes=("meeting-recording",)),
    ElementRule("The next session date is written by tools/sync_next_session.py from the calendar.",
                attrs=("data-next-session",)),
    ElementRule("This link is written by tools/sync_latest_recap.py.", attrs=("data-latest-recap",)),
    ElementRule("This line is written by tools/sync_beginner_links.py.", classes=("breach-card-alt",)),
    ElementRule("The previous and next links are written when a page is added "
                "(tools/register_kill_chain.py, tools/add_meeting.py).", tag="nav", classes=("incident-pager",)),
)


@dataclass(frozen=True)
class RegionRule:
    """Locks everything between two HTML comments. `pages` limits the rule to paths it matches."""
    reason: str
    opens: str  # regex, matched against the whole comment text with outer spaces removed
    closes: str
    pages: str | None = None


REGION_RULES = (
    RegionRule("This number is kept up to date by tools/sync_counts.py.", r"count:[A-Za-z0-9_]+", r"/count"),
    RegionRule("The find-on-this-page box is written by tools/sync_page_finder.py.", r"page-finder", r"/page-finder"),
    RegionRule("This index is written by tools/sync_breach_timeline_index.py from the cards below it.",
               r"breach-index:start", r"breach-index:end"),
    RegionRule("This list is written by tools/sync_breach_deck_index.py.", r"breach-decks:start", r"breach-decks:end"),
    RegionRule("These sessions come from the public calendar, through tools/sync_calendar.py.",
               r"calendar:events:start", r"calendar:events:end"),
    # A beginner page's map is hand-written; the technical page's is a copy of it.
    RegionRule("This map is copied from the beginner version of this page. Edit it there.",
               r"attack-map", r"/attack-map", pages=r"^breaches/[^/]+\.html$"),
)

PAGE_RULES = {
    "news.html": "The news page is rebuilt several times a day from other sites' feeds by update_news.py, "
                 "so an edit here would be overwritten.",
}


class LockTracker:
    """Fed the parser's events in order; `current()` is the reason the position is locked, or None."""

    def __init__(self, rel_path: str) -> None:
        self.page_reason = PAGE_RULES.get(rel_path)
        self.regions = [r for r in REGION_RULES if r.pages is None or re.search(r.pages, rel_path)]
        self.open_regions: list[RegionRule] = []
        self.stack: list[tuple[str, str | None]] = []
        self.locked_elements = 0

    def on_start(self, tag: str, attrs: dict[str, str | None]) -> None:
        reason = next((r.reason for r in ELEMENT_RULES if r.matches(tag, attrs)), None)
        self.stack.append((tag, reason))
        if reason:
            self.locked_elements += 1

    def on_end(self, tag: str) -> None:
        if not any(t == tag for t, _ in self.stack):
            return
        while self.stack:
            top, reason = self.stack.pop()
            if reason:
                self.locked_elements -= 1
            if top == tag:
                break

    def on_comment(self, text: str) -> None:
        text = text.strip()
        for rule in self.regions:
            if re.fullmatch(rule.closes, text):
                if rule in self.open_regions:
                    self.open_regions.remove(rule)
                return
            if re.fullmatch(rule.opens, text):
                self.open_regions.append(rule)
                return

    def current(self) -> str | None:
        if self.page_reason:
            return self.page_reason
        if self.open_regions:
            return self.open_regions[-1].reason
        if self.locked_elements:
            return next(reason for _, reason in self.stack if reason)
        return None
