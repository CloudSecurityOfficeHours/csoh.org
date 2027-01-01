# Solo builder path: source sheet

The facts the page `cloud-security-for-solo-builders.html` is written from, and the facts its reviews check it against. The design is `docs/superpowers/specs/2027-01-01-solo-builder-path-design.md` and the plan is `docs/superpowers/plans/2027-01-01-solo-builder-path.md`.

## How to read it

Each of stages 1 to 4 has a step table and a provider table.

- `id` is the step's slug. The step block on the page has `id="step-<id>"`.
- `Go deeper` is a section of a page on this site, written as the page and the section's id, or a whole page where the page itself is the example or the how-to. `none` means the site has no page this reader could use, and the step goes without that part.
- `Chain` is a kill chain slug, or `none`. The page links `breaches/beginner/<slug>.html`.
- `Role` is `way-in` when the step's gap was the chain's opening move, and `limits` when the chain's technical page names the step's control under "How to Defend Against This Chain".
- `Support` quotes what backs the role: the opening move as `breach-lessons.html` states it, the heading in the defend section, or both.
- `Time` and `Cost` use the page's fixed values.
- In a provider table a cell pair is what the thing is called in that provider's documentation and the address of the page. `n/a` means the step needs no name from that provider. `checked` is the day every address in the row was opened in a browser and landed on the page named, with no sign-in.

## Which candidates became steps

The design lists 27 candidates for stages 1 to 4. Twenty are steps. The other seven went as follows.

- The domain and its registrar: the registrar is named in the laptop and passwords step as one of the accounts to protect first. Mail authentication is a "What can wait" item in stage 1, until the first email sent to customers from the domain.
- A deploy identity that can do only the deploy: merged into the keyless deploys step, because the narrow role is set up in the same sitting as the federation.
- Let the provider run what it can: merged into the step on what the internet can reach, as the alternative to looking after a server.
- Closing what the internet can reach (firewall rules, databases, servers, internal tools) was not among the candidates. The final review found it missing, and the public storage step was widened to hold it.
- Updates that arrive without you remembering: packages are in the pinning step (a pin with nothing proposing updates goes stale) and in stage 5's monthly review. A server's operating system is in the step on what the internet can reach.
- Customer secrets you hold: moved to stage 5 as what a new integration triggers, with `saas-security.html#oauth` and the `coupler-io` chain.
- A security contact and a way to report a flaw: merged into the incident plan step.
- A public page saying how the product is secured: merged with the questionnaire step, because both are the same written account.

## Stage 1

Day one: the accounts you own.

| id | Do this | Go deeper | Chain | Role | Support | Time | Cost |
|---|---|---|---|---|---|---|---|
| owner-account | Put the strongest sign-in the provider offers on the account that owns everything, remove any access keys from it, and make a separate admin user for daily work | `iam.html#mfa` | `snowflake-unc5537` | way-in | Opening move: infostealer credentials, no MFA. Heading: Require strong authentication for every Snowflake user, human and service. | About an hour | Free |
| way-back-in | Set up a second way to sign in and a way to recover the account, and make both as strong as the sign-in itself | none | `storm-2949-entra-sspr` | way-in | Opening move: suspected self-service password reset (SSPR) abuse through social engineering. Heading: Treat self-service password reset as a credential-issuance system and protect it like one. | About an hour | Free |
| spending-alert | Set a monthly budget with an alert that emails you well below the figure that would hurt | none | `black-october-ai-platforms` | limits | Heading: Scope AI keys by model, region and budget. Its text says to set budget alerts and quotas low enough that abuse hits a ceiling, and to review billing as a security signal. | Minutes | Free |
| laptop-and-passwords | Encrypt the laptop's disk, turn on automatic updates, and keep every work password in a password manager with its own strong sign-in | `human-risk.html#personal-credentials` | `lastpass` | way-in | Opening move: a developer's work laptop, then a keylogger on an unmanaged home PC. Heading: Keep production credentials off home computers. | About an hour | Free |
| separate-production | Put production in its own account, subscription or project, apart from anything you experiment in | `landing-zones.html#when-not` | `midnight-blizzard-microsoft` | way-in | Opening move: password spray on a legacy test tenant with no MFA. Heading: Bring non-production tenants under the same identity baseline as production, or delete them. | About an hour | Free |

