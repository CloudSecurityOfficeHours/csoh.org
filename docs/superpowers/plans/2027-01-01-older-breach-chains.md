# Older Breach Chains Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add four older kill chains and deepen eleven existing ones, all from primary sources.

**Architecture:** Content work that follows processes the site already has. A new chain goes through the personal `add-kill-chain` skill, then `add-beginner-kill-chain`; a deepened page goes through the research, adversarial fact-check and site-wide fix steps of `review-accuracy`. This plan fixes only what those processes leave open: the list, the order, the branches, the approvals already given and the checks at the end.

**Tech Stack:** The existing tools under `tools/`, the personal skills, research and fact-check subagents, Google Slides through the connector.

**Spec:** `docs/superpowers/specs/2027-01-01-kill-chain-data-and-older-breaches-design.md`

## Global Constraints

- Two primary sources per chain, or it goes back to Shawn before drafting.
- Every figure, date and quotation is checked against saved source text with the `add-kill-chain` skill's `scripts/sources.py`. A clean check proves the words are in the source, not that the page reads them correctly, so a fresh fact-checker reads each page.
- Research briefs forbid Shawn's email address in a User-Agent or any header.
- ATT&CK v19 names. A technique ID new to the site gets its name in `tools/attack_technique_names.json`, copied from attack.mitre.org.
- No em dash, en dash or spaced hyphen used as a dash. No ranking of third parties. Hedges in sources stay hedges on the page.
- Shawn's approval, given 2027-01-01 ("Go ahead") to the design's wording: no stop per page; new decks uploaded and shared only when Google's render is clean; pull requests opened, never merged; nothing pushed to `main`. Re-publishing the existing decks of the eleven older pages waits for his go. Never trash a Drive file.
- Both branches start from the data file branch, so `kill-chains.json` includes their changes. Run `tools/build_kill_chain_json.py` after every page edit.
- One usage limit rule: pause until the reset, then resume without being asked, relaunching only unfinished agents.

## Review Focus

1. **A widely repeated detail that no primary source supports** (the Target HVAC vendor's access path, the Equifax patch timeline, NotPetya damage totals). Expect the page to carry what the primary source says and to mark the rest as reported by whom.
2. **A chain whose own attacker is disputed or sanctioned by name.** Expect the facet note to say who made the attribution and how sure they were.
3. **A deepened page that now contradicts its beginner page or its decks.** Expect the beginner page updated in the same commit and the stale decks listed for Shawn.
4. **A new step added to an old page with a technique ID from a later ATT&CK version.** Expect the v19 ID and name.
5. **A source that has moved or is behind a login since the page was written.** Expect an archived copy linked, never a login address.

---

### Task 1: Four new chains

Branch `csoh/older-chains-new`, from the data file branch. One pull request.

Order, and the primary sources research starts from (each to be opened and saved, not assumed):

1. **Equifax, 2017.** The US Government Accountability Office report on the breach; the House Oversight Committee majority staff report; the 2020 Department of Justice indictment of four members of China's military.
2. **Target, 2013.** The Senate Commerce Committee staff report that analyses the breach as a kill chain; Target's own statements and congressional testimony.
3. **NotPetya, 2017.** The 2020 Department of Justice indictment of six GRU officers; the attribution statements of the US and UK governments; a victim's own account (Maersk or Merck filings).
4. **Colonial Pipeline, 2021.** The chief executive's written Senate and House testimony; the Department of Justice statement on the recovered ransom; the joint CISA and FBI advisory on DarkSide.

- [ ] For each, in order: run `add-kill-chain` end to end in this worktree (its branch layout does not work from an app worktree session; keep its progress file under `.superpowers/add-kill-chain/`), with the three stops answered by the approval above and recorded in the progress file in Shawn's words.
- [ ] Then `add-beginner-kill-chain` for the same chain, and both decks.
- [ ] After each chain: its line in `tools/kill_chain_facets.py`, `tools/sync_kill_chain_index.py`, `tools/sync_whats_new.py`, the count phrases in `tools/decks/topics/breach-lessons.deck`, `tools/build_kill_chain_json.py`, then `register_kill_chain.py --check`.
- [ ] Colonial Pipeline is a 2021 chain: it needs its row and mention on `cloud-breach-year-in-review-2021-2022.html`. The other three predate the review series.
- [ ] When all four are in: every gate in `validate-html.yml`, the CSP render check with production's real header, a fresh whole-branch review, then the pull request. List in its body every judgment call, every claim left hedged, and the breach-lessons topic deck that now lags the count.

### Task 2: Eleven deeper pages

Branch `csoh/older-chains-depth`, from the data file branch. One pull request.

Pages, thinnest first: capital-one, uber, solarwinds, okta-lapsus-sitel, lastpass, chaosdb-cosmos, log4shell, kaseya-vsa-revil, codecov-bash-uploader, 0ktapus-twilio, event-stream-npm.

What "deeper" means, per page: a step the primary sources describe that the page skips; an ATT&CK technique a step plainly uses and does not carry; a primary source published since the page was written (a court record, a regulator's finding, a vendor's final report); detection and response facts (who noticed, when, how long it took). Nothing is added to reach a number.

- [ ] For each page: a research agent lists what the primary sources hold that the page lacks, with saved source text. A second agent tries to overturn each proposed addition. Only what survives is written in.
- [ ] Update the beginner page in the same commit where a fact it states changed or a step was added.
- [ ] After each page: `tools/sync_attack_maps.py`, `tools/sync_kill_chain_index.py` (techniques feed the index), `tools/build_kill_chain_json.py`.
- [ ] At the end: `build_breach_decks.py --stale --published-only` and the beginner equivalent, compared with `origin/main`, to list exactly which decks this work made stale. Put the list in the pull request and ask Shawn once whether to re-publish them.
- [ ] Every gate, a fresh whole-branch review, then the pull request.
