# An `output` is a value Terraform prints after `terraform apply` and saves in
# its state file so other tools can read it. Think of outputs as the "return
# values" of this Terraform module: they surface a few useful facts about the
# real Azure objects we just created (hostnames, names, IDs) so humans and
# automation don't have to dig through the Azure Portal to find them. Each
# `output "NAME" { ... }` block has a `description` (a human note) and a `value`
# (what to publish). The values below read attributes off resources defined in
# the sibling files (storage.tf, identity.tf) using the form
# `TYPE.NAME.attribute`: for example `azurerm_storage_account.site.name` means
# "the `name` attribute of the storage account resource named `site`".
#
# The deploy workflow (.github/workflows/deploy.yml) needs some of these values
# to know which storage account to upload to and which identity to log in as.
# It does not run Terraform or read the state file. After an apply, a person
# copies the value into a GitHub repo Variable (Settings, Variables), and the
# workflow reads the Variable. Each comment below names the Variable, where
# there is one; infra/README.md ("Build & publish") has the whole table.
#
# The hostname of the Azure static-website endpoint, e.g.
# "csohorgsite.z13.web.core.windows.net" (no "https://" prefix, which is why the
# description says to strip the scheme). Cloudflare's load balancer treats this
# hostname as the "Azure origin": one of the three backends it forwards visitor
# traffic to when it routes a request to the Azure cloud. `primary_web_host` is
# the bare host; the `..._endpoint` output below is the same thing with the full
# "https://" URL. The Cloudflare stack takes this value as
# var.azure_origin_host, and the repo Variable AZURE_ORIGIN_HOST holds the same
# hostname so the deploy can check this origin directly after publishing.
output "static_website_host" {
  description = "Azure $web static-website hostname - the Cloudflare LB origin for Azure (strip the https:// scheme from the endpoint)."
  value       = azurerm_storage_account.site.primary_web_host
}

# Same static-website address as above, but the full HTTPS URL (e.g.
# "https://csohorgsite.z13.web.core.windows.net/"). Handy for opening the Azure
# origin directly in a browser or curl to confirm it serves the site before
# Cloudflare is pointed at it. Azure issues and renews the TLS certificate for
# this endpoint automatically, so it is HTTPS out of the box.
output "static_website_endpoint" {
  description = "Full HTTPS endpoint for the static website."
  value       = azurerm_storage_account.site.primary_web_endpoint
}

# The name of the storage account that holds the site's files (defined in
# storage.tf, e.g. "csohorgsite"). During a deploy, CI runs
# `az storage blob sync` to copy the freshly built site into the account's
# special `$web` container and remove files that are gone; that command needs
# the exact account name to target. The workflow reads the name from the repo
# Variable AZURE_STORAGE_ACCOUNT, which is filled in from this output.
output "storage_account_name" {
  description = "Storage account name for `az storage blob upload-batch` in CI."
  value       = azurerm_storage_account.site.name
}

# The client ID of the Entra ID (Azure Active Directory) application that
# GitHub Actions logs in as, defined in identity.tf. Remember deploys are
# keyless: instead of a stored password, the workflow presents a short-lived
# OIDC token from GitHub and Azure trusts it (this is "OIDC federation"). To
# start that login, the `azure/login` step must be told which app to
# authenticate as. That identifier is this client ID: the workflow passes the
# repo Variable AZURE_CLIENT_ID, filled in from this output, as the step's
# `client-id` input. A client ID is a public identifier, not a secret (it
# grants nothing by itself: only the approved GitHub workflow can complete the
# federated login), so this output is plain text and is deliberately not
# marked `sensitive`.
output "github_client_id" {
  description = "Entra app client ID for the azure/login OIDC step (AZURE_CLIENT_ID)."
  value       = azuread_application.github.client_id
}

# The tenant ID is the unique identifier of the Entra ID directory (the Azure
# "tenant", your organization's whole identity boundary) that the app above
# lives in. The `azure/login` step needs it alongside the client ID to know
# WHICH directory to authenticate against. deploy.yml has the tenant ID written
# into it as the step's `tenant-id` input (there is no repo Variable for it),
# so this output is the value to compare that line with. Rather than
# referencing a resource we created, this value comes from a `data` source:
# `data.azuread_client_config.current` (see identity.tf) reads back facts about
# whoever is currently running Terraform, and `.tenant_id` is the tenant they
# are signed into. A tenant ID is not a secret either, so it is published as
# plain text.
output "tenant_id" {
  description = "Entra tenant ID (AZURE_TENANT_ID) for the azure/login OIDC step."
  value       = data.azuread_client_config.current.tenant_id
}
