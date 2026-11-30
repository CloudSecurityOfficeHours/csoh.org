# Local Development Guide

This guide gets you set up to make and preview changes to [csoh.org](https://csoh.org) on your own machine.

---

## Prerequisites

| Tool | Required for | Install |
|------|-------------|---------|
| **Git** | Cloning the repo, creating branches | [git-scm.com](https://git-scm.com) |
| **Python 3** | Running the local server and automation tools | [python.org](https://python.org) |
| **Web browser** | Previewing changes | Any modern browser (Chrome, Firefox, Safari, Edge) |

That's it. No Node.js, no build tools, no package manager. The site is pure HTML/CSS/JS.

---

## Quick Start

```bash
# 1. Clone the repo
git clone https://github.com/CloudSecurityOfficeHours/csoh.org.git
cd csoh.org

# 2. Start the local server
python3 -m http.server 8091

# 3. Open in your browser
# Visit http://localhost:8091
```

You should see the full site running locally. Any file you edit will be reflected when you refresh the page.

---

## Making Changes

### Typical Workflow

```bash
# Create a branch for your change
git checkout -b fix/typo-on-resources-page

# Edit files with your preferred editor
# Preview at http://localhost:8091

# Stage and commit
git add resources-security-tools.html
git commit -m "fix: correct typo in AWS CloudTrail description"

# Push and create a PR
git push -u origin fix/typo-on-resources-page
```

### Branch Naming Conventions

| Type | Pattern | Example |
|------|---------|---------|
| Bug fix | `fix/short-description` | `fix/broken-link-on-sessions` |
| New resource | `resource/resource-name` | `resource/aws-security-hub` |
| New feature | `feat/short-description` | `feat/add-search-filters` |
| Kill chain | `kill-chain/incident-name-year` | `kill-chain/okta-breach-2023` |
| Content update | `content/short-description` | `content/update-session-times` |

---

## Project Architecture

### Site Structure

The site is a **static HTML website** with no build step or framework. Each page is a standalone `.html` file that loads shared CSS and JS.

```
csoh.org/
├── index.html                       # Homepage: three front doors + next session
│
│  ── Foundations ──
├── what-is-cloud-security.html      # Pillar: cloud security overview
├── shared-responsibility-model.html # Provider vs. customer security split
├── cspm-vs-cnapp.html               # Tool-category comparison (CSPM/CNAPP/CWPP/CIEM/DSPM)
├── cspm-vs-cwpp.html                # Posture vs workload protection, head to head
├── cnapp-vs-xdr.html                # Where CNAPP ends and XDR/CDR begins
├── cnapp-to-ai-app.html             # Case study: Wiz from CNAPP to AI-APP (disclosed)
├── vendor-landscape.html            # 320+ cloud-security vendors across 32 categories
├── glossary.html                    # 331 cloud-security terms with live search + cross-links
├── topics.html                      # Topic map: the curriculum pages, grouped by section
├── faq.html                         # Frequently asked questions
│
│  ── Platform topics ──
├── containers.html                  # Container security: boundary, escapes, IMDS, supply chain
├── kubernetes.html                  # EKS / AKS / GKE security
├── serverless.html                  # Lambda / Azure Functions / Cloud Functions security
├── service-mesh-security.html       # Istio / Linkerd / Cilium / Consul; mTLS; SPIFFE/SPIRE
├── ci-cd.html                       # CI/CD pipelines for cloud (OIDC federation)
├── landing-zones.html               # Cloud foundations (Control Tower / CAF / GCP blueprint)
│
│  ── Discipline topics ──
├── iam.html                         # IAM & cloud identity, RBAC/ABAC, workload identity, priv-esc paths
├── cloud-logging.html               # Which logs, which plane, retention cost, first events
├── working-a-finding.html           # Reachability, ownership, smallest fix, stayed fixed
├── non-human-identity.html          # NHI: service accounts, keys, tokens, AI agents
├── human-risk.html                  # Human risk: social engineering, BEC, vishing, behaviour data
├── zero-trust.html                  # NIST SP 800-207, BeyondCorp, CISA Maturity Model
├── network-security.html            # VPC, private endpoints, egress controls, WAF/DDoS, SASE/ZTNA
├── data-security.html               # KMS, envelope encryption, BYOK/HSM, secrets, key rotation
├── vulnerability-management.html    # CVSS/EPSS/KEV, reachability, SAST/SCA/DAST, SBOM, ASPM
├── api-security.html                # OWASP API Top 10, BOLA, JWT, GraphQL/gRPC, gateways
├── saas-security.html               # SSPM, OAuth-app risk, M365/Workspace/Salesforce/GitHub
├── backup-dr.html                   # 3-2-1-1-0, immutability, ransomware kill chain
├── threat-modeling.html             # STRIDE/PASTA/LINDDUN, attack trees, ATT&CK Cloud
├── cloud-security-best-practices.html # Practitioner's controls checklist
│
│  ── Detection / response / offense ──
├── cloud-soc.html                   # Cloud SOC, log-driven detection, SIEM
├── detection-engineering.html       # Sigma, detection-as-code, ATT&CK Cloud Matrix
├── incident-response.html           # IR lifecycle, cloud forensics, runbooks
├── cloud-pentesting.html            # AWS/Azure/GCP attack paths, Pacu/ROADtools/BloodHound
├── threat-research.html             # Curated cloud threat research directory (incl. supply chain)
├── breach-timeline.html             # Cloud breach kill chain index → `breaches/`
├── breach-lessons.html              # Cross-incident synthesis of recurring root causes
├── breach-kill-chain-decks.html     # Slide decks made from the kill chains; the card list is generated
├── cloud-breach-year-in-review.html # Every-year hub for the reviews below
├── cloud-breach-year-in-review-<period>.html # 5 per-period reviews
│                                    #   (2021-2022, 2023, 2024, 2025, 2026-h1)
├── kevin-mitnick.html               # Special resource page
├── ctfs.html                        # Cloud CTF directory
│
│  ── Governance + AI ──
├── grc.html                         # Governance, Risk, Compliance for cloud
├── compliance-frameworks.html       # SOC2 / ISO / PCI / HIPAA / FedRAMP / CMMC / GDPR deep dives
├── ai-learning.html                 # Using AI to LEARN cloud security
├── ai-ml-security.html              # Securing AI workloads (OWASP LLM Top 10, ATLAS)
├── mcp-security.html                # Securing the Model Context Protocol
│
│  ── Per-cloud SEO hubs ──
├── aws-security.html                # AWS security hub (high-volume search target)
├── azure-security.html              # Azure security hub
├── gcp-security.html                # GCP security hub
├── cloud-security-comparison.html   # AWS vs Azure vs GCP - 10 comparison tables + scorecard
│
│  ── Career / community ──
├── learning-path.html               # Beginner→advanced learning roadmap (HowTo schema)
├── cloud-security-degree-programs.html # Academic paths + university programs
├── cloud-security-careers.html      # Roles, salaries, interviews, portfolio
├── cloud-security-<role>.html       # 12 role-in-depth pages (engineer, architect, iam-architect,
│                                    #   appsec, cnapp-analyst, detection, IR, pentest, platform,
│                                    #   grc, sales-engineer, customer-success-engineer)
├── breaking-into-cloud-security.html # Help desk → cloud security, the realistic version
├── cloud-security-interview-questions.html # Interview questions with model answers
├── cloud-security-resume-guide.html # Resume structure and phrasing
├── cloud-security-home-lab.html     # Free-tier setups, budget guardrails, kill-switches
├── cloud-security-how-to.html       # Hub for 24 how-to guides (in `howto/`)
├── cloud-security-certifications.html # CCSK / CCSP / AWS / Azure / GCP / CKS comparison
├── cloud-security-portfolio-projects.html # Hub for 7 portfolio walkthroughs (in `portfolio/`)
├── mentorship.html                  # Community mentorship program
├── cloud-security-reading-list.html # Curated books / blogs / people-to-follow
├── community.html                   # Community & Signal chat
├── conferences.html                 # Security & hacker conferences directory
│
│  ── Sessions / news / archives ──
├── sessions.html                    # Weekly Zoom session info
├── calendar.html                    # Upcoming sessions, rendered from the Google Calendar feed
├── countdown.html                   # Stand-alone countdown to the Friday session (not linked from the site)
├── speakers.html                    # Guest speaker archive
├── present.html                     # How to pitch a talk
├── meetings.html                    # Weekly meeting recaps → `meetings/`
├── presentations.html               # Recorded presentation archive
├── chat-resources.html              # Community-shared URLs from Zoom chat
├── resources.html                   # Resource hub: cross-category search + one card per category
├── resources-ctf-challenges.html  # CTF Challenges & Vulnerable Environments
├── resources-labs-training.html   # Hands-On Labs & Training Platforms
├── resources-security-tools.html  # Security Tools & Platforms
├── resources-certifications.html  # Certifications & Professional Development
├── resources-ai-security.html     # AI Security & LLM Protection
├── resources-job-search.html      # Job Search & Career Development
├── resources-newsletters.html     # Cloud Security Newsletters
├── resources-github-projects.html # Cloud Security GitHub Projects
├── news.html                        # Auto-generated news articles
├── rss.html                         # RSS subscription landing page (feed.xml + recaps.xml)
├── what-practitioners-think.html    # Session-digest hub → 7 per-topic digests
├── what-practitioners-think-about-<topic>.html # The 7 digests (ai-security,
│                                    #   human-risk, identity, security-conferences,
│                                    #   security-regulation, supply-chain-security,
│                                    #   vulnerability-management)
├── what-breaking-into-cloud-security-really-takes.html # Digest: the entry-path question
│
│  ── Behind the scenes ──
├── github-actions.html              # Learn-by-example GitHub Actions explainer
├── cloud-deployment.html            # How CSOH deploys across AWS + GCP + Azure (3 origins, Cloudflare edge, keyless OIDC)
├── terraform.html                   # Learn-by-example Terraform explainer (infra/terraform/)
├── version-control.html             # Git & version-control fundamentals via this repo
├── how-csoh-org-is-secured.html     # The site's own security model, end to end
├── contribute.html                  # How to contribute
├── contribute-resources.html        # Resource submission form
│
│  ── Search ──
├── search.html                      # MiniSearch-powered full-text search
├── search.css                       # Search page styles (extracted from inline for CSP)
├── search-init.js                   # Search frontend: index load, MiniSearch wiring, render
├── search-synonyms.json             # Acronym → expansion map (NHI, CIEM, IRSA, …)
├── search-index.json                # Static JSON index (generated at deploy time)
├── vendor/minisearch-7.1.2.min.js   # Self-hosted MiniSearch library (SRI-pinned)
├── tools/build_search_index.py      # Builds search-index.json from all .html files
├── tools/stamp_card_ids.py          # Stamps per-card deep-link ids on the card pages
├── tools/stamp_code_langs.py        # Stamps data-lang on code blocks (label + highlighting)
│
│  ── Policy / about ──
├── about.html                       # About CSOH: mission and ethos
├── about-shawn-nunley.html          # Author/E-E-A-T page
├── code-of-conduct.html
├── privacy.html
├── security-policy.html
├── 403.html / 404.html              # Custom error pages (404.js powers "did you mean")
│
│  ── Per-breach pages and meeting recaps ──
├── breaches/                        # 71 per-breach kill chain pages (split from breach-timeline.html)
├── meetings/                        # 123 per-meeting recap pages (split from meetings.html)
├── portfolio/                       # 7 per-project portfolio walkthroughs
├── homelab/                         # 4 command-line home-lab walkthroughs (search-indexed as guide; not cross-linked)
├── howto/                           # 24 how-to guides: OPA/Rego, regex, OVAL/SCAP, jq/JMESPath,
│                                    #   CEL, Kyverno, Sigma/YARA, IAM+Cedar, Azure Policy, Semgrep, Cloud Custodian, and the SIEM detection languages
│                                    #   (SPL, KQL, ES|QL/EQL, SQL, ...), Python/boto3, osquery/Velociraptor (search-indexed, cross-linked)
│
│  ── Shared assets ──
├── style.css                        # All site styles (includes dark mode)
├── main.js                          # Search, filtering, sorting, dark-mode toggle, card icons,
│                                    #   tooltips, code-block copy/highlighting, heading anchors,
│                                    #   TOC scroll-spy, back-to-top
├── theme.js                         # Render-blocking anti-flash script, in <head> above the
│                                    #   stylesheet (stamped by tools/add_theme_script.py)
├── chat-resources.js                # Chat-resources page-specific JS
├── meetings.js                      # Meeting recaps filtering + speaker filter
├── glossary.js                      # Glossary page live search
├── card-finder.js                   # Search field, filter buttons + index above the cards on
│                                    #   the deck list and breach timeline pages
│                                    #   (tools/card_finder.py, tools/check_card_finder_js.py)
├── page-finder.js                   # "Find on this page" in the contents box of the long
│                                    #   guides and above each kill chain (tools/sync_page_finder.py)
├── breach-timeline.css              # Breach timeline page-specific styles
├── countdown.css / .js              # countdown.html page-specific assets
├── vendor/                          # Self-hosted third-party JS (MiniSearch, GoatCounter),
│                                    #   SRI-pinned; goatcounter-count.js is locally patched
│                                    #   - read vendor/README.md before re-vendoring
│
├── tools/                  # Python automation scripts (URL safety, normalization, previews, sitemap, presentations schema, glossary cross-linking, OG image generation incl. meeting variant, meeting → topic-page link injection, live edge-header verification)
├── .github/workflows/      # CI/CD pipelines (23 workflows: update-news, update-calendar, update-resources, update-counts, deploy, normalize-urls, check-broken-links, check-url-safety, check-pagespeed, check-reading-list-staleness, check-meeting-staleness, check-conference-staleness, run-seo-audit, validate-html, lint, site-update-deploy, check-mobile-layout, security-impact-review, deploy-qa, promote-qa, pr-preview, publish-recaps, weekly-docs-review)
└── update_news.py          # News aggregation from 63 RSS feeds
```

### Workflows at a Glance

Every workflow has its own header banner - but if you just want to know "what runs when, and what does it touch," this is the one-screen version. Group by purpose, not alphabetical. Times are UTC; the auto-merge column shows whether the workflow can push to `main` without human review.

**Content automation (writes to site)**

| Workflow | When | What it does | Auto-merges? |
| --- | --- | --- | --- |
| [`update-news.yml`](.github/workflows/update-news.yml) | every 3h | Pulls <!--count:feeds-->63<!--/count--> RSS/Atom feeds, rewrites `news.html`, `feed.xml`, `sitemap.xml`; opens a PR | Yes, if diff is news files only |
| [`update-calendar.yml`](.github/workflows/update-calendar.yml) | every 6h | Renders the CSOH Google Calendar's public iCalendar feed into the event cards on `calendar.html` (`tools/sync_calendar.py`); opens a PR | Yes, if diff is `calendar.html` only |
| [`update-resources.yml`](.github/workflows/update-resources.yml) | Mon 14:00 | `claude-code-action` adds 2-3 fresh entries to each of the eight `resources-*.html` category pages; opens a PR. Runs on a tool allowlist with no interpreter on it | Yes, if diff is those pages only |
| [`normalize-urls.yml`](.github/workflows/normalize-urls.yml) | 1st of month, 08:00 | Strips tracking params, upgrades http→https, follows redirects; opens a PR | No - human approves and merges |
| [`site-update-deploy.yml`](.github/workflows/site-update-deploy.yml) | push to `main` on site files | Chained housekeeping commits: SRI hashes, URL safety, normalization, sitemap, OG previews | N/A - commits directly |
| [`update-counts.yml`](.github/workflows/update-counts.yml) | Mon 07:30 | Recomputes every site count (JSON-LD `numberOfItems`, OG-card subtitles) from the real cards and refreshes the count share-cards | N/A - commits directly |
| [`publish-recaps.yml`](.github/workflows/publish-recaps.yml) | Sat 15:00 | Pulls the week's Zoom summary and opens a PR adding the meeting recap under `meetings/` | No - human merges |

**Deploy and promotion**

`main` is production and deploys the moment anything lands on it. `qa` is a
staging copy on a second Cloud Run service. Neither one gates the other -
promotion is a deliberate button press. See "The deploy pipeline, end to end"
below for the full walk-through.

| Workflow | When | What it does | Auto-merges? |
| --- | --- | --- | --- |
| [`deploy.yml`](.github/workflows/deploy.yml) | push to `main` on published files | Validates, builds once, fans out to publish active/active to AWS (S3+CloudFront), GCP (Cloud Run, Trivy-scanned container), and Azure (Blob `$web`); keyless OIDC per cloud, `environment: production`. The final `purge-cloudflare` job clears the edge, then asserts the live site against the repo: SRI hashes, and (via `tools/check_edge_headers.py`) the security headers | N/A - direct deploy |
| [`deploy-qa.yml`](.github/workflows/deploy-qa.yml) | push to `qa` | Same container build, one origin. Deploys to the QA Cloud Run service as `csoh-deployer-qa` under `environment: qa`. **Deliberately has no `paths:` filter** - see the note below | N/A - direct deploy |
| [`promote-qa.yml`](.github/workflows/promote-qa.yml) | manual only | Fast-forwards `main` to `qa` after checking that `main` is an ancestor of `qa` and that *this exact commit* had a green QA deploy. Landing on `main` is what triggers the production deploy | N/A - manual |
| [`pr-preview.yml`](.github/workflows/pr-preview.yml) | PR opened/updated from a branch in this repo (not forks, not bots); approval, changes-requested review, or close; daily sweep | Builds the PR head with no credentials, then tags a zero-traffic revision `pr-<n>` on the `csoh-site-preview` Cloud Run service as `csoh-deployer-preview` under `environment: pr-preview`, and posts the URL as a sticky comment. Removes the tag on approval, changes requested, or close; the sweep catches closed PRs it missed. Images go to `csoh-previews`, never `csoh-containers` | N/A |

**PR quality gates (block or warn)**

| Workflow | When | What it does | Blocks PR? |
| --- | --- | --- | --- |
| [`security-impact-review.yml`](.github/workflows/security-impact-review.yml) | PR opened/updated by anyone other than the owner or `csoh-ci` | Two layers over the PR diff: `tools/pr_security_triage.py` applies fixed rules and sets the verdict, then a Claude Code pass writes an advisory narrative that *cannot* change it. Posts one sticky comment. Uses `pull_request_target` so it runs before the fork-approval gate - read that file's header before touching it | Run goes red; not a required check |
| [`lint.yml`](.github/workflows/lint.yml) | every PR, and push to `main` | Five jobs in parallel: `actionlint`, `ruff`, `yamllint`, the workflow-secret audit (`tools/rotate_secrets.py audit --check`) and the dark-mode mirror check (`tools/sync_dark_branch.py --check`) | Yes |
| [`validate-html.yml`](.github/workflows/validate-html.yml) | every PR; push to `main` when HTML, Markdown, or a gate's inputs change; Mon 07:00 | Far more than its name suggests. W3C HTML5 validation, plus the repo gates: the CSP check, SVG dimensions, JSON-LD, crosslink and glossary coverage, docs consistency, FAQ parity, README coverage, code-block languages, card ids, recap videos, the latest-recap link, glossary usage lists, the three deck builders, the breach indexes and kill chain registration, the page finder, private invites, theme.js, the nav and footer, and news dates. The workflow file is the list of record | Yes, with PR comment |
| [`check-url-safety.yml`](.github/workflows/check-url-safety.yml) | every PR + Mon 06:30 | Flags phishing patterns, suspicious TLDs, shortener domains | Yes |
| [`check-mobile-layout.yml`](.github/workflows/check-mobile-layout.yml) | every PR, push to `main` on html/css/js + Mon 07:20 | Drives Playwright/Chromium at mobile widths and fails on overflow, tap-target, and layout regressions | Yes |
| [`check-broken-links.yml`](.github/workflows/check-broken-links.yml) | PRs on `**.html`/`**.tf` + Mon 06:00 | Lychee crawl of every link, including the published Terraform comments. Findings go to the weekly tracking issue and nothing is posted on the PR. A broken link never fails the job; a crawl that *did not run* always does | No. Link rot is everywhere |

**Periodic audits (report-only, never edits the site)**

| Workflow | When | What it does | Where the report lands |
| --- | --- | --- | --- |
| [`check-pagespeed.yml`](.github/workflows/check-pagespeed.yml) | Mon 14:00 | Google PageSpeed Insights (mobile + desktop). Scores light mode, home page only | Appends row to `seo-audits/SCORECARD.md`; opens issue on regression |
| [`run-seo-audit.yml`](.github/workflows/run-seo-audit.yml) | Mon 14:15 | Structural SEO check across every indexable page (counted at runtime) | Appends row to `seo-audits/SCORECARD.md`; opens issue on regression |
| [`weekly-docs-review.yml`](.github/workflows/weekly-docs-review.yml) | Mon 15:00 | Reviews a rotating quarter of the site for accuracy, neutrality, and tone. Every accuracy finding must end in a `Source:` line - read that line first, it is the triage signal | Opens a PR with the proposed edits |
| [`check-reading-list-staleness.yml`](.github/workflows/check-reading-list-staleness.yml) | 1st of month, 07:00 | RSS-feed staleness check on `cloud-security-reading-list.html` | Opens or refreshes a sticky issue labeled `reading-list-staleness` |
| [`check-meeting-staleness.yml`](.github/workflows/check-meeting-staleness.yml) | Mon 15:00 | Checks the newest meeting recap isn't older than the threshold | Opens or refreshes a sticky issue labeled `meeting-staleness` |
| [`check-conference-staleness.yml`](.github/workflows/check-conference-staleness.yml) | 1st of month, 14:00 | Flags "Next:" dates on `conferences.html` that have already passed | Opens or refreshes a sticky issue labeled `conference-staleness` |

A few patterns worth knowing before you touch any of these:

- **App token vs PAT.** Writes (push, PR, approve, merge) use a `csoh-ci` GitHub App installation token, not the auto-injected `GITHUB_TOKEN` - App tokens can trigger downstream workflows on the PRs they create. `CSOH_PAT` is a separate fine-grained PAT used *only* to approve the bot's own PRs, since GitHub blocks self-approval and auto-merge doesn't honor the ruleset bypass list for the approval requirement. See the comments in `update-news.yml` for details.
- **Auto-merge safety valve.** Workflows that auto-merge always check that the diff is restricted to a known set of files. If the bot touches anything outside that set, the PR stays open for a human.
- **Pinned action SHAs.** All `uses:` references pin to a full commit SHA with the version as a trailing comment (`@de0fac…  # v6.0.2`). Don't replace these with tag refs.
- **`permissions:` is `contents: read` unless a step really uses the ambient token.** Every write here (push, PR, approve, merge) goes through the App token or `CSOH_PAT`, both passed explicitly to the step that needs them, so the auto-injected `GITHUB_TOKEN` almost never needs a write scope. The extra scopes on `check-url-safety.yml` and `validate-html.yml` (`pull-requests: write`) and on `check-broken-links.yml` and the three staleness workflows (`issues: write`) are real: those steps comment on PRs and manage sticky issues with the default token.
- **`persist-credentials: false` on any checkout handed a write-scoped token.** `actions/checkout` defaults to leaving the token it was given in `.git/config` as an `http.extraheader`, readable by every later step in the job with a plain file read. Set `persist-credentials: false` whenever nothing after the clone talks to git over the network - which is the normal case here, since `peter-evans/create-pull-request` is passed the token directly. It is set in `update-resources.yml` (the job that runs a model over fetched web pages) and in `deploy.yml`'s `purge-cloudflare` checkout, and in both jobs of `security-impact-review.yml` and `weekly-docs-review.yml`.
- **The three model workflows run on the job's read-only token and cannot mint an OIDC token.** `update-resources.yml`, `weekly-docs-review.yml`, and `security-impact-review.yml` run `claude-code-action` over input they do not control. Each passes `github_token: ${{ github.token }}`, holds no `id-token: write`, and declares no `environment:`. Without the first, the action trades the job's OIDC token for an App token that can write to the repo. An `environment:` value is what every cloud's trust condition matches on, so adding one to these jobs is never safe. See CLAUDE.md, "A workflow that needs cloud credentials must declare an `environment:`".

### The deploy pipeline, end to end

**Production.** Push to `main` → `deploy.yml` runs `validate` → `build` → three
publish jobs in parallel → `purge-cloudflare`. The build happens **once** and is
handed to AWS and Azure as an artifact; GCP builds its own container from a
fresh checkout, which is why a file missing from the artifact shows up on two
origins out of three rather than failing cleanly. Cloudflare load-balances
across all three, so a partial publish surfaces as a URL that works on roughly
one request in three. When you change what gets published, verify against
production and request it enough times to land on every origin.

**QA.** Push to `qa` → `deploy-qa.yml` builds the same container and deploys it
to a second Cloud Run service behind `qa.csoh.org`. QA is deliberately outside
the load-balancer pool, and its Cloudflare Access gate is not a secrecy
boundary - the origin's `*.run.app` hostname is publicly reachable. Work on QA
in the `../csoh-qa` worktree (create it once with `git worktree add ../csoh-qa qa`); do not `git switch qa` in the main checkout.

**Promotion.** Actions → *Promote QA to production* fast-forwards `main` to
`qa`, which triggers the production deploy. It refuses if `main` has commits
`qa` does not, and it requires a green QA deploy for that exact commit - which
is why `deploy-qa.yml` has no `paths:` filter. A filtered-out commit produces no
QA run and is therefore unpromotable.

**What the deploy does, job by job.**

- `validate` runs the correctness gates before anything is published, so a bad commit fails here and not on one origin out of three.
- `build` regenerates the search index and runs `tools/stage_site.sh` to produce `dist/`, the public file set that `tools/site-publish.filter` defines. `dist/` is uploaded as an artifact with `include-hidden-files: true`.
- `publish-aws` assumes an IAM role through OIDC, runs `aws s3 sync --delete` into the private bucket and invalidates CloudFront.
- `publish-azure` logs in with an Entra federated credential (OIDC) and runs `az storage blob sync` into the `$web` static-website container.
- `publish-gcp` builds the `Dockerfile` from a fresh checkout. Its first stage runs the same `tools/stage_site.sh`. The job scans the image with Trivy and fails on a fixable HIGH or CRITICAL finding, pushes the image to Artifact Registry and deploys a Cloud Run revision. The scan runs before the push and the deploy, so a failing image is never published. Authentication is Workload Identity Federation, with no stored key.
- `purge-cloudflare` runs only after all three origins are updated. It clears the edge cache, then checks the live site against the repo: it re-derives every versioned asset's SRI hash from what the edge serves, and runs `tools/check_edge_headers.py` to compare the security headers with `infra/terraform/cloudflare/rules.tf`. Either mismatch fails the deploy. The header check exists because the Cloudflare ruleset carries `ignore_changes = [rules]`, so a header edit can pass `terraform apply` and change nothing.

**What housekeeping does, in order.** `site-update-deploy.yml` starts on the same push. Each step commits to `main` when its script changed something:

1. Re-stamps SRI hashes and `?v=` cache-bust keys (`update_sri.py`).
2. Scans every URL for safety (`tools/check_all_site_urls.py`). An unsafe URL stops the run before the next step.
3. Normalizes URLs: strips tracking parameters, upgrades `http` to `https`, resolves redirects (`tools/normalize_urls.py`).
4. Regenerates the `VideoObject` JSON-LD on `presentations.html` (`tools/update_presentations_schema.py`) and carries each recording onto its recap (`tools/sync_recap_videos.py`).
5. Stamps the next session date (`tools/sync_next_session.py`).
6. Rebuilds the meetings search index (`tools/build_meetings_search_index.py`).
7. Refreshes `<lastmod>` dates in `sitemap.xml` from git history (`tools/update_sitemap.py`).
8. Checks that every news source has a banner image (`tools/check_news_banners.py`).
9. Generates preview images for new cards (`tools/generate_preview.py`), optimizes them, writes their WebP siblings and records them in `preview-mapping.json`.

**The deploy and housekeeping run at the same time, and the deploy does not wait.** Both start on the same push, in different concurrency groups. Housekeeping commits carry a CI-skip marker, so whatever housekeeping generates misses the publish that triggered it. The deploy therefore derives what it can for itself: its build re-stamps SRI, regenerates the meetings search index and the presentations `VideoObject` schema, and stamps the next session date before staging, so `dist/` is consistent whichever workflow finishes first. `tools/update_sitemap.py` is deliberately not run in the deploy. It reads commit dates from `git log`, and on the deploy's shallow checkout every path would resolve to the same commit, so every date would come back identical: a plausible wrong answer, not an error. It stays in housekeeping, where the clone is already deep, and its output ships with the next deploy. New preview images are the one thing the deploy cannot regenerate, so when housekeeping pushes previews its `redeploy-for-previews` job starts `deploy.yml`.

**Three things about this pipeline fail silently.**

1. **A `paths:` filter that does not cover a published file.** GitHub's `*` does
   not match `/`, so `'*.html'` means root-level pages only - that is why both
   deploy filters use `'**.html'`. The same trap catches files with no
   directory at all: `img/**` does not match `favicon.png`, `banner.png`,
   `banner.webp`, or the two `apple-touch-icon` files at the repo root, so
   those are listed by name. Nothing errors - the push just looks fine and the change waits
   for an unrelated commit. Re-derive the published set and diff it against the
   filter whenever you add a file:

   ```sh
   ./tools/stage_site.sh /tmp/dist && find /tmp/dist -maxdepth 1
   ```

   Widening a filter is always the safe direction: a superfluous pattern costs
   one redundant deploy of identical bytes, a missing one costs a change that
   never goes live.

2. **One file decides what is public, and it is a deny-list.**
   `tools/site-publish.filter`, applied by `tools/stage_site.sh`, defines the
   published set for all three origins: S3 and Azure get the staged `dist/` as
   an artifact, and the first stage of the GCP image build runs the same
   script. Anything no rule names is published, so a new kind of file ships
   unless the filter excludes it. nginx refuses the same kinds of file at
   request time as a second lock; keep it in step with the filter. CLAUDE.md,
   "How each origin gets its files", has the command that compares the image
   with the staged set.

3. **The housekeeping workflow's commits do not deploy.** `site-update-deploy.yml`
   re-stamps SRI, refreshes the sitemap, and generates previews, and every one
   of its commits carries a CI-skip marker so it does not loop. Whatever it
   fixes lands in `main` but does **not** reach production until the next real
   deploy. Never rely on it to repair a live problem.

### How Key Features Work

**Dark Mode**
- CSS: Uses `[data-theme="dark"]` selectors in `style.css` to override colors
- CSS: Also supports `@media (prefers-color-scheme: dark)` for automatic OS detection
- JS: Toggle button in `main.js` sets `data-theme` attribute on the `<html>` element
- Preference is saved to `localStorage`
- JS: `theme.js` is a separate, **render-blocking** script in `<head>`, above the stylesheet. It reads that `localStorage` value and stamps `data-theme` before first paint. Without it a visitor whose stored choice differs from their OS sees a flash of the wrong theme, because `main.js` loads at the end of `<body>` and the `prefers-color-scheme` branch has already painted by the time it runs
- It cannot live inside `main.js` (too late) or in an inline `<script>` (the CSP drops it, see below), which is why it is a third file rather than a few lines somewhere else. `tools/add_theme_script.py` stamps the tag into every page and `validate-html.yml` gates on `--check`, so a new page cannot ship without it

**Hover Tooltips** (the eight `resources-*.html` category pages)
- Each `.resource-card` has a `data-tooltip` attribute with an extended 2-3 sentence description
- A single reusable `<div class="resource-tooltip">` is appended to `<body>` by `initTooltips()` in `main.js`
- Event delegation on `#main-content` (mouseover/mousemove/mouseout) with a 300ms show delay
- Tooltip positions near the cursor and flips direction when close to viewport edges
- Hidden on touch devices via `@media (hover: none) and (pointer: coarse)`
- Dark mode styled via `[data-theme="dark"] .resource-tooltip`
- Tooltip text is NOT used by the in-page filter, but `build_search_index.py` *does* index it (`TOOLTIP_RE` in `emit_card_docs`), so a term that appears only in a tooltip is findable from site search and not from the box on the page itself
- The tooltip is mouse-only: `initTooltips()` binds mouseover/mousemove/mouseout and nothing else, and `aria-describedby` is set only while hovering. Touch users are excluded by CSS on purpose, keyboard users by omission. The `data-tooltip` text on all eight category pages is downloaded with the page, and only pointer users can read it

**Search & Filtering** (two different mechanisms)
- *On a category page*: `main.js` reads that page's cards from the DOM and filters on title, description and tags. The input keeps `id="searchInput"` precisely so this existing code attaches with no change
- *On the `resources.html` hub*: there are no cards to filter, so `resources-hub.js` searches **across every category** by fetching `resources-index.json` (a compact row per card, ~42 KB brotli, loaded lazily on first focus) and rendering matches. Its input is `#resourceSearch`, deliberately a different id so `main.js`'s card filter does not bind to a page with no cards
- `resources-hub.js` also forwards old `/resources.html#card-<slug>` deep links to whichever category page now holds that card, using the same file. A fragment never reaches the server, so this cannot be a redirect
- All client-side, no server needed

**Code Blocks** (every page that carries one)
- The markup is `<div class="code-block" data-lang="..."><pre>...</pre></div>`. `tools/stamp_code_langs.py` classifies each block and writes the `data-lang`; `validate-html.yml` gates on `--check`, so a new block cannot ship unlabelled
- The **language label is CSS**, not an element: `.code-block[data-lang]::before` renders `attr(data-lang)`. A reader with JavaScript off still sees whether a block is shell or a policy file. Only the copy button needs script. Same reasoning as the `<noscript>` nav fallback - localhost and a modern browser are not the only ways this site gets read
- `initCodeBlocks()` in `main.js` adds the copy button and runs `highlightCode()`, a dependency-free highlighter covering bash, yaml, json, rego, hcl, sql, python, xml, cedar, yara, and cel, plus the SIEM query languages of the `howto/` detection guides: spl, kql, esql, eql, yara-l, sumo logic, and datadog. Its `CODE_LANGS` list must stay in step with the stamper's `KNOWN`, and `--check` fails on a language `main.js` cannot render. `KNOWN` also holds labels `main.js` shows without colouring: text, regex, logs insights, cloud logging, cql and vql
- The SIEM languages are all pipelines of `|`, which would otherwise fall through to bash, and several share commands (`| where`, `| sort`, `| lookup`), so each is recognised only by something no other language here writes: `summarize` or `project` for KQL, capitalised `| STATS` after a `FROM` for ES|QL, `_sourceCategory=` or `| json` for Sumo Logic, `index=` or `| stats` for SPL, an `events:` section for YARA-L (tested before YARA, which would claim it), a bare lower-case command (`filter`, `stats`, `fields`) on the first line for CloudWatch Logs Insights, and `log_id(` or a `jsonPayload.`/`protoPayload.` comparison for the Cloud Logging query language. A shell command that carries a query (`curl ... -d 'index=x | stats count'`) stays bash. `--check` classifies planted blocks (`SELF_TEST`) before the real pages and refuses a verdict if any comes back wrong. When changing a rule, diff every existing block's classification before and after: the SIEM rules were added without changing any of the 194 blocks that existed then
- Copy puts the exact code on the clipboard with none of the button's own text in it. Highlighting alters no character of any block (verified across 67 blocks against the raw HTML)
- The copy button sits in the header bar. Blocks with no bar (`data-lang="text"`, the `<br>` shape and `pre.code-block`) reserve an empty band across the top instead, so the button never covers code at any width or scroll position. The bar, the band and the button share one height, `--cb-bar` (44px on touch devices). The band is dropped where there is no button: with JavaScript off, and in print. To check, intersect each button's rect with `Range.getClientRects()` over the block's text, character by character, at 375 and 1280, with and without touch emulation
- **Do not add a regex heuristic to the classifier.** Every version of one also matched shell scripts, scanner output, and a directory tree. Six blocks are named in `OVERRIDES` instead, keyed by a hash of their content, so editing such a block fails `--check` loudly rather than silently dropping its override
- Code blocks **scroll** rather than wrap, since wrapped code misrepresents it. Inline `<code>` in prose does break, which is a separate rule: without it a long dotted path overflows a 375px viewport
- 34 older `<br>`-based blocks are deliberately unstamped: three of them are not code at all (an email template, a resume line, a feed URL), so a language label would be a lie. They still get a copy button

**Reading Aids** (`main.js`, all progressive enhancement)
- `initHeadingAnchors()` adds a linkable anchor to each section heading
- `initTocScrollSpy()` highlights the current section in a page's table of contents
- `initBackToTop()` adds the back-to-top control
- `initExerciseControls()` adds one button that opens or closes every exercise answer on the `howto/` guides
- All four enhance markup that already worked without them; none is required for the page to be readable

**SRI Hashes & Cache Busting**
- Every CSS/JS file has a `integrity="sha384-..."` attribute for security
- Query params like `?v=d2217342` bust browser caches on file changes
- Both are auto-generated by `update_sri.py` and committed via GitHub Actions
- **The deploy re-stamps the hashes, so a pull request never needs to carry them.** To preview an edited asset locally, run `python3 update_sri.py` first: the browser refuses a file whose hash does not match, and the page renders unstyled. Then commit only the asset
- The self-hosted third-party files in `vendor/` are SRI-hashed too, but not identically: `vendor/goatcounter-count.js` is in `update_sri.py`'s `ASSETS` list and is re-stamped automatically, while `vendor/minisearch-7.1.2.min.js` carries a hand-stamped `integrity` in `search.html` and no `?v=` cache-bust (the file is pinned to a version and never regenerated). `goatcounter-count.js` is also **not** a pristine upstream copy - it carries two local patches. See [vendor/README.md](vendor/README.md) before you touch or re-vendor anything in that directory

**News Aggregation**
- `update_news.py` pulls from <!--count:feeds-->63<!--/count--> RSS/Atom feeds every 3 hours (via GitHub Actions)
- Generates `news.html` and `feed.xml`, regenerates the `NewsArticle` JSON-LD block on `news.html`, and refreshes `sitemap.xml` lastmod dates
- Preserves cards already on `news.html` across runs so today-dated items don't disappear when RSS feeds rotate
- PRs are auto-created and auto-merged if only `news.html`, `feed.xml`, and `sitemap.xml` changed

**Reading List Staleness Check** (`.github/workflows/check-reading-list-staleness.yml`)
- 1st of each month at 07:00 UTC, `tools/check_reading_list_staleness.py` walks every newsletter / blog / podcast / YouTube channel on `cloud-security-reading-list.html`, discovers each site's RSS or Atom feed (via `<link rel="alternate">` first, then probing common paths), and flags any whose newest entry is older than 180 days
- The reading list is hand-curated; the workflow **never edits the page**. It uploads a markdown report as an artifact and opens-or-updates a sticky GitHub issue (labeled `reading-list-staleness`) so a human can decide what to drop, replace, or keep
- Broken-link detection on the same page is already covered by `check-broken-links.yml`; this workflow exists to surface sources that are still reachable but no longer publishing - which lychee can't see
- See [tools/CHECK_READING_LIST_STALENESS_README.md](tools/CHECK_READING_LIST_STALENESS_README.md) for the discovery rules and known limitations

**Resources Auto-Refresh** (`.github/workflows/update-resources.yml`)
- Mondays at 14:00 UTC, the pinned `anthropics/claude-code-action` invokes Claude with a structured prompt to research and add 2-3 new resources to each of the eight `resources-*.html` category pages (CTF, Labs, Tools, Certifications, AI Security, Job Search, Newsletters, GitHub Projects)
- Auth: `CLAUDE_CODE_OAUTH_TOKEN` (subscription quota, not API billing) + the `csoh-ci` GitHub App for write-scoped PRs + `CSOH_PAT` to approve the bot's own PR so auto-merge can satisfy the "1 required approval" rule
- The model checks for duplicates by grepping for URL + name before adding and follows the existing resource-card HTML pattern
- **Auto-merge only fires when the diff is purely the eight `resources-*.html` category pages.** `resources.html` itself is excluded, because the hub's counts are generated and a card added there would be both misplaced and overwritten. If Claude touches anything else, the PR stays open with a banner asking for human review. That is the safety valve.
- **The `--allowedTools` list must not contain any shell entry.** It is `Read,Edit,Glob,Grep,WebSearch,WebFetch`: every entry an in-process tool, no `Bash(...)` pattern of any kind. `Bash(python3:*)` matches `python3 -c '<anything>'`, which is arbitrary code execution and makes the rest of the allowlist decorative. Less obviously, `Bash(grep:*)` or `Bash(wc:*)` would be a read primitive over the entire runner filesystem including `/proc/self/environ`, because `grep` takes a path like nearly every Unix command. The built-in `Grep` tool that remains searches the checked-out workspace and is not a shell. This step reads pages it does not control (`WebFetch` / `WebSearch`) in a job that later mints the `csoh-ci` App token, so a prompt injection in a fetched page is a realistic path to that credential. If a future prompt genuinely needs Python, add a checked-in script to `tools/` and allowlist that exact path - never the interpreter
- **The `csoh-ci` App token is minted *after* the Claude step, not before it.** The mint step sits immediately above `create-pull-request`, so the repo-write credential does not exist on the runner while the model is reading the open web. Moving it to the top of the job, which is where mint steps usually go, silently removes that protection
- **The job's `actions/checkout` sets `persist-credentials: false`** so the App token isn't left in `.git/config` for the model's step to read. This is safe because `peter-evans/create-pull-request` is handed the token explicitly. Don't drop it while re-arranging the job
- Preview images for newly-added cards are generated post-merge by `site-update-deploy.yml`

**Site-wide Search** (`search.html`, MiniSearch)
- `tools/build_search_index.py` walks every root page and the five page directories at deploy time and emits one entry per `<section id="…">` plus one per glossary `<dt id="term-…">` to `search-index.json` (~3.4MB raw, ~1.0MB gzipped)
- The index ships with the static site; `search-init.js` lazy-loads it on first keystroke and feeds it into [MiniSearch](https://lucaong.github.io/minisearch/) (self-hosted at `vendor/minisearch-*.min.js` with SRI)
- `search-synonyms.json` provides acronym ↔ expansion mappings (`NHI ↔ non-human identity`, `CIEM ↔ cloud infrastructure entitlement management`, etc.) - expanded at both index-time and query-time so `NHI` matches docs that only spell out "non-human identity" and vice versa
- Results return with section anchors (`iam.html#nhi`), grouped by URL, with a "+ N more sections on this page" sublist when multiple sections of one page match
- `search.css`, `search-init.js`, and the vendored MiniSearch are external files (not inline) because the site's strict Content-Security-Policy blocks inline styles and scripts; CSP is `script-src 'self'` with no `unsafe-eval`, no `unsafe-inline`, no `wasm-unsafe-eval`
- The search page has a 60-second `Cache-Control` cap so CSS tweaks propagate fast during iteration
- To add a new acronym/alias: edit `search-synonyms.json`, run `python3 tools/build_search_index.py`, ship

---

## Testing Your Changes

### Visual Testing

After starting the local server (`python3 -m http.server 8091`), check these:

| What to test | How |
|-------------|-----|
| **Light mode** | Default appearance at `http://localhost:8091` |
| **Dark mode** | Click the moon/sun toggle in the header |
| **Mobile layout** | Open DevTools (F12) and toggle device toolbar (Ctrl+Shift+M / Cmd+Shift+M) |
| **Tablet layout** | Set device toolbar to 768px width |
| **Links** | Click any links you added or changed |

### Common Pages to Check

If you changed shared files (`style.css`, `main.js`), verify these pages:

- `http://localhost:8091/index.html` -- Homepage
- `http://localhost:8091/resources.html` -- Resource hub (cross-category search, category cards)
- `http://localhost:8091/resources-security-tools.html` -- One category page (in-page filter, tags)
- `http://localhost:8091/news.html` -- News articles
- `http://localhost:8091/chat-resources.html` -- Chat resources (separate JS)
- `http://localhost:8091/glossary.html` -- Glossary (separate JS, search + cross-links)
- `http://localhost:8091/meetings.html` -- Meeting recaps (separate JS, speaker filter)
- `http://localhost:8091/faq.html` -- FAQ (FAQPage schema, collapsible details)
- `http://localhost:8091/what-is-cloud-security.html` -- Pillar overview (FAQ schema)
- `http://localhost:8091/learning-path.html` -- Beginner → advanced roadmap (HowTo schema)
- `http://localhost:8091/cloud-security-degree-programs.html` -- Academic paths + universities (FAQ schema)
- `http://localhost:8091/cloud-security-careers.html` -- Roles, salaries, interviews, portfolio (FAQ schema)
- `http://localhost:8091/cloud-security-home-lab.html` -- Free-tier setups, budget guardrails
- `http://localhost:8091/cloud-security-how-to.html` -- How-to guides hub (CollectionPage + ItemList)
- `http://localhost:8091/cloud-security-best-practices.html` -- Controls checklist
- `http://localhost:8091/shared-responsibility-model.html` -- Provider vs. customer split
- `http://localhost:8091/cspm-vs-cnapp.html` -- Tool category comparison
- `http://localhost:8091/landing-zones.html` -- Cloud foundations (AWS / Azure / GCP)
- `http://localhost:8091/containers.html` -- Container security
- `http://localhost:8091/kubernetes.html` -- Kubernetes & managed Kubernetes
- `http://localhost:8091/serverless.html` -- Serverless functions (Lambda / Functions) security
- `http://localhost:8091/ci-cd.html` -- CI/CD for cloud deployments
- `http://localhost:8091/cloud-soc.html` -- Cloud SOC & threat monitoring
- `http://localhost:8091/cloud-security-certifications.html` -- Certification comparison
- `http://localhost:8091/conferences.html` -- Conference directory
- `http://localhost:8091/ctfs.html` -- Cloud CTF directory
- `http://localhost:8091/breach-timeline.html` -- Breach kill chain index (per-breach pages in `breaches/`)
- `http://localhost:8091/threat-research.html` -- Cloud threat research source directory
- `http://localhost:8091/github-actions.html` -- GitHub Actions explainer
- `http://localhost:8091/code-of-conduct.html` -- Community standards
- `http://localhost:8091/privacy.html` -- Privacy policy

### Automated Checks (run by CI on your PR)

These run automatically when you push, but you can run them locally too:

```bash
# Check URLs for safety issues (phishing, suspicious patterns).
# --no-resolve checks each URL as written and finishes in seconds.
python3 tools/check_all_site_urls.py --no-resolve
# Without the flag the script follows every external URL's redirects over the
# network, which takes several minutes. CI does that for you.
python3 tools/check_all_site_urls.py

# Validate a specific resource URL
python3 tools/check_url_safety.py "https://example.com/resource"

# Normalize URLs (strip tracking params, upgrade HTTP, resolve redirects)
# Dry run (preview changes):
python3 tools/normalize_urls.py
# Apply changes:
python3 tools/normalize_urls.py --apply
# CI adds `--cache tools/url_resolution_cache.json` so it only re-resolves new
# URLs. Don't pass --cache locally or commit the cache - it's CI-seeded and
# redirect resolution is IP-dependent.
```

The structural gates below run inside `validate-html.yml` alongside the W3C
validator and **fail** the PR. They are stdlib-only and take about a second each:

```bash
python3 tools/check_csp.py                # nothing the production CSP drops: inline script or style, style= and on*= attributes, unlisted sources
python3 tools/check_svg_dimensions.py     # width/height on every <svg> with a viewBox
python3 tools/check_jsonld.py             # ld+json parses; breadcrumbs end at their page, match the visible trail
python3 tools/check_docs_consistency.py --check   # dates, punctuation, count claims
python3 tools/check_faq_jsonld_parity.py --check  # FAQ and glossary JSON-LD match the page
```

`check_docs_consistency.py --check` fails only on what it can fix itself; run
`--fix` and commit the result. Everything else it finds is reported to the
weekly `documentation-review` tracking issue for a human, and nothing it does
ever deletes a file. See [docs/EDITORIAL_STANDARDS.md](docs/EDITORIAL_STANDARDS.md)
for the standard it enforces.

`check_faq_jsonld_parity.py --check` fails when a FAQPage answer or a glossary
DefinedTerm name or description differs from the visible text it copies, or
when a visible glossary term has no DefinedTerm at all. That copy is what a
search engine shows, and it is generated rather than written: edit the visible
FAQ or the `<dt>`/`<dd>`, run `python3 tools/check_faq_jsonld_parity.py --fix`
(which also adds the DefinedTerm for a new term), and commit the result. Run
it with no flags first to see what `--fix` will change, including any
JSON-LD-only claim it is about to drop.

Three more checks are not pull request gates, but are worth running
locally if you touched what they cover:

```bash
python3 tools/check_news_banners.py    # site-update-deploy.yml: every news source has a banner
python3 tools/sync_counts.py --check   # no workflow runs this; update-counts.yml runs the fixer weekly
python3 tools/check_edge_headers.py    # deploy.yml: the live security headers match rules.tf
```

The last one asserts against the **live site**, not the working tree, so it will
report whatever is deployed right now. That is the point: the Cloudflare ruleset
it checks is pinned with `ignore_changes = [rules]`, so a header edited in Git
can pass `terraform apply` without ever reaching the edge. See the `File
Reference` entry below.

### Linting (run by `lint.yml` on every PR and on push to `main`)

```bash
# One-time install (Homebrew on macOS; Linux: apt or pip equivalents)
brew install actionlint ruff yamllint shellcheck

# Lint GitHub Actions YAML + the inline shell inside each `run:` block
actionlint

# Lint Python (the housekeeping scripts in tools/ and the repo root)
ruff check .
ruff check --fix .   # auto-fix the easy stuff (unused imports, whitespace, etc.)

# Lint every YAML file (config in .yamllint.yml)
yamllint .

# The generated dark-mode block in style.css matches the toggle branch
python3 tools/sync_dark_branch.py --check

# Every secret a workflow names is in the rotation registry
python3 tools/rotate_secrets.py audit --check
```

Configs: `pyproject.toml` (ruff) and `.yamllint.yml` (yamllint). All five commands should exit 0 before opening a PR.

---

## Common Contribution Recipes

### Adding a Resource

The fastest way:

```bash
python3 tools/submit_resource.py
```

This walks you through everything interactively. See [SUBMIT_RESOURCE_README.md](tools/SUBMIT_RESOURCE_README.md) for details.

### Adding a News Source

```bash
python3 tools/submit_news_source.py
```

See [SUBMIT_NEWS_SOURCE_README.md](tools/SUBMIT_NEWS_SOURCE_README.md) for details.

### Fixing a Typo or Content Issue

1. Find the file (e.g., `resources-security-tools.html`)
2. Search for the text you want to fix
3. Edit, preview locally, commit, and push

### Modifying Styles

1. Edit `style.css`
2. Run `python3 update_sri.py`. Every page names the stylesheet's hash, and the browser refuses a file that does not match it, so without this step the local preview is unstyled
3. Check both light and dark mode
4. Check at mobile, tablet, and desktop widths
5. In a pull request, commit only `style.css` (`git add style.css`). The deploy re-stamps the hashes on every page, so leave the restamped pages out

### Updating a Vendored Library (`vendor/`)

Read [vendor/README.md](vendor/README.md) first. Two things there are easy to
undo by accident:

1. **`vendor/goatcounter-count.js` is patched.** Two lines are changed from
   upstream so the analytics beacon stops transmitting the query string
   (`q: location.search` → `q: ''`, and `get_path()` returns `loc.pathname`
   instead of `loc.pathname + loc.search`). Without them, a shared
   `/search.html?q=<term>` URL sends the visitor's search term to
   `csoh.goatcounter.com`, which contradicts what `privacy.html` and `llms.txt`
   promise. Both edits are marked in the source with a `CSOH LOCAL MODIFICATION`
   comment. **Dropping a newer upstream release over the file silently reverts
   them** - re-apply the modifications as part of the same commit.
2. **Re-run the SRI stamper afterward**, or every page will ask for a hash the
   file no longer has and the browser will refuse to execute it:

   ```bash
   python3 update_sri.py
   ```

### Adding a Kill Chain

See [CONTRIBUTING_KILL_CHAINS.md](CONTRIBUTING_KILL_CHAINS.md) for the full process and HTML template.

### Adding a Glossary Term

1. Edit `glossary.html` and locate the right `<h2 id="...">` section.
2. Add a new `<dt>...</dt>` + `<dd>...</dd>` pair inside that section's `<dl class="glossary-list">`.
3. Run the cross-linker:

   ```bash
   python3 tools/crosslink_glossary.py
   ```

   It will give your new `<dt>` an `id="term-..."` slug, hyperlink any existing terms in your new definition, and hyperlink your new term wherever it's mentioned in other definitions. The script is idempotent and safe to re-run.

4. Link the term where other pages mention it. A bare run of `tools/crosslink_pages.py` strips and rebuilds the glossary links on every target page, so do not commit its whole output for one term: keep the pages you meant to change and revert the rest, or import the module and call `crosslink_page()` on those pages. See [tools/CROSSLINK_PAGES_README.md](tools/CROSSLINK_PAGES_README.md).

5. Refresh the "Used on N pages" list under each glossary entry, which is built from the links step 4 wrote:

   ```bash
   python3 tools/sync_glossary_usage.py
   ```

   `validate-html.yml` runs it with `--check`, so a skipped run fails the PR. See the docstring in [tools/sync_glossary_usage.py](tools/sync_glossary_usage.py).

6. Run `python3 tools/sync_counts.py`. It owns the search-bar placeholder, the `<span id="visibleTerms">` count and every other place the glossary states its size, so do not edit those numbers by hand.

See [tools/CROSSLINK_GLOSSARY_README.md](tools/CROSSLINK_GLOSSARY_README.md) for more.

---

## SEO Conventions

The site is search-optimized for cloud-security queries. `tools/run_seo_audit.py` checks the mechanical ones every week (title and description length, canonical, a single `<h1>`, the social card). The rest are checked by review, so follow them when adding pages or editing existing ones. Regressing them silently hurts ranking for "cloud security" terms.

### Page metadata

- **`<title>`**: the pattern is `Topic - Cloud Security Office Hours` (or `Topic - CSOH` on shorter pages). Front-load the topic, keep it between 30 and 65 characters, the range the SEO audit accepts.
- **`<meta name="description">`**: 100 to 165 characters, the range the SEO audit accepts (Google truncates near 155, so put the point first). Front-load "cloud security" + the page's distinct angle. Don't pad.
- **Canonical** - every page must have `<link rel="canonical" href="https://csoh.org/PAGE.html">`.
- **Open Graph / Twitter Card**: set both `og:title`/`og:description` and `twitter:title`/`twitter:description`. The OG description has no length rule, but keep it tight.

### Headings

- **One `<h1>` per page.** Place it inside the hero (`<section class="hero hero--compact">` or `<section class="hero">`). The hero CSS already styles both `h1` and `h2` identically, so use `<h1>`.
- **The `<h1>` must include cloud-security keywords** - e.g. `Cloud Security Resources`, not `Resources`. The page title should match what someone would Google.
- **Do NOT put `<h1>` in the logo.** The logo is `<div class="logo-title">CSOH</div>` (a div, not a heading) - same on every page. Don't change this back to `<h1>`.
- **Subsequent headings** are `<h2>` (section heads), then `<h3>` (subsections). Don't skip levels - TOC blocks (`<div class="toc">`) must use `<h2>`, never `<h3>`, since they sit directly under the page `<h1>`.

### Images

Every `<img>` needs descriptive attributes - search engines and Core Web Vitals both care:

- **`alt`** - descriptive, never `alt="Preview"` or generic placeholders. For card thumbnails generated by `submit_resource.py` / `submit_ctf.py` / `update_news.py`, the alt is derived from the resource name automatically. If you hand-author a card, follow the same pattern: `alt="Resource Name preview"`.
- **`loading="lazy"`** on every below-the-fold image. The only exceptions are hero images (`class="hero-img"`), which should use `loading="eager"` so the LCP isn't deferred.
- **`decoding="async"`** on every image, including hero images.
- **`width` / `height`** attributes on hero images and any image with a known intrinsic size, to prevent CLS. Card preview images carry neither: CSS `aspect-ratio` reserves their box.
- **OG / social-card images** (`og:image`, `twitter:image`) must be the per-page `img/og/<page>.jpg` (1200×630) - never `banner.png` (1200×400, wrong aspect ratio for social cards).

### Adding a new page

When you add a new HTML page, do all of the following - none are automated:

1. Copy an existing page that's structurally similar (e.g., `what-is-cloud-security.html` for an article-style pillar page; `resources-security-tools.html` for a card directory).
2. Write a meta description of 100 to 165 characters, front-loaded with cloud-security keywords.
3. Use a `Topic - Cloud Security Office Hours` title.
4. Set `<link rel="canonical" href="https://csoh.org/yourpage.html">`.
5. Add a `BreadcrumbList` JSON-LD block naming the same pages, in the same order, as the visible `<nav class="breadcrumb-nav">` (`Home > Your Page`, or `Home > Parent > Your Page`). `check_jsonld.py` fails the build when the two differ; the labels may.
6. Add a single keyword-rich `<h1>` in the hero.
7. **Add the page to `sitemap.xml`** (a new `<url>` block). `update_sitemap.py` only refreshes `<lastmod>` for entries already in the sitemap - it does not auto-discover new pages.
8. **Add the page to the nav** (`<ul class="dropdown-menu">` or mega-menu column) through `tools/sync_chrome.py`, never by hand. Every page carries its own copy of the nav, and the script stamps them all from one definition. Pick the right slot:

   - **Learn** (3-column mega-menu):
     - **Foundations** - orientation pages (what-is, shared responsibility, CSPM vs CNAPP, best practices, vendor landscape, glossary, FAQ)
     - **By Cloud** - AWS / Azure / GCP hubs and the AWS-vs-Azure-vs-GCP comparison
     - **The subject** - learning path, how-to hub, IAM, workloads, detection & response, logging & telemetry, working a finding
     - Everything else (workloads, domains, governance, AI, and the dogfooded site-build pages) lives on `topics.html`, reached by the menu's "Browse every topic" row. Site-build pages are under `topics.html#build`, not in the nav.
   - **Resources** (dropdown) - catalog filters, CTFs, reading list, contribute
   - **Threat Intel** (dropdown) - news, threat research, breach kill chains, year in review only. Practice pages (Cloud SOC, detection, IR, pentesting) and CTFs stay on `topics.html` / Resources.
   - **Careers** (3-column mega-menu) - Getting Started / Engineering Roles / Specialist & Field Roles
   - **Community** (4-column mega-menu) - Live / Archive / Session Digests / Connect

   Session-digest pages (`what-practitioners-think-*.html`) are one column under Community ("Session Digests"), with the hub page as `mega-featured`.

   The canonical nav **and** footer are generated by `tools/sync_chrome.py`. Edit `CANON_NAV` / `CANON_FOOTER` there, then run `python3 tools/sync_chrome.py` from the repo root. It regenerates `<nav>` and `<footer>` on every published HTML page (the repo root, `breaches/`, `meetings/`, `portfolio/`, `homelab/`, and `howto/`), handles `../` prefixes for subdirectories, re-applies `aria-current="page"` + active dropdown state per file, and is idempotent. `python3 tools/sync_chrome.py --check` is a gate in `validate-html.yml`, so a hand edit to a nav or footer fails the pull request.
9. **Add the page to `TARGET_PAGES` in `tools/crosslink_pages.py`** so glossary terms get linked on it, or to `DELIBERATELY_UNLINKED` in the same file if it should carry none. `tools/check_crosslink_coverage.py` fails the pull request when a root page is in neither. Then link the new page only: a bare run of the script rewrites every target page, so keep your page and revert the rest, or import the module and call `crosslink_page()` on it.
   Only root-level pages are listed explicitly; `breaches/*.html`, `meetings/*.html` and `howto/*.html` are discovered through `SUBDIR_PATTERNS`. `portfolio/` and `homelab/` are deliberately **not** cross-linked. If you add another subdirectory, decide deliberately and add its glob there.
10. **If your new page has external `card-link` URLs** (resource cards with screenshots), add it to `card_pages()` in `tools/generate_preview.py`, and to the `git add` line of the housekeeping workflow's preview step, so preview images are generated for those URLs after merge.
11. **Add the page to the `PAGES` list in `tools/generate_og_images.py`** with a short title, subtitle, and badge, then run `python3 tools/generate_og_images.py --pages yourpage.html`. This produces a 1200×630 social-card JPG at `img/og/yourpage.jpg` and rewrites the page's `og:image`/`twitter:image` meta tags. Without this step the page falls back to `banner.png` (1200×400, wrong aspect ratio).
12. **Check the page is searchable.** The deploy rebuilds `search-index.json` on every build, so a pull request must not carry a regenerated copy. To check that your page is indexed, run the builder, look, and restore the file:
    ```bash
    python3 tools/build_search_index.py
    git checkout origin/main -- search-index.json
    ```
    Root-level pages are picked up automatically (minus `EXCLUDE_FILES`); `breaches/`, `meetings/`, `howto/`, `portfolio/`, and `homelab/` are indexed page-level via `SUBDIR_TYPES` (`howto/`, `portfolio/`, and `homelab/` use type `guide`, which the search UI labels "Guide"). `portfolio/` and `homelab/` are still deliberately **not** glossary-cross-linked.
13. **Re-sync the site chrome and counts**:
    ```bash
    python3 tools/sync_chrome.py     # nav + header buttons + footer
    python3 tools/sync_counts.py     # numberOfItems, count markers, OG subtitles
    ```
    `sync_chrome.py --check` is a gate in `validate-html.yml`. No workflow runs `sync_counts.py --check`: `update-counts.yml` runs the fixer weekly, so run it yourself when your page adds or removes cards.
14. Add the page to the repo map in `ARCHITECTURE.md`. `tools/check_readme_coverage.py` fails the pull request until the page is named there.
15. Leave SRI stamps to the deploy, which re-stamps every page. Run `python3 update_sri.py` only when your local preview needs it, and keep the restamped pages out of the pull request.
16. **Run the local CI gates** before you push - these all block the PR:
    ```bash
    python3 tools/check_jsonld.py            # JSON-LD parses; breadcrumbs end at their page, match the visible trail
    python3 tools/check_csp.py               # nothing the production CSP drops
    python3 tools/check_svg_dimensions.py    # width/height on every <svg> with a viewBox
    python3 tools/check_all_site_urls.py     # URL safety
    ```
17. **Verify structural SEO**: run `python3 tools/run_seo_audit.py --dry-run` and check the new page doesn't introduce critical issues or warnings. The weekly cron will catch any regression on Monday and open a tracking issue, but local verification on your PR is faster.

### Cross-linking

- Inside the body of educational pages, link to the glossary, CTFs, breach kill chains, and pillar pages with **keyword-rich anchor text** ("cloud security CTF challenges", not "click here").
- The hub-and-spoke pattern matters for SEO: `what-is-cloud-security.html` is the hub; pillar pages, glossary, CTFs, breach kill chains, certifications, and learning path are spokes that link back to the hub. Don't break this when refactoring.

### Scripts that touch HTML are SEO-safe by design

`update_news.py`, `add_meeting.py`, `submit_resource.py`, `submit_ctf.py`, `update_presentations_schema.py`, `crosslink_glossary.py`, and `crosslink_pages.py` all modify *content regions* (cards, meeting entries, schema JSON, glossary `<dd>` blocks, inline term anchors) - they never rewrite `<title>`, `<meta name="description">`, or `<h1>` tags. If you add a new HTML-generating script, follow the same rule: leave page-level SEO metadata alone.

### Scripts must only write when content actually changes

Every script in `tools/` (and `update_sri.py`, `update_news.py` at the repo root) wraps its file writes in a `if content != original_content` check. Two reasons:

1. **Clean git history.** A no-op run produces no diff and no commits.
2. **No empty housekeeping commits.** Each housekeeping step commits whatever its script changed. A script that `open(..., 'w')`s a file unconditionally produces a commit on `main` for every push even when nothing changed. Don't.

If your script needs to be sure it overwrote even an identical file (e.g., to re-run a destructive transformation), do that work explicitly - don't make it the default.

### Tracking SEO performance

Three complementary signals - codebase health, synthetic lab data, real-user truth. All three feed into `seo-audits/SCORECARD.md` (the first two automatically).

#### 1. The codebase scorecard - Internal SEO audit (this repo, auto-cron)

Lives in `seo-audits/SCORECARD.md` (top table). Updated automatically by `.github/workflows/run-seo-audit.yml` every **Monday at 14:15 UTC** (07:15 PT). The workflow runs `tools/run_seo_audit.py` - a deterministic structural checker that mirrors what the `/seo-audit` skill mechanically tests across every indexable HTML page in the repo: canonical, title 30-65 chars, meta description 100-165 chars, og:image ≠ banner.png, full Twitter Card, single H1, robots meta, JSON-LD presence, image alt coverage, `<html lang>`.

Each weekly run:
- Writes a per-day report to `seo-audits/YYYY-MM-DD.md`
- Appends a row to SCORECARD's Internal SEO audit table
- Opens a PR (auto-merged) - the deploy workflows' path filters exclude `seo-audits/`, so SCORECARD-only changes don't trigger a build
- Files a tracking issue if the overall score dropped vs the previous run

Run off-cycle locally with `python3 tools/run_seo_audit.py` (stdlib-only, no deps). See [tools/RUN_SEO_AUDIT_README.md](tools/RUN_SEO_AUDIT_README.md). For qualitative depth (internal-linking strategy, content depth, AI visibility) that the deterministic script can't reason about, invoke `/seo-audit` from Claude Code manually.

What this catches: missing meta tags, broken JSON-LD, generic alt text, heading-hierarchy skips, OG-image regressions, stale `<meta>` content. What it can't see: actual rankings or real-user performance - that's signals #2 and #3 below.

#### 1b. PageSpeed Insights - Synthetic lab scores (this repo, auto-cron)

Lives in the same `seo-audits/SCORECARD.md` (second table). Updated automatically by `.github/workflows/check-pagespeed.yml` every **Monday at 14:00 UTC** (15 min before the Internal audit, so the two SCORECARD updates land as separate PRs). The workflow runs `tools/check_pagespeed.py` which hits Google's PageSpeed Insights v5 API - mobile + desktop in parallel - pulls the 4 category scores (Performance / Accessibility / Best Practices / SEO), lab Core Web Vitals (LCP, CLS, TBT, FCP, Speed Index), and a list of any audit IDs that scored < 100 with their failing DOM nodes.

Requires `PSI_API_KEY` in repo secrets (free key from <https://console.cloud.google.com/apis/credentials> with restriction "PageSpeed Insights API"). Run locally with `export PSI_API_KEY=… && python3 tools/check_pagespeed.py`. See [tools/CHECK_PAGESPEED_README.md](tools/CHECK_PAGESPEED_README.md).

What this catches: synthetic Lighthouse regressions - color-contrast failures, image-alt gaps, render-blocking resources, third-party script issues (CSP violations get surfaced as console errors and dock Best Practices). What it can't see: real-user variance - that's signal #2.

#### 2. Google Search Console (external truth)

<https://search.google.com/search-console> → property `csoh.org` (verified via `google66d489593949bd4c.html` in the repo root).

Four reports to check on a recurring cadence:

| Report | Path | Cadence | What to do |
|---|---|---|---|
| **Performance** | Reports → Performance → Search results | Weekly | Set comparison to "Last 28 days vs previous period." Sort queries by impressions. Pages in positions 5-15 with cloud-security terms = your low-hanging-fruit list for content tweaks. High impressions + low CTR = improve title/meta description. |
| **Pages (Indexing)** | Indexing → Pages | After every deploy | Confirm nothing landed in "Page with redirect" (an edge redirect rule catching a live page) or "Crawled - currently not indexed." Anything in "Excluded by 'noindex' tag" should match what we deliberately noindex (`chat-resources.html`). |
| **Sitemaps** | Indexing → Sitemaps | One-time submit | Submit `https://csoh.org/sitemap.xml` once. After that GSC shows submitted-vs-indexed gap automatically. |
| **Core Web Vitals** | Experience → Core Web Vitals | Monthly | Real Chrome user data (CrUX). LCP < 2.5s, INP < 200ms, CLS < 0.1. This is the data the codebase audit can't see - only real users generate it. |

**Set up GSC email alerts** under Settings → Email preferences. GSC will email you when coverage drops or new errors appear.

After every deploy that touches HTML structure or the redirect rules in `infra/terraform/cloudflare/rules.tf`, spot-check live URLs in the **URL Inspection** tool (top search bar in GSC): paste a URL, click "Request Indexing" if you want Google to re-crawl sooner than its default cadence (~days).

#### When the signals disagree

- **Codebase scorecard says 100, PSI says a category dropped** → something at the live-site layer is being injected or rewritten that the source HTML doesn't reflect. Common culprits: Cloudflare Browser Insights injecting a beacon script (keep it disabled); Cloudflare's "Managed robots.txt" appending `Content-Signal:` directives Lighthouse's parser doesn't recognize.

- **Codebase scorecard says 100, GSC says traffic dropped** → something at the server/CDN/redirect layer is undoing what the HTML claims, for example a stale edge redirect sending visitors away from a page whose HTML carries the right canonical.

Always trust the live-site signals (PSI + GSC) over the codebase scorecard. The codebase scorecard tells you what *should* be true; PSI and GSC tell you what *is* true.

---

## File Reference

| File | What it does | When to edit |
|------|-------------|--------------|
| `style.css` | All site styles | Changing appearance or layout |
| `main.js` | Search, filters, dark mode, card icons, tooltips, code-block copy + highlighting, heading anchors, TOC scroll-spy, back-to-top | Changing site behavior |
| `theme.js` | Render-blocking anti-flash theme stamp in `<head>` | Rarely -- stamped by `tools/add_theme_script.py`, gated in CI |
| `resources-*.html` | Resource cards, one page per category | Adding/editing resources |
| `resources.html` | The category hub: search plus eight generated category cards | Rarely, because its counts are generated |
| `news.html` | News article display | **Don't edit** -- auto-generated |
| `feed.xml` | RSS feed | **Don't edit** -- auto-generated |
| `update_news.py` | News feed aggregation script | Adding/removing RSS sources |
| `tools/normalize_urls.py` | URL normalizer (tracking params, HTTPS upgrade, redirects) | **Don't edit** -- runs in CI |
| `tools/url_resolution_cache.json` | Cached redirect resolutions so the per-push CI run only re-resolves *new* URLs (so the Normalize step does not re-check ~2,650 links every run) | **Don't edit** -- CI-seeded; never commit a local copy (redirect resolution is IP-dependent, so a workstation seed can differ from CI and falsely block deploys) |
| `tools/check_all_site_urls.py` | Site-wide URL safety scanner | Running local safety audits |
| `tools/update_sitemap.py` | Refreshes `<lastmod>` dates in `sitemap.xml` from git history | **Don't edit** -- runs in CI and alongside `update_news.py` |
| `tools/update_presentations_schema.py` | Regenerates `VideoObject` JSON-LD on `presentations.html` | **Don't edit** -- runs in CI on every deploy |
| `tools/sync_recap_videos.py` | Carries each recorded session's link and `VideoObject` from its `presentations.html` card onto its recap in `meetings/` | **Don't edit** -- runs in CI on every deploy; gated by `--check` in `validate-html.yml` |
| `tools/sync_next_session.py` | Stamps the next Friday session's date into the `[data-next-session]` banners and `sessions.html`'s `Event` JSON-LD (`startDate` / `endDate`), from `csoh.ics` | **Don't edit** -- runs as a fixer in the deploy build and in housekeeping; deliberately **not** gated, since the date expires weekly on its own |
| `tools/sync_calendar.py` | Renders the next twelve occurrences from the CSOH Google Calendar's public feed into the cards between the markers on `calendar.html`, scrubbing Zoom join links and dial-in details | Changing the calendar, the horizon, or the private-host list; otherwise **don't edit** -- runs every 6 hours in `update-calendar.yml` |
| `tools/crosslink_glossary.py` | Adds `id="term-..."` to glossary `<dt>`s and hyperlinks every term mention in `<dd>`s | Run after adding/editing glossary entries |
| `tools/crosslink_pages.py` | Hyperlinks first occurrence of each glossary term across all content pages | Run after adding/editing glossary entries (or after adding a new content page) |
| `tools/sync_breach_timeline_index.py` | Renders the card finder (search field, industry buttons and kill chain index by year) between the `breach-index` markers on `breach-timeline.html`, from the page's own breach cards and their "Industries hit" lines, through `tools/card_finder.py` | **Don't edit** the finder -- run after adding or renaming a timeline card or editing its industries line; gated by `--check` in `validate-html.yml` |
| `tools/breach_industries.py` | The industries a kill chain can be tagged with, their synonyms, and the exact markup of a card's "Industries hit" line, which both breach index tools read and validate | Edit to add an industry or synonym; its `--self-test` runs in `validate-html.yml` |
| `tools/register_kill_chain.py` | Writes what follows from the timeline's card order (the timeline ItemList, every breach page's prev/next pager, a sitemap entry for each breach page) and checks that every page in `breaches/` is registered everywhere: card, ItemList, pager, sitemap, preview image, README row, breach-lessons entry and row, a year-in-review link (2021 on), and a published deck | Run `--fix` after adding or reordering a timeline card, then `--check`; gated by `--self-test` and `--check` in `validate-html.yml` |
| `tools/check_card_finder_js.py` | Runs `card-finder.js` in a real browser on a fixture page built by the generators: buttons, synonyms, the skipped label, Escape | Run by hand (needs Playwright) after changing `card-finder.js` or what the generators render into the finder; not in CI |
| `tools/sync_breach_deck_index.py` | Renders the search field, a year-grouped index and one card per published breach deck between the markers on `breach-kill-chain-decks.html`, from `tools/decks/breaches/published.json`, each deck's outline and the order of `breach-timeline.html` | **Don't edit** the list -- run after `build_breach_decks.py --record`; gated by `--check` in `validate-html.yml` |
| `tools/sync_page_finder.py` | Stamps the "Find on this page" field and the `page-finder.js` script tag into the On this page box of every page in its `PAGES` list and above the chain on every `breaches/` page, and takes both out of any other page | **Don't edit** the field -- edit `FINDER` or `PAGES` in the tool and re-run it, then `update_sri.py`; gated by `--check` in `validate-html.yml` |
| `tools/sync_glossary_usage.py` | Writes the "Used on N pages" list under each glossary entry from the glossary links on every page | **Don't edit** the lists -- run after `crosslink_pages.py`, after adding or renaming an entry, or after changing a linking page's heading; gated by `--check` in `validate-html.yml` |
| `glossary.html` | Cloud-security glossary (<!--count:glossary_terms-->331<!--/count--> terms) with live search and cross-linked definitions | Adding/editing terms; run `crosslink_glossary.py` *and* `crosslink_pages.py` after |
| `glossary.js` | Live search/filter for `glossary.html` | Changing search behavior |
| `card-finder.js` | Card finder on `breach-kill-chain-decks.html` and `breach-timeline.html`: reveals the search field and filters the index and the cards; no per-page code | Changing search behavior; the markup it reads is generated by `tools/sync_breach_deck_index.py` |
| `page-finder.js` | "Find on this page" on the long guides and the kill chains: highlights every match, steps between matches, and in a guide narrows the On this page list to the sections holding one; no per-page code | Changing find behavior; the field it reads is stamped by `tools/sync_page_finder.py` |
| `meetings.js` | Filters + auto-detected speaker filter for `meetings.html` | Adding new recurring speakers (`SPEAKERS` list) |
| `sitemap.xml` | XML sitemap for search engines | Add a `<url>` entry by hand for a new page. Never edit `<lastmod>`: housekeeping refreshes it |
| `update_sri.py` | SRI hash generator. The `ASSETS` list is the source of truth: `style.css`, `main.js`, `theme.js`, `chat-resources.js`, `breach-timeline.css`, `meetings.js`, `glossary.js`, `card-finder.js`, `page-finder.js`, `404.js`, `resources-hub.js`, `noscript.css`, `countdown.css`, `countdown.js`, `search.css`, `search-init.js`, `vendor/goatcounter-count.js`. Any new shared asset must be added there or it ships uncached-busted and unhashed | Adding a shared CSS/JS asset; otherwise **don't edit** -- runs in CI |
| `tools/check_edge_headers.py` | Edge security-header drift gate. Parses the header name/value pairs out of the `set_security_headers` rule in `infra/terraform/cloudflare/rules.tf` and asserts each one against what the live site actually returns, failing on anything missing or changed. It exists because that ruleset carries `lifecycle { ignore_changes = [rules] }` (a cloudflare v4 provider workaround), which makes the resource inert: you can tighten the CSP in Git, get a clean `terraform apply`, and ship nothing. Those headers are also the only source of CSP/HSTS for the Azure origin, which cannot set response headers itself | Run it (`python3 tools/check_edge_headers.py`, or `--url <origin>` for one origin) after any edge-header change, since `terraform apply` will not tell you. It is a **CI gate in the `purge-cloudflare` job of `deploy.yml`**, so drift fails the deploy. Delete the whole script once the cloudflare v5 provider upgrade lets `ignore_changes` go |
| `tools/add_meeting.py` | Publishes a meeting recap from a note export: writes `meetings/YYYY-MM-DD.html`, inserts the card on `meetings.html`, rewires the pager links on both chronological neighbors, and updates `sitemap.xml` + `meetings-search-index.json` | Changing recap structure. Note the `scrub_emails()` guard in `clean_text()` (the shared funnel for both the HTML and Markdown parsers): Zoom summaries name people by display name, and some people's display name is their work email address, so any address in recap prose is replaced with "one attendee" (`@csoh.org` is exempt). It **warns and continues** rather than failing, so a publish is never blocked -- read the warning and substitute a first name if one is appropriate |
| `vendor/` | Self-hosted third-party browser libraries (MiniSearch, GoatCounter), SRI-pinned because the CSP is `script-src 'self'`. `goatcounter-count.js` is deliberately patched, not pristine | **Read [vendor/README.md](vendor/README.md) first.** A re-vendor must re-apply the local modifications and re-run `update_sri.py` |
| `nginx.conf` | Nginx server config (Docker deployments) | Server configuration changes |

---

## Troubleshooting

**Server won't start: `Address already in use`**
```bash
# Use a different port
python3 -m http.server 8092
```

**Changes not showing up**
- Hard refresh: Ctrl+Shift+R (Windows/Linux) or Cmd+Shift+R (Mac)
- Or open in an incognito/private window

**Python not found**
- Try `python` instead of `python3`
- Install from [python.org](https://python.org) if needed

**Git push rejected**
- Make sure you're on a feature branch, not `main`
- Pull latest: `git pull origin main` then rebase your branch

---

## Need Help?

- **Contributing guide:** [CONTRIBUTING.md](CONTRIBUTING.md)
- **Resource submissions:** [CONTRIBUTING_RESOURCES.md](CONTRIBUTING_RESOURCES.md)
- **Kill chains:** [CONTRIBUTING_KILL_CHAINS.md](CONTRIBUTING_KILL_CHAINS.md)
- **Mailing list:** [Sign up](https://csoh.kit.com/39feb4f397) to get the Friday Zoom link and bring questions live
