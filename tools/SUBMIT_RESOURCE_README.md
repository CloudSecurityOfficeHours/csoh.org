# 🚀 Interactive Resource Submission Tool

An interactive Python script that adds a new resource card to CSOH.org. It validates the URL, writes the card into the right page, and commits it to a new branch. You push the branch and open the pull request.

## What It Does

This tool guides you through the entire process of adding a resource:

1. ✅ **Collects all required information**: interactive prompts for name, URL, description, tooltip, category, tags
2. 🔒 **Validates URL safety**: automatic checks using our URL safety validator
3. 🔁 **Refuses a duplicate**: a URL that already has a card on any `resources-<category>.html` page is rejected
4. 🖼️ **Generates a preview image (optional)**: captures one on your machine if you say yes and have Pillow installed. If you skip it, the housekeeping workflow (`site-update-deploy.yml`, which runs when a page changes on `main`) generates the preview after your pull request is merged
5. 📝 **Generates the HTML**: a resource card in the format the category pages use
6. 🔧 **Adds the card to the category page**: the card is appended to the resource grid of `resources-<category>.html`, the page for the category you chose. `resources.html` is a generated hub and holds no cards
7. 🔢 **Stamps the card id and refreshes the counts** by running `stamp_card_ids.py` and `sync_counts.py`
8. 🌿 **Creates a git branch** for your changes
9. 💾 **Commits the changes** with a descriptive message
10. 🚀 **Prints push and pull request instructions**, and offers to push for you

## Requirements

