# Security documentation for csoh.org

This document describes how [csoh.org](https://csoh.org), a static website for the Cloud Security Office Hours community, is secured, and how to report a problem with it.

---

## Reporting a vulnerability

Email **admin@csoh.org**. Please do not put the details in a public issue or raise them in a public session. If email is not an option, ask an organizer for a private channel.

Send what you found, where it is (a URL, a file or a workflow), how to reproduce it, and what you think the impact is. A proof of concept or a screenshot helps.

The terms are on the policy page, [security-policy.html](https://csoh.org/security-policy.html): the scope, what we ask of researchers, what we commit to in return, and the response times we aim for. The machine-readable contact is [/.well-known/security.txt](https://csoh.org/.well-known/security.txt) (the RFC 9116 location), with an identical copy at `/security.txt`.

GitHub's private vulnerability reporting is not enabled on this repository, so email is the private channel.

---

## Architecture

csoh.org is a **pure static site** - no server-side code, no database, no user accounts, no cookies, no sessions. This eliminates entire classes of vulnerabilities (SQL injection, RCE, auth bypass, session hijacking, CSRF).

**Hosting is multi-cloud: the same static site is served active/active from three origins** - AWS (private S3 + CloudFront), GCP (Cloud Run), and Azure (Blob static website) - behind a single **Cloudflare** edge that terminates TLS (Full strict to every origin), caches, runs the WAF and security headers, applies legacy redirects, and load-balances across the origins with health-check failover. GitHub Actions builds the site from one commit and publishes to all three via **keyless OIDC** (GCP Workload Identity Federation, an AWS IAM role, an Azure Entra federated credential) - no long-lived key for any of the three is stored. The one credential the deploy does store is a Cloudflare token that can only purge the cache. The full architecture, cost, and cutover runbook are in [infra/README.md](infra/README.md); the layer-by-layer security walkthrough is the public [cloud-deployment.html](cloud-deployment.html).

---

## HTTP Security Headers

All responses from csoh.org include these security headers. They are declared in
**three** places, and all three have to stay in step by hand. CI asserts all
three against production, once a deploy has published (see
[Edge header drift is a CI gate](#edge-header-drift-is-a-ci-gate)):

| Where | Covers | File | Asserted by CI |
|-------|--------|------|----------------|
| Cloudflare edge ruleset (`csoh-security-headers`) | every response, whichever origin served it | [`infra/terraform/cloudflare/rules.tf`](infra/terraform/cloudflare/rules.tf) | yes, against the apex |
| GCP origin (nginx on Cloud Run) | responses served by that origin directly | [`nginx-security-headers.conf`](nginx-security-headers.conf), `include`d into every `location` block of `nginx.conf` | yes, against the Cloud Run hostname |
| AWS origin (CloudFront response headers policy) | responses served by that distribution directly | [`infra/terraform/aws/cloudfront.tf`](infra/terraform/aws/cloudfront.tf) | yes, against the CloudFront hostname |

The origin-level copies are not redundancy for its own sake. Each origin
hostname is reachable on its own (CloudFront's `*.cloudfront.net` name is
public), so an origin without its own headers is a fully functional, header-free
mirror of the site for anyone who finds it, and it has no defense of its own if
the edge is misconfigured.

**Azure Blob static websites cannot emit custom response headers at all**, so
that origin has no independent copy and depends entirely on the edge. That is a
known, accepted gap rather than an oversight.

The header values themselves:

| Header | Value | Purpose |
|--------|-------|---------|
| `Strict-Transport-Security` | `max-age=31536000; includeSubDomains; preload` | Forces HTTPS for 1 year, includes subdomains, eligible for browser preload lists |
| `X-Content-Type-Options` | `nosniff` | Prevents MIME-type sniffing attacks |
| `X-Frame-Options` | `DENY` | Blocks clickjacking by preventing iframe embedding |
| `Content-Security-Policy` | See below | Restricts what the browser can load |
| `Referrer-Policy` | `strict-origin-when-cross-origin` | Limits referrer data sent to external sites |
| `Permissions-Policy` | `camera=(), microphone=(), geolocation=(), payment=(), usb=(), magnetometer=(), gyroscope=(), accelerometer=()` | Disables all browser APIs we don't use |

No response carries `X-Powered-By`. `Server` reads `cloudflare` at the edge, and
`server_tokens off` hides nginx's version on the GCP origin. Nothing strips the
headers each provider adds to its own responses (`x-amz-*`, `x-ms-*`, `via`), so
a response does show which cloud served it.

### Content Security Policy (CSP)

```
default-src 'self';
script-src 'self';
style-src 'self';
img-src 'self' https://csoh.org https://img.youtube.com https://i.ytimg.com https://csoh.goatcounter.com data:;
font-src 'self';
connect-src 'self' https://csoh.goatcounter.com;
frame-src https://www.youtube.com https://web.archive.org https://docs.google.com https://drive.google.com;
frame-ancestors 'none';
base-uri 'self';
form-action 'self';
object-src 'none'
```

Key points:
- **No `unsafe-inline` or `unsafe-eval`** in `script-src` - inline scripts and `eval()` are blocked
- **No wildcards** - every external domain is explicitly listed (`docs.google.com`/`drive.google.com` are present only to allow the embedded slide decks on `presentations.html` and many other pages)
- **`frame-ancestors 'none'`** - supersedes `X-Frame-Options` for modern browsers
- **`object-src 'none'`** - blocks Flash, Java applets, and other plugin content
- `csoh.goatcounter.com` is allowed in `img-src` + `connect-src` for cookieless, privacy-friendly analytics; the loader is self-hosted at `/vendor/goatcounter-count.js`, so `script-src` stays `'self'`
- The CSP string is byte-identical in all three sources listed above (`rules.tf`, `nginx-security-headers.conf`, `cloudfront.tf`). Drift between the repo and the live edge is a CI failure, not a silent regression - see [Edge header drift is a CI gate](#edge-header-drift-is-a-ci-gate)
- [`tools/check_csp.py`](tools/check_csp.py) reads the policy from `nginx-security-headers.conf` and fails CI on anything in a page that the policy would block: an inline script or style, a `style` attribute, an `on*` handler, a `javascript:` URL, or a source the policy does not list. localhost sends no CSP, so without the gate such a page looks right in every local preview and breaks only in production

In addition to CSP, the following cross-origin headers are set:

- `Cross-Origin-Opener-Policy: same-origin` - only same-origin windows can hold a reference to ours; defends against cross-origin info leaks via `window.opener` and Spectre-class side channels.
- `Cross-Origin-Resource-Policy: same-origin` - resources from this origin can only be loaded by same-origin contexts; stops arbitrary sites from embedding our images/scripts/etc.

### Edge header drift is a CI gate

The `csoh-security-headers` ruleset in `rules.tf` carries
`lifecycle { ignore_changes = [rules] }`, a deliberate workaround for the
cloudflare v4 provider, which expects a rule's header blocks sorted
alphabetically by name. Ours are in a different order, so without it every plan
would show a diff. **Know what that workaround costs:** `rules` is the
only meaningful attribute of a `cloudflare_ruleset`, so ignoring it leaves the
resource inert after creation. You can tighten the CSP in Git, run
`terraform apply`, get a clean plan, and ship nothing - while the diff, the
commit, and any reviewer all believe the change went live.

Terraform cannot police that, so CI asserts it from the outside.
[`tools/check_edge_headers.py`](tools/check_edge_headers.py) parses the eight
header name/value pairs out of `rules.tf` and compares them against what the
live site actually returns:

```bash
python3 tools/check_edge_headers.py                       # 40 samples of https://csoh.org/
python3 tools/check_edge_headers.py --url <origin> --samples 1   # one origin directly
```

**It samples, and the sampling is the point.** The apex is a load balancer over
three origins, and AWS and GCP set these headers themselves - so a response
from either looks correct *even if the Cloudflare ruleset were deleted
outright*. Only an Azure-served response actually exercises the edge, because
Azure Blob cannot emit custom headers at all. A single request has no say in
which origin answers, so the checker makes 40 cache-busted requests by default
(`--samples`, each with a unique query string so a cached response cannot
re-confirm whichever origin replied first), prints which origins it reached,
and warns when it never reached Azure, because such a run did not test what it
claims to. The default comes from observed behaviour: the load balancer steers
requests in bursts, not evenly, so a run of 25 samples can miss Azure
entirely. Use `--samples 1` only when pointing at a single origin hostname,
where there is nothing to sample.

**CI runs it in three steps.** Against the apex with the default 40 samples,
which asserts the edge ruleset. Against the CloudFront hostname with
`--samples 1`, which asserts that origin's own response-headers policy. And
against the Cloud Run hostname with `--samples 1`, once for each kind of
`location` in `nginx.conf`, which asserts `nginx-security-headers.conf` as the
image serves it. All three take their expected values from `rules.tf`, and no
step compares the three files with each other (see invariant 6 below). A run
against the apex that happens to sample only AWS and GCP responses tells you the
origins are healthy, not that the edge is.

The `purge-cloudflare` job in `deploy.yml` runs all three after the SRI
verification and **fails the deploy on any drift**: a forgotten apply, a
dashboard edit, or someone with the Cloudflare API token weakening a header.
That job's `actions/checkout` (with `persist-credentials: false`) exists only
to fetch the checkers.

When the cloudflare v5 provider upgrade lets `ignore_changes` go away and
Terraform manages the ruleset for real again, the step against the apex can go.
Keep the script and the two origin steps: nothing else compares what the
CloudFront and Cloud Run origins serve with `rules.tf`.

---

## What is published, and what is refused

One file decides what is public on all three origins:
[`tools/site-publish.filter`](tools/site-publish.filter).
[`tools/stage_site.sh`](tools/stage_site.sh) copies the repository through it
into a staging directory. That directory is uploaded as it is to the S3 and
Azure origins, and the first stage of the [`Dockerfile`](Dockerfile) runs the
same script to fill the nginx image for GCP. A file the filter drops exists on
no origin.

The filter is a **deny-list**: anything no rule names is published. A new kind
of internal file needs a rule there before it is committed. `infra/` is
published on purpose (the Terraform is teaching material), so the filter and
nginx both refuse Terraform state and variable files by name.

Anyone can read whatever we upload to the object-storage origins, so on AWS and
Azure the control is "never stage it". The GCP origin has a second lock: `nginx.conf`
refuses the same kinds of file at request time, in case the filter is ever
loosened by mistake. On a correct build these rules match no file in the image.
`tools/check_nginx_lock.py` checks that nginx refuses everything the filter
drops. It needs Docker and is run by hand after either file changes.

| `nginx.conf` rule | Status | What it refuses |
|-------------------|--------|-----------------|
| `location ~ /\.` | 403 | Any dotted path: `.git/`, `.env`, `.claude/` |
| `location ~* \.(py\|pyc\|pyo\|md\|sh\|bak\|config\|dist\|fla\|inc\|ini\|log\|psd\|sql\|swp\|swo\|pem\|key\|crt)$` | 403 | Scripts, docs, backups, configs, key material |
| `location ~* \.(tfvars\|tfstate)` | 403 | Terraform variable and state files |
| `location ~* -report\.txt$` | 403 | The reports the URL tools write into the repo root |
| `location ~ /__pycache__/` | 403 | Python's bytecode folders, at any depth |
| `location ^~ /tools/`, `^~ /seo-audits/`, `^~ /dist/` | 403 | Whole directories at the repo root: internal tooling, audit reports, build output |
| `location = /Dockerfile`, and the same for `/docker-compose.yml`, `/nginx.conf`, `/nginx-security-headers.conf`, `/pyproject.toml`, `/LICENSE`, `/preview-check.txt` and `/normalize-output.txt` | 403 | Single files at the repo root: container and server config, the Python project file, the licence text and two tool outputs |
| `location ~* \.json$` | 403 | Every JSON file not allowlisted below |
| `location ~ /$` | 404 | Directory URLs other than `/`, so this origin answers like the other two |

A request for one of these files therefore gets a 404 from the object-storage
origins, where the file does not exist, and a 403 from the GCP origin, where the
rule matches before nginx looks for the file. Mixed 403 and 404 answers for the
same path are expected.

**Exception: `/.well-known/`.** This is a dotted path, so the hidden-file rule
would 403 it along with `.git` and `.env`. `nginx.conf` carves it out with a
`location ^~ /.well-known/` block; the `^~` modifier makes nginx stop at that
prefix match and never evaluate the regex denies. `tools/site-publish.filter`
has the matching `+ /.well-known/` allow, placed above its `- .*` catch-all, so
the directory is staged for every origin. Both are scoped to `/.well-known/`
alone: every other dotted path is still refused, and the directory URL itself
is not a page.

This matters because `/security.txt` names `https://csoh.org/.well-known/security.txt`
in its `Canonical:` field, and RFC 9116 tooling follows that URL; a 403 there
fails validation. The MTA-STS policy file lives in the same directory.

**Exceptions: the JSON files below** are allowlisted because the site needs to fetch them, or offers them as downloads:
- `preview-mapping.json`, resource preview thumbnails (`main.js`)
- `manifest.json`, PWA "Add to Home Screen" metadata
- `meetings-search-index.json`, the meetings.html full-text search index (`meetings.js`)
- `search-index.json`, the site-wide search index, lazy-loaded by `search-init.js`
- `glossary-usage.json`, the glossary's "Used on N pages" lists (`glossary.js`)
- `resources-index.json`, the resources hub's search index and `#card-` link forwarding (`resources-hub.js`)
- `kill-chains.json`, every breach kill chain as data. No page script reads it: it is a download, linked from breach-kill-chain-data.html
- `kill-chains.schema.json`, the JSON Schema that file follows, linked from the same page

Both lists have to name a file. If the filter does not, the file is never
staged; if `nginx.conf` does not, the GCP origin refuses it.

Directory listing is off (`autoindex off`), and no origin serves a directory
index other than the site root.

---

## Subresource Integrity (SRI)

All first-party CSS and JavaScript files include SRI hashes:

```html
<link rel="stylesheet" href="/style.css?v=50dcc027"
    integrity="sha384-vK2hvLkL0HnH9vJgt/...">
<script src="/main.js?v=a1b2c3d4"
    integrity="sha384-xyz123..."></script>
```

The `update_sri.py` script:
1. Calculates SHA-384 hashes for every asset in its `ASSETS` list - currently `style.css`, `main.js`, `theme.js`, `chat-resources.js`, `breach-timeline.css`, `meetings.js`, `glossary.js`, `card-finder.js`, `page-finder.js`, `404.js`, `resources-hub.js`, `noscript.css`, `countdown.css`, `countdown.js`, `search.css`, `search-init.js`, and the vendored `vendor/goatcounter-count.js`. Any new shared asset must be added to that list or it ships with neither an integrity hash nor a cache-bust key. **`vendor/minisearch-7.1.2.min.js` is deliberately not on the list**: it is a pinned, never-edited upstream release, so its hash is stable and is written directly into `search.html` with a comment saying so. If you ever bump that pin, the hash is yours to update by hand - `update_sri.py` will not notice
2. Updates the `integrity` attribute in all HTML files
3. Adds cache-busting `?v=` parameters derived from the hash
4. Runs automatically in CI - `site-update-deploy.yml` stamps the repo, and `deploy.yml` re-stamps the build output before staging, so the published artifact is self-consistent even if a commit landed with stale hashes

SRI catches an asset that differs from what the page declares: a stale cache, a partial publish, one tampered file. It does not help against someone who can also rewrite the HTML, because the integrity values live in pages served by the same origins.

**The vendored files are not all pristine upstream copies.**
`vendor/goatcounter-count.js` carries local modifications, each marked in the
source with a `CSOH LOCAL MODIFICATION` comment.
[`vendor/README.md`](vendor/README.md) documents both vendored libraries, their
licenses, and those edits. Re-vendoring a newer upstream release overwrites them
silently, which in the GoatCounter case would quietly resume sending data
`privacy.html` promises we do not collect. Re-apply the modifications and re-run
`python3 update_sri.py` after any re-vendor.

---

## JavaScript Security

**XSS Prevention:**
- User input (search queries, URL parameters) is HTML-escaped before it is written into a page: `sanitize()` in `main.js`, `escapeHtml()` in `search-init.js` and `esc()` in `resources-hub.js`
- No `eval()`, no `document.write()`, no `Function()` constructors
- `innerHTML` is only used with sanitized or non-user-controlled content

**External Link Protection:**
- All `target="_blank"` links automatically receive `rel="noopener noreferrer"` via JavaScript enforcement on page load
- This prevents reverse tabnapping attacks

**No Remotely-Loaded JavaScript:**
- **No script is fetched from a third-party host.** Every `<script>` on the site points at `csoh.org`, so `script-src` stays `'self'` and a CDN compromise is not an attack path. There are no tracking pixels and no remote libraries
- **Two of those scripts are third-party *code*, vendored and served first-party**, and the distinction matters when you audit supply chain rather than network origin: [`vendor/goatcounter-count.js`](vendor/goatcounter-count.js) (the GoatCounter loader, on every page) and [`vendor/minisearch-7.1.2.min.js`](vendor/minisearch-7.1.2.min.js) (MiniSearch, on `/search.html` only). Both carry an SRI `integrity` attribute, so a tampered copy is refused by the browser even though it is served from our own origin. MiniSearch is pinned to an exact version and hand-stamped in `search.html` rather than managed by `update_sri.py` - the file is static and never regenerated, so its hash does not move
- **Analytics: the script is ours, the service is not.** The loader is self-hosted, but it beacons to `csoh.goatcounter.com`, which is where the counting actually happens - that is why `csoh.goatcounter.com` appears in `img-src` and `connect-src` in the CSP. GoatCounter is cookieless, stores no IP address, and does no cross-site tracking, but it is still a third party receiving a request per pageview
- **What the beacon carries, precisely:** page path, `Referer`, page title, an event flag, screen width, and a bot flag; the receiving end additionally sees the `User-Agent`, from which GoatCounter derives browser and OS. Not "page path only"
- **The query string is stripped from what the beacon sends.** Upstream GoatCounter transmits `location.search` twice, as a dedicated `q` field and appended to the `p` (path) field, and it sends `document.referrer` in full, which on a same-site navigation carries the previous page's query string. On this site that would leak visitor search terms, because `/search.html?q=<term>` is a deep-linkable URL (`search-init.js` reads `params.get('q')`). All three are patched locally (`q: ''`, `get_path` returns `loc.pathname` alone, and the referrer is sent without its query string or fragment), so no search term leaves the browser. See [`vendor/README.md`](vendor/README.md)

**No Cookies or Tracking:**
- The site sets no cookies of any kind
- The only `localStorage` key the site writes is `theme`, the dark mode preference
- The site has no accounts and no forms. The one thing its own code transmits is the page-view beacon described above
- A browser that sends Do Not Track or Global Privacy Control is not counted: `theme.js` sets the opt-out before the analytics loader runs
- See [privacy.html](privacy.html) for the user-facing Privacy Policy

---

## URL Safety Validation

An automated URL safety checker runs in CI on every pull request:

1. **Trigger:** every pull request, a weekly schedule, and on demand (`check-url-safety.yml`, the required check `check-urls`). `site-update-deploy.yml` runs the same checker after each push to `main`, before it normalizes links
2. **Scan:** Extracts all URLs from all HTML files (href, src, embedded), then follows redirects so the final destination is what gets judged. On a pull request only the URLs it adds are followed
3. **Checks performed.** Each link is reported as safe, suspicious or unsafe.
   - **Unsafe:** a link whose scheme is not `http`, `https` or `mailto` (the one `webcal:` link that subscribes to the CSOH calendar is allowed by exact match), a link that ends on a domain in the `BLOCKLIST` constant in `tools/check_url_safety.py`, or a link that cannot be read as a web address
   - **Suspicious:** known phishing patterns (login spoofing, credential harvesting keywords), a URL shortener (`bit.ly`, `goo.gl`, `tinyurl.com`, etc.), a suspicious TLD (`.tk`, `.ml`, `.ga`, etc.), a raw IP address, excessive subdomains, a very long domain, a plain `http://` link, and a redirect that ends on a different domain
4. **Result:** If any URL is classified as **unsafe**, the workflow exits with code 1 and blocks the merge. A **suspicious** URL is listed in the run's report for a person to judge and does not fail the run
5. **Trusted domains:** the `WHITELIST` constant in `tools/check_url_safety.py` names a short list of domains that skip the pattern checks. A link matches only when its hostname is one of those domains or a subdomain of one

This is static analysis, not a reputation lookup. It blocks a link to a blocklisted domain and reports a pasted shortener or a lookalike domain for review; it will not catch a legitimate domain that has just been compromised.

See `tools/CHECK_URL_SAFETY_README.md` for full details.

### Redirect destinations are not trusted markup

`tools/normalize_urls.py` follows redirects and, when every hop is permanent,
rewrites the link to its final destination. That destination comes verbatim
from an external site's `Location` header (via `resolve_url_chain` in
`check_url_safety.py`), and `apply_to_file()` writes it into page HTML
unescaped, straight inside `href="..."`. `site-update-deploy.yml` runs
`normalize_urls.py --apply` on every push to `main` that touches HTML, and
commits the result to `main` with no review. Without a guard, a host answering with

```
Location: https://ok.example/a"><script src=...></script>
```

would get that markup written into every page linking to it, committed, and
published by the next deploy. The realistic route in is a linked domain that
expired and was re-registered, which this repo already tracks as a recurring
class of dead link.

Before the safety check runs, any resolved URL containing `"`, `'`, `<`,
`>`, a backtick, a backslash, or whitespace, or not starting with `http://` or
`https://`, is rejected into the `skipped_unsafe_destination`
category, and the pre-resolution URL is kept instead. A real URL never contains
those characters unescaped, so the check costs nothing. Housekeeping makes the
check twice: in the job that follows the redirects, and again in the job that
commits, which takes the destinations from the first job as untrusted data.

### Feed text inside JSON-LD

`update_news.py` writes a `<script type="application/ld+json">` block into
`news.html` from RSS feed titles and summaries, which are attacker-influenceable
(compromised vendor blog, hijacked feed host, expired-and-re-registered feed
domain) - and, since these are security news feeds, a legitimate post about an
XSS payload can produce the same bytes by accident. Escaping only `</` is not
enough: it stops a literal `</script>`, but an HTML parser also ends a script
block's contents at a `<!--` comment opener. So it rewrites every `<`, `>`, and
`&` to `\u003c`, `\u003e`, and `\u0026` after `json.dumps`. Those are
valid JSON string escapes, so Google, schema.org validators, and anything doing
`json.loads` still see the original characters - the structured data is
unchanged, and only the HTML parser is affected.

---

## Supply Chain Security

### Pinned GitHub Actions

Every third-party GitHub Action is pinned to a full commit SHA rather than a mutable version tag, so a compromised action maintainer cannot inject code by moving a tag. The repository's Actions setting `sha_pinning_required` is on, so GitHub refuses to run an action referenced any other way (`gh api repos/CloudSecurityOfficeHours/csoh.org/actions/permissions` shows it to a token with access to the repository's settings).

The list of pins is not kept in this file, because it changes with every bump. Print the current one from the workflows:

```bash
grep -ho 'uses: [^ ]*@[0-9a-f]\{40\}  *# .*' .github/workflows/*.yml | sed 's/uses: //' | sort -u
```

Bumps are normally automatic: `.github/dependabot.yml` watches the `github-actions`
ecosystem weekly and opens **one grouped PR** that updates both the SHA and the
trailing `# vX.Y.Z` comment. It watches the `Dockerfile`'s base image the same
way. Only pin by hand for something Dependabot doesn't cover:

```bash
curl -s "https://api.github.com/repos/actions/checkout/git/ref/tags/v7.0.0" | grep sha
```

### No External Dependencies (Client-Side)

No code or styling is loaded from a third-party host: no CDN-hosted JavaScript, no CSS framework, no web fonts. This eliminates CDN compromise as an attack vector. Two third-party *libraries* are in the tree, `vendor/goatcounter-count.js` and `vendor/minisearch-7.1.2.min.js`, but both are vendored, version-pinned, and served from `csoh.org` under an SRI hash, so a supply-chain change can only arrive through a commit in this repo.

What a page does load from elsewhere is content, from exactly the hosts the CSP names: YouTube thumbnails (`img-src`), and embedded YouTube, Google Slides, Google Drive and Wayback Machine frames on the pages that have them (`frame-src`). Most pages also carry `preconnect` hints for `github.com` and `csoh.kit.com`, which ask the browser to open a connection to those hosts before any link to them is clicked.

### Minimal Python Dependencies

The CI tooling uses only:
- Python standard library (`urllib`, `hashlib`, `xml.etree.ElementTree`)
- `Playwright` (for screenshot generation)
- `Pillow` (for image optimization)
- `yamllint` (lint job, pinned version)

---

## CI/CD Authentication

CI workflows authenticate to GitHub via a **GitHub App** rather than a personal access token. This document and the workflow comments call it `csoh-ci`; its slug on GitHub is `csoh-github-ci`. This section explains the model, why an App rather than PATs, and what's still on a PAT.

### Authentication model

| Workflow | Auth (GitHub side) | Auth (deploy target) | Reaches `main`? |
|----------|---------|----------------------|------|
| `site-update-deploy.yml` | `check-links` and `capture-previews`: their own read-only token, and no secret, while outside links are followed and other sites' pages are loaded. `commit-housekeeping`: `csoh-ci` App. `redeploy-for-previews`: only the auto-injected `GITHUB_TOKEN` with `actions: write`, which it uses to start `deploy.yml` | n/a (housekeeping; the deploy is `deploy.yml`) | direct push (the App is on the ruleset bypass list) |
| `update-counts.yml` | `csoh-ci` App | n/a | direct push (the App is on the ruleset bypass list) |
| `promote-qa.yml` | `csoh-ci` App | n/a | direct push: fast-forwards `main` to `qa` |
| `update-news.yml` | first job: its own read-only token, and no secret, while the feeds are fetched and parsed. Second job: `csoh-ci` App + `CSOH_PAT` (auto-approve) | n/a | PR holding only `news.html`, `feed.xml` and `sitemap.xml`, approved by the stored token and auto-merged unless the first job also changed some other file |
| `update-calendar.yml` | first job: its own read-only token, and no secret, while the calendar feed is fetched and rendered. Second job: `csoh-ci` App + `CSOH_PAT` (auto-approve) | n/a | PR holding only the event cards on `calendar.html`, approved by the stored token and auto-merged |
| `check-pagespeed.yml` | first job: its own read-only token and `PSI_API_KEY`, while Google's PageSpeed API is called. Second job: `csoh-ci` App + `CSOH_PAT` (auto-approve), plus its own token with `issues: write` for the regression issue | n/a | PR holding one new row in `seo-audits/SCORECARD.md`, approved by the stored token and auto-merged |
| `run-seo-audit.yml` | `csoh-ci` App + `CSOH_PAT` (auto-approve) | n/a | PR, approved by the stored token and auto-merged when the diff stays inside the files that workflow owns |
| `update-resources.yml` | the job's read-only token in the model's job; `csoh-ci` App + `CSOH_PAT` in a second job; `CLAUDE_CODE_OAUTH_TOKEN` for the model | n/a | PR holding only the `resources-*.html` category pages, approved by the stored token and auto-merged unless the model also changed other files in its own job |
| `resource-suggestion-pr.yml` | first job: its own read-only token, and no secret, while the issue form is read and its link fetched. Second job: `csoh-ci` App, plus its own token with `issues: write` for the comment | n/a | PR holding one new card on one `resources-*.html` category page, built from an issue anyone can file; nothing approves it, and a human reviews and merges |
| `normalize-urls.yml` | first job: its own read-only token, and no secret, while the site's outside links are requested. Second job: `csoh-ci` App | n/a | PR holding only pages at the repository root, which a human reviews and merges |
| `publish-recaps.yml` | first job: its own read-only token and the Zoom credentials, while the summaries are fetched and rendered. Second job: `csoh-ci` App | n/a | PR that a human reviews and merges |
| `rebuild-recaps.yml` | `csoh-ci` App | n/a | no: one commit to the `publish-meeting-recaps` pull request branch, which a human reviews and merges |
| `weekly-docs-review.yml` | the job's read-only token and `CLAUDE_CODE_OAUTH_TOKEN` in the two model jobs; `csoh-ci` App in the separate `open-pr` job, and in `mechanical` on a push | n/a | PR that a human reviews and merges |
| `security-impact-review.yml` | the job's read-only token and `CLAUDE_CODE_OAUTH_TOKEN` in the review job; `pull-requests: write` in the separate comment job | n/a | no |
| `deploy.yml` | auto-injected `GITHUB_TOKEN` (`id-token: write` for OIDC, in the three publish jobs only) | keyless OIDC under `environment: production` (GCP WIF, AWS IAM role, Azure federated credential), plus the stored Cloudflare purge token | no |
| `deploy-qa.yml` | auto-injected `GITHUB_TOKEN` (`id-token: write` in the publish job only) | keyless OIDC under `environment: qa`, GCP only | no |
| `pr-preview.yml` | auto-injected `GITHUB_TOKEN` (`id-token: write` and `pull-requests: write` in the deploy and remove jobs only; `actions: read` and `issues: write` in the `watch-startup` job only, which declares no environment) | keyless OIDC under `environment: pr-preview`, the GCP preview service only | no |
| `lint.yml`, `validate-html.yml`, `check-broken-links.yml`, `check-url-safety.yml`, `check-mobile-layout.yml` | auto-injected `GITHUB_TOKEN` | n/a | no |
| `check-reading-list-staleness.yml`, `check-meeting-staleness.yml`, `check-conference-staleness.yml` | auto-injected `GITHUB_TOKEN` with `issues: write` | n/a | no |

Every workflow declares an explicit top-level `permissions:` block scoping the auto-injected `GITHUB_TOKEN`. The check workflows use `contents: read`, plus `pull-requests: write` or `issues: write` where they post a comment or keep a tracking issue. The write-capable workflows declare `contents: read` for the auto-injected token, because they handle write access through the App instead, which keeps the default token minimal. `deploy.yml`, `deploy-qa.yml` and `pr-preview.yml` grant `id-token: write` for the OIDC exchange only to the jobs that sign in to a cloud; their validate and build jobs, which run the repository's scripts over the site's content, cannot mint an OIDC token. The repository's default workflow permission is read-only, and Actions is not allowed to approve pull requests.

In `normalize-urls.yml`, for example, `peter-evans/create-pull-request` is
handed the App token explicitly, `actions/checkout` saves no credential, and
nothing calls `gh` or reads `GITHUB_TOKEN`, so the ambient token needs no write
scope. When you copy a workflow as a starting point, re-derive its `permissions:` from what its
steps actually do rather than inheriting the block.

### Untrusted input meets a credential: three workflows

Three workflows run a model over input nobody here controls:

| Workflow | Untrusted input | Built-in tools the session has (`--tools`) | Credentials in the model's job | How a result can reach the repo |
|---|---|---|---|---|
| `update-resources.yml` (`research` job) | pages fetched from the open web | `Read,Edit,Glob,Grep,WebSearch,WebFetch` | `CLAUDE_CODE_OAUTH_TOKEN`, the job's read-only token | the eight category pages are handed to a second job as an artifact; that job mints the `csoh-ci` token and opens a PR, auto-merged unless the model also changed other files |
| `weekly-docs-review.yml` (`judgment` job) | pages fetched from the open web | `Read,Glob,Grep,WebSearch,WebFetch,Write` | `CLAUDE_CODE_OAUTH_TOKEN`, the job's read-only token | its report goes to the `fix` job as an artifact. Two more sessions there, with `Read,Glob,Grep` only and no web access, return JSON: the first proposes text replacements and the second gives a verdict on each. A third job applies the ones `tools/docs_review.py` allows, mints the `csoh-ci` token and opens a PR that nothing here approves or merges |
| `security-impact-review.yml` (`review` job) | a contributor's pull request title, body and diff, fetched as data | `Read,Glob,Grep,Write` | `CLAUDE_CODE_OAUTH_TOKEN`, the job's read-only token | none: a separate job with `pull-requests: write` posts the report as a comment |

These properties keep that from becoming an arbitrary-code-execution or
credential path, and **none may be relaxed**:

1. **No shell in the session.** Each model step passes `--tools`, which sets
   the whole list of built-in tools the session has. The table above gives
   each list: every entry is an in-process tool, and Bash is on none of them.
   Two more flags go with it. `--disallowedTools "mcp__*"` removes tools that
   come from an MCP server, which `--tools` does not cover. `--allowedTools`
   approves calls in advance and removes no tool, so it names only what an
   unattended run would otherwise have nobody to approve: the web tools, and
   the files a step is there to change, by path. Each step's `settings` input
   turns on `permissions.blockReadsOutsideWorkingDirectories` and
   `permissions.blockWritesOutsideWorkingDirectories`, so Claude Code's file
   tools refuse paths outside the checkout, and `--permission-mode default`
   refuses any other call that needs approval. Never add Bash to `--tools`,
   or a `Bash(...)` pattern to `--allowedTools`.
   `Bash(python3:*)` matches `python3 -c '<anything>'`, i.e. a full interpreter
   reachable by prompt injection in a fetched page, which makes the rest of the
   limits decorative. Subtler: `grep` takes a path like nearly every Unix command,
   so `Bash(grep:*)` or `Bash(wc:*)` would be a read primitive over the whole
   runner filesystem, `/proc/self/environ` included. The built-in `Grep` tool
   is not a shell and is held to the checkout. If a future prompt
   needs Python, add a checked-in script and allowlist that exact path, never
   the interpreter itself. Claude Code applies every limit in this property to
   itself, while it reads the untrusted input, so the three below are built
   to hold if one of them fails.
2. **The model's session is handed the job's own token, by name, and the job
   cannot mint another.** Each model step passes
   `github_token: ${{ github.token }}`. Without that input, `claude-code-action`
   trades the job's OIDC token for an installation token of the Claude GitHub
   App, which can write contents, pull requests and issues, and exports it into
   the model's environment. With it, the session holds the job's read-only
   token. None of the jobs holds `id-token: write`, so there is no OIDC
   token to trade, and none declares an `environment:`, which is what every
   cloud's trust condition matches on. To confirm a run, read the step log: it
   should say `Using provided GITHUB_TOKEN for authentication` and must not say
   `Exchanging OIDC token for app token`.
3. **In `update-resources.yml`, the `csoh-ci` App token is minted in a
   different job from the model.** The `research` job runs the model and holds
   nothing that can write to this repo. The `open-pr` job runs on a fresh
   machine, copies the eight category pages out of the first job's artifact by
   name, and only then mints the token. So the credential never exists on a
   machine where the model read the open web, and no file the model wrote,
   other than those eight pages, reaches the machine that holds it. A later
   step on the same machine would rest on the limits in property 1 alone. A
   session that got past them could write wherever the runner's user can,
   including the downloaded code of the actions that later steps run.
   Merging the two jobs, or copying anything else across, silently undoes
   this. What is reachable during the research pass is
   `CLAUDE_CODE_OAUTH_TOKEN`, which buys model usage and grants nothing in this
   repo or in any cloud account, and the job's read-only token.
   `weekly-docs-review.yml` keeps the same separation: `open-pr` takes the
   report, the proposed edits and the verdicts as data, and every script it runs
   comes from its own checkout. The edits pass `vet()` in
   `tools/docs_review.py`, which refuses anything but replacement text on an
   ordinary page, a link the finding does not name, and text shaped like a
   credential, because the pull request is public.
4. **`persist-credentials: false` on the model jobs' `actions/checkout`.** By
   default checkout leaves whatever token it used on disk for the remainder of
   the job (since v6 in a file under `$RUNNER_TEMP`, before that in
   `.git/config`), where any later step could read it back out with a plain
   file read. No later step in those jobs fetches from or pushes to
   GitHub with git; a step that needs a token is passed it explicitly.

Property 3 matters more than it looks because `csoh-ci` is on the `Main`
ruleset's bypass list with mode "Always" (see
[App configuration](#app-configuration)), so a leaked installation token is a
direct push to `main`, not just a PR. The token `open-pr` mints asks for
`contents` and `pull_requests` only, like every job that opens a pull
request, so that one can push but cannot carry a change to a workflow file.

**What reaches production without a person.** The pull request
`update-resources.yml` opens can contain only the `resources-*.html` category
pages: the second job takes those eight files by name and commits no other
path. It is approved by `CSOH_PAT` and auto-merged. On that path the controls
are the job split, `tools/vet_new_resources.py` and the required status
checks, not a human review. The vetter drops a new card whose link is not a
public web address, does not answer with a 2xx status, or matches
`tools/removed_resources.json`. It fetches those links in the second job, in a
step that is given no credential and runs before the token is minted, though
later steps of that job name the App key and `CSOH_PAT`. It requests public
addresses only at every redirect hop, reads only the status and the address it
ends on, and does not judge what a page that loads contains. When the model also
changed some other file in its own job, those changes are discarded and the
pull request is opened without the approval or auto-merge, so a person reads
it.

### Outside content with no model: `update-news.yml` and `normalize-urls.yml`

Neither workflow runs a model, but both read content nobody here controls:
`update-news.yml` fetches and parses every RSS and Atom feed on the list, and
`normalize-urls.yml` requests every outside link on the root pages and follows
its redirects. A parser bug or a hostile response is code running on that
runner, so each workflow keeps its credential on a different one, the same
way `update-resources.yml` does:

1. **The job that reads outside content names no secret.** `fetch-feeds` and
   `normalize` check out with `persist-credentials: false` and hold only the
   job's read-only token. A runner holds every secret its job names for the
   whole job, so one named in a later step of that job would still be on the
   machine that did the reading.
2. **The second job takes files by name.** `open-pr` runs on a fresh machine,
   checks that its checkout is the commit the first job read, and copies
   across only files it can name itself: `news.html`, `feed.xml` and
   `sitemap.xml` for the news, and for the links each page git lists at the
   repository root. It refuses a symlink or anything that is not a regular
   file, and it counts any other file in the bundle without printing its
   name. Only then does it mint the `csoh-ci` token.
3. **A change outside those files is not carried across.** When
   `update_news.py` changes any other file, the pull request still holds only
   the three news files, and it is opened without the approval or auto-merge,
   so a person reads it.

Merging the two jobs of any workflow in this section, naming a write
credential in the first, or copying a file across by a name the first job
supplied undoes this.

Four more workflows are split the same way. In each, the first job names no
secret that can write to this repository, and the second one checks what it is
handed with a script of ours that has planted hostile cases in its
`--self-test`:

| Workflow | What the first job reads | What crosses | What the job holding the key accepts |
|---|---|---|---|
| `update-calendar.yml` | the public Google Calendar feed | `calendar.html` | `sync_calendar.py --take`: a page identical to its own outside the calendar markers, with only the elements, attributes and kinds of link the renderer writes between them |
| `check-pagespeed.yml` | Google's PageSpeed API | one line of text | `check_pagespeed.py --take`: one scorecard row dated today or yesterday, with no link, mention or markup |
| `publish-recaps.yml` | meeting summaries from Zoom's API | the changed pages, data files, recap sources and social cards, and a list of the recaps flagged for a rewrite | `rebuild_recaps.py --take`: paths it works out itself, for files that are what their names say. `rebuild_recaps.py --review-notes`: lines that hold a recap page's path and the flagging rule's own labels, and nothing else. What the pages say is for the person who reviews the pull request |
| `site-update-deploy.yml` | every outside link, and the pages behind new resource cards | a JSON map of where each link leads, and preview images | `normalize_urls.py --resolutions` and `generate_preview.py --take`: see below |

`site-update-deploy.yml` (housekeeping) needs the most care, because it pushes
to `main` and no person reads the commit. So no page crosses into the job that
holds the key. That job rewrites its own copy of each page from the link map,
and checks every destination again. It works out which cards lack a preview and
what each file must be called, takes those names only, checks that each is a
small JPEG or WebP by its first bytes, and writes `preview-mapping.json`
itself. It installs no package, opens no browser and decodes no image. What a
compromised first job could still do is name a different well-formed
destination for a link on a root page, or supply a different picture for a new
card.

`rebuild-recaps.yml` is a different case. It renders recap sources with the
`csoh-ci` token on the same machine, but it fetches no outside content (it
downloads Playwright to draw the social card, and nothing else): the sources
are files on a pull request branch that only people with write access,
and the App, can push to. They start as Zoom's text, so the entry under
[Known gaps and accepted risks](#known-gaps-and-accepted-risks) covers it.

### Untrusted input with no model: `resource-suggestion-pr.yml`

`resource-suggestion-pr.yml` starts when anyone with a GitHub account submits
the Resource Suggestion issue form, and it ends by opening a pull request as
`csoh-ci`. A run started by an issue uses the workflow file on `main` and has
this repository's secrets in reach, and the Security Impact Review skips pull
requests that `csoh-ci` opens. These properties are what make that safe, and
**none may be relaxed**:

1. **Issue text never becomes script.** The issue is fetched by number and
   handed to `tools/resource_issue_to_card.py` as a file. No
   `${{ github.event.issue.* }}` value is written into a `run:` block.
2. **Repo code builds the card, and escapes every field.** No model reads the
   submission. The tool reads the form only when it is laid out as GitHub
   writes it: the six headings once each, in order, from the first line. It
   refuses a body that holds an HTML comment, which could carry a second form
   the rendered issue does not show. It builds the card with the template
   `submit_resource.py` uses. Its self-test holds the hostile inputs.
3. **Submitter text stays out of commit messages.** The commit message is
   fixed. The pull request body carries three things from the submitter: the
   cleaned resource name as a code span, the link, and their login. The title
   is what a merge can copy into the commit on `main` (a merge commit always,
   a squash once the branch has a second commit), so it carries the name only
   when the name holds no issue reference, link or @mention, and the tool
   refuses a CI-skip marker in the title or the body. A marker there would
   stop the deploy with no error.
4. **The machine that reads the submission holds no secret.** The workflow is
   two jobs. `build-card` reads the form and fetches the submitted link; it
   names no secret and its token can only read. `open-pr` runs on a second
   machine and is the only job that names the `csoh-ci` key. A runner holds
   the secrets its job names for the whole job, so minting the token in a
   late step of one job would leave the key on the machine that read the
   text. From the first job `open-pr` takes one page, one pull request body
   and four short values, and checks each: the page name must be one of the
   eight category pages, the working tree must differ from its own checkout
   by that page alone and by no more than one card's worth of lines, and the
   title and body must be text the tool writes for that issue. The comment it
   posts is built from a reason code, never from a file the first job wrote.
   The token asks for `contents` and `pull_requests` only.
5. **A person merges.** There is no approval step and no auto-merge, and at
   most ten generated pull requests are open at once.

What it does not do:

- **Judge the card.** No step decides whether the page is what the form says
  it is, or whether the wording belongs on the site. That is the maintainer's
  review, and the pull request body says so.
- **Resolve names.** The link is fetched through the same code
  `tools/vet_new_resources.py` uses, which refuses an address that is private
  by its spelling (a literal private or loopback address, a reserved name) at
  every redirect hop. A public name that points at a private address is
  fetched. The request is a GET with fixed headers from a GitHub-hosted runner
  that holds no secret, no response body is read, and each address gets 60
  seconds of wall-clock time.
- **Cap workflow runs.** The limit of ten is on open pull requests. Every
  issue a person opens starts one short `build-card` run, with a five-minute
  timeout.
- **Delete the branch of a rejected suggestion.** The repository deletes a
  branch when its pull request merges. One closed without merging keeps its
  `resource-suggestion/issue-<N>` branch until someone deletes it.

### Why a GitHub App rather than PATs

Personal access tokens belonging to a human would work for CI, but they carry several weaknesses:

1. **Long-lived.** PATs don't expire unless you set an explicit expiry. Once granted, the token is valid until manually revoked. A leaked PAT remains useful to an attacker for as long as it takes you to notice.

2. **Broadly scoped (classic PATs especially).** A classic PAT with `repo` scope can read and write *every* repository the owning user has access to - public, private, and forked. Even fine-grained PATs are awkward to constrain to one repository while still permitting all the operations a busy CI pipeline needs.

3. **Tied to a personal identity.** Bot commits authored under a PAT show up as the human account on the audit log, blurring the distinction between automation and operator action. If the human leaves the project (or the org), every workflow that depends on their PAT breaks.

4. **No native rotation.** Rotating a PAT means generating a new one, updating every secret, and revoking the old one - a manual process that tends to get postponed.

A GitHub App fixes all four:

1. **Short-lived tokens.** The App's installation tokens are valid for ~1 hour. A workflow run requests a fresh token at job start; that token is the only thing exposed to the workflow log redaction layer. After the run finishes, the token is useless.

2. **Scoping to what the App was granted.** An installation token cannot do more than the App's own permissions allow, on the repositories the App is installed on. Ours are listed under [App configuration](#app-configuration), and they are wider than a content bot strictly needs.

3. **Independent identity.** The App is its own first-class GitHub principal (`csoh-github-ci[bot]`). Audit logs cleanly distinguish bot pushes from human pushes. The App outlives any individual contributor.

4. **Automatic rotation.** Tokens rotate every hour with no human intervention. The only long-lived secret is the App's RSA private key, which only needs rotating when you suspect it's compromised (or as part of a periodic key-rotation hygiene pass).

In numbers: a leaked installation token is good for about an hour, on what the App can reach, instead of everything a human's PAT can touch until someone revokes it. An hour is still enough to do lasting damage here, because every token the App mints can push to `main` past review. Each workflow asks for less than the App holds (see [App configuration](#app-configuration)), so only the token `promote-qa.yml` mints can also change workflow files, including the one that deploys.

### App configuration

- **Installation:** `csoh-ci` is meant to be installed on `CloudSecurityOfficeHours/csoh.org` only, not org-wide. A repository-scoped token cannot read that: check it under Organization settings, GitHub Apps, or with `gh api orgs/CloudSecurityOfficeHours/installations` using a token that has `admin:org`.
- **Repository permissions:** `contents: write`, `pull_requests: write`, `workflows: write`, `metadata: read`. Read them with `gh api apps/csoh-github-ci --jq .permissions`. The Workflows permission is what lets a push carry changes under `.github/workflows/`. Combined with the bypass below, a token that carries it can change the deploy workflow on `main`.
- **Token scopes:** each workflow's token step names `permission-*` inputs, which limit that token to the permissions named. The jobs that open pull requests ask for `contents` and `pull_requests`, the housekeeping pushes for `contents` alone, and `promote-qa.yml` for `contents` and `workflows`, because fast-forwarding `main` to `qa` carries any workflow change made on `qa`. A token step that names none gets everything the App holds; zizmor's `github-app` audit reports one. The refusal applies to a workflow change the token's own commits would add: a job that rebuilds its open pull request branch on a `main` that has since gained a workflow change still pushes.
- **Events:** the App subscribes to none (`gh api apps/csoh-github-ci --jq .events` prints an empty list). It is purely an authentication identity.
- **Branch protection / rulesets:** `csoh-ci` is on the main-branch ruleset bypass list with mode "Always," because `site-update-deploy.yml` and `update-counts.yml` commit housekeeping results straight to `main` (SRI hashes, sitemap dates, normalized URLs, generated preview images, counts), and `promote-qa.yml` fast-forwards `main`. The commits `site-update-deploy.yml` makes carry a CI-skip marker, so they do not start another run. The `update-counts.yml` commit carries none, so the corrected counts go through the normal deploy. PRs opened by the other workflows go through the normal merge path and don't need the bypass.

### Token retrieval pattern

Every workflow that needs write access mints the token with the same step. In a workflow that reads outside content, the step is in a later job than the one that does the reading, and in every one of those but `site-update-deploy.yml` it comes after that job has checked what it was handed. (`site-update-deploy.yml` commits its SRI stamps before it takes anything from the other jobs, so its committing job mints first.) In `weekly-docs-review.yml` both jobs that mint it (`mechanical` and `open-pr`) do so after the fixes are applied and checked, and only when there is something to publish:

```yaml
- name: Mint installation token
  id: app-token
  uses: actions/create-github-app-token@<full commit SHA>  # vX.Y.Z
  with:
    client-id: ${{ secrets.CSOH_CI_CLIENT_ID }}
    private-key: ${{ secrets.CSOH_CI_PRIVATE_KEY }}
```

(The workflows carry the pinned SHA on the `uses:` line. It is left out here so this example cannot go stale.)

Subsequent steps reference `${{ steps.app-token.outputs.token }}` wherever they need a write token (e.g., `actions/checkout`'s `token:` input, `peter-evans/create-pull-request`'s `token:` input, `git remote set-url origin "https://x-access-token:${TOKEN}@..."`).

### Why one PAT remains: GitHub auto-merge does not honor ruleset bypass

GitHub does not allow an actor to approve its own PRs (this restriction applies to GitHub Apps too - an App that opens a PR cannot approve it). The main-branch ruleset has a `pull_request` rule requiring 1 approval before merging.

Putting the `csoh-ci` App on the ruleset's **bypass list** with mode `Always` does **not** let the App auto-merge its own PRs without approval. With all required checks passing, the App on the bypass list, and auto-merge enabled by the App, the PR sits at `mergeStateStatus: BLOCKED`, `reviewDecision: REVIEW_REQUIRED` indefinitely.

GitHub's auto-merge feature evaluates `reviewDecision` independently and does not consult the bypass list. (Bypass *does* work for direct API merges by the same actor; it is specific to the auto-merge scheduler.) So one narrow PAT remains: `CSOH_PAT`, used exclusively to approve PRs that the App has just opened, satisfying the approval rule so that auto-merge can fire. It is a token on the maintainer's own account, the account `.github/CODEOWNERS` names, so the approval it gives is the code-owner approval the ruleset requires. These workflows use it, for that and nothing else: `update-news.yml`, `update-resources.yml`, `update-calendar.yml`, `check-pagespeed.yml` and `run-seo-audit.yml`.

`normalize-urls.yml` uses a "human reviews + merges" flow with no auto-approve step: a human clicks both "approve" and "merge".

`site-update-deploy.yml` is unaffected - it does direct in-place commits to `main` (not via PR), and the App's bypass *does* apply to direct pushes.

### Repository secrets

Everything below is a live secret. **Do not read this table by itself as the
inventory** - it is a description of the inventory, and the two drift apart. A
hand-maintained list of secrets is exactly as trustworthy as the last time
somebody diffed it against the API, so the diff is a script rather than a habit:

```bash
python3 tools/rotate_secrets.py            # inventory, drift, rotation ages
python3 tools/rotate_secrets.py audit --check   # exit 1 on drift (CI gate)
```

It derives what is *referenced* by scanning the workflows, reads what *exists*
from the API, and fails on any of: a referenced repo-level secret that does not
exist, an existing repo-level secret nothing reads, a referenced secret with no
registry entry (and therefore no rotation plan), or anything past its cadence.
An org-level secret this repository does not read is printed as a warning and
does not fail the run. Org-level secrets
are read through this repository's own `organization-secrets` endpoint, which
lists the org secrets shared with the repository and needs no `admin:org`
scope. The copy of this audit that runs in CI (the `secret-audit` job in
`lint.yml`) cannot read either listing with the job's token, so there it can
fail only on a referenced secret with no registry entry. The checks that need
the listings run when a maintainer runs the script. Full rationale in
[tools/ROTATE_SECRETS_README.md](tools/ROTATE_SECRETS_README.md).

To check by hand anyway:

```bash
R=repos/CloudSecurityOfficeHours/csoh.org
gh api $R/actions/secrets --jq '.secrets[] | "\(.name) \(.updated_at)"'               # repo-level
gh api $R/actions/organization-secrets --jq '.secrets[] | "\(.name) \(.updated_at)"'  # org-level, shared with this repo
grep -rhoE 'secrets\.[A-Z_0-9]+' .github/workflows/ | sort -u                           # what is referenced
```

(The last command over-reports: several workflows document the
`${{ secrets.NAME }}` syntax in comments, so `NAME` shows up as a secret.)

| Secret | Scope | Purpose | Type |
|--------|-------|---------|------|
| `CSOH_CI_CLIENT_ID` | org | GitHub App's Client ID (`Iv23.*`) | identifier (not sensitive on its own) |
| `CSOH_CI_PRIVATE_KEY` | org | GitHub App's RSA private key | high-sensitivity |
| `CSOH_PAT` | org | Approve App-opened PRs (auto-merge driver) | medium-sensitivity (narrow scope) |
| `CLAUDE_CODE_OAUTH_TOKEN` | repo | model auth for `update-resources.yml`, `weekly-docs-review.yml` and `security-impact-review.yml` (subscription quota, not API billing) | medium-sensitivity |
| `PSI_API_KEY` | repo | `check-pagespeed.yml` - Google PageSpeed Insights v5, restricted to that one API | low-sensitivity |
| `CLOUDFLARE_API_TOKEN` | repo | `deploy.yml` cache purge - scoped to Zone → Cache Purge on `csoh.org` alone | medium-sensitivity |
| `ZOOM_ACCOUNT_ID` | repo | `publish-recaps.yml` - Zoom account id for the Server-to-Server OAuth grant | identifier |
| `ZOOM_CLIENT_ID` | repo | `publish-recaps.yml` - S2S OAuth app client id | identifier |
| `ZOOM_CLIENT_SECRET` | repo | `publish-recaps.yml` - S2S OAuth app secret; the grant it buys is scoped to reading meetings, summaries and recordings, with no user or write scopes | medium-sensitivity |

The **Scope** column is load-bearing, not decorative. A repo-level secret
shadows an org-level one of the same name, so writing the value at the wrong
level updates something nothing reads: the write succeeds, the inventory looks
right, and CI keeps using the old credential. `rotate_secrets.py` resolves the
scope from the API rather than from this table for exactly that reason.

Non-secret identifiers live in repo **Variables**, not Secrets. These are
populated from `terraform output` (see [infra/README.md](infra/README.md)):
`AWS_PUBLISHER_ROLE_ARN`, `AWS_BUCKET_NAME`, `AWS_CLOUDFRONT_DISTRIBUTION_ID`,
`AZURE_CLIENT_ID`, `AZURE_STORAGE_ACCOUNT`, `CLOUDFLARE_ZONE_ID`.
`AWS_ORIGIN_HOST`, `AZURE_ORIGIN_HOST` and `GCP_ORIGIN_HOST` hold the three
origin hostnames, which the post-publish checks request directly.

**No origin-cloud secret in this list, and that's deliberate for all three clouds.** The `deploy.yml` workflow needs no service-account key, no AWS access key, no Azure client secret, and no project-scoped PAT. Each cloud authenticates by exchanging GitHub's per-run OIDC token for short-lived (~1-hour) access. **All three pin the production OIDC subject** `repo:CloudSecurityOfficeHours/csoh.org:environment:production`; GCP additionally accepts `environment:qa` and `environment:pr-preview`, each for its own narrower service account (see below). Repo alone is not enough: it would trust every workflow in the repo on every branch, including the scheduled jobs that read untrusted web content. Pinning the *environment* is stronger than pinning the ref, because the `production` GitHub Environment is itself restricted to `main` by a deployment branch policy, so the environment pin enforces the branch transitively **and** requires the job to actually declare `environment: production`. `qa` is restricted to the `qa` branch the same way. `pr-preview` has no branch policy, because pull request branches are arbitrary, so the only thing bounding it is how little its service account can do.

1. **GCP.** Workload Identity Federation exchanges the OIDC token for a token scoped to impersonate one service account. The trust is pinned in two places in [`wif.tf`](infra/terraform/gcp/wif.tf) and [`preview.tf`](infra/terraform/gcp/preview.tf): the provider's `attribute_condition` requires both `assertion.repository` and an `assertion.sub` naming one of three environments (`production`, `qa`, `pr-preview`), and each environment's IAM member is a `principal://.../subject/repo:<owner>/<repo>:environment:<name>` rather than a repo-wide `principalSet://`. `csoh-deployer` (production) holds `roles/run.admin` and `roles/artifactregistry.writer` on the project and `iam.serviceAccountUser` on the runtime SA. `csoh-deployer-qa` holds `run.admin` on the QA service only, `run.viewer`, and write to the image repository production also uses, so a promoted commit reuses the image staging built. `csoh-deployer-preview` holds `run.admin` on the preview service only, `run.viewer`, and write to a separate preview repository. The runtime SA `csoh-run-runtime` has **zero IAM roles**.
2. **AWS.** `sts:AssumeRoleWithWebIdentity` returns credentials for the `csoh-site-publisher` role, scoped to write the one S3 bucket and invalidate the one CloudFront distribution. `oidc.tf` pins `sub` with `StringEquals` to the same subject string.
3. **Azure.** An Entra app federated credential yields a token whose service principal holds only "Storage Blob Data Contributor" on the one storage account. `identity.tf` sets `subject` to the same string.

`var.github_branch` is declared in the `variables.tf` of the AWS, Azure and GCP stacks and referenced by none of them. It documents the intended branch and enforces nothing: the branch restriction comes from the GitHub environment's deployment branch policy, not from `wif.tf`, `oidc.tf` or `identity.tf`.

Net effect: a leaked workflow log compromises at most three ~1-hour tokens, each limited to that cloud's deploy identity. For AWS and Azure that means one bucket, one distribution and one storage account; the GCP production deployer's roles cover the whole project (see [Known gaps and accepted risks](#known-gaps-and-accepted-risks)). There is no long-lived credential to rotate or revoke for any of them.

**The one exception is Cloudflare.** Cloudflare offers no OIDC federation, so the
`purge-cloudflare` job in `deploy.yml` uses a stored `CLOUDFLARE_API_TOKEN`. It
is deliberately the narrowest token the API allows: a single permission,
Zone → Cache Purge, with Zone Resources limited to `csoh.org`. It cannot read
DNS, edit rules, view analytics, or touch any other zone - the worst an attacker
could do with it is repeatedly cold the cache. That is worth documenting rather
than glossing: it is the only long-lived credential in the deploy path, and the
only one that needs a manual rotation cadence.

`CSOH_PAT` is a **fine-grained PAT** scoped to `CloudSecurityOfficeHours/csoh.org` only, with permissions limited to **Pull requests: Read & Write** (no contents, no actions, no anything else). Those settings are visible only to the owning account (Settings, Developer settings, Fine-grained tokens); `rotate_secrets.py roll CSOH_PAT` verifies that a new token cannot read Actions secrets. If it leaks, an attacker can approve PRs and cannot push or merge with it. That approval is worth more than it sounds: it is the one code-owner approval the ruleset requires.

### Rotation guidance

Rotate with `python3 tools/rotate_secrets.py roll <SECRET>` (or `roll --due`)
rather than by hand. The manual columns below are what the script does, kept
here so the intent survives the script.

The script's value is the ordering and the checks, not the typing. It always
goes **mint → verify → write → confirm the write landed → revoke the old**, and
it verifies each new credential three ways before anything depends on it: the
operation CI performs must succeed, a deliberately corrupted copy must *fail*
(otherwise the probe proves nothing), and an operation the credential should be
too narrow for must be denied (otherwise the token is over-scoped and shipping
it is worse than shipping a broken one). Rotating by hand skips all of that:
`gh secret set` reports success against a typo, a truncated paste, or a token
created with the wrong permissions, and the first sign of trouble is a red
scheduled run days later.

| Item | Rotation cadence | Process |
|------|-----------------|---------|
| App installation token | Automatic, every ~1 hour | None - handled by GitHub |
| App private key | Annually or on suspected compromise | `roll CSOH_CI_PRIVATE_KEY`. GitHub has no API to generate an App key, so the script prints the App settings URL, takes the downloaded `.pem`, then signs a JWT with it and mints a real installation token to confirm it authenticates as `csoh-ci` and still grants `contents`+`pull_requests` write. Delete the old key only after that passes. |
| `CSOH_PAT` | Every 6-12 months (or before its set expiry) | `roll CSOH_PAT`. No API to create a fine-grained PAT; the script prints the exact settings (resource owner `CloudSecurityOfficeHours`, repo `csoh.org`, permission pull-requests: write only) and then verifies the new token can read PRs **and cannot read Actions secrets** - the latter is what makes the "even if it leaks, all it can do is approve PRs" claim above true rather than assumed. |
| Cloud access tokens (GCP/AWS/Azure) | Automatic, every ~1 hour | None - minted per workflow run via OIDC, no stored credential on any cloud |
| `CLOUDFLARE_API_TOKEN` | Every 6-12 months, or on suspected compromise | `roll CLOUDFLARE_API_TOKEN`. **Create a new Custom token (Zone → Cache Purge, Zone Resources `csoh.org` only) - do not use "Roll" on the existing one.** Rolling invalidates the value CI holds before a replacement has been verified, and Actions secrets are write-only, so there is no undo. Verification purges one harmless file and then confirms the token *cannot* read DNS. Fully automatic if `CLOUDFLARE_TOKENS_API_TOKEN` (User → API Tokens → Edit) is in `.env`; the Terraform token cannot do it (`9109`). |
| `ZOOM_CLIENT_SECRET` | Every 6-12 months, or on suspected compromise | `roll ZOOM_CLIENT_SECRET`. Regenerate in the Zoom Marketplace S2S OAuth app. Zoom invalidates the old secret **immediately**, so `publish-recaps.yml` is broken from that moment until the new value is written - keep the window short. Verification performs the account-credentials grant and then lists recordings, the exact call `tools/fetch_zoom_transcript.py` makes. |
| `CLAUDE_CODE_OAUTH_TOKEN` | Annually, on suspected compromise, or when it expires | `roll CLAUDE_CODE_OAUTH_TOKEN`, which runs `claude setup-token`. Note the verification deliberately also runs with a corrupted token: `claude -p` falls back to the logged-in local session when the supplied token is bad, so without that control the check would pass for any string. |
| `PSI_API_KEY` | Annually. Low urgency: it is rate-limit-scoped, not privileged | `roll PSI_API_KEY`, fully automatic. Creates a new key restricted to `pagespeedonline.googleapis.com`, confirms it works, confirms it is refused by a second Google API (proving the restriction stuck), writes the secret, deletes the old key. |
| GCP runtime SA roles | On every Terraform apply | The runtime SA's IAM bindings live in [`infra/terraform/gcp/service_accounts.tf`](infra/terraform/gcp/service_accounts.tf) - review on every change |

Rotation ages are not tracked in this file. `updated_at` from the API is the
only honest source, and `rotate_secrets.py` reports it against the cadences
above: repo-level secrets from the repository's secrets endpoint, org-level
secrets from its `organization-secrets` endpoint. Neither needs `admin:org`.

---

## DNS & Email Security

The site is static and sends no mail, but the domain still has to be defended:
DNS is the layer every other control ultimately rests on, and an unprotected
domain is worth spoofing even when it has no inbox to compromise. The records
are managed in Terraform under
[`infra/terraform/cloudflare/`](infra/terraform/cloudflare/) (`dns_caa.tf`,
`dns_dnssec.tf`, `dns_mail.tf`). The runbook, the reasoning for each value and
the verification commands are in
[`infra/MANUAL_SECURITY_STEPS.md`](infra/MANUAL_SECURITY_STEPS.md). This is the
summary.

| Control | Value | What it stops |
|---|---|---|
| **CAA** | Five authorized CAs (Let's Encrypt, DigiCert, Google Trust Services, Sectigo/Comodo, SSL.com), `issue` + `issuewild` each, plus `iodef: mailto:admin@csoh.org` | Any other CA issuing a certificate for `csoh.org` |
| **DNSSEC** | Zone signed at Cloudflare and delegated: a DS record is published at `.org` | Forged DNS answers, which is what makes CAA and DMARC mean anything. Both are DNS records, so an attacker who could forge a response would strip either |
| **SPF** | `v=spf1 include:_spf.google.com ~all` | Unauthorized hosts sending as `@csoh.org` |
| **DKIM** | Four selectors, all RSA: `google._domainkey` (Google Workspace), `cka._domainkey` and `cka2._domainkey` (the Kit newsletter, as CNAMEs to Kit's keys) and `default._domainkey` (a sender not yet identified) | Tampering with, or forging, message bodies in transit |
| **DMARC** | `p=quarantine; sp=quarantine; pct=100`, aggregate reports to Cloudflare's DMARC service and to `admin@csoh.org` | Spoofed mail reaching inboxes |
| **MTA-STS** | `mode: testing`, `max_age: 604800`, policy at `/.well-known/mta-sts.txt` | In `testing` mode, nothing yet: it reports failures and delivers anyway. `enforce` is the mode that stops downgrade attacks on inbound mail |
| **TLS-RPT** | `v=TLSRPTv1; rua=mailto:admin@csoh.org` | Nothing by itself. It reports TLS delivery failures so a downgrade attempt is visible |

Rules to carry away, each explained in the runbook:

- **Do not narrow SPF or move DMARC to `p=reject` on DNS inference alone.** A sender that is not yet identified signs with the `default` DKIM selector and is not in the SPF record. The DMARC aggregate reports are the only source that shows what is sending as `csoh.org` (runbook section 2).
- **Do not submit a DS record.** One is published. A second one, or one for a key that is not the current KSK, takes the domain offline for every validating resolver (runbook section 4).
- **When the MTA-STS policy file changes, bump the `id` in `dns_mail.tf` in the same change**, or receivers keep the cached policy. The file is served from `/.well-known/` on all three origins, so it depends on the carve-out described under [What is published, and what is refused](#what-is-published-and-what-is-refused) (runbook section 6).
- **Check DNS over DoH, with a control domain.** A local `dig` can lose the DNSSEC AD bit in transit, which reads as a broken zone when it is a broken measurement:

```sh
curl -s "https://dns.google/resolve?name=csoh.org&type=A" | grep -o '"AD":[a-z]*'
curl -s -H 'accept: application/dns-json' \
     "https://cloudflare-dns.com/dns-query?name=csoh.org&type=A" | grep -o '"AD":[a-z]*'
# want "AD":true from both, and the same answer for a known-signed control such as cloudflare.com
```

DMARC at `quarantine` and MTA-STS at `testing` are trial settings, not the end
state. Both are listed under
[Known gaps and accepted risks](#known-gaps-and-accepted-risks).

## Deployment Security

### Multi-cloud deploy

`deploy.yml` builds the site from one commit and publishes it active/active to three cloud origins on every push to `main` that touches site files.

**Authentication - keyless OIDC to every cloud, no stored credential:**
- GitHub Actions mints an OIDC token for the run; each cloud exchanges it for short-lived (~1 hour) access, gated by a policy that requires the token's subject to equal `repo:CloudSecurityOfficeHours/csoh.org:environment:production`. So only a job that declares `environment: production` (and therefore only on `main`, per that environment's branch policy) can trade the token in. AWS and Azure accept that one subject and nothing else; GCP accepts two more, each narrower, described below:
  - **GCP.** Workload Identity Federation impersonates the `csoh-deployer` SA, scoped to push images and deploy Cloud Run revisions ([`infra/terraform/gcp/wif.tf`](infra/terraform/gcp/wif.tf)). GCP is the one cloud that accepts other subjects. `...:environment:qa` maps to `csoh-deployer-qa`, which holds `run.admin` on the QA service only, plus `run.viewer` and Artifact Registry write; it cannot touch production Cloud Run. `...:environment:pr-preview` maps to `csoh-deployer-preview` ([`preview.tf`](infra/terraform/gcp/preview.tf)), which can deploy only to the preview service and write only to the preview image repository. That environment has no branch policy, because pull request branches are arbitrary, so any branch can enter it and the narrow identity is the whole control. AWS and Azure have no QA or preview counterpart, which is why `deploy-qa.yml` publishes to one origin and not three. The corollary matters: a workflow that reads untrusted input must declare **no** `environment:` at all, not merely "not production".
  - **AWS.** `sts:AssumeRoleWithWebIdentity` into the `csoh-site-publisher` IAM role, scoped to write the one bucket + invalidate the one CloudFront distribution ([`infra/terraform/aws/oidc.tf`](infra/terraform/aws/oidc.tf)).
  - **Azure.** An Entra app federated credential, scoped to "Storage Blob Data Contributor" on the one storage account ([`infra/terraform/azure/identity.tf`](infra/terraform/azure/identity.tf)).
- The GCP runtime SA the container runs as (`csoh-run-runtime`) has **zero IAM roles**. The AWS and Azure origins run no code, so they have no runtime identity to abuse.

**What gets published:**
- One deny-list, [`tools/site-publish.filter`](tools/site-publish.filter), decides what is public on all three origins. `tools/stage_site.sh` applies it to build the upload for S3 and Azure, and the first stage of the `Dockerfile` runs the same script for the GCP image. The script fails the build if a secret-shaped file reaches its output. See [What is published, and what is refused](#what-is-published-and-what-is-refused).

**GCP image supply chain (the one origin that ships a container):**
- The base image is pinned to a tag **and a digest** in the [`Dockerfile`](Dockerfile), on a release line that is still being rebuilt. A compromised registry tag cannot ship malicious bytes into our build. Dependabot watches the `FROM` lines and opens a pull request when the digest moves.
- `RUN apk upgrade --no-cache` after `FROM` refreshes Alpine's packages on top of the pinned base. It never upgrades nginx itself, which the official image installs from nginx.org's own repository; a newer nginx only arrives as a newer base image.
- The container is **Trivy-scanned** for HIGH and CRITICAL CVEs that have a fix available, and the build fails if any are found. The one way past that is an entry in [`.trivyignore.yaml`](.trivyignore.yaml), which needs a written reason and an expiry date; an empty list is the healthy state.
- Artifact Registry runs with `immutable_tags=false`, and **the integrity guarantee is the digest, not the tag**. Both deploy workflows resolve `csoh-site:<short-sha>` to its `sha256:` digest and pass that to `gcloud run deploy`, so a tag moved after the fact cannot change the bytes a revision runs; Binary Authorization evaluates the digest-resolved reference regardless. Immutability is off deliberately because Artifact Registry will not delete tagged artifacts while it is on, which would make every retention policy inert (see below). What is genuinely weaker: two workflows racing the same tag end in a silent overwrite rather than a rejection. Rollback is still `gcloud run services update-traffic --to-revisions <name>=100`. The registry keeps only the newest ten images, so plan on rolling back no further than that.
- **Binary Authorization is enforcing** on all three Cloud Run services, `csoh-site`, `csoh-site-qa` and `csoh-site-preview` ([`infra/terraform/gcp/binary_authorization.tf`](infra/terraform/gcp/binary_authorization.tf)): a project-level allowlist of our own two Artifact Registry repositories (`csoh-containers` for production and QA, `csoh-previews` for pull request previews) plus a default `ALWAYS_DENY`. Cloud Run will not start a container that did not come out of one of them. It checks **provenance, not signatures**: Cloud Run accepts only the project's single default policy, so requiring an attestation would require it on QA too, where images are born before anything has approved them. The same single policy means a preview image would be admitted on any service; IAM and the workflows are what keep it off production: previews deploy under an identity of their own, and no production or QA job reads from `csoh-previews`. Note the failure mode: a denied deploy creates the revision, fails it, leaves traffic on the previous revision (so the site stays up and every external check passes) and still writes the rejected image into the service spec, which then sits `Ready: False` until the next passing deploy. "The site is up" says nothing about whether the service is healthy.
- The cleanup policy on `csoh-containers` keeps the most recent 10 versions and deletes any other version, tagged or untagged, once it is a day old. The preview repository keeps every image for 30 days. This depends on `immutable_tags=false`: with immutability on, every image is tagged at birth (so an untagged rule never *matches*) and Artifact Registry refuses to delete a tagged artifact (so a tagged rule never *executes*). The two settings are a package, and re-enabling immutability silently breaks the sweep.

**Workflow hardening:**
- `permissions:` scopes the auto-injected `GITHUB_TOKEN` to `contents: read` for every job. The three publish jobs add `id-token: write` for themselves, which the OIDC exchanges require; nothing else is granted.
- Every publish job declares the `production` GitHub Environment, which allows deployments only from `main`, so a pull request from a fork cannot enter it. A change to the workflow file itself needs a code-owner review under the `Main` ruleset ([`.github/CODEOWNERS`](.github/CODEOWNERS)).

**Edge defenses (Cloudflare, in front of all three origins):**
- **WAF.** Cloudflare's free Managed Ruleset, which comes with the plan and is not declared in our Terraform. **There is no rate-limit rule.** The managed rules target a small set of widely exploited vulnerabilities; a generic probe is passed to an origin, which has no SQL or login behind it and answers with a static page.
- **TLS.** Full (strict) to every origin; TLS 1.2+ floor at the edge; HSTS preload. The floor is the edge's: the CloudFront origin's own hostname accepts TLS 1.0 from a client that connects to it directly.
- **Security headers and legacy redirects** set once at the edge, applied regardless of which origin serves.
- **Always Use HTTPS** handles HTTP→HTTPS; no origin has a plain-HTTP path.

**Logging:**
- Cloudflare zone analytics and Load Balancer health cover edge and total-traffic visibility. On GCP, Cloud Run non-2xx requests, IAM admin activity, and audit logs route to a 400-day retention bucket via the security log sink in [`infra/terraform/gcp/logging.tf`](infra/terraform/gcp/logging.tf) (the default `_Default` sink only retains 30 days). The AWS and Azure origins have no request logging configured.

### Deployment Exclusions

[`tools/site-publish.filter`](tools/site-publish.filter) is the authority; this
table summarizes what it keeps off every origin:

| Excluded | Why |
|----------|-----|
| `.git/`, `.github/`, `.claude/` and every other dotted path | Repository data, CI/CD workflows, local tooling |
| `.venv/`, `__pycache__/`, `.ruff_cache/`, `dist/` | Virtual environment, caches, build output |
| `tools/`, `seo-audits/` | Internal tooling scripts and audit reports |
| `*.sh`, `*.py`, `*.pyc`, `*.pyo` | Scripts |
| `*.md`, `LICENSE` | Documentation and repo files |
| `Dockerfile`, `docker-compose.yml`, `nginx.conf`, `nginx-security-headers.conf`, `pyproject.toml` | Server and container config: useful to an attacker, useless to a visitor |
| `*.json` except the files allowlisted above | Internal data files |
| `*.bak`, `*.log`, `*.ini`, `*.sql`, `*.config`, `*-report.txt` | Backups, logs, configs, internal reports |
| `*.tfvars`, `*.tfvars.json`, `*.tfstate`, `*.tfstate.*` | Terraform variable and state files. The `.tf` sources under `infra/` are published on purpose |
| `*.pem`, `*.key`, `*.crt` | Key material (also a hard build failure, see below) |
| *(not excluded)* `.well-known/` | Explicitly **allowed** past the `- .*` catch-all. It must be public for RFC 9116 |

`tools/stage_site.sh` does not just trust the filter. After staging it searches
the output for `.env*`, `*.pem`, `*.key`, `*.crt`, `*.py`, Terraform variable
and state files and `.git`, and **fails the build** if any are present. A
sanity floor aborts if fewer than 100 files were staged (a near-empty output
means something upstream broke and would publish a hollow site).

### Docker Security

The `Dockerfile` + `nginx.conf` pair is not a side path: it **is** the GCP Cloud Run
origin, one of the three production origins. It is also what `docker-compose.yml`
runs locally, so the local container behaves like production:
- The build has two stages. The first runs `tools/stage_site.sh`; the second copies in only what that stage selected. A file the filter drops is in no layer of the shipped image
- `nginx.conf` carries request-time deny rules as a second lock, and `include`s `nginx-security-headers.conf` in every `location` block so no location can silently drop the headers (nginx *replaces* rather than inherits `add_header` when a location sets one of its own)
- `server_tokens off` suppresses nginx version disclosure

---

## Security invariants: do not undo these

Each of these is explained in more detail in a comment at the code it touches,
so start there before changing any of them.

1. **No shell in a session that reads untrusted input.**
   `update-resources.yml`, `weekly-docs-review.yml` and
   `security-impact-review.yml` each run a model over input nobody here
   controls. Each model step sets `--tools`, the whole list of built-in tools
   the session has, and those lists hold in-process tools only. Keep `--tools`
   on every such step and keep Bash off it; `--allowedTools` approves calls
   and removes no tool, and it must stay free of
   `Bash(...)` entries. `Bash(python3:*)` matches `python3 -c '<anything>'`,
   which makes every other limit on the session decorative; the same reasoning
   applies to any future `Bash(sh:*)`, `Bash(node:*)`, `Bash(perl:*)`, or
   similar. More broadly, **an entry naming a command that accepts a path is a
   filesystem-read capability**, however read-only the command looks. If a
   prompt needs Python, check in a script and allowlist that exact path.
2. **A model job names its own token and cannot mint another.** Each of those
   three passes `github_token: ${{ github.token }}` to the action, holds no
   `id-token: write`, and declares no `environment:` with any value. Without
   the input, the action trades the job's OIDC token for an App installation
   token that can write contents, pull requests and issues. `id-token: write`
   is what makes that trade possible, and an `environment:` is what every
   cloud's trust condition matches on.
3. **`persist-credentials: false` on those jobs' checkouts stays.** Otherwise
   the token checkout used sits in a file on the runner for the rest of the
   job, readable by a plain file read from any later step.
4. **In `update-resources.yml` the model and the App token live in different
   jobs.** `csoh-ci` is on the `Main` ruleset bypass list, so its token
   is a direct push to `main` however the job scopes it. It must not exist
   on a machine where the model read the web, and the job that holds it takes
   nothing from the model's job except the eight category pages, by name.
5. **The WIF subject pin stays.** GCP must require `assertion.sub` to name an
   environment (`environment:production`, `environment:qa` or
   `environment:pr-preview`, each bound to its own service account), not just
   `assertion.repository`. Repo-only trust lets every workflow in the repo, on
   every branch, mint deployer credentials. A new job that needs GCP declares
   one of those environments; never loosen the condition. `pr-preview` has no
   branch policy, so never bind that subject to a broader identity, and never
   give its service account write on the repository production deploys from.
6. **The three header locations stay in step, and CI checks all three.**
   `infra/terraform/cloudflare/rules.tf`,
   `infra/terraform/aws/cloudfront.tf`, and `nginx-security-headers.conf`.
   Change a header in one, change it in all three.
   `tools/check_edge_headers.py` asserts the edge, the CloudFront origin and
   the Cloud Run origin against `rules.tf` after every deploy. It never
   compares the three files to each other, so a header changed in one file
   and not the others is caught by the deploy that ships it, not by review.
7. **One deny-list defines what is public.** `tools/site-publish.filter` is
   applied by `tools/stage_site.sh` for the object-storage origins and by the
   `Dockerfile`'s first stage for GCP. Do not give one origin its own
   definition (a strip list in the `Dockerfile`, a second filter): the origins
   would drift apart, and nothing compares them.
8. **`tools/add_meeting.py` keeps scrubbing emails.** Zoom AI summaries name
   people by display name, and some display names are work email addresses. The
   scrub lives in `clean_text()`, which is the shared funnel for both the HTML
   and Markdown note parsers, so both paths are covered. It warns rather than
   fails, so a late-Friday publish is never blocked. **Read the warning** and
   give the person a first name if one reads better. `@csoh.org` is exempt.

### Verifying the deployed state

Terraform in a repo is just a proposal until someone runs `apply`. Three of the
controls above live in Terraform: the GCP WIF subject pin, the `www` redirect
(its target is `concat("https://csoh.org", http.request.uri.path)`, never derived
from the request, so it cannot loop), and the CloudFront response-headers
policy. Check that production matches:

```bash
terraform -chdir=infra/terraform/gcp state show \
  google_iam_workload_identity_pool_provider.github | grep attribute_condition
curl -sI http://www.csoh.org/about.html | grep -i -E 'HTTP/|^location'
python3 tools/check_edge_headers.py --samples 1 \
  --url "https://$(terraform -chdir=infra/terraform/aws output -raw cloudfront_domain)/"
```

Want: the `attribute_condition` requires the repository and allows exactly
three subjects, `environment:production`, `environment:qa` and
`environment:pr-preview`; the `www` request returns
`Location: https://csoh.org/about.html`, not a redirect to itself; and all 8
headers match on the CloudFront hostname. The AWS, Azure and GCP stacks should
plan clean. The Cloudflare stack's plan shows its DMARC, MTA-STS and TLS-RPT
records as changing on every run (see CLAUDE.md, "Two tokens"); anything else
in that plan is real. The local toolchain traps are in CLAUDE.md, "This
machine".

The Cloudflare **header** ruleset is the standing exception:
`ignore_changes = [rules]` means `apply` will not push header edits, so any
change to those values has to go in by hand in the dashboard (or by dropping the
`lifecycle` block for one apply).
See [Edge header drift is a CI gate](#edge-header-drift-is-a-ci-gate).

---

## Known gaps and accepted risks

Open items, stated plainly. Each is a decision or a piece of work that has not
been done, not something the rest of this document quietly covers.

| Item | State |
|------|-------|
| Rate limiting | There is no rate-limit rule. None is declared in `infra/terraform/cloudflare/`, so a request the edge cache cannot answer always reaches an origin. |
| Two-factor authentication on the GitHub organization | Not required by the organization (`gh api orgs/CloudSecurityOfficeHours --jq .two_factor_requirement_enabled` prints `false`). |
| The CI App's Workflows permission | `csoh-ci` holds `workflows: write` and bypasses the `Main` ruleset. Only `promote-qa.yml` asks for that permission, so only its token can change the deploy workflow on `main`, but the App's private key can mint a token that carries it. |
| Write token on a runner that renders Zoom's text | `rebuild-recaps.yml` mints the `csoh-ci` token in the job that renders the recap sources, which start as text from Zoom's API. It runs only when someone with write access pushes an edited source to the recap pull request's branch, or by hand. It fetches no outside content, but it does install Playwright on that machine. Every workflow that parses outside content keeps the token in a later job. The only outside links requested in a job that names the key are the ones `update-resources.yml` checks, before the token is minted and without reading a page's body. |
| Auto-approved pull requests | Several scheduled workflows, one of them model-written from web pages, open pull requests that `CSOH_PAT` approves and GitHub auto-merges. No person reads those diffs before they deploy. |
| A blocked security review is reported at the next daily run, not at once | `security-impact-review.yml` runs on `pull_request_target`, which GitHub allows on a public repository only while an Actions policy permits it. If that policy is missing or changed, each run ends as `startup_failure` with no job and no pull request comment. The `watch-startup` job in `pr-preview.yml` reads the run list once a day and keeps a tracking issue labeled `workflow-startup`, so a pull request opened before that run has no review and no alert yet. Nothing reports if `pr-preview.yml` is itself rejected or its schedule stops. The check is in CLAUDE.md, "The security review needs an Actions policy". |
| Private vulnerability reporting | GitHub's private reporting is off for this repository. Email is the private channel. |
| DMARC | Still `p=quarantine`, not `p=reject`. |
| MTA-STS | Still `mode: testing`, which reports and does not enforce. |
| Azure Shared Key authorization | The storage account allows it (Terraform does not disable it), so the account keys are a second write path to that origin beside the federated identity. |
| AWS root for local Terraform | Local Terraform for the AWS stack runs as the account root user. The migration off root is written up in [`infra/AWS_IDENTITY_MIGRATION.md`](infra/AWS_IDENTITY_MIGRATION.md) and has not been carried out. |
| Production deployer roles on GCP | `csoh-deployer` holds `run.admin` and `artifactregistry.writer` on the whole project, not on the production service and repository alone. |
| Request logs | Only the GCP origin keeps request logs. A request served by AWS or Azure leaves a trace only at Cloudflare. |
| Origins answer directly | All three origin hostnames answer anyone who learns them, bypassing the edge. The content is public; what a direct request skips is the WAF, the redirects and, on Azure, the security headers. The CloudFront hostname also accepts TLS 1.0, which the edge refuses. |
| Azure origin sets no security headers | Azure Blob static websites cannot emit custom response headers. That origin relies entirely on the Cloudflare edge ruleset; the other two set their own. Revisit if the origin is ever fronted by Azure Front Door or a Function. |
| Header copies are compared only after a deploy | The edge, the CloudFront origin and the Cloud Run origin are each asserted against `rules.tf` once a deploy has published. Nothing compares `rules.tf`, `cloudfront.tf` and `nginx-security-headers.conf` with each other beforehand, so a header changed in one file and not the others is live before the deploy fails. |
| Cloudflare header ruleset is inert to `terraform apply` | `lifecycle { ignore_changes = [rules] }` in `infra/terraform/cloudflare/rules.tf`, because the cloudflare v4 provider expects header blocks sorted alphabetically by name and ours are not. `tools/check_edge_headers.py` compensates by failing the deploy on live drift. On the v5 provider upgrade, remove the `lifecycle` block and the checker's run against the apex, and keep its two origin runs. |
| `http://flaws.cloud` link | Intentional. That AWS security training site only serves over HTTP. |