| id | AWS | AWS doc | Azure | Azure doc | Google Cloud | Google Cloud doc | checked |
|---|---|---|---|---|---|---|---|
| owner-account | Root user | https://docs.aws.amazon.com/IAM/latest/UserGuide/root-user-best-practices.html | Global Administrator role | https://learn.microsoft.com/en-us/entra/identity/role-based-access-control/best-practices | Super administrator account | https://docs.cloud.google.com/resource-manager/docs/super-admin-best-practices | 2027-01-01 |
| owner-account | An administrative user in IAM Identity Center | https://docs.aws.amazon.com/singlesignon/latest/userguide/quick-start-default-idc.html | A second user in Microsoft Entra ID | https://learn.microsoft.com/en-us/entra/fundamentals/how-to-create-delete-users | A second Google account, granted a role on the project | https://docs.cloud.google.com/iam/docs/granting-changing-revoking-access | 2027-01-01 |
| owner-account | n/a | n/a | Owner role on the subscription | https://learn.microsoft.com/en-us/azure/role-based-access-control/role-assignments-portal-subscription-admin | n/a | n/a | 2027-01-01 |
| way-back-in | A second passkey or security key for the root user | https://docs.aws.amazon.com/IAM/latest/UserGuide/enable-fido-mfa-for-root.html | Emergency access accounts | https://learn.microsoft.com/en-us/entra/identity/role-based-access-control/security-emergency-access | Backup codes | https://support.google.com/accounts/answer/1187538 | 2027-01-01 |
| spending-alert | AWS Budgets | https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html | Budgets in Cost Management | https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets | Budgets and budget alerts | https://docs.cloud.google.com/billing/docs/how-to/budgets | 2027-01-01 |
| separate-production | A second account, created with AWS Organizations | https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_accounts_create.html | A second subscription | https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/create-subscription | A second project | https://docs.cloud.google.com/resource-manager/docs/creating-managing-projects | 2027-01-01 |
| separate-production | The newer sign-up, with projects and no root user | https://docs.aws.amazon.com/accounts/latest/reference/sign-up-for-aws.html | n/a | n/a | n/a | n/a | 2027-01-01 |
| separate-production | A second project under the newer sign-up | https://docs.aws.amazon.com/accounts/latest/reference/create-project.html | n/a | n/a | n/a | n/a | 2027-01-01 |

What can wait, and what ends the wait:

- A landing zone and a multi-account layout: a second workload or a second team. `landing-zones.html#when-not`
- Mail authentication for the domain: the first email you send customers from it. No page on this site covers it, so the item carries no link.
- Single sign-on across your tools: a second person who needs access. `iam.html#federation`

## Stage 2

Before the first deploy: the pipeline.

| id | Do this | Go deeper | Chain | Role | Support | Time | Cost |
|---|---|---|---|---|---|---|---|
| keyless-deploys | Let the build sign in to the cloud with a short-lived token and no stored key, as an identity that can do the deploy and nothing else | `howto/replace-ci-keys-with-oidc.html` | `codecov-bash-uploader` | limits | Heading: Stop putting long-lived secrets in the CI environment at all. | An afternoon | Free |
| secrets-out-of-repo | Keep every secret out of the repository, turn on a scanner that blocks a commit holding one, and know the first three things to do when one leaks | `howto/leaked-aws-key.html`; `version-control.html#security` | `microsoft-sas-leak` | way-in | Opening move: over-permissioned token in public GitHub. Heading: Run secret scanning across all repositories including SAS token patterns. | About an hour | Free |
| pin-dependencies | Pin what the build pulls in (actions by commit, packages by lockfile) and let a bot propose the updates | `software-supply-chain.html#do-first`; `github-actions.html#security` | `tj-actions-changed-files` | way-in | Opening move: compromised GitHub Action retagged to malicious commit. Heading: Pin third-party Actions to a full commit SHA, not a mutable tag. | An afternoon | Free |
| audit-logging | Turn on the provider's audit log for every region and keep it where the workload cannot delete it | `cloud-logging.html#control` | `scylladb-cloud` | limits | Heading: Keep the logs that answer impact questions. | About an hour | Free allowance |
| ai-assistants | Decide what an AI coding assistant or agent may read and run on your machine, and keep credentials out of its reach | `mcp-security.html#defenses` | `nx-s1ngularity` | limits | Heading: Treat installed AI agents as a credential-access surface with their own threat model. | About an hour | Free |

