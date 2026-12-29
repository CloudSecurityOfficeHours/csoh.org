# How to add a cloud security resource

A resource is anything that helps someone learn, practise or work in cloud security: a tool, a lab, a certification, a newsletter. This guide is the reference for adding one to the site.

A weekly workflow (`.github/workflows/update-resources.yml`) also proposes new resources. It favours well-known, well-documented sources, so the less obvious finds come from people.

## Three ways to add one

| Route | What you need | What you do |
|---|---|---|
| The form | A GitHub account | Fill in the [Resource Suggestion form](https://github.com/CloudSecurityOfficeHours/csoh.org/issues/new?template=resource_suggestion.yml). A pull request with the card is opened for you, and a maintainer reviews and merges it |
| The script | Git and Python 3 | Fork, clone your fork, run the script, push, open a pull request |
| By hand | A GitHub account | Edit the category page in the browser, as described below |

### The form route

Submitting the form starts `.github/workflows/resource-suggestion-pr.yml`. It builds the card from your answers, with your "Why add this?" text as the card's description, checks that the link loads and that the resource is not already listed, and opens a pull request that closes your issue when it merges. A maintainer reviews the pull request and may edit the wording.

Some suggestions get no pull request. The common reasons: the category is "Not sure", the link does not load for the checker, the link goes through a link shortener or fails the site's link safety check, an answer is longer than a card holds, or the resource is already in the catalog. A comment on your issue says which, and a maintainer takes it from there. The workflow runs once, when the issue is opened, so editing the issue afterwards does not start it again.

### The script route

1. Fork the repository on GitHub, then clone **your fork**. The script pushes to `origin`, and only your own fork lets you push.

   ```bash
   git clone https://github.com/YOUR-USERNAME/csoh.org.git
   cd csoh.org
   python3 tools/submit_resource.py
   ```

2. Answer the prompts: name, URL, description, hover text, category and tags.
3. The script checks the URL, writes the card onto the right category page, creates a branch and commits. It then prints the push command and where to open the pull request.

[tools/SUBMIT_RESOURCE_README.md](tools/SUBMIT_RESOURCE_README.md) has the details and the common errors.

## Adding a card by hand

### Check it is not there already

Search first. The search box on [csoh.org/resources.html](https://csoh.org/resources.html) covers every category, and a resource filed under another category is still a duplicate.

### Which file do I edit?

`resources.html` is a hub: it links to one page per category and holds no resource cards. **Add your resource to the category page, not to the hub.** The hub's contents are generated, so an edit there is overwritten.

| Category | File | Use it for |
|---|---|---|
| CTF Challenges & Vulnerable Environments | `resources-ctf-challenges.html` | Intentionally broken environments you practise attacking. A playable cloud CTF also belongs on `ctfs.html`: see [CONTRIBUTING_CTFS.md](CONTRIBUTING_CTFS.md) |
| Hands-On Labs & Training Platforms | `resources-labs-training.html` | Courses and platforms with interactive exercises |
| Security Tools & Platforms | `resources-security-tools.html` | Software that scans, protects or analyses cloud infrastructure |
| Certifications & Professional Development | `resources-certifications.html` | Certifications, bootcamps and exam preparation |
| AI Security & LLM Protection | `resources-ai-security.html` | Tools and training for securing AI and ML systems |
| Job Search & Career Development | `resources-job-search.html` | Job boards and career resources |
| Cloud Security Newsletters | `resources-newsletters.html` | Regular digests of news, research and tooling |
| Cloud Security GitHub Projects | `resources-github-projects.html` | Public repositories that practitioners use |

You do not need to touch counts, headings or the structured-data block at the top of the page: `tools/sync_counts.py` recalculates every count from the cards themselves. The one generated value you do write by hand is the card's `id`, which site search links to (see below). The form and the script write it for you, by running `tools/stamp_card_ids.py`.

### The card

Open the category page on GitHub, click the pencil icon, and find the card grid, `<div class="resource-grid">`. Copy an existing card or paste this one inside the grid, then change the details:

```html
<a id="card-your-resource-name" href="PASTE_YOUR_URL_HERE" class="card-link" target="_blank" rel="noopener noreferrer">
    <div class="resource-card" data-tooltip="Extended 2-3 sentence description that appears on hover. Cover what makes it unique, who benefits most, and any prerequisites or cost info.">
        <h3>Your Resource Name</h3>
        <p>Your resource description goes here. Keep it to 1-2 sentences explaining what it does and why it's useful.</p>
        <div class="resource-tags">
            <span class="tag ctf">CTF</span>
            <span class="tag">AWS</span>
            <span class="tag">Kubernetes</span>
        </div>
    </div>
</a>
```

- `id="card-your-resource-name"`: `card-` followed by the name from the `<h3>` in lower case, with each run of characters other than letters and digits turned into one hyphen. `OWASP EKS Goat` becomes `card-owasp-eks-goat`. A check on the pull request (`tools/stamp_card_ids.py --check`) fails when the id is missing or does not match the name, so change it when you copy an existing card. If you have a clone, `python3 tools/stamp_card_ids.py` writes it for you.
- `PASTE_YOUR_URL_HERE`: the resource's address. Use HTTPS when it exists and link the official source, not a shortener.
- `data-tooltip="..."`: a fuller description shown on hover. Write `&quot;` for a quote mark and `&amp;` for an ampersand inside it. It is optional, and you can remove the attribute.
- The `<h3>`: the resource's name.
- The `<p>`: one or two sentences on what it is and why it is useful. Write it for a reader who is new to cloud security.
- The `<span class="tag">` lines: two to five tags.

### Tags

**Resource types:** `CTF` • `Labs & Training` • `Tool` • `Certification` • `Job Search`

**Cloud platforms:** `AWS` • `Azure` • `GCP` • `Kubernetes` • `Multi-Cloud`

**Security focus:** `Vulnerability Testing` • `Penetration Testing` • `Cloud Scanning` • `Secrets Management` • `Compliance` • `AI Security` • `IAM` • `DevSecOps`

**Other:** `Free` • `Paid` • `Open Source`

Some tags have their own colour. Give the `<span>` a second class: `tag ctf` (CTF), `tag tool` (Tool), `tag lab` (Lab or Training), `tag ai-security` (AI Security), `tag certification` (Certification), `tag job` (Job Search), `tag newsletter` (Newsletter), `tag github` (GitHub). A plain `tag` is grey. The colours adapt to dark mode on their own.

### Preview images

You do not need to add one. Leave the `<img>` out of the card. After your pull request is merged, the housekeeping workflow makes a preview image for the resource (the page's own social card image when it has one, a screenshot otherwise), records it in `preview-mapping.json` and adds the image to the card.

To supply your own image, upload a JPG of about 150 KB or less to [img/previews/](img/previews/) and add one line to [preview-mapping.json](preview-mapping.json). The key is the card's address exactly as it is written in the `href`, and the value is the image path:

```json
"https://github.com/RhinoSecurityLabs/cloudgoat": "img/previews/cloudgoat-preview.jpg",
```

### Open the pull request

Commit the change to a new branch and open a pull request titled `Add [Resource Name]`. In the description, say what the resource is, which category you chose, and whether you are connected to it. [CONTRIBUTING.md](CONTRIBUTING.md#opening-a-pull-request) covers pull requests, the checks that run and what happens after the merge.

## What makes a good resource

- It helps a cloud security practitioner learn, practise or do the job.
- It is free or has a free tier. A paid resource is listed when it is worth knowing about, and tagged `Paid`.
- The link works and goes to the official source.
- The description says what it is, not how good it is. The site lists resources without ranking them.
- If it is yours or your employer's, say so in the pull request. Self-submissions are welcome when they are useful.

## The URL safety check

Every pull request is checked by `check-url-safety.yml`, which scans every URL on the site, your new one included. It is a static check of how a URL is written and where it redirects, not a malware or reputation lookup.

- **Blocked:** a link that ends, after redirects, on a domain on the maintainers' short blocklist, a link whose scheme is not `http`, `https` or `mailto`, or a link that cannot be read as a web address. Replace the URL and push again.
- **Reported, not blocked:** a URL shortener, a raw IP address, a lookalike hostname, a throwaway top-level domain, or an `http://` link. These are listed in the run's report for the reviewer. Link the real destination, not a shortener, and use the HTTPS address if there is one.

The form route is stricter: it opens no pull request for a link shortener or for a link this check would block. The script asks whether to go on when the check reports a warning.

[tools/CHECK_URL_SAFETY_README.md](tools/CHECK_URL_SAFETY_README.md) describes the checks.

## Questions

Email admin@csoh.org, join a [Friday Zoom session](https://csoh.kit.com/39feb4f397), or open an [issue](https://github.com/CloudSecurityOfficeHours/csoh.org/issues).
