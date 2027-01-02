# Edge Security Header Check

Asserts that the security headers csoh.org actually serves are the ones
[`infra/terraform/cloudflare/rules.tf`](../infra/terraform/cloudflare/rules.tf) declares.

Exits non-zero on any missing or drifted header. It is a CI gate, and it exists because
Terraform cannot enforce this particular resource.

Two words used throughout: the **edge** is Cloudflare, which every visitor's request
reaches first, and an **origin** is one of the three places Cloudflare fetches the site
from (AWS S3 + CloudFront, Azure Blob, GCP Cloud Run). The **apex** is the bare
`csoh.org` hostname.

## Quick Start

```bash
python3 tools/check_edge_headers.py                                  # 40 samples of https://csoh.org/
python3 tools/check_edge_headers.py --url https://csoh.org/about.html
python3 tools/check_edge_headers.py --url https://<dist>.cloudfront.net/ --samples 1
```

Passing run (real output, about 12 seconds wall clock):

```
Checking 8 security headers from infra/terraform/cloudflare/rules.tf against https://csoh.org/
Sampling 40 cache-busted requests to reach all origins
  origins reached: aws=8, azure=17, gcp-or-unlabelled=15
  ok  Strict-Transport-Security
  ok  X-Content-Type-Options
  ok  X-Frame-Options
  ok  Referrer-Policy
  ok  Permissions-Policy
  ok  Content-Security-Policy
  ok  Cross-Origin-Opener-Policy
  ok  Cross-Origin-Resource-Policy

OK: all 8 headers match the repo across 40 request(s) to https://csoh.org/.
```

Two flags. `--url` points at any hostname: use an origin's own hostname to check that
origin directly instead of the edge. `--samples` sets how many cache-busted requests to
make, default 40, and the next section is entirely about why that number is not 1. Use
`--samples 1` when `--url` names a single origin, where there is nothing to sample.

Standard library only. No `pip install`, no Cloudflare API token: it just does plain
`GET`s and reads the response headers.

## Why this exists: the ruleset in Git is inert

The `cloudflare_ruleset.security_headers` resource (the `csoh-security-headers` ruleset
at Cloudflare) carries this, near the bottom of `rules.tf`:

```hcl
lifecycle {
  ignore_changes = [rules]
}
```

That is a deliberate workaround. The cloudflare **v4** provider expects a rule's
header blocks sorted alphabetically by name, and reads them back in that order.
Ours are in a different order, so without the block above every plan would show a
diff and an apply would end in "Provider produced inconsistent result after apply".

The cost is easy to miss: `rules` is the **only** meaningful attribute of a
`cloudflare_ruleset`. Ignoring it makes the resource inert after creation. You can
tighten the CSP in this repo, run `terraform apply`, get a clean plan, and ship
nothing. The edge keeps the old policy while the repo, the diff, and any reviewer
believe it changed.

That would be bad anywhere. It is worse here, because that ruleset is the **only**
source of these headers for the Azure origin:

| Origin | Sets these headers itself? |
|---|---|
| GCP / Cloud Run (nginx) | Yes, via [`nginx-security-headers.conf`](../nginx-security-headers.conf) |
| AWS / CloudFront | Yes, via `aws_cloudfront_response_headers_policy.security` in [`infra/terraform/aws/cloudfront.tf`](../infra/terraform/aws/cloudfront.tf). Needed because the distribution's `*.cloudfront.net` hostname is public |
| Azure Blob static website | **No.** Azure Blob static websites cannot emit custom response headers at all |

So the script closes the loop from the other end. Terraform cannot tell you the edge
drifted, so CI asks the edge directly. Drift from a forgotten apply, an ad-hoc
dashboard edit, or someone with the Cloudflare API token weakening a header now fails
the build instead of going unnoticed.

## Why 40 requests and not one

The apex is a Cloudflare load balancer over three origins, and **AWS and GCP set these
headers themselves**. An AWS-served or GCP-served
response therefore looks perfect whether the Cloudflare ruleset is correct, weakened, or
deleted outright. Only an **Azure**-served response actually exercises the ruleset, because
Azure Blob static websites cannot emit custom response headers at all.

One request that lands on AWS or GCP checks the origin that did not need guarding, not
the ruleset. A 20-request sample measured 10 GCP, 6 AWS, 4 Azure, so a single-request
gate would report green about four times in five with the edge ruleset deleted.

So the script makes `--samples` requests (default 40), each with a unique
`?__hdrcheck=` cache-buster - a cached response would just re-confirm whichever origin
answered first - and prints which origins it reached:

```
  origins reached: aws=8, azure=17, gcp-or-unlabelled=15
```