| id | AWS | AWS doc | Azure | Azure doc | Google Cloud | Google Cloud doc | GitHub | GitHub doc | checked |
|---|---|---|---|---|---|---|---|---|---|
| keyless-deploys | OpenID Connect (OIDC) identity provider in IAM | https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_providers_create_oidc.html | Workload identity federation | https://learn.microsoft.com/en-us/entra/workload-id/workload-identity-federation | Workload Identity Federation | https://docs.cloud.google.com/iam/docs/workload-identity-federation | OpenID Connect | https://docs.github.com/en/actions/concepts/security/openid-connect | 2027-01-01 |
| secrets-out-of-repo | AWS Secrets Manager | https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html | Azure Key Vault | https://learn.microsoft.com/en-us/azure/key-vault/general/overview | Secret Manager | https://docs.cloud.google.com/secret-manager/docs/overview | Push protection | https://docs.github.com/en/code-security/concepts/secret-security/push-protection | 2027-01-01 |
| pin-dependencies | n/a | n/a | n/a | n/a | n/a | n/a | Pin actions to a full-length commit SHA | https://docs.github.com/en/actions/reference/security/secure-use | 2027-01-01 |
| audit-logging | AWS CloudTrail trail | https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-create-and-update-a-trail.html | Activity log | https://learn.microsoft.com/en-us/azure/azure-monitor/fundamentals/activity-log | Cloud Audit Logs | https://docs.cloud.google.com/logging/docs/audit | Audit log for your organization | https://docs.github.com/en/organizations/keeping-your-organization-secure/managing-security-settings-for-your-organization/reviewing-the-audit-log-for-your-organization | 2027-01-01 |
| audit-logging | Data events in CloudTrail | https://docs.aws.amazon.com/awscloudtrail/latest/userguide/logging-data-events-with-cloudtrail.html | Resource logs | https://learn.microsoft.com/en-us/azure/azure-monitor/logs/resource-logs | Data Access audit logs | https://docs.cloud.google.com/logging/docs/audit | Security log of a personal account | https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/reviewing-your-security-log | 2027-01-01 |
| audit-logging | CloudWatch alarms for CloudTrail events | https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudwatch-alarms-for-cloudtrail.html | Activity log alert rule | https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/alerts-create-activity-log-alert-rule | Log-based alerting policies | https://docs.cloud.google.com/logging/docs/alerting/log-based-alerts | n/a | n/a | 2027-01-01 |
| audit-logging | n/a | n/a | Microsoft Entra sign-in logs | https://learn.microsoft.com/en-us/entra/identity/monitoring-health/concept-sign-ins | Google Workspace and Cloud Identity audit logs | https://docs.cloud.google.com/logging/docs/audit/gsuite-audit-logging | n/a | n/a | 2027-01-01 |

What can wait, and what ends the wait:

- A SIEM: more alerts than you can read, and someone to read them. `cloud-logging.html#first-events`
- Signed builds and provenance: a customer or a registry that asks for them. `software-supply-chain.html#evidence`
- A private package registry: a second developer, or a dependency you cannot afford to lose. `software-supply-chain.html#consumer-controls`

## Stage 3

Before the first customer's data.

