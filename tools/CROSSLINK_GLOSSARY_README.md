# `crosslink_glossary.py`

Adds anchor IDs to every `<dt>` in `glossary.html` and hyperlinks every glossary-term mention found in any `<dd>` to its corresponding entry. Run it after adding or editing glossary terms.

## What it does

1. **Assigns IDs.** Every `<dt>` gets `id="term-..."`, derived from the headword (e.g. `IAM (Identity & Access Management)` → `id="term-iam"`).
2. **Builds a key→slug lookup.** Term parsing lives in [`glossary_terms.py`](glossary_terms.py), shared with `crosslink_pages.py` so the two cannot drift. It pulls every alias from each `<dt>`:
   - The primary headword and any ` / `-separated alternatives outside the parentheses.
   - Parenthetical aliases: an acronym's expansion, as in `IAM (Identity & Access Management)`, or alternative names like `(K8s)` or `(Checkov / Trivy / tfsec)`. A piece longer than six words is not a key.
   - A headword written `ACR - Expansion` also parses, with the expansion after the dash treated the same way. Headwords in `glossary.html` use parentheses.
   - A **spaced** slash separates alternatives; an **unspaced** one is part of a single designation, so `ISO/IEC 42001` and `CI/CD` are indexed whole as well as split, and the whole form wins because keys match longest-first.