Every failure is tagged with the origin that produced it, which is the diagnostic that
matters: a failure seen **only** on `origin=azure` means the Cloudflare ruleset is the
broken part, since Azure has nothing else to fall back on. A failure on all three is
more likely a bad value in `rules.tf` itself.

The default of 40 comes from measurement, not from a binomial calculation, because
Cloudflare's steering is not independent per request: it arrives in bursts. The script's
`DEFAULT_SAMPLES` comment gives the reasoning, and these are the measurements behind it:
two consecutive 25-sample runs reached Azure **zero** times, while five consecutive
40-sample runs reached it 15, 15, 12, 7 and 11 times. Forty costs about 10 seconds.

**This is sampling, not proof, and the script says so.** Nothing here can force Cloudflare
to route a request to a chosen origin. A run that never lands on Azure has not tested the
ruleset, so a passing run that saw no Azure response prints:

```
  ! warning: no request landed on the Azure origin, which is the only
    one relying on the Cloudflare ruleset. Consider raising --samples.
```

Treat that warning as "this run proved nothing about the edge" and re-run with a higher
`--samples`. The only deterministic alternative is reading the ruleset back through the
Cloudflare API, which needs a token with ruleset permissions; the deploy path deliberately
carries only a cache-purge token (see the two-tokens section in [`CLAUDE.md`](../CLAUDE.md)),
and giving CI the broader one to check a header would hand it the ability to rewrite one.

`--samples 1` remains correct when `--url` names a single origin hostname directly: there
is one origin, so there is nothing to sample.

## What it checks

The 8 headers parsed out of the `set_security_headers` rule, by name and exact value:

`Strict-Transport-Security` · `X-Content-Type-Options` · `X-Frame-Options` ·
`Referrer-Policy` · `Permissions-Policy` · `Content-Security-Policy` ·
`Cross-Origin-Opener-Policy` · `Cross-Origin-Resource-Policy`

Nothing is configured in the script. The expected values are read from `rules.tf` at
run time, so editing a header value there is all it takes to change what CI demands.

How the comparison works:

1. **Narrow to the right rule.** The section starts at `ref = "set_security_headers"`
   so a future second rule in the same file cannot contribute headers.
2. **Parse each `headers { ... }` block** with the `HEADER_BLOCK` regex, keeping only
   blocks whose `operation` is `set`.
3. **Fetch the URL** and lowercase every response header name. A 4xx/5xx response is
   still asserted against rather than treated as an error: nginx sets these with
   `always`, so an error page carries them too.
4. **Compare with whitespace normalized** (`\s+` collapsed to a single space, then
   stripped), so reformatting a long CSP across lines does not fail CI.

## In CI

The `purge-cloudflare` job in [`deploy.yml`](../.github/workflows/deploy.yml) runs it
in three steps, after "Verify live assets match their SRI hashes". Same idea, applied to headers
instead of asset bytes: the job `needs:` all three publishers, so by the time it runs it
is checking a fully-published site.

The first run checks the edge:

```yaml
- name: Verify live security headers match the repo (edge, all origins)
  run: python3 tools/check_edge_headers.py --url https://csoh.org/
```

No `--samples` there on purpose: CI gets the default 40, and the ~10 seconds it costs is
noise next to a deploy. If you ever add `--samples` to that step, adding a smaller number
is the one direction that silently weakens the gate.

The second run, "Verify security headers at the CloudFront origin", points `--url` at
the CloudFront hostname (the repo Variable `AWS_ORIGIN_HOST`) with `--samples 1`. That
hostname is public and its requests never pass through Cloudflare, so the edge run cannot
see a CloudFront policy that is missing or stale. The expected values still come from
`rules.tf`.

The third run, "Verify security headers at the Cloud Run origin", does the same for the
Cloud Run hostname (the repo Variable `GCP_ORIGIN_HOST`), whose headers come from
`nginx-security-headers.conf` inside the image. It runs the script once for each kind
of `location` in [`nginx.conf`](../nginx.conf): the home page, a page, the search page,
a stylesheet, a script, an image, a font, two of the allowed JSON files, the sitemap, the
calendar file, a plain-text file, a missing page and a refused path. In nginx, a
`location` that sets a
header of its own drops the ones it would have inherited, so a location that does not
include the headers file serves none of them, and only a request that lands in that
location shows it.

There is no such step for Azure, which cannot set these headers and would fail by
design.

The job checks out the repo to get this script and
[`check_robots_parity.py`](check_robots_parity.py), which runs in the step after (the SRI
step above is an inline heredoc), with `persist-credentials: false`: nothing in the job
talks to git after the clone, so the credential should not be left in a file on the
runner.

