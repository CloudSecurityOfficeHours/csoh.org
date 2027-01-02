# csoh.org Infrastructure - multi-cloud static hosting

csoh.org is a static site served **active/active from three cloud origins**
behind Cloudflare. Cloudflare is the single edge (TLS, caching, security
headers, legacy redirects, WAF, and a Load Balancer with health-check
failover); each cloud hosts an interchangeable copy of the site:

```
                 ┌─────────────────────────────────────────────┐
  csoh.org  ───► │  Cloudflare (Free) - proxied                 │
  www.csoh.org   │   • Universal SSL (edge TLS, Full strict)    │
                 │   • Load Balancer (active/active + health)   │
                 │   • Transform Rules  → security headers      │
                 │   • Redirect Rules   → www, legacy /conc8    │
                 │   • Cache Rules      → edge + browser TTLs    │
                 │   • Free Managed Ruleset (WAF)               │
                 └──────┬───────────┬───────────┬──────────────┘
        Full (strict)   │           │           │   (each origin valid HTTPS)
                 ┌───────▼──┐   ┌────▼─────┐   ┌─▼───────────────┐
                 │ AWS      │   │ GCP      │   │ Azure           │
                 │ S3(priv) │   │ Cloud Run│   │ Blob static     │
                 │ +CloudFr.│   │ (min=0,  │   │ website ($web)  │
                 │ (OAC)    │   │  no LB)  │   │                 │
                 └──────────┘   └──────────┘   └─────────────────┘
```

