# `crosslink_pages.py`

Cross-link glossary terms across the rest of the site.

## What it does

For each content page it visits (see [Where links go](#where-links-go)), the script finds the **first occurrence** of each glossary term and wraps it in an anchor pointing to the glossary entry:

```html
<a class="glossary-link" href="glossary.html#term-cspm">CSPM</a>
```

This is the cross-page companion to [`crosslink_glossary.py`](CROSSLINK_GLOSSARY_README.md), which only links terms *within* `glossary.html`.

## Usage

```bash
python3 tools/crosslink_pages.py
```

Run it by hand from the repo root. It takes no options, and no workflow runs it.

The script is **idempotent**: every run strips existing cross-page glossary links and rebuilds them, so adding new glossary entries or tuning the denylist is safe to re-run. A link added by hand in the same shape is stripped with the rest.

A run rebuilds the links on every target page and writes each page whose result differs. After a glossary edit the diff can reach pages that have nothing to do with your change. To relink only the pages you mean to change, call `crosslink_page()` on them: step 5 of [`CROSSLINK_GLOSSARY_README.md`](CROSSLINK_GLOSSARY_README.md#adding-a-new-glossary-term) has the snippet.

## Where links go

The list of target pages is at the top of `crosslink_pages.py` in `TARGET_PAGES`. Add new top-level pages there as the site grows. The subdirectory pages named in `SUBDIR_PATTERNS` (`breaches/*.html`, `meetings/*.html` and `howto/*.html`) are auto-discovered and rewritten too (with a computed `../glossary.html#` prefix), so you do NOT list those individually.

Three page directories are left out of `SUBDIR_PATTERNS` on purpose. `breaches/beginner/` pages link each term by hand where they define it, and a run would move those links into the surrounding prose. `homelab/` and `portfolio/` pages carry no generated glossary links. A new page directory is cross-linked only once a pattern for it is added; nothing reports a directory the list does not name.

Root pages that should *not* be cross-linked are named in `DELIBERATELY_UNLINKED`, each with a reason: the glossary itself (`crosslink_glossary.py` owns it), `news.html` (rebuilt every 3h, so links would be wiped), `calendar.html` (its cards are rewritten from the calendar feed by `sync_calendar.py`), `topics.html` (a navigational index), `countdown.html` (a stand-alone clock with no prose), `search.html` (a JS UI with ~40 words), `how-we-research.html` and `accessibility.html` (about the site itself, in plain words that need no glossary), `whats-new.html` and `news-archive.html` (lists written by `sync_whats_new.py` and `sync_news_archive.py`), the error pages, and the Search Console stub.

Keep both lists complete. A page in neither is silently never visited - no error, no warning, just a page shipping with zero glossary links. `tools/check_crosslink_coverage.py` fails if a root page is in neither list, and runs in `validate-html.yml`.

## Linking rules

- **First occurrence per page only.** Subsequent mentions of the same term on the same page are not linked, to keep prose readable.
- **Acronyms (all-caps, 2-8 chars) match case-sensitively.** This prevents `cd` (the shell command) from matching `CD` (Continuous Delivery), `Kev` (a person's name) from matching `KEV` (Known Exploited Vulnerabilities), etc. Single-word keys that start lowercase but carry a capital (`flAWS`, `eBPF`, `mTLS`, `gRPC`) are case-sensitive too, because the styling is all that separates the name from an ordinary word: matched loosely, `flAWS` would link every "logic flaws". Other multi-word and lowercase glossary entries match case-insensitively. `crosslink_glossary.py` applies the same rule via `is_case_sensitive` in `glossary_terms.py`. Note the one thing it cannot tell apart: a word set in all-caps for *emphasis* looks exactly like an acronym, so write emphasis as `<strong>first</strong>` rather than `FIRST`.
- **A spaced slash separates alternatives; an unspaced one is part of the name.** `SASE / SSE` is two aliases. `ISO/IEC 42001` and `CI/CD` are single designations, indexed whole *and* split into parts, with the whole form winning because alternatives are matched longest-first. Get this wrong and `ISO/IEC 42001` in prose renders as an `ISO` link pointing at the 27001 entry followed by a separate `IEC 42001` link.
- **One alias, one entry.** An alias is claimed by the first `<dt>` in document order, so if two entries derive the same key the winner depends on glossary ordering rather than on intent. Keep headwords disjoint: when a dedicated entry exists (`SCC (Security Command Center)`), do not also list that term in a broader entry's headword (`GuardDuty / Defender for Cloud / Security Command Center`), and do not use a parenthetical as a disambiguator (`Ambient Mode (Service Mesh)`) because the parenthetical is read as an alias. Put that context in the definition instead. The invariant is checked by the snippet in "Verifying" below.
- **Skip zones** - the linker never touches text inside any of these:
  - existing `<a>` tags (no double-linking)
  - `<code>`, `<pre>`, `<script>`, `<style>`
  - `<h1>` through `<h6>` (headings shouldn't get inline links)
  - `<header>`, `<footer>`, `<nav>` (chrome, not content)
  - `<title>`/`<head>`, `<button>` and `<summary>` text
  - `.code-block` and `.tag-example` class blocks (example snippets)
  - `<span class="no-glossary">`, for one phrase whose words spell a key in another sense: `IRS-CI` (the IRS's Criminal Investigation unit, not CI/CD), "a separate cloud run by EU-resident operators" (not Cloud Run). A denylist entry would remove the key from every page; this removes one occurrence. The linker then links the next occurrence on the page, so check the re-run and wrap that too if it is the same false sense.
  - `<tspan class="no-glossary">`, the same marker for a label inside an inline SVG, where a `<span>` is not rendered
  - On a kill chain page with a published deck, open and close the marker where the text already has a space: wrap `Valid-credential access` whole, and take a full stop inside the span. The deck's page hash reads a `<span>` as a space, so a marker that touches a hyphen or punctuation changes the hash and `build_breach_decks.py --stale` reports the deck.
  - HTML comments, attribute values, JSON-LD schema blocks
  - deck lines: the `<p>` that links a page to its slide deck, the `<details>` slide preview of a how-to or topic deck, and the deck strip on a hub page's card (`data-breach-deck`, `data-howto-deck`, `data-topic-deck` and their `-hub-deck` forms). The deck tools write each line whole and their `--check` fails on any other text, so a glossary link inside one would fail CI
  - the attack map between the `attack-map` markers on a technical kill chain page. `sync_attack_maps.py` copies it from the beginner page and its `--check` fails if the copy differs, so the linker holds the region out before it strips any link: it neither adds a link there nor removes one the beginner page wrote
  - the kill chain lists that `sync_kill_chain_index.py` writes: between the `chain-index-*` markers on `breach-kill-chain-index.html`, and the "Kill chains on this topic" block between the `kill-chains` markers on a topic page. Its `--check` compares the page with what it would write, so these regions are held out the same way
- **DENYLIST** (`PAGE_DENYLIST` from `glossary_terms.py`) filters keys that overlap with ordinary English: single words (`public`, `data`, `cloud`, `agent`, etc.), remnants extracted from compound entries like `Blue / Red Team`, and headword fragments that read as everyday phrases (`in use`, `service provider`). Before denying a fragment, read how its live links use it: `in transit` comes from the same headword as `in use`, but every link to it is about data in transit, so it stays linkable. If a generic word starts auto-linking somewhere unhelpful, add it to `PAGE_EXTRA_DENYLIST` (page prose only) or `BASE_DENYLIST` (both linkers) in `glossary_terms.py`.

## When to run it

- After adding or editing glossary terms (so new terms get cross-linked from existing pages).
- After adding a new content page (add the page name to `TARGET_PAGES` first).
- If you notice false-positive links and update the `DENYLIST`.

Afterwards, run `python3 tools/sync_glossary_usage.py`. The "Used on N pages" list under each glossary entry is built from the links this script writes, and `validate-html.yml` fails while the lists disagree with them.

## Output

```
Loaded 201 unique glossary terms (338 aliases).   # illustrative - a live run currently loads ~300 terms / ~500 aliases
    index.html: stripped 0, linked 0
    resources.html: stripped 1, linked 1 (AI)
    ctfs.html: stripped 7, linked 7 (Kubernetes, AI, SSRF, IMDSv2, OIDC, LLM, CI)
  ✓ breach-timeline.html: stripped 56, linked 55 (...)
  ...
Done. Linked 228 term mentions across 5 pages.
```

The trailing parenthesized list shows which terms were linked on each page so you can spot any unwanted matches.

## Verifying

Two invariants are worth checking after editing glossary headwords. Neither is
enforced by the script, and both fail silently: a duplicate alias simply
resolves to whichever entry sits earlier in the file.

The first is also a CI gate: `tools/check_glossary_coverage.py`, which
`validate-html.yml` runs, fails on an alias claimed by two entries. That gate
does not check the second, so run the snippet.

```sh
# 1. No alias is claimed by two entries. Expect "duplicate alias keys: 0".
python3 - <<'EOF'
import sys, re, collections; sys.path.insert(0, "tools")
import crosslink_pages as cp
raw = collections.defaultdict(list)
for m in re.finditer(r'<dt id="(term-[a-z0-9-]+)">(.*?)</dt>', open("glossary.html").read(), re.S):
    for k in cp.derive_keys(m.group(2)):
        raw[k.lower()].append(m.group(1))
d = {k: v for k, v in raw.items() if len(v) > 1}
print("duplicate alias keys:", len(d))
for k, v in d.items():
    print("  ", k, "->", v)
EOF

# 2. Every link's anchor text belongs to the entry it points at.
#    Expect "mismatched links: 0".
python3 - <<'EOF'
import sys, re, glob; sys.path.insert(0, "tools")
import crosslink_pages as cp
k2s, _ = cp.load_glossary_terms()
bad = 0
for f in glob.glob("*.html") + glob.glob("meetings/*.html") + glob.glob("breaches/*.html") + glob.glob("howto/*.html"):
    for m in re.finditer(r'<a class="glossary-link" href="[^"]*#(term-[a-z0-9-]+)">([^<]+)</a>', open(f).read()):
        want = k2s.get(m.group(2).lower())
        if want and want != m.group(1):
            print(f'  {f}: "{m.group(2)}" -> {m.group(1)}, expected {want}'); bad += 1
print("mismatched links:", bad)
EOF
```

## Relationship to `crosslink_glossary.py`

| Script | Operates on | Produces |
|---|---|---|
| `crosslink_glossary.py` | `glossary.html` only | `<a class="glossary-link" href="#term-...">` (anchor-only, intra-page) |
| `crosslink_pages.py` | The pages in `TARGET_PAGES` and `SUBDIR_PATTERNS` | `<a class="glossary-link" href="glossary.html#term-...">` (cross-page) |

Both import `derive_keys`, `slugify` and the denylists from [`glossary_terms.py`](glossary_terms.py), and use the same `glossary-link` class so they look identical in the DOM. Keep that logic in the shared module rather than copying it into either script, or the two drift apart. The one thing they do *not* share is the denylist: `crosslink_pages.py` uses `PAGE_DENYLIST` (`BASE_DENYLIST` plus words like `data`, `policy`, `account` that recur constantly in page prose), while the glossary uses the shorter `BASE_DENYLIST`.
