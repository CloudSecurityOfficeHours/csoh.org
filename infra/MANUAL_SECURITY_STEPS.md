# Manual security steps: things the repo cannot do for itself

Everything in this file needs a credential, a dashboard, or a registrar login, so it
cannot be committed and CI cannot apply it. The sections are ordered by real risk
reduction, not by effort.

> ## What is open
>
> | Section | State |
> |---|---|
> | 1. Terraform applies that carry security settings | live; the commands in the section check each one |
> | 2. DMARC enforcement | at `p=quarantine`. **Open:** the move to `p=reject` (2b) |
> | 3. CAA records | live, and in Terraform state |
> | 4. DNSSEC | zone signed and delegated. Nothing to do, and nothing to submit |
> | 5. Cloudflare managed robots.txt | injection disabled; the deploy gates on parity |
> | 6. MTA-STS and TLS-RPT | live in `mode: testing`. **Open:** the move to `mode: enforce` |
> | 7. Origin exposure | a standing decision, not a task |
>
> The two open items wait on reading reports, not on a date. Move DMARC to `p=reject`
> once the aggregate reports show every legitimate sender authenticating (2b), and
> MTA-STS to `mode: enforce` after a full `max_age` window of clean TLS-RPT reports (6).

The sections that are live are kept for their verification commands, because that is
the part that decays. Re-run the commands rather than trusting this file: several of
these fail silently if a record is malformed, and a runbook is only as true as its last
check.

> ## Apply Terraform BEFORE you push
>
> Docs such as `how-csoh-org-is-secured.html`, `cloud-deployment.html`, `terraform.html`
> and `SECURITY.md` describe the security posture in the present tense. A change to them
> is true of the repository the moment it is committed, and true of production only when
> the corresponding `terraform apply` has run.
>
> Pushing to `main` triggers a deploy that publishes those pages. Push first and the site
> is briefly asserting a security claim that does not yet hold, on pages whose entire
> premise is that a reader can verify them with `curl`. Apply first, then push.

---

## 1. Terraform applies that carry security settings

All three are live. This section is kept for what each one sets and how to check it.

| Stack | What it sets | Verified by |
|---|---|---|
| **GCP** (1a) | the Workload Identity trust | live `attributeCondition` names exactly the three environment subjects; the production, QA and preview deploys still authenticate |
| **Cloudflare** (1b) | the `www` redirect | `curl -sI http://www.csoh.org/about.html` returns `Location: https://csoh.org/about.html` |
| **AWS** (1c) | CloudFront's own security headers | `check_edge_headers.py --url https://<dist>.cloudfront.net/ --samples 1` returns all 8 matching |

The AWS, Azure and GCP stacks plan clean; see 1c for the one AWS argument that must stay
out to keep it that way. The Cloudflare stack's plan shows its DMARC, MTA-STS and TLS-RPT
records as changing on every run (CLAUDE.md, "Two tokens"), so scope applies there with
`-target=`.

#### Before you start: the local toolchain

Terraform must be a native arm64 build, `AWS_EC2_METADATA_DISABLED=true` must be
exported, and a wedged run is cleared with `force-unlock`, never `-lock=false`. The
symptoms and the reasons are in CLAUDE.md, "This machine", which is the one place they
are kept. One rule belongs to this runbook: use the Terraform version that wrote the
current state, because a newer one can change the state format irreversibly.

### 1a. GCP: the Workload Identity trust names environments

Without the subject pin, any workflow in the repo, on any branch, could mint credentials
for `csoh-deployer` (`roles/run.admin` + `roles/artifactregistry.writer`).

```bash
terraform -chdir=infra/terraform/gcp apply
```

Verify two ways. The live config carries the repository and the three environment
subjects, and nothing else:

```bash
gcloud iam workload-identity-pools providers describe github-provider \
  --project=csoh-org-495800 --location=global \
  --workload-identity-pool=github-pool --format="value(attributeCondition)"
```

returns

```
assertion.repository == 'CloudSecurityOfficeHours/csoh.org' && (assertion.sub == 'repo:CloudSecurityOfficeHours/csoh.org:environment:production' || assertion.sub == 'repo:CloudSecurityOfficeHours/csoh.org:environment:qa' || assertion.sub == 'repo:CloudSecurityOfficeHours/csoh.org:environment:pr-preview')
```

