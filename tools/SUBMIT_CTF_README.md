# 🎯 Interactive CTF Submission Tool

Interactive script for adding a new CTF challenge to [ctfs.html](../ctfs.html).

## What It Does

1. ✅ Collects CTF name, URL, description, tooltip, section, tags
2. 🔒 Validates URL safety (via `check_url_safety.py`). The check reads the URL's text and does not request the page
3. 📝 Generates a card in the exact format used on `ctfs.html`
4. 🎯 Inserts it into the right section (`aws-ctfs`, `kubernetes-ctfs`, etc.), after that section's last card
5. 🧾 Adds the CTF to the page's JSON-LD `ItemList` (the structured data search engines read) and raises its `numberOfItems`
6. 🖼️ Optionally generates a preview screenshot (via `generate_preview.py`)
7. 🌿 Creates a git branch and commits `ctfs.html`
8. 🚀 Offers to push and gives you the PR URL

## What it leaves to you

- **The card's id.** Every card carries `id="card-<slug of its title>"`, and the pull request check `stamp_card_ids.py --check` (in `validate-html.yml`) fails on a card without one. The script does not stamp it. Run the stamper and commit what it changed, then push. If you let the script push for you, push again afterwards:

  ```bash
  python3 tools/stamp_card_ids.py
  git add ctfs.html
  git commit -m "Stamp the new card's id"
  ```

- **The map at the top of the page.** The "Find a CTF by Cloud and Setup" table links to each card by that id. The script does not add the new CTF to it. If the CTF fits a cell, add it there by hand.
- **Duplicates.** The script does not look for a card that already links the same URL. Search `ctfs.html` first.
- **The preview image.** The commit holds `ctfs.html` only. An image you generated locally, and its `preview-mapping.json` entry, stay uncommitted. You can leave them out: after the merge, the housekeeping workflow (`site-update-deploy.yml`, which runs when a page changes on `main`) generates any missing preview.

## Requirements

- [Python version and how tools are run](README.md#running-the-tools)
- Clean git working directory
- A remote named `origin` that you can push to. Without write access to `CloudSecurityOfficeHours/csoh.org`, fork it and clone your fork, so that `origin` is the fork
- Optional: `playwright` + `Pillow` for local preview generation
  ```bash
  pip install playwright Pillow
  playwright install chromium
  ```

## Usage

```bash
python3 tools/submit_ctf.py
```

Everything you type is escaped before it goes into the card, so a name or description holding `<`, `&` or a quote stays text. A name that holds a CI-skip marker (the bracketed markers GitHub reads as "run no workflows for this commit") is refused at the prompt, because the name becomes the commit subject.

Check the card builder and the name rule against planted cases (prompts for nothing, runs no git):

```bash
python3 tools/submit_ctf.py --self-test
```

You'll be prompted through each step. Here's a minimal example session:

```
🎯 CSOH CTF Submission Tool
✅ Git repository is clean

Step 1: CTF Name
CTF name: EntraGoat

Step 2: URL
Challenge URL: https://github.com/Semperis/EntraGoat
🔒 Validating URL...
✅ URL is safe

Step 3: Short Description
Description: Six vulnerable Entra ID attack-path scenarios with solutions.

Step 4: Tooltip Description (Optional)
Tooltip: From Semperis. Deploys a vulnerable Entra ID environment via PowerShell + Node.js UI.

Step 5: Section Placement
  1. AWS CTFs
  2. Azure CTFs
  3. GCP CTFs
  4. Kubernetes CTFs
  5. Multi-Cloud CTFs
  6. AI, Secrets, and CI/CD CTFs
  7. Standalone Wiz CTFs (always-available)
Your selection: 2

Step 6: Tags
  1. AWS   2. Azure   3. GCP   4. Kubernetes   5. Multi-Cloud
  6. IAM   7. Containers   8. Serverless   ...
Your selection: 2,6

📋 Review
Name:        EntraGoat
URL:         https://github.com/Semperis/EntraGoat
Section:     Azure CTFs
Tags:        CTF, Azure, IAM
...

✅ Looks correct? (y/n): y
🖼️  Generate preview image locally? (y/n, default=y): y
...

✅ Updated ctfs.html
✅ Committed on branch: add-ctf-entragoat

Push now? (y/n): y
✅ Pushed.
   https://github.com/CloudSecurityOfficeHours/csoh.org/compare/add-ctf-entragoat?expand=1
```

## Sections

| # | Section | For |
|---|---|---|
| 1 | `aws-ctfs` | AWS-focused (IAM, S3, Lambda, etc.) |
| 2 | `azure-ctfs` | Azure / Entra ID |
| 3 | `gcp-ctfs` | GCP |
| 4 | `kubernetes-ctfs` | Kubernetes (any cloud) |
| 5 | `multi-cloud-ctfs` | AWS + Azure + GCP in one |
| 6 | `specialty-ctfs` | AI/ML, Secrets, CI/CD |
| 7 | `wiz-standalone` | Always-available Wiz CTFs |

The script only offers the sections listed above. Two more sections of the page hold cards and are edited directly in `ctfs.html`: the monthly Wiz Championship block (`wiz-championship`) and Reverse Engineering CTFs (`reverse-engineering-ctfs`).

## Tags

- `CTF` - always included automatically as the first tag
- Cloud tags: `AWS`, `Azure`, `GCP`, `Kubernetes`, `Multi-Cloud`
- Focus tags: `IAM`, `Containers`, `Serverless`, `Recon`, `Incident Response`, `Reverse Engineering`, `IaC`, `Secrets Management`, `CI/CD`, `AI/ML`, `Cloud Security`

Pick 1-3 tags beyond `CTF`.

## See Also

- [CONTRIBUTING_CTFS.md](../CONTRIBUTING_CTFS.md) - full contribution guide
- [SUBMIT_RESOURCE_README.md](SUBMIT_RESOURCE_README.md) - sibling tool for general resources
- [GENERATE_PREVIEW_README.md](GENERATE_PREVIEW_README.md) - how preview images are generated
