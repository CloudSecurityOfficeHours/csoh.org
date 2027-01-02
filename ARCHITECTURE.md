# How this repository fits together

Start here if you are new to the repository. This page explains the parts, follows one change from an editor to the live site, and lists where everything lives. It assumes you have used a terminal a little and Git hardly at all.

## The short version

csoh.org is a **static site**: every page is a finished `.html` file, and the web server sends that file exactly as it is stored. Nothing is assembled when a visitor asks for a page, and there is no database.

That leaves two jobs, and most of this repository exists to do them:

1. **Keep hundreds of pages consistent.** The same menu, footer and totals have to appear on every page. Python scripts in `tools/` write those shared parts and check them.
2. **Publish the pages safely.** Automation tests each change, copies the files to three cloud providers, and then checks the live site.

## The picture

Read it from the top. Each layer is used by the one below it.

```text
Pages            the .html files at the repo root, plus the page directories:
                 breaches/  breaches/beginner/  meetings/  howto/  portfolio/  homelab/
Shared assets    style.css, main.js, theme.js, a few page scripts, fonts/, vendor/
      |
      |  people edit pages and assets; scripts write the parts that repeat
      v
tools/           generators   write into pages: menu and footer, counts, card ids, search indexes
                 gates        only read; they fail a pull request when something is wrong
                 ingest       bring content in: news, meeting recaps, the calendar
      |
      |  run by
      v
.github/workflows/
                 on a pull request   lint, validate-html, URL safety, mobile layout, link check,
                                     security review, preview build
                 on push to main     deploy (build, publish) and
                                     site-update-deploy (housekeeping commits)
                 on a timer          news, calendar, recaps, resources, counts, audits
                 on a new issue      a Resource Suggestion form becomes a pull request
      |
      |  deploy.yml publishes the same files to
      v
Three origins    AWS S3 + CloudFront  |  Azure Blob static website  |  Google Cloud Run (nginx)
      |
      |  behind
      v
Edge             Cloudflare: TLS, firewall, security headers, redirects, cache, load balancer
      |
      |  the clouds and the edge are declared in
      v
infra/terraform/ aws/  azure/  gcp/  cloudflare/
```

## Ten terms you will meet