## When it fails

Read the failure message literally, because the obvious fix does not work. A real run
against production with `'unsafe-inline'` added to `script-src` in `rules.tf` (values
abridged here; the script prints them in full, exit status 1):

```
FAIL: 1 header problem(s) versus what Git declares.

  - [origin=azure] Content-Security-Policy: DRIFT
      repo: default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self'; ...
      edge: default-src 'self'; script-src 'self'; style-src 'self'; ...
```

`repo:` is what `rules.tf` declares, `edge:` is what csoh.org served. The `[origin=...]`
tag says which origin answered the request that produced the problem, and identical
problems are reported once however many samples hit them.

**`terraform apply` will NOT fix this** while `ignore_changes = [rules]` is in place.
It will report a clean plan and change nothing. Two things actually work:

1. Edit the header in the **Cloudflare dashboard** so the edge matches the repo, or
2. Temporarily drop the `lifecycle` block for a single `terraform apply`, then put it
   back (expect the inconsistent-result error to reappear on the next re-apply).

A `MISSING` result for every header, tagged `[origin=azure]`, is the signature of the
failure this gate is built for: the Azure origin serves no headers of its own, so the
edge ruleset has stopped applying.

The same all-`MISSING` result when you pointed `--url` at the Azure blob endpoint
directly, with `--samples 1`, is expected and means nothing is wrong: you bypassed the
edge. Pointing `--url` at the AWS or GCP origin directly should **pass**, since both
set the headers themselves. The deploy makes that check for both (see [In CI](#in-ci)).

## Parsing constraints

The section end is matched as an actual block opener, not a substring search for
`"lifecycle"`, because comments in `rules.tf` contain that word and a substring match
would silently drop the headers after it (CSP, COOP, and CORP):

```python
end_match = re.search(r"^\s*lifecycle\s*\{", text[start:], re.MULTILINE)
```

`parse_expected_headers()` exits with an error if it parses **zero** headers, but a
partial parse is the dangerous case and nothing catches it automatically. **If you
touch `HEADER_BLOCK` or the section bounds, assert the parsed count is 8** (or whatever
`rules.tf` declares at the time):

```bash
python3 tools/check_edge_headers.py | head -1   # must say "Checking 8 security headers"
```

Two smaller shape assumptions the regex bakes in: `name`, `operation`, and `value` each
sit on their own line and appear in that order, and `re.DOTALL` is deliberately not set.
Reordering those fields in `rules.tf` breaks the parse.

## Keeping the three copies in step

The same 8 headers are declared in three places, and nothing compares the three files
with each other:

- `infra/terraform/cloudflare/rules.tf` (the edge, and the source of truth this script reads)
- `infra/terraform/aws/cloudfront.tf` (`aws_cloudfront_response_headers_policy.security`)
- `nginx-security-headers.conf` (the GCP origin)

Change one, change all three. **CI checks what all three serve**: the edge, the
CloudFront hostname and the Cloud Run hostname, each against the values in `rules.tf`.
That happens after a deploy, so a file that was left behind shows up as a failed deploy.

Sampling the apex does not cover the origins' own copies. The ruleset's `set` operation
overwrites whatever the origin sent, so a response that came back through the apex
carries the edge's values no matter which origin produced it. That is why an edge
failure shows up only on Azure, and equally why a stale CloudFront policy or a stale
`nginx-security-headers.conf` is invisible from the apex. To check one of those, aim
`--url` at the origin hostname itself with `--samples 1`, as the deploy does for
CloudFront and Cloud Run and as described under [When it fails](#when-it-fails).

## After the cloudflare v5 provider upgrade

When the **cloudflare v5 provider** upgrade lands and `ignore_changes = [rules]` can be
removed from `rules.tf`, Terraform manages the ruleset for real again, `terraform plan`
is the drift detector for the edge, and the edge step in `deploy.yml` is redundant.

Keep the script and the two origin steps. Terraform does not look at what the
CloudFront or Cloud Run hostname serves, and the Cloud Run origin's headers are not in
Terraform at all: they are a file inside the container image. Those two steps are the
only thing that compares either origin with `rules.tf`.

## See also

- [`UPDATE_SRI_README.md`](UPDATE_SRI_README.md): another "does the live site match the repo" gate in the same `purge-cloudflare` job, for asset bytes
- [`CHECK_ROBOTS_PARITY_README.md`](CHECK_ROBOTS_PARITY_README.md): the same kind of gate for `robots.txt`, in the step after this one
- [SECURITY.md](../SECURITY.md): the multi-origin architecture these headers cover