and each deployer's binding is a single `principal://.../subject/repo:...:environment:<name>`
rather than a `principalSet://.../attribute.repository/...` matching the whole repo.
`csoh-deployer` is bound to `production`, `csoh-deployer-qa` to `qa` and
`csoh-deployer-preview` to `pr-preview`:

```bash
gcloud iam service-accounts get-iam-policy \
  csoh-deployer@csoh-org-495800.iam.gserviceaccount.com --project=csoh-org-495800
```

More usefully, a normal deploy authenticating confirms the trust does not break the real
publish path. To confirm the gate actually
*bites*, add a throwaway workflow with `id-token: write` and no `environment:`, attempt
the same auth, watch it be rejected, and delete it.

> If a future workflow genuinely needs cloud credentials, it **must** declare one of the
> federated environments: `production` on any of the three clouds, or `qa` or
> `pr-preview` on GCP only. `pr-preview` has no branch policy, so never bind that subject
> to an identity that can do more than manage the preview service.

### 1b. Cloudflare: the www redirect cannot loop

This stack needs two things that the others do not: the Terraform API token, which is
not the cache-purge token CI uses, and seven `-var` values.

**The token.** The cache-purge token cannot read the zone, the rulesets, or the load
balancer. Using it fails with `Authentication error (10000)` and
`Unauthorized to access requested resource (9109)`, which reads like a broken config but
is purely a scope problem. It lives only in the Actions secret, so it is not on this
machine at all. The Terraform token is kept in the gitignored `.env` as
`CLOUDFLARE_TF_API_TOKEN`. Cloudflare gates each ruleset phase behind its own permission
group, so a partially-scoped token fails a couple of resources at a time across several
runs. The complete set is tabulated in
[README.md](README.md#there-are-two-cloudflare-tokens-and-they-are-not-interchangeable).

**The variables.** They are identifiers rather than secrets, but re-deriving them means
pulling Terraform state and querying the GitHub API, so they are recorded here:

| Variable | Where it comes from |
|---|---|
| `account_id` | Cloudflare dashboard, or the `account_id` on any LB pool in this stack's state |
| `zone_id` | the `CLOUDFLARE_ZONE_ID` repo Variable |
| `aws_origin_host` | `terraform -chdir=../aws output -raw cloudfront_domain` |
| `gcp_origin_host` | `terraform -chdir=../gcp output -raw cloud_run_service_url`, scheme stripped |
| `azure_origin_host` | `terraform -chdir=../azure output -raw static_website_host` |
| `gcp_qa_origin_host` | `terraform -chdir=../gcp output -raw cloud_run_qa_service_url`, scheme stripped |
| `qa_allowed_emails` | the addresses allowed through the Access login on `qa.csoh.org`; a JSON list in its `TF_VAR_` form |

Put them in the gitignored `.env` as `TF_VAR_account_id` and friends and Terraform picks
them up with no flags. Otherwise pass each with `-var`, as in the bootstrap command in
[README.md](README.md).

```bash
CLOUDFLARE_API_TOKEN="$CLOUDFLARE_TF_API_TOKEN" terraform -chdir=infra/terraform/cloudflare apply \
  -target=cloudflare_ruleset.redirects
```

`-target=` limits the apply to the one ruleset that holds the `www` rule. Without it the
plan also takes in the DMARC, MTA-STS and TLS-RPT records, which show as changing on every
run, and `cloudflare_zone_settings_override`, which carries live TLS dials (`ssl`,
`min_tls_version`, `tls_1_3`). An unscoped apply would rewrite production mail and TLS
settings as a side effect of fixing a redirect.

**Read this plan before confirming.** The ruleset holds every redirect on the zone, not
only the `www` one, so the plan lists them all. Expect a change to the `www_to_apex` rule
and nothing else. Terraform prints a warning that `-target` is in effect; that is expected.

Verify:

```bash
curl -sI http://www.csoh.org/about.html | grep -i '^location:'
```

Want `Location: https://csoh.org/about.html`. Anything starting `http://` is the redirect
loop (a 301 back to the URL just requested), and means the rule has been reverted or
overridden at the edge.

### 1c. AWS: the CloudFront origin sets its own security headers

```bash
terraform -chdir=infra/terraform/aws apply
```

The apply adds `aws_cloudfront_response_headers_policy.security` and attaches it to
`aws_cloudfront_distribution.site`. Two other resources may show in a diff like it without
being drift, which is worth knowing before reading one:

- `aws_iam_role_policy.publisher` and `aws_s3_bucket_policy.site` can show as updating
  with their `policy` "known after apply" and **zero concretely changed fields**. Their
  `aws_iam_policy_document` data sources reference the distribution, so Terraform defers
  re-rendering them whenever the distribution changes. They come back identical. Confirm
  with `terraform show -json <plan>` if you want to check rather than trust.

**Do not add `viewer_certificate.minimum_protocol_version`.** With
`cloudfront_default_certificate = true`, CloudFront pins the viewer protocol to `TLSv1`
and ignores the argument, so the plan can never converge: the distribution sits
permanently in the diff and drags the two policy resources above with it. A stack that
always reports changes trains whoever runs it to skim the diff, which is precisely how
genuine drift goes unnoticed (the same failure shape as the Cloudflare `ignore_changes`
trap, from the other direction). Visitors negotiate TLS with Cloudflare, which enforces
the 1.2 floor. The distribution's own hostname is public, though, so a client that
connects to it directly can negotiate TLS 1.0. The content is public and the
response-headers policy still applies there, so this is an accepted gap (section 7),
not a path to anything private. Do not "fix" it by requesting an ACM certificate for a
hostname nothing uses.
`infra/terraform/aws/cloudfront.tf` keeps the full reasoning in a comment, including the
one condition that makes it load-bearing: if this distribution ever moves to an ACM
certificate on a real hostname, add `minimum_protocol_version = "TLSv1.2_2021"` in the
same change.

CloudFront distribution updates take a few minutes to propagate.

Verify against the distribution hostname directly (get it from
`terraform -chdir=infra/terraform/aws output cloudfront_domain`):

```bash
python3 tools/check_edge_headers.py --url https://<dist>.cloudfront.net/ --samples 1
```

Want `OK: all 8 headers match the repo across 1 request(s) to
https://<dist>.cloudfront.net/.` and, above it, `origins reached: aws=1`. Pass
`--samples 1` when pointing at a single origin: the default is 40 cache-busted requests, which only earns its cost against
the apex, where there are three origins to land on.

> **What CI does and does not check.** The `purge-cloudflare` job runs
> `check_edge_headers.py` in three steps: against `https://csoh.org/`, which asserts the
> *edge* ruleset; against the CloudFront hostname with `--samples 1`, which asserts
> `aws_cloudfront_response_headers_policy.security`; and against the Cloud Run hostname,
> once for each kind of nginx `location`, which asserts `nginx-security-headers.conf` as
> the image serves it. All three compare against the values in `rules.tf`. Nothing
> compares the three files with each other before a deploy. Change one, change all three.
>
> Against the apex the checker samples 40 requests precisely because only Azure-served
> responses actually exercise the Cloudflare ruleset (AWS and GCP set the headers
> themselves), and Cloudflare's steering arrives in bursts rather than evenly. It prints
> which origins it reached and warns when Azure never came up, because a pass that never
> reached Azure did not test the thing it claims to.
>
> The Azure origin cannot pass the check on its own hostname, and that is expected and
> unavoidable: Azure Blob static websites cannot emit custom response headers at all, so
> Azure depends entirely on the edge. See step 7 if you want to close that gap.

---

## 2. DMARC: enforcement, not `p=none`

**Current state**, from `dig +short TXT _dmarc.csoh.org` and
`dig +short TXT csoh.org`:

```
_dmarc.csoh.org   "v=DMARC1; p=quarantine; sp=quarantine; pct=100; rua=mailto:325e7f2d0aeb4bf097745889b5b2dd23@dmarc-reports.cloudflare.net,mailto:admin@csoh.org"
csoh.org          "v=spf1 include:_spf.google.com ~all"
```

Exactly one `_dmarc` TXT record is returned, which is the thing to check (see the import
note below for why two would be worse than none).

Why not `p=none`: with SPF and DKIM published correctly, `p=none` tells every receiving
mail server to deliver failures anyway, so anyone can send mail as `admin@csoh.org` and
have it land in inboxes. That address is the RFC 9116 contact in
`/.well-known/security.txt`, so a forged "send the PoC here instead" reply to a
vulnerability reporter is entirely plausible, and the site publishes a mailing list to a
large practitioner audience.

### Who actually sends as csoh.org

**Four** DKIM selectors are published, not one:

```bash
dig +short TXT google._domainkey.csoh.org    # Google Workspace
dig +short CNAME cka._domainkey.csoh.org     # the Kit newsletter, a CNAME to Kit's key
dig +short CNAME cka2._domainkey.csoh.org    # the Kit newsletter, its second key
dig +short TXT default._domainkey.csoh.org   # a sender not yet identified, signs as csoh.org
```

The selectors beyond Google's matter. DMARC passes if **either** SPF or DKIM aligns and passes - not
both. So a sender that signs with a valid DKIM signature for `csoh.org` survives
enforcement even though the SPF record lists only Google. That is what makes quarantine
low-risk here rather than a gamble on the newsletter.

Read the aggregate reports before going further to `reject` (Cloudflare dashboard →
**Email Security → DMARC Management**). They are the only source that shows what is
*actually* sending and whether it authenticates; everything above is inference from DNS.

### 2a. Quarantine

The record is managed in Terraform, in
[`terraform/cloudflare/dns_mail.tf`](terraform/cloudflare/dns_mail.tf), with the reasoning
for each tag inline. It sets:

```
v=DMARC1; p=quarantine; sp=quarantine; pct=100; rua=mailto:325e7f2d0aeb4bf097745889b5b2dd23@dmarc-reports.cloudflare.net,mailto:admin@csoh.org
```

Aggregate reports go to two places: Cloudflare's DMARC service and `admin@csoh.org`.

Deliberately *not* included: `adkim=s` / `aspf=s` (strict alignment is a separate tightening and should not ride along
with an enforcement change), and `ruf=` (forensic reports are ignored by most receivers
and can carry recipient PII).

> #### Import a hand-made record before the first apply
>
> A record created through the dashboard is unknown to Terraform, so a plain `apply`
> **creates a second one**. Cloudflare will happily hold two TXT records at the same name,
> and a domain publishing two DMARC records is treated by every receiver as publishing
> **none at all** - RFC 7489 says to ignore the domain's policy entirely rather than
> guess. That is strictly worse than `p=none`, with no error anywhere and a plan that looks
> like it worked.
>
> The `_dmarc` record is already in state. The step, for any record made by hand:
> resolve the existing record's ID (needs the Terraform token from
> [README.md](README.md#there-are-two-cloudflare-tokens-and-they-are-not-interchangeable),
> which has DNS Edit),
>
> ```bash
> curl -s -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" "https://api.cloudflare.com/client/v4/zones/9bba25b9d72c820bda69e692e8f9a41d/dns_records?type=TXT&name=_dmarc.csoh.org" | python3 -c "import json,sys; r=json.load(sys.stdin)['result']; print(r[0]['id'] if len(r)==1 else f'EXPECTED 1 RECORD, FOUND {len(r)} - fix that first')"
> ```
>
> then import it (this needs the same `-var` values as any other command in this stack),
>
> ```bash
> terraform -chdir=infra/terraform/cloudflare import cloudflare_record.dmarc 9bba25b9d72c820bda69e692e8f9a41d/<record-id>
> ```
>
> and confirm `plan` shows **1 to change, 0 to add** before applying.
>
> **The rule generalises (section 3 needs it too):** any record in this zone that was
> created by hand must be imported before the first `apply` that touches it, and a `plan`
> proposing *add* for something that already exists is the signal to stop.

Verify:

```bash
dig +short TXT _dmarc.csoh.org
```

Want exactly one line, containing `p=quarantine`. Two lines would mean an import was
skipped and DMARC is switched off entirely - delete the duplicate in the dashboard
immediately.

### 2b. Move to reject (open)

The one part of section 2 still open. It waits on the aggregate reports showing every
legitimate sender authenticating, not on a date. Change
`p` and `sp` to `reject` in `dns_mail.tf` and apply. The record is Terraform-managed and in
state, so this is a one-line diff and a normal review, with no import step.

**SPF is a separate decision, not part of this step.** The apex is
`v=spf1 include:_spf.google.com ~all`, and tightening `~all` to `-all` carries a different
risk than the DMARC change: the sender behind the `default` selector is not in the SPF record, and some
receivers weight an SPF hard fail on its own, independently of DMARC. Identify that sender
from the aggregate reports first. If it is the Kit newsletter sending as `@csoh.org`, the
right fix is to add its SPF include, not to leave `~all` in place forever.

---

## 3. CAA records: constrain who may issue certificates for csoh.org

The records were created with the Cloudflare dashboard's "add recommended CAA records"
helper and imported into Terraform. Without CAA, every publicly trusted CA, roughly
fifty, can issue for this domain. HSTS preload does not help: a preloaded domain still
trusts any publicly trusted chain.

Eleven records are live, Cloudflare's full supported-CA set:

| Tag | Values |
| --- | --- |
| `issue` | comodoca.com, digicert.com, letsencrypt.org, pki.goog, ssl.com |
| `issuewild` | the same five |
| `iodef` | mailto:admin@csoh.org |

That set is correct and safe. In particular `letsencrypt.org` appears under **`issuewild`**,
which is what matters: Universal SSL issues a wildcard here (`*.csoh.org`, `csoh.org`), and
once any `issuewild` record exists it governs wildcard issuance completely, with the
`issue` records no longer applying to wildcards. An `issuewild` set omitting the real
issuer would forbid the certificate the site runs on, and nothing would break until a
renewal was silently refused weeks later. (Having no `issuewild` at all is also valid,
and then `issue` covers wildcards too; `issuewild ";"`, which denies wildcards outright,
is never valid here.)

Five CAs is more permissive than a minimal pin naming only Let's Encrypt, deliberately.
Cloudflare chooses and rotates the issuing CA itself and on the Free plan there is no
setting to fix it, so a narrow pin fails at renewal time rather than at apply time. Five
instead of fifty is where nearly all the benefit is.

### They are under Terraform

[`terraform/cloudflare/dns_caa.tf`](terraform/cloudflare/dns_caa.tf) declares all eleven,
mirroring the live values exactly, and all eleven are in state. Records not yet in state
would be duplicated by any `terraform apply` in this stack; `dig +short CAA csoh.org`
returning eleven lines rather than twenty-two is the empirical confirmation that the
imports took.

**The general rule:** anything in this zone that was created through the dashboard has to
be imported before the first `apply` that touches the stack. That applies to any CAA
record added by hand, and the generator below is kept for exactly that case.

Generate the import commands (needs the Terraform token, which has DNS Read):

```bash
curl -s -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" "https://api.cloudflare.com/client/v4/zones/9bba25b9d72c820bda69e692e8f9a41d/dns_records?type=CAA&per_page=100" | python3 -c '
import json,sys
ZONE="9bba25b9d72c820bda69e692e8f9a41d"
KEYS={"comodoca.com":"comodoca","digicert.com; cansignhttpexchanges=yes":"digicert","letsencrypt.org":"letsencrypt","pki.goog; cansignhttpexchanges=yes":"pkigoog","ssl.com":"sslcom"}
d=json.load(sys.stdin)
if not d.get("success"): sys.exit("API error: %s" % d.get("errors"))
n=0
for r in d["result"]:
    tag=r["data"]["tag"]; val=str(r["data"]["value"])
    if tag=="iodef": addr="cloudflare_record.caa_iodef"
    else:
        k=KEYS.get(val)
        if not k: print("# UNMAPPED, add to locals first: %s %s" % (tag,val)); continue
        addr="cloudflare_record.caa_%s[\"%s\"]" % (tag,k)
    print("terraform -chdir=infra/terraform/cloudflare import %s%s%s %s/%s" % (chr(39),addr,chr(39),ZONE,r["id"])); n+=1
print("# %d commands (expect 11)" % n, file=sys.stderr)
'
```

Review the output, then run the commands. Afterwards `terraform plan` must show **no
changes for any `caa_` resource**. If it wants to
create them, the import did not take - stop, because applying then doubles every record.

> ### Do NOT add `issuewild ";"`
>
> Nothing here needs a wildcard by name, which makes denying wildcards look safe. It would
> break certificate renewal and eventually take TLS down.
>
> Cloudflare Universal SSL issues a **wildcard** certificate for this domain. Check for
> yourself:
>
> ```bash
> openssl s_client -connect csoh.org:443 -servername csoh.org </dev/null 2>/dev/null | openssl x509 -noout -text | grep -A2 "Subject Alternative Name"
> ```
>
> It returns `DNS:*.csoh.org, DNS:csoh.org`. Denying wildcard issuance forbids the very
> certificate the site runs on, and nothing breaks until a renewal is silently refused
> weeks later.
>
> The live records take the other valid approach: `issuewild` exists and lists the same
> five CAs as `issue`. Under RFC 8659, once ANY `issuewild` record is present it governs
> wildcard issuance completely and the `issue` records stop applying to wildcards - so the
> two lists must be kept identical. `dns_caa.tf` builds both from one `local`, which is
> what makes that impossible to get wrong by editing only one of them.

Verify:

```bash
dig +short CAA csoh.org
```

Want eleven lines: five `issue`, five `issuewild`, one `iodef`.

**Then verify again after each renewal.** CAA is enforced at issuance, so a mistake here
surfaces at the next renewal, not at apply:

```bash
openssl s_client -connect csoh.org:443 -servername csoh.org </dev/null 2>/dev/null | openssl x509 -noout -issuer -dates
```

A `notAfter` that has moved forward means renewal succeeded under the CAA policy. If
it has not moved as expiry approaches, suspect these records first and check the issuer
against the list above.

---

## 4. DNSSEC: sign the zone and delegate it

> ## Both halves are live. Do not submit a DS record.
>
> | Check | Expected |
> |---|---|
> | `dig DNSKEY csoh.org` | 2 keys (KSK 257 + ZSK 256, alg 13) |
> | `dig csoh.org A +dnssec` | RRSIG present: the zone is signed |
> | `dig +short DS csoh.org` | one DS record: key tag 2371, algorithm 13, digest type 2 |
> | `whois csoh.org` | `DNSSEC: signedDelegation` |
> | Google DoH and Cloudflare DoH | both return `AD=true`: the chain validates |
>
> One DS record is published. Submitting again, or submitting a DS for a key that is not
> the current KSK, is the single DNSSEC failure mode that takes a domain offline for
> every validating resolver: the domain does not slow down, it stops resolving. If you
> are reading this looking for something to do, there is nothing here.

This is the one place the DNSSEC explanation is kept. `SECURITY.md` and `README.md`
link here.

The web surface is largely covered by HSTS preload already, so the real value is in the
records that have no transport-layer backstop: `MX` (redirect inbound mail to an attacker
MTA), the SPF/DKIM/DMARC TXT records (forge a permissive policy so a receiver validating
a spoofed message sees a pass), and any future `_acme-challenge` TXT (satisfy a CA's
DNS-01 validation and mint a certificate).

It is also what makes steps 2 and 3 mean anything. DMARC policy and CAA restrictions are
both just DNS records; an attacker who can forge a DNS answer can replace either. A CA
checks CAA over plain DNS at issuance time, so a forged answer strips the restriction.
With delegation live, both are protected: a forged answer fails validation rather than
being accepted.

### Signing and delegation are two separate things

DNSSEC needs both halves, from two different systems:

1. **Signing**, at the DNS provider. Cloudflare generates the keys, publishes `DNSKEY`, and
   signs every answer with an `RRSIG`. This is what `cloudflare_zone_dnssec` in
   [`terraform/cloudflare/dns_dnssec.tf`](terraform/cloudflare/dns_dnssec.tf) turns on.
   The resource carries `prevent_destroy = true`, so a stray `terraform destroy` cannot
   silently unsign the zone.

2. **Delegation**, at the registry. The `DS` record, a hash of the KSK, has to be
   published in the `.org` zone by the registrar, so that a validating resolver walking
   down from the root has a reason to trust our `DNSKEY`. Without it, `DNSKEY` and
   `RRSIG` would be records nobody had been told to check.

**Cloudflare being both registrar and DNS provider does not merge those two steps.**
`whois csoh.org` does report `Registrar: Cloudflare, Inc.`, and the nameservers are
Cloudflare's, but the DS submission is a distinct action someone has to take in the
dashboard. `terraform apply` does not do it and waiting does not do it.

What owning both sides *does* remove is narrower. The classic DNSSEC outage is a
**stale DS**: the registrar publishing a DS for a key the DNS provider no longer uses, at
which point every validating resolver treats all answers as forged. Cloudflare managing
the key material and the registrar record together means a key rotation updates both, so
that specific failure mode is off the table here. A missing DS is the safe direction; a
wrong DS is the dangerous one, and with a DS live that is the failure mode to protect
against.

### Verify

The `terraform output` reflects the signing half only; the `dig`, `whois` and DoH checks
are the ones that tell you whether delegation is in place:

```bash
terraform -chdir=infra/terraform/cloudflare output dnssec_status   # want "active"
dig +short DNSKEY csoh.org                                         # want 2 keys: KSK 257 + ZSK 256, alg 13
dig +short DS csoh.org                                             # want one DS record, key tag 2371
whois csoh.org | grep -i '^DNSSEC:'                                # want DNSSEC: signedDelegation
curl -s "https://dns.google/resolve?name=csoh.org&type=A" | grep -o '"AD":[a-z]*'          # want "AD":true
curl -s -H 'accept: application/dns-json' \
  "https://cloudflare-dns.com/dns-query?name=csoh.org&type=A" | grep -o '"AD":[a-z]*'      # want "AD":true
```

Validation by a resolver is the check that matters: it means the signatures were verified
and they held. **Do not use `dig +dnssec csoh.org A @1.1.1.1 | grep 'flags:'` for this.**
It returns no `ad` flag on some network paths even for known-good signed zones
(`cloudflare.com` and `internetsociety.org` fail it identically), because the AD bit is
stripped in transit. It measures the path, not the zone. Ask a resolver that reports its
validation result over HTTPS, use two of them, and run a control domain in the same
breath: a known-good zone that fails your check means the check is broken, not the zone.
A DS present with no validation from any resolver means signing and delegation genuinely
disagree. Investigate before assuming propagation lag.

> ### If you ever transfer the domain to another registrar
>
> Disable DNSSEC **before** the transfer and re-enable it after. Otherwise the new
> registrar inherits a DS record for a key that no longer signs the zone, which is the
> stale-DS outage described above, and the domain goes offline for every validating
> resolver.

---

## 5. Cloudflare's managed robots.txt injection stays off

Cloudflare's managed `robots.txt` prepends its own AI-crawler block ahead of the repo's
file: a `Cloudflare Managed` section that `Disallow`s several crawlers the repo's own
`robots.txt` and `llms.txt` explicitly allow. Not a vulnerability, but the same failure
class as the Terraform `ignore_changes` trap: the edge silently overriding what is in Git.

**The repo's position is kept** (crawlers allowed): the managed `robots.txt` is disabled at
Cloudflare dashboard → **Security → Bots → AI Crawl Control**, so
`robots.txt` and `llms.txt` in the repo remain the authority. The alternative would be to
keep Cloudflare's position and delete the AI-crawler `Allow` section from `robots.txt`,
correcting the corresponding sentence in `llms.txt`.

Verify:

```bash
python3 tools/check_robots_parity.py
```

Want `ok  N lines match, byte-for-byte after whitespace normalization`, where N is the
number of lines in `robots.txt`.

That checker is a deploy gate: the `purge-cloudflare` job in `deploy.yml` runs it against
the edge and against each origin's own hostname, alongside `check_edge_headers.py`, so a
re-enabled injection fails the deploy instead of going unnoticed. It has to be an
outside-in check for the same reason the header checker does:
AI Crawl Control is a zone-level dashboard toggle that
`infra/terraform/cloudflare/` does not declare, so `terraform apply` would neither report
nor fix a regression.

---

## 6. MTA-STS and TLS-RPT (live in `mode: testing`)

Without these records, SMTP between mail servers uses opportunistic TLS, so an on-path
attacker can strip `STARTTLS` and inbound mail is delivered in cleartext. Since `admin@csoh.org` is the published
security.txt contact, inbound vulnerability reports are exactly the mail you would least
like downgraded.

Google Workspace supports MTA-STS enforce mode. All three parts are live, managed in
[`terraform/cloudflare/dns_mail.tf`](terraform/cloudflare/dns_mail.tf) apart from the policy
file, which is checked into the repo:

1. DNS TXT at `_mta-sts.csoh.org`: `v=STSv1; id=2026072601`
2. DNS TXT at `_smtp._tls.csoh.org`: `v=TLSRPTv1; rua=mailto:admin@csoh.org`
3. `https://mta-sts.csoh.org/.well-known/mta-sts.txt`, served as `text/plain`:

   ```
   version: STSv1
   mode: testing
   mx: aspmx.l.google.com
   mx: alt1.aspmx.l.google.com
   mx: alt2.aspmx.l.google.com
   mx: alt3.aspmx.l.google.com
   mx: alt4.aspmx.l.google.com
   max_age: 604800
   ```

   The hostname needs its own HTTPS endpoint, but not a Worker: `mta-sts` is a proxied CNAME onto the apex, so it is
   another name for the same load balancer, and the policy file rides the ordinary site
   deploy from `/.well-known/mta-sts.txt` across all three origins. Universal SSL is a
   wildcard (`*.csoh.org`), so the certificate is valid for the hostname and nothing in
   `dns_caa.tf` needs to change. The `www_to_apex` redirect in `rules.tf` sends every
   other path on this hostname to the apex and leaves `/.well-known/` alone.
   `dns_mail.tf` records why that exception has to stay: a sender must refuse a policy
   fetch that redirects, so a redirect there would break the policy silently.

It starts at `mode: testing`, which reports failures via TLS-RPT and delivers anyway. The
move to `mode: enforce` is outstanding: confirm the TLS-RPT reports are clean for at
least one full `max_age` window (7 days), then change the mode **and** bump the `id=` in
the same commit. `dns_mail.tf` carries the full checklist inline. Forgetting the id bump
means senders keep enforcing the cached old policy for up to a week, which looks like the
change took when it did not.

Verify:

```bash
dig +short TXT _mta-sts.csoh.org      # "v=STSv1; id=2026072601"
dig +short TXT _smtp._tls.csoh.org    # "v=TLSRPTv1; rua=mailto:admin@csoh.org"
curl -sI https://mta-sts.csoh.org/.well-known/mta-sts.txt   # 200, content-type: text/plain, no redirect
curl -s  https://mta-sts.csoh.org/.well-known/mta-sts.txt   # the policy above, mode: testing
```

---

## 7. Origin exposure: a decision, not a defect

All three origin hostnames answer directly, bypassing the Cloudflare edge:

- `https://csohorgsite.z13.web.core.windows.net/` serves the whole site with **no
  security headers at all** (Azure Blob cannot set them).
- The CloudFront distribution's `*.cloudfront.net` hostname serves the whole site with
  its own copy of the security headers, and accepts TLS 1.0 and 1.1, which the edge
  refuses (see 1c).
- The Cloud Run URL is derivable in one guess from the Terraform this site publishes as
  teaching material. It serves the whole site with its own copy of the headers.

Impact is genuinely low: the content is public, there are no cookies, no auth, and no user
data, and every page carries a canonical link. The concrete residual risks are that the
Azure copy is framable while the apex is `X-Frame-Options: DENY`, that a direct request
skips the edge's redirects and WAF, and that direct traffic to Cloud Run or CloudFront
is billed without the edge absorbing it.

Three options, in ascending order of effort:

1. **Accept and document it.** Reasonable for a public static site. This is already noted
   in `infra/README.md` and on the public deployment page.
2. **Shared-secret gate.** Have Cloudflare inject a header via a Transform Rule and have
   `nginx.conf` return 403 without it. Roughly ten lines, closes the Cloud Run bypass.
   Does not work for Azure Blob, which cannot evaluate rules.
3. **Drop the Azure origin.** Two origins already provide redundancy, and the GCP origin
   has full header parity. This removes the header-free mirror entirely.

Independently of which you pick, the **GCP billing budget alert**
(`infra/terraform/gcp/budget.tf`) is what notices sustained direct traffic to Cloud Run.

---

## Verification sweep

Re-run the whole set rather than trusting the statuses above:

```bash
python3 tools/check_edge_headers.py        # OK, 8 headers; 40 samples, and it names the origins it reached
python3 tools/check_robots_parity.py       # OK, robots.txt matches the repo
dig +short TXT _dmarc.csoh.org             # ONE line, p=quarantine
dig +short CAA csoh.org                    # 11 lines
dig +short DS csoh.org                     # want DS 2371 ...
whois csoh.org | grep -i '^DNSSEC:'        # want signedDelegation
curl -s "https://dns.google/resolve?name=csoh.org&type=A" | grep -o '"AD":[a-z]*'   # want "AD":true
# NOT `dig +dnssec ... | grep flags` for the ad bit - see section 4, it false-negatives here
dig +short TXT _mta-sts.csoh.org           # v=STSv1; id=2026072601
curl -sI http://www.csoh.org/about.html | grep -i '^location:'   # https://csoh.org/about.html
curl -sI https://csoh.org/.well-known/security.txt | head -1     # HTTP/2 200
```

The first two are also CI gates in the `purge-cloudflare` job, so drift in the edge headers
or in `robots.txt` fails a deploy. Nothing in CI watches the DNS records: those are only
checked when someone runs this sweep. If a local `dig` answer looks wrong, ask a
DNS-over-HTTPS resolver (section 4) before believing it.
