# --- What this file does ---
# Pull request previews. Every open pull request from a branch in this repo,
# unless a bot opened it, gets its own URL on Cloud Run, built from the PR's
# head commit, and the URL goes away when the PR is approved, gets a
# changes-requested review, or is closed. .github/workflows/pr-preview.yml
# drives it; this file holds the cloud side.
#
# The shape: ONE Cloud Run service, csoh-site-preview, and one *revision tag*
# per pull request. A revision tag gives a single revision its own hostname
# (pr-123---csoh-site-preview-<hash>.a.run.app) without sending it any
# of the service's main traffic. Deploying a PR is "add a revision with no
# traffic and tag it pr-<n>"; removing the preview is "drop the tag, then
# delete revisions nothing points at".
#
# Why one shared service rather than a service per PR: Cloud Run IAM can be
# granted on a single service, which is exactly how the QA deployer is scoped
# (service_accounts.tf). A service per PR would need run.admin across the
# whole project, which includes the production csoh-site service. One service
# keeps the preview identity unable to touch production or QA, with no IAM
# Conditions involved.
#
# Why a separate Artifact Registry repo: the csoh-containers repo has mutable
# tags, and production deploys whatever an existing csoh-site:<sha> tag
# resolves to. Write access there would let a pull request job overwrite a tag
# that QA or production later reuses. Preview images therefore live in
# csoh-previews, and the preview identity can write nowhere else.
#
# Nothing here is promoted. QA_PIPELINE_README.md's rule that QA and
# production images must stay identical does not extend to previews: the
# preview workflow rewrites robots.txt before building, so the image differs on
# purpose and must never be pushed to csoh-containers.

# ---------------------------------------------------------------------------
# Image repository for preview builds only.
# ---------------------------------------------------------------------------
resource "google_artifact_registry_repository" "previews" {
  project       = var.project_id
  location      = var.region
  repository_id = "csoh-previews"
  description   = "Pull request preview images. Never deployed to production or QA."
  format        = "DOCKER"

  # Tags stay mutable, which is the API default, so there is no docker_config
  # block. The cleanup rule below depends on that: Artifact Registry will not
  # delete a tagged image under immutable tags. Writing
  # `docker_config { immutable_tags = false }` here is not equivalent in
  # practice: the API omits the block for a repository created mutable, so
  # every plan would show it being added.
  #
  # Preview images are disposable. A tagged revision keeps serving after its
  # image is gone only while an instance is warm, so the window is long enough
  # to outlast any pull request that is still being worked on, and the daily
  # sweep in pr-preview.yml removes the tag long before then for closed ones.
  cleanup_policies {
    id     = "delete-after-30d"
    action = "DELETE"
    condition {
      tag_state  = "ANY"
      older_than = "2592000s" # 30d
    }
  }

  depends_on = [google_project_service.apis]
}

# ---------------------------------------------------------------------------
# The preview service. Configured like site_qa so a preview exercises the same
# nginx serving path, with a lower instance cap.
# ---------------------------------------------------------------------------
resource "google_cloud_run_v2_service" "site_preview" {
  project  = var.project_id
  name     = "csoh-site-preview"
  location = var.region

  # The public internet can reach the service, the same setting as csoh-site
  # and csoh-site-qa. Nothing sits in front of a preview: there is no
  # Cloudflare record for it, so a tag URL is requested directly at run.app.
  ingress = "INGRESS_TRAFFIC_ALL"

  # Opt this service in to the project's Binary Authorization policy
  # (binary_authorization.tf), which allowlists the csoh-previews repository
  # for exactly this purpose. Without the opt-in this service would run any
  # image its deployer could name.
  binary_authorization {
    use_default = true
  }

  # Service-level floor of zero: a preview nobody is looking at runs no
  # container and bills nothing.
  scaling {
    min_instance_count = 0
  }

  template {
    # The same role-less runtime identity the other two services run as
    # (service_accounts.tf), so a preview container can call no GCP API.
    service_account = google_service_account.cloud_run_runtime.email

    # Per-revision bounds. Two copies is plenty for someone reading a preview,
    # and it caps what a flood of requests to a tag URL can start.
    scaling {
      min_instance_count = 0
      max_instance_count = 2
    }

    containers {
      # Placeholder. The service's main URL keeps serving this; previews are
      # reached only through their pr-<n> tag URLs.
      image = "us-docker.pkg.dev/cloudrun/container/hello"

      # nginx listens on port 80 inside the container, as in the Dockerfile.
      ports {
        container_port = 80
      }

      # The same limits as csoh-site and csoh-site-qa: one vCPU and 256 MiB per
      # copy, CPU billed only while a request is being handled, and extra CPU
      # during startup so a cold preview answers sooner.
      resources {
        limits = {
          cpu    = "1"
          memory = "256Mi"
        }
        cpu_idle          = true
        startup_cpu_boost = true
      }

      # A revision counts as started once GET / answers on port 80. Three
      # failed checks, five seconds apart, mark it failed, and the workflow's
      # deploy step fails with it.
      startup_probe {
        http_get {
          path = "/"
          port = 80
        }
        initial_delay_seconds = 1
        period_seconds        = 5
        failure_threshold     = 3
      }
    }
  }

  # The traffic block the service is created with. The workflow rewrites it on
  # every preview deploy, which is why `traffic` is in ignore_changes below.
  traffic {
    type    = "TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST"
    percent = 100
  }

  lifecycle {
    # The workflow owns the image, the revision name and the traffic block.
    # Each PR deploy replaces the template image, and
    # `gcloud run deploy --no-traffic --tag` rewrites the traffic block: it
    # pins the main traffic to the revision that was serving and adds one
    # zero-percent tagged entry per open PR. Without ignoring `traffic`, the
    # next apply would strip every preview tag.
    #
    # To tag the new revision, gcloud also names it, so the template carries
    # that name (csoh-site and csoh-site-qa deploy without a tag and leave it
    # unset). Without ignoring `template[0].revision`, every plan would clear
    # the name, and applying that starts a new, untagged revision.
    ignore_changes = [
      template[0].containers[0].image,
      template[0].revision,
      traffic,
      client,
      client_version,
    ]
  }

  depends_on = [
    google_project_service.apis,
    google_artifact_registry_repository.previews,
  ]
}

