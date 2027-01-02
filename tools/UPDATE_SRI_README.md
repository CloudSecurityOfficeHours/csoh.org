# SRI Hash & Cache-Busting Automation

## What Is SRI and Why Do We Use It?

**SRI (Subresource Integrity)** is a browser security feature that protects your website's visitors. Here's the idea in plain English:

Every time someone visits csoh.org, their browser downloads files like `style.css` (which controls how the site looks) and `main.js` (which powers search and filtering). SRI adds a **fingerprint** (a cryptographic hash) to each of those files. When the browser downloads the file, it checks: "Does this file's fingerprint match what the HTML page says it should be?" If it doesn't match - maybe the file was tampered with or corrupted - the browser **refuses to use it**. This protects visitors from loading malicious code.

In our HTML, it looks like this:

```html
<link rel="stylesheet" href="/style.css?v=892ae8aa"
  integrity="sha384-UmMu+V7pIRzpjQe5g9nD/fa/7i08YXu8TIfTeY4HaXp3ZnbIZHlsFmMRkblktE/G">
```

- `integrity="sha384-..."` is the fingerprint
- `?v=892ae8aa` is a **cache-busting** parameter (explained below)

---

## What Is Cache-Busting?

Browsers **cache** (save a local copy of) CSS and JS files to make pages load faster on repeat visits. The problem: if we update `style.css`, returning visitors might still see the old cached version for days or even months.

**Cache-busting** solves this by adding a version tag to the file URL: `/style.css?v=892ae8aa`. The `?v=` value is based on the file's content - so when the file changes, the version tag changes, and the browser treats it as a brand new file and downloads the fresh version.

---


## Who writes the stamps

The fingerprint and the `?v=` tag in a page are called its stamps. Two things write them, and neither is a pull request:

1. **The deploy build.** `deploy.yml` runs `update_sri.py` in its `build` job before it stages the site, and again in the job that builds the GCP image, which starts from a fresh checkout. So the pages that are published always name the assets published with them. `deploy-qa.yml` and `pr-preview.yml` stamp their own builds the same way.
2. **Housekeeping on `main`.** `site-update-deploy.yml` runs `update_sri.py` after a push to `main` and commits the restamped pages back to `main`. That commit carries a CI-skip marker and starts no deploy. It keeps the committed HTML in step with the assets, and the deploy build does not depend on it.

No workflow commits stamps to a pull request branch.

## What a contributor does

1. Edit the asset (`style.css`, `main.js` and so on).
2. Run `python3 update_sri.py` so your local preview loads. A browser refuses a stylesheet or script whose fingerprint does not match the page, so without this step your local page loads without the file you edited.
3. Commit only the asset. Stage it by name (`git add style.css`) and leave the restamped pages out of the pull request.

The restamp rewrites one line in every page that loads the asset. Those lines are written again on `main` by the two steps above, so in a pull request they only bury the real change.

After an asset-only change is merged, the deploy log carries a notice that the build re-stamped the SRI hashes. That is the deploy build doing its job, and the published site is correct.

---

## The Script: `update_sri.py`

The `ASSETS` list at the top of [`update_sri.py`](../update_sri.py) is the source of truth for which files are stamped. Read it there; this page does not repeat it.

When run, the script:

1. Reads each asset in `ASSETS`. It exits 1 if one is missing.
2. Calculates a **SHA-384 hash** (the fingerprint) for each file.
3. Takes the first 8 hex characters of each file's **SHA-256 hash** as its `?v=` tag.
4. Scans every `.html` file under the repo root, in every subdirectory. It skips `.claude`, `.venv`, `node_modules`, `.git` and `dist`.
5. Finds each tag that loads an asset, however the path is written (bare, `./`-relative or absolute, with or without an existing `?v=`).
6. Rewrites the URL to `/<path>?v=<tag>` and sets the `integrity` attribute to the new fingerprint.
7. Removes any `crossorigin` attribute from that tag. A same-origin file does not need one.

A second run with no asset change modifies no file.

To add a new tracked asset, append one `(path, tag, attr)` tuple to `ASSETS`.
There is no per-asset regex to write; the stamping is generic over the tuple.
For example:

```python
ASSETS: List[Tuple[str, str, str]] = [
    ...
    ('my-new-widget.js', 'script', 'src'),
]
```

Then add the file to the `paths:` filters of `deploy.yml` and `site-update-deploy.yml`. Both filters are lists of filenames, and a push that touches only an unlisted file starts neither workflow.

**Any shared asset a page links to belongs in `ASSETS`.** `nginx.conf` serves
every `*.css` / `*.js` with `expires 1y; Cache-Control: public, immutable`, so an
asset referenced without a `?v=` key is pinned in browser caches for a year and
your edits never reach returning visitors.

### Running manually

```bash
python3 update_sri.py
```

The output has this shape:

```
Calculating SRI hashes...
  style.css: sha384-<hash> (v=<tag>)
  main.js: sha384-<hash> (v=<tag>)
  ...

Updating N HTML files...
  - Unchanged: 403.html
  - Unchanged: 404.html
  ...

✓ Done! Modified 0 of N files.
```

### Requirements