**Why this shape.** The site is 100% static, so it doesn't need a server or a
cloud load balancer - object/static hosting on each provider costs pennies.
A single-cloud design (GCP Cloud Run behind a Global HTTPS Load Balancer +
Cloud Armor + Cloud CDN) would duplicate the edge that Cloudflare already
provides, for ~$100/mo. Spreading across three origins is *cheaper*
and turns the deploy into a working multi-cloud + keyless-OIDC lesson - see
[cloud-deployment.html](https://csoh.org/cloud-deployment.html).

Each origin must expose **HTTPS with a valid cert** so the Cloudflare→origin
leg runs at **Full (strict)**:
- **AWS**: private S3 bucket reached only via **CloudFront + OAC** (Origin
  Access Control: CloudFront signs each request to the bucket, and the bucket
  policy admits only this distribution). The S3 website endpoint is HTTP-only,
  so we don't use it.
- **GCP**: **Cloud Run** (scale-to-zero); its `*.run.app` URL is HTTPS and
  free at idle, so there is no GCP load balancer in front of it.
- **Azure**: Storage Account **static website** (`$web`), served on its
  built-in `*.web.core.windows.net` HTTPS endpoint.

## File layout

```
infra/
  README.md                   this file: architecture, cost, cutover runbook
  MANUAL_SECURITY_STEPS.md    steps needing a dashboard or registrar login, so
                              they cannot be committed and CI cannot run them
  AWS_IDENTITY_MIGRATION.md   root-account -> Identity Center migration runbook
  terraform/
    aws/          S3 (private) + CloudFront/OAC + response-headers policy + OIDC role
                  + monthly cost budget
    azure/        Storage account + $web static website + Entra federated cred
                  + monthly cost budget
    gcp/          Cloud Run (the production and QA services) + Artifact Registry
                  + Workload Identity Federation (WIF, the keyless sign-in for
                  GitHub Actions) + Binary Authorization + a long-retention
                  log bucket, a dashboard and a monthly cost budget,
                  plus preview.tf: the pull request preview service, its
                  image repository and its deployer identity
    cloudflare/   Load Balancer + pool/monitor + header/redirect/cache rules
                  + the zone's TLS settings (zone.tf),
                  plus qa.tf: the qa.csoh.org record, the Access login in
                  front of it and the Worker that rewrites its Host header,
                  plus the DNS security records:
                    dns_caa.tf     CAA: which CAs may issue for this domain
                    dns_dnssec.tf  DNSSEC signing only; delegation is not
                                   Terraform's to do (see below)
                    dns_mail.tf    DMARC, MTA-STS, TLS-RPT
```

`qa.tf` and the QA Cloud Run service are the staging site, `qa.csoh.org`.
[QA_PIPELINE_README.md](../.github/workflows/QA_PIPELINE_README.md) covers how
it is deployed and promoted.

The `dns_*.tf` files are why the Cloudflare stack matters even though the
website itself sends no mail: DNS is the layer every other control rests on,
and CAA and DMARC are themselves just DNS records, so forging the answer
strips both. See
[SECURITY.md -> DNS & Email Security](../SECURITY.md#dns--email-security) for
what each record buys and how to verify the chain end to end.

**`dns_dnssec.tf` is only half the control; the other half is not
Terraform's to do.** `cloudflare_zone_dnssec` signs the zone. Delegation, the
DS record at the `.org` registry, is a separate step that neither
`terraform apply` nor Cloudflare being the registrar performs. It is done: a DS
record is published and validating resolvers accept the chain, so there is
nothing left to submit. The reasons, the checks to run (over DNS-over-HTTPS,
against a control domain) and what to do before a registrar transfer are in
[`MANUAL_SECURITY_STEPS.md`](MANUAL_SECURITY_STEPS.md) section 4, the one place
that explanation is kept.

`prevent_destroy` on the resource is about not silently unsigning a zone the
parent is delegating to, which with the DS live would break resolution rather
than merely drop protection.

Each directory under `terraform/` is one stack with its own state, the file
in which Terraform records which real cloud objects the stack manages.
All four states live in the same GCS bucket (`csoh-org-495800-tfstate`) under
separate prefixes (`csoh/aws`, `csoh/azure`, `csoh/prod`, `csoh/cloudflare`).
One secured state store; storage cost is pennies. The trade-off is that
Terraform needs GCS application-default credentials present when running any
of the dirs.

Terraform is run by hand, from a maintainer's machine. No workflow in this
repository runs it: the workflows publish the site into what these stacks
created.

## Build & publish

`tools/stage_site.sh` produces `dist/`, the public file set, by copying the
repository through the deny-list `tools/site-publish.filter`. The first stage of
the `Dockerfile` runs the same script, so that one file decides what is public
on all three origins; nginx.conf's deny rules are a second lock on the GCP
origin only. `.github/workflows/deploy.yml` stages once for the two object
stores, then fans out:

```
build (search index + stage dist/) ─┬─► publish-aws    (s3 sync + CF invalidate) ─┐
                                    ├─► publish-azure  (blob sync to $web)        ├─► purge-cloudflare
                                    └─► publish-gcp    (container + Trivy + Run)  ┘
```

One job is not drawn: `validate` runs the publish gates beside `build`. Every
publish job waits for both, so a failing gate publishes nothing. `publish-gcp`
scans its image with Trivy, an open-source vulnerability scanner, before it
deploys; a HIGH or CRITICAL finding that has a fix fails the job, apart from
the time-boxed exceptions in `.trivyignore.yaml`.

The AWS and Azure jobs upload **assets first, HTML second**. A single-pass sync can
land `index.html` (asking for `/style.css?v=NEW`) before `style.css` itself; any
request in that window makes Cloudflare cache the OLD bytes under the NEW `?v=`
key, and since assets are served `immutable, max-age=31536000` that wrong answer
sticks for a year while SRI (Subresource Integrity, the hash in each page's
`integrity=` attribute) blocks the file and the site renders unstyled. The
final `purge-cloudflare` job runs only after all
three origins are current, purges the edge, then re-derives the
SHA-384 of every versioned asset the home page references from what the edge
and each origin actually serve and fails the deploy on a mismatch.

`publish-gcp` is the only origin that ships a container, and it is the only one
with an admission control in front of it. **Binary Authorization is enforcing**
at the project level (`infra/terraform/gcp/binary_authorization.tf`): an
allowlist of `us-central1-docker.pkg.dev/csoh-org-495800/csoh-containers/**`
(production and QA) and `us-central1-docker.pkg.dev/csoh-org-495800/csoh-previews/**`
(pull request previews), plus a default `ALWAYS_DENY`, opted into by
`csoh-site`, `csoh-site-qa` and `csoh-site-preview` with
`binary_authorization { use_default = true }`. Cloud Run will not start an
image that did not come out of one of those repositories. The policy cannot be
scoped per service, so what keeps preview images off production is IAM and the
workflows: previews deploy under an identity of their own, and no production or
QA job reads from `csoh-previews`.
Three things about it are easy to get wrong:

- **It checks provenance, not signatures.** A project has exactly one default
  policy and Cloud Run accepts only that one, so requiring an attestation would
  require it on QA too, where images are born before anything has approved them.
- **`**` is not `*`.** In an allowlist pattern `*` stops at `/`, so
  `csoh-containers/*` silently stops covering anything at a nested path. Getting
  this wrong over-denies, which surfaces as a failed deploy rather than as a
  control that quietly is not there.
- **`ignore_changes` does not apply on create.** All three services are declared
  with the `hello` placeholder image, which this policy denies, so the policy
  resource carries a `depends_on` naming `site`, `site_qa` and `site_preview`.
  The same trap returns if any of them is ever force-replaced while the policy
  is enforcing.

A denied deploy does not fail cleanly: the revision is created and fails,
traffic stays on the previous revision (so the site stays up), and the service
spec is still updated to the rejected image, leaving the service `Ready: False`
until the next passing deploy. `terraform apply` will not repair it either,
because `ignore_changes` covers the image. **Verify both directions** when you
touch the policy - a correctly scoped allowlist and one that denies everything
produce identical evidence if the only thing you try is a bad image.

Every cloud authenticates with **keyless OIDC** (OpenID Connect: GitHub signs
a short-lived token for each job, and the cloud exchanges it for temporary
credentials), so there are no long-lived cloud secrets in the repo.
Non-secret resource IDs are read from **repo Variables**
(Settings → Secrets and variables → Actions → Variables), populated from the
Terraform outputs below:

| Repo Variable | Source (`terraform -chdir=infra/terraform/<dir> output -raw …`) |
|---|---|
| `AWS_PUBLISHER_ROLE_ARN` | `aws  publisher_role_arn` |
| `AWS_BUCKET_NAME` | `aws  bucket_name` |
| `AWS_CLOUDFRONT_DISTRIBUTION_ID` | `aws  cloudfront_distribution_id` |
| `AZURE_CLIENT_ID` | `azure github_client_id` |
| `AZURE_STORAGE_ACCOUNT` | `azure storage_account_name` |
| `CLOUDFLARE_ZONE_ID` | Cloudflare dashboard → Overview (an identifier, not a secret) |
| `AWS_ORIGIN_HOST` | `aws  cloudfront_domain` |
| `AZURE_ORIGIN_HOST` | `azure static_website_host` |
| `GCP_ORIGIN_HOST` | `gcp  cloud_run_service_url` (a scheme is tolerated and stripped) |

The last three are the per-origin verification targets, and they are required
even though nothing publishes through them. `deploy.yml`'s SRI and robots.txt
gates sweep the edge plus all three origins by name and assert they reached all
four. Asking `https://csoh.org/` alone reaches one origin of three, so a file
missing from a single origin would pass roughly 2 times in 3.

They are Variables rather than a runtime lookup because two of the three
deploy identities cannot look themselves up: on CloudFront the AWS role holds
only `cloudfront:CreateInvalidation`, and the Azure identity holds only Storage
Blob Data Contributor, a data-plane role. Widening either one to discover a
public hostname would trade a credential boundary for a lookup. An unset
Variable names itself and exits 1, so a sweep that narrows fails loudly rather
than reporting clean over fewer origins.

One **Secret** is also required: `CLOUDFLARE_API_TOKEN`, used only by the
`purge-cloudflare` job. Cloudflare has no OIDC federation, so this is the one
stored credential in the deploy path. Create it as a Custom token with the
single permission **Zone → Cache Purge**, Zone Resources limited to `csoh.org`,
and nothing else. If either the secret or the variable is missing the deploy
fails by design - publishing to the origins while silently leaving a stale edge
is exactly the failure that job exists to stop.

### There are TWO Cloudflare tokens, and they are not interchangeable

The cache-purge token above is deliberately useless for anything else, and it
is kept only in the Actions secret `CLOUDFLARE_API_TOKEN`. Running
`terraform apply` against `infra/terraform/cloudflare/` needs a **second, broader
token**, kept out of CI in the gitignored `.env` as `CLOUDFLARE_TF_API_TOKEN`.
The provider reads `CLOUDFLARE_API_TOKEN`, so map it for the run:
`export CLOUDFLARE_API_TOKEN="$CLOUDFLARE_TF_API_TOKEN"`. Reaching for the narrow CI one produces a pile of
`Authentication error (10000)` and `Unauthorized to access requested resource
(9109)` failures that look like a broken config rather than a scope problem.

Cloudflare gates each *ruleset phase* behind its own permission group, and this
stack spans four phases plus DNS, load balancing, zone settings, a Worker, and
Zero Trust Access. Miss one group and only the resources it covers fail, so the missing
permissions surface a couple at a time across several runs. The complete set:

| Scope | Permission | Needed for |
|---|---|---|
| **Account** → Load Balancing: Monitors and Pools | Edit | `cloudflare_load_balancer_pool`, `cloudflare_load_balancer_monitor` (both account-scoped) |
| **Zone** → Zone | Read | reading the zone at all |
| **Zone** → Zone Settings | Edit | `cloudflare_zone_settings_override` (zone.tf: TLS mode, min version, HSTS-adjacent dials) |
| **Zone** → DNS | Edit | every `cloudflare_record` (`www`, `qa`, the CAA set, DMARC, MTA-STS, TLS-RPT) |
| **Zone** → Load Balancers | Edit | `cloudflare_load_balancer` (zone-scoped) |
| **Zone** → Cache Rules | Edit | the `http_request_cache_settings` ruleset |
| **Zone** → Dynamic Redirect | Edit | the `http_request_dynamic_redirect` ruleset (www -> apex, legacy paths) |
| **Account** → Account Filter Lists | Edit | `cloudflare_list.page_moves` (rules.tf: the list of renamed pages) |
| **Account** → Bulk URL Redirects | Edit | `cloudflare_ruleset.page_moves` (rules.tf: the `http_request_redirect` rule that reads that list) |
| **Zone** → Transform Rules | Edit | the `http_response_headers_transform` ruleset (the security headers) |
| **Account** → Workers Scripts | Edit | `cloudflare_workers_script` (qa.tf: the Worker that rewrites the Host header for qa.csoh.org) |
| **Zone** → Workers Routes | Edit | `cloudflare_workers_route` (qa.tf: binds that Worker to `qa.csoh.org/*`) |
| **Account** → Access: Apps and Policies | Edit | `cloudflare_zero_trust_access_application`, `cloudflare_zero_trust_access_policy` (qa.tf: the login in front of qa.csoh.org) |

The ruleset groups and the Access group each fail in the misleading way this
section warns about when missing, so they are worth a note.

**Ruleset phases.** Without a phase's group, Terraform reports `request is not
authorized` against that ruleset resource, with every other resource in the same
apply succeeding. Confirm the group is present before re-running an apply, which
is faster than reading a partial apply's output:

```bash
curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $CLOUDFLARE_TF_API_TOKEN" \
  "https://api.cloudflare.com/client/v4/zones/$TF_VAR_zone_id/rulesets/phases/http_response_headers_transform/entrypoint"
```

`200` means the group is there, `403` means it is not. Swap the phase name
(`http_request_dynamic_redirect`, `http_request_cache_settings`) to check the
other two zone phases. The fourth phase, `http_request_redirect`, belongs to
the account and not the zone (`cloudflare_ruleset.page_moves` in `rules.tf`
has `kind = "root"` and an `account_id`), so this zone URL does not test it.
This stack declares no Origin Rule: the Host rewrite for
`qa.csoh.org` is a Worker, because Host Header Override needs a paid plan.

**Access is ACCOUNT-scoped, not zone-scoped.** An Access application protecting
one hostname inside this zone reads like a zone-scoped object, and the provider
accepts `zone_id`, but Zero Trust is an account-level product in current
Cloudflare and the zone Access API is legacy. A token holding the account group
above gets `Authentication error (10000)` on the zone endpoint - the classic
"looks like a bad credential, is actually the wrong endpoint" shape. The tell:

```bash
# succeeds                                    # fails with 10000
.../accounts/$TF_VAR_account_id/access/apps   .../zones/$TF_VAR_zone_id/access/apps
```

**Read the `error` field, not the `message` field.** Cloudflare returns three
different codes for what is ultimately the same problem, and one of them looks
nothing like a scope error:

| Code | What it actually means |
|---|---|
| `10000 Authentication error` | token cannot reach that endpoint at all |
| `9109 Unauthorized to access requested resource` | token reaches it but not that object |
| `1010` with an **empty message** | the group is present but set to Read, not Edit |

The last one is the hardest to read. `terraform apply` prints ` (1010)` with
nothing after it, and the API's `errors[].message` is genuinely empty - but the
response body carries a separate `error` field reading `auth.forbidden`. A raw
POST is the only way to see it, because the provider surfaces `message` only:

```sh
curl -s -X POST "https://api.cloudflare.com/client/v4/accounts/$TF_VAR_account_id/access/apps" \
  -H "Authorization: Bearer $CLOUDFLARE_TF_API_TOKEN" -H "Content-Type: application/json" \
  --data '{"name":"probe","domain":"probe.csoh.org","type":"self_hosted"}' | python3 -m json.tool
```

So a token that passes a GET probe is **not** proven able to apply. Read access
is not evidence of Edit access, and every group in the table above needs Edit.

Set Zone Resources to `csoh.org` only. Keep this token **separate** from the
cache-purge secret and out of CI: the deploy path should never hold a credential
that can rewrite the security headers. Do not fall back to the Global API Key -
it authenticates as the whole account and sidesteps every one of these limits.

The seven required `-var` values are not secrets, but they are tedious to
re-derive (see the apply command in the bootstrap section below). Keeping them
as `TF_VAR_account_id`, `TF_VAR_zone_id`, `TF_VAR_aws_origin_host`,
`TF_VAR_gcp_origin_host`, `TF_VAR_azure_origin_host`,
`TF_VAR_gcp_qa_origin_host` and `TF_VAR_qa_allowed_emails` in the gitignored
`.env` lets Terraform pick them up with no flags at all.

Two cautions on that file. `qa_allowed_emails` is a
**list**, so its environment form has to carry JSON, and it is worth
single-quoting so the brackets are never exposed to globbing:

```sh
TF_VAR_qa_allowed_emails='["you@example.com"]'
```

And `.env` is *sourced*, not parsed, so a shell metacharacter in any value
breaks every variable after it rather than just its own line. Pasting a literal
placeholder like `<host-from-step-2>` is the easy way to do this: `<` and `>`
are redirection operators, so the file dies with `parse error near '\n'` and
every later value - including `CLOUDFLARE_TF_API_TOKEN` - silently reads as
empty. That presents as an authentication failure, several steps away from the
actual typo. Check the whole file loads before blaming a credential:

```sh
set -a; . ./.env; set +a && echo "env OK"
```

The AWS account ID, Azure subscription ID, and Azure tenant ID are fixed
accounts hardcoded in the Terraform (`variables.tf` in `infra/terraform/aws`
and `.../azure`). The deploy workflow also carries the two Azure IDs, in its
`azure/login` steps; the AWS account ID reaches it only inside the
`AWS_PUBLISHER_ROLE_ARN` Variable. They're identifiers, not secrets, so
they're committed rather than configured as Variables.

## OIDC trust: all three clouds pin the same subject

Keyless is not the same as scoped. What each cloud *trusts* is a claim inside
the GitHub OIDC token, and the design rule is that all three pin the identical
production subject:

```
repo:CloudSecurityOfficeHours/csoh.org:environment:production
```

| Cloud | Where | How it's expressed |
|---|---|---|
| AWS | `aws/oidc.tf` | `StringEquals` on `token.actions.githubusercontent.com:sub` |
| Azure | `azure/identity.tf` | `subject = "repo:.../csoh.org:environment:production"` |
| GCP | `gcp/wif.tf`, `gcp/preview.tf` | `attribute_condition` on `assertion.sub` + a `principal://` IAM member. GCP alone also names `environment:qa` and `environment:pr-preview`, each with its own member and service account (below) |

**On GCP, pinning the repository is not enough.** An `attribute_condition` on
`assertion.repository` alone, with a
`principalSet://.../attribute.repository/<owner>/<repo>` member, trusts *every*
workflow in the repo, on any branch, in any (or no) environment, to impersonate
`csoh-deployer` (`roles/run.admin` + `roles/artifactregistry.writer`) -
including scheduled jobs that read untrusted web pages and never enter an
environment at all.

So `wif.tf` requires both claims in the `attribute_condition`, and the IAM
member is a single `principal://.../subject/repo:<owner>/<repo>:environment:production`
(valid because `google.subject` is mapped from `assertion.sub`). The condition
is the hard gate; the narrowed member is defense in depth. `variables.tf`
documents that `github_branch` is deliberately *not* referenced by the trust.

**Why pin the environment rather than the ref.** A `ref:refs/heads/main` check
only proves which branch the workflow file came from - any workflow can run on
`main`. Pinning `environment:production` proves the job declared
`environment: production` and therefore passed whatever gates that environment
carries, and the `production` environment's own deployment branch policy
(exactly one entry: `main`) enforces the branch transitively. So the
environment pin is a superset of the ref pin, not an alternative to it.

Only `deploy.yml`'s `publish-gcp` job uses production GCP auth, and it declares
`environment: production`. GCP additionally accepts two more subjects, each
bound to its own narrowly scoped service account (see `gcp/wif.tf`):

- `environment:qa` for `deploy-qa.yml`, bound to `csoh-deployer-qa`.
- `environment:pr-preview` for `pr-preview.yml`, bound to
  `csoh-deployer-preview` (`gcp/preview.tf`), which can deploy only to
  `csoh-site-preview` and write only to the `csoh-previews` image repository.
  The `pr-preview` environment has no branch policy, because pull request heads
  are arbitrary branches, so that identity must never be bound to anything
  broader.

If you add a job that needs cloud credentials, it must declare one of these
environments or it will be rejected at the token exchange.

Confirm the live provider carries both halves of the condition:

```bash
terraform -chdir=infra/terraform/gcp state show \
  google_iam_workload_identity_pool_provider.github | grep attribute_condition
terraform -chdir=infra/terraform/gcp state show \
  google_service_account_iam_member.deployer_wif_binding | grep member
```

The condition must require the repository and allow exactly the `production`,
`qa` and `pr-preview` environment subjects, and the production deployer's
binding must name `repo:CloudSecurityOfficeHours/csoh.org:environment:production`.
Read the live state, not the `.tf` file - the whole point of this section is
that the two can disagree.

## Security headers are declared in three places

Header values live in three files, and they must stay in step **by hand**:
no tool compares the files to each other. Change a header in one, change it in
all three:

| File | Applies to | Checked by CI? |
|---|---|---|
| `infra/terraform/cloudflare/rules.tf` | every response, all origins (the `csoh-security-headers` ruleset) | yes: `check_edge_headers.py` asserts the live edge against this file |
| `infra/terraform/aws/cloudfront.tf` | the CloudFront origin (`aws_cloudfront_response_headers_policy.security`) | yes: the deploy runs the same checker against the CloudFront hostname, still with `rules.tf` as the expected values |
| `nginx-security-headers.conf` | the GCP Cloud Run origin, baked into the container image | yes: the deploy runs the same checker against the Cloud Run hostname, once for each kind of nginx `location`, still with `rules.tf` as the expected values |

The CI column is the part that surprises people: the gate reads `rules.tf` as
its expected values, and the **edge**, the **CloudFront hostname** and the
**Cloud Run hostname** as its actual values. `cloudfront.tf` and
`nginx-security-headers.conf` are never read as files. So a header tightened in
`rules.tf` alone fails the deploy at the CloudFront check until `cloudfront.tf`
is changed and applied to match, and at the Cloud Run check until
`nginx-security-headers.conf` is changed to match and that image is deployed.

**Azure has no fourth entry, and cannot.** Azure Blob static websites cannot
emit custom response headers at all, so that origin depends entirely on the
Cloudflare edge. That is a known, accepted gap - reaching the Azure origin
directly gets you the site with no CSP and no HSTS.

Without its response-headers policy, AWS would have the same gap: the
distribution's public `*.cloudfront.net` hostname would serve a fully
functional copy of the site with no CSP, no HSTS, and no `X-Frame-Options`. The
policy carries the same eight headers as the edge ruleset - HSTS, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`
and the CSP through `security_headers_config`, plus `Permissions-Policy`,
`Cross-Origin-Opener-Policy` and `Cross-Origin-Resource-Policy` through
`custom_headers_config` (those three have no first-class argument in the
resource). A request straight to the distribution's `*.cloudfront.net` hostname
returns all eight:

```bash
python3 tools/check_edge_headers.py --samples 1 \
  --url "https://$(terraform -chdir=infra/terraform/aws output -raw cloudfront_domain)/"
```

### The `ignore_changes` trap, and the CI gate that compensates

`cloudflare_ruleset.security_headers` carries `lifecycle { ignore_changes = [rules] }`,
a deliberate workaround for the cloudflare v4 provider, which expects a rule's
header blocks sorted alphabetically by name. Ours are in a different order, so
without it every plan would show a diff. `rules` is the *only*
meaningful attribute of a `cloudflare_ruleset`, so the workaround makes the
resource inert after creation: tighten the CSP in Git, run `terraform apply`,
get a clean plan, and ship nothing. The repo, the diff, and the reviewer all
believe the header changed.

Terraform cannot catch that, so CI asserts it from the outside instead.
`tools/check_edge_headers.py` parses the eight header name/value pairs out of
`rules.tf` and compares them against what the live site actually serves:

```bash
python3 tools/check_edge_headers.py                              # 40 samples of https://csoh.org/
python3 tools/check_edge_headers.py --url <origin-url> --samples 1   # one origin directly
```

**Why it samples.** The apex is a load balancer over three origins, and two of
them (AWS via the CloudFront policy, GCP via `nginx-security-headers.conf`) set
these headers themselves. A response from either looks correct even if the
Cloudflare ruleset were deleted outright, so only an Azure-served response
actually tests the thing this script exists to test. One request gives you no
say in which origin answers. It therefore makes 40 cache-busted requests by
default - each with a unique query string, because a cached response would just
re-confirm whichever origin replied first - prints the origin mix it saw, and
warns if it never reached Azure. The default is measured, not guessed: 25
samples can miss Azure entirely, while 40 reached it in every trial. Pass `--samples 1` when checking a
single origin hostname.

**Scope: the edge, the CloudFront origin and the Cloud Run origin.**
`deploy.yml` runs the checker in three steps: against the apex, against the
CloudFront hostname with `--samples 1`, and against the Cloud Run hostname with
`--samples 1`, once for each kind of nginx `location`. The script never
compares the three files to each other. Keeping them in step is manual (see the
table above).

It exits non-zero on any missing or drifted header, and `deploy.yml`'s
`purge-cloudflare` job runs it right after the existing SRI verification, so
**a deploy fails on header drift** - whether the cause is a forgotten
apply, a dashboard edit, or someone using the Cloudflare API token to weaken a
header. Because `ignore_changes` is still there, fixing a reported drift means
editing the header in the Cloudflare dashboard to match the repo, or dropping
the `lifecycle` block for one apply.

When the cloudflare v5 provider upgrade lets `ignore_changes` go away, the run
against the apex can go. Keep the checker and its two origin runs: nothing else
compares what the CloudFront and Cloud Run origins serve with `rules.tf`.

## One-time bootstrap

Each cloud needs an authenticated admin session for the first `apply`; after
that, deploys are keyless via the workflow.

```bash
# GCS state bucket (already exists; create only if rebuilding from scratch)
gcloud storage buckets create gs://csoh-org-495800-tfstate \
    --location=us-central1 --uniform-bucket-level-access --public-access-prevention
gcloud storage buckets update gs://csoh-org-495800-tfstate --versioning
gcloud auth application-default login   # Terraform reads these for the GCS backend

# AWS  (admin creds in the environment: see CLAUDE.md, "This machine")
terraform -chdir=infra/terraform/aws init
terraform -chdir=infra/terraform/aws apply

# Azure  (`az login`)
terraform -chdir=infra/terraform/azure init
terraform -chdir=infra/terraform/azure apply

# GCP
terraform -chdir=infra/terraform/gcp init
terraform -chdir=infra/terraform/gcp apply

# Cloudflare  (export the Terraform token as CLOUDFLARE_API_TOKEN; pass the
# seven required variables, or keep them in .env as TF_VAR_* and pass none)
terraform -chdir=infra/terraform/cloudflare init
terraform -chdir=infra/terraform/cloudflare apply \
  -var account_id=<CF_ACCOUNT_ID> \
  -var zone_id=<CF_ZONE_ID> \
  -var aws_origin_host="$(terraform -chdir=infra/terraform/aws   output -raw cloudfront_domain)" \
  -var gcp_origin_host="$(terraform  -chdir=infra/terraform/gcp   output -raw cloud_run_service_url | sed 's#https://##')" \
  -var azure_origin_host="$(terraform -chdir=infra/terraform/azure output -raw static_website_host)" \
  -var gcp_qa_origin_host="$(terraform -chdir=infra/terraform/gcp output -raw cloud_run_qa_service_url | sed 's#https://##')" \
  -var 'qa_allowed_emails=["you@example.com"]'
```

Then run the deploy workflow once (`gh workflow run "Deploy - build once, publish to AWS + GCP + Azure"`)
so all three origins have content before any DNS points at them.

## Verifying the security-critical configuration

Three settings where a regression is easy to ship and hard to see. Each check
says what to run and what a regression looks like. Each touches a different
provider and state prefix, so they are independent of each other.
CLAUDE.md ("This machine") covers the local toolchain traps for applying
them.

**1. GCP: the WIF trust pins named environments**
(`gcp/wif.tf`, `gcp/variables.tf`; see *OIDC trust* above)

```bash
terraform -chdir=infra/terraform/gcp state show \
  google_iam_workload_identity_pool_provider.github | grep attribute_condition
# want: assertion.repository == '...' && (assertion.sub == 'repo:...:environment:production'
#       || assertion.sub == 'repo:...:environment:qa' || assertion.sub == 'repo:...:environment:pr-preview')
```

The end-to-end check is the deploy workflow: if `publish-gcp` fails at the
`google-github-actions/auth` step, the job is not entering the `production`
environment - fix the workflow, do not widen the trust back to
`attribute.repository`.

**2. Cloudflare - the `www` redirect never derives its target from the
request** (`cloudflare/rules.tf`)

The target is `concat("https://csoh.org", http.request.uri.path)`: scheme and
host hardcoded, with `preserve_query_string` carrying the query. The rule
expression tests the host and never the scheme (`http.host eq "www.csoh.org"`,
plus `mta-sts.csoh.org` outside `/.well-known/`), so it matches plaintext HTTP
too, and the dynamic-redirect phase runs *before* "Always Use HTTPS". A target
like `wildcard_replace(http.request.full_uri, "https://www.*", "https://$${1}")`
does not match an `http://` request, returns its input unchanged, and 301s the
request to itself forever, in cleartext, so the browser never reaches a
response carrying HSTS for the `www` host.

```bash
curl -sI http://www.csoh.org/about.html | grep -i -E 'HTTP/|^location'
#   want: 301 with `location: https://csoh.org/about.html`
#   bug:  301 with `Location: http://www.csoh.org/about.html` (points at itself)
```

Test it over **plaintext `http://`**, not `https://`. A loop like the one above
exists only on the scheme the redirect derives its target from, so it looks
fine over HTTPS.

**3. AWS - CloudFront emits its own security headers** (`aws/cloudfront.tf`;
see *Security headers are declared in three places* above)

```bash
# check the origin directly, bypassing the Cloudflare edge:
python3 tools/check_edge_headers.py --samples 1 \
  --url "https://$(terraform -chdir=infra/terraform/aws output -raw cloudfront_domain)/"
```

`--samples 1` because a single origin hostname has nothing to sample - the
multi-request default exists for the apex, which load-balances. Pointed at the Azure origin it will keep reporting them missing forever - Azure
Blob cannot set them, and the edge is the only thing that adds them there.

## Cutover (safety-gated) & rollback

> **The cutover is complete**; csoh.org serves from all three origins behind the
> Cloudflare Load Balancer. This is the procedure to follow if an origin is ever
> re-provisioned or a fourth is added. References to the "old GCP LB" are the
> previous path you keep as a rollback target while cutting over.

This is production. Cut over in stages and keep the old GCP LB IP as a rollback
target until you're confident.

1. **Verify each origin directly** (bypass Cloudflare) - confirm 200s, headers,
   and that no sensitive files are reachable:
   ```bash
   curl -I "https://$(terraform -chdir=infra/terraform/aws   output -raw cloudfront_domain)/"
   curl -I "$(terraform   -chdir=infra/terraform/gcp   output -raw cloud_run_service_url)/"
   curl -I "$(terraform   -chdir=infra/terraform/azure output -raw static_website_endpoint)"
   # missing path -> custom 404; sensitive path -> not 200
   curl -sI ".../does-not-exist" | head -1
   curl -sI ".../.git/config"   | head -1
   ```
2. **Apply the Cloudflare LB** (origins added with health checks). Temporarily
   add the **old GCP LB IP as a 4th origin** in `cloudflare_load_balancer_pool`
   as a fallback while the new origins bake in.
3. **Flip DNS**: point `csoh.org` / `www` at the Load Balancer (the Terraform
   `cloudflare_load_balancer` + `cloudflare_record.www` do this). Keep TTLs
   low. Watch LB health and Cloudflare analytics.
4. **Verify through the edge**:
   ```bash
   curl -sI https://csoh.org/ | grep -i -E 'strict-transport|content-security|cf-cache'
   curl -sI "https://csoh.org/conc8/index.php/blog/" | grep -i -E 'location|HTTP/'   # -> 301 /news.html
   ```
5. **Retire**: once stable, remove the GCP-LB fallback origin, then
   `terraform -chdir=infra/terraform/gcp apply` (the LB/Armor/CDN resources are
   already gone from the config, so apply destroys the live ones). Remove the
   old `gcp.csoh.org` staging DNS record.

**Rollback at any step:** repoint the `csoh.org` Cloudflare records back to the
original GCP LB IP (kept until step 5). Because the GCP teardown is the *last*
step, the old path stays intact and reversible throughout.

## Common operations

```bash
# Force a full redeploy to all three clouds
gh workflow run "Deploy - build once, publish to AWS + GCP + Azure"

# Watch Cloudflare LB origin health (dashboard): Traffic → Load Balancing
# Pull one origin for testing: set enabled=false on it in the pool + apply

# Roll back a GCP Cloud Run revision
gcloud run services update-traffic csoh-site --region us-central1 \
    --to-revisions <REVISION_NAME>=100

# Purge Cloudflare cache after an out-of-band change
#   Normally unnecessary - deploy.yml's purge-cloudflare job does this on every
#   deploy. For a change made outside the pipeline:
#   Dashboard → Caching → Purge Everything (or scoped purge)

# Check what the edge is actually serving vs. what the HTML asks for
#   (the same SRI check deploy.yml runs; see CLAUDE.md for the one-liners)
curl -s https://csoh.org/ | grep -o 'style\.css?v=[0-9a-f]*'

# Check the live security headers against infra/terraform/cloudflare/rules.tf
#   Terraform cannot enforce that ruleset (ignore_changes = [rules]), so this
#   is the only thing that catches drift. deploy.yml runs it on every deploy.
#   Defaults to 40 cache-busted samples of the apex, because only the Azure
#   origin depends on the edge ruleset and one request may never reach it.
#   Read the "origins reached:" line - a run that never saw Azure proved little.
python3 tools/check_edge_headers.py
python3 tools/check_edge_headers.py --url https://csoh.org/about.html

# Same check against one origin (nothing to sample - it is not load-balanced)
python3 tools/check_edge_headers.py --samples 1 \
  --url "https://$(terraform -chdir=infra/terraform/aws output -raw cloudfront_domain)/"
```

## Cost

These are **billing-API figures, not estimates.** Keep the `Source` column, and
keep the word `measured` honest: an estimate in this table is a to-do, not a
rounding.

As of **2026-10-24**: daily cost over 14 September to 22 October 2026 (39
days), scaled to a 30.44-day month with each provider's monthly free allowance
applied once. That window is every day since the last of the four fixes landed
on 13 September. Use the whole post-fix stretch, not a recent slice of it: the
14-19 September window this table once used happened to be a quiet one, and
the 14-30 September one happened to be a busy one. Azure and AWS both came down
since then with no setting changed, because deploys fell from 6.6 a day to 5.3.

| Component | Now | Was (14-30 Sep) | Source |
|---|---|---|---|
| Cloudflare Load Balancing add-on (Free plan + LB) | $10.00 | $10.00 | billed, confirmed in the dashboard (no token here can read billing) |
| Azure Blob static website | $3.63 | $3.98 | measured - $3.30 of deploy writes, $0.28 of other operations (probes no longer register) |
| GCP Artifact Registry | $0.35 | $0.34 | measured - 10 images plus the day's newest, about 3 GiB; no free allowance is actually granted |
| GCP Cloud Run (production origin) | $0.02 | $0.02 | measured - a month fits the free allowance; the 2 cents are egress |
| AWS S3 + CloudFront | $0.00 | $0.00 | measured - $3.43 of usage ($3.34 of it PUTs), offset by credits |
| Terraform state (GCS), GCP logging, billing export | $0.00 | $0.00 | measured - inside the free tier |
| Staging origin (qa.csoh.org): Cloud Run, Worker, Access | $0.00 | $0.00 | measured - no rows in the resource-level export |
| **Total** | **~$14/mo** | ~$14/mo | ~$17 without the AWS credits, at this window's upload volume; ~$27 in early September, ~$97 in August |

**Not yet in this table: pull request previews** (`gcp/preview.tf`), which went
live on 13 November, after this window. Measured so far: the resource-level
export shows `csoh-site-preview` at $0.002 gross and $0.00 net for 13-24
November, so the Cloud Run side is inside the free allowance. The registry side
is not measured, because the export does not split Artifact Registry storage by
repository. Read the inventory instead: on 24 November `csoh-previews` held
4.8 GB against 4.6 GB in `csoh-containers`, and its rule keeps every image for
30 days, so the Artifact Registry row above will rise at the next re-measure.

**What drives it.** Beyond the Cloudflare subscription, nearly all of the rest
is write and PUT operations. Over this window every deploy re-uploaded the
whole site to both object stores, so cost tracked deploy frequency and nothing
else. Measured here that is **3.8 cents per deploy** ($0.0185 on Azure and
$0.0193 on AWS, which price it almost identically), or about $6.70 a month at
the then-current 5.9 deploys a day, of which only the Azure half is billed
while AWS credits last. The per-deploy figure is the stable one: it held while
the monthly figures moved with the deploy rate. The control that proved the
re-upload: 856,177 Tier1 PUTs over 228 deploys is 3,755 per deploy, against
roughly 3,800 current objects in the bucket. Storage, by contrast, is one cent
a month. The deploy skips an S3 object whose ETag matches the staged file
(`tools/prepare_s3_sync.py`), a step this window predates, so the AWS half of
the PUT count should be lower at the next re-measure. `--size-only` is the
wrong way to get there: CLAUDE.md ("The S3 origin bucket keeps only the
current copy") says why.

The levers that keep the remainder near zero each live in a `.tf` file, with
the reasoning in its comments:

- **Health probes** (`cloudflare/load_balancer.tf`): `interval = 300` and
  `check_regions = ["ENAM"]`, 864 probes a day per origin (36 in each of two
  sampled hours a fortnight apart, and 35 in a third on 24 October, so this one
  is measured rather than derived).
  Anything on a timer is multiplied by the probe fan-out, and unset
  `check_regions` means every Cloudflare data center.
- **S3 versioning is suspended** (`aws/s3.tf`), with a lifecycle rule that
  keeps only the current copy. With versioning on, every deploy keeps the
  previous copy of each file it replaces, with nothing to expire it.
- **Registry retention** (`gcp/artifact_registry.tf`): the newest 10 images
  plus anything under a day old. It works only with `immutable_tags = false`.
- **Budget alerts on all three clouds.** Each stack has a `budget.tf` with a
  $10 monthly budget that emails `var.budget_alert_emails` (default
  `admin@csoh.org`) on actual spend and when the provider forecasts the month
  will pass $10. The AWS one counts cost after credits, so its 10% alert is the
  first dollar billed once the credit is gone. Its forecast does not net out
  credits, so a forecast email can arrive while nothing is billed. CLAUDE.md has
  the commands that read all three back. Rebuilding the GCP stack from scratch
  needs its two billing APIs enabled a minute before the budget can plan:

```sh
terraform -chdir=infra/terraform/gcp apply -target='google_project_service.apis["billingbudgets.googleapis.com"]' -target='google_project_service.apis["cloudbilling.googleapis.com"]'
```

Re-measure rather than editing these numbers by hand. CLAUDE.md carries the Cost
Management API call for Azure (expect minutes of 429s before it answers), and
note that `az consumption usage list` returns rows with every cost field null.
For GCP and AWS:

```sh
# GCP: daily net cost by service, about a day behind. The export table's name
# embeds the billing account ID; `bq ls csoh-org-495800:csoh_cost` shows it.
bq query --nouse_legacy_sql "SELECT DATE(usage_start_time, 'America/Los_Angeles') d,
  service.description s, ROUND(SUM(cost) + SUM(IFNULL((SELECT SUM(c.amount)
  FROM UNNEST(credits) c), 0)), 2) net
  FROM \`csoh-org-495800.csoh_cost.<export table>\`
  WHERE usage_start_time >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 14 DAY)
  GROUP BY 1, 2 ORDER BY 1, 2"

# AWS: usage against credits, per day (macOS date). Needs `aws login`, costs
# $0.01 a call, and its most recent days can still move after you read them.
aws ce get-cost-and-usage --granularity DAILY --metrics UnblendedCost \
  --time-period Start=$(date -v1d +%F),End=$(date -v+1d +%F) \
  --group-by Type=DIMENSION,Key=RECORD_TYPE
```

## Trade-offs vs. a single-cloud GCP stack

- **WAF**: Cloud Armor's tunable OWASP CRS is replaced by Cloudflare's **Free
  Managed Ruleset** (lighter coverage). There is no rate-limit rule: none is
  declared in `cloudflare/`. To restore parity: Cloudflare paid WAF. AWS WAF on
  CloudFront would cover only the traffic that origin serves.
- **WebP content negotiation**: a server-side `Accept`-based `.jpg→.webp`
  rewrite has no static-hosting equivalent. Prefer `<picture>` / direct `.webp`
  references in HTML, or Cloudflare Polish (paid).
- **Origin-side request blocking** (deny dotfiles/`.json`/scripts) is replaced
  by **not staging** those files: `tools/site-publish.filter` is the single
  source of truth for what's public, on all three origins.
