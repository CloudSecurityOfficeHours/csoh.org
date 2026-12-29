# Update News Automation

## How Does the News Page Stay Up to Date?

The [News page](https://csoh.org/news.html) is updated **automatically every 3 hours** - no one has to manually add articles. The script also generates an **RSS feed** (`feed.xml`) so subscribers get updates automatically. Here's how it works in plain English:

1. **GitHub Actions** (a free automation service built into GitHub) runs a Python script on a schedule - every 3 hours.
2. The script visits **<!--count:feeds-->63<!--/count--> news sources** and checks for new articles using something called **RSS feeds**. An RSS feed is like a news wire: it's a machine-readable list of recent articles that a website publishes so other tools can easily pull in headlines, dates, and summaries. Fetching the feeds and following each article's redirects both run in parallel, which is what keeps a run to about two minutes; done one at a time, the same work takes over twenty.
3. The script filters those articles for **cloud security topics** (looking for keywords like "AWS", "Azure", "Kubernetes", "vulnerability", "breach", etc.) and throws out duplicates. A feed marked `"general": True` covers technology at large, where those broad keywords would also match product and policy news, so its articles must instead match the narrower `SECURITY_KEYWORDS` ("vulnerab", "breach", "malware", ...) and never take part in the top-up in step 5.
4. **Existing cards on `news.html` are preserved across runs.** RSS feeds are rolling windows, so today-dated articles from earlier runs would otherwise get dropped when feeds rotate. The script parses the current `news.html`, then merges in whatever new items this run's feeds surfaced, sorted by date and capped at 120 articles.
5. If after that merge fewer than **10 today-dated articles** are on the page, the script tops up from a **relaxed-filter pool** - today-dated items from the same security feeds that didn't hit the strict keyword filter. The target is tunable with `--today-target`.
6. No single source may take more than **12 of the 120 cards** (`--per-source-cap`, 0 disables). Some feeds re-publish their whole back catalog under a handful of recent dates, which on a plain newest-first cut hands one vendor a fifth of the page. If the cap can't be met because too few sources are reporting, the over-cap items backfill rather than leaving the page short, so a quiet day still fills. Sources held back are named on stderr - one appearing far over the cap is usually re-stamping old posts rather than genuinely publishing that much.
7. It then writes fresh article cards to `news.html` (title, date, summary, source, link), regenerates `feed.xml` (the RSS feed), rebuilds the `CollectionPage`/ItemList JSON-LD block on `news.html` (the top 20 articles as `NewsArticle` items), and refreshes `<lastmod>` dates in `sitemap.xml` (delegated to `tools/update_sitemap.py`, best-effort).
8. Instead of pushing changes directly, the workflow **creates a Pull Request** (a proposed change) so a maintainer can review it before it goes live.
9. If the only files changed are `news.html`, `feed.xml`, and `sitemap.xml`, the PR is **automatically merged** - no human review needed for routine news updates.
10. The merge is a push to `main` touching `*.html`, which independently starts several workflows. Two do most of the work: **site-update-deploy.yml** (housekeeping - SRI hashes, sitemap dates, previews) and **deploy.yml**, which builds the site from one commit and publishes it active/active to the AWS, GCP, and Azure origins behind Cloudflare, then purges the edge.

**The end result:** the News page always has fresh, relevant cloud security articles without anyone lifting a finger.

---

## News Sources (63 feeds)

The script pulls from these trusted, non-paywalled sources:

### General Security News

| Source | What It Covers |
|--------|---------------|
| AWS Security Blog | Official AWS security announcements |
| Google Cloud Blog | Google Cloud identity & security updates |
| Google Online Security | Google-wide security research |
| Cloudflare Blog | Web security, DDoS, zero trust |
| SANS ISC | Internet Storm Center threat intelligence |
| BleepingComputer | Malware, vulnerabilities, data breaches |
| The Hacker News | Cybersecurity news and analysis |
| SecurityWeek | Enterprise security news |
| KrebsOnSecurity | Investigative cybersecurity journalism |
| Dark Reading | Enterprise security research |
| Help Net Security | Security news and expert insights |
| Infosecurity Magazine | Industry news and analysis |
| Security Affairs | Cyber crime and hacking news |
| Schneier on Security | Security commentary by Bruce Schneier |
| The Register - Security | IT security news |
| CISA Alerts | US government cybersecurity alerts |
| CISA Current Activity | Active threats and exploits |
| CISA Bulletins | Weekly vulnerability summaries |
| AWS Security Bulletins | Official AWS vulnerability and advisory notices |
| Microsoft Security Blog | Microsoft security product and research announcements |
| The Register - On-Prem | Infrastructure and datacenter news |
| The Record | Cybercrime, nation-state, and policy reporting |
| CyberScoop | Government and enterprise cybersecurity news |
| Risky Business News | Daily curated security news digest |

### Cloud Security Research

| Source | What It Covers |
|--------|---------------|
| Wiz Blog | Cloud vulnerability research and misconfiguration deep-dives |
| Orca Security Blog | Cloud vulnerabilities, lateral movement, secret exposure |
| Aqua Security Blog | Container and Kubernetes security, cloud-native threats |
| Sysdig Blog | Runtime threat detection, Kubernetes security |
| Datadog Security Labs | Cloud infrastructure threats, supply chain attacks |
| Permiso Security | Cloud identity threat detection and IOC research |

### Threat Intelligence / Research

| Source | What It Covers |
|--------|---------------|
| CrowdStrike Blog | Threat intelligence and research |
| Palo Alto Networks Unit 42 | Threat research and analysis |
| Google Threat Intelligence | APT campaigns, nation-state actors (Mandiant) |
| Cisco Talos | Malware analysis, vulnerability disclosures |
| SentinelLabs | Malware reversing, APT tracking |
| Elastic Security Labs | Detection engineering, rootkit analysis |
| FortiGuard Labs | Zero-day disclosures, active exploitation alerts |
| Recorded Future | Threat intelligence and adversary infrastructure |
| Huntress Blog | Hands-on-keyboard intrusion analysis |
| Red Canary Blog | Detection research and threat-technique trend reports |
| Zscaler ThreatLabz | Malware families, encrypted-traffic threat research |
| Check Point Research | Vulnerability and campaign research |
| ESET WeLiveSecurity | APT reporting and malware analysis |
| Malwarebytes Labs | Consumer and enterprise threat reporting |
| Volexity | Targeted-intrusion and memory-forensics research |
| NVISO Labs | Detection engineering and incident response notes |
| The DFIR Report | Full intrusion walk-throughs with timelines and IOCs |

### Supply Chain, AppSec & Standards Bodies

| Source | What It Covers |
|--------|---------------|
| Snyk Blog | Dependency and container vulnerabilities, SCA research |
| GitGuardian Blog | Leaked secrets, credential sprawl, NHI security |
| Chainguard Unchained | Hardened base images, SBOM and provenance |
| Project Zero | Google's zero-day research |
| Rapid7 Blog | Vulnerability disclosures, exploitation trends |
| OWASP | Top 10 updates, project releases, guidance |
| Cloud Security Alliance | Cloud security research, CCM/CCSK guidance |
| StepSecurity Blog | CI/CD and GitHub Actions supply-chain security |
| Okta Security Blog | Identity provider security research and advisories |
| ReversingLabs Blog | Binary analysis, malicious packages in public registries |
| JFrog Security Research | Artifact and package-registry vulnerability research |
| Tenable Blog | Vulnerability disclosures and exposure management |
| Qualys Blog | Vulnerability research and patch guidance |
| Trail of Bits Blog | Applied cryptography and security engineering research |
| watchTowr Labs | Edge-device and enterprise-appliance exploit research |

### General Technology (security articles only)

| Source | What It Covers |
|--------|---------------|
| Joho no Todai | Source-linked technology reporting from Japan (English edition); only its security articles are used |

Want to **add a new source**? You have two options:

1. Run `python3 tools/submit_news_source.py` (interactive, recommended)
2. Or edit the `FEEDS` list at the top of `update_news.py` manually (this script lives at the repo ROOT, not in `tools/`; helper scripts like `submit_news_source.py` are in `tools/`). See the `FEEDS` list for the full current set of sources.

**Script guide:** [SUBMIT_NEWS_SOURCE_README.md](SUBMIT_NEWS_SOURCE_README.md)

If the submit script stops with an error, see [Common Errors](SUBMIT_NEWS_SOURCE_README.md#common-errors) in its guide.

Either way, two things are still done by hand:

- **A row in the tables above.** They are written by hand, so add the source to the group it belongs in. The feed counts on the site and in the docs are not: `tools/sync_counts.py` derives them from `FEEDS`.
- **A banner image, if the source should have one.** A news card shows a banner (a screenshot of the source's site) only when the source has a slug in `SOURCE_SLUGS` in `update_news.py` and the files `img/news-banners/<slug>.jpg` and `.webp` exist. Add the slug there, add a row for it to `SOURCES` in `tools/generate_news_banners.py`, run `python3 tools/generate_news_banners.py` (it needs Playwright and Pillow), and commit the two files. A source without a slug still gets cards. They have no banner and no entry among the page's "Filter by Source" buttons. The housekeeping workflow runs `tools/check_news_banners.py`, which fails when `news.html` names a banner file that is missing.

---

## How the GitHub Actions Workflow Works

The workflow is defined in `.github/workflows/update-news.yml`. Here's what happens step by step:

```
Schedule (every 3 hours) or manual trigger
        |
        v
  Job 1, fetch-feeds (holds no secret)
        |
        v
  Check out the latest code from the repo
        |
        v
  Run update_news.py (fetch feeds, filter, update news.html + feed.xml)
        |
        v
  Any changes?
   /         \
  No          Yes
  |            |
  Done    Hand news.html, feed.xml and sitemap.xml to job 2
              |
              v
  Job 2, open-pr (fresh machine; holds the tokens that open and approve)
              |
              v
          Create a Pull Request from those three files
              |
              v
         Did job 1 change only those three files?
          /         \
        Yes          No
         |            |
     Auto-merge    Wait for
     (squash)      human review
         |
         v
   The merge is a push to main touching *.html, which starts
   site-update-deploy.yml (housekeeping) and deploy.yml
   (build from one commit -> AWS + GCP + Azure -> purge Cloudflare)
```

### Triggers

- **Scheduled:** Runs automatically every 3 hours (`0 */3 * * *` in cron syntax)
- **Manual:** You can trigger it anytime from the GitHub Actions tab (click "Run workflow")
- **On push:** Runs when a push to `main` changes `update_news.py` or the workflow file itself

---

## Running Manually (for developers)

You don't need GitHub Actions to run the script:

```bash
python3 update_news.py
```

Run it from the repo root. It fetches every feed and rewrites `news.html`, `feed.xml` and `sitemap.xml` in your checkout.

Optional arguments, shown with their default values:

```bash
python3 update_news.py \
  --news-file news.html \
  --resources-file resources.html \
  --feed-file feed.xml \
  --max-articles 120 \
  --min-sources 10 \
  --today-target 10 \
  --per-source-cap 12
```

`--min-sources` only warns. If fewer sources than this end up on the page, the script prints a warning and still writes the page.

`--per-source-cap` is the most cards any one source may hold. `0` disables the cap.

`--today-target` sets the minimum number of today-dated entries the page should hold. If the strict keyword filter plus preserved cards don't hit this number, the script tops up from today-dated items on the same security feeds that narrowly missed the strict filter. Set to `0` to disable the top-up.

To check the script without fetching anything:

```bash
python3 update_news.py --self-test
```

This runs planted feed items and cards through the same functions a real run uses and writes nothing.

### Requirements

- [Python version and how tools are run](README.md#running-the-tools)
- Standard library only, so there is nothing to `pip install`
- Internet access (to fetch RSS feeds)

### What a feed is not allowed to do

Cards are merged without a person reading them, so the script does not trust a feed beyond its words:

- **Links must be web addresses.** An item whose link is not `http` or `https` with a host is dropped: `javascript:`, `data:`, app schemes, `file:`, relative paths. The same rule is applied after redirects are followed, and to the cards already on the page each time they are read back. `tools/check_all_site_urls.py` enforces the rule again on the finished page.
- **Sizes are bounded.** A feed response over 10 MB is skipped for that run, a title is cut at 1,000 characters and a summary at 20,000 before any other processing. A card shows at most 180 characters of summary and a tooltip at most 400, so nothing a reader sees is lost.

---

## Duplicate Handling & Card Preservation

The script avoids posting the same article twice by comparing normalized URLs against:

- Existing entries already in `news.html` (these are also preserved, see below)
- Any URL linked from the resources hub or a category page. `--resources-file` names the hub (the default is `resources.html`), and the script also reads every `resources-<category>.html` page beside it, which is where the curated resource cards are.

A link is compared after redirects are followed and with its query string, fragment and trailing slash removed. That form is also the address the card links to.

**The same story from two outlets.** Different URLs can report one event, so after the merge the script compares the words of each title and summary with those of the cards it has already kept, newest first, and drops an article that overlaps heavily with one of them (`is_near_duplicate()` in the script lists the four tests). The newest report of a story is the one that stays. The log line shown under [Today-Target Top-Up](#today-target-top-up) counts what was dropped.

**Preservation logic.** Each run parses the cards already on `news.html` and carries them forward. New feed items are layered on top, the combined set is sorted by date (newest first), and the result is capped at `--max-articles`. This means:

- Today-dated articles surfaced in a morning run are still on the page after an afternoon run, even if the source feeds have since rotated them off.
- Over a typical day, the today count grows as each run adds the freshest items and preserves the earlier ones.
- The strict keyword filter only applies to new items. Preserved cards stay regardless - they were accepted when first added.

## Today-Target Top-Up

If preservation + new strict-filter items still leave fewer than `--today-target` today-dated entries (default 10), the script fills the gap from a **relaxed-filter pool**: today-dated items pulled from our security-focused feeds that didn't happen to contain a strict keyword. This trades a little precision for freshness on quiet publishing days (weekends, holidays).

When this runs, workflow logs show a line like:

```
Selected 120 entries (10 from today, 120 preserved, 3 new from feeds, 2 relaxed-filter today top-ups, 5 near-duplicates dropped).
```

If the page still falls short of the target after the top-up, the script prints a warning but does not fabricate entries.

---

## Troubleshooting

| Problem | Cause | Fix |
|---------|-------|-----|
| Workflow fails at "Mint installation token" | App private key revoked / expired / `CSOH_CI_PRIVATE_KEY` secret missing | Generate a new private key in the `csoh-ci` GitHub App settings and replace the `CSOH_CI_PRIVATE_KEY` org secret |
| Workflow fails at "Auto approve" with HTTP 401 | `CSOH_PAT` expired or revoked | Regenerate the fine-grained PAT (see Setup Requirements below) and replace the `CSOH_PAT` org secret |
| Log shows `Warning: Only N sources available; expected at least M.` | Too many feeds are down or unreachable. The run continues and still writes the page. | Usually temporary. Wait for the next scheduled run. |
| No PR created | No new articles found since last run | Normal - means news is already up to date |
| PR not auto-merging | A file other than `news.html`, `feed.xml` and `sitemap.xml` changed | Review the PR manually. The script may have been updated. |
| PR approved and still open | Auto-merge waits for the pull request's required checks. One of them failed or is still running, for example the future-date gate (`tools/check_news_dates.py`) in `validate-html.yml`. | Open the PR's Checks tab and read the failing step. The next scheduled run updates the same PR. |
| Site not deployed after merge | The `deploy.yml` run failed or did not start | Check the `deploy.yml` run in the Actions tab and resolve any errors |

---

## Setup Requirements

The workflow authenticates to GitHub via two credentials, both stored as **organization-level** Actions secrets (under https://github.com/organizations/CloudSecurityOfficeHours/settings/secrets/actions):

1. **`csoh-ci` GitHub App** - used for opening the PR, pushing commits, and enabling auto-merge. Stored as two secrets:
   - `CSOH_CI_CLIENT_ID` - the App's Client ID (`Iv23.*`)
   - `CSOH_CI_PRIVATE_KEY` - the App's RSA private key (PEM, multi-line)

   The App is on the main-branch ruleset bypass list so its direct pushes (from `site-update-deploy.yml`, `update-counts.yml` and `promote-qa.yml`) are accepted. It holds `contents`, `pull-requests` and `workflows` write on this repo only, and this workflow asks for less: the `permission-*` inputs on its "Mint installation token" step limit the token to `contents` and `pull-requests`. Tokens minted from the App are short-lived (~1h) and rotate automatically.

2. **`CSOH_PAT` fine-grained Personal Access Token** - used only to approve PRs the App opened. GitHub blocks self-approval, and empirically GitHub's auto-merge feature does not consult the App's ruleset bypass when checking the approval requirement, so a second-identity PAT is required to drive auto-merge to completion.

   To rotate `CSOH_PAT`:

   1. Go to https://github.com/settings/personal-access-tokens/new (signed in as a maintainer).
   2. **Resource owner:** `CloudSecurityOfficeHours` (the org, not your personal account).
   3. **Expiration:** 1 year max; shorter is fine.
   4. **Repository access:** Only select repositories → `csoh.org`.
   5. **Repository permissions:** **Pull requests: Read and write**. Leave everything else at "No access."
   6. Generate, approve via the org PAT-approval flow if prompted, copy the `github_pat_*` value.
   7. Replace the `CSOH_PAT` org-level Actions secret with the new value.

   `python3 tools/rotate_secrets.py roll CSOH_PAT` walks through the same rotation and tests the new token before it is stored. [ROTATE_SECRETS_README.md](ROTATE_SECRETS_README.md) is its guide.

For the full authentication model and rationale, see [SECURITY.md → CI/CD Authentication](../SECURITY.md#cicd-authentication).
