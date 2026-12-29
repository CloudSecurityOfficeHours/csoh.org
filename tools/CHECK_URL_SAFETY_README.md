# URL safety check

Two scripts check the URLs the site links to. `tools/check_url_safety.py` judges one URL. `tools/check_all_site_urls.py` runs the same checks over every URL on every published page.

## Quick start

```bash
# One URL
python3 tools/check_url_safety.py "https://example.com/article"

# Every URL on the site, as written. Finishes in seconds
python3 tools/check_all_site_urls.py --no-resolve

# Every URL on the site, following redirects. One request per external URL, so it takes minutes
python3 tools/check_all_site_urls.py

# Several URLs from a file, one per line
python3 tools/check_url_safety.py --batch urls.txt

# Type URLs one at a time
python3 tools/check_url_safety.py --interactive

# One URL, without following its redirects
python3 tools/check_url_safety.py --no-resolve "https://example.com/article"
```

Both scripts print their usage with `--help`. Run with no arguments, `check_url_safety.py` prints its usage, and `check_all_site_urls.py` starts the full scan. `check_all_site_urls.py` stops on an argument it does not know, so a mistyped flag does not start that scan.

## What "safe" means here

This is static analysis, not a threat-intelligence lookup. There is no malware database or reputation service behind it. `tools/check_url_safety.py` gives each URL one of three verdicts:

- **Unsafe**, which is what fails a run: the host is on the short hand-maintained `BLOCKLIST` in the same file, or the URL is not an `http` or `https` URL with a host.
- **Suspicious**, a warning for a person to read that fails nothing: any finding in the list below.
- **Safe**: nothing was found.

The findings that make a URL suspicious:

- structural red flags: a user name in front of the host (`https://github.com@203.0.113.7/` goes to the address, not to GitHub), a host that is a raw IP address in any spelling, a path that ends in an executable file extension, a run of ten or more dashes
- a host under a throwaway top-level domain (`.tk`, `.ml`, `.ga`, `.cf`, `.gq`)
- brand impersonation (one of a few brand names together with "login") and account-panic wording, anywhere in the URL
- URL shorteners and redirectors (`bit.ly`, `t.co` and the rest of `SHORTENER_DOMAINS`), which hide the real destination from a reviewer
- an `http://` link, an unusually long domain and a deep stack of subdomains
- a redirect that ends on a different host, and a URL whose redirects could not be followed

Hosts on the `WHITELIST` (github.com, aws.amazon.com and similar) skip the pattern, shortener, length and subdomain checks, and the batch and site-wide scans do not request them to follow redirects.

The blocklist, the whitelist and the shortener list hold domains and are matched against the URL's hostname as whole domains: an entry matches that domain and its subdomains, and nothing else. `github.com.account-verify.tk`, `notgithub.com` and `https://github.com@203.0.113.7/` are not github.com. `python3 tools/check_url_safety.py --self-test` proves this on planted hosts without making a request.

**Link schemes.** The site-wide scan collects `http` and `https` URLs, so it also checks every `href` on its own: a link may use `http`, `https` or `mailto`, and nothing else. A link with any other scheme (`javascript:`, `data:`, an app scheme, `file:`, `tel:`) is reported as unsafe and fails the run. The one exception is the calendar's `webcal:` subscribe link, listed whole in `ALLOWED_HREFS`. Relative links and `#fragment` links have no scheme and pass. To prove the check on planted links, run `python3 tools/check_all_site_urls.py --self-test`.

Redirects are resolved first, so the final destination is what gets judged. The check will not catch a legitimate domain that was compromised yesterday, and nothing static would. It exists for the realistic failure: a link pasted from a chat that turns out to be a shortener or a lookalike domain.

## Where it runs

| Where | When | What happens on an unsafe URL |
|---|---|---|
| `check-url-safety.yml` | Every pull request, every Monday at 06:30 UTC, and on manual dispatch | The check fails, a comment on the pull request summarizes the findings, and the full report is kept as the `site-wide-url-safety-report` artifact |
| `site-update-deploy.yml` (the housekeeping workflow) | Each push to `main` that changes site files, before URL normalization | The housekeeping run stops before normalization. The deploy is a separate workflow and is not held back |
| `normalize-urls.yml` | Before the monthly normalization pass | The run stops |

