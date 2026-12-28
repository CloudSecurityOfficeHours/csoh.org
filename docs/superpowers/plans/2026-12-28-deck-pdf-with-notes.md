# Deck PDFs with Speaker Notes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Readers can download any deck's PDF with or without speaker notes.

**Architecture:** `tools/build_deck_notes.py` downloads each published deck's public PDF and .pptx, prints the notes pages with Chromium, and places the vector slide on each page with pypdf. The deck tools look the result up by presentation id when they write a deck's links.

**Tech Stack:** Python; pypdf, python-pptx and Playwright for building only.

**Spec:** `docs/superpowers/specs/2026-12-28-deck-pdf-with-notes-design.md`

## Global Constraints

- `--check` and `--self-test` use the standard library only, as CI runs them.
- No U+2013 or U+2014 in authored text.
- Generated markup is written by its tool, never by hand.

## Review Focus

- Notes too long for the page: shrink to a floor size, then fail the build by name.
- A deck re-published in place (same id): the gate names it as out of date.
- A deck re-published under a new id: links fall back to slides only, and the gate names it.
- Links on slides and in notes still work after the slide is scaled.
- A PDF changed or deleted by hand: the gate names it.

### Task 1: The notes PDF tool

**Files:** Create `tools/deck_notes.py` (lookup, gate, self-test helpers) and `tools/build_deck_notes.py` (command line, building); output `slides/**`, `tools/decks/notes.json`.

**Interfaces, produces:** `deck_notes.notes_href(pres_id: str) -> str | None`, `deck_notes.check(root: Path) -> list[str]`; commands `--build [KIND/SLUG ...]`, `--check`, `--self-test`.

- [ ] Self-test plants: missing PDF, changed outline hash, changed id, altered PDF, unlisted PDF; each must be reported, and a clean tree must not.
- [ ] Implement, build one deck of each kind, inspect rendered pages.
- [ ] Build the rest. Every page is verified to hold its slide's text and its notes' text.

### Task 2: The links

**Files:** `tools/build_howto_decks.py`, `tools/build_breach_decks.py`, `tools/build_topic_decks.py`, `tools/sync_breach_deck_index.py`, `breach-kill-chain-decks.html` and other page text that says the PDF has no notes.

- [ ] Add the notes link to each link writer, with a self-test for a deck with a notes PDF and one without.
- [ ] `--stamp` every kind, sync the index, run each twice (second run writes nothing).
- [ ] Assert: every page occurrence of `/export/pdf` for a deck has its notes link.

### Task 3: Publishing and docs

**Files:** `.github/workflows/deploy.yml` (`slides/**`), `.github/workflows/validate-html.yml` (paths and gate step), `tools/README.md`, `README.md`, `ARCHITECTURE.md`, `tools/DECKS_README.md`, `CLAUDE.md`.

- [ ] Run CLAUDE.md's path-filter diff with its control; expect only `search-index.json`.
- [ ] Run every gate in `validate-html.yml`, and render the changed pages under the production CSP.
