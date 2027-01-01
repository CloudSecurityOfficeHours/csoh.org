# Solo builder path: design

Date: 2027-01-01. Size: a project (one new root page, a fourth door on the home page, a nav entry, a few inbound links, and registration in the docs and tools that list pages).

## Intent

A participant on the Friday call of 2027-01-01 asked for a path for small, private practitioners who are building a cloud product and want to follow best practice and keep up with current threats. Shawn's framing: the site has well-defined paths for people who work at a company and none for people who are their own company.

**The reader**, as Shawn chose: a developer who is not a security person. They can use a cloud console, a terminal and git. They have shipped a product or are about to. They have no security team, no security training, and little spare time or money.

**Why**, as the author reads it (Shawn saw this reading and did not correct it): the site should serve this visitor on purpose, beside the learner, the working practitioner and the Friday attendee. Someone who will never have a security team should be able to open one page and know what to do this week.

## What exists today

- The home page has three doors: new to the field (`learning-path.html`), already doing the job (`topics.html`), here for Friday (`sessions.html`). Every path behind them, including `breaking-into-cloud-security.html` and the role guides under `cloud-security-careers.html`, is about getting or doing a security job for an employer.
- Most of what this reader needs is already written, pitched at organizations. `cloud-security-best-practices.html` assumes a security team, an incident roster and vendor reviews. `landing-zones.html` has a section on when a landing zone is not needed, which is the only passage aimed at a one-workload shop.
- Three assets suit this reader as they stand: the "Fix one thing" how-tos (`howto/leaked-aws-key.html`, `howto/close-public-storage.html`, `howto/replace-ci-keys-with-oidc.html`, `howto/enforce-imdsv2.html`); the kill chains that began in developer tooling; and `cloud-deployment.html` with `how-csoh-org-is-secured.html`, which describe a real one-person operation and what it costs.
- Nothing on the site gives an order to work in, says what can wait, or covers what only an owner has to think about.
- Few of the existing pages can be followed by this reader as they stand. Of the 27 candidate steps below, 3 have a step-by-step how-to, 16 point at a topic page written for teams (`iam.html` and `backup-dr.html` each run past 10,000 words), 2 point at an example page, and 6 have nothing on the site yet.

## Goals

- A developer with no security background can read the page top to bottom and act on it without already knowing the vocabulary.
- The page gives an order. Stages follow the life of the product, and the first stage fits in one afternoon.
- Every step says why it matters in plain words, and points at a real incident wherever a kill chain on the site supports the point.
- Every step can be acted on from this page alone. The site's own pages are where the reader goes deeper, not where they have to go first.
- Every stage says what can wait, and what would end the wait.
- The last stage is a routine for staying current, built on the site's own feeds.
- A visitor finds the path from the home page and from the Learn menu.

## Non-goals

- No new subdirectory and no set of walk-through pages in this version. Gaps that prove popular can become how-to pages later.
- No step-by-step instructions for hosting and backend platforms (the kind that sit on top of a cloud provider). See "Calls made by the author".
- No course in writing secure application code. The page points at `api-security.html` and the AppSec material and stops.
- No interactive checklist. Ticking boxes would need script and stored state; the page is plain HTML.
- No slide deck for the new page in this version, and no new kill chains.
- No legal, insurance or compliance advice beyond orientation and a pointer to the page or professional that covers it.
- No changes to what the learning path or the career pages say, beyond a link to the new page.

## Anti-goals

- A flattened copy of the best practices page. If the reader finishes with the sense that they must do all of it, the page has failed even if every item is correct.
- Advice that is wrong or out of date. This reader has nobody to catch the error.
- Fear as the motivator, or anything that reads as a vendor pitch.
- Any suggestion that finishing the path makes a product "secure", certified or compliant.
- Enterprise vocabulary used without a definition at first use.
- Prose that repeats what another page already says at length, so that two copies drift apart.

## Constraints