| id | Do this | Go deeper | Chain | Role | Support | Time | Cost |
|---|---|---|---|---|---|---|---|
| customer-sign-in | Use an identity service for customer sign-in and do not store passwords yourself | none | none |  |  | An afternoon | Free allowance |
| tenant-isolation | Write a test that signs in as one customer and asks for another customer's record, and make it part of every build | `api-security.html#bola` | `lightdash-cloud` | limits | Heading: Give each tenant its own storage and an identity that reaches only that storage. | An afternoon | Free |
| internet-exposure | Leave only the website and the customer API open to the internet, and close the database, file storage, servers and internal tools behind them | `howto/close-public-storage.html`; `network-security.html#sg-vs-nacl` | `workos-escaped-research-agent` | way-in | Opening on the technical page: an internal API open to the internet. Heading: Block internet access to every internal tool at the network edge. | An afternoon | Free |
| backups | Back up the data to a place the application's own credentials cannot delete, and restore from it once before a customer depends on it | `backup-dr.html#drills` | `codefinger-s3` | limits | Heading: Enable S3 Versioning and Object Lock, and keep isolated backups. | An afternoon | Paid |
| incident-plan | Write one page: the secrets you hold and how to rotate each, who to tell, and a public address where a stranger can report a flaw | `incident-response.html#runbooks`; `how-csoh-org-is-secured.html#disclosure` | `circleci-session-theft` | limits | Heading: Build the secret inventory before someone tells you to rotate. | About an hour | Free |

| id | AWS | AWS doc | Azure | Azure doc | Google Cloud | Google Cloud doc | checked |
|---|---|---|---|---|---|---|---|
| customer-sign-in | Amazon Cognito user pools | https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-pools.html | Microsoft Entra External ID | https://learn.microsoft.com/en-us/entra/external-id/customers/overview-customers-ciam | Identity Platform | https://docs.cloud.google.com/identity-platform/docs | 2027-01-01 |
| internet-exposure | Security groups | https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html | Network security groups | https://learn.microsoft.com/en-us/azure/virtual-network/network-security-groups-overview | VPC firewall rules | https://docs.cloud.google.com/firewall/docs/firewalls | 2027-01-01 |
| internet-exposure | Public access setting on an Amazon RDS database | https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_VPC.WorkingWithRDSInstanceinaVPC.html | Public network access setting on Azure SQL Database | https://learn.microsoft.com/en-us/azure/azure-sql/database/connectivity-settings?view=azuresql | Authorized networks in Cloud SQL | https://docs.cloud.google.com/sql/docs/postgres/authorize-networks | 2027-01-01 |
| internet-exposure | Session Manager | https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager.html | Azure Bastion | https://learn.microsoft.com/en-us/azure/bastion/bastion-overview | TCP forwarding in Identity-Aware Proxy | https://docs.cloud.google.com/iap/docs/using-tcp-forwarding | 2027-01-01 |
| internet-exposure | S3 Block Public Access | https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html | Anonymous access setting on the storage account | https://learn.microsoft.com/en-us/azure/storage/blobs/anonymous-read-access-prevent | Public access prevention | https://docs.cloud.google.com/storage/docs/public-access-prevention | 2027-01-01 |
| backups | AWS Backup | https://docs.aws.amazon.com/aws-backup/latest/devguide/whatisbackup.html | Azure Backup | https://learn.microsoft.com/en-us/azure/backup/backup-overview | Backup and DR | https://docs.cloud.google.com/backup-disaster-recovery/docs/concepts/backup-dr | 2027-01-01 |
| backups | Encryption for backups in AWS Backup | https://docs.aws.amazon.com/aws-backup/latest/devguide/encryption.html | n/a | n/a | n/a | n/a | 2027-01-01 |
| backups | n/a | n/a | Automated backups in Azure SQL Database | https://learn.microsoft.com/en-us/azure/azure-sql/database/automated-backups-overview?view=azuresql | n/a | n/a | 2027-01-01 |
| incident-plan | Security contact, under alternate contacts | https://docs.aws.amazon.com/accounts/latest/reference/manage-acct-update-contact-alternate.html | Email notifications in Microsoft Defender for Cloud | https://learn.microsoft.com/en-us/azure/defender-for-cloud/configure-email-notifications | Essential Contacts | https://docs.cloud.google.com/resource-manager/docs/managing-notification-contacts | 2027-01-01 |