- [Python version and how tools are run](README.md#running-the-tools)
- A git clone with a clean working directory. Untracked files count as changes
- A remote named `origin` that you can push to (see the next section)
- Optional: Pillow, plus Playwright and its Chromium build, for a local preview image. Capturing one needs internet access; the rest of the script works offline until the push

## If you do not have write access: fork first

Most contributors cannot push to `CloudSecurityOfficeHours/csoh.org`. The script pushes with `git push origin <branch>`, so `origin` has to be a repository you own:

1. Fork `CloudSecurityOfficeHours/csoh.org` on GitHub.
2. Clone **your fork**, so that `origin` is the fork:

   ```bash
   git clone https://github.com/<your-username>/csoh.org.git
   cd csoh.org
   ```

3. Run the script there, and let it push or push the branch yourself.
4. Open the pull request from your fork's branch to `CloudSecurityOfficeHours/csoh.org`, branch `main`.

If you cloned the main repository and have no write access, the push in the last step fails. Add your fork as a remote and push the branch to it instead.

## Usage

```bash
python3 tools/submit_resource.py
```

Run it from inside the clone. The script takes no arguments, apart from `--self-test`, which checks its rules against planted cases and exits (see Git Integration below).

### Interactive Workflow

The script will guide you through these steps:

#### Step 1: Resource Information
```
Resource name (e.g., 'CloudGoat', 'OWASP EKS Goat'): Example Cloud Lab
```

#### Step 2: Resource URL
```
URL (must start with http:// or https://): https://example.com/cloud-lab

🔒 Validating URL security...
✅ URL is safe!
```

The check reads the URL's text (scheme, blocklist, shortener domains, suspicious patterns) and does not request the page. A URL with errors is refused. A URL with warnings asks whether to proceed. A URL that already has a card is refused, and the script names the page it is on.

The script does not read `tools/removed_resources.json`, the list of resources that were taken out of the catalog on purpose. Look there before you add something that may have been listed before.

#### Step 3: Description
```
Description: Free hands-on lab for practicing cloud incident response
in a sandbox account.
```

#### Step 4: Extended Tooltip Description
```
Tooltip description: Each scenario deploys real resources with planted
misconfigurations. Suits people who already know the console. Needs a
cloud account that you are allowed to break.
```

Press Enter to skip the tooltip.

#### Step 5: Category
```
Select the main category for this resource:
  1. CTF Challenges & Vulnerable Environments
  2. Hands-On Labs & Training Platforms
  3. Security Tools & Platforms
  ...

  Your selection: 2
```

The menu is read from `CATEGORY_META` in `tools/sync_counts.py`, so it always lists the category pages the site has.

#### Step 6: Tags
```
📋 Available Tags (select relevant ones):

  Platform Tags:
    1. AWS
    2. Azure
    3. GCP
    4. Kubernetes
    5. Multi-Cloud

  Resource Type Tags:
    6. CTF
    7. Labs & Training
    8. Tool
    ...

  Enter tag numbers separated by commas (e.g., 1,6,10)
  Recommended: 2-5 tags
  Your selection: 1,7
```

#### Step 7: Review
```
Name:        Example Cloud Lab
URL:         https://example.com/cloud-lab
Category:    Hands-On Labs & Training Platforms
Tags:        AWS, Labs & Training
Description: Free hands-on lab for practicing cloud incident response...
Tooltip:     Each scenario deploys real resources...

✅ Does this look correct? (y/n): y
```

#### Step 7.5: Preview Image (Optional)
```
🖼️  Generate preview image automatically? (y/n, default=y): n

⏭️  Skipping preview generation
   Preview will be auto-generated later by GitHub Actions
```

"Later" means after merge. The housekeeping workflow generates missing previews on `main`. It does not run on a pull request, so a pull request without a preview image is complete. If you answer yes, the image and its `preview-mapping.json` entry are added to your commit. See [GENERATE_PREVIEW_README.md](GENERATE_PREVIEW_README.md).

#### Step 8: Generation and Insertion
```
📝 Reading resources-labs-training.html...
💾 Writing updated resources-labs-training.html...
🔧 Stamping the card id and refreshing counts...
✅ Successfully updated resources-labs-training.html!
```

#### Step 9: Git Operations
```
📝 Creating git branch: add-example-cloud-lab
✅ Created branch: add-example-cloud-lab
✅ Committed changes
```

The commit holds every file the run changed: the category page, the pages and docs whose counts `sync_counts.py` refreshed, and the preview image and mapping entry if you generated one.

#### Step 10: Push and PR
```
1. Push your branch to GitHub. Without write access to the repository,
   fork it on GitHub first and push to your fork:
   git push origin add-example-cloud-lab

2. Go to GitHub and create a Pull Request:
   https://github.com/CloudSecurityOfficeHours/csoh.org/pulls
...
Would you like to push now? (y/n):
```

Answer `y` and the script runs `git push -u origin <branch>`. Then open the pull request on GitHub.


## Features

### 🔒 Automatic URL Safety Validation

Every URL is checked by `tools/check_url_safety.py`, which reads how the URL is written. It looks nothing up in a malware database or a reputation service. It checks:
- **Suspicious patterns**: phishing indicators (a user name in front of the host, a raw IP address as the host, brand or account-panic wording), an executable file extension, URL shorteners
- **Security best practices**: HTTPS usage, an unusually long domain, a deep stack of subdomains
- **Blocklist**: a short hand-maintained list of domains in the same file
- **Whitelist**: trusted sources (GitHub, AWS, Microsoft, etc.), which skip the pattern checks

If a URL fails validation:
- ❌ **Errors**: block the submission. A blocklisted domain is an error, and so is a URL that is not `http` or `https`
- ⚠️ **Warnings**: prompt for confirmation (suspicious but not blocked). Everything else the check finds is a warning

### What CI does with your pull request

On the pull request, `check-url-safety.yml` scans the URLs again and `validate-html.yml` runs the HTML gates. One of those gates is `stamp_card_ids.py --check`, which fails on a card with no `id`. The script has already stamped yours.

After merge, on `main`:

- the housekeeping workflow generates the preview image for the new card and commits it;
- the deploy build stamps the SRI hashes (the integrity values each page carries for its CSS and JavaScript files) and publishes the site.

You do not need to run any SRI or preview script yourself.

### 📋 Category Selection

Each category is its own page, `resources-<category>.html`, and the menu is
read from `CATEGORY_META` in `tools/sync_counts.py`, so it always matches the
site.

The script appends your card to that page's resource grid, leading with the
category's own tag, then runs `stamp_card_ids.py` and `sync_counts.py` so the
card gets its `id` and the counts in your branch are current. Only the card id
is gated in CI. Counts have no gate: `update-counts.yml` corrects them on
`main` if they are off.

### 🏷️ Tag System

Tags are offered in four groups:
- **Platform**: `AWS`, `Azure`, `GCP`, `Kubernetes`, `Multi-Cloud`
- **Resource Type**: `CTF`, `Labs & Training`, `Tool`, `Certification`, `Job Search`, `Newsletter`
- **Security Focus**: `Vulnerability Testing`, `Penetration Testing`, `Cloud Scanning`, `Secrets Management`, `Compliance`, `AI Security`, `IAM`, `DevSecOps`
- **Other**: `Free`, `Paid`, `Open Source`

### 🌿 Git Integration

Automatically:
- Checks for clean working directory
- Creates descriptive branch names (e.g., `add-cloudgoat`)
- Commits with clear messages
- Optionally pushes to remote
- Provides PR creation link

The script does not open the pull request.

The resource name becomes the commit subject. A name that holds a CI-skip marker (the bracketed markers GitHub reads as "run no workflows for this commit") is refused at the prompt, and again before the commit. `python3 tools/submit_resource.py --self-test` checks that rule against planted cases without prompting or running git.

## Error Handling

### Git Repository Issues
```
❌ Not in a git repository
❌ Working directory has uncommitted changes. Please commit or stash them first.
```
**Solution:** Run the script from inside the clone, and commit or stash changes first.

### URL Validation Failures
```
❌ URL validation failed:
   • Domain 'malicious-site.com' is on blocklist
```
**Solution:** Use a different, legitimate URL.

### URL Already Listed
```
⚠️  This URL is already listed on: resources-ctf-challenges.html
```
**Solution:** The resource is already on the site. If its card needs a correction, edit that page by hand.

### Category Section Not Found
```
❌ Could not find the resource grid in resources-ctf-challenges.html
```
**Solution:** The page's markup may have changed. Add the resource manually (the tool prints the card HTML first) or report the issue.


## Troubleshooting

### ImportError: No module named 'check_url_safety'
**Solution:** Run from repository root or ensure `tools/check_url_safety.py` exists.

### Permission Denied
**Solution:** Make script executable: `chmod +x tools/submit_resource.py`

### Git Push Fails
**Solution:** `origin` is a repository you cannot push to. Fork the repository, add your fork as a remote, and push the branch there. See "If you do not have write access" above.

### URL Keeps Getting Flagged
**Solution:** 
- Ensure you're using HTTPS
- Use official documentation/GitHub URLs when possible
- Avoid URL shorteners
- Contact maintainers if you believe it's a false positive

### The card has no preview image
**Solution:**
- Before merge this is expected. Previews are generated on `main`, after the pull request is merged.
- After merge, check the `site-update-deploy.yml` run in the Actions tab. It commits the image, and the deploy it starts publishes it.

## See Also

- [How to Add a Resource (Manual)](../CONTRIBUTING_RESOURCES.md) - Web-based method
- [URL Safety Checker](CHECK_URL_SAFETY_README.md) - Details on URL validation
- [Preview Image Generator](GENERATE_PREVIEW_README.md)
- [General Contributions](../CONTRIBUTING.md) - Other ways to contribute

---

**Made with ❤️ by the Cloud Security Office Hours Community**
