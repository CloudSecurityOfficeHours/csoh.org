# An `output` is a value Terraform prints after `terraform apply` and stores in
# its state file so other tools can read it. Think of outputs as the "return
# values" of this Terraform module: they expose a few useful facts about the
# real cloud objects we just created (names, IDs, addresses) so that humans and
# automation don't have to go hunting through the AWS console for them. Each
# `output "NAME" { ... }` block has a `description` (a human note) and a `value`
# (what to publish). The values here pull attributes off resources defined in
# the sibling files (s3.tf, cloudfront.tf, oidc.tf) by writing
# `TYPE.NAME.attribute`.
#
# The deploy workflow (.github/workflows/deploy.yml) needs these values to know
# which bucket to upload to, which CDN to refresh, and which role to log in as.
# It does not run Terraform or read the state file. After an apply, a person
# copies each value into a GitHub repo Variable (Settings, Variables), and the
# workflow reads the Variable. Each comment below names the Variable its
# output fills; infra/README.md ("Build & publish") has the whole table.
#
# The public hostname AWS assigned to the CloudFront distribution, e.g.
# "d111111abcdef8.cloudfront.net". Cloudflare's load balancer is configured to
# treat this hostname as the "AWS origin": the backend it forwards visitor
# traffic to when it picks the AWS cloud. The Cloudflare stack takes it as
# var.aws_origin_host (../cloudflare/variables.tf shows the command that reads
# it from this output). The repo Variable AWS_ORIGIN_HOST holds the same
# hostname, so the deploy can check this origin directly after publishing.
output "cloudfront_domain" {
  description = "CloudFront distribution hostname - this is the Cloudflare LB origin address for AWS."
  value       = aws_cloudfront_distribution.site.domain_name
}

# CloudFront's internal ID for the distribution (e.g. "E1A2B3C4D5E6F7"), which
# is different from the hostname above. After every deploy, the CI pipeline runs
# `aws cloudfront create-invalidation` to tell CloudFront to throw away its
# cached copies of the old files; that command needs the distribution ID to know
# WHICH distribution to clear. The workflow reads it from the repo Variable
# AWS_CLOUDFRONT_DISTRIBUTION_ID, which is filled in from this output.
output "cloudfront_distribution_id" {
  description = "Distribution ID for `aws cloudfront create-invalidation` in CI."
  value       = aws_cloudfront_distribution.site.id
}

# The name of the private S3 bucket that holds the site's files (defined in
# s3.tf). During a deploy, CI runs `aws s3 sync dist s3://<this-name>` to copy
# the freshly built site into the bucket; it needs the exact bucket name to
# target. The workflow reads the name from the repo Variable AWS_BUCKET_NAME,
# which is filled in from this output.
output "bucket_name" {
  description = "S3 origin bucket for `aws s3 sync` in CI."
  value       = aws_s3_bucket.site.bucket
}

# The ARN (Amazon Resource Name, AWS's globally-unique ID for an object) of the
# IAM role that GitHub Actions temporarily "assumes" to deploy, defined in
# oidc.tf. Remember deploys are keyless: instead of a stored access key, the
# workflow presents a short-lived OIDC token and asks AWS to let it become this
# role. To start that exchange, the GitHub Actions login step must be told the
# role's ARN, which it reads from the repo Variable AWS_PUBLISHER_ROLE_ARN,
# filled in from this output. The ARN is not a secret (it grants nothing on its
# own: only the approved workflow can actually assume the role), so this
# output is plain text and is intentionally not marked `sensitive`.
output "publisher_role_arn" {
  description = "IAM role ARN the GitHub Actions publish job assumes via OIDC."
  value       = aws_iam_role.publisher.arn
}