3. **Hyperlinks every occurrence.** Walks every `<dd>` and wraps each glossary-term mention in `<a class="glossary-link" href="#term-...">`, linking a given entry at most once per sentence. Skips:
   - Text already inside an existing `<a>` tag (no nesting).
   - The `<dd class="term-usage">` "Used on N pages" lists, which [`sync_glossary_usage.py`](sync_glossary_usage.py) owns.
   - Self-references (a term won't link to itself in its own definition).
   - `BASE_DENYLIST` in `glossary_terms.py`: generic keys that overlap with everyday English, mostly single words (`public`, `private`, `hybrid`, `cloud`, `iso`, …) plus headword fragments that read as ordinary phrases on their own (`in use`, split from `Encryption at Rest / In Transit / In Use`).
   - Acronym-shaped keys (all-caps, 2-8 chars, no spaces) and lowercase-led stylings (`flAWS`, `eBPF`) are matched **case-sensitively**, the same `is_case_sensitive` rule `crosslink_pages.py` uses. `FIRST` links the Forum of Incident Response and Security Teams; the ordinary word `first` links nothing. Without this the key would have to be denylisted, losing every link that entry could have. `crosslink_pages.py` adds more denylist entries on top for page prose (`PAGE_EXTRA_DENYLIST`); the glossary keeps the shorter list because inside a definition these words are usually being used in their defined sense.

   One alias belongs to exactly one entry, and the winner is whichever `<dt>` comes first in the file - so a collision resolves by file order rather than by intent. Keep headwords disjoint, and check with the duplicate-alias snippet in [`CROSSLINK_PAGES_README.md`](CROSSLINK_PAGES_README.md#verifying) after editing them.

## Usage

```bash
python3 tools/crosslink_glossary.py
```

Output:

```
Linked N term mentions across M unique terms.
```

The script is **rebuild-idempotent, not preservation-idempotent**: every run first STRIPS all existing `<a class="glossary-link">` wrappers (it prints `Stripped N existing link(s) for fresh relinking.`), then relinks from scratch under the current rules. So any hand-added or specially-scoped glossary link inside `glossary.html` is discarded on the next run. Add glossary entries via the script's rules, not by hand-wrapping. A removed term loses its lookup entry, so the same run drops the links to it inside the glossary. Links to its anchor on other pages stay until `crosslink_pages.py` rebuilds those pages, and a link written by hand (the `breaches/beginner/` pages) has to be removed by hand. Until then the link opens the glossary at the top of the page, and `sync_glossary_usage.py` prints a warning that names each page still pointing at the missing entry.

## Verifying

`tools/check_glossary_coverage.py` asserts the invariants this script depends on
but never checks itself. Every one of them fails silently: a `<dt>` yielding no
keys is skipped without a message, an alias claimed by two entries resolves to
whichever `<dt>` is earlier in the file, and a duplicated id quietly steals
another entry's links.

```bash
python3 tools/check_glossary_coverage.py
```

It fails on: a `<dt>` with no id or a duplicated id, an alias claimed by two
entries (under either tool's denylist), a `<dt>` not followed by a `<dd>`, an
intra-glossary anchor that does not resolve, an entry linking to itself, and an
entry that has become unreachable - one whose keys are all denylisted, so
nothing can ever link to it. Known-unreachable entries are declared in that
script's `UNREACHABLE` map with a reason, the same way `crosslink_pages.py`
declares pages it deliberately does not link. It runs in `validate-html.yml`.

## When to run

- **After adding a `<dt>` / `<dd>` pair** to `glossary.html`.
- **After renaming a term.** A `<dt>` keeps the `id` it already has, so a new headword does not change the anchor and links from other pages still resolve. If you change the `id` itself, also rebuild the links on the pages that point at it (step 5 below) and the usage lists (step 6).
- **By hand.** No workflow runs this script. `check_glossary_coverage.py` in `validate-html.yml` is the gate on its output.

## Adding a new glossary term

This file is the one place these steps are written down. Run them in order, from the repo root.

1. **Edit `glossary.html`.** Find the `<h2 id="...">` section the term belongs to and add a pair inside that section's `<dl class="glossary-list">`:

   ```html
   <dt>FOO (Fancy Other Object)</dt>
   <dd>One- or two-sentence definition. Keep it short, because a long body breaks the rhythm of the list.</dd>
   ```

   Write an acronym as `ABBR (Long Form)` and separate alternative names with a spaced slash. Do not write an `id`, a glossary link, a "Used on" list or any JSON-LD by hand. The steps below generate all four.

2. **Assign the id and link the definitions.**

   ```bash
   python3 tools/crosslink_glossary.py
   ```

   This gives the new `<dt>` its `id="term-..."`, links the new term where other definitions mention it, and links existing terms inside the new definition.

3. **Add the structured-data copy.**

   ```bash
   python3 tools/check_faq_jsonld_parity.py --fix
   python3 tools/check_faq_jsonld_parity.py --check
   ```

   `--fix` adds a `DefinedTerm` for the new entry to the glossary's JSON-LD, with the description copied from the `<dd>`. It needs the `id` from step 2. `--check` is the gate `validate-html.yml` runs, and it fails on a visible term that has no `DefinedTerm`.

4. **Refresh the counts.**

   ```bash
   python3 tools/sync_counts.py
   ```

   It owns every place `glossary.html` states its own size: the `<!--count:glossary_terms_floor-->` markers, and, through `HTML_PROSE_RULES`, the `<title>`, the meta and Open Graph descriptions, the search-bar placeholder, and the `<span id="visibleTerms">` initial count. Do not edit those numbers by hand. No CI gate checks them on a pull request; `update-counts.yml` runs the same fixer on `main` whenever `glossary.html` changes there and overwrites whatever it finds.

5. **Link the term from other pages.** `crosslink_pages.py` links the first mention of each term on a content page. A bare run visits every target page, strips its glossary links and rebuilds them, so its diff reaches pages that have nothing to do with your term. For one term, do one of these:

   - Call `crosslink_page()` on only the pages you mean to change:

     ```bash
     python3 - <<'EOF'
     import sys; sys.path.insert(0, "tools")
     import crosslink_pages as cp
     key_to_slug, original_keys = cp.load_glossary_terms()
     patterns = cp.build_term_regexes(original_keys)
     for name in ["kubernetes.html", "breaches/capital-one.html"]:
         result = cp.crosslink_page(cp.REPO_ROOT / name, patterns, key_to_slug)
         print(name, "changed" if result["changed"] else "unchanged", result["words"])
     EOF
     ```

     Each name is a path from the repo root. `crosslink_page()` rebuilds every glossary link on that page, not only the new term's, and writes the file when the result differs.

   - Or run `python3 tools/crosslink_pages.py` bare, then revert every file it changed that you did not mean to change.

   Read the diff either way. The linker matches text, so check that each new link uses the term in the sense the glossary defines. [`CROSSLINK_PAGES_README.md`](CROSSLINK_PAGES_README.md) has the linking rules and the skip zones.

6. **Rebuild the "Used on N pages" lists.**

   ```bash
   python3 tools/sync_glossary_usage.py
   python3 tools/sync_glossary_usage.py --check
   ```

   The list under each entry is built from the links that step 5 wrote. `--check` is the gate `validate-html.yml` runs. Run this step after step 4, because a count rule can change a page heading that these lists quote.

7. **Run the glossary gate.**

   ```bash
   python3 tools/check_glossary_coverage.py
   ```

   It is described under "Verifying" above and runs in `validate-html.yml`.

Leave `search-index.json` out of the pull request. The deploy build regenerates it from the pages on every run, so the committed copy is not the one that gets published.

## Adjusting the denylist

If a generic word ends up auto-linking from an unrelated dt (for example, the dt `Public / Private / Hybrid / Multi-Cloud` would otherwise link every "public" or "private" in unrelated definitions), add the lowercased word to a denylist in [`glossary_terms.py`](glossary_terms.py) and re-run. `BASE_DENYLIST` applies to both linkers. `PAGE_EXTRA_DENYLIST` applies to page prose only, so a word added there still links inside the glossary.

Conversely, if you want a previously-denylisted word to link, remove it from the set. Be careful - common adjectives like "public" generate many false positives.

## Implementation notes

- **No external dependencies.** Pure Python 3 stdlib (regex + html).
- **Match boundaries** use `(?<![A-Za-z0-9])` and `(?![A-Za-z0-9])` rather than `\b` so that hyphenated keys like `Pass-the-Hash` and ampersand keys like `MITRE ATT&CK` match correctly.
- **Tag-safe.** Existing `<a>...</a>` blocks are masked with placeholders before substitution and restored after, so the script never wraps text inside an existing link or rewrites an `href` attribute by mistake.
- **Whole-key matching only.** No prefix matching, no word-stem matching. "Tokenization" won't match the key "Token".

## See also

- [glossary.html](../glossary.html): the cross-linked output.
- [glossary.js](../glossary.js): the live-search behavior on the rendered page, and the loading of each "Used on N pages" list from `glossary-usage.json`.
- [`CROSSLINK_PAGES_README.md`](CROSSLINK_PAGES_README.md): the linker for every other page.
- [`SYNC_COUNTS_README.md`](SYNC_COUNTS_README.md): the counts the glossary quotes about itself.