- **Site rules.** No inline script or style, no `style=` attributes, new CSS only in `style.css` with dark rules in the `[data-theme="dark"]` branch and the mirror regenerated. Nav and footer change only through `tools/sync_chrome.py`.
- **Editorial rules.** No em dashes, en dashes or spaced hyphens used as dashes. No ranking of third parties. A tool is named only as an example, and the page prefers linking to the site's own resource lists. No commercial posture vendors are named, which also keeps the Wiz disclosure rule out of play.
- **Published decks go stale.** `learning-path.html`, `cloud-security-best-practices.html`, `landing-zones.html`, `cloud-deployment.html`, `how-csoh-org-is-secured.html`, `breach-lessons.html` and `compliance-frameworks.html` each have a published topic deck. An edit inside a section a deck cites flags that deck stale. Inbound links go where a deck does not cite, where that is possible, and any deck this work makes stale is fixed as part of the work (see "Decks made stale").
- **Nothing is pushed or opened as a pull request without Shawn's word.** Work is committed locally on a branch. A pull request, when he asks for one, carries none of the files main regenerates (`search-index.json`, SRI stamps, sitemap `<lastmod>` dates, next-session dates).
- **Facts move.** Provider features, console names and free allowances change, and the author's own knowledge has a cut-off. Claims about a provider are checked against that provider's documentation on the day of writing. The page keeps those claims in one place per stage (see "Shape of a step"), so there is a bounded list to verify now and to re-check in later accuracy reviews.

## Approaches

1. **One root page.** Recommended. It mirrors `learning-path.html`, it puts the site's kill chains and how-tos to work for a new reader, and it shows whether people use it before more is built. Shawn went ahead on this recommendation by answering the two questions put to him (the reader, and how a step tells the reader what to do); his approval of this document is what confirms it.
2. **A new section of several walk-through pages**, one per stage, with commands, in the manner of `homelab/`. It would serve the reader better in the end, but it is several times the writing, every command has to be run and kept current, and a new subdirectory has to be registered in about eight places. It is the natural second step for the stages that draw readers.
3. **Notes for solo readers added to existing pages**, with no page of its own. Cheapest, but it gives this reader no door and no order, and it edits cited sections of seven pages with published decks.

Within the first approach there was a second choice: how a step tells the reader what to do.

- **Self-contained steps.** Each step carries a few plain sentences the reader can act on, and the site's pages become "go deeper" links. The page is then mostly new writing, with provider facts to verify and keep current. Shawn picked this, because the reader he chose cannot use the alternative.
- **Links only.** Each step links to the closest section of an existing page and says no more. Short, and cheap to keep accurate, but most of stages 2 and 3 would send a reader with no security background into long pages written for teams.

## Design

### The page

A new root page, built from `learning-path.html` as its sibling: same head, chrome, `page-meta` line, opening info box, contents list, a row of stage cards, then one section per stage.

Opening, in this order:

1. A short statement of who the page is for and what it assumes, in plain words.
2. **How to use this path.** Work in stage order; stop when a stage's trigger has not happened yet; each step names one thing to do and says how, and its links are for going deeper; what "can wait" means.
3. **What this path is not.** Not an audit, a certification or a guarantee. Not a guide to writing secure application code. Not legal advice.
4. A pointer for the reader who works for a company and wants a security career: the learning path.

### Shape of a step

Every step has the same parts, in the same order, so the page can be scanned:

