# In Google Cloud, every service (Cloud Run, logging, etc.) is fronted by an
# "API" that must be explicitly turned ON for a project before you can use it.
# A brand-new project has almost everything disabled, so this file's job is to
# enable the APIs csoh.org depends on (least privilege: a smaller enabled
# surface is a smaller attack surface). Three entries below are enabled and
# used by nothing in this configuration: Cloud Build, Container Analysis and
# Secret Manager. Each one's comment says so. Dropping one is a change to the
# list, not to a comment.
# A `locals` block defines named values local to this Terraform configuration.
# Think of them as constants you can reference elsewhere as `local.<name>`.
# They reduce repetition and give a meaningful name to a value (here, the list
# of API service identifiers we want enabled).
locals {
  # No compute, certificatemanager or dns: Cloud Run is a direct Cloudflare
  # origin, so there is no GCP load balancer or managed certificate.
  # Each string below is the unique "service name" Google uses to identify an
  # API. Enabling it is the equivalent of flipping the "Enable API" switch in
  # the Cloud Console. The list is iterated over by the resource further down.
  required_apis = [
    # Artifact Registry: the private Docker image repository where CI pushes
    # the nginx container image. Cloud Run pulls the image from here.
    "artifactregistry.googleapis.com",
    # Cloud Run: the serverless platform that runs the nginx container which
    # serves the static site (this is csoh.org's GCP origin behind Cloudflare).
    "run.googleapis.com",
    # IAM (Identity and Access Management): the service that manages "who can
    # do what" - service accounts and their roles/permissions.
    "iam.googleapis.com",
    # IAM Credentials: needed to mint short-lived tokens and impersonate
    # service accounts (used by Workload Identity Federation, see wif.tf).
    "iamcredentials.googleapis.com",
    # Security Token Service (STS): exchanges an external OIDC token (the one
    # GitHub Actions presents) for a temporary Google credential - the core of
    # keyless, no-stored-secrets deploys.
    "sts.googleapis.com",
    # Cloud Resource Manager: lets Terraform read/manage project-level settings
    # such as IAM policy. Many other APIs depend on it being enabled.
    "cloudresourcemanager.googleapis.com",
    # Cloud Logging: collects logs from Cloud Run and other services.
    "logging.googleapis.com",
    # Cloud Monitoring: metrics, dashboards, and alerting (see monitoring.tf).
    "monitoring.googleapis.com",
    # Cloud Build: Google's managed build service. Enabled, and used by
    # nothing here: the container is built on the GitHub Actions runner.
    "cloudbuild.googleapis.com",
    # Container Analysis: stores and serves metadata (e.g. vulnerability scan
    # results) about container images. Enabled, and used by nothing here:
    # images are scanned by Trivy in CI (see the note below).
    "containeranalysis.googleapis.com",
    # Binary Authorization: a deploy-time gate that makes Cloud Run refuse an
    # image the project's policy does not admit. The policy here admits only
    # images from this project's own repositories (binary_authorization.tf).
    "binaryauthorization.googleapis.com",
    # NOTE: Container Scanning (containerscanning.googleapis.com) is deliberately
    # NOT enabled. Image vulnerability scanning is done by Trivy, an
    # open-source scanner, in every workflow that builds the image
    # (deploy.yml, deploy-qa.yml and pr-preview.yml), and a finding fails the
    # run before the image is pushed or deployed. We do not want GCP's
    # automatic Artifact Registry scanning turned on: leave it disabled.
    # Secret Manager: secure storage for secrets. Enabled, and used by nothing
    # here: no resource in this configuration stores a secret in it.
    "secretmanager.googleapis.com",
    # Cloud Billing Budget API: creates and reads the monthly cost budget in
    # budget.tf. Budgets live on the billing account, but the calls are counted
    # against this project, so the API has to be switched on here.
    "billingbudgets.googleapis.com",
    # Cloud Billing API: lets budget.tf look up which billing account this
    # project is linked to, instead of writing that ID into a public repo.
    "cloudbilling.googleapis.com",
  ]
}

# A `resource` block tells Terraform to CREATE and manage a real cloud object
# (as opposed to a `data` source, which only READS something that already
# exists). The first label "google_project_service" is the resource type - it
# comes from the Google provider configured in versions.tf, which is the plugin
# that translates these blocks into Google Cloud API calls. The second label
# "apis" is a local name we choose to refer to this resource elsewhere.
# This particular resource type enables a single API on a project.
resource "google_project_service" "apis" {
  # `for_each` creates one copy of this resource per element in a set/map -
  # here, one "enable this API" object for each entry in required_apis. (Using
  # for_each instead of a single block keeps each API tracked individually in
  # state, so adding/removing one API only touches that one.) `toset(...)`
  # converts the list into a set, which is the type for_each expects; it also
  # makes each API name its own stable key. `local.required_apis` references
  # the local value defined above.
  for_each = toset(local.required_apis)
  # Which GCP project to enable the API in. `var.project_id` reads the input
  # variable defined in variables.tf (default "csoh-org-495800"). Referencing a
  # variable like this avoids hard-coding the project ID in many places.
  project = var.project_id
  # The API to enable for this instance of the loop. Inside a for_each block,
  # `each.value` is the current element - here the API name string (and because
  # we used toset, `each.key` is the same string).
  service = each.value
  # By default, removing this resource (or `terraform destroy`) would DISABLE
  # the API. Setting this to false leaves the API enabled on destroy, so we
  # don't accidentally break other resources or projects still relying on it.
  disable_on_destroy = false
}