| Term | What it means here | Read more |
|---|---|---|
| **Origin** | A server that holds a copy of the site and can answer a request for a page. This site has three: an AWS storage bucket behind CloudFront, an Azure storage container, and a small nginx web server on Google Cloud Run. | [How we deploy](https://csoh.org/cloud-deployment.html) |
| **Edge** | The service a visitor's browser talks to, which sits in front of the origins. Here it is Cloudflare. It holds the certificate, filters bad requests, adds security headers, keeps copies of pages (a cache) and passes each request to one healthy origin. | [Glossary: CDN](https://csoh.org/glossary.html#term-cdn) |
| **CSP** (Content Security Policy) | A response header that tells the browser which scripts, styles and images a page may load. This site allows only files served from its own address, so a script or style written inside a page is ignored by the browser. | [Glossary: CSP](https://csoh.org/glossary.html#term-csp) |
| **SRI** (Subresource Integrity) | A fingerprint of a script or stylesheet, written into the tag that loads it. The browser refuses the file if its content does not match the fingerprint. | [How csoh.org is secured](https://csoh.org/how-csoh-org-is-secured.html) |
| **OIDC** (OpenID Connect) | A way for an automation job to prove which repository and workflow it is, so a cloud provider can give it a credential that lasts minutes. It is why no cloud password or key is stored in this repository. | [Glossary: OIDC](https://csoh.org/glossary.html#term-oidc) |
| **Generator** | A script that writes part of a page from one definition: the menu, a count, a search index. You edit the definition and run the script. You do not edit what it wrote. | [CLAUDE.md, Generated content](CLAUDE.md#generated-content) |
| **Gate** | A check that only reads files, and fails a pull request when it finds a problem. | [DEVELOPMENT.md, Automated Checks](DEVELOPMENT.md#automated-checks-run-by-ci-on-your-pr) |
| **Count marker** | A pair of HTML comments around a number, written `<!--count:breaches-->114<!--/count-->`, so that a script can keep the number true. The comments are invisible on the rendered page. | [tools/SYNC_COUNTS_README.md](tools/SYNC_COUNTS_README.md) |
| **Stamp** | A value a script writes into many pages at once, such as the SRI fingerprint and the `?v=` version on every stylesheet link. | [tools/UPDATE_SRI_README.md](tools/UPDATE_SRI_README.md) |
| **Housekeeping commit** | A commit that automation makes on `main` after a change is merged, to record what the generators produced (new preview images, refreshed sitemap dates). These commits are marked so that they do not start another deploy. | [DEVELOPMENT.md, The deploy pipeline](DEVELOPMENT.md#the-deploy-pipeline-end-to-end) |

Three Git words are used below. A **branch** is a named line of changes. `main` is the branch the live site is built from. A **pull request** is a request to merge your branch into `main`: it is where the checks run and where a maintainer reviews the change.

## What happens to one edit

1. You edit a file on a branch and open a pull request.
2. The gates run on the pull request. `lint.yml` checks the workflows and the Python. `validate-html.yml` checks the pages: valid HTML, nothing the CSP would drop, and every generated part still matching its generator. Other workflows check new links and the mobile layout. A red check names the file and the reason.
3. A maintainer reviews the pull request and merges it into `main`.
4. Several workflows start at the same moment, and two do most of the work. `deploy.yml` re-runs the few gates that decide whether a commit is safe to publish, builds the set of public files from one commit (`tools/stage_site.sh`, which applies `tools/site-publish.filter`), and publishes it to the three origins in parallel. `site-update-deploy.yml`, the housekeeping workflow, runs the generators that need the merged state and commits what they produced.
5. When all three origins have the new files, the deploy clears Cloudflare's cache and checks the live site: the SRI fingerprints, the security headers and `robots.txt` must match what the repository says.
6. Cloudflare sends each visitor to one of the three origins. A change to what gets published is therefore checked against the live site many times, not once, so that every origin answers at least one request ([CLAUDE.md, The three origins](CLAUDE.md#the-three-origins)).

Some content does not start with a person. Scheduled workflows fetch the news and the session calendar, draft the recap of each Friday session and propose new resources for the catalog, and open pull requests of their own. A Resource Suggestion form that a visitor submits becomes a pull request the same way. [DEVELOPMENT.md, Workflows at a Glance](DEVELOPMENT.md#workflows-at-a-glance) lists every workflow and when it runs.

## Reading order for a learner

1. [Git and version control](https://csoh.org/version-control.html), taught through this repository.
2. [How we use GitHub Actions](https://csoh.org/github-actions.html), then the workflow files in `.github/workflows/`. Each is commented line by line.
3. [How we deploy across AWS, Google Cloud and Azure](https://csoh.org/cloud-deployment.html): the three origins and the edge.
4. [How we use Terraform](https://csoh.org/terraform.html), then the files in `infra/terraform/`, which are commented the same way.
5. [How csoh.org is secured](https://csoh.org/how-csoh-org-is-secured.html), then [SECURITY.md](SECURITY.md).
6. [CLAUDE.md](CLAUDE.md): the rules that fail without an error message, each with its reason and a command that checks it.

To change something, go to [DEVELOPMENT.md](DEVELOPMENT.md). To suggest content, go to [CONTRIBUTING.md](CONTRIBUTING.md).

## Repo map

This is the short catalogue of the repository. [README.md](README.md#-project-structure) holds the same files as a tree with a line on each, and `tools/check_readme_coverage.py` fails a pull request if a root page or a page directory is missing from either. What each page covers is described in [README.md](README.md#-website-pages), so it is not repeated here.

### Pages at the repo root

- **Entry points:** `index.html`, `search.html`, `403.html`, `404.html`
- **Foundations:** `what-is-cloud-security.html`, `shared-responsibility-model.html`, `cloud-security-best-practices.html`, `cloud-security-for-solo-builders.html`, `vendor-landscape.html`, `glossary.html`, `topics.html`, `faq.html`
- **Tool-category comparisons:** `cspm-vs-cnapp.html`, `cspm-vs-cwpp.html`, `cnapp-vs-xdr.html`, `cnapp-to-ai-app.html`
- **Platform topics:** `containers.html`, `kubernetes.html`, `serverless.html`, `service-mesh-security.html`, `ci-cd.html`, `software-supply-chain.html`, `landing-zones.html`
- **Security domains:** `iam.html`, `cloud-logging.html`, `working-a-finding.html`, `non-human-identity.html`, `human-risk.html`, `zero-trust.html`, `network-security.html`, `data-security.html`, `vulnerability-management.html`, `api-security.html`, `saas-security.html`, `backup-dr.html`, `threat-modeling.html`
- **Detection, response and offense:** `cloud-soc.html`, `detection-engineering.html`, `incident-response.html`, `cloud-pentesting.html`, `threat-research.html`, `ctfs.html`
- **Breach kill chains:** `breach-timeline.html` (the index), `breach-lessons.html`, `breach-kill-chain-index.html` (by platform, actor and technique), `breach-kill-chain-data.html` (the kill chains as a JSON file), `breach-kill-chain-decks.html`, `cloud-breach-year-in-review.html`, `cloud-breach-year-in-review-2021-2022.html`, `cloud-breach-year-in-review-2023.html`, `cloud-breach-year-in-review-2024.html`, `cloud-breach-year-in-review-2025.html`, `cloud-breach-year-in-review-2026.html`, `kevin-mitnick.html`
- **Governance and AI:** `grc.html`, `compliance-frameworks.html`, `cloud-security-metrics.html`, `ai-learning.html`, `ai-ml-security.html`, `mcp-security.html`
- **Per-cloud hubs:** `aws-security.html`, `azure-security.html`, `gcp-security.html`, `cloud-security-comparison.html`
- **Careers:** `cloud-security-careers.html`, `learning-path.html`, `breaking-into-cloud-security.html`, `what-breaking-into-cloud-security-really-takes.html`, `cloud-security-degree-programs.html`, `cloud-security-certifications.html`, `cloud-security-home-lab.html`, `cloud-security-how-to.html`, `cloud-security-interview-questions.html`, `cloud-security-resume-guide.html`, `cloud-security-reading-list.html`, `cloud-security-portfolio-projects.html`
- **Certification study guides:** `study-guide-ccsk.html`, `study-guide-ccsp.html`, `study-guide-aws-security-specialty.html`, `study-guide-azure-security-engineer.html`, `study-guide-google-cloud-security-engineer.html`, `study-guide-cks.html`
- **Career roles:** `cloud-security-engineer.html`, `cloud-security-architect.html`, `cloud-security-platform-engineer.html`, `cloud-security-appsec-engineer.html`, `cloud-security-cnapp-analyst.html`, `cloud-security-iam-architect.html`, `cloud-security-soc-analyst.html`, `cloud-security-detection-engineer.html`, `cloud-security-incident-responder.html`, `cloud-security-penetration-tester.html`, `cloud-security-grc-engineer.html`, `cloud-security-ai-security-engineer.html`, `cloud-security-leader.html`, `cloud-security-sales-engineer.html`, `cloud-security-customer-success-engineer.html`
- **Community:** `sessions.html`, `calendar.html`, `countdown.html`, `speakers.html`, `present.html`, `community.html`, `mentorship.html`, `conferences.html`, `presentations.html`, `meetings.html` (the recap index), `chat-resources.html`
- **Session digests:** `what-practitioners-think.html` (the hub), `what-practitioners-think-about-ai-security.html`, `what-practitioners-think-about-security-regulation.html`, `what-practitioners-think-about-supply-chain-security.html`, `what-practitioners-think-about-vulnerability-management.html`, `what-practitioners-think-about-security-conferences.html`, `what-practitioners-think-about-human-risk.html`, `what-practitioners-think-about-identity.html`
- **Resources and news:** `resources.html` (a generated hub with no cards of its own), `resources-ctf-challenges.html`, `resources-labs-training.html`, `resources-security-tools.html`, `resources-certifications.html`, `resources-ai-security.html`, `resources-job-search.html`, `resources-newsletters.html`, `resources-github-projects.html`, `news.html` (regenerated every few hours), `news-archive.html` (its older headlines, by month), `whats-new.html` (new pages on this site), `rss.html`
- **Behind the scenes:** `cloud-deployment.html`, `github-actions.html`, `terraform.html`, `version-control.html`, `how-csoh-org-is-secured.html`, `contribute.html`, `contribute-resources.html`
- **About and policy:** `about.html`, `about-shawn-nunley.html`, `code-of-conduct.html`, `privacy.html`, `security-policy.html`, `how-we-research.html` (where facts come from and how to report an error), `accessibility.html`, `google66d489593949bd4c.html` (a Search Console ownership token, not content)

### Page directories

| Directory | What it holds |
|---|---|
| `breaches/` | <!--count:breaches-->114<!--/count--> kill chain pages, one per incident. `breach-timeline.html` is their index. |
| `breaches/beginner/` | Beginner versions of the kill chains, one per chain, under the same filename as the chain. Each retells the incident in plain language with diagrams and links to and from its chain through the reading-level switch. |
| `meetings/` | <!--count:meetings-->128<!--/count--> recap pages, one per Friday session, written by `tools/add_meeting.py`. `meetings.html` is their index. A recap still in its pull request also has a source file, `meetings/src/YYYY-MM-DD.md`, which is where it is edited: `tools/rebuild_recaps.py` renders the page and everything generated from it. Markdown is not published. |
| `howto/` | <!--count:howto_guides-->29<!--/count--> how-to guides. `cloud-security-how-to.html` is their hub. |
| `portfolio/` | Step-by-step portfolio project walk-throughs. `cloud-security-portfolio-projects.html` is their hub. |
| `homelab/` | Command-line home lab walk-throughs. `cloud-security-home-lab.html` is the overview. |

### Shared assets

| Path | What it is |
|---|---|
| `style.css` | The site's main stylesheet, light and dark. Its system dark-mode block is generated by `tools/sync_dark_branch.py`. |
| `main.js`, `theme.js` | Shared behaviour (search, filters, tooltips, code-block buttons), and the small script every page loads first, which applies a stored theme and honours Do Not Track and Global Privacy Control. |
| `chat-resources.js`, `meetings.js`, `glossary.js`, `card-finder.js`, `page-finder.js`, `resources-hub.js`, `search-init.js`, `404.js`, `countdown.js` | Scripts used by one page or one family of pages. |
| `search.css`, `breach-timeline.css`, `countdown.css`, `noscript.css` | Page-specific styles. `noscript.css` is loaded only when JavaScript is off. |
| `slides/` | Each breach, beginner and topic deck's PDF with speaker notes, built by `tools/build_deck_notes.py`. The slides-only PDF is Google's own export and is not stored here. |
| `fonts/`, `vendor/` | Self-hosted fonts and third-party scripts. Each has a README. `vendor/goatcounter-count.js` carries local changes, so read `vendor/README.md` before replacing it. |
| `img/`, `chat-screenshots/`, `email-screenshots/` | Images. `img/og/` holds social cards, `img/previews/` resource previews, `img/thumbs/` card tiles, `img/news-banners/` news source banners. |
| `favicon.png`, `banner.png`, `banner.webp`, `apple-touch-icon.png`, `apple-touch-icon-precomposed.png` | The images kept at the repo root. |

Every shared script and stylesheet must be listed in `ASSETS` in `update_sri.py` and in the path filters of `deploy.yml` and `site-update-deploy.yml` ([CLAUDE.md, Registering a new asset](CLAUDE.md#registering-a-new-asset)).

### Feeds and machine-readable files

| Path | What it is |
|---|---|
| `feed.xml`, `recaps.xml`, `whats-new.xml` | The news feed (written by `update_news.py`), the recap feed (written by `tools/generate_recaps_rss.py`) and the feed of new pages on this site (written by `tools/sync_whats_new.py`). |
| `sitemap.xml`, `robots.txt`, `llms.txt`, `humans.txt`, `manifest.json` | Files for crawlers, language models and browsers. |
| `search-index.json`, `meetings-search-index.json`, `resources-index.json` | Generated search indexes. The deploy rebuilds them, so do not edit them. |
| `glossary-usage.json` | The glossary's "Used on N pages" lists, written by `tools/sync_glossary_usage.py`. Commit it with `glossary.html`. |
| `kill-chains.json`, `kill-chains.schema.json` | Every kill chain as data, for download, and the JSON Schema it follows. `tools/build_kill_chain_json.py` writes the first from the breach pages; commit it with the page that changed. The schema is written by hand. |
| `search-synonyms.json`, `preview-mapping.json` | Inputs: acronym expansions for search, and which preview image belongs to which resource URL. |
| `csoh.ics`, `security.txt`, `.well-known/` | The recurring session as a calendar file, and the security contact at its two standard addresses. |

### Tools, automation and configuration

| Path | What it is |
|---|---|
| `tools/` | The Python scripts. [tools/README.md](tools/README.md) lists every one. `tools/decks/` holds the slide deck outlines. `tools/og/` holds the HTML templates the social-card and thumbnail generators render; they are never served. `tools/site_editor/` holds the local site editor that `edit_site.py` starts ([guide](tools/EDIT_SITE_README.md)). |
| `update_news.py`, `update_sri.py` | Two scripts kept at the repo root: the news aggregator and the SRI stamper. |
| `.github/workflows/` | <!--count:workflows-->25<!--/count--> GitHub Actions workflows, each commented line by line, and [the QA pipeline guide](.github/workflows/QA_PIPELINE_README.md). |
| `.github/actions/sticky-issue/` | A composite action, which is a bundle of steps that several workflows share. This one keeps a single labeled tracking issue for a recurring report: it opens the issue, updates it in place and closes it when the report is clean. The staleness checkers, the scheduled link check and the `watch-startup` job use it. |
| `.github/ISSUE_TEMPLATE/`, `.github/PULL_REQUEST_TEMPLATE.md`, `.github/dependabot.yml`, `.github/CODEOWNERS` | Issue forms, the pull request template, dependency updates and review ownership. |
| `Dockerfile`, `docker-compose.yml`, `nginx.conf`, `nginx-security-headers.conf`, `.dockerignore` | The Google Cloud origin: an nginx container. `docker compose up --build` runs the same container on your machine. |
| `infra/` | Terraform for AWS, Azure, Google Cloud and Cloudflare, with [infra/README.md](infra/README.md) and the runbooks beside it. |
| `tools/site-publish.filter`, `tools/stage_site.sh` | The one definition of which files are public, and the script that applies it. Its output, `dist/`, is not committed. |
| `.lychee.toml`, `.yamllint.yml`, `pyproject.toml`, `.trivyignore.yaml`, `.editorconfig`, `.gitignore` | Settings for the link checker, the linters, the container scanner, editors and Git. |
| `seo-audits/` | Dated SEO audit reports and their scorecard, written by the weekly audit workflows `run-seo-audit.yml` and `check-pagespeed.yml`. Not published. |

### Documents

| Document | What it owns |
|---|---|
| [README.md](README.md) | What the project is, where to go next, and the guide to the site: the featured guides, a description of each page, the breach kill chain table, and the site's features and SEO. Then the developer reference: the project tree, the tool tables, the content recipes and the automation walk-through. |
| ARCHITECTURE.md | This page: how the parts fit, and the repo map. |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Running the site locally, changing a page or a shared asset, adding a page, the workflows, the deploy pipeline. |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Choosing a way to contribute, and the pull request basics. |
| [CONTRIBUTING_RESOURCES.md](CONTRIBUTING_RESOURCES.md), [CONTRIBUTING_CTFS.md](CONTRIBUTING_CTFS.md), [CONTRIBUTING_KILL_CHAINS.md](CONTRIBUTING_KILL_CHAINS.md) | Adding a resource, a CTF, or a breach kill chain. |
| [CLAUDE.md](CLAUDE.md) | The rules that fail silently, with reasons and checks. Written for coding agents and useful to any maintainer. [AGENTS.md](AGENTS.md) points to it. |
| [docs/EDITORIAL_STANDARDS.md](docs/EDITORIAL_STANDARDS.md), [docs/agent-lessons.md](docs/agent-lessons.md), [docs/weekly-seo-review.md](docs/weekly-seo-review.md) | The writing standard, working rules for agent sessions, and the weekly SEO review procedure. |
| `docs/superpowers/` | Dated design specs (`specs/`) and implementation plans (`plans/`) written before larger changes, such as the slide decks and the site editor. |
| [SECURITY.md](SECURITY.md) | The security model, and how to report a vulnerability. |
| [tools/README.md](tools/README.md) and the `tools/*_README.md` files | What each script does and how to run it. |
| [infra/README.md](infra/README.md) | The cloud infrastructure, its cost and its runbooks. |
| [RSS_FEED_README.md](RSS_FEED_README.md) | How to subscribe to the feeds. |
| [LICENSE](LICENSE) | The three licenses: code, editorial content, slide decks. |