What can wait, and what ends the wait:

- A paid posture tool: the provider's built-in checks stop being enough. `cspm-vs-cnapp.html`
- Your own encryption keys: a customer contract that asks for them. `data-security.html#byok`
- A second region or a second cloud: an availability promise you have made in writing. `backup-dr.html#rto-rpo`

## Stage 4

Before the first security questionnaire.

| id | Do this | Go deeper | Chain | Role | Support | Time | Cost |
|---|---|---|---|---|---|---|---|
| written-answers | Write down what stages 1 to 3 put in place, as a page you can publish and answer a questionnaire from | `how-csoh-org-is-secured.html` | none |  |  | An afternoon | Free |
| framework-timing | Decide which framework your buyers will ask for, and start it when a real deal depends on it | `compliance-frameworks.html#decision-tree`; `compliance-frameworks.html#soc2` | none |  |  | About an hour | Free |
| threat-model | Draw the system once and write down what could go wrong at each point where data crosses a boundary | `threat-modeling.html#four-questions` | none |  |  | An afternoon | Free |
| pen-test | When a buyer asks for a penetration test, write the scope and the rules before you hire the tester | `cloud-pentesting.html#roe`; `cloud-pentesting.html#legal` | none |  |  | About an hour | Paid |
| insurance-and-counsel | Find out what a cyber insurance application asks, and know which lawyer you would call after a breach | `backup-dr.html#insurance` | none |  |  | About an hour | Paid |

| id | AWS | AWS doc | Azure | Azure doc | Google Cloud | Google Cloud doc | checked |
|---|---|---|---|---|---|---|---|
| written-answers | AWS Artifact | https://docs.aws.amazon.com/artifact/latest/ug/what-is-aws-artifact.html | Service Trust Portal | https://learn.microsoft.com/en-us/compliance/assurance/stp-get-started | Compliance Reports Manager | https://cloud.google.com/security/compliance/compliance-reports-manager | 2027-01-01 |
| pen-test | Penetration testing policy | https://aws.amazon.com/security/penetration-testing/ | Penetration testing rules | https://learn.microsoft.com/en-us/azure/security/fundamentals/pen-testing | Cloud Security FAQ, penetration testing | https://support.google.com/cloud/answer/6262505 | 2027-01-01 |

What can wait, and what ends the wait:

- A formal compliance program: the first customer who requires one. `grc.html#what-is`
- A zero trust program: more people and devices than you can name from memory. `zero-trust.html`
- A service mesh: more services than one person can hold in their head. `service-mesh-security.html`

## Stage 5

Staying current. Stage 5 is a routine, not a set of step blocks, so it has no step table.

| id | AWS | AWS doc | Azure | Azure doc | Google Cloud | Google Cloud doc | checked |
|---|---|---|---|---|---|---|---|
| security-bulletins | AWS Security Bulletins | https://aws.amazon.com/security/security-bulletins/ | Security advisories in Azure Service Health | https://learn.microsoft.com/en-us/azure/service-health/security-advisories-elevated-access | Security bulletins | https://docs.cloud.google.com/support/bulletins | 2027-01-01 |
| unused-access | Last accessed information | https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_last-accessed.html | Inactive user accounts | https://learn.microsoft.com/en-us/entra/identity/monitoring-health/howto-manage-inactive-user-accounts | Role recommendations | https://docs.cloud.google.com/policy-intelligence/docs/role-recommendations-overview | 2027-01-01 |

Pages on this site the routine points at: `news.html`, `rss.html`, `breach-timeline.html`, `whats-new.html`, `sessions.html`.

What a new integration triggers: where customers hand the product their keys or tokens, those now sit with the builder. `saas-security.html#oauth`, and the `coupler-io` chain (role `limits`, heading: Put a broker between the workers and the credential store.).