# Previews are public, the same as the QA and production *.run.app origins.
# Only branches in this repo get a preview, so the content comes from people
# who already have write access.
resource "google_cloud_run_v2_service_iam_member" "public_invoker_preview" {
  project  = google_cloud_run_v2_service.site_preview.project
  location = google_cloud_run_v2_service.site_preview.location
  name     = google_cloud_run_v2_service.site_preview.name
  role     = "roles/run.invoker"
  member   = "allUsers"
}

# ---------------------------------------------------------------------------
# The preview deploy identity. Same pattern as csoh-deployer-qa, pointed at
# the preview service and the preview image repo.
# ---------------------------------------------------------------------------
resource "google_service_account" "deployer_preview" {
  project      = var.project_id
  account_id   = "csoh-deployer-preview"
  display_name = "csoh.org GitHub Actions PR preview deployer"
  description  = "Impersonated by pr-preview.yml via WIF to manage revision tags on csoh-site-preview only."
}

# run.admin on the one service: deploy revisions, add and remove tags, delete
# revisions. Nothing outside csoh-site-preview.
resource "google_cloud_run_v2_service_iam_member" "deployer_preview_run_admin" {
  project  = google_cloud_run_v2_service.site_preview.project
  location = google_cloud_run_v2_service.site_preview.location
  name     = google_cloud_run_v2_service.site_preview.name
  role     = "roles/run.admin"
  member   = "serviceAccount:${google_service_account.deployer_preview.email}"
}

# Read-only, project wide. gcloud polls operations and lists revisions through
# project-level endpoints that a service-scoped grant does not cover; the QA
# deployer needs the same grant for the same reason.
resource "google_project_iam_member" "deployer_preview_run_viewer" {
  project = var.project_id
  role    = "roles/run.viewer"
  member  = "serviceAccount:${google_service_account.deployer_preview.email}"
}

# Push access to the preview image repository only. The grant is on the
# csoh-previews repository, not on the project, so this identity cannot write
# to csoh-containers, whose tags production and QA deploy from.
resource "google_artifact_registry_repository_iam_member" "deployer_preview_ar_writer" {
  project    = google_artifact_registry_repository.previews.project
  location   = google_artifact_registry_repository.previews.location
  repository = google_artifact_registry_repository.previews.repository_id
  role       = "roles/artifactregistry.writer"
  member     = "serviceAccount:${google_service_account.deployer_preview.email}"
}

# Lets the deployer start revisions that run as the role-less runtime SA.
resource "google_service_account_iam_member" "deployer_preview_act_as_runtime" {
  service_account_id = google_service_account.cloud_run_runtime.name
  role               = "roles/iam.serviceAccountUser"
  member             = "serviceAccount:${google_service_account.deployer_preview.email}"
}

# Trust for jobs that declare `environment: pr-preview`, bound to this SA only.
# The pool-wide gate is the attribute_condition in wif.tf, which must list the
# same subject.
#
# The `pr-preview` GitHub Environment has no deployment branch policy, because
# pull request heads are arbitrary branches. So any branch in this repository
# can obtain this identity, and the grants above are the whole control: one
# service, one image repository, read-only everywhere else. Never bind this
# subject to an identity that can do more.
resource "google_service_account_iam_member" "deployer_preview_wif_binding" {
  service_account_id = google_service_account.deployer_preview.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principal://iam.googleapis.com/projects/${var.project_number}/locations/global/workloadIdentityPools/${google_iam_workload_identity_pool.github.workload_identity_pool_id}/subject/repo:${var.github_owner}/${var.github_repo}:environment:pr-preview"
}