- **Do this.** One action, stated so the reader knows when it is done.
- **Why.** One or two sentences. Where a kill chain on the site supports the step, the sentence links to it and states which of two roles the chain plays: the gap was how the attacker got in (the chain's opening move), or the control is one the chain's "How to Defend Against This Chain" section names as stopping or limiting the attack. A step with no chain that passes has a Why with no chain. Links open the beginner version of the chain where one exists, as the site's hub pages do.
- **How.** A numbered list of two to five short actions that the reader can follow in order, written to apply on any provider. Provider names and provider facts stay out of it; the stage's provider table carries them. Shawn chose the numbered list over a paragraph after seeing stage 1 both ways.
- **Go deeper.** A link to the closest section of the site's page on the subject (the section, not the top of the page), and to a how-to where one exists. A how-to that covers one cloud says so in its link text. A step marked "new" below has no such page and goes without this part.
- **Time and cost.** Time as a coarse band (minutes, an hour, an afternoon). Cost as free, free allowance, or paid. No prices, because prices drift.

The page carries no commands of its own. Commands live on the how-to pages, which are tested.

Each stage has one table for the three clouds. A row is a step that needs a provider's name for something; the columns are AWS, Azure and Google Cloud; a cell gives what the thing is called there and links to that provider's documentation for it. This table is the only place provider facts appear, which is what bounds the verifying: up to about sixty cells across the page.

### The stages

Stages are named for the event that makes them due. The steps and links below are the author's candidates. The builder confirms each one and may merge, split or drop steps, keeping at most five per stage in stages 1 to 4. The tables list more candidates than will fit, so choosing which to keep is part of the work.

Several candidate chains pass only the second role. `codefinger-s3`, for example, began with a leaked access key and not with a missing backup, so the backup step may cite it only as something a tested restore would have limited, and only if the chain's page says so.

**Stage 1. Day one: the accounts you own.** One afternoon.

| Step | Go deeper (existing page, or "new") | Candidate kill chains |
|---|---|---|
| Protect the owner account: strongest sign-in the provider offers, no access keys on it, a separate everyday admin | `iam.html`, the per-cloud pages | `snowflake-unc5537`, `codefinger-s3` |
| A way back in when you are the only admin: second key, recovery codes kept offline, a named second person | new | `storm-2949-entra-sspr` |
| Spending alerts as a tripwire | new, with `cloud-deployment.html` (cost and budgets) as the worked example | `black-october-ai-platforms`, `ai-assisted-aws-72-hours` |
| Your laptop and password manager, because your laptop is the company | `human-risk.html` | `lastpass`, `circleci-session-theft`, `vercel-context-ai-oauth`, `1password-github-backend` |
| The domain: registrar sign-in, transfer lock, mail authentication | new | builder to find, or none |
| Production kept apart from experiments | `landing-zones.html` (when you do not need one) | none needed |

**Stage 2. Before the first deploy: the pipeline.**

| Step | Go deeper | Candidate kill chains |
|---|---|---|
| No stored cloud keys in the build | `howto/replace-ci-keys-with-oidc.html`, `cloud-deployment.html` | `codecov-bash-uploader`, `redis-ci-backups` |
| Secrets out of the repository, and what to do when one leaks | `howto/leaked-aws-key.html`, `version-control.html` | `microsoft-sas-leak`, `heroku-npm-oauth`, `artex-github-secrets-azure` |
| Pin what the build pulls in: actions, packages, a lockfile | `software-supply-chain.html`, `github-actions.html` | `tj-actions-changed-files`, `shai-hulud-npm-worm`, `ultralytics-cache-poisoning`, `npm-debug-chalk-phishing` |
| Audit logging on before it is needed | `cloud-logging.html` | builder to pick a long-dwell chain |
| A deploy identity that can do only the deploy | `iam.html`, `non-human-identity.html` | `capital-one` |
| What an AI coding assistant or agent can read and run | `mcp-security.html`, `ai-ml-security.html` | `nx-s1ngularity`, `cursor-marketplace-claude-code`, `workos-escaped-research-agent` |
| Let the provider run what it can | `shared-responsibility-model.html`, `serverless.html` | none needed |

**Stage 3. Before the first customer's data.**

| Step | Go deeper | Candidate kill chains |
|---|---|---|
| Sign-in from an identity provider, not home-made | `api-security.html`, `iam.html` | builder to find |
| One customer cannot reach another's data, and you have tested it | `api-security.html`, `data-security.html` | `lightdash-cloud`, `scylladb-cloud`, `rackspace-spot` |
| Storage private by default | `howto/close-public-storage.html`, `howto/enforce-imdsv2.html` | `microsoft-sas-leak`, `capital-one` |
| Customer secrets you hold (their keys and tokens for integrations) | `non-human-identity.html`, `saas-security.html` | `coupler-io`, `salesloft-drift-unc6395`, `vercel-context-ai-oauth` |
| Backups, and a restore you have run | `backup-dr.html` | `codefinger-s3`, `storm-0501-cloud-ransomware` |
| Updates that arrive without you remembering | `vulnerability-management.html` | `log4shell` |
| A security contact and a way to report a flaw | `how-csoh-org-is-secured.html` (reporting), `security-policy.html` as the example | none needed |
| A one-page incident plan for one person | new, with `incident-response.html` and `howto/leaked-aws-key.html` | builder to pick |

**Stage 4. Before the first security questionnaire.**

| Step | Go deeper | Candidate kill chains |
|---|---|---|
| What buyers ask, and answering from what stages 1 to 3 already produced | new, with `grc.html` | none needed |
| When SOC 2 or another framework is worth starting | `compliance-frameworks.html` (which frameworks apply, SOC 2) | none needed |
| One threat model, written down | `threat-modeling.html` | none needed |
| A penetration test: what to ask for | `cloud-pentesting.html` | none needed |
| A public page saying how the product is secured | `how-csoh-org-is-secured.html` as the example | none needed |
| Insurance and legal counsel: that they exist and when to look | new, two or three sentences, no product advice | none needed |

**Stage 5. Staying current.** This is the answer to "up to date with the current threat landscape".

- A monthly review of about thirty minutes: the news feed (`news.html`, `rss.html`), kill chains added since last time (`breach-timeline.html`, `whats-new.html`), the provider's security bulletins, open dependency alerts, the bill, and who and what still holds access.
- A quarterly check: run a restore, re-read the incident plan, remove access nobody uses.
- Events that mean "re-read the stage above": a new integration, a contractor or first hire, a new kind of customer data, a first large customer.
- The Friday session, as the place to ask.
- The question the routine answers is stated on the page: what changed that I have to act on.

### What can wait

Each stage ends with a short list headed "What can wait", and each item names what would end the wait. Candidates: a landing zone and a multi-account layout (a second workload or a second team), a SIEM (more alerts than you can read, and someone to read them), a paid posture tool (the provider's built-in checks stop being enough), a formal compliance program (the first customer who requires one), a second cloud, a service mesh, a zero trust program. The page links each to the site's page on it, so "wait" does not read as "ignore".

### The home page

A fourth door in the "Start with the door that fits" section, third in order, before the Friday door. Draft wording, the builder's to refine:

- Kicker: Building your own product
- Heading: Secure it as you build
- Body: one or two sentences saying it is a staged path for a developer with no security team, and that it says what can wait.
- Action line: Start the builder path

The door grid is three columns wide above 800px and one column below. With four doors the builder renders two layouts, four across and two by two, in light and dark and at phone and desktop widths, and shows Shawn screenshots before choosing. The composition rule applies: the doors share the page's centre line and no door is stretched. The CSS comment above `.door-grid` and the "Three doors" line in `README.md` are updated to say what is now true.

### Nav

A featured entry in the Learn menu, directly under Learning Path, with a tag line that mirrors the door's kicker. Added through `CANON_NAV` in `tools/sync_chrome.py`. The builder checks the menu at the hamburger breakpoint and in the wide layout.

### Inbound links

The smallest set that lets a reader who landed on the wrong page find the right one:

- `learning-path.html`: one line near the top for the reader who is building a product and not a career.
- `cloud-security-best-practices.html`, `landing-zones.html` (the section on when one is not needed) and `cloud-deployment.html` (the section on copying the setup): one link each.

Each is placed to avoid a deck's cited text where it can be. Decks that go stale anyway are fixed, as the next section says.

### Decks made stale

Shawn approved this design with one addition: fix any decks that end up stale.

- **Which decks.** The stale lists for all four deck kinds (`--stale --published-only` on the topic, how-to, breach and beginner tools) are taken on `origin/main` before the work and on the branch after it. The difference is this work's. A deck that was already stale on main is fixed too when this work edits its page, because a deck is recorded whole and cannot be cleared for one sentence. When this was written that was the learning path's deck, stale since edits to two of its sections. A deck that was already stale and whose page this work does not touch is reported and left alone. Both are the author's reading of "end up stale".
- **What fixed means.** The published deck and its page agree again and the deck is no longer flagged, under the same link.
- **A page edit no slide or note carries.** This is the expected case for one added link. The deck is recorded as reviewed against the new page text, keeping its id and its publish date. Before doing so the builder reads the deck's outline against the page edit, so a deck is never cleared on the hashes alone.
- **A page edit that changes what a slide or its notes say.** The outline is edited to match and passes `--check` and `--build`. The live deck is changed in place through the Slides connector, then downloaded and compared with the build until they match. The same id is recorded, the notes PDF is rebuilt with `tools/build_deck_notes.py --build`, the links are stamped, and the deck index is synced.
- **What this does not include.** No new file is uploaded and nothing is trashed. Either would need Shawn's separate go. Neither route needs a Google sign-in.

### Registration

`sitemap.xml` (a hand-added `<url>`), `README.md` (featured guides row, page description, project tree, the doors line), `ARCHITECTURE.md` (repo map), `llms.txt`, `TARGET_PAGES` in `tools/crosslink_pages.py` (run for this page alone), the page list in `tools/check_mobile_layout.py`, an entry and a rendered card in `tools/generate_og_images.py`, and `tools/sync_whats_new.py` (the page carries a `datePublished`). `tools/sync_beginner_links.py` works from a fixed list of breach hub pages and is left alone: every kill chain has a beginner version, and this page's links are written to those directly.

### Accuracy

- Each claim about a provider is written from that provider's documentation, opened on the day.
- Each kill chain citation is checked on the chain's own technical page, against the role its sentence claims: the opening move for "how they got in", the "How to Defend Against This Chain" section for "what would have limited it". A citation that fits neither is dropped, not softened. The fact-check reviewer works to the same rule.
- A fresh reviewer fact-checks the finished draft against its sources and the chain pages. Passes repeat until one returns nothing important.
- A second fresh reader takes the part of the developer, with no security background. First they read only the page and report every term that was not explained and every step they could not act on. Then they open each "go deeper" link and report any that lands somewhere they could not use.
- External links are checked in a browser, and re-read after `tools/normalize_urls.py` has had the chance to rewrite them.

### Checks before it is called done

The gates that `validate-html.yml` runs, including `tools/check_csp.py`, `tools/sync_chrome.py --check`, `tools/check_readme_coverage.py --check` and `tools/sync_whats_new.py --check`. The page and the home page rendered under production's CSP with scripts on and off, in light and dark, at 320px and at desktop width. Each generator that was run is run a second time. The stale lists for all four deck kinds hold nothing this work caused, and no deck for a page this work edited.

## Calls made by the author

Shawn has not decided these. Each is open to change at review.

1. **File name and title.** `cloud-security-for-solo-builders.html`, with the heading "Cloud Security for Solo Builders". It follows the `cloud-security-*` naming and says who the page is for. "When you are the whole company" is the line kept for the page's opening.
2. **Provider scope.** Steps are written to apply on any provider. Names and how-to links cover AWS, Azure and Google Cloud, because that is what the site teaches. A developer on a hosting or backend platform gets one short section saying which steps carry over and what to look for in that platform's settings, with no per-platform instructions. Many solo developers build this way, so this call limits the page's reach and is the first candidate for a follow-up.
3. **No slide deck yet.** The page should settle before a deck is built from it.
4. **Kill chain links open the beginner version** where one exists.
5. **No prices and no named commercial products** on the page.
6. **Length.** The learning path's main text runs to about 2,350 words. This page will be longer, about one and a half times that. The shape of a step and the cap of five steps a stage hold; the word count is reported, not enforced.
7. **Two roles for a kill chain.** A step may cite a chain as "how they got in" or as "what would have limited it", and says which. A step with no chain that passes goes without one. The stricter rule, way in only, would leave about six steps with no real incident or push them toward a citation that does not hold.

## Left to the builder

The final list and order of steps inside each stage, within the shape above. All wording, including the door, the nav tag, the meta description and the social card. Which kill chain each step cites. The structured data type, matching the sibling unless there is a reason not to. Whether the page ends with a "Quick answers" section. Class names and any new CSS.