## Facts read from the provider pages

Read on the `checked` date, for the reviews to test the page against. The page states none of these outside a provider table.

- AWS: the root user and IAM users can each register up to eight MFA devices.
- AWS: a root user access key can be deactivated and later deleted, and requests with an inactive key are denied.
- Azure: the user who creates a Microsoft Entra tenant is given the Global Administrator role.
- Budgets: AWS Budgets updates up to three times a day, Azure cost data is typically 8 to 24 hours behind, and an alerts-only budget stops no spending on any of the three.
- AWS: a trail keeps a record of events past the 90 days of event history.
- Azure: activity log events are kept for 90 days, and a diagnostic setting sends them somewhere for longer.
- Google Cloud: Admin Activity audit logs record changes to configuration, and audit log entries are immutable.
- AWS: new buckets do not allow public access by default, and AWS recommends applying Block Public Access at the account level.
- Azure: setting `AllowBlobPublicAccess` to false on a storage account overrides the setting on its containers.
- Google Cloud: projects older than 90 days must have Essential Contacts for the Security and Technical categories.
- AWS: penetration tests of the listed services need no prior approval. Azure: no pre-approval, and the rules of engagement apply.
- GitHub: push protection for a repository needs GitHub Secret Protection, which is sold to GitHub Team and GitHub Enterprise Cloud accounts. Secret scanning runs free on public repositories. Push protection for users is on by default and covers pushes to public repositories only.
- GitHub: the secure use reference says to pin actions to a full-length commit SHA.

Added after the two fact checks:

- AWS: joining AWS Organizations upgrades a Free plan account to the paid plan, and an organization instance of IAM Identity Center creates an organization.
- AWS: the account that creates a member account gets a role there, `OrganizationAccountAccessRole`, with full administrative control over it.
- AWS: the newer sign-up has no root user. Its services page says that features spanning several Regions are not supported.
- AWS: data events are not logged by default, and they cost extra. Azure resource logs are not collected until a diagnostic setting exists. Google Cloud turns off Data Access audit logs by default, except for BigQuery.
- AWS: an RDS instance that was created without encryption cannot be switched to it, and EBS encryption by default is a setting for each Region. A copy of an AWS Backup backup to another account needs a customer managed key in the destination vault.
- Azure: a Microsoft Entra role gives no access to Azure resources. The Owner role at the subscription scope does. There is no built-in report of inactive users.
- PostgreSQL: a table with row security on and no policy returns no rows.
- Supabase: a restore makes the project inaccessible while it runs.
- GitHub: branch protection on a private repository needs a paid plan.
- AWS: turning on automated backups takes an RDS instance offline for a short time. Uploads that ask for a public file fail once Block Public Access is on.
- Google Cloud: an age rule in Object Lifecycle Management counts from the day a file was written, so it matches live files too.
- GitHub: support cannot restore an account when its second factor and its recovery methods are lost. A workflow lockfile now comes before pinning by commit in its guidance.
- Supabase: retiring an old style admin key cancels the old public key as well. Firebase: publishing rules from the command line replaces all the rules that were there.
- Microsoft Entra: new app secrets are in its audit log, and the Log Analytics guide asks for a P1 or P2 license.

Added after the final review:

- Google Cloud: the default network has rules, `default-allow-ssh` and `default-allow-rdp`, that accept connections from 0.0.0.0/0. Both can be deleted.
- AWS: the Public access option decides whether an RDS database also gets a public address. Session Manager needs no open inbound port.
- Azure: with public network access disabled on a SQL server, only private endpoints can connect. The change takes effect at once and can cut off a client.
- Google Cloud: connecting straight to the public address of a Cloud SQL instance needs an authorized network.
- Supabase: with no network restrictions set, every address can reach the database.
- AWS: version 1 of the instance metadata service hands the server's credentials to one plain web request (`howto/enforce-imdsv2.html`).
- WorkOS: on October 31, 2026 it blocked internet access to all internally developed tools (`breaches/workos-escaped-research-agent.html`).
