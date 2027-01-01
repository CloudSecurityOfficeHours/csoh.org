# Kill chain data file, four older chains, deeper older pages: design

Approved by Shawn on 2027-01-01 ("Go ahead").

## Intent

A comparison with other breach resources found two places where this site is
weaker. The chains cannot be read by a program, so they cannot be queried or
compared as data. And breaches before 2023 are thin: 13 of 84 chains, with
well-known cases missing and the existing pages shorter than the recent ones.
This work closes both.

## Goals

- One JSON file holds every kill chain, with a published schema, and anyone
  can download both.
- The file is made from the pages, so it cannot disagree with them, and a gate
  fails when it does.
- Four chains are added: Equifax (2017), Target (2013), NotPetya (2017) and
  Colonial Pipeline (2021), each with a technical page, a beginner page and
  both decks.
- Eleven older pages gain the steps, techniques and sources they lack, from
  primary sources.

## Non-goals

- STIX or Attack Flow output. The file keeps ordered steps and ATT&CK IDs, so
  a converter can be written later.
- One file per chain.
- Changing a breach page to link the data. Editing a page makes its published
  decks stale, and the hub pages can carry the link.
- The five older cloud cases on the 29 December shortlist. They wait for
  Shawn's pick.
- Rewriting `breaches/mitnick-novell.html` (Shawn's own account) or
  `breaches/heroku-npm-oauth.html` (written in the last week of December).

## Anti-goals

- A data file that says something its page does not. Nothing is typed into
  the file by hand.
- A new chain or a deepened page that rests on one source, or on a secondary
  account where a primary one exists.
- An allow-list change that lets any other JSON file be published.

## Approaches

The data file:

1. **JSON as the source, pages made from it.** Rejected. It would rewrite how
   84 pages are authored, and the page is what readers and the decks cite.
2. **Built during the deploy and never committed.** No stale copy in a pull
   request, but four workflows build the site (production, the GCP image, QA
   and previews) and each would need the step. A local preview would have no
   file.
3. **Generated from the pages, committed, gated with `--check`.** Chosen. It
   is how the other breach generators work, the deploy needs no change, and
   the weekly docs review already runs a list of fixers that this tool joins.

File layout:

1. **One file per chain under a new directory.** A reader gets one chain at a
   time, but comparing chains takes one request per chain, and the publish
   rules would allow a whole directory of JSON.
2. **One file for all chains, one file for the schema.** Chosen. Two named
   files fit the existing allow-list, and one chain is one filter away.

## Decisions

Data file:

- `/kill-chains.json` and `/kill-chains.schema.json` (JSON Schema 2020-12,
  `$id` at its production address).
- `tools/build_kill_chain_json.py` writes both the data file and nothing
  else. `--check` fails when the committed file differs from what the pages
  produce, or when the output does not satisfy the schema. `--self-test`
  plants cases that must be refused.
- The schema is written by hand and is the contract. The tool validates
  against it with the standard library, covering the keywords the schema
  uses.
- Top level: `schema_version` (semantic versioning: a removed or renamed
  field is a major change), `attack_version`, `license`, `source`, `count`,
  `chains`.
- Each chain: `slug`, `title`, `url`, `beginner_url`, `period` (as the page
  writes it), `reported` (ISO date from the timeline card), `published`,
  `severity`, `providers`, `industries`, `platforms`, `actor` (group, name,
  attribution note), `summary`, `stats`, `steps`, `defenses`, `sources`,
  `topics`, `decks`.
- Each step: `number`, `phase`, `title`, `description`, `techniques` (ID,
  name, ATT&CK address), `details` (label and value pairs), `tags`.
- All text is plain: tags removed, entities decoded, whitespace collapsed.
- No generation time and no `dateModified`, so the file changes only when a
  chain does.
- Chains are in timeline order, newest first, one per block, so two pull
  requests that touch different chains merge without a conflict.
- License: CC BY-NC 4.0, the same as the decks.
- A short page, `breach-kill-chain-data.html`, explains each field, shows two
  queries and links both downloads. The timeline, the kill chain index and the
  deck page link to it. `llms.txt` names the file.
- Publishing: both names go in `tools/site-publish.filter`, `nginx.conf` and
  the `paths:` of `deploy.yml`, with the plant test that proves the allow-list
  was extended and not opened.

New chains:

- Each goes through the add-kill-chain process, then the beginner page and
  both decks, in one pull request for the four.
- A chain that research shows falls short of two primary sources goes back to
  Shawn before drafting.

Older pages:

- The eleven: event-stream-npm, capital-one, solarwinds, codecov-bash-uploader,
  kaseya-vsa-revil, chaosdb-cosmos, log4shell, okta-lapsus-sitel,
  0ktapus-twilio, lastpass, uber.
- Each is researched again against primary sources (court records, regulator
  findings, vendor reports), gains what is missing, and is read by a fresh
  fact-checker before it is committed. Beginner pages follow their technical
  pages.
- One pull request for the eleven.

Running it:

- No stop per page. New decks are uploaded and shared only when Google's
  render is clean. Pull requests are opened and never merged. Nothing is
  pushed to `main`.
- Re-publishing the existing decks of the eleven older pages waits for
  Shawn's go.
- Order: data file, then the four chains, then the eleven pages. The second
  and third branches start from the first, so the data file includes their
  changes.

## Left to the builder

- The exact schema keywords and the validator's size.
- How the tool shares parsing with `build_breach_decks.py` and
  `sync_kill_chain_index.py`: import what exists, add only what is missing.
- The data page's wording and its place in the navigation.