- [Python version and how tools are run](README.md#running-the-tools)
- Standard library only, so there is nothing to `pip install`

---

## The Workflow: `.github/workflows/site-update-deploy.yml`

Housekeeping is one workflow with many steps. Stamping is the first step of the job that commits, not a workflow of its own.

### Triggers

- **On push to `main`**, when the push touches a path in the workflow's `paths:` block. That block names every HTML page, every asset in `ASSETS`, the image directories and a few other files.
- **Manual dispatch** from the GitHub Actions tab.

It does not run on a pull request.

### What it does

Two jobs that hold no secret run first. `check-links` checks URL safety
(`check_all_site_urls.py`) and follows redirects. `capture-previews` makes preview
images for new resource cards and their WebP siblings. Then the `commit-housekeeping`
job:

1. Mints a short-lived `csoh-ci` GitHub App installation token and checks out the repo with it
2. Runs `python3 update_sri.py` to recalculate SRI hashes and `?v=` cache-busting params
3. Commits and pushes updated HTML files if hashes changed
4. **Stops here** if `check-links` failed, for example because it found an unsafe URL
5. Normalizes URLs from the destinations `check-links` recorded: strips tracking parameters, upgrades HTTP to HTTPS, resolves redirects (`normalize_urls.py --resolutions`)
6. Refreshes the `VideoObject` JSON-LD on `presentations.html` (`update_presentations_schema.py`)
7. Syncs each recap's recording link and `VideoObject` (`sync_recap_videos.py`)
8. Stamps the next session date (`sync_next_session.py`)
9. Rebuilds the meetings search index (`build_meetings_search_index.py`)
10. Copies the cloud headlines on `news.html` into `news-archive.html` (`sync_news_archive.py`)
11. Refreshes `<lastmod>` dates in `sitemap.xml` (`update_sitemap.py`)
12. Verifies every news source has a banner image (`check_news_banners.py`)
13. Takes the captured preview images that a card is waiting for, records them in the mapping, and syncs the cards to it (see [`GENERATE_PREVIEW_README.md`](GENERATE_PREVIEW_README.md))

Each step that changes a file commits and pushes it back to `main` on its own,
with a CI-skip marker so the commit doesn't re-trigger the workflow.

**This workflow publishes nothing itself.** Publishing is `deploy.yml`'s job. It builds
once and fans out to AWS, GCP, and Azure; see
[SECURITY.md → Architecture](../SECURITY.md#architecture). The one deploy
housekeeping starts is a `deploy.yml` run after it has pushed new preview
images, because the deploy build cannot generate those.

---

## Manual Hash Calculation

If you just want to check a file's hash without running the full script:

```bash
openssl dgst -sha384 -binary style.css | openssl base64 -A
```

---

## Troubleshooting

| Problem | Cause | Fix |
|---------|-------|-----|
| Local preview is unstyled, or its scripts do not run, after an asset edit | The fingerprint in the page no longer matches the file | Run `python3 update_sri.py` |
| Production renders unstyled | The asset that was served does not match the `integrity` value in the page that was served | Follow "The site looks unstyled: check SRI first" in [CLAUDE.md](../CLAUDE.md) |
| CSS not loading despite correct hash | `crossorigin="anonymous"` attribute present | Remove `crossorigin` from the HTML tags - the script does this automatically |
| Visitors seeing old styles after a CSS update | The asset is not in `ASSETS`, so its URL has no `?v=` tag and browsers keep the old copy | Add the asset to `ASSETS` |
| Workflow fails at "Mint installation token" | App private key missing/expired/revoked | Generate a new key in the `csoh-ci` GitHub App settings and update the `CSOH_CI_PRIVATE_KEY` org-level secret |

---

## Setup Requirements

### Authentication and secrets

The workflow commits back to `main` with a short-lived token from a **GitHub App** (`csoh-ci`), not a long-lived personal access token. It opens no pull requests. The full model is documented in [SECURITY.md → CI/CD Authentication](../SECURITY.md#cicd-authentication). What matters here:

| Secret | Where it lives | Purpose |
|--------|---------------|---------|
| `CSOH_CI_CLIENT_ID` | Org-level | GitHub App's Client ID (`Iv23.*`); used to mint short-lived installation tokens |
| `CSOH_CI_PRIVATE_KEY` | Org-level | GitHub App's RSA private key (PEM); used to sign the JWT for token minting |

This workflow publishes nothing, so it holds no hosting credential.
Publishing is `deploy.yml`, which authenticates to AWS, GCP, and Azure with keyless OIDC.

### Pinned GitHub Actions

All actions in the workflows are pinned to exact commit SHAs (not mutable
version tags) as a supply-chain measure. Bumps arrive as one grouped weekly
Dependabot PR (`.github/dependabot.yml`).

The canonical, up-to-date list of pinned SHAs lives in
[SECURITY.md → Pinned GitHub Actions](../SECURITY.md#pinned-github-actions).
It is not duplicated here, because a second copy just drifts. To read the live
values straight from the workflows:

```bash
grep -ho 'uses: [^ ]*@[0-9a-f]\{40\}  *# .*' .github/workflows/*.yml | sed 's/uses: //' | sort -u
```
