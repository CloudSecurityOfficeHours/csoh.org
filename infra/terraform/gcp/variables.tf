# --- What this file does ---
# This file declares the INPUT VARIABLES for the GCP side of the website.
# Think of a Terraform "variable" as a named setting (like a function
# argument): you define it once here, then the other .tf files in this folder
# read its value with the syntax `var.NAME` (for example `var.project_id`).
# Keeping these values in one place means you change a setting here instead of
# hunting for the same string copy-pasted across many files.
#
# Each `variable` block can declare three things we use below:
#   - description : a human note explaining what the value is for.
#   - type        : the kind of value allowed. `string` means ordinary text.
#   - default     : the value used when no one passes another one in. Because
#                   every variable here has a default, this configuration runs
#                   without anyone having to supply values by hand.
# None of these are marked `sensitive`, because they are all public, non-secret
# identifiers (project IDs, repo names, a domain) - there are no passwords or
# keys here. (Keyless deploys via OIDC are exactly why no secrets are needed.)

# The GCP "project" is the top-level container that owns and bills for all the
# Google Cloud resources in this folder (the Cloud Run service, its container
# registry, the deploy identity, etc.). Every resource must say which project
# it belongs to, so almost every other file references `var.project_id`. The
# trailing number in the default is auto-assigned by Google when the project
# is created and makes the ID globally unique.
variable "project_id" {
  description = "GCP project ID"
  type        = string
  default     = "csoh-org-495800"
}

# The project NUMBER is a second, numeric ID for the same project (the
# `project_id` above is the human-readable text name; this is its numeric
# twin). Some Google APIs insist on the number rather than the text ID. Here
# it is needed to build the long "principal://..." identifiers in wif.tf and
# preview.tf, each of which names the one GitHub job subject allowed to act
# as a deployer. Workload Identity Federation (WIF) is GCP's way of letting an
# outside system like GitHub Actions authenticate WITHOUT a stored password or
# key file. The WIF provider name in outputs.tf and the project filter of the
# budget in budget.tf are built from the number too.
variable "project_number" {
  description = "GCP project number (used for WIF principal)"
  type        = string
  default     = "23727240440"
}

# A GCP "region" is a geographic cluster of data centers (here `us-central1`,
# in Iowa). Resources live in a region, and you generally want related ones in
# the SAME region for low latency and so they can talk cheaply. This value
# tells the Cloud Run services (cloud_run.tf, preview.tf) and the Artifact
# Registry container repositories (artifact_registry.tf, preview.tf) where to
# live, and is also fed to the `google` providers in versions.tf as their
# default location.
variable "region" {
  description = "Primary region for Cloud Run + Artifact Registry"
  type        = string
  default     = "us-central1"
}

# The public website address visitors type into their browser. Nothing in
# this stack references this variable: Cloudflare owns the real domain at the
# edge and forwards traffic to Cloud Run's built-in *.run.app URL. It records
# the name and configures nothing.
variable "domain" {
  description = "Production domain"
  type        = string
  default     = "csoh.org"
}

# The next two variables name the one GitHub repository trusted to deploy
# this site, with no stored credentials. They are stitched into the WIF rules
# in wif.tf and preview.tf: when a GitHub Actions run asks GCP for access, GCP
# checks the run's identity token (its "claims") against these values and
# only hands back a short-lived token if they match. This is the heart of
# "least privilege" + "keyless" auth: only a job from this repository, running
# in one of the environments wif.tf names, can act as a deployer identity. The
# third variable, github_branch, is declared and referenced by nothing.

# Which GitHub account (organization or user) owns the repo. Combined with
# `github_repo` below, it forms the full "owner/repo" string that wif.tf
# requires every incoming token to carry, so a workflow in some OTHER repo
# cannot mint a token for this project.
variable "github_owner" {
  description = "GitHub org/user that owns the repo"
  type        = string
  default     = "CloudSecurityOfficeHours"
}

# The repository's own name (the part after the slash in "owner/repo"). Paired
# with `github_owner` above to identify the one allowed source repo.
variable "github_repo" {
  description = "GitHub repo name"
  type        = string
  default     = "csoh.org"
}

# The single git branch (here `main`) that is meant to perform production
# deploys.
#
# NOTHING IN THIS STACK REFERENCES THIS VARIABLE, and the same-named variable
# in aws/ and azure/ is unreferenced too. Do not read its presence as branch
# enforcement. The enforcement is in wif.tf, which requires `assertion.sub`
# to name a GitHub Environment, and production deploys use
# `repo:<owner>/<repo>:environment:production` (matching aws/oidc.tf and
# azure/identity.tf). Gating on `assertion.repository` alone would let any
# workflow on any branch mint deployer credentials.
#
# Enforcing the ENVIRONMENT rather than the ref is the stronger choice: the
# `production` GitHub Environment is itself restricted to `main` by a
# deployment branch policy, so the environment pin transitively enforces this
# branch AND adds a gate that a ref check alone would not (a workflow can lie
# about nothing here, but it can trivially run on `main` without entering the
# environment). The variable documents the intended branch and configures
# nothing.
variable "github_branch" {
  description = "Branch authorized to deploy (enforced via the production environment's branch policy, not directly in wif.tf)"
  type        = string
  default     = "main"
}

# Where the monthly cost budget in budget.tf sends its alerts. A list, so more
# than one person can be told. The default is the admin@csoh.org mailbox this
# domain already publishes as its contact (security.txt, the CAA iodef record,
# DMARC reports) rather than a personal address: it is public already, and it
# keeps a person's inbox out of a public repository. Override it with e.g.
#   TF_VAR_budget_alert_emails='["you@example.com"]'
variable "budget_alert_emails" {
  description = "Email addresses that receive the monthly cost budget alerts (budget.tf)."
  type        = list(string)
  default     = ["admin@csoh.org"]
}