The pull request workflow has no path filter, because it is a required status check and a check that never starts never reports. Its scan step runs when the pull request changes an `.html` file. On a pull request it follows redirects only for the URLs the pull request adds. The weekly run and the run on `main` follow every URL, which is how a long-standing link that starts redirecting somewhere bad gets caught.

## The site-wide scan

`check_all_site_urls.py` reads every published page (the root pages and the page directories) and collects:

- every `href` in an `<a>` tag
- every `src` in an `<img>`, `<script>`, `<iframe>` and similar tags
- URLs written out in the text, JSON-LD included

URLs that appear only inside `<pre>`, `<code>` or an HTML comment are sample text, so they are not checked, and the report says how many were skipped.

The report gives a count and status per file, a summary, and the suspicious and unsafe URLs with the file each is in.

**Redirect resolution** is most of the run time: one HTTP request per external URL. Each URL gets at most four times the socket timeout (20 seconds by default) of wall-clock time, so a server that trickles bytes can't stall the run; one that overruns is reported as unresolved, a warning. To resolve only the URLs your branch adds (what the pull-request check does), name the base:

```bash
python3 tools/check_all_site_urls.py --resolve-added-since origin/main
```

Uncommitted and untracked pages count as added. Every URL still gets the static checks; only redirect-following is narrowed.

## Examples

The examples pass `--no-resolve`, so their output does not depend on the network. Without it the tool requests the URL first, and a request that fails adds a "Could not resolve URL" warning. A pattern warning says in words what was found.

**Safe URL:**
```bash
$ python3 tools/check_url_safety.py --no-resolve "https://github.com/org/repo"

✅ SAFE: https://github.com/org/repo

✅ This URL appears safe to add
```

**Suspicious URL:**
```bash
$ python3 tools/check_url_safety.py --no-resolve "http://192.168.1.1/login"

⚠️  SUSPICIOUS (but not blocked): http://192.168.1.1/login
  WARNINGS:
    • Uses HTTP (not HTTPS) - may be insecure
    • Suspicious pattern detected: raw IP address as the host

⚠️  Review this URL carefully before adding
```

**Blocked URL:**
```bash
$ python3 tools/check_url_safety.py --no-resolve "https://malicious-example.com/phishing"

❌ UNSAFE: https://malicious-example.com/phishing
  ERRORS:
    • Domain 'malicious-example.com' is on blocklist

⛔ This URL should NOT be added to chat-resources.html
```

The closing line names `chat-resources.html` whatever page the URL is meant for.

## Batch Mode

Create a file with one URL per line:

```text
https://wiz.io/blog/article
https://github.com/project/repo
https://docs.aws.amazon.com/guide
```

Then run:
```bash
python3 tools/check_url_safety.py --batch urls.txt
```

The output starts with these totals, then lists each URL with its verdict:
```
============================================================
Checked 3 URLs
  ✅ Safe: 3
  ⚠️  Suspicious: 0
  ❌ Unsafe: 0
============================================================
```

## Checking links from a session

Links shared in a Friday session are checked before they go onto `chat-resources.html`. Put them in a file, one per line, run `--batch`, and leave out anything reported unsafe.

## Changing what is flagged

Edit `tools/check_url_safety.py`:

- `WHITELIST`: trusted domains
- `BLOCKLIST`: domains to refuse
- `SHORTENER_DOMAINS`: the shortener list
- `THROWAWAY_TLDS`, `EXECUTABLE_EXTENSIONS`, `BRAND_NAMES` and `SUSPICIOUS_PATTERNS`: what the pattern checks look for. `suspicious_patterns()` applies them, each to the part of the URL it is about (the host, the path, or the whole URL). A new check needs a case in `--self-test` that raises it and a control that holds the same text where it means nothing

The same lists and rules are imported by `normalize_urls.py`, `resource_issue_to_card.py` and the submit tools (`submit_resource.py`, `submit_ctf.py`, `submit_news_source.py`), so a change applies to them too. Run `python3 tools/check_url_safety.py --self-test` afterwards.

To change which files are scanned or how the report reads, edit `tools/check_all_site_urls.py`.

## Exit codes

- `0`: every URL is safe, or has warnings only
- `1`: at least one URL is unsafe. `check_url_safety.py` also exits `1` when it is run with no arguments or cannot find the `--batch` file
- `2`: `check_all_site_urls.py` was given an argument it does not know

```bash
if python3 tools/check_url_safety.py "$url"; then
    echo "Safe to add"
else
    echo "Do not add"
fi
```
