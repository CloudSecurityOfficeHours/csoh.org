# Contributing a Cloud CTF

Thanks for helping us expand [ctfs.html](ctfs.html), the site's directory of cloud CTFs.

This guide covers how to add a new CTF challenge. For general contribution guidance see [CONTRIBUTING.md](CONTRIBUTING.md).

## The fast path

```bash
python3 tools/submit_ctf.py
```

The script prompts for everything (name, URL, description, hover text, section, tags), validates the URL for safety, generates the card HTML, inserts it into the correct section of `ctfs.html`, adds the CTF to the page's structured-data list, creates a git branch, and commits.

One step is left to you. The script does not write the card's `id`, and a check on the pull request fails on a card without one. Run this, commit the change it makes to `ctfs.html`, then push and open a PR:

```bash
python3 tools/stamp_card_ids.py
```

## What counts as a CTF?

A resource belongs on **ctfs.html** if users can *play it*: interactively exploit something and capture flags, or deploy a deliberately-vulnerable environment and attack it. Examples of good fits:

- Browser-based challenges (e.g. [flAWS](http://flaws.cloud/))
- Deployable vulnerable environments (e.g. [CloudGoat](https://github.com/RhinoSecurityLabs/cloudgoat), [EntraGoat](https://github.com/Semperis/EntraGoat))
- Scenario-based competitions (e.g. [Wiz Cloud Security Championship](https://www.cloudsecuritychampionship.com/))

**Not a good fit for the CTF page:**

- Passive training material (videos, slides) → add to a resources category page instead (see [CONTRIBUTING_RESOURCES.md](CONTRIBUTING_RESOURCES.md))
- Generic security tools (scanners, linters) → `resources-security-tools.html`
- Certification prep content → `resources-certifications.html`
- Closed/paid platforms where you can't self-host (unless notable, for example HackTheBox BlackSky) → usually `resources-labs-training.html`

When in doubt: if someone can point at the URL and say *"here's a thing you exploit"*, it belongs on ctfs.html.

## Sections on ctfs.html

Pick the best-fitting section:

| Section ID | When to use |
|---|---|
| `aws-ctfs` | Primarily AWS (IAM, S3, EC2, Lambda, etc.) |
| `azure-ctfs` | Primarily Azure / Entra ID |
| `gcp-ctfs` | Primarily GCP |
| `kubernetes-ctfs` | Primarily Kubernetes (any cloud) |
| `multi-cloud-ctfs` | Covers AWS + Azure + GCP in one deployment |
| `specialty-ctfs` | AI/ML, Secrets management, CI/CD pipeline security, or other niches |
| `wiz-championship` | Monthly Wiz Cloud Security Championship challenges. Reserved; use a calendar entry |
| `wiz-standalone` | Always-available Wiz CTFs outside the monthly Championship |
| `reverse-engineering-ctfs` | Reverse engineering challenges that are not cloud-specific |

`submit_ctf.py` does not offer `wiz-championship` or `reverse-engineering-ctfs`. Add a card to either by hand.

If your CTF fits multiple clouds (e.g. Kubernetes Goat runs on any cloud), pick the *primary* focus and use tags to indicate the others.

## Card format

A CTF card on ctfs.html looks like this:

```html
<a id="card-your-ctf-name" href="https://example.com/your-ctf" class="card-link" target="_blank" rel="noopener noreferrer">
    <div class="resource-card"
        data-tooltip="Extended 2-3 sentence description that appears on hover. Cover what makes it unique, who benefits, and any prerequisites.">
        <img src="img/previews/example-com-your-ctf.jpg" alt="Your CTF Name preview" class="resource-preview" loading="lazy" decoding="async">
        <h3>Your CTF Name</h3>
        <p>Short 1-sentence description.</p>
        <div class="resource-tags">
            <span class="tag ctf">CTF</span>
            <span class="tag">AWS</span>
            <span class="tag">IAM</span>
        </div>
    </div>
</a>
```

### Required

- `id`: `card-` followed by the name from the `<h3>` in lower case, with each run of characters other than letters and digits turned into one hyphen. `OWASP EKS Goat` becomes `card-owasp-eks-goat`. Site search and the table at the top of the page link to the card by this id, and a check on the pull request (`tools/stamp_card_ids.py --check`) fails when it is missing or does not match the name. `python3 tools/stamp_card_ids.py` writes it for you.
- `href`: the canonical URL
- `<h3>`: the challenge name
- `<p>`: a 1-sentence description (~15 words)
- `<span class="tag ctf">CTF</span>`: always include this as the first tag

### Recommended

- `data-tooltip`: 2-3 sentences shown on hover. Specifies what makes the CTF unique, who it's for, and any prerequisites (AWS account, Docker, Terraform, etc.)
- `<img src="img/previews/...jpg" alt="..." class="resource-preview" loading="lazy" decoding="async">` for the preview image. Leave off `onerror`. The production content security policy is `script-src 'self'`, so an inline handler never runs. CI generates the preview after the card lands, and `generate_webp.py` plus `wrap_img_webp.py` add the WebP sibling.
- Cloud + focus tags, for example `<span class="tag">AWS</span>`, `<span class="tag">IAM</span>`, `<span class="tag">Kubernetes</span>`

### Special tag classes

- `<span class="tag ctf">CTF</span>`: CTF marker
- `<span class="tag ai-security">AI/ML</span>`: AI/ML-focused CTFs
- `<span class="tag">...</span>`: all other tags

## Image preview

You don't have to generate a preview image yourself. After a pull request with a new card is merged, the housekeeping workflow runs `tools/generate_preview.py`, which:

1. Reads the card's `href`
2. Checks `preview-mapping.json` to see if a preview already exists
3. If not, uses the page's own social card image (`og:image`) when it has one, and otherwise captures a screenshot via Playwright
4. Saves it as `img/previews/<slugified-domain-path>.jpg`
5. Adds the mapping to `preview-mapping.json`
6. Adds the image to the card, if the card has none
7. Commits the image, the mapping and the card page to `main`

**Filename convention.** The slug is derived by lowercasing the domain + path and replacing non-alphanumerics with dashes. Example:

| URL | Image filename |
|---|---|
| `http://flaws.cloud/` | `flaws-cloud.jpg` |
| `https://github.com/Semperis/EntraGoat` | `github-com-semperis-entragoat.jpg` |
| `https://cloudhuntinggames.com/` | `cloudhuntinggames-com.jpg` |

Use the same filename in your card's `<img src="img/previews/....jpg">` so the preview lines up once generated. The `submit_ctf.py` script handles this automatically.

## Manual contribution (without the script)

If you'd rather edit by hand:

1. Open [ctfs.html](ctfs.html) in your editor
2. Find the right section (search for `id="aws-ctfs"`, `id="kubernetes-ctfs"`, etc.)
3. Add your card HTML just before the closing `</div></section>` of that section's `.resource-grid`
4. Give the card its `id` (see [Required](#required)), or run `python3 tools/stamp_card_ids.py`
5. Add the CTF to the page's structured data. Near the top of the file, the `ItemList` block lists every CTF on the page for search engines. Add a `ListItem` at the end of `itemListElement` with the next `position`, your `url` and your `name`, and raise `numberOfItems` by one
6. If the CTF fits a cell of the "Find a CTF by Cloud and Setup" table at the top of the page, link it there as `<a href="#card-your-ctf-name">Your CTF Name</a>`
7. Save, commit, and open a PR

Example insertion point. Look for the pattern:

```html
        <!-- AWS CTFs -->
        <section class="section" id="aws-ctfs">
            <h2>AWS CTFs</h2>
            <div class="resource-grid">
                <!-- ...existing cards... -->
                <a href="...">...</a>   ← add your new <a>...</a> right after this one
            </div>
        </section>
```

## PR checklist

Before submitting:

- [ ] URL returns HTTP 200 (or a documented expected redirect)
- [ ] Card includes the `CTF` tag as the first tag
- [ ] Card placed in the most appropriate section
- [ ] Card has its `id` (`python3 tools/stamp_card_ids.py --check` passes)
- [ ] Description is 1 sentence, under ~20 words
- [ ] Tooltip (if included) is 2-3 sentences
- [ ] No secrets or personal info in the URL or description
- [ ] The CTF is genuinely playable (not just docs or marketing)

On the pull request, CI runs:
- URL safety check (`tools/check_all_site_urls.py`)
- HTML validation and the repo gates
- Broken-link check (`lychee`)

After the merge, the housekeeping workflow normalizes URLs (strips tracking parameters, resolves redirects) and generates the preview image if it is missing.

## Questions?

- Discuss in a weekly [Zoom session](sessions.html)
- Open an [issue](https://github.com/CloudSecurityOfficeHours/csoh.org/issues)
- Email admin@csoh.org

Thanks for contributing! 🎯
