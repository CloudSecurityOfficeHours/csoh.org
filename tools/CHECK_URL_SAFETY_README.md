# URL Safety Checker for Chat Resources

Before adding URLs to the site, check them for malicious patterns and security issues.

## Quick Start

**Check a single URL:**
```bash
python3 tools/check_url_safety.py "https://example.com/article"
```

**Check all URLs across the entire site:**
```bash
python3 tools/check_all_site_urls.py
```

**Check multiple URLs from a file:**
```bash
python3 tools/check_url_safety.py --batch urls.txt
```

**Interactive mode:**
```bash
python3 tools/check_url_safety.py --interactive
```

**Skip redirect resolution** (redirect-following is ON by default; this checks the URL as-is):
```bash
python3 tools/check_url_safety.py --no-resolve <url>
```

## Site-Wide URL Scanning

The `check_all_site_urls.py` script scans **all HTML files** in your site (not just chat-resources.html) and checks every URL for safety issues.

**What it scans:**
- All `href` attributes in `<a>` tags
- All `src` attributes in `<img>`, `<script>`, `<iframe>`, etc.
- Any standalone URLs in content

**Link schemes.** The scan above collects `http` and `https` URLs, so it also checks every `href` on its own: a link may use `http`, `https` or `mailto`, and nothing else. A link with any other scheme (`javascript:`, `data:`, an app scheme, `file:`, `tel:`) is reported as unsafe and fails the run. The one exception is the calendar's `webcal:` subscribe link, listed whole in `ALLOWED_HREFS`. Relative links and `#fragment` links have no scheme and pass. To prove the check on planted links, run `python3 tools/check_all_site_urls.py --self-test`.

**Report includes:**
- Per-file URL counts and status
- Comprehensive summary with percentages
- Detailed suspicious and unsafe URL lists
- File-by-file breakdown of issues

This is automatically run by the `check-url-safety.yml` workflow on every pull request that changes HTML files. It also runs as a blocking gate in `site-update-deploy.yml` (before normalization and deploy) and `normalize-urls.yml` (before URL normalization).

**Redirect resolution** is most of the run time: one HTTP request per external URL. Each URL gets at most four times the socket timeout (20 seconds by default) of wall-clock time, so a server that trickles bytes can't stall the run; one that overruns is reported as unresolved, a warning. To resolve only the URLs your branch adds (what the pull-request check does), name the base:

```bash
python3 tools/check_all_site_urls.py --resolve-added-since origin/main
```

Uncommitted and untracked pages count as added. Every URL still gets the static checks; only redirect-following is narrowed.

## What It Checks

- ✅ **URL Format** - Valid HTTP/HTTPS URLs only
- ⚠️ **HTTP vs HTTPS** - Warns if not using HTTPS
- 🚫 **IP Addresses** - Flags raw IP addresses (potential malware)
- 🚫 **Suspicious Patterns** - Phishing indicators and free TLDs (regex-based). URL shorteners are matched separately, via an exact-domain list (`SHORTENER_DOMAINS`: bit.ly, t.co, ...).
- 🚫 **Blocklist** - Known malicious domains
- ✅ **Whitelist** - Trusted domains (github.com, aws.amazon.com, etc.)
- ⚠️ **Long Domains** - Unusually long domain names
- ⚠️ **Many Subdomains** - Excessive subdomain levels

The blocklist, the whitelist and the shortener list hold domains and are matched against the URL's hostname as whole domains: an entry matches that domain and its subdomains, and nothing else. `github.com.account-verify.tk`, `notgithub.com` and `https://github.com@203.0.113.7/` are not github.com. `python3 tools/check_url_safety.py --self-test` proves this on planted hosts without making a request.


## Examples

**Safe URL:**
```bash
$ python3 tools/check_url_safety.py "https://github.com/org/repo"
✅ SAFE: https://github.com/org/repo
✅ This URL appears safe to add
```

**Suspicious URL:**
```bash
$ python3 tools/check_url_safety.py "http://192.168.1.1/login"
⚠️  SUSPICIOUS (but not blocked): http://192.168.1.1/login
  WARNINGS:
    • Uses HTTP (not HTTPS) - may be insecure
    • Suspicious pattern detected: IP address
⚠️  Review this URL carefully before adding
```

**Blocked URL:**
```bash
$ python3 tools/check_url_safety.py "https://malicious-example.com/phishing"
❌ UNSAFE: https://malicious-example.com/phishing
  ERRORS:
    • Domain 'malicious-example.com' is on blocklist
⛔ This URL should NOT be added to chat-resources.html
```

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

Output:
```
============================================================
Checked 3 URLs
  ✅ Safe: 3
  ⚠️  Suspicious: 0
  ❌ Unsafe: 0
============================================================
```

## Customization

Edit `tools/check_url_safety.py` to:

- **Add to whitelist** - Add trusted domains to `WHITELIST` list
- **Add to blocklist** - Add known bad domains to `BLOCKLIST` list
- **Adjust patterns** - Modify `SUSPICIOUS_PATTERNS` regex list
- **API integration** - Add Google Safe Browsing or VirusTotal API calls

## Workflow

1. **Collect URLs** from Zoom chat sessions
2. **Run safety check** on all URLs (automated by the unified workflow)
3. **Review warnings** for suspicious URLs (see PR checks)
4. **Add safe URLs** to `chat-resources.html`
5. **Document decisions** for future reference

## Exit Codes

- `0` - URL is safe
- `1` - URL is unsafe or has critical errors

This makes it easy to use in scripts or rely on the automated workflow:

```bash
if python3 tools/check_url_safety.py "$url"; then
    echo "Safe to add"
else
    echo "Do not add"
fi
```
