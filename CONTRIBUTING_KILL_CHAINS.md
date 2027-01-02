# Contributing a Breach Kill Chain

Thank you for helping grow the CSOH Breach Kill Chain resource! This guide explains exactly what makes a good kill chain entry and how to submit one.

**Short on time?** Nominate the incident with the [Kill Chain Request form](https://github.com/CloudSecurityOfficeHours/csoh.org/issues/new?template=kill_chain_request.yml). It takes about five minutes. Writing a kill chain takes hours and several tool runs, so a nomination with good sources is a real contribution on its own.

---

## What is a kill chain entry?

A kill chain is a **step-by-step reconstruction of a real cloud security breach**, from the attacker's first move to the moment of discovery. It's not a news summary. It's a structured breakdown of *exactly how* the attack progressed, mapped to MITRE ATT&CK techniques, so security professionals can learn from it and defend against it.

Each entry has:
- A numbered sequence of attack steps (typically 4-8 steps)
- Each step mapped to a real MITRE ATT&CK technique with a link
- Technical detail in each step (what command, what API, what misconfiguration)
- A "Key Lessons / How to Defend" section at the bottom
- Links to primary sources (official post-mortems, vendor blogs, court documents, CISA advisories)

---

## The bar for a good submission

Before you start, check these boxes:

- [ ] **There is a real post-mortem or official disclosure.** The attack chain must be sourced, not reconstructed from speculation. Good sources: vendor security blogs (MSRC, AWS Security Blog, Wiz, CrowdStrike, Mandiant), CISA advisories, court documents/indictments, academic papers. News articles alone are not sufficient.
- [ ] **It involves cloud infrastructure.** AWS, Azure, GCP, GitHub Actions, cloud identity (Azure AD / Okta / Duo), or cloud-adjacent supply chain attacks that pivot into cloud environments.
- [ ] **There is enough technical detail** to write meaningful steps. If the only public information is "company X was breached and data was stolen," there isn't enough to work with yet. Wait for a post-mortem.
- [ ] **It adds something new.** Check the existing entries first, and don't duplicate an incident already covered.

---

## Finding an incident to write up

Open nominations are the [issues labelled `kill-chain`](https://github.com/CloudSecurityOfficeHours/csoh.org/issues?q=is%3Aissue+is%3Aopen+label%3Akill-chain). Each names an incident and the sources to work from. Comment on the issue before you start, so that two people do not write the same chain.

---

## How to write the steps

Each step should answer three questions:

1. **What did the attacker do?** (the action)
2. **How did they do it technically?** (the mechanism: command, API endpoint, exploit, technique)
3. **Why did it work?** (the security failure that enabled it)

**Good step example:**
> **EC2 IAM role credentials retrieved from IMDS, with no authentication required**
> Thompson used the SSRF to GET `/latest/meta-data/iam/security-credentials/ISRM-WAF-Role`, which returned temporary AWS credentials (AccessKeyId, SecretAccessKey, SessionToken). IMDSv1 served these to any request made from the instance, with no token required. The role had been granted far broader S3 permissions than a WAF function ever needs.
> `MITRE: T1552.005 - Cloud Instance Metadata API`

**Bad step example (too vague):**
> The attacker got AWS credentials and used them to access data.

---

## How to find the MITRE ATT&CK technique

1. Go to [attack.mitre.org/matrices/enterprise/cloud/](https://attack.mitre.org/matrices/enterprise/cloud/)
2. Browse the tactic columns (Initial Access, Credential Access, Exfiltration, etc.)
3. Find the technique that best describes what happened
4. Use the full technique ID including sub-technique if applicable (e.g., T1552.005 not just T1552)
5. Link directly to the technique page

Common cloud techniques:

| What happened | MITRE Technique |
|---|---|
| SSRF to metadata service | T1552.005 - Cloud Instance Metadata API |
| Misconfigured S3 / storage bucket | T1530 - Data from Cloud Storage |
| Stolen/reused credentials | T1078 - Valid Accounts |
| MFA push fatigue / bombing | T1621 - MFA Request Generation |
| Secret in source code / file | T1552.001 - Credentials in Files |
| Public repository secret exposure | T1552.004 - Private Keys |
| SAML token forgery (Golden SAML) | T1606.002 - SAML Tokens |
| OAuth token forgery | T1606 - Forge Web Credentials |
| Supply chain software compromise | T1195.002 - Compromise Software Supply Chain |
| Cloud storage enumeration | T1619 - Cloud Storage Object Discovery |
| Exfiltration from cloud storage | T1530 - Data from Cloud Storage |
| Email collection (Exchange/M365) | T1114.002 - Remote Email Collection |
| DNS-based C2 | T1071.004 - DNS |
| Adding persistent OAuth app | T1098.001 - Additional Cloud Credentials |

---

## How the breach library is structured

Each kill chain is its **own page** at `breaches/<incident-slug>.html` (e.g. `breaches/capital-one.html`). `breach-timeline.html` is an **index**: a grid of cards, one per breach, each linking to its page.

Each chain has a **beginner version** at `breaches/beginner/<same-filename>`. That page retells the same incident in plain language, with diagrams and every term defined. A reading-level switch at the top of both pages moves between the two. The beginner pages are listed in [README.md](README.md). A new chain starts as the technical page alone: no check asks for a beginner version.

Adding a kill chain therefore has two parts: **(1) create the breach page**, then **(2) register it** on the timeline, in the sitemap, and in the prev/next pager.

### 1. Create `breaches/<slug>.html`

The reliable way is to **copy the newest existing page in `breaches/`** and edit it in place. That inherits the correct `<head>`, nav, footer, shared-asset integrity hashes, and the `incident-pager` markup, so you only touch the content. In the copy, update:

- `<title>`, `<meta name="description">`, `<link rel="canonical">`, the Open Graph / Twitter tags, and the OG image path.
- The two JSON-LD blocks (`NewsArticle` and `BreadcrumbList`; JSON-LD is the structured data in the `<script type="application/ld+json">` tags that search engines read): change the name, description, URL, and dates. **Every JSON-LD string must use double quotes**; `tools/check_jsonld.py` (a build gate) fails on single quotes, on a breadcrumb whose last `item` is not the page's canonical URL, and on a breadcrumb that names different pages from the visible one.
- The `<h1>` (e.g. `Capital One 2019`) and the visible breadcrumb label above it (`<span aria-current="page">`), which carry the same name.
- The `<main class="kc-main kc-page">` body (below).
- The "Related defense topics" box (`<div class="src-box defense-topics-box">`, after the kill chain and before the pager): link the topic pages that fit your incident.

The copy also carries blocks that belong to the chain you copied. Deal with each before you run the checks in step 2:

- **The reading-level switch** (`<nav class="reading-level">`, inside `inc-header`). It links the other chain's beginner page, and no tool rewrites it on a technical page. Delete the block: your chain has no beginner page for it to link.
- **The Slides line** (`<p ... data-breach-deck>`, below the `pm-link` source link). It links the other chain's slide deck. Delete it: `tools/build_breach_decks.py --check` fails on a deck line for a chain that has no published deck.
- **The attack map** (between the `<!-- attack-map -->` and `<!-- /attack-map -->` comments). It is a copy of the diagram on the other chain's beginner page. Run `python3 tools/sync_attack_maps.py`, which removes the map from a page that has no beginner version. CI fails until you do.

A breach page with a slide deck outline (`tools/decks/breaches/<slug>.deck`) is also gated by `tools/build_breach_decks.py --check`: an edit that removes a figure, technique, stage, phase label or link the deck quotes fails it, and each finding names the outline line to fix.

### Page body: header + kill chain

Everything below goes inside `<main class="kc-main kc-page" id="main-content">`. Note glossary links use `../glossary.html#term-...` (the `../` is required, because the page is one level down).

```html
<div class="inc-header">
  <div class="inc-meta">
    <span class="inc-year">Month YYYY</span>
    <span class="sev-badge sev-critical">Critical</span>   <!-- sev-critical is the only severity class with a style -->
    <span class="prov-tag prov-aws">AWS</span>             <!-- prov-aws | prov-azure | prov-blue | prov-green | prov-purple (see below) -->
  </div>
  <h2 class="inc-title">Short Name - Step1 &rarr; Step2 &rarr; Step3 &rarr; Impact</h2>
  <p class="inc-summary">2-4 sentence plain-English summary: who did it, what went wrong, the impact.</p>
  <div class="inc-stats">
    <div class="inc-stat"><strong>X</strong> records / orgs impacted</div>
    <div class="inc-stat"><strong>X days</strong> dwell time</div>
    <div class="inc-stat"><strong>Threat actor:</strong> Name / type</div>
  </div>
  <a class="pm-link" href="POST_MORTEM_URL" target="_blank" rel="noopener">Source name</a>
</div>

<div class="kill-chain">

  <!-- Repeat phase-lbl + kc-step for each step. -->
  <!-- Phase label classes: ph-recon ph-init ph-exec ph-cred ph-priv ph-persist ph-exfil ph-disco ph-de ph-impact -->
  <!-- Step colour classes: step-r step-o step-y step-p step-b step-c step-g -->
  <!-- Phase label text: an icon, the phase, a colon, then a short title for the step. Use a colon, not " - ". -->

  <div class="phase-lbl ph-init">⚡ Initial Access: A Text Message From "IT"</div>
  <div class="kc-step step-r">
    <div class="step-num">01</div>
    <div class="step-body">
      <div class="step-hdr">
        <div class="step-title">One sentence describing what the attacker did</div>
        <a class="mt mt-ta" href="https://attack.mitre.org/techniques/TXXXX/" target="_blank" rel="noopener">TXXXX - Technique Name</a>
        <!-- MITRE tag classes: mt-ta mt-ex mt-pe mt-de mt-ca mt-di mt-lm mt-co mt-ef mt-p2 -->
      </div>
      <p class="step-desc">2-4 sentences: what happened, how it worked technically, why the control failed.</p>
      <div class="step-code">
        <span class="hl">Key detail:</span> value or command<br>
        <span class="hl">Why it worked:</span> the specific failure that enabled this step<br>
        <span class="hl">Defence gap:</span> what was missing
      </div>
      <div class="step-tags">
        <span class="stag">Tag</span>
        <span class="stag">TXXXX</span>
      </div>
    </div>
  </div>

  <!-- Add more phase labels and steps following the same pattern -->

  <div class="def-box">
    <h3>How to Defend Against This Chain</h3>
    <div class="def-items">
      <div class="def-item"><strong>Specific control.</strong> Name the AWS service, Azure policy, or tool - not "improve monitoring" but "enable GuardDuty finding X." Add 3-5 items.</div>
    </div>
  </div>

  <div class="src-box">
    <h4>Primary Sources</h4>
    <div class="src-links">
      <a class="src-link" href="URL" target="_blank" rel="noopener">Source Name</a>
      <!-- Add all sources used -->
    </div>
  </div>

</div>
```

The classes in this template are styled in `breach-timeline.css`, and a class with no rule there gets no colour. For the platform tag, existing pages use `prov-aws` for AWS, `prov-azure` for Azure, Entra ID and Microsoft 365, `prov-green` for package registries and CI/CD, `prov-blue` for SaaS products and identity providers, and `prov-purple` for AI platforms, open source projects and on-premises systems; there is no `prov-gcp`. Among the phase labels, `ph-de` is for the Stealth and Defense Impairment tactics, and `ph-impact` is for Impact and for the detection and response steps that close a chain.

Leave the `<nav class="incident-pager">` block that the copied page already has: `tools/register_kill_chain.py --fix` rewrites its links in step 2.

### 2. Register the page

- **Timeline card.** In `breach-timeline.html`, add a `<li class="breach-card" id="<slug>" data-reported="YYYY-MM-DD">`, where the date is the day the attack was first made public by anyone (for a campaign, the first report of the campaign). `tools/sync_breach_timeline_index.py` puts the card in its place by that date, latest first. Match the existing cards exactly (meta row with `inc-year` / `sev-badge` / `prov-tag`, then `breach-card-title`, `breach-card-summary`, the industries line below, and the `breach-card-cta`), linking to `breaches/<slug>.html`. A card for a chain that has a beginner version links `breaches/beginner/<slug>.html` and carries a "Technical version" line (`breach-card-alt`), and a card for a chain with a published deck carries `deck-actions` and `deck-preview` lines. Tools write those lines and that link, so write your card without them. Then run `python3 tools/sync_breach_timeline_index.py` so the search field, industry buttons and index above the cards list it; CI fails until you do.
- **Industries hit.** Write this line for your own breach; never copy a neighbouring card's. Name an industry only when your page says an organization in it was compromised, lost data, money or access, or took services offline because of the attack. Being targeted, or "potentially affected", doesn't count, and a page that names no victim industry gets no line. The industries and their exact spelling are in `tools/breach_industries.py`. List them alphabetically in this exact markup, on its own line after the summary: `<p class="industries-hit"><span class="industries-hit-label" data-finder-skip>Industries hit:</span> <span class="no-glossary">Finance, Retail</span></p>`. The sync tool rejects an unknown industry, and when the order or markup is off it prints the line to paste. Run `python3 tools/sync_breach_deck_index.py` too. It rewrites the deck list on `breach-kill-chain-decks.html`. That list repeats the industries line of every chain that has a deck, and its opening sentence and closing note change when a chain on the timeline has no deck yet. So CI fails until you run it, even though your chain has no deck.
- **Registration tool.** After writing the card, run `python3 tools/register_kill_chain.py --fix`. It writes the timeline's `ItemList` entry (and its `numberOfItems`), the prev/next pagers on your page and the two it now sits between, and the `sitemap.xml` entry. Then run `python3 tools/register_kill_chain.py --check`: it lists anything your chain still lacks, such as its preview image, README row, breach-lessons entry or year-in-review link, and CI fails until the list is empty. The one exception is the slide deck: the maintainer builds and publishes it, so on your pull request the "no deck" finding is expected and is cleared before merging.
- **Kill chain index.** Add your chain's line to `CHAINS` in `tools/kill_chain_facets.py`: the platforms the attack ran on and who was behind it. The comment at the top of that file has the rules for both, and `"none"` is the answer when your page names no actor. Then run `python3 tools/sync_kill_chain_index.py`. It rewrites the lists on `breach-kill-chain-index.html` and the "Kill chains on this topic" block on the topic pages; commit every page it changes. It needs your chain's timeline card, its row in the table on `breach-lessons.html` and its "Related defense topics" box, and it names whichever is missing. When a step links an ATT&CK technique that `tools/attack_technique_names.json` does not list, it asks for the technique's name: add it to that file, copied from attack.mitre.org. CI fails until you run it.
- **Data file.** Run `python3 tools/build_kill_chain_json.py`. It reads every breach page into `kill-chains.json`, the download that `breach-kill-chain-data.html` explains, and refreshes the sample step and the example output on that page; commit what it changes. It stops on a page that holds text in a place it does not read (a paragraph with no class inside a step, a note between two steps, a second source box) and names the page and the text. Move that text into a part of the template above. Run the tool again after any later edit to your page or your card, because CI fails whenever the file and the pages differ.
- **What's New.** Run `python3 tools/sync_whats_new.py`. It rewrites `whats-new.html`, the short list on the home page (`index.html`) and the `whats-new.xml` feed, which list each page by the `datePublished` in its JSON-LD. Your chain is named by its row on `breach-lessons.html`. Commit the files it changes; CI fails until you do.
- **Nav/footer.** Run `python3 tools/sync_chrome.py` so the shared header/footer stay identical site-wide.
- **Find on this page.** A page copied from an existing chain already has the search field above its chain, between the `page-finder` comments; leave it as it is. For a page written from scratch, run `python3 tools/sync_page_finder.py` to add the field, then `python3 update_sri.py` so the field's script tag carries the current hash. CI fails until the page has it. Commit only your own page: the deploy re-stamps the hashes on every other page, so leave those out of the pull request.
- **Glossary usage lists.** Run `python3 tools/sync_glossary_usage.py` last. Each glossary term lists the pages that link to it, and the glossary links on your page change those lists. The tool rewrites `glossary.html` and `glossary-usage.json`; commit both. CI fails until they match.

---

## Don't want to write the HTML yourself? Use Claude

If you've found a good post-mortem but don't want to write the HTML, you can use Claude (claude.ai) to do the heavy lifting. Here's how:

1. **Download the newest page in `breaches/`** from the repo (open the file on GitHub, click the download icon) to use as the style template
2. **Open a new conversation** at [claude.ai](https://claude.ai)
3. **Upload the file** using the attachment button
4. **Send a message** like:

   > *"Using this breach page as the template, write a new `breaches/sisense-2024.html` for the 2024 Sisense customer credential compromise, keeping the exact same page structure, classes, and JSON-LD. Here's the post-mortem: [paste URL]"*

5. Claude will research the incident, write a new breach page in the exact same style as the template, map each step to MITRE ATT&CK techniques, and return the file (remind it to also give you the `breach-card` entry for `breach-timeline.html`; `tools/register_kill_chain.py --fix` writes the `ItemList` entry)
6. **Review the output**: check the sources, verify the MITRE mappings, and make any corrections
7. **Submit the updated file as a PR** following the steps below

> **Important:** Always review what Claude produces before submitting. Check that every source link works, every MITRE technique ID is correct, and the technical details match what the post-mortem actually says. Claude can make mistakes, especially on specific command syntax or dates. You're the human reviewer.

This approach is particularly useful if you attended a Friday Zoom session where a breach was discussed: you have the context, and Claude can handle the formatting.

---

## Submitting your PR

1. **Fork** the [CSOH GitHub repository](https://github.com/CloudSecurityOfficeHours/csoh.org)
2. **Create a branch** named `kill-chain/incident-name-year` (e.g., `kill-chain/okta-2023`)
3. **Create `breaches/<slug>.html`** and register it (timeline card and industries line, then `tools/sync_breach_timeline_index.py`, `tools/sync_breach_deck_index.py`, `tools/register_kill_chain.py --fix` and `--check`, your line in `tools/kill_chain_facets.py`, `tools/sync_kill_chain_index.py`, `tools/build_kill_chain_json.py`, `tools/sync_whats_new.py`, `tools/sync_chrome.py`, `tools/sync_attack_maps.py` for a copied page, `tools/sync_page_finder.py` for a page written from scratch, and `tools/sync_glossary_usage.py` last) following the two-step structure above
4. **Open a pull request** with the title format: `Add kill chain: [Incident Name] [Year]`
5. In the PR description, include:
   - A one-paragraph summary of the incident
   - Links to your primary sources
   - The MITRE techniques you mapped to each step
   - Whether you attended a Friday Zoom session where this was discussed (so we can link the recording)

---

## Quality checklist before submitting

- [ ] Every step has a MITRE ATT&CK technique ID that links to attack.mitre.org
- [ ] Every claim is sourced, with no speculation or unverified assertions
- [ ] The `step-code` block contains technical specifics (commands, API paths, tool names) not just narrative
- [ ] The defender section names specific controls, tools, or cloud service features, not generic advice
- [ ] At least 2 primary sources are linked (post-mortem, vendor blog, official advisory, or academic paper)
- [ ] The incident involves cloud infrastructure (not purely on-premises)
- [ ] HTML validates: test by opening the file locally in a browser before submitting

---

## Questions?

Bring your incident to a [Friday Zoom session](https://csoh.kit.com/39feb4f397). Community discussion often surfaces the best technical detail for a step.
