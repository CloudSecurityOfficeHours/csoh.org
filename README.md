# Cloud Security Office Hours

This repository is the source of [csoh.org](https://csoh.org), the website of a free cloud security community. It is also a worked example: a real site whose build, deployment and security are done in the open, in files that are commented so they can be read as lessons.

🌐 **[csoh.org](https://csoh.org)** · 📅 **[Friday Zoom, 7am Pacific](https://csoh.kit.com/39feb4f397)** · 📡 **[RSS](https://csoh.org/feed.xml)**

- **Plain files.** Every page is an `.html` file you can open and read. There is no build step and no framework.
- **Scripts keep the pages consistent.** Python scripts in `tools/` write the parts that repeat on every page (the menu, the counts, the search index) and check the things that must not break.
- **Automation runs the scripts.** GitHub Actions workflows run them on every pull request and on a schedule.
- **Three clouds behind one front door.** A change merged to `main` is published to AWS, Azure and Google Cloud at the same time. Cloudflare sits in front of all three and sends each visitor to one of them.
- **Written to be read.** The workflows and the infrastructure code explain themselves line by line.

## See it running

You need Git and Python 3.

```sh
git clone https://github.com/CloudSecurityOfficeHours/csoh.org.git && cd csoh.org
python3 -m http.server 8091
```

Then open <http://localhost:8091>. [DEVELOPMENT.md](DEVELOPMENT.md) covers the rest, including how to preview the site with the security headers production sends.

## Where to go next

| You want to | Start here |
|---|---|
| Understand how the site is built, deployed and secured | [ARCHITECTURE.md](ARCHITECTURE.md) |
| Suggest a resource, a CTF or a breach kill chain | [CONTRIBUTING.md](CONTRIBUTING.md). The issue forms take about two minutes |
| Change a page or a shared file and test it | [DEVELOPMENT.md](DEVELOPMENT.md) |
| Find what a script does | [tools/README.md](tools/README.md) |
| Maintain or operate the site | [CLAUDE.md](CLAUDE.md), [SECURITY.md](SECURITY.md) and [infra/README.md](infra/README.md) |
| Read the site, not the repository | [csoh.org](https://csoh.org) and its [topic map](https://csoh.org/topics.html). The [featured guides](#-featured-guides) and the [page-by-page guide](#-website-pages) below say what is there |

## About

Cloud Security Office Hours is a free community founded in February 2023. We meet on Zoom every Friday at 7am Pacific, share what we are learning, and maintain this site.

Everything on the site is free. It sets no cookies, runs no cross-site trackers and carries no advertising or sponsored content. The only analytics is GoatCounter, a page-view counter that uses no cookies. Hosting is offset by optional donations.

## ⭐ Featured Guides

The curriculum, written by practitioners. The site nav has five groups: **Learn**, **Resources**, **Threat Intel**, **Careers**, and **Community**. Learn's three columns are Foundations, By Cloud, and The subject; everything else is on [`topics.html`](https://csoh.org/topics.html). This catalog follows the nav for the entry points, then lists the rest of the topic map so a repo reader can find a page without opening a dropdown. (The nav itself is canonical in [`tools/sync_chrome.py`](tools/sync_chrome.py).)

### Learn

#### Foundations
| Guide | What it covers |
|---|---|
| 📚 [What is Cloud Security?](https://csoh.org/what-is-cloud-security.html) | Plain-English foundation: shared responsibility, threats, tool landscape |
| ⚖️ [Shared Responsibility Model](https://csoh.org/shared-responsibility-model.html) | What the cloud provider secures vs. what you secure (AWS / Azure / GCP) |
| 🛠️ [CSPM vs CNAPP vs CWPP vs CIEM vs DSPM](https://csoh.org/cspm-vs-cnapp.html) | The acronym soup decoded: when you need each tool |
| ✅ [Cloud Security Best Practices](https://csoh.org/cloud-security-best-practices.html) | The controls that actually prevent breaches, ranked by real incidents |
| 🗺️ [Vendor Landscape](https://csoh.org/vendor-landscape.html) | <!--count:vendors_floor-->320+<!--/count--> cloud-security vendors across <!--count:vendor_categories-->32<!--/count--> categories. No rankings, just orientation |
| 📖 [Glossary](https://csoh.org/glossary.html) | <!--count:glossary_terms-->331<!--/count--> cloud-security terms, plain-English, every cross-reference hyperlinked |
| ❓ [FAQ](https://csoh.org/faq.html) | Format, mailing list, recording policy, contributing, presenter pitches (FAQ schema) |

#### By Cloud
| Hub | Focus |
|---|---|
| 🟧 [AWS Security](https://csoh.org/aws-security.html) | Well-Architected, service catalog, top-10 misconfigs, AWS attack paths |
| 🟦 [Azure Security](https://csoh.org/azure-security.html) | CAF Secure, Entra/Defender/Sentinel, Entra-vs-AD, Azure attack paths |
| 🟩 [GCP Security](https://csoh.org/gcp-security.html) | Encryption-by-default, SCC tiers, VPC Service Controls deep-dive |
| ⚖️ [AWS vs Azure vs GCP](https://csoh.org/cloud-security-comparison.html) | Definitive side-by-side: 10 comparison tables and a 20-row scorecard |

#### The subject
| Guide | What it covers |
|---|---|
| 🛣️ [Learning Path](https://csoh.org/learning-path.html) | Beginner → working practitioner roadmap with milestones |
| 🧑‍🏫 [How-To Guides](https://csoh.org/cloud-security-how-to.html) | OPA, regex, jq, Sigma, and the SIEM query languages (`howto/`) |
| 🔐 [IAM & Cloud Identity](https://csoh.org/iam.html) | Federation, RBAC/ABAC, JIT, workload identity, privilege-escalation paths |
| 📡 [Logging & Telemetry](https://csoh.org/cloud-logging.html) | Which logs, which plane, what not to collect, retention cost, first events |
| 🔎 [Working a Finding](https://csoh.org/working-a-finding.html) | Reachable or not, who owns the identity, the smallest fix, and how it stays fixed |

### On the topic map

The rest of the curriculum lives on [`topics.html`](https://csoh.org/topics.html) (not as Learn columns). Grouped the way that page groups them:

#### Workloads & Platform
| Guide | What it covers |
|---|---|
| 📦 [Containers & Cloud Security](https://csoh.org/containers.html) | Trust boundary, escape paths, identity chaining via IMDS, supply chain |
| ☸️ [Kubernetes & Managed Kubernetes](https://csoh.org/kubernetes.html) | EKS / AKS / GKE: shared responsibility, workload identity, RBAC, admission |
| ⚡ [Serverless Functions](https://csoh.org/serverless.html) | Lambda / Azure Functions / Cloud Functions: event injection, IAM, denial of wallet |
| 🕸️ [Service Mesh Security](https://csoh.org/service-mesh-security.html) | Istio / Linkerd / Cilium / Consul, mTLS, SPIFFE/SPIRE, ambient mode |
| 🔄 [CI/CD for Cloud Deployments](https://csoh.org/ci-cd.html) | Pipeline anatomy, OIDC federation, AWS/Azure/GCP toolchains |
| 📐 [Landing Zones](https://csoh.org/landing-zones.html) | Cloud foundations: Control Tower / Azure CAF / GCP blueprint |

#### Security Domains
| Guide | What it covers |
|---|---|
| 🛡️ [Zero Trust Architecture](https://csoh.org/zero-trust.html) | NIST SP 800-207, BeyondCorp, CISA Maturity Model, ZTNA, microsegmentation |
| 🌐 [Cloud Network Security](https://csoh.org/network-security.html) | VPC design, private endpoints, egress controls, WAF, DDoS, SASE/ZTNA |
| 🗝️ [Data Security, KMS & Secrets](https://csoh.org/data-security.html) | Envelope encryption, BYOK/HSM, secrets management, key rotation |
| 🐛 [Vulnerability Management](https://csoh.org/vulnerability-management.html) | CVSS/EPSS/KEV prioritization, reachability, SAST/SCA/DAST, SBOM/VEX, ASPM |
| 🔌 [API Security](https://csoh.org/api-security.html) | OWASP API Top 10, BOLA, JWT pitfalls, GraphQL/gRPC, runtime defense |
| 📡 [SaaS Security (SSPM)](https://csoh.org/saas-security.html) | M365 / Workspace / Salesforce / GitHub / Slack, OAuth app risk, ITDR |
| 🛰️ [Cloud SOC & Threat Monitoring](https://csoh.org/cloud-soc.html) | Log-driven detection, native services, SIEM, detection engineering, IR |
| 🕵️ [Detection Engineering](https://csoh.org/detection-engineering.html) | Sigma, ATT&CK Cloud Matrix, detection-as-code, SIEM/lake/XDR |
| 🚨 [Incident Response & Forensics](https://csoh.org/incident-response.html) | IR lifecycle, EC2/EKS/Lambda evidence, memory forensics, runbooks |
| 🎯 [Cloud Pentesting & Red Teaming](https://csoh.org/cloud-pentesting.html) | AWS/Azure/GCP attack paths, Pacu/ROADtools/BloodHound, MITRE ATT&CK Cloud |

#### Governance & AI
| Guide | What it covers |
|---|---|
| 💾 [Backup, DR & Ransomware](https://csoh.org/backup-dr.html) | 3-2-1-1-0, immutability per cloud, ransomware kill chain, key custody |
| 🧠 [Threat Modeling](https://csoh.org/threat-modeling.html) | STRIDE/PASTA/LINDDUN, attack trees, ATT&CK Cloud, three worked examples |
| 📜 [GRC for Cloud](https://csoh.org/grc.html) | Governance, Risk, Compliance: frameworks, policy-as-code, audit evidence |
| 📋 [Compliance Frameworks](https://csoh.org/compliance-frameworks.html) | SOC 2, ISO 27001, PCI DSS, HIPAA, FedRAMP, CMMC, NIST CSF, GDPR |
| 💡 [AI Learning](https://csoh.org/ai-learning.html) | Using AI assistants to learn cloud security faster: prompts, workflows, study tactics |
| 🤖 [AI/ML & LLM Security](https://csoh.org/ai-ml-security.html) | OWASP LLM Top 10, prompt injection, agentic AI, model supply chain, ATLAS |

#### Behind the scenes (`topics.html#build`)
| Guide | What it covers |
|---|---|
| ☁️ [Multi-Cloud Secure Deploy](https://csoh.org/cloud-deployment.html) | One static site, three active/active cloud origins behind Cloudflare, keyless OIDC deploys: the full dogfooded stack |
| ⚙️ [How We Use GitHub Actions](https://csoh.org/github-actions.html) | Learn CI/CD by reading our heavily-commented workflows |
| 🧱 [How We Use Terraform](https://csoh.org/terraform.html) | Learn IaC by reading the line-by-line-commented Terraform that provisions our own multi-cloud infra |
| 🔀 [Git & Version Control](https://csoh.org/version-control.html) | Version-control fundamentals taught through this repo's own history |

### Threat Intel
| Guide | What it covers |
|---|---|
| 📰 [Cloud Security News](https://csoh.org/news.html) | The 120 most recent articles, refreshed every 3 hours from <!--count:feeds-->63<!--/count--> sources |
| 🔬 [Threat Research Sources](https://csoh.org/threat-research.html) | Curated directory of vendor research, IOC feeds, advisories (includes a Supply Chain Attacks section) |
| 🔗 [Breach Kill Chains](https://csoh.org/breach-timeline.html) | <!--count:breaches-->72<!--/count--> real cloud breaches mapped to MITRE ATT&CK |
| 📅 [Year in Review](https://csoh.org/cloud-breach-year-in-review.html) | Annual (and year-to-date) reviews of the cloud/SaaS/supply-chain breaches that defined each period |

### Careers

#### Getting Started
| Guide | What it covers |
|---|---|
| 🧭 [Cloud Security Careers](https://csoh.org/cloud-security-careers.html) | Roles, salary bands, interview formats, portfolio projects |
| 🛣️ [Cloud Security Learning Path](https://csoh.org/learning-path.html) | Beginner → working practitioner roadmap with milestones |
| 🪜 [Help Desk → Cloud Security](https://csoh.org/breaking-into-cloud-security.html) | The realistic transition from IT support |
| 🎓 [Cloud Security Certifications](https://csoh.org/cloud-security-certifications.html) | CCSK, CCSP, AWS, Azure, GCP, CKS compared side by side |
| 🎓 [Cloud Security Degree Programs](https://csoh.org/cloud-security-degree-programs.html) | Academic paths, what to look for, named US/international universities |
| 🧰 [Cloud Security Home Lab](https://csoh.org/cloud-security-home-lab.html) | Free-tier setups, budget guardrails, kill-switches |
| 🧑‍🏫 [Cloud Security How-To Guides](https://csoh.org/cloud-security-how-to.html) | OPA, regex, OVAL, jq, CEL, Sigma, YARA, IAM, plus SIEM query languages (SPL, KQL, ES\|QL, SQL and more): explanation, walk-through, exercises (guides below) |
| 🛠️ [Portfolio Projects](https://csoh.org/cloud-security-portfolio-projects.html) | Build-it-yourself projects that prove skills to hiring managers (walkthroughs below) |
| 📖 [Cloud Security Reading List](https://csoh.org/cloud-security-reading-list.html) | Books, blogs, podcasts, newsletters & people to follow, staleness-checked monthly |
| 🤝 [Mentorship](https://csoh.org/mentorship.html) | How CSOH connects mentors and mentees in the community |

#### Engineering Roles
| Role | Track |
|---|---|
| [Cloud Security Engineer](https://csoh.org/cloud-security-engineer.html) | The generalist core role |
| [Cloud Security Architect](https://csoh.org/cloud-security-architect.html) | Staff+ IC design track |
| [Security SRE / Platform Security Engineer](https://csoh.org/cloud-security-platform-engineer.html) | Security platform & reliability |
| [Cloud AppSec / IaC Security Engineer](https://csoh.org/cloud-security-appsec-engineer.html) | Shift-left, pipeline & IaC |
| [CSPM / CNAPP Analyst](https://csoh.org/cloud-security-cnapp-analyst.html) | Posture & findings triage |
| [IAM / Identity Architect](https://csoh.org/cloud-security-iam-architect.html) | Identity-first specialization |

#### Specialist & Field Roles
| Role | Track |
|---|---|
| [Cloud Detection Engineer](https://csoh.org/cloud-security-detection-engineer.html) | Detection-as-code |
| [Cloud Incident Responder (DFIR)](https://csoh.org/cloud-security-incident-responder.html) | Cloud forensics & IR |
| [Cloud Penetration Tester / Red Team](https://csoh.org/cloud-security-penetration-tester.html) | Offensive cloud |
| [Cloud GRC / Compliance Engineer](https://csoh.org/cloud-security-grc-engineer.html) | Governance, risk, audit |
| [Cloud Security Sales Engineer](https://csoh.org/cloud-security-sales-engineer.html) | Pre-sales / SE track |
| [Cloud Security Customer Success Engineer](https://csoh.org/cloud-security-customer-success-engineer.html) | Post-sales / CSE track |

#### Hands-on portfolio projects

[Cloud Security Portfolio Projects](https://csoh.org/cloud-security-portfolio-projects.html) is a hub of build-it-yourself projects that prove cloud-security skills to hiring managers. Each has a full step-by-step walkthrough under `portfolio/`:

| Project | What you build |
|---|---|
| [Build a multi-account AWS Org with SCPs](https://csoh.org/portfolio/aws-org-scps.html) | 3-account AWS Org, Identity Center, guardrail SCPs, centralized CloudTrail |
| [Walk every CloudGoat scenario](https://csoh.org/portfolio/cloudgoat.html) | Complete and write up Rhino's CloudGoat AWS-attack labs |
| [Write a CNAPP comparison](https://csoh.org/portfolio/cnapp-comparison.html) | Trial 3 CNAPPs against one vulnerable account, compare findings |
| [Build 5 detections in a lab SIEM](https://csoh.org/portfolio/detection-lab.html) | Free SIEM + CloudTrail + Sigma rules, validated with Stratus Red Team |
| [Prowler audit + remediation](https://csoh.org/portfolio/prowler-audit.html) | Audit your own AWS account, Terraform a fix for every finding |
| [Recreate the Capital One breach](https://csoh.org/portfolio/recreate-capital-one.html) | Build the vulnerable SSRF/IMDSv1 stack, exploit it, then detect it |
| [Contribute to OSS cloud security](https://csoh.org/portfolio/open-source-contribution.html) | Ship your first PR to Prowler / Cloud Custodian / Pacu / etc. |

### Community

#### Live
| Resource | What it covers |
|---|---|
| 📅 [Friday Zoom Sessions](https://csoh.org/sessions.html) | Every Friday 7am PT: format, speakers, and how to join |
| 🗓️ [Session Calendar](https://csoh.org/calendar.html) | Upcoming sessions and events, rendered from the CSOH Google Calendar every 6 hours; subscribe links |
| 💬 [Community & Signal](https://csoh.org/community.html) | The Signal chat and how to join the conversation between Fridays |
| 🤝 [Mentorship](https://csoh.org/mentorship.html) | How CSOH connects mentors and mentees in the community |
| 🏟️ [Conferences](https://csoh.org/conferences.html) | <!--count:conferences-->26<!--/count--> security & hacker conferences, with pros & cons |

#### Archive
| Resource | What it covers |
|---|---|
| 📝 [Meeting Recaps](https://csoh.org/meetings.html) | <!--count:meetings-->124<!--/count--> weekly session recaps, searchable |
| 🎬 [Presentations](https://csoh.org/presentations.html) | Archive of recorded talks with topic tags and direct video links |
| 💬 [Chat Resources](https://csoh.org/chat-resources.html) | 575+ community-shared URLs from live sessions, security-validated |

## 📚 Reference & Practice

Cross-cutting entry points that sit outside the topic menus (everything else lives under its nav section above):

| Resource | What it is |
|---|---|
| 🛡️ [Resources Directory](https://csoh.org/resources.html) | <!--count:resources_floor-->800+<!--/count--> tools, labs, CTFs, certifications (top-level nav link, auto-refreshed weekly) |
| 🔍 [Site-wide Search](https://csoh.org/search.html) | MiniSearch full-text index across every page, with section-anchor results and synonym expansion |

## 🎓 Getting Started

**New to cloud security?** It's the practice of protecting data, applications, and infrastructure hosted in cloud environments like AWS, Azure, and Google Cloud, one of the fastest-growing areas in cybersecurity.

Our recommended learning sequence:

1. **Get the Lay of the Land**: [What is Cloud Security?](https://csoh.org/what-is-cloud-security.html) (pillar overview of the field)
2. **Follow the Roadmap**: [Cloud Security Learning Path](https://csoh.org/learning-path.html) (beginner → advanced with milestones, free labs, study targets)
3. **Master the Fundamentals**: [Best Practices](https://csoh.org/cloud-security-best-practices.html) and the [Shared Responsibility Model](https://csoh.org/shared-responsibility-model.html)
4. **Decode the Acronyms**: [Glossary](https://csoh.org/glossary.html) (<!--count:glossary_terms-->331<!--/count--> terms, every cross-reference hyperlinked)
5. **Get Hands-On**: [CTF Challenges](https://csoh.org/ctfs.html) and [Resources](https://csoh.org/resources.html) for practice
6. **Choose a Certification**: [Cloud Security Certifications guide](https://csoh.org/cloud-security-certifications.html) (CCSK, CCSP, AWS, Azure, GCP, CKS)
7. **Read Real Breaches**: [Breach Kill Chains](https://csoh.org/breach-timeline.html) (see how attacks actually happen)
8. **Join the Community**: [csoh.kit.com](https://csoh.kit.com/39feb4f397) for the Friday Zoom link
9. **Stay Updated**: [News](https://csoh.org/news.html), [RSS feed](https://csoh.org/feed.xml), or any [Friday Zoom recap](https://csoh.org/meetings.html)

## 📄 Website Pages

### 🏠 Homepage ([`index.html`](https://csoh.org/))
Three front doors and the next session:
- Compact hero with the community pitch (no category card grid)
- Three doors: new to the field (`learning-path.html`), already doing the job (`topics.html`), here for Friday (`sessions.html`)
- Next-session strip stamped by `tools/sync_next_session.py`
- Organization / WebSite JSON-LD for SERP visibility

### ☁️ What is Cloud Security? ([`what-is-cloud-security.html`](https://csoh.org/what-is-cloud-security.html))
Pillar page introducing the field: shared responsibility model, core pillars, top threats, the CSPM/CNAPP/CWPP/CIEM tool landscape, and a pointer-rich getting-started roadmap. Targets the high-volume "what is cloud security" search query and serves as the hub that links into the rest of the site. FAQ schema for rich snippets.

### 🛣️ Learning Path ([`learning-path.html`](https://csoh.org/learning-path.html))
Step-by-step roadmap from "no cloud experience" to working practitioner: prerequisites, beginner / intermediate / advanced stages with milestones, specialization tracks, and a "stay current" rhythm. Marked up with `HowTo` schema. Built from what actually works for the 2000+ members of the community.

### 🎓 Cloud Security Degree Programs ([`cloud-security-degree-programs.html`](https://csoh.org/cloud-security-degree-programs.html))
Academic paths for cloud security: when a degree pays off, degree types and what they fit, what to look for in a program, NSA/CISA CAE and equivalent designations, named US universities (research, federal-track, applied), online and professional master's, and international programs (UK, EU, Canada, Australia, Israel, Asia). FAQ schema.

### 🧭 Cloud Security Careers ([`cloud-security-careers.html`](https://csoh.org/cloud-security-careers.html))
Roles and salary bands, what hiring managers actually look for, interview formats, portfolio projects, and how to translate from adjacent roles. FAQ schema. The careers hub fans out to a **role-in-depth series** and a **portfolio-projects hub** (below).

### 🧑‍💼 Career Roles, In Depth (`cloud-security-*.html`)
A series of one-page-per-role deep dives covering day-to-day work, the skills that actually matter, salary signals, and how to break in: [Cloud Security Engineer](https://csoh.org/cloud-security-engineer.html), [Cloud Security Architect](https://csoh.org/cloud-security-architect.html) (Staff+ IC), [IAM / Identity Architect](https://csoh.org/cloud-security-iam-architect.html), [Cloud AppSec / IaC Security Engineer](https://csoh.org/cloud-security-appsec-engineer.html), [CSPM / CNAPP Analyst](https://csoh.org/cloud-security-cnapp-analyst.html), [Cloud Detection Engineer](https://csoh.org/cloud-security-detection-engineer.html), [Cloud Incident Responder (DFIR)](https://csoh.org/cloud-security-incident-responder.html), [Cloud Penetration Tester / Red Team](https://csoh.org/cloud-security-penetration-tester.html), [Security SRE / Platform Security Engineer](https://csoh.org/cloud-security-platform-engineer.html), [Cloud GRC / Compliance Engineer](https://csoh.org/cloud-security-grc-engineer.html), [Cloud Security Sales Engineer](https://csoh.org/cloud-security-sales-engineer.html), and [Cloud Security Customer Success Engineer](https://csoh.org/cloud-security-customer-success-engineer.html). Each role page carries FAQ schema.

### 🛠️ Cloud Security Portfolio Projects ([`cloud-security-portfolio-projects.html`](https://csoh.org/cloud-security-portfolio-projects.html) + `portfolio/`)
A hub of build-it-yourself projects that demonstrate real cloud-security skill to hiring managers, each with a full step-by-step walkthrough under `portfolio/`: build a multi-account AWS Org with SCPs, walk every CloudGoat scenario, write a CNAPP comparison, build 5 detections in a lab SIEM, run a Prowler audit and Terraform the fixes, recreate the Capital One breach end to end, and ship a first OSS contribution to a cloud-security project.

### 🪜 Breaking Into Cloud Security ([`breaking-into-cloud-security.html`](https://csoh.org/breaking-into-cloud-security.html))
The realistic transition from IT support / help desk into cloud security: what actually transfers, what you have to build from scratch, and the sequence that works. Three older entry-path URLs (`is-cloud-security-a-good-career.html`, `get-into-cloud-security-no-experience.html`, `help-desk-to-cloud-security.html`) redirect here at the Cloudflare edge (`infra/terraform/cloudflare/rules.tf`); in-site links point here directly so there is no redirect hop.

### 🧑‍🏫 Cloud Security How-To Guides ([`cloud-security-how-to.html`](https://csoh.org/cloud-security-how-to.html), `howto/`)
Hands-on guides to the languages cloud security actually runs on, each following the same shape: what the thing is and the one idea that makes it click, a copy-and-run walk-through, then exercises with worked answers. Covers regex as a security control, jq and JMESPath, AWS IAM policy evaluation plus Cedar, OPA and Rego, CEL, Kyverno, the Azure Policy definition language, Sigma and YARA, OVAL and SCAP, Semgrep rules for source code, and Cloud Custodian policies for finding and fixing misconfigured cloud resources, plus the detection languages of SIEM platforms and data lakes: Splunk SPL, KQL, Elastic ES|QL and EQL, Panther's Python rules, YARA-L 2.0 for Google Security Operations, Sumo Logic, Datadog Cloud SIEM, SQL for Snowflake, BigQuery and Athena, and Falco rules, plus Python with boto3 and the Azure and Google Cloud SDKs for security automation, and osquery and Velociraptor for questioning a suspect Linux VM during incident response. The detection guides assume no prior query language, SQL included, and share one 24-event AWS CloudTrail dataset (embedded identically on each page) so the same five detections can be compared across languages. Their queries were run on a real engine on the author's machine, in Docker or with the vendor's local tool, except YARA-L, Sumo Logic, Datadog and CrowdStrike CQL, whose engines need a vendor account or licence to run; those pages were checked against vendor documentation and say so at the top. Registered like `portfolio/` in `sync_chrome.py`, the validators, and lychee; search-indexed and glossary cross-linked, because they are explanatory pages that attract search traffic from people meeting a term for the first time.

### 🧪 Cloud Security Home Lab Walk-throughs (`homelab/`)
Deep, command-line-level lab walkthroughs that go further than the home-lab overview page: break-and-detect on AWS, a CloudTrail → SIEM detection pipeline, a Kubernetes security lab, and a LocalStack AWS lab. Registered like `portfolio/` in `sync_chrome.py`, the validators, and lychee; search-indexed as `guide` (same as `portfolio/`), but deliberately **not** glossary-cross-linked.

### 🎤 Interview Prep ([`cloud-security-interview-questions.html`](https://csoh.org/cloud-security-interview-questions.html), [`cloud-security-resume-guide.html`](https://csoh.org/cloud-security-resume-guide.html))
Two companion pages to the careers hub: interview questions with model answers (what a good answer sounds like, not just the question list), and a resume guide covering structure, phrasing, and what hiring managers actually scan for.

### 📖 Cloud Security Reading List ([`cloud-security-reading-list.html`](https://csoh.org/cloud-security-reading-list.html))
A hand-curated, opinionated list of books, blogs, podcasts, newsletters, and people to follow. A monthly GitHub Actions workflow (`check-reading-list-staleness.yml`) discovers each source's feed and flags anything that has gone quiet. It never edits the page, only files a tracking issue for a human to review.

### 🤝 Mentorship ([`mentorship.html`](https://csoh.org/mentorship.html))
How CSOH connects mentors and mentees within the community, what to expect, and how to take part.

### 💬 Community & Signal ([`community.html`](https://csoh.org/community.html))
The community Signal chat and how to join the conversation between Friday sessions.

### 🧰 Cloud Security Home Lab ([`cloud-security-home-lab.html`](https://csoh.org/cloud-security-home-lab.html))
Free-tier setups across AWS / Azure / GCP, budget guardrails, kill-switches, and the lab progression that builds a real portfolio without a surprise bill.

### 🎓 Cloud Security Certifications ([`cloud-security-certifications.html`](https://csoh.org/cloud-security-certifications.html))
Side-by-side comparison of the major cloud security certifications: CCSK, CCSP, AWS Security Specialty, Microsoft SC-500/SC-100, Google PCSE, and CKS. Includes a comparison table, recommended paths by role (career switcher / established engineer / senior architect / detection specialist), and an FAQ.

### ✅ Cloud Security Best Practices ([`cloud-security-best-practices.html`](https://csoh.org/cloud-security-best-practices.html))
Practitioner's checklist of the controls that actually prevent breaches, ordered by what shows up as root cause in our breach kill chains. Covers identity, configuration, network, data, detection, supply chain, workloads, AI, governance, plus an explicit "anti-patterns" section.

### ⚖️ Shared Responsibility Model ([`shared-responsibility-model.html`](https://csoh.org/shared-responsibility-model.html))
What the cloud provider secures vs. what you secure across IaaS, PaaS, SaaS, and FaaS. Includes the AWS / Azure / GCP differences (and Google's "shared fate" extension), a per-service-tier table, the contractual layer, and the gotchas behind every "who's responsible for X?" argument.

### 🛠️ CSPM vs CNAPP vs CWPP vs CIEM vs DSPM ([`cspm-vs-cnapp.html`](https://csoh.org/cspm-vs-cnapp.html))
The acronym soup decoded. Side-by-side comparison of cloud-security tool categories with explicit "when do I need each" guidance, an open-source-only reference stack, and an FAQ on whether CNAPP is "just marketing" (mostly: no).

### 🔍 Focused Category Comparisons ([`cspm-vs-cwpp.html`](https://csoh.org/cspm-vs-cwpp.html), [`cnapp-vs-xdr.html`](https://csoh.org/cnapp-vs-xdr.html))
Two narrower head-to-heads for the questions the big comparison page gets asked repeatedly: posture vs. workload protection (CSPM vs CWPP), and where CNAPP ends and XDR/CDR begins.

### 🧭 From CNAPP to AI-APP ([`cnapp-to-ai-app.html`](https://csoh.org/cnapp-to-ai-app.html))
A case study of one platform's move past CNAPP: Wiz joining source control, SOC logs and runtime, and developer workstations to its cloud graph, with Red, Green and Blue AI agents on top. The author works at Wiz, so the page states that up front, dates every capability with its GA or preview status, names the other vendors converging on the same design, and gives the risks a full section.

### 📦 Containers & Cloud Security ([`containers.html`](https://csoh.org/containers.html))
Guide to containers in the cloud: what they actually are, why the boundary is process-isolation rather than tenant-isolation, the real escape paths (privileged flags, kernel CVEs, hostPath, docker.sock), identity chaining via the instance metadata service, flat networking, supply chain, minimal/hardened base images (Chainguard, Minimus, Wiz, Distroless), runtime detection, and an AWS/Azure/GCP service comparison.

### ☸️ Kubernetes & Managed Kubernetes ([`kubernetes.html`](https://csoh.org/kubernetes.html))
Practitioner's guide to EKS / AKS / GKE: what's managed vs. what you still own, the pod-to-node-to-cloud threat arc, workload identity (IRSA / WIF / AKS Workload Identity), RBAC sprawl, Pod Security Standards, default-flat pod networking, admission control (Kyverno / OPA Gatekeeper), and a side-by-side comparison of the three managed offerings.

### ⚡ Serverless Functions & Cloud Security ([`serverless.html`](https://csoh.org/serverless.html))
Practitioner's guide to AWS Lambda, Azure Functions, and Google Cloud Functions. It covers what they are, when to use them, the good/bad tradeoffs, and the seven security risk categories: event injection from S3/SQS/HTTP triggers, identity sprawl across per-function roles, supply-chain risk, secrets handling, network egress, denial of wallet, and the observability gap.

### 🔄 CI/CD for Cloud Deployments ([`ci-cd.html`](https://csoh.org/ci-cd.html))
CI/CD reference focused on cloud: pipeline anatomy, OIDC federation (replacing long-lived cloud keys), AWS / Azure / GCP per-cloud deep dives, deployment strategies (blue/green, canary, rolling), securing the pipeline itself, IaC in the pipeline, and the DORA-aligned bootstrapping path.

### 🛰️ Cloud SOC & Threat Monitoring ([`cloud-soc.html`](https://csoh.org/cloud-soc.html))
Cloud-side detection and response: how cloud SOC differs from packet-driven traditional SOC, the log sources that matter (CloudTrail / Activity Log / Cloud Audit Logs, identity events, VPC flow, DNS, data plane), native cloud detection (GuardDuty / Defender for Cloud / SCC), the modern SIEM landscape (Splunk, Sentinel, Google SecOps, Elastic, CrowdStrike, Datadog), detection engineering as a practice, MITRE-mapped detection categories, threat intel, IR specifics, and a 4-stage SOC maturity model.

### 🔐 IAM & Cloud Identity ([`iam.html`](https://csoh.org/iam.html))
Cloud identity is the #1 root-cause category in breach reports. This page covers federation (SAML/OIDC/SCIM), RBAC vs ABAC vs ReBAC, JIT access and PAM, workload identity (IRSA / Workload Identity Federation / Managed Identities), and the per-cloud privilege-escalation paths (`iam:PassRole`, AssumeRole chains, GCP service-account impersonation, Azure managed-identity abuse). FAQ schema.

### 📡 Logging & Telemetry ([`cloud-logging.html`](https://csoh.org/cloud-logging.html))
Which logs to turn on, and which to leave off. Control plane first, identity next, data plane only for the crown jewels. What not to ship into a SIEM, how retention cost actually works, and the first events worth paging on.

### 🔎 Working a Finding ([`working-a-finding.html`](https://csoh.org/working-a-finding.html))
The workflow a scanner does not give you. Is it reachable, who owns the identity, what is the smallest fix, and how you know it stayed fixed after the ticket closes.

### 🤖 Non-Human Identity ([`non-human-identity.html`](https://csoh.org/non-human-identity.html))
The identity class that now outnumbers humans by an order of magnitude: service accounts, workload identities, API keys, tokens, and increasingly AI agents. Discovery, ownership, lifecycle, rotation, and why the usual IAM playbook doesn't transfer cleanly.

### 🧑 Human Risk ([`human-risk.html`](https://csoh.org/human-risk.html))
The behavioural layer, grounded in five 2026 Friday sessions. Why job title and seniority predict click behaviour poorly, how phishing, business email compromise, help-desk vishing, phishing-as-a-service and AI-assisted campaigns actually arrive, why a stolen cloud session defeats controls that assume a technical failure, and which signals you already collect (non-interactive sign-ins, mailbox-rule changes, help-desk resets, EDR unsafe-browsing) will find them. FAQ schema.

### 🛡️ Zero Trust Architecture ([`zero-trust.html`](https://csoh.org/zero-trust.html))
NIST SP 800-207 explained, the BeyondCorp origin story, the seven tenets, PDP/PEP/Policy Engine, ZTNA vs VPN, microsegmentation (host-based vs network-based vs service-mesh), continuous verification, CISA Zero Trust Maturity Model, and per-cloud patterns for AWS / Azure / GCP. Explicitly debunks "Zero Trust as a product."

### 🌐 Cloud Network Security ([`network-security.html`](https://csoh.org/network-security.html))
VPC/VNet design, private endpoints (PrivateLink / Private Link / Private Service Connect), egress controls, DNS security, WAF / DDoS / bot management, service mesh east-west, SASE/SSE landscape, ZTNA, microsegmentation, eBPF (Cilium/Tetragon), and a flow-logs + observability section. "Egress is the new ingress" through-line.

### 🗝️ Data Security, KMS & Secrets ([`data-security.html`](https://csoh.org/data-security.html))
Data classification, encryption at rest / in transit, envelope encryption with DEK/KEK, BYOK vs HYOK vs CMK, HSMs (FIPS 140-2/140-3), secrets managers (AWS Secrets Manager / Azure Key Vault / GCP Secret Manager / HashiCorp Vault), Kubernetes secrets patterns (sealed-secrets, ESO, SOPS), tokenization vs encryption, DLP, confidential computing, and database encryption nuances.

### 🐛 Cloud Vulnerability Management ([`vulnerability-management.html`](https://csoh.org/vulnerability-management.html))
CVSS is not a priority score. The prioritization stack: CVSS → EPSS → KEV → reachability → asset criticality. SCA, SAST, DAST, container image scanning, IaC scanning, agentless vs agent-based cloud scanners, SBOM (CycloneDX/SPDX), VEX, runtime detection (eBPF), patch management in cloud, ASPM, and SLAs by severity.

### 🔌 API Security ([`api-security.html`](https://csoh.org/api-security.html))
OWASP API Security Top 10 (2023) walked end to end: BOLA, broken auth, BOPLA, unrestricted resource consumption, BFLA, business-flow abuse, SSRF, misconfig, inventory drift, unsafe consumption. Plus auth patterns (OAuth/OIDC/JWT pitfalls/mTLS), rate limiting, gateway landscape, schema validation, GraphQL/gRPC specifics, runtime API platforms, and testing.

### 📡 SaaS Security & SSPM ([`saas-security.html`](https://csoh.org/saas-security.html))
The third leg of the *PM stool. Four pillars (identity / config / data / detection), the OAuth-app problem, shadow IT discovery, SSPM vs CASB, ITDR, and per-app guides for Microsoft 365, Google Workspace, Salesforce, GitHub, Slack/Teams. SSPM and CASB landscape, plus a SaaS security program model.

### 💾 Backup, DR & Ransomware Resilience ([`backup-dr.html`](https://csoh.org/backup-dr.html))
Why backup became a security control. 3-2-1-1-0, RTO/RPO, immutability (S3 Object Lock Compliance, Azure Immutable Storage, GCS Bucket Lock), virtual air gap, KMS key custody (the killer detail), the cloud-ransomware kill chain (encrypt backups FIRST), per-cloud landscape, restoration drills, cyber insurance reality, and tabletop scenarios.

### 🧠 Cloud Threat Modeling ([`threat-modeling.html`](https://csoh.org/threat-modeling.html))
Shostack's four questions, STRIDE / PASTA / LINDDUN compared, attack trees, MITRE ATT&CK Cloud as a threat library, OWASP Threat Dragon and Microsoft TMT, commercial platforms (IriusRisk, ThreatModeler), and three worked examples: a 3-tier AWS app, an LLM RAG app, and a multi-account landing zone.

### 🕵️ Detection Engineering & Cloud Logging ([`detection-engineering.html`](https://csoh.org/detection-engineering.html))
The build side of cloud SOC. Detection-engineering lifecycle (research → develop → tune → deploy → validate), cloud logging fundamentals per cloud, Sigma + vendor detection languages, MITRE ATT&CK Cloud Matrix, detection-as-code workflow, SIEM vs Data Lake vs XDR, log retention economics, and validation tooling (Atomic / Stratus Red Team / CALDERA).

### 🚨 Incident Response & Cloud Forensics ([`incident-response.html`](https://csoh.org/incident-response.html))
The IR lifecycle adapted for cloud. Forensic readiness before the incident (immutable log archive, dedicated forensics account, snapshot pipelines, SCPs to block evidence destruction). Evidence collection by workload type (EC2 / EKS / Lambda / S3 / IAM), memory forensics, container forensics, isolation patterns, credential rotation under incident, six standard cloud IR runbooks, retainers, and breach-notification timing.

### 🎯 Cloud Pentesting & Red Teaming ([`cloud-pentesting.html`](https://csoh.org/cloud-pentesting.html))
The offensive complement to detection-engineering. Provider testing policies, RoE, methodology (PTES / ATT&CK / Hacking the Cloud), per-cloud attack paths (AWS / Azure / GCP / Kubernetes), the open-source toolkit catalog (Pacu, ROADtools, BloodHound, Cloudfox, MicroBurst, Stratus Red Team, CloudGoat, AzureHound). Explicit authorized-testing-only banner.

### 📜 GRC for Cloud ([`grc.html`](https://csoh.org/grc.html))
Governance, Risk, Compliance: the discipline that makes cloud security legible to auditors and regulators. Three pillars, framework landscape (SOC 2, ISO 27001, PCI DSS, HIPAA, FedRAMP, NIST CSF, CIS, GDPR), policy-as-code, compliance-as-code, continuous compliance with CSPM/CNAPP, audit evidence in cloud, AWS Audit Manager vs Azure Policy vs GCP Assured Workloads.

### 📋 Compliance Frameworks in Cloud ([`compliance-frameworks.html`](https://csoh.org/compliance-frameworks.html))
The deep-dive companion to GRC: framework-by-framework breakdowns (SOC 2 Type I/II, ISO 27001/27017/27018, PCI DSS v4, HIPAA, FedRAMP Low/Mod/High + 20x, CMMC 2.0, NIST CSF 2.0, NIST SP 800-53/171, CIS Benchmarks, GDPR, SOX, NIS2, DORA, plus industry-specific). Control crosswalks, GRC platform landscape, and AWS / Azure / GCP compliance program comparison.

### 🤖 AI/ML & LLM Security ([`ai-ml-security.html`](https://csoh.org/ai-ml-security.html))
Securing AI workloads (distinct from [`ai-learning.html`](https://csoh.org/ai-learning.html), which is about using AI to learn cloud security). OWASP LLM Top 10 walked item by item, OWASP ML Top 10, prompt-injection defenses, agentic AI risks, model supply chain, training-data security, vector DB and RAG security, AI governance frameworks (NIST AI RMF, EU AI Act, ISO/IEC 42001, MITRE ATLAS), and per-cloud AI service controls.

### 🔌 MCP Security ([`mcp-security.html`](https://csoh.org/mcp-security.html))
Securing the Model Context Protocol, the tool-calling layer AI assistants now use to reach real systems. Trust boundaries between model, client, and server; prompt-injection reaching a tool call; credential and scope handling; and what to check before you connect an MCP server to anything that matters.

### 🕸️ Service Mesh Security ([`service-mesh-security.html`](https://csoh.org/service-mesh-security.html))
Securing east-west traffic. Istio / Linkerd / Cilium / Consul Connect, mTLS, authentication (SPIFFE/SPIRE workload identity), authorization policy, observability (Hubble, Kiali), sidecar vs sidecarless (ambient mode, eBPF), multi-cluster meshes, mesh attack surface, the AWS App Mesh retirement / Google Cloud Service Mesh / AKS Istio add-on.

### 📐 Landing Zones & Cloud Foundations ([`landing-zones.html`](https://csoh.org/landing-zones.html))
The foundation layer: AWS Control Tower + Organizations + SCPs, Azure CAF Enterprise-scale + Management Groups + Azure Policy, GCP Org → Folders → Projects + Org Policies + VPC Service Controls. Account-vault patterns, identity layer placement, tagging strategy.

### 🟧 AWS Security Hub ([`aws-security.html`](https://csoh.org/aws-security.html))
SEO-targeted hub page for the "AWS security" search intent (~10× the volume of "cloud security"). Well-Architected Security pillar, the full AWS service catalog (detection / identity / data / network / compliance / IR), reference landing-zone architecture, top-10 AWS misconfigurations, AWS attack paths, and discipline cross-links with `#aws` anchors.

### 🟦 Azure Security Hub ([`azure-security.html`](https://csoh.org/azure-security.html))
Same SEO play for Azure. CAF Secure methodology, the Microsoft service catalog (Defender for Cloud / Sentinel / Entra ID / Purview / Key Vault / Front Door / NSGs), Entra-ID-vs-traditional-AD, Azure attack paths (managed identity abuse, illicit consent grants, Conditional Access bypass), and the Microsoft Defender licensing maze.

### 🟩 GCP Security Hub ([`gcp-security.html`](https://csoh.org/gcp-security.html))
Same SEO play for Google Cloud. Encryption-by-default story, Security Command Center Standard/Premium (and the Enterprise tier's retirement), Chrome Enterprise Premium, VPC Service Controls deep-dive, GCP attack paths (service-account impersonation, deployment-manager privesc, metadata SSH-key injection), and Assured Workloads.

### ⚖️ AWS vs Azure vs GCP Security Services ([`cloud-security-comparison.html`](https://csoh.org/cloud-security-comparison.html))
The definitive comparison. Ten side-by-side `.comparison-table` blocks (identity, detection, data, network, compliance, pricing, customer identity, compute, container, serverless), conceptual differences that bite you (IAM-policy languages, org-boundary models, log pricing, VPC SC), a "which cloud for which job" guidance section, and a 20-row score-card summary.

### 🗺️ Vendor Landscape ([`vendor-landscape.html`](https://csoh.org/vendor-landscape.html))
A directory of **<!--count:vendors_floor-->320+<!--/count--> cloud-security vendors** across <!--count:vendor_categories-->32<!--/count--> categories: CNAPP, CSPM, KSPM, CIEM, SSPM, DSPM, SIEM, EDR/XDR, MDR, SOAR, ASPM, SAST/SCA, IaC scanning, secrets, PAM, IdP, WAF/DDoS, API security, CASB, SASE, ZTNA, DevSecOps, image hardening, supply chain, AI security, vuln mgmt, forensics, MSSPs, GRC platforms. One-liners, no rankings. Wiz affiliation disclosed.

### 🔍 Site Search ([`search.html`](https://csoh.org/search.html))
[MiniSearch](https://lucaong.github.io/minisearch/)-powered full-text search across every page, with **section-anchor results** and **synonym expansion**. `tools/build_search_index.py` builds `search-index.json` at deploy time (one entry per page section, plus one per resource card, glossary term, meeting recap and breach kill chain), `search-init.js` lazy-loads it on first keystroke, and `search-synonyms.json` maps acronyms to expansions so `NHI` finds every "non-human identity" mention site-wide. CSP stays strict: `script-src 'self'`, no `unsafe-eval`, no `wasm-unsafe-eval`.

### ⚙️ How We Use GitHub Actions ([`github-actions.html`](https://csoh.org/github-actions.html))
Learn-by-example explainer for GitHub Actions, using CSOH's workflow files as the teaching material. Covers triggers, concurrency, secrets, the GITHUB_TOKEN vs PAT distinction, the `workflow` scope gotcha, OIDC trust to GCP, and a recommended reading order through the workflow files, every one of which is commented line by line (roughly half of each file is explanatory comments) specifically so a newcomer can read it top to bottom and understand it.

### ☁️ How We Deploy Across AWS, GCP & Azure ([`cloud-deployment.html`](https://csoh.org/cloud-deployment.html))
The dogfooded multi-cloud architecture: one static site served active/active from AWS (S3 + CloudFront), GCP (Cloud Run), and Azure (Blob static website) behind a single Cloudflare edge (TLS, WAF, security headers, redirects, Load Balancer with health-check failover), deployed to each cloud with keyless OIDC. Security controls called out at every layer. Pairs with the GitHub Actions explainer to give a complete CI/CD-to-cloud reference.

### 🧱 How We Use Terraform ([`terraform.html`](https://csoh.org/terraform.html))
Learn-by-example IaC explainer, using the Terraform that provisions CSOH's own multi-cloud infrastructure (AWS, GCP, Azure, Cloudflare) as the teaching material. Every `.tf` file under `infra/terraform/` is exhaustively commented inline: roughly two of every three lines is a comment, and even core Terraform vocabulary ("resource" vs "data", providers, state, dependencies) is explained in place, specifically so a complete newcomer can read the multi-cloud build end to end and understand it. The third leg of the "Behind the Scenes" developer-docs set alongside GitHub Actions and the multi-cloud deploy page.

### 🔀 Git & Version Control ([`version-control.html`](https://csoh.org/version-control.html))
Version-control fundamentals (branching, commits, pull requests, and history hygiene) taught through this repository's own workflow.

### 🔐 How csoh.org Is Secured ([`how-csoh-org-is-secured.html`](https://csoh.org/how-csoh-org-is-secured.html))
The site's own security model as a worked example: the strict CSP and the rest of the security-header set, SRI on every shared asset, analytics without tracking, the dependency and build supply chain, keyless OIDC deploys with no long-lived cloud credentials, the CI security gates, and how to verify each claim yourself. It is the fourth "Behind the Scenes" page, the security counterpart to the deploy, Actions, and Terraform explainers.

### 📚 Resources ([`resources.html`](https://csoh.org/resources.html))
Comprehensive catalog of **<!--count:resources_floor-->800+<!--/count--> cloud security resources** organized by <!--count:resource_categories-->8<!--/count--> categories:

#### 🎯 CTF Challenges & Vulnerable Environments (<!--count:cat_ctf_floor-->80+<!--/count--> entries)
- **CloudGoat**: Open-source, AWS vulnerable environments by Rhino Security Labs
- **AWSGoat**: Vulnerable AWS stack from INE (formerly AppSecEngineer)
- **Kubernetes Goat**: K8s containerized application with intentional vulnerabilities
- **AIGoat**: AI/ML vulnerable applications
- **Blue Team Labs**: Hands-on security scenarios
- ...and the rest of the section (OWASP, HackTheBox, TryHackMe, etc.)

#### 🧪 Hands-On Labs & Training Platforms (<!--count:cat_labs_floor-->90+<!--/count--> entries)
- **Cybr**: Free AWS security labs
- **Digital Cloud Training**: Comprehensive challenge labs
- **AWS Well-Architected Security Labs**: Official AWS security training
- **Immersive Labs**: Interactive cybersecurity training
- **SecureFlag**: GCP security labs
- **Pwned Labs**: Realistic penetration testing scenarios
- ...and the rest of the section

#### 🛡️ Security Tools & Platforms (<!--count:cat_tools_floor-->120+<!--/count--> entries)
- **CNAPP (Cloud Native Application Protection)**: Runtime protection tools
- **CSPM (Cloud Security Posture Management)**: Configuration & compliance scanning
- **KSPM (Kubernetes Security Posture Management)**: K8s-specific security
- **SIEM & Threat Detection**: Wazuh, Security Onion, Suricata, Zeek, Falco
- **Compliance & Config Management**: Cloud Custodian, Checkov, Open Policy Agent (OPA), Kyverno
- **Vulnerability Management**: Trivy, Grype, OSV-Scanner, Nuclei

#### 🎓 Certifications & Professional Development (<!--count:cat_certs_floor-->90+<!--/count--> entries)
- **AWS**: Security Specialty, Solutions Architect, Cloud Practitioner
- **Microsoft**: SC-500, SC-100, SC-200, SC-300
- **Google Cloud**: Professional Cloud Security Engineer
- **Cloud Security Alliance**: CCSK Certification
- **Kubernetes**: CKA, CKS, KCSA
- **General Security**: CISSP, CEH, Security+
- **Bootcamps & Prep Courses**: Pwned Labs Professional Bootcamps

#### 🤖 AI Security & LLM Protection (<!--count:cat_ai_floor-->130+<!--/count--> entries)
- **AI Security Tools**: NVIDIA Garak, LLM Guard, NeMo Guardrails, Microsoft PyRIT, Promptfoo
- **AI Security Challenges**: Lakera Gandalf, HackAPrompt, PortSwigger Web LLM Attacks
- **AI Security Research**: Papers, whitepapers, research resources

#### 💼 Job Search & Career Development (<!--count:cat_jobs_floor-->120+<!--/count--> entries)
- **Job Boards**: LinkedIn, Dice, CyberSecJobs, ClearanceJobs
- **Resume Services**: Resume optimization platforms
- **Interview Prep**: Technical interview guides
- **Career Development**: Mentorship, networking resources

#### 📬 Cloud Security Newsletters (<!--count:cat_news-->56<!--/count--> entries)
- **Cloud & AppSec**: tl;dr sec, CloudSecList, AWS Security Digest, Cloud Security Newsletter, Resilient Cyber
- **AI security**: Agentic Security Newsletter, Unsupervised Learning
- **Specialist**: Detection Engineering Weekly, This Week in 4n6, Latio Pulse, The Cloud Security Guy (careers)
- **News digests**: SANS NewsBites, Risky Bulletin, this week in security, TLDR InfoSec, Metacurity, Vulnerable U, Crypto-Gram
- **Threat intel & vulnerabilities**: Talos Threat Source, SANS @RISK, AdvisoryWeek, ZERO DAY, Threats Without Borders, The OSINT Newsletter
- **Identity & supply chain**: Identity Jedi, The Non-Human & AI Identity Journal, OpenSSF Newsletter, Reasonable Application Security
- **Careers, GRC & leadership**: Simply Cyber, The Career Compass, Becoming Cyber, The GRC Engineer, CISO Series, Risk and Cyber

#### 🐙 Cloud Security GitHub Projects (<!--count:cat_github-->111<!--/count--> entries)
- **Posture & audit**: Prowler, ScoutSuite, Cloud Custodian, Steampipe, Cartography
- **IaC, images & policy as code**: Trivy, Checkov, OPA, Conftest, Kyverno
- **Kubernetes, runtime & supply chain**: Kubescape, Falco, Cosign, in-toto, Harden-Runner
- **Code, secrets & IAM**: Semgrep, TruffleHog, Gitleaks, iamlive, Parliament
- **Detection, IR & threat modeling**: Sigma, Wazuh, Velociraptor, Threat Dragon, ATT&CK Navigator
- **CSOH's own**: csoh.org, LAN Atlas, Python Study Group

#### 📰 Cloud Security News
- **Latest articles**: the 120 most recent, sorted by publication date (newest first)
- **Multi-source aggregation**: SecurityWeek, KrebsOnSecurity, CrowdStrike, AWS Security Blog, Microsoft Security Blog, SANS ISC, The Register, BleepingComputer, Dark Reading, Palo Alto Unit 42, CISA, and more
- **Searchable & filterable** by source, topic, date
- **Auto-updated every 3 hours** via Python news aggregation script
- **Rich snippet optimization** for featured search results

### 💬 Chat Resources ([`chat-resources.html`](https://csoh.org/chat-resources.html))
Community-shared resources from weekly Zoom sessions:
- **575+ URLs** shared by community members during live sessions
- **Security validated**: All URLs automatically checked for malicious patterns
- **Filterable by date, person, category**: Find resources from specific sessions
- **Descriptive titles**: Auto-generated from page content
- **Continuous protection**: GitHub Actions workflow validates new URLs before merge

### 📅 Zoom Sessions ([`sessions.html`](https://csoh.org/sessions.html))
Leads with the next session date (stamped from `csoh.ics`), the mailing-list join path, and the latest recap, then the format details:
- **When:** Every Friday at 7am PT
- **Format:** Expert presentations + open discussion + Q&A
- **Cost:** Completely free
- **Registration Link:** https://csoh.kit.com/39feb4f397 (the Zoom URL itself is behind the list)
- `Event` JSON-LD lives on this page only (one URL per event)

### 🗓️ Session Calendar ([`calendar.html`](https://csoh.org/calendar.html))
The next twelve sessions and any community events, rendered as static cards from the public feed of the CSOH Google Calendar by `tools/sync_calendar.py`, which `update-calendar.yml` runs every 6 hours. Moved, cancelled and edited weeks follow the calendar; Zoom join links and dial-in details in the feed are scrubbed before publication, because the Zoom link stays behind the mailing list. Subscribe links for Google Calendar and any iCal client. See [tools/SYNC_CALENDAR_README.md](tools/SYNC_CALENDAR_README.md).

### 🎤 Speakers & Pitching a Talk ([`speakers.html`](https://csoh.org/speakers.html), [`present.html`](https://csoh.org/present.html))
`speakers.html` is the archive of guest speakers who have presented at a Friday session. `present.html` is the other side of it: what a CSOH talk looks like, what we're looking for, and how to pitch one (no vendor pitches).

### 🏟️ Conferences ([`conferences.html`](https://csoh.org/conferences.html))
A practitioner's directory of security and hacker conferences worldwide: RSA, DEF CON, Black Hat, fwd:cloudsec, KubeCon, CCC, Troopers, OffensiveCon, HITB, NULLCON, BSides, ShmooCon, Pwn2Own, and the rest. Each entry covers what makes the event unique plus its honest pros and cons.

### 🎬 Presentations ([`presentations.html`](https://csoh.org/presentations.html))
Archive of past Zoom session presentations:
- Recorded sessions from industry experts
- Topic tags (AI/ML, Career, Compliance, Risk Management, Vulnerabilities, and more)
- Dates and presentation descriptions
- Direct video links

### 📝 Meeting Recaps ([`meetings.html`](https://csoh.org/meetings.html))
Topic-by-topic recaps of every weekly session:
- **<!--count:meetings-->124<!--/count--> meeting recaps** with per-topic summaries and speaker notes
- Searchable, filterable by tag (AWS, Azure, AI, supply chain, conferences, etc.)
- **Speaker filter**: auto-detects recurring community members across recaps and surfaces a one-click filter row (Shawn, Neil, Jay, Matt, etc.) with appearance counts
- Auto-ingested from Zoom AI Companion summaries or VTT transcripts via `tools/add_meeting.py`

### 🗣️ What Practitioners Think ([`what-practitioners-think.html`](https://csoh.org/what-practitioners-think.html) + digests)
A hub for the session-digest series: what the room actually said about a topic across many Fridays, synthesized from the recaps rather than written top-down. Current digests cover [AI security](https://csoh.org/what-practitioners-think-about-ai-security.html), [security regulation](https://csoh.org/what-practitioners-think-about-security-regulation.html), [supply-chain security](https://csoh.org/what-practitioners-think-about-supply-chain-security.html), [vulnerability management](https://csoh.org/what-practitioners-think-about-vulnerability-management.html), [security conferences](https://csoh.org/what-practitioners-think-about-security-conferences.html), [human risk](https://csoh.org/what-practitioners-think-about-human-risk.html), [identity and passwords](https://csoh.org/what-practitioners-think-about-identity.html), and [what breaking into cloud security really takes](https://csoh.org/what-breaking-into-cloud-security-really-takes.html).

### 🚩 Cloud CTFs ([`ctfs.html`](https://csoh.org/ctfs.html))
Dedicated directory for hands-on cloud CTF challenges:
- **<!--count:ctfs-->49<!--/count--> challenges** across AWS, Azure, GCP, Kubernetes, and AI security
- Includes the full Wiz Cloud Security Championship calendar
- Submit a new CTF with `python3 tools/submit_ctf.py` (see [CONTRIBUTING_CTFS.md](CONTRIBUTING_CTFS.md))

### 📡 RSS Subscribe ([`rss.html`](https://csoh.org/rss.html))
Plain-English landing page for both feeds: `feed.xml` (cloud-security news, refreshed every 3 hours) and `recaps.xml` (one item per Friday-session recap). Explains what RSS is, recommends readers (Feedly, Inoreader, NetNewsWire, Thunderbird), and gives one-click subscribe instructions. See [RSS_FEED_README.md](RSS_FEED_README.md).

### 📖 Glossary ([`glossary.html`](https://csoh.org/glossary.html))
A plain-English glossary of cloud-security acronyms and concepts:
- **<!--count:glossary_terms-->331<!--/count--> terms** across 13 sections: cloud models, IAM, network, data, detection, the *PM family, supply-chain, ATT&CK, AI/LLM, DevOps, standards bodies
- **Live search** filters terms and definitions as you type, hiding sections with no matches
- **Cross-linked**: every glossary term mentioned in any other definition is automatically hyperlinked to its entry (see `tools/crosslink_glossary.py`)
- Targeted terms (arrived via `#term-...` anchor) get a yellow highlight so the reader can immediately spot them

### ❓ FAQ ([`faq.html`](https://csoh.org/faq.html))
Frequently asked questions covering CSOH's format, mailing list, recording policy, contributing, and presenter pitches. Backed by `FAQPage` schema for rich-snippet eligibility.

### 🌐 About CSOH ([`about.html`](https://csoh.org/about.html))
The mission-and-ethos page: who we are, why CSOH is free and independent, and how the community operates. The founder bio with full `Person` / `ProfilePage` schema lives separately at [`about-shawn-nunley.html`](https://csoh.org/about-shawn-nunley.html) (see [Author authority](#author-authority-e-e-a-t)).

### 🤝 Code of Conduct ([`code-of-conduct.html`](https://csoh.org/code-of-conduct.html))
Community standards for every CSOH-organized space: Friday Zoom session, mailing list, GitHub repo. Covers expected and unacceptable behavior, reporting, and enforcement. Adapted from the Contributor Covenant.

### 🔐 Privacy Policy ([`privacy.html`](https://csoh.org/privacy.html))
Plain-English privacy policy. Short version: no cookies, no marketing or cross-site trackers, only cookieless page-view analytics (GoatCounter), never sell or share data. The only personal data we hold is your mailing-list email. External links are scrubbed of tracking parameters before publication.

### 🔒 Security Policy ([`security-policy.html`](https://csoh.org/security-policy.html))
RFC 9116-compliant vulnerability disclosure policy. The machine-readable copy is served from both `/.well-known/security.txt` (the RFC canonical location) and `/security.txt`.

### 🔬 Threat Research ([`threat-research.html`](https://csoh.org/threat-research.html))
Curated directory of primary sources for cloud-focused threat intel: vendor research teams, annual threat reports, IOC feeds, attack frameworks, and government advisories. Companion to `breach-timeline.html`: kill chains cover specific historical incidents, threat-research is the living index of where defenders go for ongoing intel. See the full section below.

## 🔗 Breach Kill Chains ([`breach-timeline.html`](https://csoh.org/breach-timeline.html))

A community-maintained library of **step-by-step cloud breach reconstructions**, mapped to MITRE ATT&CK Cloud techniques and sourced from official post-mortems.

### Current incidents covered

All <!--count:breaches-->72<!--/count--> reconstructions, one row each. Techniques are the first four steps of that page's own kill chain, in order.

| Incident | Year | Provider | Key Techniques |
|---|---|---|---|
| [Mitnick / Novell](https://csoh.org/breaches/mitnick-novell.html) | 1994 | On-Prem | War dialing, pretexting, voicemail trap, watched honeypot |
| [event-stream / npm](https://csoh.org/breaches/event-stream-npm.html) | 2018 | npm | T1684.001, T1195.002, T1195.001, T1027 |
| [Capital One](https://csoh.org/breaches/capital-one.html) | 2019 | AWS | T1190, T1552.005, T1619, T1530 |
| [SolarWinds](https://csoh.org/breaches/solarwinds.html) | 2020 | Azure AD / AWS | T1195.002, T1071.004, T1606.002, T1114.002 |
| [ChaosDB / Cosmos DB](https://csoh.org/breaches/chaosdb-cosmos.html) | 2021 | Azure Cosmos DB | T1580, T1686.001, T1552 |
| [Codecov Bash Uploader](https://csoh.org/breaches/codecov-bash-uploader.html) | 2021 | CI / Docker | T1552.001, T1078.004, T1195.002, T1552.007 |
| [Kaseya VSA / REvil](https://csoh.org/breaches/kaseya-vsa-revil.html) | 2021 | MSP / RMM | T1190, T1072, T1685, T1486 |
| [Log4Shell](https://csoh.org/breaches/log4shell.html) | 2021 | Cross-cloud (OSS) | T1190, T1059, T1195.001, T1595.002 |
| [Uber](https://csoh.org/breaches/uber.html) | 2022 | AWS / GCP | T1078, T1621, T1552.001, T1078.004 |
| [LastPass](https://csoh.org/breaches/lastpass.html) | 2022-2023 | LastPass / AWS S3 | T1203, T1555, T1530 |
| [0ktapus / Twilio](https://csoh.org/breaches/0ktapus-twilio.html) | 2022 | Okta / SaaS | T1566.003, T1684.001, T1111, T1199 |
| [Okta / LAPSUS$](https://csoh.org/breaches/okta-lapsus-sitel.html) | 2022 | Okta | T1199, T1078, T1213 |
| [Storm-0558](https://csoh.org/breaches/storm-0558.html) | 2023 | Azure | T1078, T1552, T1606.001, T1114.002 |
| [Microsoft SAS Leak](https://csoh.org/breaches/microsoft-sas-leak.html) | 2023 | Azure | T1552.004, T1530 |
| [Scattered Spider / MGM](https://csoh.org/breaches/scattered-spider-mgm.html) | 2023 | Okta / Azure | T1598, T1078, T1484, T1486 |
| [3CX / X_TRADER](https://csoh.org/breaches/3cx-x-trader.html) | 2023 | Supply chain (desktop app) | T1195.002, T1204.002, T1078, T1133 |
| [CircleCI](https://csoh.org/breaches/circleci-session-theft.html) | 2023 | CircleCI / CI | T1204.002, T1027, T1539, T1552.007 |
| [MOVEit / Cl0p](https://csoh.org/breaches/moveit-cl0p.html) | 2023 | MFT / on-prem | T1594, T1190, T1505.003, T1036.005 |
| [Okta Support System](https://csoh.org/breaches/okta-support-har.html) | 2023 | Okta | T1555.003, T1078, T1213, T1539 |
| [Cloudflare Thanksgiving Intrusion](https://csoh.org/breaches/cloudflare-thanksgiving-2023.html) | 2023 | Atlassian / Service Accounts | T1199, T1550.001, T1059, T1213.003 |
| [Snowflake / UNC5537](https://csoh.org/breaches/snowflake-unc5537.html) | 2024 | Snowflake | T1078.004, T1555.003, T1530, T1657 |
| [Promptware](https://csoh.org/breaches/promptware.html) | 2024-2026 | AI / LLM (Gemini, Copilot) | T1566, T1071.001, T1534, T1530 |
| [Change Healthcare / ALPHV](https://csoh.org/breaches/change-healthcare-alphv.html) | 2024 | Citrix / on-prem | T1133, T1078, T1021, T1041 |
| [Midnight Blizzard / Microsoft](https://csoh.org/breaches/midnight-blizzard-microsoft.html) | 2024 | Azure / Entra ID | T1110.003, T1090.002, T1114.002, T1552.001 |
| [Polyfill.io](https://csoh.org/breaches/polyfill-io.html) | 2024 | CDN / supply chain | T1583.001, T1059.007, T1195.002, T1497 |
| [Ultralytics / PyPI](https://csoh.org/breaches/ultralytics-cache-poisoning.html) | 2024 | PyPI / GitHub Actions | T1059.004, T1190, T1195.001, T1195.002 |
| [XZ Utils Backdoor](https://csoh.org/breaches/xz-utils-backdoor.html) | 2024 | OSS / Linux | T1585, T1587.001, T1684.001, T1195.001 |
| [Codefinger / S3](https://csoh.org/breaches/codefinger-s3.html) | 2025 | AWS S3 | T1552, T1078.004, T1486, T1657 |
| [tj-actions/changed-files](https://csoh.org/breaches/tj-actions-changed-files.html) | 2025 | GitHub Actions | T1195.001, T1552.001, T1078 |
| [Salesloft Drift / UNC6395](https://csoh.org/breaches/salesloft-drift-unc6395.html) | 2025 | Salesforce / SaaS | T1528, T1078.004, T1213, T1530 |
| [GTG-1002 / Claude Code](https://csoh.org/breaches/anthropic-gtg-1002.html) | 2025 | AI / LLM (Claude Code) | T1588.007, T1595, T1590, T1587.004 |
| [Entra ID Actor Token](https://csoh.org/breaches/entra-id-actor-token.html) | 2025 | Azure / Entra ID | T1580, T1528, T1606, T1078.004 |
| [npm debug / chalk](https://csoh.org/breaches/npm-debug-chalk-phishing.html) | 2025 | npm | T1566.002, T1111, T1195.002, T1059.007 |
| [Nx / s1ngularity](https://csoh.org/breaches/nx-s1ngularity.html) | 2025 | npm / GitHub Actions | T1059.004, T1190, T1552.007, T1070 |
| [Oracle EBS / Cl0p](https://csoh.org/breaches/oracle-ebs-cl0p.html) | 2025 | Oracle EBS | T1588.006, T1190, T1059, T1213 |
| [Shai-Hulud npm Worm](https://csoh.org/breaches/shai-hulud-npm-worm.html) | 2025 | npm | T1566.002, T1111, T1195.002, T1059.007 |
| [SharePoint ToolShell](https://csoh.org/breaches/sharepoint-toolshell.html) | 2025 | SharePoint / on-prem | T1190, T1505.003, T1552.004, T1606 |
| [UNC6040 / Salesforce Vishing](https://csoh.org/breaches/unc6040-salesforce-vishing.html) | 2025 | Salesforce / SaaS | T1566.004, T1684.001, T1204.001, T1528 |
| [Storm-0501 / Azure Cloud Ransomware](https://csoh.org/breaches/storm-0501-cloud-ransomware.html) | 2025 | Azure / Entra ID | T1098, T1098.003, T1490, T1486 |
| [Bybit / Safe{Wallet}](https://csoh.org/breaches/bybit-safe-wallet.html) | 2025 | AWS S3 / Wallet Frontend | T1528, T1550.001, T1195.002, T1565.003 |
| [Storm-2949 / Entra ID SSPR](https://csoh.org/breaches/storm-2949-entra-sspr.html) | 2026 | Azure / Entra ID | T1621, T1098.005, T1556.006, T1530 |
| [Mini Shai-Hulud / TanStack npm](https://csoh.org/breaches/mini-shai-hulud-tanstack.html) | 2026 | npm / GitHub Actions | T1195.002, T1552.001, T1550.001, T1567.001 |
| [Storm-3168 / Azure](https://csoh.org/breaches/storm-3168-jadepuffer-azure.html) | 2026 | Azure | T1552.001, T1580, T1552, T1485 |
| [Suspected AI-Assisted AWS Compromise](https://csoh.org/breaches/ai-assisted-aws-72-hours.html) | 2026 | AWS | T1078.004, T1580, T1619, T1648 |
| [LiteLLM / PyPI (TeamPCP)](https://csoh.org/breaches/litellm-pypi-teampcp.html) | 2026 | PyPI / CI | T1195.001, T1552, T1546, T1613 |
| [Vercel / Context.ai OAuth](https://csoh.org/breaches/vercel-context-ai-oauth.html) | 2026 | Google Workspace / SaaS | T1528, T1199, T1078, T1580 |
| [Vimeo / Anodot (ShinyHunters)](https://csoh.org/breaches/vimeo-anodot-shinyhunters.html) | 2026 | Snowflake / BigQuery | T1199, T1078.004, T1213, T1657 |
| [Megalodon / GitHub Actions](https://csoh.org/breaches/megalodon-github-actions.html) | 2026 | GitHub Actions | T1552.005, T1078, T1053, T1041 |
| [Hugging Face / OpenAI Agent](https://csoh.org/breaches/huggingface-openai-agent.html) | 2026 | AI / LLM (Hugging Face) | T1588.007, T1211, T1190, T1593 |
| [Hugging Face Agent Intrusion (full timeline)](https://csoh.org/breaches/huggingface-agent-intrusion-timeline.html) | 2026 | AI / LLM (Hugging Face) | T1102.002, T1611, T1552.005, T1078.004 |
| [CHAINDROP / keyv](https://csoh.org/breaches/chaindrop-keyv-npm.html) | 2026 | npm | T1195.002, T1059.007, T1552.001, T1195.001 |
| [Black October / AI Platforms](https://csoh.org/breaches/black-october-ai-platforms.html) | 2026 | AI developer platforms / AWS Bedrock | T1552.001, T1078.004, T1552.007, T1021 |
| [Storm-0940 / ConnectWise](https://csoh.org/breaches/storm-0940-connectwise.html) | 2026 | Entra ID / M365 | T1588.007, T1110.003, T1199, T1078.004 |
| [VAPOR PANDA / ARTEX](https://csoh.org/breaches/vapor-panda-artex.html) | 2026 | Hybrid cloud (AI-driven) | T1588.007, T1190, T1606, T1552.005 |
| [LiteLLM 1.107.0](https://csoh.org/breaches/litellm-1-107-release-hijack.html) | 2026 | PyPI / GHCR / Docker Hub | T1552.001, T1078, T1528, T1677 |
| [PHP2Shell / PAN-OS](https://csoh.org/breaches/php2shell-pan-os.html) | 2026 | PHP / PAN-OS | T1595.002, T1587.004, T1190, T1068 |
| [M365 Token Spray and Replay](https://csoh.org/breaches/m365-token-spray-replay.html) | 2026 | Entra ID / M365 | T1566.002, T1557, T1550.001, T1098.005 |
| [OVHcloud CLI Release Swap](https://csoh.org/breaches/ovhcloud-cli-release-swap.html) | 2026 | OVHcloud CLI / GitHub Releases | T1176.002, T1078.004, T1195.002, T1036.005 |
| [GMO / Onamae.com Desktop Cloud](https://csoh.org/breaches/gmo-onamae-desktop-cloud.html) | 2026 | Hosted Desktops / VPS | T1133, T1078, T1072, T1555 |
| [WorkOS / Escaped Research Agent](https://csoh.org/breaches/workos-escaped-research-agent.html) | 2026 | AI Agent / SaaS | T1588.007, T1595, T1078, T1119 |
| [ARTEX / Exposed Secrets to Azure](https://csoh.org/breaches/artex-github-secrets-azure.html) | 2026 | Entra ID / Azure | T1593.003, T1078.004, T1555.006, T1580 |
| [Polymarket / DebugBear](https://csoh.org/breaches/polymarket-debugbear-rum-drainer.html) | 2026 | Third-Party Script / DNS | T1584.001, T1195.002, T1059.007, T1185 |
| [Binance / TraderTraitor](https://csoh.org/breaches/binance-tradertraitor-signing-service.html) | 2026 | Crypto Exchange / Containers | T1204, T1566.003, T1554, T1552 |
| [Qubole Cross-Account Trust Abuse](https://csoh.org/breaches/qubole-cross-account-trust.html) | 2026 | AWS / Cross-Account IAM | T1199, T1078.004, T1555.006, T1530 |
| [Microsoft agent-framework PyPI Hijack](https://csoh.org/breaches/microsoft-agent-framework-pypi.html) | 2026 | PyPI / Azure / CI | T1078, T1195.002, T1546.018, T1567.004 |
| [Barracuda 44-Hour Intrusion](https://csoh.org/breaches/barracuda-44-hour-intrusion.html) | 2026 | Cloud Accounts / Kubernetes / CI | T1552.001, T1078.004, T1555.006, T1677 |
| [wfx-loot / WFX Phantom](https://csoh.org/breaches/wfx-loot-github-actions.html) | 2026 | GitHub Actions / AWS / Azure | T1078, T1677, T1003.007, T1098.001 |
| [Miasma / Azure durabletask](https://csoh.org/breaches/miasma-microsoft-github-repos.html) | 2026 | GitHub / Developer Tools | T1078.004, T1036.005, T1546, T1567.001 |
| [Rackspace Spot](https://csoh.org/breaches/rackspace-spot.html) | 2026 | Managed Kubernetes | T1078, T1078.004, T1613, T1610 |
| [1Password](https://csoh.org/breaches/1password-github-backend.html) | 2026 | GitHub / CI/CD / SaaS Backend | T1078.004, T1213.003, T1213 |
| [Hex.pm](https://csoh.org/breaches/hexpm-registry-rce.html) | 2026 | Package Registry / GCP / AWS | T1190, T1059 |
| [Cursor / Tampered Claude Code Extension](https://csoh.org/breaches/cursor-marketplace-claude-code.html) | 2026 | Developer Tools / Extension Marketplace | T1199, T1195.002, T1098.004, T1572 |

The recurring root causes across all of these are synthesized in **[breach-lessons.html](https://csoh.org/breach-lessons.html)**, and the incidents that defined each year are collected in the **[Cloud Breach Year in Review](https://csoh.org/cloud-breach-year-in-review.html)** series ([2021-2022](https://csoh.org/cloud-breach-year-in-review-2021-2022.html), [2023](https://csoh.org/cloud-breach-year-in-review-2023.html), [2024](https://csoh.org/cloud-breach-year-in-review-2024.html), [2025](https://csoh.org/cloud-breach-year-in-review-2025.html), [2026 so far](https://csoh.org/cloud-breach-year-in-review-2026-h1.html)). Kill chains that have a slide deck, to read alone or present, are listed on **[breach-kill-chain-decks.html](https://csoh.org/breach-kill-chain-decks.html)**.

To add a kill chain or nominate an incident, see [CONTRIBUTING_KILL_CHAINS.md](CONTRIBUTING_KILL_CHAINS.md).

### The standard

Kill chain entries require:
- A real post-mortem or official technical disclosure (vendor blog, CISA advisory, court documents)
- Step-by-step technical detail, not just a summary
- Every step mapped to a MITRE ATT&CK Cloud technique
- Actionable defender recommendations tied to specific controls

This is intentionally high-bar. A small number of deeply researched entries is more valuable than many shallow ones.

## 🔬 Threat Research ([`threat-research.html`](https://csoh.org/threat-research.html))

A curated directory of primary sources for cloud-focused threat research. Unlike Breach Kill Chains (which documents specific historical incidents), this page is a living index of where cloud defenders go for ongoing intel.

### Sections

- **Vendor Research Teams**: Wiz Research, Unit 42, Google Threat Intelligence Group (GTIG), Microsoft Threat Intelligence, CrowdStrike Counter Adversary Ops, SentinelLabs, Datadog Security Labs, Sysdig Threat Research (TRT), Aqua Nautilus, Permiso Security, AWS Security Bulletins, Microsoft Security Response Center, IBM X-Force, Cisco Talos Intelligence, Proofpoint Threat Insight
- **Annual Threat Reports**: Mandiant M-Trends, CrowdStrike Global Threat Report, Unit 42 Global Incident Response Report, Verizon DBIR, IBM X-Force Threat Intelligence Index, Microsoft Digital Defense Report, Datadog State of Cloud Security, Google Cloud Threat Horizons Report, CSA Top Threats to Cloud Computing, ENISA Threat Landscape, Sophos State of Ransomware
- **Notable Cloud Incidents & Post-Mortems**: cross-links to `breach-timeline.html` plus primary sources for Capital One, Storm-0558, SolarWinds, LastPass, Scattered Spider / MGM, Snowflake / UNC5537, Uber, the Microsoft AI SAS token leak, Codecov, Okta Support System
- **Supply Chain Attacks**: SLSA, OpenSSF, Sigstore, in-toto, NIST SSDF, the GitHub Advisory Database, OSV.dev, plus primary sources for XZ Utils, 3CX, MOVEit, Kaseya, tj-actions, Shai-Hulud and Log4Shell
- **AI Threat Research**: MITRE ATLAS, Anthropic Threat Intelligence, OpenAI Threat Reports, GTIG AI Threat Tracker, the OWASP Top 10 for LLMs and for Agentic Applications, AI Incident Database
- **IOC Feeds & Threat Intel Platforms**: AlienVault OTX, abuse.ch, VirusTotal, MISP, TheHive Project, Shodan, GreyNoise, Censys, CIRCL, Feodo Tracker, Spamhaus, IBM X-Force Exchange, OSINT Framework
- **Attack Frameworks & Matrices**: the MITRE ATT&CK Cloud and Containers matrices, D3FEND, Microsoft Kubernetes Threat Matrix, OWASP Kubernetes Top Ten, Sigma Rules, Elastic Detection Rules
- **Government & Regulatory Advisories**: CISA (+KEV), FBI IC3, NSA, UK NCSC, ACSC, NIST NVD, CVE.org

### How to contribute a source

Edit `threat-research.html` directly. Each link is a standard `.resource-card` in the same format as the `resources-<category>.html` pages and `presentations.html`. Open a PR with:

- A link to the primary research output (blog index, report landing page, or feed URL, not a marketing page)
- A one-sentence description of what's unique about the source
- 2-3 tags (use existing tag classes where possible: `ctf`, `tool`, `lab`, `certification`, `job`, `ai-security`, `new`)

## Features

- Static HTML: no database, no server-side code. Published active/active to AWS, GCP & Azure behind a single Cloudflare edge via keyless OIDC (see [ARCHITECTURE.md](ARCHITECTURE.md)).
- URL-safety gate: every PR is scanned for unsafe URLs before merge (`check_all_site_urls.py`).
- RSS feed: `feed.xml` regenerated with each news update. See [RSS_FEED_README.md](RSS_FEED_README.md).
- Dark mode: toggle plus `prefers-color-scheme` detection, persisted in `localStorage`.
- Schema markup: NewsArticle, FAQPage, Organization, Event, CollectionPage.
- Accessibility: semantic HTML5, ARIA labels, WCAG AA contrast in both themes.
- Search + tag filtering on news and resources pages.

## 🔍 SEO & Search Optimization

CSOH is engineered for organic discovery across traditional search (Google, Bing), AI search/answer engines (ChatGPT, Perplexity, Claude, Gemini), and social previews (LinkedIn, Twitter/X, Slack). The site uses no third-party scripts and no cross-site tracking, just clean semantic HTML, structured data, disciplined metadata, and a cookieless page-view counter (GoatCounter) whose script is served from this site.

### Schema.org structured data (<!--count:schema_types_floor-->40+<!--/count--> types)

**Page-level schema.** Each page declares what kind of thing it is:
- ✅ **Article** / **NewsArticle**: pillar pages and the news index, with `datePublished`, `dateModified`, `author`, `publisher`
- ✅ **HowTo** + **HowToStep**: step-by-step content (the learning path, the home lab guide, AI learning)
- ✅ **Course** + **CourseInstance**: learning-path roadmap and certifications comparison (Google Course rich result eligible)
- ✅ **FAQPage** + **Question** / **Answer**: <!--count:faq_pages-->66<!--/count--> pages with structured Q&A for featured snippets
- ✅ **CollectionPage**: resource hub pages eligible for sitelinks rich results
- ✅ **Event** + **VirtualLocation** + **Schedule**: weekly Friday Zoom session
- ✅ **VideoObject**: each YouTube talk on `presentations.html` and meeting recaps
- ✅ **DefinedTermSet**: the glossary, with <!--count:glossary_terms-->331<!--/count--> individual terms

**Entity schema.** Who/what is responsible for the content:
- ✅ **Organization**: CSOH itself, with founding date, contact point, sameAs links, search action
- ✅ **Person** + **ProfilePage**: founder bio with `jobTitle`, `worksFor`, `founder`, `knowsAbout`, `sameAs`
- ✅ **Author attribution**: pillar articles credit the Person via `@id` reference (E-E-A-T signal)
- ✅ **ItemList**: certifications comparison, news listings, and resource directories
- ✅ **BreadcrumbList**: full navigation hierarchy on every content page

### Author authority (E-E-A-T)

- ✅ Dedicated bio page at `/about-shawn-nunley.html` with full Person schema
- ✅ Visible "About the author" card at the bottom of all pillar articles (<!--count:author_card_pages-->123<!--/count--> pages and counting)
- ✅ Visible byline + footer "Founded by" link site-wide
- ✅ `rel="author"` on every author link
- ✅ `sameAs` external profile links (LinkedIn, GitHub, csoh.org)

### Discoverability

- ✅ **`sitemap.xml`**: <!--count:sitemap_urls-->351<!--/count--> URLs, `<lastmod>` refreshed from git commit dates on every deploy ([tools/update_sitemap.py](tools/update_sitemap.py))
- ✅ **`robots.txt`**: Allow: / for all major crawlers, plus explicit allow-rules for 21 AI/LLM bots (GPTBot, ClaudeBot, PerplexityBot, Google-Extended, Applebot-Extended, CCBot, MistralAI-User, Cohere, etc.)
- ✅ **RSS feed** (`feed.xml`) for the news aggregator
- ✅ **`humans.txt`** for human-readable credits, linked via `<link rel="author">`
- ✅ **`security.txt`** (RFC 9116) for vulnerability disclosure, at both `/.well-known/security.txt` and `/security.txt`
- ✅ Site-wide **canonical URLs** to consolidate ranking signals
- ✅ **Glossary cross-linking**: first occurrence of each of <!--count:glossary_terms-->331<!--/count--> terms auto-linked to the glossary on every content page ([tools/crosslink_pages.py](tools/crosslink_pages.py))

### Social previews

- ✅ **Open Graph** + **Twitter Card** meta on every indexable page (title, description, type, url, image)
- ✅ **Per-article social images**: <!--count:og_images-->335<!--/count--> unique 1200×630 JPG previews under `img/og/` (top-level pages via [tools/generate_og_images.py](tools/generate_og_images.py), plus `img/og/breaches/`, `img/og/portfolio/`, and <!--count:meetings-->124<!--/count--> meeting recaps in `img/og/meetings/` via [tools/generate_meeting_og_images.py](tools/generate_meeting_og_images.py)) so each page has its own LinkedIn/Slack/Twitter preview, not a generic site banner
- ✅ **`og:type`: profile** on the bio page with `profile:first_name` / `profile:last_name`

### Performance signals (Core Web Vitals)

- ✅ **WebP**: resource previews, all <!--count:news_banners-->59<!--/count--> news-source banners, and the author photo serve WebP via `<picture>` with JPG/PNG fallback (≈40-60% smaller payloads)
- ✅ **SRI integrity hashes** on every shared script and stylesheet, re-stamped on every deploy
- ✅ **`loading="lazy"`** on below-the-fold images
- ✅ **Space reserved for every image before it loads**, to prevent CLS: `width` / `height` attributes on hero images, CSS `aspect-ratio` on card previews
- ✅ **`decoding="async"`** on hero images
- ✅ **PWA manifest** (`manifest.json`) + 192/512 maskable icons → "Add to Home Screen" eligible

### Content optimization discipline

- ✅ Title tags of 30 to 65 characters and meta descriptions of 100 to 165 characters on every indexable page (the limits `tools/run_seo_audit.py` checks)
- ✅ One `<h1>` per page, semantic heading hierarchy
- ✅ `alt` text on every content image
- ✅ Skip links + ARIA labels for accessibility (which Google increasingly weighs)
- ✅ `lang="en"` on `<html>` for international targeting

### Privacy as an SEO signal

- ✅ Zero cookies, zero cross-site trackers, zero third-party scripts (analytics is GoatCounter: cookieless, with its script served from this site)
- ✅ Strict Content-Security-Policy
- ✅ HSTS preload-eligible
- ✅ All external scripts blocked at the CSP layer

The result: rich-snippet eligibility across Google's full catalog of result types, full author entity wiring for E-E-A-T, AI-search citation eligibility, and Core Web Vitals headroom from a static-HTML stack with no JS frameworks.

## 🤝 Contributing

Want to help improve CSOH? We have **beginner-friendly guides** for contributing, no coding experience needed! [CONTRIBUTING.md](CONTRIBUTING.md) lists every route, including issue forms that take about two minutes.

### 📚 Contribution Guides

- **[Interactive Resource Submission Tool](tools/SUBMIT_RESOURCE_README.md)**: Automated Python script with URL validation and PR creation
- **[Interactive News Source Submission Tool](tools/SUBMIT_NEWS_SOURCE_README.md)**: Add RSS/Atom feeds with the interactive script
- **[How to Add a Resource](https://csoh.org/contribute-resources.html)**: Step-by-step guide for adding cloud security resources (tools, labs, certifications, etc.)
- **[General Contributions](https://csoh.org/contribute.html)**: Guide for all other contributions:
  - Adding news sources for our automated news aggregation
  - Improving descriptions and content
  - Suggesting resource reorganization
  - Reporting bugs or broken links
  - Feature requests and ideas

### Quick Start

**Easy options (no coding required):**
1. [Report an issue](https://github.com/CloudSecurityOfficeHours/csoh.org/issues): Found a bug? Have a suggestion?
2. [Join the mailing list](https://csoh.kit.com/39feb4f397): Get the weekly Zoom link and meeting info
3. [Add a resource](https://csoh.org/contribute-resources.html): Use our web-based guide (copy/paste method)
4. [Use the submission tool](tools/SUBMIT_RESOURCE_README.md): Interactive Python script (automated)
5. [Add a news source](tools/SUBMIT_NEWS_SOURCE_README.md): Interactive Python script

**For developers:**
See **[DEVELOPMENT.md](DEVELOPMENT.md)** for the full local setup guide, project architecture, and testing instructions.

1. Fork the repository
2. Create a feature branch: `git checkout -b add-resource`
3. Run `python3 -m http.server 8091` and preview at `http://localhost:8091`
4. Make changes and test locally (check light mode, dark mode, and mobile layout)
5. Commit with clear messages: `git commit -m "Add AWS security labs resource"`
6. Push to your fork: `git push origin add-resource`
7. Create a Pull Request

### Contribution Guidelines

- All resources must be **free or freemium** (or worth including as premium option)
- Ensure **working links** before submitting
- Add **descriptive tags** (AWS, Azure, GCP, Kubernetes, CTF, Tools, Labs)
- Stay independent of vendors: no paid sponsorships without disclosure
- Follow existing **HTML/CSS conventions**

## Community and support

- **Join:** sign up at [csoh.kit.com](https://csoh.kit.com/39feb4f397) for the weekly Zoom link. The [Community page](https://csoh.org/community.html) covers the chat between Fridays.
- **Follow:** the news feed at [csoh.org/feed.xml](https://csoh.org/feed.xml). The [RSS page](https://csoh.org/rss.html) explains how to subscribe.
- **Ask:** email admin@csoh.org, open a [GitHub issue](https://github.com/CloudSecurityOfficeHours/csoh.org/issues), or bring the question to a Friday session.
- **Report a security problem:** see [SECURITY.md](SECURITY.md) and the [security policy](https://csoh.org/security-policy.html). Please do not open a public issue.
- **Support the project:** star the repository, share it, contribute, or [donate](https://buymeacoffee.com/csoh). Donations are optional.
- **Policies:** [Code of Conduct](https://csoh.org/code-of-conduct.html) and [Privacy Policy](https://csoh.org/privacy.html).

## License

This project uses three licenses, set out in [LICENSE](LICENSE):

- **Code** (HTML markup, CSS, JavaScript, Python, shell scripts, configuration): the MIT License.
- **Editorial content** (articles, guides, glossary entries, breach reconstructions, resource descriptions): [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/). You may share it with attribution. Commercial use and derivative works need permission.
- **Slide decks** (the decks made from the how-to guides and the breach kill chains, and the outlines in `tools/decks/` they are built from): [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).

Linked resources and news articles belong to their owners and are linked with attribution. For commercial licensing, republication or permission to create derivatives, contact the site owner through [about-shawn-nunley.html](https://csoh.org/about-shawn-nunley.html).

Copyright © 2023-2026 Cloud Security Office Hours / Shawn Nunley
