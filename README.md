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
| ✅ [Cloud Security Best Practices](https://csoh.org/cloud-security-best-practices.html) | The controls that actually prevent breaches, in our order of priority |
| 🗺️ [Vendor Landscape](https://csoh.org/vendor-landscape.html) | <!--count:vendors_floor-->320+<!--/count--> cloud-security vendors across <!--count:vendor_categories-->32<!--/count--> categories. No rankings, just orientation |
| 📖 [Glossary](https://csoh.org/glossary.html) | <!--count:glossary_terms-->553<!--/count--> cloud-security terms, plain-English, every cross-reference hyperlinked |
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
| 🧰 [Solo Builder Path](https://csoh.org/cloud-security-for-solo-builders.html) | Security for a solo founder or a very small startup building a cloud product, in the order the work comes due |
| 🧑‍🏫 [How-To Guides](https://csoh.org/cloud-security-how-to.html) | OPA, regex, jq, Sigma, and the SIEM query languages (`howto/`) |
| 🔐 [IAM & Cloud Identity](https://csoh.org/iam.html) | Federation, RBAC/ABAC, JIT, workload identity, privilege-escalation paths |
| 📡 [Logging & Telemetry](https://csoh.org/cloud-logging.html) | Which logs, which plane, what not to collect, retention cost, first events |
| 🔎 [Working a Finding](https://csoh.org/working-a-finding.html) | Reachable or not, who owns the identity, the smallest fix, and how it stays fixed |

### On the topic map

The rest of the curriculum lives on [`topics.html`](https://csoh.org/topics.html) (not as Learn columns). The four tables below are this README's own grouping. `topics.html` splits the same pages into more sections: Workloads, Identity and access, Data, network and applications, Threats and resilience, Detection and response, Governance and compliance, AI, and Build it.

#### Tool categories
| Guide | What it covers |
|---|---|
| 🔍 [CSPM vs CWPP](https://csoh.org/cspm-vs-cwpp.html) | Posture versus workload protection: what each one watches, where they overlap, and which to add first |
| 🔍 [CNAPP vs XDR](https://csoh.org/cnapp-vs-xdr.html) | CNAPP, XDR and CDR side by side: what each one does, where they overlap, and how they are converging |
| 🧭 [From CNAPP to AI-APP](https://csoh.org/cnapp-to-ai-app.html) | A disclosed case study of one platform, Wiz, joining code, cloud and the SOC with AI agents on top (the author works at Wiz) |

#### Workloads & Platform
| Guide | What it covers |
|---|---|
| 📦 [Containers & Cloud Security](https://csoh.org/containers.html) | Trust boundary, escape paths, identity chaining via IMDS, supply chain |
| ☸️ [Kubernetes & Managed Kubernetes](https://csoh.org/kubernetes.html) | EKS / AKS / GKE: shared responsibility, workload identity, RBAC, admission |
| ⚡ [Serverless Functions](https://csoh.org/serverless.html) | Lambda / Azure Functions / Cloud Functions: event injection, IAM, denial of wallet |
| 🕸️ [Service Mesh Security](https://csoh.org/service-mesh-security.html) | Istio / Linkerd / Cilium / Consul, mTLS, SPIFFE/SPIRE, ambient mode |
| 🔄 [CI/CD for Cloud Deployments](https://csoh.org/ci-cd.html) | Pipeline anatomy, OIDC federation, AWS/Azure/GCP toolchains |
| 📦 [Software Supply Chain Security](https://csoh.org/software-supply-chain.html) | How attacks arrive through packages, builds and releases, and which control stops each one |
| 📐 [Landing Zones](https://csoh.org/landing-zones.html) | Cloud foundations: Control Tower / Azure CAF / GCP blueprint |

#### Security Domains
| Guide | What it covers |
|---|---|
| 🛡️ [Zero Trust Architecture](https://csoh.org/zero-trust.html) | NIST SP 800-207, BeyondCorp, CISA Maturity Model, ZTNA, microsegmentation |
| 🤖 [Non-Human Identity](https://csoh.org/non-human-identity.html) | Service accounts, API keys, tokens, workload identities and AI agents, plus how to discover and detect them |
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
| 🧑 [Human Risk](https://csoh.org/human-risk.html) | Why role predicts behaviour poorly, how phishing, BEC and vishing arrive, and the signals that detect them |
| 📜 [GRC for Cloud](https://csoh.org/grc.html) | Governance, Risk, Compliance: frameworks, policy-as-code, audit evidence |
| 📏 [Cloud Security Metrics](https://csoh.org/cloud-security-metrics.html) | A few measures that change decisions, how to define them, and how to report them honestly |
| 📋 [Compliance Frameworks](https://csoh.org/compliance-frameworks.html) | SOC 2, ISO 27001, PCI DSS, HIPAA, FedRAMP, CMMC, NIST CSF, GDPR |
| 💡 [AI Learning](https://csoh.org/ai-learning.html) | A roadmap for cloud security people learning AI: fundamentals, prompt engineering, AI/LLM security, agents and MCP, hands-on labs |
| 🤖 [AI/ML & LLM Security](https://csoh.org/ai-ml-security.html) | OWASP LLM Top 10, prompt injection, agentic AI, model supply chain, ATLAS |
| 🔌 [MCP Security](https://csoh.org/mcp-security.html) | How Model Context Protocol works, its attack surface, and concrete defenses for agents that call tools |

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
| 🔗 [Breach Kill Chains](https://csoh.org/breach-timeline.html) | <!--count:breaches-->121<!--/count--> real cloud breaches mapped to MITRE ATT&CK |
| 🖥️ [Kill Chain Slide Decks](https://csoh.org/breach-kill-chain-decks.html) | A beginner deck and a technical deck for every kill chain, as a PDF with or without speaker notes or as an editable copy |
| 🗂️ [Kill Chain Index](https://csoh.org/breach-kill-chain-index.html) | Every kill chain by cloud platform, by who did it, and by ATT&CK technique |
| 🧾 [Kill Chain Data File](https://csoh.org/breach-kill-chain-data.html) | Every kill chain as one JSON file with a JSON Schema, free to download: steps, ATT&CK techniques, defenses and sources |
| 📅 [Year in Review](https://csoh.org/cloud-breach-year-in-review.html) | Annual reviews of the cloud/SaaS/supply-chain breaches that defined 2021 through 2026. Each review has a slide deck |

### Careers

#### Getting Started
| Guide | What it covers |
|---|---|
| 🧭 [Cloud Security Careers](https://csoh.org/cloud-security-careers.html) | Roles, salary bands, interview formats, portfolio projects |
| 🛣️ [Cloud Security Learning Path](https://csoh.org/learning-path.html) | Beginner → working practitioner roadmap with milestones |
| 🪜 [Breaking Into Cloud Security](https://csoh.org/breaking-into-cloud-security.html) | Whether it is a good career, whether you can start with no experience, and the stepping-stone paths in from help desk, SOC and dev or ops roles |
| 🎓 [Cloud Security Certifications](https://csoh.org/cloud-security-certifications.html) | CCSK, CCSP, AWS, Azure, GCP, CKS compared side by side |
| 📚 Certification study guides | [CCSK](https://csoh.org/study-guide-ccsk.html), [CCSP](https://csoh.org/study-guide-ccsp.html), [AWS Security Specialty](https://csoh.org/study-guide-aws-security-specialty.html), [Microsoft SC-500](https://csoh.org/study-guide-azure-security-engineer.html), [Google Cloud Security Engineer](https://csoh.org/study-guide-google-cloud-security-engineer.html), [CKS](https://csoh.org/study-guide-cks.html) |
| 🎓 [Cloud Security Degree Programs](https://csoh.org/cloud-security-degree-programs.html) | Academic paths, what to look for, named US/international universities |
| 🧰 [Cloud Security Home Lab](https://csoh.org/cloud-security-home-lab.html) | Free-tier setups, budget guardrails, kill-switches |
| 🧑‍🏫 [Cloud Security How-To Guides](https://csoh.org/cloud-security-how-to.html) | OPA, regex, OVAL, jq, CEL, Sigma, YARA, IAM, plus SIEM query languages (SPL, KQL, ES\|QL, SQL and more): explanation, walk-through, exercises (guides below) |
| 🛠️ [Portfolio Projects](https://csoh.org/cloud-security-portfolio-projects.html) | Build-it-yourself projects that prove skills to hiring managers (walkthroughs below) |
| 📖 [Cloud Security Reading List](https://csoh.org/cloud-security-reading-list.html) | Books, blogs, podcasts, newsletters & people to follow, staleness-checked monthly |
| 🎤 [Interview Questions](https://csoh.org/cloud-security-interview-questions.html) | Interview questions by domain, with what each one tests and the bones of a strong answer |
| 📄 [Resume Guide](https://csoh.org/cloud-security-resume-guide.html) | Two sample resumes, section order, impact bullets, projects, certs, applicant tracking systems, gaps, referrals, and a final check |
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
| [AI Security Engineer](https://csoh.org/cloud-security-ai-security-engineer.html) | Protecting models, agents and the data they reach |
| [Cloud Security Leader](https://csoh.org/cloud-security-leader.html) | Lead, manager or director: people, budget and accepted risk |

#### Specialist & Field Roles
| Role | Track |
|---|---|
| [Cloud Detection Engineer](https://csoh.org/cloud-security-detection-engineer.html) | Detection-as-code |
| [Cloud Incident Responder (DFIR)](https://csoh.org/cloud-security-incident-responder.html) | Cloud forensics & IR |
| [Cloud SOC Analyst](https://csoh.org/cloud-security-soc-analyst.html) | Triage: which alerts matter, and handing on the real ones |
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
| 🎤 [Present at CSOH](https://csoh.org/present.html) | What we look for in a talk, who can present, formats and length, and how to pitch |

#### Archive
| Resource | What it covers |
|---|---|
| 📝 [Meeting Recaps](https://csoh.org/meetings.html) | <!--count:meetings-->128<!--/count--> weekly session recaps, searchable |
| 🎬 [Presentations](https://csoh.org/presentations.html) | Archive of recorded talks with topic tags and direct video links |
| 🎙️ [Guest Speakers](https://csoh.org/speakers.html) | How the guest-speaker program works, what makes a good talk, and the no-sales-pitch rule |
| 💬 [Chat Resources](https://csoh.org/chat-resources.html) | <!--count:chat_links_floor-->560+<!--/count--> community-shared URLs from live sessions, security-validated |

#### Session Digests
| Resource | What it covers |
|---|---|
| 🗣️ [What Practitioners Think](https://csoh.org/what-practitioners-think.html) | Hub for the session digests: what the room said about a topic across many Fridays, drawn from the recaps (each digest is linked under Website Pages) |

#### Connect
| Resource | What it covers |
|---|---|
| 🔐 [How We Secure It](https://csoh.org/how-csoh-org-is-secured.html) | The site's own security model as a worked example, with a way to verify each claim |
| 📡 [RSS Feed](https://csoh.org/rss.html) | The three feeds (news, session recaps and new pages on this site) and how to subscribe |
| 🆕 [What's New](https://csoh.org/whats-new.html) | New kill chains, guides, how-tos and labs, newest first, with a feed |
| 🗄️ [News Archive](https://csoh.org/news-archive.html) | Older cloud headlines, by month |
| 🔍 [How We Research, Check and Correct](https://csoh.org/how-we-research.html) | Where facts come from, how AI is used, and how to report an error |
| ♿ [Accessibility](https://csoh.org/accessibility.html) | What was tested, what is still hard to use, and how to tell us |
| 🙌 [Contribute](https://csoh.org/contribute.html) | How to add a resource or a news source, fix a page, or report an issue, with no coding experience needed |

## 📚 Reference & Practice

Cross-cutting entry points that sit outside the topic menus (everything else lives under its nav section above):

| Resource | What it is |
|---|---|
| 🛡️ [Resources Directory](https://csoh.org/resources.html) | <!--count:resources_floor-->920+<!--/count--> tools, labs, CTFs, certifications (its own nav menu, refreshed weekly by `update-resources.yml`) |
| 🚩 [Cloud CTFs](https://csoh.org/ctfs.html) | Hands-on cloud CTF challenges across AWS, Azure, GCP, Kubernetes, and AI security |
| ➕ [Add a Resource](https://csoh.org/contribute-resources.html) | Step-by-step guide to adding a resource card, with no coding needed |
| 🔍 [Site-wide Search](https://csoh.org/search.html) | MiniSearch full-text index across every page, with section-anchor results and synonym expansion |

## 🎓 Getting Started

**New to cloud security?** It's the practice of protecting data, applications, and infrastructure hosted in cloud environments like AWS, Azure, and Google Cloud, one of the fastest-growing areas in cybersecurity.

Our recommended learning sequence:

1. **Get the Lay of the Land**: [What is Cloud Security?](https://csoh.org/what-is-cloud-security.html) (pillar overview of the field)
2. **Follow the Roadmap**: [Cloud Security Learning Path](https://csoh.org/learning-path.html) (beginner → advanced with milestones, free labs, study targets)
3. **Master the Fundamentals**: [Best Practices](https://csoh.org/cloud-security-best-practices.html) and the [Shared Responsibility Model](https://csoh.org/shared-responsibility-model.html)
4. **Decode the Acronyms**: [Glossary](https://csoh.org/glossary.html) (<!--count:glossary_terms-->553<!--/count--> terms, every cross-reference hyperlinked)
5. **Get Hands-On**: [CTF Challenges](https://csoh.org/ctfs.html) and [Resources](https://csoh.org/resources.html) for practice
6. **Choose a Certification**: [Cloud Security Certifications guide](https://csoh.org/cloud-security-certifications.html) (CCSK, CCSP, AWS, Azure, GCP, CKS)
7. **Read Real Breaches**: [Breach Kill Chains](https://csoh.org/breach-timeline.html) (see how attacks actually happen)
8. **Join the Community**: [csoh.kit.com](https://csoh.kit.com/39feb4f397) for the Friday Zoom link
9. **Stay Updated**: [News](https://csoh.org/news.html), [RSS feed](https://csoh.org/feed.xml), or any [Friday Zoom recap](https://csoh.org/meetings.html)

## 📄 Website Pages

### 🏠 Homepage ([`index.html`](https://csoh.org/))
Four front doors and the next session:
- Compact hero with the community pitch (no category card grid)
- Four doors: new to the field (`learning-path.html`), already doing the job (`topics.html`), building your own product (`cloud-security-for-solo-builders.html`), here for Friday (`sessions.html`)
- Next-session strip stamped by `tools/sync_next_session.py`
- Organization / WebSite JSON-LD for SERP visibility

### ☁️ What is Cloud Security? ([`what-is-cloud-security.html`](https://csoh.org/what-is-cloud-security.html))
Pillar page introducing the field: shared responsibility model, core pillars, top threats, the CSPM/CNAPP/CWPP/CIEM tool landscape, and a pointer-rich getting-started roadmap. Targets the high-volume "what is cloud security" search query and serves as the hub that links into the rest of the site. FAQ schema for rich snippets.

### 🛣️ Learning Path ([`learning-path.html`](https://csoh.org/learning-path.html))
Step-by-step roadmap from "no cloud experience" to working practitioner: prerequisites, beginner / intermediate / advanced stages with milestones, specialization tracks, and a "stay current" rhythm. Marked up with `HowTo` schema. Built from what actually works for the 2000+ members of the community.

### 🧰 Solo Builder Path ([`cloud-security-for-solo-builders.html`](https://csoh.org/cloud-security-for-solo-builders.html))
A path for a solo founder, an indie developer or a startup of one or two people who are building a cloud product and have nobody whose job is security. Twenty steps in four stages, each named for the event that makes it due (day one, the first deploy, the first customer's data, the first security questionnaire), and a fifth stage for staying current. Every step has the same parts (do this, why, how, go deeper, time and cost), and cites a kill chain where one fits. The first four stages end with what can wait. Each stage has one table of what AWS, Azure and Google Cloud call it, linked to the provider's own documentation. Marked up with `HowTo` schema.

### 🎓 Cloud Security Degree Programs ([`cloud-security-degree-programs.html`](https://csoh.org/cloud-security-degree-programs.html))
Academic paths for cloud security: when a degree pays off, degree types and what they fit, what to look for in a program, NSA/CISA CAE and equivalent designations, named US universities (research, federal-track, applied), online and professional master's, and international programs (UK, EU, Canada, Australia, Israel, Asia). `Article` schema.

### 🧭 Cloud Security Careers ([`cloud-security-careers.html`](https://csoh.org/cloud-security-careers.html))
Roles and salary bands, what hiring managers actually look for, interview formats, portfolio projects, and how to translate from adjacent roles. FAQ schema. The careers hub fans out to a **role-in-depth series** and a **portfolio-projects hub** (below).

### 🧑‍💼 Career Roles, In Depth (`cloud-security-*.html`)
A series of one-page-per-role deep dives covering day-to-day work, the skills that actually matter, salary signals, and how to break in: [Cloud Security Engineer](https://csoh.org/cloud-security-engineer.html), [Cloud Security Architect](https://csoh.org/cloud-security-architect.html) (Staff+ IC), [IAM / Identity Architect](https://csoh.org/cloud-security-iam-architect.html), [Cloud AppSec / IaC Security Engineer](https://csoh.org/cloud-security-appsec-engineer.html), [CSPM / CNAPP Analyst](https://csoh.org/cloud-security-cnapp-analyst.html), [Cloud Detection Engineer](https://csoh.org/cloud-security-detection-engineer.html), [Cloud Incident Responder (DFIR)](https://csoh.org/cloud-security-incident-responder.html), [Cloud Penetration Tester / Red Team](https://csoh.org/cloud-security-penetration-tester.html), [Security SRE / Platform Security Engineer](https://csoh.org/cloud-security-platform-engineer.html), [Cloud GRC / Compliance Engineer](https://csoh.org/cloud-security-grc-engineer.html), [Cloud Security Sales Engineer](https://csoh.org/cloud-security-sales-engineer.html), [Cloud Security Customer Success Engineer](https://csoh.org/cloud-security-customer-success-engineer.html), [Cloud SOC Analyst](https://csoh.org/cloud-security-soc-analyst.html), [AI Security Engineer](https://csoh.org/cloud-security-ai-security-engineer.html), and [Cloud Security Leader](https://csoh.org/cloud-security-leader.html). Each role page carries FAQ schema.

### 🛠️ Cloud Security Portfolio Projects ([`cloud-security-portfolio-projects.html`](https://csoh.org/cloud-security-portfolio-projects.html) + `portfolio/`)
A hub of build-it-yourself projects that demonstrate real cloud-security skill to hiring managers, each with a full step-by-step walkthrough under `portfolio/`: build a multi-account AWS Org with SCPs, walk every CloudGoat scenario, write a CNAPP comparison, build 5 detections in a lab SIEM, run a Prowler audit and Terraform the fixes, recreate the Capital One breach end to end, and ship a first OSS contribution to a cloud-security project.

### 🪜 Breaking Into Cloud Security ([`breaking-into-cloud-security.html`](https://csoh.org/breaking-into-cloud-security.html))
The entry guide to the field: whether cloud security is a good career, whether you can get in with no experience, the stepping-stone paths in (help desk and IT support, SOC analyst, adjacent dev and ops roles), what to learn and in what order, and a month-by-month plan. Three older entry-path URLs (`is-cloud-security-a-good-career.html`, `get-into-cloud-security-no-experience.html`, `help-desk-to-cloud-security.html`) redirect here at the Cloudflare edge (`infra/terraform/cloudflare/rules.tf`); in-site links point here directly so there is no redirect hop.

### 🧑‍🏫 Cloud Security How-To Guides ([`cloud-security-how-to.html`](https://csoh.org/cloud-security-how-to.html), `howto/`)
Hands-on guides to the languages cloud security actually runs on, each following the same shape: what the thing is and the one idea that makes it click, a copy-and-run walk-through, then exercises with worked answers. Covers regex as a security control, jq and JMESPath, AWS IAM policy evaluation plus Cedar, OPA and Rego, CEL, Kyverno, the Azure Policy definition language, Sigma and YARA, OVAL and SCAP, Semgrep rules for source code, and Cloud Custodian policies for finding and fixing misconfigured cloud resources, plus the detection languages of SIEM platforms and data lakes: Splunk SPL, KQL, Elastic ES|QL and EQL, Panther's Python rules, YARA-L 2.0 for Google Security Operations (with an advanced follow-on on data tables, regular expressions, rules for missing events and composite rules), Sumo Logic, Datadog Cloud SIEM, CrowdStrike Query Language (CQL) for LogScale and Next-Gen SIEM, CloudWatch Logs Insights and Google Cloud Logging queries, SQL for Snowflake, BigQuery and Athena, and Falco rules, plus Python with boto3 and the Azure and Google Cloud SDKs for security automation, and osquery and Velociraptor for questioning a suspect Linux VM during incident response. The detection guides assume no prior query language, SQL included, and share one 24-event AWS CloudTrail dataset (embedded identically on each page) so the same five detections can be compared across languages. Their queries were run on a real engine: on the author's machine, in Docker or with the vendor's local tool, or, for CloudWatch Logs Insights and Cloud Logging, against the hosted AWS and Google Cloud services. The exceptions are YARA-L, Sumo Logic, Datadog and CrowdStrike CQL, whose engines need a vendor account or licence to run; those pages were checked against vendor documentation and say so at the top. Registered like `portfolio/` in `sync_chrome.py`, the validators, and lychee; search-indexed and glossary cross-linked, because they are explanatory pages that attract search traffic from people meeting a term for the first time.

Four more guides each fix one thing from start to finish: [respond to a leaked AWS key](https://csoh.org/howto/leaked-aws-key.html), [replace CI keys with OIDC](https://csoh.org/howto/replace-ci-keys-with-oidc.html), [move an AWS organization to IMDSv2 only](https://csoh.org/howto/enforce-imdsv2.html) and [close public storage in three clouds](https://csoh.org/howto/close-public-storage.html).

### 🧪 Cloud Security Home Lab Walk-throughs (`homelab/`)
Deep, command-line-level lab walkthroughs that go further than the home-lab overview page: [break-and-detect on AWS](https://csoh.org/homelab/break-and-detect-aws.html), [the same on Azure](https://csoh.org/homelab/break-and-detect-azure.html) and [on Google Cloud](https://csoh.org/homelab/break-and-detect-gcp.html), [a CloudTrail → SIEM detection pipeline](https://csoh.org/homelab/cloudtrail-siem-detection.html), [a Kubernetes security lab](https://csoh.org/homelab/kubernetes-security-lab.html), and [a LocalStack AWS lab](https://csoh.org/homelab/localstack-aws-lab.html). Registered like `portfolio/` in `sync_chrome.py`, the validators, and lychee; search-indexed as `guide` (same as `portfolio/`), but deliberately **not** glossary-cross-linked.

### 🎤 Interview Prep ([`cloud-security-interview-questions.html`](https://csoh.org/cloud-security-interview-questions.html), [`cloud-security-resume-guide.html`](https://csoh.org/cloud-security-resume-guide.html))
Two companion pages to the careers hub: interview questions with model answers (what a good answer sounds like, not just the question list), and a resume guide covering structure, phrasing, and what hiring managers actually scan for.

### 📖 Cloud Security Reading List ([`cloud-security-reading-list.html`](https://csoh.org/cloud-security-reading-list.html))
A hand-curated, opinionated list of books, blogs, podcasts, newsletters, and people to follow. A monthly GitHub Actions workflow (`check-reading-list-staleness.yml`) discovers each source's feed and flags anything that has gone quiet. A feed that fails with a timeout, HTTP 429 or a 5xx is checked again, and a YouTube channel whose feed still fails is dated from the newest upload on its Videos page. It never edits the page, only files a tracking issue for a human to review.

### 🤝 Mentorship ([`mentorship.html`](https://csoh.org/mentorship.html))
How CSOH connects mentors and mentees within the community, what to expect, and how to take part.

### 💬 Community & Signal ([`community.html`](https://csoh.org/community.html))
The community Signal chat and how to join the conversation between Friday sessions.

### 🧰 Cloud Security Home Lab ([`cloud-security-home-lab.html`](https://csoh.org/cloud-security-home-lab.html))
Free-tier setups across AWS / Azure / GCP, budget guardrails, kill-switches, and the lab progression that builds a real portfolio without a surprise bill.

### 🎓 Cloud Security Certifications ([`cloud-security-certifications.html`](https://csoh.org/cloud-security-certifications.html))
Side-by-side comparison of the major cloud security certifications: CCSK, CCSP, AWS Security Specialty, Microsoft SC-500/SC-100, Google PCSE, and CKS. Includes a comparison table, recommended paths by role (career switcher / established engineer / senior architect / detection specialist), and an FAQ.

### ✅ Cloud Security Best Practices ([`cloud-security-best-practices.html`](https://csoh.org/cloud-security-best-practices.html))
Practitioner's checklist of the controls that actually prevent breaches, in our order of priority. Covers identity, configuration, network, data, detection, supply chain, workloads, AI, governance, plus an explicit "anti-patterns" section.

### ⚖️ Shared Responsibility Model ([`shared-responsibility-model.html`](https://csoh.org/shared-responsibility-model.html))
What the cloud provider secures vs. what you secure across IaaS, PaaS, SaaS, and FaaS. Includes the AWS / Azure / GCP differences (and Google's "shared fate" extension), a per-service-tier table, the contractual layer, and the gotchas behind every "who's responsible for X?" argument.

### 🛠️ CSPM vs CNAPP vs CWPP vs CIEM vs DSPM ([`cspm-vs-cnapp.html`](https://csoh.org/cspm-vs-cnapp.html))
The acronym soup decoded. Side-by-side comparison of cloud-security tool categories with explicit "when do I need each" guidance, an open-source-only reference stack, and an FAQ on whether CNAPP is "just marketing" (mostly: no).

### 🔍 Focused Category Comparisons ([`cspm-vs-cwpp.html`](https://csoh.org/cspm-vs-cwpp.html), [`cnapp-vs-xdr.html`](https://csoh.org/cnapp-vs-xdr.html))
Two narrower head-to-heads for the questions the big comparison page gets asked repeatedly: posture vs. workload protection (CSPM vs CWPP), and where CNAPP ends and XDR/CDR begins.

### 🧭 From CNAPP to AI-APP ([`cnapp-to-ai-app.html`](https://csoh.org/cnapp-to-ai-app.html))
A case study of one platform's move past CNAPP: Wiz joining source control, SOC logs and runtime, and developer workstations to its cloud graph, with Red, Green and Blue AI agents on top. The author works at Wiz, so the page states that up front, says its capability claims are Wiz's own account, labels the features Wiz's posts announce as previews, names the other vendors converging on the same design, and gives the risks a full section.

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
The behavioural layer, grounded in the 2026 Friday sessions whose recaps the page links to. Why job title and seniority predict click behaviour poorly, how phishing, business email compromise, help-desk vishing, phishing-as-a-service and AI-assisted campaigns actually arrive, why a stolen cloud session defeats controls that assume a technical failure, and which signals you already collect (non-interactive sign-ins, mailbox-rule changes, help-desk resets, EDR unsafe-browsing) will find them. FAQ schema.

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
The build side of cloud SOC. Detection-engineering lifecycle (research → develop → tune → deploy → validate → retire), cloud logging fundamentals per cloud, Sigma + vendor detection languages, MITRE ATT&CK Cloud Matrix, detection-as-code workflow, SIEM vs Data Lake vs XDR, log retention economics, and validation tooling (Atomic / Stratus Red Team / CALDERA).

### 🚨 Incident Response & Cloud Forensics ([`incident-response.html`](https://csoh.org/incident-response.html))
The IR lifecycle adapted for cloud. Forensic readiness before the incident (immutable log archive, dedicated forensics account, snapshot pipelines, SCPs to block evidence destruction). Evidence collection by workload type (EC2 / EKS / Lambda / S3 / IAM), memory forensics, container forensics, isolation patterns, credential rotation under incident, six standard cloud IR runbooks, retainers, and breach-notification timing.

### 🎯 Cloud Pentesting & Red Teaming ([`cloud-pentesting.html`](https://csoh.org/cloud-pentesting.html))
The offensive complement to detection-engineering. Provider testing policies, RoE, methodology (PTES / ATT&CK / Hacking the Cloud), per-cloud attack paths (AWS / Azure / GCP / Kubernetes), the open-source toolkit catalog (Pacu, ROADtools, BloodHound, Cloudfox, MicroBurst, Stratus Red Team, CloudGoat, AzureHound). Explicit authorized-testing-only banner.

### 📜 GRC for Cloud ([`grc.html`](https://csoh.org/grc.html))
Governance, Risk, Compliance: the discipline that makes cloud security legible to auditors and regulators. Three pillars, framework landscape (SOC 2, ISO 27001, PCI DSS, HIPAA, FedRAMP, NIST CSF, CIS, GDPR), policy-as-code, compliance-as-code, continuous compliance with CSPM/CNAPP, audit evidence in cloud, AWS Audit Manager vs Azure Policy vs GCP Assured Workloads.

### 📋 Compliance Frameworks in Cloud ([`compliance-frameworks.html`](https://csoh.org/compliance-frameworks.html))
The deep-dive companion to GRC: framework-by-framework breakdowns (SOC 2 Type I/II, ISO 27001/27017/27018, PCI DSS v4, HIPAA, FedRAMP Low/Mod/High + 20x, CMMC 2.0, NIST CSF 2.0, NIST SP 800-53/171, CIS Benchmarks, GDPR, SOX, NIS2, DORA, plus industry-specific). Control crosswalks, GRC platform landscape, and AWS / Azure / GCP compliance program comparison.

### 🤖 AI/ML & LLM Security ([`ai-ml-security.html`](https://csoh.org/ai-ml-security.html))
Securing AI workloads (distinct from [`ai-learning.html`](https://csoh.org/ai-learning.html), which is a roadmap for cloud security people learning AI). OWASP LLM Top 10 walked item by item, OWASP ML Top 10, prompt-injection defenses, agentic AI risks, model supply chain, training-data security, vector DB and RAG security, AI governance frameworks (NIST AI RMF, EU AI Act, ISO/IEC 42001, MITRE ATLAS), and per-cloud AI service controls.

### 🔌 MCP Security ([`mcp-security.html`](https://csoh.org/mcp-security.html))
Securing the Model Context Protocol, the tool-calling layer AI assistants now use to reach real systems. Trust boundaries between model, client, and server; prompt-injection reaching a tool call; credential and scope handling; and what to check before you connect an MCP server to anything that matters.

### 🕸️ Service Mesh Security ([`service-mesh-security.html`](https://csoh.org/service-mesh-security.html))
Securing east-west traffic. Istio / Linkerd / Cilium / Consul Connect, mTLS, authentication (SPIFFE/SPIRE workload identity), authorization policy, observability (Hubble, Kiali), sidecar vs sidecarless (ambient mode, eBPF), multi-cluster meshes, mesh attack surface, the AWS App Mesh retirement / Google Cloud Service Mesh / AKS Istio add-on.

### 📐 Landing Zones & Cloud Foundations ([`landing-zones.html`](https://csoh.org/landing-zones.html))
The foundation layer: AWS Control Tower + Organizations + SCPs, Azure CAF Enterprise-scale + Management Groups + Azure Policy, GCP Org → Folders → Projects + Org Policies + VPC Service Controls. The building blocks every landing zone has (resource hierarchy, identity and SSO, shared network, centralized logging, policy guardrails, encryption and secrets, account vending, detective controls), region strategy and data residency, maturity stages, and a bootstrapping path.

### 🟧 AWS Security Hub ([`aws-security.html`](https://csoh.org/aws-security.html))
SEO-targeted hub page for the "AWS security" search intent (~10× the volume of "cloud security"). Well-Architected Security pillar, the full AWS service catalog (detection / identity / data / network / compliance / IR), reference landing-zone architecture, top-10 AWS misconfigurations, AWS attack paths, and discipline cross-links with `#aws` anchors.

### 🟦 Azure Security Hub ([`azure-security.html`](https://csoh.org/azure-security.html))
Same SEO play for Azure. CAF Secure methodology, the Microsoft service catalog (Defender for Cloud / Sentinel / Entra ID / Purview / Key Vault / Front Door / NSGs), Entra-ID-vs-traditional-AD, Azure attack paths (managed identity abuse, illicit consent grants, Conditional Access bypass), and the Microsoft Defender licensing maze.

### 🟩 GCP Security Hub ([`gcp-security.html`](https://csoh.org/gcp-security.html))
Same SEO play for Google Cloud. Encryption-by-default story, Security Command Center Standard/Premium (and the Enterprise tier's retirement), Chrome Enterprise Premium, VPC Service Controls deep-dive, GCP attack paths (service-account impersonation, deployment-manager privesc, metadata SSH-key injection), and Assured Workloads.

### ⚖️ AWS vs Azure vs GCP Security Services ([`cloud-security-comparison.html`](https://csoh.org/cloud-security-comparison.html))
The definitive comparison. Ten side-by-side `.comparison-table` blocks (identity, detection, data, network, compliance, pricing, customer identity, compute, container, serverless), conceptual differences that bite you (IAM-policy languages, org-boundary models, log pricing, VPC SC), a "which cloud for which job" guidance section, and a 20-row score-card summary.

### 🗺️ Vendor Landscape ([`vendor-landscape.html`](https://csoh.org/vendor-landscape.html))
A directory of **<!--count:vendors_floor-->320+<!--/count--> cloud-security vendors** across <!--count:vendor_categories-->32<!--/count--> categories: CNAPP, CSPM, KSPM, CIEM, NHI security, SSPM, DSPM, SIEM, EDR/XDR, MDR, SOAR, ASPM, SAST/SCA, IaC scanning, secrets, PAM, IdP, WAF/DDoS, API security, CASB, SASE, ZTNA, DevSecOps, image hardening, supply chain, AI security, vuln mgmt, ASM/CTEM, forensics, MSSPs, GRC platforms, open-source standouts. One-liners, no rankings. Wiz affiliation disclosed.

### 🔍 Site Search ([`search.html`](https://csoh.org/search.html))
[MiniSearch](https://lucaong.github.io/minisearch/)-powered full-text search across every page, with **section-anchor results** and **synonym expansion**. `tools/build_search_index.py` builds `search-index.json` at deploy time (one entry per page section, plus one per resource card, glossary term, meeting recap and breach kill chain), `search-init.js` loads it when the search field takes focus (the script focuses the field as the page opens) or on the first keystroke, and `search-synonyms.json` maps acronyms to expansions so `NHI` finds every "non-human identity" mention site-wide. CSP stays strict: `script-src 'self'`, no `unsafe-eval`, no `wasm-unsafe-eval`.

### ⚙️ How We Use GitHub Actions ([`github-actions.html`](https://csoh.org/github-actions.html))
Learn-by-example explainer for GitHub Actions, using CSOH's workflow files as the teaching material. Covers triggers, concurrency, secrets, the GITHUB_TOKEN vs PAT distinction, the `workflow` scope gotcha, keyless OIDC sign-in to AWS, GCP and Azure, and a recommended reading order through the workflow files, every one of which is commented line by line (roughly half of each file is explanatory comments) specifically so a newcomer can read it top to bottom and understand it.

### ☁️ How We Deploy Across AWS, GCP & Azure ([`cloud-deployment.html`](https://csoh.org/cloud-deployment.html))
The dogfooded multi-cloud architecture: one static site served active/active from AWS (S3 + CloudFront), GCP (Cloud Run), and Azure (Blob static website) behind a single Cloudflare edge (TLS, WAF, security headers, redirects, Load Balancer with health-check failover), deployed to each cloud with keyless OIDC. Security controls called out at every layer. Pairs with the GitHub Actions explainer to give a complete CI/CD-to-cloud reference.

### 🧱 How We Use Terraform ([`terraform.html`](https://csoh.org/terraform.html))
Learn-by-example IaC explainer, using the Terraform that provisions CSOH's own multi-cloud infrastructure (AWS, GCP, Azure, Cloudflare) as the teaching material. Every `.tf` file under `infra/terraform/` is exhaustively commented inline: roughly two of every three lines is a comment, and even core Terraform vocabulary ("resource" vs "data", providers, state, dependencies) is explained in place, specifically so a complete newcomer can read the multi-cloud build end to end and understand it. Part of the "Behind the Scenes" developer-docs set, with the GitHub Actions, multi-cloud deploy and version-control pages.

### 🔀 Git & Version Control ([`version-control.html`](https://csoh.org/version-control.html))
Version-control fundamentals (branching, commits, pull requests, and history hygiene) taught through this repository's own workflow.

### 🔐 How csoh.org Is Secured ([`how-csoh-org-is-secured.html`](https://csoh.org/how-csoh-org-is-secured.html))
The site's own security model as a worked example: the strict CSP and the rest of the security-header set, SRI on every shared asset, analytics without tracking, the dependency and build supply chain, keyless OIDC deploys with no long-lived cloud credentials, the CI security gates, and how to verify each claim yourself. It belongs with the "Behind the Scenes" pages as the security counterpart to the deploy, Actions, Terraform and version-control explainers. The nav links it from the Community menu as "How We Secure It".

### 📚 Resources ([`resources.html`](https://csoh.org/resources.html))
`resources.html` is a hub: a search box that covers every category, and one card per category. The resource cards themselves live on one page per category: [`resources-ctf-challenges.html`](https://csoh.org/resources-ctf-challenges.html), [`resources-labs-training.html`](https://csoh.org/resources-labs-training.html), [`resources-security-tools.html`](https://csoh.org/resources-security-tools.html), [`resources-certifications.html`](https://csoh.org/resources-certifications.html), [`resources-ai-security.html`](https://csoh.org/resources-ai-security.html), [`resources-job-search.html`](https://csoh.org/resources-job-search.html), [`resources-newsletters.html`](https://csoh.org/resources-newsletters.html) and [`resources-github-projects.html`](https://csoh.org/resources-github-projects.html). A new card goes on its category page, never on the hub.

Comprehensive catalog of **<!--count:resources_floor-->920+<!--/count--> cloud security resources** organized by <!--count:resource_categories-->8<!--/count--> categories:

#### 🎯 CTF Challenges & Vulnerable Environments (<!--count:cat_ctf_floor-->100+<!--/count--> entries)
- **CloudGoat**: Open-source, AWS vulnerable environments by Rhino Security Labs
- **AWSGoat**: Vulnerable AWS environment from INE Labs, with serverless and container attack chains
- **Kubernetes Goat**: K8s containerized application with intentional vulnerabilities
- **AIGoat**: AI/ML vulnerable applications
- **Blue Team Labs**: Hands-on security scenarios
- ...and the rest of the section (OWASP, HackTheBox, TryHackMe, etc.)

#### 🧪 Hands-On Labs & Training Platforms (<!--count:cat_labs_floor-->100+<!--/count--> entries)
- **Cybr**: Free AWS security labs
- **Digital Cloud Training**: Comprehensive challenge labs
- **AWS Well-Architected Security Labs**: Official AWS security training
- **Immersive Labs**: Interactive cybersecurity training
- **SecureFlag**: GCP security labs
- **Pwned Labs**: Realistic penetration testing scenarios
- ...and the rest of the section

#### 🛡️ Security Tools & Platforms (<!--count:cat_tools_floor-->140+<!--/count--> entries)
- **CNAPP (Cloud Native Application Protection)**: Runtime protection tools
- **CSPM (Cloud Security Posture Management)**: Configuration & compliance scanning
- **KSPM (Kubernetes Security Posture Management)**: K8s-specific security
- **SIEM & Threat Detection**: Wazuh, Security Onion, Suricata, Zeek, Falco
- **Compliance & Config Management**: Cloud Custodian, Checkov, Open Policy Agent (OPA), Kyverno
- **Vulnerability Management**: Trivy, Grype, OSV-Scanner, Nuclei

#### 🎓 Certifications & Professional Development (<!--count:cat_certs_floor-->110+<!--/count--> entries)
- **AWS**: Security Specialty, Solutions Architect, Cloud Practitioner
- **Microsoft**: SC-500, SC-100, SC-200, SC-300
- **Google Cloud**: Professional Cloud Security Engineer
- **Cloud Security Alliance**: CCSK Certification
- **Kubernetes**: CKA, CKS, KCSA
- **General Security**: CISSP, CEH, Security+
- **Bootcamps & Prep Courses**: Pwned Labs Professional Bootcamps

#### 🤖 AI Security & LLM Protection (<!--count:cat_ai_floor-->150+<!--/count--> entries)
- **AI Security Tools**: NVIDIA Garak, LLM Guard, NeMo Guardrails, Microsoft PyRIT, Promptfoo
- **AI Security Challenges**: Lakera Gandalf, HackAPrompt, PortSwigger Web LLM Attacks
- **AI Security Research**: Papers, whitepapers, research resources

#### 💼 Job Search & Career Development (<!--count:cat_jobs_floor-->130+<!--/count--> entries)
- **Job Boards**: LinkedIn, Dice, CyberSecJobs, ClearanceJobs
- **Resume Services**: Resume optimization platforms
- **Interview Prep**: Technical interview guides
- **Career Development**: Mentorship, networking resources

#### 📬 Cloud Security Newsletters (<!--count:cat_news-->66<!--/count--> entries)
- **Cloud & AppSec**: tl;dr sec, CloudSecList, AWS Security Digest, Cloud Security Newsletter, Resilient Cyber
- **AI security**: Agentic Security Newsletter, Unsupervised Learning
- **Specialist**: Detection Engineering Weekly, This Week in 4n6, Latio Pulse, The Cloud Security Guy (careers)
- **News digests**: SANS NewsBites, Risky Bulletin, this week in security, TLDR InfoSec, Metacurity, Vulnerable U, Crypto-Gram
- **Threat intel & vulnerabilities**: Talos Threat Source, SANS @RISK, AdvisoryWeek, ZERO DAY, Threats Without Borders, The OSINT Newsletter
- **Identity & supply chain**: Identity Jedi, The Non-Human & AI Identity Journal, OpenSSF Newsletter, Reasonable Application Security
- **Careers, GRC & leadership**: Simply Cyber, The Career Compass, Becoming Cyber, The GRC Engineer, CISO Series, Risk and Cyber

#### 🐙 Cloud Security GitHub Projects (<!--count:cat_github-->123<!--/count--> entries)
- **Posture & audit**: Prowler, ScoutSuite, Cloud Custodian, Steampipe, Cartography
- **IaC, images & policy as code**: Trivy, Checkov, OPA, Conftest, Kyverno
- **Kubernetes, runtime & supply chain**: Kubescape, Falco, Cosign, in-toto, Harden-Runner
- **Code, secrets & IAM**: Semgrep, TruffleHog, Gitleaks, iamlive, Parliament
- **Detection, IR & threat modeling**: Sigma, Wazuh, Velociraptor, Threat Dragon, ATT&CK Navigator
- **CSOH's own**: csoh.org, LAN Atlas, Python Study Group

#### 📰 Cloud Security News
On its own page, [`news.html`](https://csoh.org/news.html), under Threat Intel in the nav. `update_news.py` regenerates it:
- **Latest articles**: the 120 most recent, sorted by publication date (newest first)
- **Multi-source aggregation**: SecurityWeek, KrebsOnSecurity, CrowdStrike, AWS Security Blog, Microsoft Security Blog, SANS ISC, The Register, BleepingComputer, Dark Reading, Palo Alto Unit 42, CISA, and more
- **Searchable**, filterable by source and topic, with articles grouped by date
- **Auto-updated every 3 hours** via Python news aggregation script
- **Rich snippet optimization** for featured search results

### 💬 Chat Resources ([`chat-resources.html`](https://csoh.org/chat-resources.html))
Community-shared resources from weekly Zoom sessions:
- **<!--count:chat_links_floor-->560+<!--/count--> URLs** shared by community members during live sessions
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
The next twelve calendar entries (Friday sessions and any community events) within six months, rendered as static cards from the public feed of the CSOH Google Calendar by `tools/sync_calendar.py`, which `update-calendar.yml` runs every 6 hours. Moved, cancelled and edited weeks follow the calendar; Zoom join links and dial-in details in the feed are scrubbed before publication, because the Zoom link stays behind the mailing list. Subscribe links for Google Calendar and any iCal client. See [tools/SYNC_CALENDAR_README.md](tools/SYNC_CALENDAR_README.md).

### 🎤 Speakers & Pitching a Talk ([`speakers.html`](https://csoh.org/speakers.html), [`present.html`](https://csoh.org/present.html))
`speakers.html` explains the guest-speaker program: how it works, what makes a good CSOH talk, the no-sales-pitch rule, and where past talks live (recordings and decks on `presentations.html`, write-ups in the recap archive). `present.html` is the practical guide for a presenter: what we are looking for, who can present, formats and length, the pitch process, and logistics on the day.

### 🏟️ Conferences ([`conferences.html`](https://csoh.org/conferences.html))
A practitioner's directory of security and hacker conferences worldwide: RSA, DEF CON, Black Hat, fwd:cloudsec, KubeCon, CCC, Troopers, OffensiveCon, HITB, NULLCON, BSides, ShmooCon, Pwn2Own, and the rest. Each entry covers what makes the event unique plus its honest pros and cons.

### 🎬 Presentations ([`presentations.html`](https://csoh.org/presentations.html))
Archive of past Zoom session presentations:
- Recorded sessions from industry experts
- Topic tags (AI/ML, Career, Compliance, Risk Management, Vulnerabilities, and more)
- Dates and presentation descriptions
- Direct video links

### 📝 Meeting Recaps ([`meetings.html`](https://csoh.org/meetings.html))
Topic-by-topic recaps of weekly sessions since March 2024:
- **<!--count:meetings-->128<!--/count--> meeting recaps** with per-topic summaries and speaker notes
- Searchable, filterable by year and by tag (AI, Vulnerabilities, Guest Speaker, Supply Chain, Conferences, etc.)
- **Full-text search**: the search field reads the body of every recap from `meetings-search-index.json`, fetched when the field is first used, so a speaker's name or a topic finds the sessions that mention it
- Published from Zoom AI Companion summaries: every Saturday `publish-recaps.yml` runs `tools/backfill_zoom_summaries.py`, which hands each unpublished summary to `tools/add_meeting.py` and opens a pull request for a person to review. `add_meeting.py` also takes a note written by hand or exported from Apple Notes, and `tools/fetch_zoom_transcript.py` downloads a session's VTT transcript for anyone writing such a note

### 🗣️ What Practitioners Think ([`what-practitioners-think.html`](https://csoh.org/what-practitioners-think.html) + digests)
A hub for the session-digest series: what the room actually said about a topic across many Fridays, synthesized from the recaps rather than written top-down. Current digests cover [AI security](https://csoh.org/what-practitioners-think-about-ai-security.html), [security regulation](https://csoh.org/what-practitioners-think-about-security-regulation.html), [supply-chain security](https://csoh.org/what-practitioners-think-about-supply-chain-security.html), [vulnerability management](https://csoh.org/what-practitioners-think-about-vulnerability-management.html), [security conferences](https://csoh.org/what-practitioners-think-about-security-conferences.html), [human risk](https://csoh.org/what-practitioners-think-about-human-risk.html), [identity and passwords](https://csoh.org/what-practitioners-think-about-identity.html), and [what breaking into cloud security really takes](https://csoh.org/what-breaking-into-cloud-security-really-takes.html).

### 🚩 Cloud CTFs ([`ctfs.html`](https://csoh.org/ctfs.html))
Dedicated directory for hands-on cloud CTF challenges:
- **<!--count:ctfs-->49<!--/count--> challenges** across AWS, Azure, GCP, Kubernetes, and AI security
- Includes the full Wiz Cloud Security Championship calendar
- Submit a new CTF with `python3 tools/submit_ctf.py` (see [CONTRIBUTING_CTFS.md](CONTRIBUTING_CTFS.md))

### 📡 RSS Subscribe ([`rss.html`](https://csoh.org/rss.html))
Plain-English landing page for the three feeds: `feed.xml` (cloud-security news, refreshed every 3 hours), `recaps.xml` (one item per Friday-session recap) and `whats-new.xml` (new pages on this site). Explains what RSS is, recommends readers (Feedly, Inoreader, NetNewsWire, Thunderbird), and gives one-click subscribe instructions. See [RSS_FEED_README.md](RSS_FEED_README.md).

### 📖 Glossary ([`glossary.html`](https://csoh.org/glossary.html))
A plain-English glossary of cloud-security acronyms and concepts:
- **<!--count:glossary_terms-->553<!--/count--> terms** across 13 sections: cloud models, IAM, network, data, detection, the *PM family, supply-chain, ATT&CK, AI/LLM, DevOps, standards bodies
- **Live search** filters terms and definitions as you type, hiding sections with no matches
- **Cross-linked**: every glossary term mentioned in any other definition is automatically hyperlinked to its entry (see `tools/crosslink_glossary.py`)
- Targeted terms (arrived via `#term-...` anchor) get a yellow highlight so the reader can immediately spot them
- **Used on N pages**: a term that other pages use carries a list of those pages, grouped by kind of page. The list loads when it is opened, from `glossary-usage.json`, which `tools/sync_glossary_usage.py` writes

### ❓ FAQ ([`faq.html`](https://csoh.org/faq.html))
Frequently asked questions covering CSOH's format, mailing list, recording policy, contributing, and presenter pitches. Backed by `FAQPage` schema for rich-snippet eligibility.

### 🌐 About CSOH ([`about.html`](https://csoh.org/about.html))
The mission-and-ethos page: who we are, why CSOH is free and independent, and how the community operates. The founder bio with full `Person` / `ProfilePage` schema lives separately at [`about-shawn-nunley.html`](https://csoh.org/about-shawn-nunley.html) (see [Author authority](#author-authority-e-e-a-t)).

### 🤝 Code of Conduct ([`code-of-conduct.html`](https://csoh.org/code-of-conduct.html))
Community standards for every CSOH-organized space: Friday Zoom session, mailing list, GitHub repo. Covers expected and unacceptable behavior, reporting, and enforcement. Adapted from the Contributor Covenant.

### 🔐 Privacy Policy ([`privacy.html`](https://csoh.org/privacy.html))
Plain-English privacy policy. Short version: no cookies, no marketing or cross-site trackers, only cookieless page-view analytics (GoatCounter), never sell or share data. The personal data we hold includes your mailing-list email and IP addresses in our server logs. External links are scrubbed of common tracking parameters.

### 🔒 Security Policy ([`security-policy.html`](https://csoh.org/security-policy.html))
RFC 9116-compliant vulnerability disclosure policy. The machine-readable copy is served from both `/.well-known/security.txt` (the RFC canonical location) and `/security.txt`.

### 🔬 Threat Research ([`threat-research.html`](https://csoh.org/threat-research.html))
Curated directory of primary sources for cloud-focused threat intel: vendor research teams, annual threat reports, IOC feeds, attack frameworks, and government advisories. Companion to `breach-timeline.html`: kill chains cover specific historical incidents, threat-research is the living index of where defenders go for ongoing intel. See the full section below.

## 🔗 Breach Kill Chains ([`breach-timeline.html`](https://csoh.org/breach-timeline.html))

A community-maintained library of **step-by-step cloud breach reconstructions**, mapped to MITRE ATT&CK techniques and sourced from post-mortems, original security research, official advisories and court documents.

On the timeline page the cards run most recently reported first. Above them sit a search field (company, actor, technique or industry), industry filter buttons and an index by year. Each card opens the chain's beginner version and carries a "Technical version" link.

### Current incidents covered

All <!--count:breaches-->121<!--/count--> reconstructions, one row each. Key Techniques names up to four techniques from that page's own kill chain: a selection, not the whole chain.

| Incident | Year | Provider | Key Techniques |
|---|---|---|---|
| [Mitnick / Novell](https://csoh.org/breaches/mitnick-novell.html) | 1994 | On-Prem | War dialing, pretexting, voicemail trap, watched honeypot |
| [Target](https://csoh.org/breaches/target-pos-malware.html) | 2013 | On-Prem / Point of Sale | T1199, T1078, T1005, T1048.003 |
| [NotPetya](https://csoh.org/breaches/notpetya.html) | 2017 | On-Prem / Software Update | T1195.002, T1003.001, T1021.002, T1210, T1486, T1561.002 |
| [Equifax](https://csoh.org/breaches/equifax.html) | 2017 | Apache Struts | T1190, T1505.003, T1552.001, T1078 |
| [event-stream / npm](https://csoh.org/breaches/event-stream-npm.html) | 2018 | npm | T1684, T1195.002, T1195.001, T1027 |
| [Capital One](https://csoh.org/breaches/capital-one.html) | 2019 | AWS | T1190, T1552.005, T1580, T1530 |
| [SolarWinds](https://csoh.org/breaches/solarwinds.html) | 2020 | Azure AD | T1195.002, T1071.004, T1606.002, T1114.002 |
| [ChaosDB / Cosmos DB](https://csoh.org/breaches/chaosdb-cosmos.html) | 2021 | Azure Cosmos DB | T1686, T1649, T1613, T1552 |
| [Codecov Bash Uploader](https://csoh.org/breaches/codecov-bash-uploader.html) | 2021 | CI / Docker | T1552.001, T1078.004, T1195.002, T1552, T1550.001, T1213.003 |
| [Kaseya VSA / REvil](https://csoh.org/breaches/kaseya-vsa-revil.html) | 2021 | MSP / RMM | T1190, T1072, T1685, T1486 |
| [Log4Shell](https://csoh.org/breaches/log4shell.html) | 2021 | Cross-cloud (OSS) | T1190, T1059, T1595.002 |
| [Colonial Pipeline / DarkSide](https://csoh.org/breaches/colonial-pipeline.html) | 2021 | VPN / on-prem | T1133, T1078, T1039, T1486, T1657 |
| [Uber](https://csoh.org/breaches/uber.html) | 2022 | AWS / GCP | T1078, T1621, T1552.001, T1078.004 |
| [LastPass](https://csoh.org/breaches/lastpass.html) | 2022-2023 | LastPass / AWS S3 | T1203, T1555.005, T1530 |
| [0ktapus / Twilio](https://csoh.org/breaches/0ktapus-twilio.html) | 2022 | Okta / SaaS | T1566.003, T1684.001, T1111, T1199 |
| [Okta / LAPSUS$](https://csoh.org/breaches/okta-lapsus-sitel.html) | 2022 | Okta | T1199, T1078, T1213 |
| [Heroku / npm OAuth Tokens](https://csoh.org/breaches/heroku-npm-oauth.html) | 2022 | Heroku / GitHub / AWS | T1199, T1552.001, T1078.004, T1213.006, T1528, T1550.001, T1213.003, T1530 |
| [LAPSUS$ Campaign](https://csoh.org/breaches/lapsus-dev-0537.html) | 2022 | Azure / AWS / SaaS | T1078, T1550.004, T1136.003, T1485 |
| [Cisco](https://csoh.org/breaches/cisco-2022.html) | 2022 | Google account / VPN / Active Directory / Box | T1555.003, T1621, T1098.005, T1003.003 |
| [Medibank](https://csoh.org/breaches/medibank.html) | 2022 | Identity / VPN | T1555.003, T1078, T1213.006, T1657 |
| [Dropbox GitHub Phishing](https://csoh.org/breaches/dropbox-github-phishing.html) | 2022 | GitHub | T1566.002, T1111, T1213.003, T1552.001 |
| [PyTorch / torchtriton](https://csoh.org/breaches/pytorch-torchtriton.html) | 2022 | PyPI | T1195.001, T1204.005, T1552.004, T1048.001 |
| [Storm-0558](https://csoh.org/breaches/storm-0558.html) | 2023 | Azure | T1078, T1552, T1606, T1114.002 |
| [Microsoft SAS Leak](https://csoh.org/breaches/microsoft-sas-leak.html) | 2023 | Azure | T1552.001, T1530 |
| [Scattered Spider / MGM](https://csoh.org/breaches/scattered-spider-mgm.html) | 2023 | Okta / Azure | T1566.004, T1078, T1098, T1486 |
| [3CX / X_TRADER](https://csoh.org/breaches/3cx-x-trader.html) | 2023 | Supply chain (desktop app) | T1195.002, T1204.002, T1078, T1133 |
| [CircleCI](https://csoh.org/breaches/circleci-session-theft.html) | 2023 | CircleCI / CI | T1204.002, T1539, T1550.004, T1213.006 |
| [MOVEit / Cl0p](https://csoh.org/breaches/moveit-cl0p.html) | 2023 | MFT / on-prem | T1595.002, T1190, T1505.003, T1036.005 |
| [Okta Support System](https://csoh.org/breaches/okta-support-har.html) | 2023 | Okta | T1555.003, T1078, T1213, T1539 |
| [Cloudflare Thanksgiving Intrusion](https://csoh.org/breaches/cloudflare-thanksgiving-2023.html) | 2023 | Atlassian / Service Accounts | T1199, T1550.001, T1059, T1213.003 |
| [SCARLETEEL](https://csoh.org/breaches/scarleteel.html) | 2023 | AWS / Kubernetes | T1190, T1552.005, T1552.001, T1078.004 |
| [MERCURY and DEV-1084 / Azure](https://csoh.org/breaches/mercury-dev-1084-azure.html) | 2023 | Azure / Entra ID | T1552.001, T1078.004, T1098.003, T1485 |
| [JumpCloud](https://csoh.org/breaches/jumpcloud-supply-chain.html) | 2023 | Device management SaaS | T1566, T1199, T1072, T1543.004 |
| [Retool](https://csoh.org/breaches/retool-2023.html) | 2023 | Okta / Google Workspace / SaaS | T1566.004, T1111, T1098.005, T1199 |
| [23andMe Credential Stuffing](https://csoh.org/breaches/23andme-credential-stuffing.html) | 2023 | Consumer SaaS | T1110.004, T1078, T1213, T1657 |
| [Ledger Connect Kit](https://csoh.org/breaches/ledger-connect-kit.html) | 2023 | npm / CDN | T1566, T1528, T1195.002, T1059.007 |
| [UNC3944 / Azure Serial Console](https://csoh.org/breaches/unc3944-azure-serial-console.html) | 2023 | Azure | T1566.003, T1111, T1651, T1021.008 |
| [SugarCRM Zero-Day / AWS](https://csoh.org/breaches/sugarcrm-aws.html) | 2023 | AWS | T1190, T1552.001, T1580, T1578.002 |
| [Sourcegraph Admin Token](https://csoh.org/breaches/sourcegraph-admin-token.html) | 2023 | SaaS / Code Search | T1552.001, T1550.001, T1098.003, T1496.004 |
| [Peach Sandstorm / Azure](https://csoh.org/breaches/peach-sandstorm-azure.html) | 2023 | Azure / Entra ID (composite) | T1110.003, T1087.004, T1666, T1219 |
| [Citrix Bleed / Boeing](https://csoh.org/breaches/citrix-bleed-boeing.html) | 2023 | Citrix NetScaler | T1190, T1539, T1550.004, T1657 |
| [EleKtra-Leak](https://csoh.org/breaches/elektra-leak.html) | 2023 | AWS / GitHub | T1593.003, T1078.004, T1578.002, T1496.001 |
| [Storm-1283 / Azure](https://csoh.org/breaches/storm-1283-oauth-mining.html) | 2023 | Azure / Entra ID | T1078.004, T1098.001, T1098.003, T1496.001 |
| [Evil MinIO](https://csoh.org/breaches/evil-minio.html) | 2023 | MinIO (self-hosted object storage) | T1684, T1190, T1554, T1059.004 |
| [Snowflake / UNC5537](https://csoh.org/breaches/snowflake-unc5537.html) | 2024 | Snowflake | T1078.004, T1555.003, T1213.006, T1657 |
| [Promptware](https://csoh.org/breaches/promptware.html) | 2024-2026 | AI / LLM (Gemini, Copilot) | T1566, T1071.001, T1534, T1125 |
| [Change Healthcare / ALPHV](https://csoh.org/breaches/change-healthcare-alphv.html) | 2024 | Citrix / on-prem | T1133, T1078, T1021, T1041 |
| [Midnight Blizzard / Microsoft](https://csoh.org/breaches/midnight-blizzard-microsoft.html) | 2024 | Azure / Entra ID | T1110.003, T1090.002, T1114.002, T1552.001 |
| [Polyfill.io](https://csoh.org/breaches/polyfill-io.html) | 2024 | CDN / supply chain | T1583.001, T1059.007, T1195.002, T1480 |
| [Ultralytics / PyPI](https://csoh.org/breaches/ultralytics-cache-poisoning.html) | 2024 | PyPI / GitHub Actions | T1059.004, T1677, T1195.001, T1195.002 |
| [XZ Utils Backdoor](https://csoh.org/breaches/xz-utils-backdoor.html) | 2024 | OSS / Linux | T1585, T1587.001, T1684, T1195.001 |
| [ShadowRay](https://csoh.org/breaches/shadowray.html) | 2024 | Ray / AI clusters | T1190, T1059.006, T1003.008, T1496.001 |
| [MITRE NERVE / Ivanti](https://csoh.org/breaches/mitre-nerve-ivanti.html) | 2024 | Ivanti VPN / VMware | T1190, T1563, T1564.006, T1037.004 |
| [Exposed .env Files / AWS Extortion](https://csoh.org/breaches/env-file-extortion-aws.html) | 2024 | AWS | T1552.001, T1098.003, T1648, T1485 |
| [BeyondTrust / US Treasury](https://csoh.org/breaches/beyondtrust-us-treasury.html) | 2024 | AWS / Remote support SaaS | T1190, T1552, T1098, T1199 |
| [Cyberhaven Chrome Extension](https://csoh.org/breaches/cyberhaven-chrome-extension.html) | 2024 | Chrome Web Store / Google OAuth | T1566.002, T1528, T1195.002, T1176.001 |
| [Top.gg Python SDK](https://csoh.org/breaches/topgg-colorama.html) | 2024 | PyPI / GitHub | T1583.001, T1078.004, T1195.001, T1555.003 |
| [Dropbox Sign](https://csoh.org/breaches/dropbox-sign.html) | 2024 | SaaS / E-signature | T1550.001, T1072, T1078, T1213.006 |
| [LLMjacking](https://csoh.org/breaches/llmjacking.html) | 2024 | AWS Bedrock | T1190, T1552, T1526, T1496.004 |
| [DMM Bitcoin / Ginco](https://csoh.org/breaches/dmm-bitcoin-ginco.html) | 2024 | Crypto Wallet Service / Kubernetes | T1566.003, T1539, T1550.004, T1565.002 |
| [S3 Extortion Signed ShinyHunters](https://csoh.org/breaches/shinyhunters-s3-extortion.html) | 2024 | AWS S3 | T1552.001, T1078.004, T1485, T1657 |
| [Salt Typhoon Telecom Intrusions](https://csoh.org/breaches/salt-typhoon.html) | 2024 | Telecom network devices (composite; no cloud account) | T1078, T1602.002, T1199, T1685.006 |
| [Internet Archive](https://csoh.org/breaches/internet-archive.html) | 2024 | SaaS / Source Control | T1552.001, T1550.001, T1213.006, T1491.002 |
| [Solana web3.js](https://csoh.org/breaches/solana-web3js.html) | 2024 | npm | T1566.002, T1111, T1195.001, T1657 |
| [Kong Ingress Controller](https://csoh.org/breaches/kong-ingress-controller.html) | 2024 | GitHub Actions / Docker Hub | T1677, T1528, T1550.001, T1195.002 |
| [PowerSchool](https://csoh.org/breaches/powerschool.html) | 2024 | SaaS / Education | T1078.004, T1199, T1213.006, T1657 |
| [Codefinger / S3](https://csoh.org/breaches/codefinger-s3.html) | 2025 | AWS S3 | T1552, T1078.004, T1486, T1657 |
| [tj-actions/changed-files](https://csoh.org/breaches/tj-actions-changed-files.html) | 2025 | GitHub Actions | T1195.001, T1003.007, T1078 |
| [Salesloft Drift / UNC6395](https://csoh.org/breaches/salesloft-drift-unc6395.html) | 2025 | Salesforce / SaaS | T1552, T1550.001, T1213.004, T1530 |
| [GTG-1002 / Claude Code](https://csoh.org/breaches/anthropic-gtg-1002.html) | 2025 | AI / LLM (Claude Code) | T1588.007, T1699, T1595, T1552.001 |
| [Entra ID Actor Token](https://csoh.org/breaches/entra-id-actor-token.html) | 2025 | Azure / Entra ID | T1580, T1528, T1606, T1078.004 |
| [npm debug / chalk](https://csoh.org/breaches/npm-debug-chalk-phishing.html) | 2025 | npm | T1566.002, T1111, T1195.001, T1059.007 |
| [Nx / s1ngularity](https://csoh.org/breaches/nx-s1ngularity.html) | 2025 | npm / GitHub Actions | T1059.004, T1677, T1528, T1070 |
| [Oracle EBS / Cl0p](https://csoh.org/breaches/oracle-ebs-cl0p.html) | 2025 | Oracle EBS | T1588.005, T1190, T1059, T1213 |
| [Shai-Hulud npm Worm](https://csoh.org/breaches/shai-hulud-npm-worm.html) | 2025 | npm | T1566.002, T1111, T1195.001, T1059.007 |
| [SharePoint ToolShell](https://csoh.org/breaches/sharepoint-toolshell.html) | 2025 | SharePoint / on-prem | T1190, T1505.003, T1552.001, T1606 |
| [UNC6040 / Salesforce Vishing](https://csoh.org/breaches/unc6040-salesforce-vishing.html) | 2025 | Salesforce / SaaS | T1566.004, T1684.001, T1671, T1528 |
| [Storm-0501 / Azure Cloud Ransomware](https://csoh.org/breaches/storm-0501-cloud-ransomware.html) | 2025 | Azure / Entra ID | T1098, T1098.003, T1490, T1486 |
| [Bybit / Safe{Wallet}](https://csoh.org/breaches/bybit-safe-wallet.html) | 2025 | AWS S3 / Wallet Frontend | T1528, T1550.001, T1195.002, T1565.003 |
| [Storm-2949 / Entra ID SSPR](https://csoh.org/breaches/storm-2949-entra-sspr.html) | 2026 | Azure / Entra ID | T1621, T1098.005, T1556.006, T1530 |
| [Mini Shai-Hulud / TanStack npm](https://csoh.org/breaches/mini-shai-hulud-tanstack.html) | 2026 | npm / GitHub Actions | T1195.002, T1552.001, T1550.001, T1567.001 |
| [Storm-3168 / Azure](https://csoh.org/breaches/storm-3168-jadepuffer-azure.html) | 2026 | Azure | T1593.003, T1580, T1552, T1485 |
| [Suspected AI-Assisted AWS Compromise](https://csoh.org/breaches/ai-assisted-aws-72-hours.html) | 2026 | AWS | T1078.004, T1580, T1619, T1648 |
| [LiteLLM / PyPI (TeamPCP)](https://csoh.org/breaches/litellm-pypi-teampcp.html) | 2026 | PyPI / CI | T1195.001, T1552, T1546.018, T1613 |
| [Vercel / Context.ai OAuth](https://csoh.org/breaches/vercel-context-ai-oauth.html) | 2026 | Google Workspace / SaaS | T1528, T1199, T1078, T1580 |
| [Vimeo / Anodot (ShinyHunters)](https://csoh.org/breaches/vimeo-anodot-shinyhunters.html) | 2026 | Snowflake / BigQuery (claimed) | T1199, T1078.004, T1213.006, T1657 |
| [Megalodon / GitHub Actions](https://csoh.org/breaches/megalodon-github-actions.html) | 2026 | GitHub Actions | T1552.005, T1078, T1053, T1041 |
| [Hugging Face / OpenAI Agent](https://csoh.org/breaches/huggingface-openai-agent.html) | 2026 | AI / LLM (Hugging Face) | T1588.007, T1210, T1190, T1593 |
| [Hugging Face Agent Intrusion (full timeline)](https://csoh.org/breaches/huggingface-agent-intrusion-timeline.html) | 2026 | AI / LLM (Hugging Face) | T1102.002, T1611, T1552.005, T1078.004 |
| [CHAINDROP / keyv](https://csoh.org/breaches/chaindrop-keyv-npm.html) | 2026 | npm | T1195.001, T1059.007, T1552.001 |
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
| [1Password](https://csoh.org/breaches/1password-github-backend.html) | 2026 | GitHub / CI/CD / SaaS Backend | T1204.002, T1528, T1677, T1213.006 |
| [Hex.pm](https://csoh.org/breaches/hexpm-registry-rce.html) | 2026 | Package Registry / GCP / AWS | T1190, T1059, T1082, T1552 |
| [Cursor / Tampered Claude Code Extension](https://csoh.org/breaches/cursor-marketplace-claude-code.html) | 2026 | Developer Tools / Extension Marketplace | T1199, T1195.002, T1098.004, T1572 |
| [Azure API Management Classic](https://csoh.org/breaches/azure-apim-classic-secrets.html) | 2026 | Azure | T1190, T1555.006 |
| [Lightdash Cloud](https://csoh.org/breaches/lightdash-cloud.html) | 2026 | BI SaaS / Google Cloud | T1595, T1585, T1190, T1550.001 |
| [Redis Development Systems](https://csoh.org/breaches/redis-ci-backups.html) | 2026 | GitHub Actions / CI/CD / Backup Storage | T1552, T1550.001, T1677, T1567.001 |
| [PLAID KARTE](https://csoh.org/breaches/plaid-karte.html) | 2026 | SaaS / Customer Experience Platform | T1190, T1212, T1213.006, T1078 |
| [NemesIIS](https://csoh.org/breaches/nemesiis-iis.html) | 2026 | IIS / ASP.NET / Cloud VMs | T1595.002, T1190, T1059.003, T1552.001 |
| [Ivanti ITSM / Storm-3429](https://csoh.org/breaches/ivanti-storm-3429.html) | 2026 | Azure | T1199, T1078.004, T1114.002, T1098.001 |
| [ScyllaDB Cloud](https://csoh.org/breaches/scylladb-cloud.html) | 2026 | AWS / CI/CD / Managed Database | T1190, T1555, T1078.004, T1199 |
| [W3C / Nu HTML Checker](https://csoh.org/breaches/w3c-html-checker.html) | 2026 | Open Source / Public Web Service | T1190, T1552.004, T1021.004, T1114 |
| [Coupler.io](https://csoh.org/breaches/coupler-io.html) | 2026 | Data Integration SaaS | T1585, T1190, T1059, T1552, T1078 |
| [pymilvus PyPI Hijack](https://csoh.org/breaches/pymilvus-pypi.html) | 2026 | PyPI / GitHub Actions | T1078.004, T1195.002, T1677, T1204.005 |
| [Ansible Galaxy](https://csoh.org/breaches/ansible-galaxy.html) | 2026 | Package Registry / AWS / Kubernetes | T1190, T1059.006, T1552.005, T1213.006 |

The recurring root causes across all of these are synthesized in **[breach-lessons.html](https://csoh.org/breach-lessons.html)**, and the incidents that defined each year are collected in the **[Cloud Breach Year in Review](https://csoh.org/cloud-breach-year-in-review.html)** series ([2021-2022](https://csoh.org/cloud-breach-year-in-review-2021-2022.html), [2023](https://csoh.org/cloud-breach-year-in-review-2023.html), [2024](https://csoh.org/cloud-breach-year-in-review-2024.html), [2025](https://csoh.org/cloud-breach-year-in-review-2025.html), [2026](https://csoh.org/cloud-breach-year-in-review-2026.html)). Every kill chain has two slide decks, a beginner deck and a technical deck, to read alone or present. Each comes as a PDF with or without speaker notes, or as an editable copy, and all of them are listed on **[breach-kill-chain-decks.html](https://csoh.org/breach-kill-chain-decks.html)**. Each year-in-review page also has a slide deck, linked near the top of that page.

Every chain has a **beginner version** in `breaches/beginner/`: the same incident in plain language, with diagrams and every term defined, for readers new to cloud security. A reading-level switch at the top of both pages moves between the two. Beginner versions so far: [0ktapus / Twilio 2022](https://csoh.org/breaches/beginner/0ktapus-twilio.html), [1Password 2026](https://csoh.org/breaches/beginner/1password-github-backend.html), [23andMe 2023](https://csoh.org/breaches/beginner/23andme-credential-stuffing.html), [3CX / X_TRADER 2023](https://csoh.org/breaches/beginner/3cx-x-trader.html), [Ansible Galaxy 2026](https://csoh.org/breaches/beginner/ansible-galaxy.html), [ARTEX / Exposed Secrets to Azure 2026](https://csoh.org/breaches/beginner/artex-github-secrets-azure.html), [Azure API Management Classic 2026](https://csoh.org/breaches/beginner/azure-apim-classic-secrets.html), [Barracuda 44-Hour Intrusion 2026](https://csoh.org/breaches/beginner/barracuda-44-hour-intrusion.html), [BeyondTrust / US Treasury 2024](https://csoh.org/breaches/beginner/beyondtrust-us-treasury.html), [Binance / TraderTraitor Hot Wallet Theft 2026](https://csoh.org/breaches/beginner/binance-tradertraitor-signing-service.html), [Black October: AI Developer Platforms 2026](https://csoh.org/breaches/beginner/black-october-ai-platforms.html), [Bybit / Safe{Wallet} Cold Wallet Theft 2025](https://csoh.org/breaches/beginner/bybit-safe-wallet.html), [Capital One 2019](https://csoh.org/breaches/beginner/capital-one.html), [CHAINDROP / keyv npm Worm 2026](https://csoh.org/breaches/beginner/chaindrop-keyv-npm.html), [Change Healthcare 2024](https://csoh.org/breaches/beginner/change-healthcare-alphv.html), [ChaosDB / Cosmos DB 2021](https://csoh.org/breaches/beginner/chaosdb-cosmos.html), [CircleCI 2023](https://csoh.org/breaches/beginner/circleci-session-theft.html), [Cisco 2022](https://csoh.org/breaches/beginner/cisco-2022.html), [Cloudflare Thanksgiving Intrusion 2023](https://csoh.org/breaches/beginner/cloudflare-thanksgiving-2023.html), [Codecov Bash Uploader 2021](https://csoh.org/breaches/beginner/codecov-bash-uploader.html), [Codefinger S3 Ransomware 2025](https://csoh.org/breaches/beginner/codefinger-s3.html), [Colonial Pipeline / DarkSide 2021](https://csoh.org/breaches/beginner/colonial-pipeline.html), [Coupler.io 2026](https://csoh.org/breaches/beginner/coupler-io.html), [Cursor / Tampered Claude Code Extension 2026](https://csoh.org/breaches/beginner/cursor-marketplace-claude-code.html), [Cyberhaven Chrome Extension 2024](https://csoh.org/breaches/beginner/cyberhaven-chrome-extension.html), [DMM Bitcoin / Ginco 2024](https://csoh.org/breaches/beginner/dmm-bitcoin-ginco.html), [Dropbox GitHub Phishing 2022](https://csoh.org/breaches/beginner/dropbox-github-phishing.html), [Dropbox Sign 2024](https://csoh.org/breaches/beginner/dropbox-sign.html), [Entra ID Actor Token 2025](https://csoh.org/breaches/beginner/entra-id-actor-token.html), [Equifax 2017](https://csoh.org/breaches/beginner/equifax.html), [event-stream / npm 2018](https://csoh.org/breaches/beginner/event-stream-npm.html), [Exposed .env Files / AWS Extortion 2024](https://csoh.org/breaches/beginner/env-file-extortion-aws.html), [GMO Onamae.com Desktop Cloud 2026](https://csoh.org/breaches/beginner/gmo-onamae-desktop-cloud.html), [GTG-1002 / Claude Code 2025](https://csoh.org/breaches/beginner/anthropic-gtg-1002.html), [Heroku / npm OAuth Token Theft 2022](https://csoh.org/breaches/beginner/heroku-npm-oauth.html), [Hex.pm 2026](https://csoh.org/breaches/beginner/hexpm-registry-rce.html), [Hugging Face / OpenAI Agent 2026](https://csoh.org/breaches/beginner/huggingface-openai-agent.html), [Hugging Face Agent Intrusion 2026](https://csoh.org/breaches/beginner/huggingface-agent-intrusion-timeline.html), [Internet Archive 2024](https://csoh.org/breaches/beginner/internet-archive.html), [Ivanti ITSM / Storm-3429 2026](https://csoh.org/breaches/beginner/ivanti-storm-3429.html), [JumpCloud 2023](https://csoh.org/breaches/beginner/jumpcloud-supply-chain.html), [Kaseya VSA / REvil 2021](https://csoh.org/breaches/beginner/kaseya-vsa-revil.html), [Kong Ingress Controller 2024](https://csoh.org/breaches/beginner/kong-ingress-controller.html), [LAPSUS$ Campaign 2022](https://csoh.org/breaches/beginner/lapsus-dev-0537.html), [LastPass 2022-23](https://csoh.org/breaches/beginner/lastpass.html), [Ledger Connect Kit 2023](https://csoh.org/breaches/beginner/ledger-connect-kit.html), [Lightdash Cloud 2026](https://csoh.org/breaches/beginner/lightdash-cloud.html), [LiteLLM / PyPI 2026](https://csoh.org/breaches/beginner/litellm-pypi-teampcp.html), [LiteLLM 1.107.0 Release Hijack 2026](https://csoh.org/breaches/beginner/litellm-1-107-release-hijack.html), [LLMjacking 2024](https://csoh.org/breaches/beginner/llmjacking.html), [Log4Shell 2021](https://csoh.org/breaches/beginner/log4shell.html), [M365 Token Spray and Replay 2026](https://csoh.org/breaches/beginner/m365-token-spray-replay.html), [Medibank 2022](https://csoh.org/breaches/beginner/medibank.html), [Megalodon / GitHub Actions 2026](https://csoh.org/breaches/beginner/megalodon-github-actions.html), [MERCURY and DEV-1084 2023](https://csoh.org/breaches/beginner/mercury-dev-1084-azure.html), [Miasma / Azure durabletask 2026](https://csoh.org/breaches/beginner/miasma-microsoft-github-repos.html), [Microsoft agent-framework PyPI Hijack 2026](https://csoh.org/breaches/beginner/microsoft-agent-framework-pypi.html), [Microsoft SAS Leak 2023](https://csoh.org/breaches/beginner/microsoft-sas-leak.html), [Midnight Blizzard / Microsoft 2024](https://csoh.org/breaches/beginner/midnight-blizzard-microsoft.html), [Mini Shai-Hulud / TanStack npm 2026](https://csoh.org/breaches/beginner/mini-shai-hulud-tanstack.html), [Mitnick / Novell 1994](https://csoh.org/breaches/beginner/mitnick-novell.html), [MITRE NERVE / Ivanti 2024](https://csoh.org/breaches/beginner/mitre-nerve-ivanti.html), [MOVEit / Cl0p 2023](https://csoh.org/breaches/beginner/moveit-cl0p.html), [NemesIIS 2026](https://csoh.org/breaches/beginner/nemesiis-iis.html), [NotPetya 2017](https://csoh.org/breaches/beginner/notpetya.html), [npm debug / chalk 2025](https://csoh.org/breaches/beginner/npm-debug-chalk-phishing.html), [Nx / s1ngularity 2025](https://csoh.org/breaches/beginner/nx-s1ngularity.html), [Okta / LAPSUS$ 2022](https://csoh.org/breaches/beginner/okta-lapsus-sitel.html), [Okta Support System 2023](https://csoh.org/breaches/beginner/okta-support-har.html), [Oracle EBS / Cl0p 2025](https://csoh.org/breaches/beginner/oracle-ebs-cl0p.html), [OVHcloud CLI Release Swap 2026](https://csoh.org/breaches/beginner/ovhcloud-cli-release-swap.html), [PHP2Shell / PAN-OS Firewalls 2026](https://csoh.org/breaches/beginner/php2shell-pan-os.html), [PLAID KARTE 2026](https://csoh.org/breaches/beginner/plaid-karte.html), [Polyfill.io 2024](https://csoh.org/breaches/beginner/polyfill-io.html), [Polymarket / DebugBear RUM Drainer 2026](https://csoh.org/breaches/beginner/polymarket-debugbear-rum-drainer.html), [PowerSchool 2024](https://csoh.org/breaches/beginner/powerschool.html), [Promptware Kill Chain 2024-26](https://csoh.org/breaches/beginner/promptware.html), [pymilvus PyPI Hijack 2026](https://csoh.org/breaches/beginner/pymilvus-pypi.html), [PyTorch / torchtriton 2022](https://csoh.org/breaches/beginner/pytorch-torchtriton.html), [Qubole Cross-Account Trust Abuse 2026](https://csoh.org/breaches/beginner/qubole-cross-account-trust.html), [Rackspace Spot 2026](https://csoh.org/breaches/beginner/rackspace-spot.html), [Redis Development Systems 2026](https://csoh.org/breaches/beginner/redis-ci-backups.html), [Retool 2023](https://csoh.org/breaches/beginner/retool-2023.html), [S3 Extortion Signed ShinyHunters 2024](https://csoh.org/breaches/beginner/shinyhunters-s3-extortion.html), [Salesloft Drift / UNC6395 2025](https://csoh.org/breaches/beginner/salesloft-drift-unc6395.html), [Salt Typhoon Telecom Intrusions 2024](https://csoh.org/breaches/beginner/salt-typhoon.html), [SCARLETEEL 2023](https://csoh.org/breaches/beginner/scarleteel.html), [Scattered Spider / MGM 2023](https://csoh.org/breaches/beginner/scattered-spider-mgm.html), [ScyllaDB Cloud 2026](https://csoh.org/breaches/beginner/scylladb-cloud.html), [ShadowRay 2024](https://csoh.org/breaches/beginner/shadowray.html), [Shai-Hulud npm Worm 2025](https://csoh.org/breaches/beginner/shai-hulud-npm-worm.html), [SharePoint ToolShell 2025](https://csoh.org/breaches/beginner/sharepoint-toolshell.html), [Snowflake / UNC5537 2024](https://csoh.org/breaches/beginner/snowflake-unc5537.html), [Solana web3.js 2024](https://csoh.org/breaches/beginner/solana-web3js.html), [SolarWinds 2020](https://csoh.org/breaches/beginner/solarwinds.html), [Storm-0501 Cloud Ransomware 2025](https://csoh.org/breaches/beginner/storm-0501-cloud-ransomware.html), [Storm-0558 2023](https://csoh.org/breaches/beginner/storm-0558.html), [Storm-0940 / ConnectWise Cloud Backup 2026](https://csoh.org/breaches/beginner/storm-0940-connectwise.html), [Storm-2949 / Entra ID SSPR 2026](https://csoh.org/breaches/beginner/storm-2949-entra-sspr.html), [Storm-3168 / JADEPUFFER Azure Destruction 2026](https://csoh.org/breaches/beginner/storm-3168-jadepuffer-azure.html), [Suspected AI-Assisted AWS Compromise 2026](https://csoh.org/breaches/beginner/ai-assisted-aws-72-hours.html), [Target Point-of-Sale Malware 2013](https://csoh.org/breaches/beginner/target-pos-malware.html), [tj-actions/changed-files 2025](https://csoh.org/breaches/beginner/tj-actions-changed-files.html), [Top.gg Python SDK 2024](https://csoh.org/breaches/beginner/topgg-colorama.html), [Uber 2022](https://csoh.org/breaches/beginner/uber.html), [Ultralytics / PyPI 2024](https://csoh.org/breaches/beginner/ultralytics-cache-poisoning.html), [UNC6040 / Salesforce Vishing 2025](https://csoh.org/breaches/beginner/unc6040-salesforce-vishing.html), [VAPOR PANDA / ARTEX Campaign 2026](https://csoh.org/breaches/beginner/vapor-panda-artex.html), [Vercel / Context.ai 2026](https://csoh.org/breaches/beginner/vercel-context-ai-oauth.html), [Vimeo / Anodot 2026](https://csoh.org/breaches/beginner/vimeo-anodot-shinyhunters.html), [W3C / Nu HTML Checker 2026](https://csoh.org/breaches/beginner/w3c-html-checker.html), [wfx-loot / WFX Phantom 2026](https://csoh.org/breaches/beginner/wfx-loot-github-actions.html), [WorkOS Escaped Research Agent 2026](https://csoh.org/breaches/beginner/workos-escaped-research-agent.html), [XZ Utils Backdoor 2024](https://csoh.org/breaches/beginner/xz-utils-backdoor.html).

To add a kill chain or nominate an incident, see [CONTRIBUTING_KILL_CHAINS.md](CONTRIBUTING_KILL_CHAINS.md).

### The standard

Kill chain entries require:
- A real post-mortem or official technical disclosure (vendor blog, CISA advisory, court documents)
- Step-by-step technical detail, not just a summary
- Every step mapped to a MITRE ATT&CK technique
- Actionable defender recommendations tied to specific controls

This is intentionally high-bar. A small number of deeply researched entries is more valuable than many shallow ones.

## 🔬 Threat Research ([`threat-research.html`](https://csoh.org/threat-research.html))

A curated directory of primary sources for cloud-focused threat research. Unlike Breach Kill Chains (which documents specific historical incidents), this page is a living index of where cloud defenders go for ongoing intel.

### Sections

- **Vendor Research Teams**: Wiz Research, Unit 42, Google Threat Intelligence Group (GTIG), Microsoft Threat Intelligence, CrowdStrike Counter Adversary Ops, SentinelLabs, Datadog Security Labs, Sysdig Threat Research (TRT), Aqua Nautilus, Permiso Security, Google Cloud Security Blog, AWS Security Bulletins, Microsoft Security Response Center, IBM X-Force, Cisco Talos Intelligence, Proofpoint Threat Insight
- **Annual Threat Reports**: Mandiant M-Trends, CrowdStrike Global Threat Report, Unit 42 Global Incident Response Report, Verizon DBIR, IBM X-Force Threat Intelligence Index, Microsoft Digital Defense Report, Red Canary Threat Detection Report, Datadog State of Cloud Security, Google Cloud Threat Horizons Report, CSA Top Threats to Cloud Computing, ENISA Threat Landscape, Sophos State of Ransomware
- **Notable Cloud Incidents & Post-Mortems**: cross-links to `breach-timeline.html` plus primary sources for the Hugging Face agent intrusion, Storm-2949 / Entra ID SSPR, Vimeo / Anodot, Vercel / Context.ai, a suspected AI-assisted AWS compromise, Capital One, Storm-0558, SolarWinds, LastPass, Scattered Spider / MGM, Snowflake / UNC5537, Uber, the Microsoft AI SAS token leak, Codecov, Okta Support System, Salesloft Drift / UNC6395 and Oracle EBS / Cl0p, and the isotope¹³ supply-chain attack compendium
- **Supply Chain Attacks**: SLSA, OpenSSF, Sigstore, in-toto, NIST SSDF, NIST C-SCRM, the GitHub Advisory Database, OSV.dev, Socket, Phylum / Veracode Threat Research, CISA ICT Supply Chain Risk Management, ENISA Threat Landscape for Supply Chain Attacks, Sonatype State of the Software Supply Chain, StepSecurity, GitGuardian State of Secrets Sprawl and CISA SBOM Resources, plus primary sources for Megalodon / GitHub Actions, Mini Shai-Hulud / TanStack, LiteLLM / PyPI, XZ Utils, 3CX, MOVEit, Kaseya, tj-actions, Shai-Hulud, Nx / s1ngularity and Log4Shell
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

- Static HTML: no database, no server-side code. Published active/active to AWS, GCP & Azure behind a single Cloudflare edge via keyless OIDC (see [How Automation Works](#-how-automation-works)).
- URL-safety gate: every PR is scanned for unsafe URLs before merge (`check_all_site_urls.py`).
- RSS feed: `feed.xml` regenerated with each news update. See [RSS_FEED_README.md](RSS_FEED_README.md).
- Dark mode: toggle plus `prefers-color-scheme` detection, persisted in `localStorage`.
- Schema markup: NewsArticle, FAQPage, Organization, Event, CollectionPage.
- Accessibility: semantic HTML5, ARIA labels, WCAG AA contrast in both themes.
- Search on the news and resources pages, plus source and tag filter buttons on the news page.
- Slide decks: every how-to guide that teaches a language, every kill chain (a beginner deck and a technical deck) and most topic, career and year-in-review pages link a deck near the top, as a PDF or an editable Google Slides copy. Kill chain and topic decks also come as a PDF with speaker notes, served from `slides/`. The decks are licensed CC BY-NC 4.0.
- Two reading levels for kill chains: a technical page in `breaches/` and a beginner page in `breaches/beginner/`, with a switch at the top of each.
- Find on this page: a search field in the On this page box of the longer guides and above the chain on every kill chain page (`page-finder.js`, stamped by `tools/sync_page_finder.py`).

## 📁 Project Structure

```
csoh.org/
│
│  ── Entry points ──
├── index.html                  # Homepage: four front doors + next session
├── search.html                 # Site-wide MiniSearch full-text search
├── 403.html                    # Custom 403 (Forbidden) error page
├── 404.html                    # Custom 404 (Not Found) error page
│
│  ── Foundations ──
├── what-is-cloud-security.html # Pillar: cloud security overview (FAQ schema)
├── shared-responsibility-model.html # Provider vs. customer security split
├── cloud-security-best-practices.html # Practitioner's controls checklist
├── cloud-security-for-solo-builders.html # Solo builder path: security for a company of one or two (HowTo schema)
├── vendor-landscape.html       # 320+ cloud-security vendors across 32 categories
├── glossary.html               # 553 cloud security terms with live search & cross-links
├── topics.html                 # Topic map: the curriculum pages, grouped by section
├── faq.html                    # Frequently asked questions (FAQPage schema)
│
│  ── Tool-category comparisons ──
├── cspm-vs-cnapp.html          # CSPM vs CNAPP vs CWPP vs CIEM vs DSPM
├── cspm-vs-cwpp.html           # Posture vs workload protection, head to head
├── cnapp-vs-xdr.html           # CNAPP vs XDR (and CDR)
├── cnapp-to-ai-app.html        # Case study: Wiz from CNAPP to AI-APP (author's employer, disclosed)
│
│  ── Platform topics ──
├── containers.html             # Container security: boundary, escapes, IMDS, supply chain
├── kubernetes.html             # Kubernetes & managed K8s (EKS / AKS / GKE) security
├── serverless.html             # Lambda / Functions security: event injection, IAM, denial of wallet
├── service-mesh-security.html  # Istio / Linkerd / Cilium / Consul, mTLS, SPIFFE/SPIRE
├── ci-cd.html                  # CI/CD pipelines for cloud, OIDC federation, deploy strategies
├── software-supply-chain.html  # Packages, builds and releases: how attacks arrive and what stops them
├── landing-zones.html          # Cloud foundations (AWS / Azure / GCP reference designs)
│
│  ── Security domains ──
├── iam.html                    # IAM & cloud identity, RBAC/ABAC, workload identity, priv-esc
├── cloud-logging.html          # Which logs, which plane, retention cost, first events
├── working-a-finding.html      # Reachability, ownership, smallest fix, stayed fixed
├── non-human-identity.html     # Non-human identity (NHI): service accounts, keys, agents
├── human-risk.html             # Human risk: social engineering, BEC, vishing, behaviour data
├── zero-trust.html             # NIST SP 800-207, BeyondCorp, CISA Maturity Model, ZTNA
├── network-security.html       # VPC design, private endpoints, egress, WAF, DDoS, SASE/ZTNA
├── data-security.html          # Envelope encryption, BYOK/HSM, secrets management, rotation
├── vulnerability-management.html # CVSS/EPSS/KEV, reachability, SAST/SCA/DAST, SBOM/VEX, ASPM
├── api-security.html           # OWASP API Top 10, BOLA, JWT pitfalls, GraphQL/gRPC
├── saas-security.html          # SSPM, OAuth app risk, M365 / Workspace / Salesforce / GitHub
├── backup-dr.html              # 3-2-1-1-0, immutability per cloud, ransomware kill chain
├── threat-modeling.html        # STRIDE/PASTA/LINDDUN, attack trees, ATT&CK Cloud
│
│  ── Detection / response / offense ──
├── cloud-soc.html              # Cloud threat monitoring, SIEM, detection engineering, IR
├── detection-engineering.html  # Sigma, ATT&CK Cloud Matrix, detection-as-code, SIEM/lake/XDR
├── incident-response.html      # IR lifecycle, EC2/EKS/Lambda evidence, memory forensics
├── cloud-pentesting.html       # AWS/Azure/GCP attack paths, Pacu/ROADtools/BloodHound
├── threat-research.html        # Curated cloud threat research directory
├── ctfs.html                   # Dedicated cloud CTF directory (49 challenges)
│
│  ── Breach kill chains ──
├── breach-timeline.html        # Index of breach kill chains (per-breach pages in breaches/)
├── breach-lessons.html         # Cross-incident synthesis: recurring root causes across the 121 chains
├── breach-kill-chain-decks.html # Slide decks made from the kill chains (list generated from tools/decks/breaches/published.json)
├── breach-kill-chain-index.html # Kill chains by platform, actor and technique (lists generated by tools/sync_kill_chain_index.py)
├── breach-kill-chain-data.html # Explains kill-chains.json: downloads, every field, example queries (its sample step, queries and their output are generated)
├── cloud-breach-year-in-review.html       # Every-year hub for the reviews below
├── cloud-breach-year-in-review-2021-2022.html # 2021-2022 review
├── cloud-breach-year-in-review-2023.html  # 2023 review
├── cloud-breach-year-in-review-2024.html  # 2024 review
├── cloud-breach-year-in-review-2025.html  # The cloud/SaaS/supply-chain breaches that defined 2025
├── cloud-breach-year-in-review-2026.html  # 2026 review, the complete year
├── kevin-mitnick.html          # Kevin Mitnick tribute page (In Memoriam, 1963-2023)
│
│  ── Governance + AI ──
├── grc.html                    # Governance, Risk, Compliance: frameworks, policy-as-code
├── cloud-security-metrics.html # What to measure, how to define it, and how to report it
├── compliance-frameworks.html  # SOC 2, ISO 27001, PCI DSS, HIPAA, FedRAMP, CMMC, NIST CSF, GDPR
├── ai-learning.html            # Roadmap for cloud security people learning AI
├── ai-ml-security.html         # Securing AI workloads: OWASP LLM Top 10, agentic AI, ATLAS
├── mcp-security.html           # Securing the Model Context Protocol
│
│  ── Per-cloud hubs ──
├── aws-security.html           # AWS security hub
├── azure-security.html         # Azure security hub
├── gcp-security.html           # GCP security hub
├── cloud-security-comparison.html # AWS vs Azure vs GCP: 10 tables + a 20-row scorecard
│
│  ── Careers ──
├── cloud-security-careers.html # Roles, salaries, interviews, portfolio (FAQ schema)
├── learning-path.html          # Beginner→advanced roadmap (HowTo schema)
├── breaking-into-cloud-security.html # The realistic transition from IT support
├── what-breaking-into-cloud-security-really-takes.html # Session digest: the unvarnished version
├── cloud-security-degree-programs.html # Academic paths and university programs
├── cloud-security-certifications.html # CCSK / CCSP / AWS / Azure / GCP / CKS comparison
├── study-guide-ccsk.html       # Certification study guides: CCSK
├── study-guide-ccsp.html       #   CCSP
├── study-guide-aws-security-specialty.html #   AWS Security Specialty (SCS-C03)
├── study-guide-azure-security-engineer.html #   Microsoft SC-500, which replaced AZ-500
├── study-guide-google-cloud-security-engineer.html #   Google Cloud Security Engineer
├── study-guide-cks.html        #   CKS
├── cloud-security-home-lab.html # Free-tier setups, budget guardrails, kill-switches
├── cloud-security-how-to.html  # How-to guides hub (guides in howto/)
├── cloud-security-interview-questions.html # Interview questions with model answers
├── cloud-security-resume-guide.html # Resume structure, phrasing, and what hiring managers scan for
├── cloud-security-reading-list.html # Curated reading list (staleness-checked monthly)
├── cloud-security-portfolio-projects.html # Portfolio projects hub (walkthroughs in portfolio/)
├── cloud-security-<role>.html  # Career role-in-depth series: engineer, architect,
│                               #   iam-architect, appsec-engineer, cnapp-analyst,
│                               #   detection-engineer, incident-responder, penetration-tester,
│                               #   platform-engineer, grc-engineer, sales-engineer,
│                               #   customer-success-engineer, soc-analyst,
│                               #   ai-security-engineer, leader (FAQ schema)
│
│  ── Community ──
├── sessions.html               # Weekly Zoom session information
├── calendar.html               # Upcoming sessions, rendered from the Google Calendar feed (generated cards)
├── countdown.html              # Stand-alone countdown to the Friday session (not linked from the site)
├── speakers.html               # How the guest-speaker program works
├── present.html                # How to pitch a talk for a Friday session
├── community.html              # Community & Signal chat
├── mentorship.html             # Community mentorship program
├── conferences.html            # Security & hacker conferences directory with pros/cons
├── presentations.html          # Archive of recorded presentations
├── meetings.html               # Weekly meeting recaps (128 entries, topic-by-topic)
├── chat-resources.html         # Community-shared URLs from Zoom sessions
├── what-practitioners-think.html # Hub for the session-digest series below
├── what-practitioners-think-about-ai-security.html
├── what-practitioners-think-about-security-regulation.html
├── what-practitioners-think-about-supply-chain-security.html
├── what-practitioners-think-about-vulnerability-management.html
├── what-practitioners-think-about-security-conferences.html
├── what-practitioners-think-about-human-risk.html
├── what-practitioners-think-about-identity.html
│
│  ── Catalogs & feeds ──
├── resources.html              # Resource hub: search + the category pages below
├── resources-ctf-challenges.html # CTF Challenges & Vulnerable Environments
├── resources-labs-training.html # Hands-On Labs & Training Platforms
├── resources-security-tools.html # Security Tools & Platforms
├── resources-certifications.html # Certifications & Professional Development
├── resources-ai-security.html # AI Security & LLM Protection
├── resources-job-search.html # Job Search & Career Development
├── resources-newsletters.html # Cloud Security Newsletters
├── resources-github-projects.html # Cloud Security GitHub Projects
├── news.html                   # Cloud security news (the 120 most recent articles)
├── news-archive.html           # Older cloud headlines, by month (generated by tools/sync_news_archive.py)
├── whats-new.html              # New pages on this site, newest first (generated by tools/sync_whats_new.py)
├── rss.html                    # Landing page explaining the RSS feeds to subscribers
│
│  ── Behind the scenes (the dogfooded stack) ──
├── cloud-deployment.html       # Multi-cloud deploy architecture
├── github-actions.html         # Learn GitHub Actions via our heavily-commented workflows
├── terraform.html              # Learn Terraform via our own multi-cloud IaC
├── version-control.html        # Git & version-control fundamentals via this repo
├── how-csoh-org-is-secured.html # The site's own security model, end to end
├── contribute.html             # General contributions guide
├── contribute-resources.html   # Resource submission web form / guide
│
│  ── About & policy ──
├── about.html                  # About CSOH: mission and ethos
├── about-shawn-nunley.html     # Founder bio (Person / ProfilePage schema, E-E-A-T)
├── code-of-conduct.html        # Community Code of Conduct
├── privacy.html                # Privacy Policy (no cookies, no cross-site trackers, no on-site ads)
├── how-we-research.html        # Where facts come from, how AI is used, what is checked, how to report an error
├── accessibility.html          # What works, what was tested, what is still hard to use
├── security-policy.html        # Security disclosure policy page
├── google66d489593949bd4c.html # Google Search Console verification token
│
│  ── Subdirectory page sets ──
├── breaches/                   # 121 per-breach kill chain pages (Capital One, SolarWinds, etc.)
│   └── beginner/               # Beginner versions of kill chains (breaches/beginner/): plain language, diagrams, every term defined
├── meetings/                   # 128 per-meeting recap pages (split from meetings.html)
│   └── src/                    # One Markdown source (YYYY-MM-DD.md) per recap still in its pull request; not published
├── portfolio/                  # Hands-on portfolio-project walkthroughs (see hub page above)
├── homelab/                    # Deep command-line home-lab walkthroughs
├── howto/                      # 29 how-to guides: policy, query and SIEM detection languages
│
│  ── Shared assets ──
├── style.css                   # Main stylesheet (responsive design + dark mode)
├── main.js                     # Shared interactive features: search, filter, sort, dark-mode
│                               #   toggle, card icons, tooltips, code-block copy buttons and
│                               #   highlighting, heading anchors, TOC scroll-spy, back-to-top
├── theme.js                    # First script in <head>, deferred: applies a stored theme
│                               #   and honours Do Not Track and Global Privacy Control
│                               #   for the page-view counter. Stamped by
│                               #   tools/add_theme_script.py and gated in CI
├── chat-resources.js           # chat-resources.html-specific filtering/search
├── meetings.js                 # meetings.html index: year and tag filters, full-text search
├── glossary.js                 # glossary.html-specific search/filter
├── card-finder.js              # search field + index above the cards (deck list, breach timeline)
├── page-finder.js              # "Find on this page" in long guides and kill chains
├── breach-timeline.css         # breach-timeline.html-specific styles
├── countdown.css               # countdown.html styles (dark clock face, self-hosted fonts)
├── countdown.js                # countdown.html split-flap clock logic
├── 404.js                      # 404-page "did you mean" suggestions
├── resources-hub.js            # resources.html: search across every category page
├── noscript.css                # Loaded inside <noscript>: keeps the nav reachable with JavaScript off
├── search.css                  # search.html styles (external, for the strict CSP)
├── search-init.js              # search.html: index load, MiniSearch wiring, result render
├── search-index.json           # Site-wide search index (auto-generated at deploy time)
├── search-synonyms.json        # Acronym ↔ expansion map fed into the search index
├── meetings-search-index.json  # Search index for meeting recaps (auto-generated)
├── glossary-usage.json         # The glossary's "Used on N pages" lists, read by glossary.js (auto-generated)
├── kill-chains.json            # Every kill chain as data, for download (auto-generated by tools/build_kill_chain_json.py)
├── kill-chains.schema.json     # The JSON Schema kill-chains.json follows (written by hand)
├── resources-index.json        # One compact row per resource card, read by resources-hub.js (auto-generated)
├── vendor/                     # Self-hosted third-party JS (SRI-pinned, first-party origin)
│   ├── README.md               # What each file is, and the local patches applied to it
│   ├── minisearch-7.1.2.min.js # Search library used by search-init.js
│   └── goatcounter-count.js    # Cookieless page-view counter loader
├── fonts/                      # Self-hosted web fonts (see fonts/README.md)
├── slides/                     # Slide deck PDFs with speaker notes (built by tools/build_deck_notes.py)
│
│  ── Feeds & machine-readable files ──
├── feed.xml                    # News RSS feed (auto-generated by update_news.py)
├── recaps.xml                  # Meeting-recap RSS feed (tools/generate_recaps_rss.py)
├── whats-new.xml               # Feed of new pages on this site (tools/sync_whats_new.py)
├── sitemap.xml                 # XML sitemap for search engines
├── robots.txt                  # Crawling rules (all major crawlers, with the AI/LLM crawlers allowed by name)
├── llms.txt                    # Site summary for LLM crawlers
├── humans.txt                  # Human-readable credits, linked via <link rel="author">
├── manifest.json               # PWA manifest (Add to Home Screen)
├── csoh.ics                    # Calendar file for the recurring Friday session
├── security.txt                # Security contact (root mirror)
├── .well-known/                # Well-known endpoints (carved out of the dotfile deny)
│   ├── security.txt            # Security.txt at the RFC 9116 canonical location
│   └── mta-sts.txt             # MTA-STS policy (served via mta-sts.csoh.org)
│
│  ── Images ──
├── img/                        # Images and preview thumbnails
│   ├── og/                     # 1200×630 social cards (+ breaches/, howto/, portfolio/, meetings/)
│   ├── previews/               # Resource preview screenshots
│   ├── thumbs/                 # 3:2 glyph tiles for the compact card grids
│   ├── kevin-mitnick/          # Images for kevin-mitnick.html
│   ├── news-banners/           # Per-source banner images for news.html
│   ├── authors/                # Author / speaker photos
│   ├── icons/                  # The 192 and 512 px PWA icons named in manifest.json
│   └── photos/                 # Miscellaneous site photography
├── chat-screenshots/           # Per-URL screenshots shown in chat-resources.html
├── email-screenshots/          # Newsletter screenshots referenced from community pages
├── favicon.png, banner.png, banner.webp, apple-touch-icon.png, apple-touch-icon-precomposed.png  # The five images kept at the repo root
│
├── tools/                      # Automation and maintenance scripts (see table below)
│   ├── decks/                  # Slide deck outlines (.deck files) and the record of which decks are published
│   ├── og/                     # HTML templates the social-card and thumbnail generators render (never served)
│   └── site_editor/            # Code for the local site editor that edit_site.py starts
│
├── update_news.py              # News aggregation script (63 RSS feeds, runs every 3 hours)
├── update_sri.py               # Updates SRI hashes & cache-bust params across HTML files
│
├── .github/workflows/          # 25 CI/CD workflows (see "How Automation Works" below)
│   ├── check-broken-links.yml  # lychee link crawl: pull requests that touch HTML or Terraform, and weekly
│   ├── check-conference-staleness.yml # Monthly check for "Next:" dates on conferences.html that have passed
│   ├── check-meeting-staleness.yml # Weekly check that a new meeting recap is still arriving
│   ├── check-mobile-layout.yml # Renders pages at phone width in a browser and fails on layout breaks
│   ├── check-pagespeed.yml     # Weekly PageSpeed Insights row in seo-audits/SCORECARD.md
│   ├── check-reading-list-staleness.yml # Monthly check for reading-list sources that stopped publishing
│   ├── check-url-safety.yml    # URL safety scan on every pull request, and weekly
│   ├── deploy-qa.yml           # Deploys the qa branch to qa.csoh.org
│   ├── deploy.yml              # The production deploy: AWS, Azure and GCP, then the Cloudflare purge and live checks
│   ├── lint.yml                # actionlint, ruff, yamllint, the workflow-secret audit, the dark-mode mirror check, tool self-tests
│   ├── normalize-urls.yml      # Monthly URL clean-up, as a pull request for a person to merge
│   ├── pr-preview.yml          # A preview URL for each pull request; daily watch for runs rejected at startup
│   ├── promote-qa.yml          # Manual: fast-forwards main to the commit on qa
│   ├── publish-recaps.yml      # Saturday pull request with the new meeting recaps from Zoom
│   ├── rebuild-recaps.yml      # Re-renders that pull request when a recap's source file is edited
│   ├── resource-suggestion-pr.yml # Turns a Resource Suggestion issue into a pull request
│   ├── run-seo-audit.yml       # Weekly structural SEO audit: a report and a scorecard row
│   ├── security-impact-review.yml # Security triage of pull requests from outside contributors
│   ├── site-update-deploy.yml  # Housekeeping commits after a push to main (it publishes nothing itself)
│   ├── update-calendar.yml     # Rebuilds calendar.html from the Google Calendar feed every 6 hours
│   ├── update-counts.yml       # Recomputes the site's counts, weekly and when counted files change
│   ├── update-news.yml         # Refreshes news.html and feed.xml from the RSS feeds every 3 hours
│   ├── update-resources.yml    # Weekly pull request that adds resources to the category pages
│   ├── validate-html.yml       # HTML validity plus the repo's own gates, on every pull request
│   ├── weekly-docs-review.yml  # Weekly accuracy review that opens a pull request with its fixes
│   └── QA_PIPELINE_README.md   # Guide to the QA pipeline (deploy-qa.yml and promote-qa.yml)
├── .github/                    # The rest of the GitHub configuration
│   ├── ISSUE_TEMPLATE/         # Issue forms: bug report, feature request, kill chain request, resource suggestion, content correction
│   ├── actions/sticky-issue/   # Shared action that keeps one tracking issue per report, edited in place
│   ├── CODEOWNERS              # Who is asked to review a pull request, by path
│   ├── PULL_REQUEST_TEMPLATE.md # The description a new pull request opens with, to fill in
│   └── dependabot.yml          # Weekly update pull requests for the pinned Actions and the Dockerfile base image
│
├── seo-audits/                 # SEO audit reports + SCORECARD.md (excluded from deploy filters)
├── preview-mapping.json        # Metadata for resource previews
├── dist/                       # Build output from tools/stage_site.sh (gitignored)
│
│  ── Server & container config ──
├── nginx.conf                  # Nginx server config (Docker / Cloud Run deployments)
├── nginx-security-headers.conf # Security-header snippet included by nginx.conf
├── Dockerfile                  # Container build for the GCP Cloud Run origin
├── docker-compose.yml          # Compose config for running the site locally in Docker
├── .dockerignore               # Files excluded from the Docker build context
│
│  ── Tooling config ──
├── .lychee.toml                # Config for the broken-link-checker workflow
├── .yamllint.yml               # Config for the yamllint job in lint.yml
├── pyproject.toml              # Config for the ruff job in lint.yml (Python lint)
├── .trivyignore.yaml           # Time-boxed Trivy CVE suppressions for the Cloud Run image
├── .editorconfig               # Editor consistency rules
│
├── infra/                      # Infrastructure-as-code for the multi-cloud deploy
│   ├── README.md               # Architecture, cost, and cutover runbook
│   ├── MANUAL_SECURITY_STEPS.md   # Steps needing a dashboard/registrar login
│   ├── AWS_IDENTITY_MIGRATION.md  # Root-account → Identity Center runbook
│   └── terraform/              # Terraform for AWS, GCP, Azure & Cloudflare. Every .tf file is
│       │                       #   commented line by line so a newcomer can read it
│       ├── aws/                # S3 + CloudFront origin, OIDC deploy role
│       ├── gcp/                # Cloud Run origin, Workload Identity Federation, Artifact Registry
│       ├── azure/              # Blob static-website origin, federated identity
│       └── cloudflare/         # Edge: zone, rules, active/active load balancer + health checks
│
├── docs/                       # EDITORIAL_STANDARDS.md (the writing standard), agent-lessons.md (rules for agent sessions), weekly-seo-review.md (the weekly review procedure),
│                               #   superpowers/ (plans and specs from past build-outs)
├── CLAUDE.md                   # Repo gotchas for humans and agents working here
├── AGENTS.md                   # Short pointer: read and follow CLAUDE.md
├── CONTRIBUTING.md             # Umbrella contributing guide
├── CONTRIBUTING_RESOURCES.md   # Contributing resources specifically
├── CONTRIBUTING_CTFS.md        # Contributing CTFs specifically
├── CONTRIBUTING_KILL_CHAINS.md # Contributing breach kill chains specifically
├── ARCHITECTURE.md             # How the parts fit together, and a short repo map
├── DEVELOPMENT.md              # Local development, the workflows and the deploy pipeline
├── SECURITY.md                 # Security reporting policy
├── RSS_FEED_README.md          # RSS feed usage guide for subscribers
├── .gitignore                  # Git exclusion rules
├── README.md                   # This file
└── LICENSE                     # The three licenses: code, editorial content, slide decks
```

### The `tools/` directory

Every script is stdlib-first, idempotent, and only writes when content actually changes (see [tools/README.md, Writing or changing a tool](tools/README.md#writing-or-changing-a-tool)). Scripts with a `_README.md` beside them have long-form docs; the rest are documented by their module docstring. [tools/README.md](tools/README.md) carries the same tables, with notes on running the tools and on what a run changes. `tools/check_readme_coverage.py` fails a pull request when a script is missing from either list.

**Content ingest (interactive or credentialed)**

| Script | What it does | Docs |
|---|---|---|
| `submit_resource.py` | Interactive resource submission: validates the URL, adds the card, commits on a new branch, and offers to push and print the link that opens the pull request | [README](tools/SUBMIT_RESOURCE_README.md) |
| `submit_news_source.py` | Interactive news-source (RSS/Atom feed) submission | [README](tools/SUBMIT_NEWS_SOURCE_README.md) |
| `submit_ctf.py` | Interactive cloud-CTF submission for `ctfs.html` | [README](tools/SUBMIT_CTF_README.md) |
| `add_meeting.py` | Publish a new meeting recap (page + `meetings.html` entry + feeds) | [README](tools/ADD_MEETING_README.md) |
| `edit_site.py` | A local editor for the site's words. Serves a worktree of the site on 127.0.0.1 with an Edit button: click text in the browser, change it, and save it into the page file. Saved edits collect locally, the repo's gates run after each save, and Push opens one pull request for all of them. Its code is in `tools/site_editor/` | [README](tools/EDIT_SITE_README.md) |
| `fetch_zoom_transcript.py` | Pull a VTT transcript from a Zoom cloud recording (Server-to-Server OAuth) | [README](tools/FETCH_ZOOM_TRANSCRIPT_README.md) |
| `backfill_zoom_summaries.py` | Bulk-import every Zoom AI Companion summary on the account | [README](tools/BACKFILL_ZOOM_SUMMARIES_README.md) |
| `rebuild_recaps.py` | Rebuilds a recap under review, and everything generated from it, from its source file `meetings/src/YYYY-MM-DD.md`; also carries sources between runs of the publish workflow and prunes the sources of merged recaps | [README](tools/REBUILD_RECAPS_README.md) |
| `vet_new_resources.py` | Run by `update-resources.yml` after the model has added cards and before the pull request is opened: drops each new card on the `resources-<category>.html` pages whose link is not a public web address, matches `removed_resources.json`, or does not answer with a 2xx status. It never removes a card that was already on the page | docstring |
| `resource_issue_to_card.py` | Run by `resource-suggestion-pr.yml` when someone submits the Resource Suggestion issue form: reads the form's answers, and either adds one card to the matching `resources-<category>.html` page or declines with a reason (a form not laid out as GitHub writes it, category "Not sure", a link that is not a public web address, already listed, on `removed_resources.json`, blocked by `check_url_safety.py`, or not answering with a 2xx status). Every field is escaped. From the submitter, the pull request text it writes carries the cleaned name, the link and their login, and the name is left out of the title when GitHub would act on it there | docstring |

**Generators that stamp pages (run after content changes)**

| Script | What it does | Docs |
|---|---|---|
| `sync_chrome.py` | Stamps one canonical nav, header buttons and footer onto every page. `--check` is a gate in CI | [README](tools/SYNC_CHROME_README.md) |
| `sync_counts.py` | Recomputes every count on the site (JSON-LD `numberOfItems`, count markers, OG subtitles) from the real cards. `--check` reports drift and writes nothing; no workflow runs it, so run it yourself | [README](tools/SYNC_COUNTS_README.md) |
| `crosslink_glossary.py` | Adds `id="term-…"` to glossary `<dt>`s and links the other glossary terms a definition mentions, each at most once per sentence | [README](tools/CROSSLINK_GLOSSARY_README.md) |
| `crosslink_pages.py` | Links the first occurrence of each glossary term across the rest of the site | [README](tools/CROSSLINK_PAGES_README.md) |
| `sync_glossary_usage.py` | Lists, under each glossary entry, every page that links to it ("Used on N pages") | docstring |
| `sync_breach_timeline_index.py` | Sorts the breach cards on `breach-timeline.html` by the date each attack was first reported, and renders the search field, industry buttons and kill chain index from them | docstring |
| `breach_industries.py` | The industries a kill chain can be tagged with, their synonyms, and the exact "Industries hit" line on a card | docstring |
| `register_kill_chain.py` | Writes the timeline ItemList, breach pagers and sitemap entries from the card order, and checks every kill chain is registered everywhere | docstring |
| `check_card_finder_js.py` | Runs `card-finder.js` in a browser against a fixture page; run by hand after changing the search script | docstring |
| `build_deck_notes.py` | Builds each published breach, beginner and topic deck's PDF with speaker notes under `slides/`; `--check` fails when one is missing or made from an earlier version of its deck | [`DECKS_README.md`](tools/DECKS_README.md#pdfs-with-speaker-notes) |
| `deck_notes.py` | Where each deck's notes PDF is and whether it is current; imported by the deck tools to write its link | docstring |
| `sync_breach_deck_index.py` | Renders the deck index, search field and cards on `breach-kill-chain-decks.html` from the published breach decks | docstring |
| `sync_beginner_links.py` | Points the breach hub pages (timeline, lessons, threat research, deck page, year-in-review pages) at each kill chain's beginner version, and adds the "Technical version" line to its timeline card | docstring |
| `sync_page_finder.py` | Stamps the "Find on this page" field into the contents box of the long guides it lists and above every kill chain | docstring |
| `sync_attack_maps.py` | Copies the attack map from each beginner kill chain onto its technical page, above the "Find on this page" field | docstring |
| `sync_kill_chain_index.py` | Writes the lists on `breach-kill-chain-index.html` (kill chains by platform, actor, topic and ATT&CK technique) and the "Kill chains on this topic" block on the topic pages | docstring |
| `kill_chain_facets.py` | The hand-written tables behind that index: what each breach ran on, who was behind it, and which labs and how-tos go with which topic page. Add a line here with every new kill chain, lab or how-to | docstring |
| `build_kill_chain_json.py` | Writes `kill-chains.json`, every kill chain as data for download, from the breach pages, the timeline cards and `kill_chain_facets.py`; holds it to `kill-chains.schema.json`; and writes the sample step and the example queries, each with its output, on `breach-kill-chain-data.html`. `--self-test` runs those queries (needs `jq`). `--check` also compares that page's field tables with the schema. Run it after any edit to a breach page, a timeline card or the facet tables | docstring |
| `kill_chain_page.py` | Reads one technical kill chain page into a dictionary: title, steps, techniques, defenses, sources, deck links. Refuses a page that holds text in a place it does not read, so nothing a reader sees can be left out of the data unnoticed. `build_kill_chain_json.py` is its only caller | docstring |
| `json_schema_lite.py` | Checks a JSON document against a JSON Schema using the standard library, and refuses a schema that uses a keyword it does not check. Holds `kill-chains.json` to its schema in CI, where nothing is installed | docstring |
| `sync_whats_new.py` | Writes the list on `whats-new.html`, the short list on the home page and the feed `whats-new.xml` from each page's publication date | docstring |
| `sync_news_archive.py` | Copies cloud headlines from `news.html` into `news-archive.html`, by month, and drops the ones older than its limit | docstring |
| `card_finder.py` | Shared markup for a card finder (search field plus a year-grouped index of a page's cards), used by both index generators above; `card-finder.js` reads everything it needs from this markup | docstring |
| `glossary_terms.py` | Shared headword parsing behind both cross-linkers, so there is one answer to "what strings link to this `<dt>`?" and no second copy to drift | docstring |
| `site_pages.py` | The one list of the site's HTML pages, imported by tools that mean "every page" (`check_csp.py`, `check_svg_dimensions.py`, `check_all_site_urls.py`, `sync_chrome.py`, `sync_counts.py`, `sync_glossary_usage.py`, `sync_attack_maps.py`, `run_seo_audit.py`, `docs_review.py`, `wrap_img_webp.py`). It asks git for every `.html` file outside `tools/`, so a new page directory is covered without being listed anywhere | docstring |
| `jsonld_safe.py` | Writes JSON so it is safe inside `<script type="application/ld+json">`: every `<` becomes the escape `\u003c`, so text that reached a title cannot close the script element or open a comment. Every tool in `tools/` that writes a JSON-LD block uses it; `update_news.py` applies the same escape in its own code | docstring |
| `commit_markers.py` | Finds a CI-skip marker in text that is about to become a commit message. The three submit tools import it and refuse a name that holds one, and `resource_issue_to_card.py` declines a suggestion whose name holds one, because GitHub runs no workflow for such a commit and nothing reports it | docstring |
| `local_server.py` | A throwaway static file server on 127.0.0.1, started by the tools that drive a browser (`check_mobile_layout.py` and the image generators) | docstring |
| `inject_meeting_topic_links.py` | Injects contextual topic-page links into recap bodies | [README](tools/INJECT_MEETING_TOPIC_LINKS_README.md) |
| `inject_session_blocks.py` | Stamps a "From the Friday sessions" block onto topic pages | [README](tools/INJECT_SESSION_BLOCKS_README.md) |
| `update_presentations_schema.py` | Regenerates the `VideoObject` JSON-LD on `presentations.html` | [README](tools/UPDATE_PRESENTATIONS_SCHEMA_README.md) |
| `sync_recap_videos.py` | Carries each recorded session's link and `VideoObject` from its `presentations.html` card onto its recap in `meetings/` | [README](tools/SYNC_RECAP_VIDEOS_README.md) |
| `sync_latest_recap.py` | Points the "Latest recap" link on `sessions.html` (`data-latest-recap`) at the newest recap in `meetings/`; `add_meeting.py` runs it, and `--check` gates it in CI | docstring |
| `sync_next_session.py` | Stamps the next Friday session's date into the visible banner on `index.html` / `sessions.html` and into `sessions.html`'s `Event` JSON-LD, read from `csoh.ics` | docstring |
| `sync_calendar.py` | Renders the next twelve occurrences from the CSOH Google Calendar's public feed into the cards on `calendar.html`, scrubbing join links | [README](tools/SYNC_CALENDAR_README.md) |
| `update_sitemap.py` | Refreshes `<lastmod>` in `sitemap.xml` (does **not** discover new pages) | [README](tools/UPDATE_SITEMAP_README.md) |
| `normalize_urls.py` | Strips tracking parameters, upgrades `http` to `https`, resolves redirects | docstring |
| `update_sri.py` (repo root) | Recomputes SRI hashes + `?v=` cache-bust keys for every shared asset | [README](tools/UPDATE_SRI_README.md) |
| `update_news.py` (repo root) | Pulls <!--count:feeds-->63<!--/count--> RSS feeds into `news.html`, `feed.xml` and the sitemap dates | [README](tools/UPDATE_NEWS_README.md) |

**Generators that build indexes, feeds and images**

| Script | What it does | Docs |
|---|---|---|
| `build_search_index.py` | Builds `search-index.json` (one entry per `<section id>`, glossary term and resource card) and `resources-index.json`, the rows the search box on `resources.html` filters | docstring |
| `stamp_card_ids.py` | Stamps a deep-link `id` on every resource card, so a search result lands on the card and not at the top of its category page. Run it after adding a card by hand: `--check` is a gate in CI | docstring |
| `stamp_code_langs.py` | Stamps `data-lang` on every `<div class="code-block"><pre>` block, which drives the language label (rendered from CSS, so it survives JavaScript being off) and the syntax highlighting in `main.js` | docstring |
| `build_meetings_search_index.py` | Builds `meetings-search-index.json` over full recap text | docstring |
| `generate_recaps_rss.py` | Builds `recaps.xml`, the meeting-recap RSS feed | docstring |
| `generate_og_images.py` | 1200×630 social cards for every page in its `PAGES` list: the top-level pages and the pages in `breaches/`, `howto/` and `portfolio/` | docstring |
| `generate_meeting_og_images.py` | 1200×630 social cards for meeting recaps | [README](tools/GENERATE_MEETING_OG_IMAGES_README.md) |
| `generate_thumbnails.py` | 3:2 glyph tiles for the compact card grids (`img/thumbs/`) | docstring |
| `generate_news_banners.py` | Banner images for news sources | docstring |
| `generate_preview.py` | Screenshot previews for resource cards | [README](tools/GENERATE_PREVIEW_README.md) |
| `generate_webp.py` | `.webp` siblings for the JPEG and PNG images in its default image directories, or in the directories named on the command line. `--only-existing` refreshes the siblings that are already committed and creates none | docstring |
| `wrap_img_webp.py` | Wraps `<img>` in `<picture>` with a WebP `<source>` | docstring |

**Slide decks and editorial passes**

| Script | What it does | Docs |
|---|---|---|
| `build_howto_decks.py` | Parses the how-to deck outlines in `tools/decks/`, enforces the deck style limits (`--check` in CI), builds `.pptx` files and stamps each guide's deck links and slide preview from `tools/decks/published.json`. Rendering lives in `howto_deck_render.py` | [README](tools/DECKS_README.md) |
| `build_breach_decks.py` | The same for the breach kill chain decks in `tools/decks/breaches/`, with each outline gated against its breach page. Rendering lives in `breach_deck_render.py` | [README](tools/DECKS_README.md#breach-kill-chain-decks) |
| `build_topic_decks.py` | The same for the topic decks in `tools/decks/topics/`, built on the breach deck builder. Rendering lives in `topic_deck_render.py` | [README](tools/DECKS_README.md#topic-outline-format) |
| `build_beginner_decks.py` | The same for the beginner kill chain decks in `tools/decks/beginner/`, built on the breach deck builder with a beginner page model and gate. Rendering lives in `beginner_deck_render.py` | [README](tools/DECKS_README.md#beginner-kill-chain-decks) |
| `deai_segments.py` | Extracts prose segments for a style-only rewrite and applies a rewrite only when a mechanical check proves it changed no markup, link, number, hedge or quote ([EDITORIAL_STANDARDS.md](docs/EDITORIAL_STANDARDS.md) section 9) | [README](tools/DEAI_SEGMENTS_README.md) |
| `docs_review.py` | Decides which fixes from the weekly documentation review may be applied, applies them one finding at a time behind the site gates, carries open findings from week to week and writes the pull request description | [README](tools/DOCS_REVIEW_README.md) |

**Gates and audits (report or fail, never edit content)**

| Script | What it does | Docs |
|---|---|---|
| `check_all_site_urls.py` | Site-wide URL safety scan. Fails on an unsafe link (a blocklisted destination, a scheme other than http(s), an unreadable address) and reports shorteners, suspicious TLDs and phishing-style patterns without failing | [README](tools/CHECK_URL_SAFETY_README.md) |
| `check_url_safety.py` | The single-URL validator `check_all_site_urls.py` is built on | [README](tools/CHECK_URL_SAFETY_README.md) |
| `check_jsonld.py` | Every JSON-LD block must be valid JSON, and every breadcrumb trail must end at its own page and name the same pages as the visible breadcrumb | docstring |
| `check_csp.py` | Nothing in a page that production's Content-Security-Policy would drop: inline script or style, `style=` and `on*=` attributes, `javascript:` URLs, and sources the policy does not list. Reads the policy from `nginx-security-headers.conf` | docstring |
| `check_svg_dimensions.py` | `width`/`height` on every `<svg>` that has a `viewBox` | docstring |
| `check_crosslink_coverage.py` | Every root page is either cross-linked or explicitly opted out. `crosslink_pages.py` skips an unlisted page silently, so without this gate an omission never surfaces | docstring |
| `check_glossary_coverage.py` | Glossary invariants: unique `<dt>` ids, no alias claimed by two entries, anchors resolve, no unreachable entry added by accident | docstring |
| `check_docs_consistency.py` | The mechanical half of the weekly documentation review: visible dates vs JSON-LD, social-card assets, false count claims, glossary orphans. Fixes what is derivable, reports the rest, deletes nothing | [README](tools/DOCS_CONSISTENCY_README.md) |
| `check_readme_coverage.py` | Every in-repo Markdown link in every tracked doc resolves (lychee reads no Markdown); every root page and page directory is named in ARCHITECTURE.md and README.md; every page directory is crawled by the link checker; every link from a published page or `.tf` file into this repo on GitHub names a path that exists; no count marker sits inside a code fence; every script is named in tools/README.md and README.md. Self-tests before reporting, so a broken detector fails loudly | docstring |
| `check_faq_jsonld_parity.py` | FAQPage answers and glossary DefinedTerm names and descriptions must match the visible text they copy, word for word, and every visible glossary term must have a DefinedTerm. The JSON-LD copy is the text a search engine shows, so a correction made only to the visible text never reaches search results. `--fix` regenerates every copy from its page; `--check` for CI. Self-tests before reporting | docstring |
| `check_news_banners.py` | Every news source has an on-disk banner image | docstring |
| `check_news_dates.py` | No publish date in `news.html` or `feed.xml` lies in the future. A future date taken from a feed pins its card to the top slot and re-stamps itself on every news run; `update_news.py` clamps these at ingest, and this gate covers hand edits and restored backups | docstring |
| `check_private_invites.py` | No private join link (Signal group or contact links, private Telegram and WhatsApp invites, Zoom join links) in anything published. Public Discord invites and public `t.me/<name>` channels are allowed. Runs in `validate-html.yml` and both deploy workflows | docstring |
| `add_theme_script.py` | Stamps the deferred `theme.js` tag into every page's `<head>`, above the stylesheet and ahead of every other script. A page that misses it ignores a visitor's stored theme and their Do Not Track or Global Privacy Control signal. `--check` for CI also fails a page that loads the analytics counter without `theme.js` ahead of it, or that hides the nav behind scripts without linking `noscript.css` | docstring |
| `sync_dark_branch.py` | Keeps `style.css`'s two dark branches in step: the `[data-theme="dark"]` toggle branch and the `prefers-color-scheme` system branch, which is what a dark-OS visitor renders through before `main.js` runs (and permanently, with JS off). `--check` for CI | docstring |
| `check_mobile_layout.py` | Mobile layout regression check | docstring |
| `pr_security_triage.py` | Deterministic security triage of an untrusted PR diff, behind `security-impact-review.yml` | docstring |
| `pr_files_to_diff.py` | Rebuilds a unified diff from the paginated pull request files API, with file modes from the git trees API, for PRs too large for GitHub's whole-PR diff. `--self-test` reads its output back through the triage parser | docstring |
| `run_seo_audit.py` | Deterministic structural SEO audit. Writes a report under `seo-audits/` and a scorecard row | [README](tools/RUN_SEO_AUDIT_README.md) |
| `check_pagespeed.py` | Google PageSpeed Insights, mobile and desktop. Writes a scorecard row | [README](tools/CHECK_PAGESPEED_README.md) |
| `check_lighthouse.py` | Lighthouse SEO / a11y / perf threshold check | [README](tools/CHECK_LIGHTHOUSE_README.md) |
| `check_edge_headers.py` | Asserts the live security headers match `rules.tf`. The Cloudflare ruleset ignores changes to its rules after creation, so Terraform cannot catch drift | [README](tools/CHECK_EDGE_HEADERS_README.md) |
| `check_nginx_lock.py` | Asserts that `nginx.conf` refuses every file `tools/site-publish.filter` drops, and serves what it publishes. Makes a sample path from each filter rule, lets rsync and the real filter decide which are dropped, then requests them all from nginx in Docker. Run by hand after changing either file; no workflow runs it | docstring |
| `check_robots_parity.py` | Asserts the live `robots.txt` matches the repo, catching an edge-injected managed `robots.txt`. The last job of the deploy runs it against the edge and each origin | [README](tools/CHECK_ROBOTS_PARITY_README.md) |
| `check_reading_list_staleness.py` | Flags reading-list sources that stopped publishing | [README](tools/CHECK_READING_LIST_STALENESS_README.md) |
| `check_meeting_staleness.py` | Flags a stalled meeting-recap cadence | docstring |
| `check_conference_staleness.py` | Flags conference "Next:" dates that have gone stale | docstring |
| `check_workflow_startup.py` | Reports workflow runs that GitHub rejected before any job started (conclusion `startup_failure`). Such a run has no log and posts nothing, so the workflow cannot report it. Covers every workflow; the daily `watch-startup` job in `pr-preview.yml` keeps the tracking issue. `--check` exits 1 when something needs attention | docstring |

**Build, packaging and other files**

| File | What it does |
|---|---|
| `stage_site.sh` | Produces `dist/`, the public file set. The deploy build runs it for the S3 and Azure origins, and the first stage of the `Dockerfile` runs it for the GCP image |
| `prepare_s3_sync.py` | Before `aws s3 sync`, rewinds the mtime of each staged file whose MD5 matches the object's ETag, so unchanged files are not re-uploaded. A same-size edit still uploads. Refuses a `dist/` that is far smaller than the bucket, because the HTML pass deletes missing keys |
| `site-publish.filter` | The rsync filter `stage_site.sh` applies: the one definition of which files are public. It is a deny-list, so anything no rule names is published |
| `url_resolution_cache.json` | CI-seeded redirect cache for `normalize_urls.py` (never commit a local copy) |
| `removed_resources.json` | Resources taken out of the catalog on purpose, each with its reason. `vet_new_resources.py` drops a new card that matches an entry, `resource_issue_to_card.py` declines a suggestion that matches one, and the weekly refresh reads the list before it proposes anything. Add an entry when you remove a card for good |
| `attack_technique_names.json` | The name of each MITRE ATT&CK technique the kill chains cite, keyed by ID and copied from attack.mitre.org. `sync_kill_chain_index.py` and `build_kill_chain_json.py` read it, and each stops with the ID named when a chain cites a technique the file does not hold. `ATTACK_VERSION` in `build_kill_chain_json.py` is the ATT&CK release the names come from: change the two together |
| `awesome-list-submissions.md` | Tracking notes for awesome-list outreach |
| `rotate_secrets.py` | Inventories, audits, and rolls the short tail of long-lived credentials that cannot federate. Everything else in the deploy path is OIDC or App tokens that expire in ~1h; this tail is the part with no forcing function, because nothing breaks and nothing warns as those tokens age. Guide: [tools/ROTATE_SECRETS_README.md](tools/ROTATE_SECRETS_README.md) |

## 🛠️ Managing Content

### Adding a New Resource

**Fastest option:** Run `python3 tools/submit_resource.py` to add a resource interactively.
**Script guide:** [tools/SUBMIT_RESOURCE_README.md](tools/SUBMIT_RESOURCE_README.md). The full contribution guide is [CONTRIBUTING_RESOURCES.md](CONTRIBUTING_RESOURCES.md).
**Without cloning the repo:** open a new issue and pick the Resource Suggestion form. `resource-suggestion-pr.yml` builds the card from your answers with `tools/resource_issue_to_card.py` and opens a pull request for a maintainer to review. When it cannot build a card (the category is "Not sure", the link does not load, or the resource is already listed, for example), it comments on the issue with the reason and opens no pull request. See [CONTRIBUTING_RESOURCES.md, The form route](CONTRIBUTING_RESOURCES.md#the-form-route).

To add the card by hand:

1. **Open the page for the resource's category** in your editor: `resources-ctf-challenges.html`, `resources-labs-training.html`, `resources-security-tools.html`, `resources-certifications.html`, `resources-ai-security.html`, `resources-job-search.html`, `resources-newsletters.html` or `resources-github-projects.html`. `resources.html` is a generated hub and holds no resource cards
2. **Find the card grid**, `<div class="resource-grid">`
3. **Add a new resource card** inside it:

```html
<a href="https://resource-url.com" class="card-link" target="_blank" rel="noopener noreferrer">
    <div class="resource-card" data-tooltip="Extended 2-3 sentence description shown on hover. Cover what makes it unique, who benefits most, and prerequisites or cost.">
        <h3>Resource Name</h3>
        <p>Brief description of what this resource offers and why it's valuable for cloud security professionals.</p>
        <div class="resource-tags">
            <span class="tag">AWS</span>
            <span class="tag">Security</span>
        </div>
    </div>
</a>
```

**Counts and ids:** leave the counts alone. `tools/sync_counts.py` recalculates every count from the cards, and `update-counts.yml` runs it after the merge. Do not write the card's `id` by hand either: run `python3 tools/stamp_card_ids.py` before you push. It gives the new card the `id` that site search links to, and `validate-html.yml` fails a pull request that holds a card without one.

**Preview images:** leave the `<img>` out. After the pull request is merged, the housekeeping workflow captures a screenshot, records it in `preview-mapping.json` and adds the image to the card.

4. **Open a pull request.** The site deploys when it is merged

### Adding a New Article to News

News articles are **updated automatically**, so you don't need to add them by hand. A GitHub Actions workflow runs every 3 hours, pulls articles from <!--count:feeds-->63<!--/count--> cloud security RSS feeds, and creates a pull request with the new content. See the [How Automation Works](#-how-automation-works) section below for details, or read the full docs in [tools/UPDATE_NEWS_README.md](tools/UPDATE_NEWS_README.md).

To **add a new news source**, either:

1. Run `python3 tools/submit_news_source.py` (interactive, recommended)
2. Or edit the `FEEDS` list at the top of `update_news.py` manually

**Script guide:** [tools/SUBMIT_NEWS_SOURCE_README.md](tools/SUBMIT_NEWS_SOURCE_README.md)

### Adding a New Zoom Session or Presentation

1. **For Sessions:** Edit `sessions.html` to add session details. The next-session date and its `Event` markup are stamped from `csoh.ics` by `tools/sync_next_session.py`, so do not edit those by hand

2. **For Presentations:** Edit `presentations.html` and add a new card with:
   - Date and title
   - Speaker name
   - Description
   - Topic tags
   - Video/presentation link

   Housekeeping then regenerates the `VideoObject` schema and carries the recording link onto that session's recap. When the session already has a recap page in `meetings/`, also run `python3 tools/sync_recap_videos.py` before you push: `validate-html.yml` runs its `--check` and fails a pull request whose recap is out of step with the card.

### Adding a New Meeting Recap

Meeting recaps are one page each under `meetings/`, with a card on `meetings.html`. They are ingested from Zoom, not written by hand. Every Saturday `publish-recaps.yml` pulls the Zoom AI Companion summary for any Friday session that is not yet on the site and opens a pull request, which a human reviews and merges. The same tools run by hand:

- **One recap from a saved note:** `python3 tools/add_meeting.py path/to/note` writes the recap page `meetings/YYYY-MM-DD.html` and adds its card to `meetings.html`. The note can be an Apple Notes HTML export, Markdown or plain text. When the note has to be written from the recording, `python3 tools/fetch_zoom_transcript.py` pulls the VTT transcript from the Zoom cloud recording. See [tools/ADD_MEETING_README.md](tools/ADD_MEETING_README.md) and [tools/FETCH_ZOOM_TRANSCRIPT_README.md](tools/FETCH_ZOOM_TRANSCRIPT_README.md).
- **Bulk backfill from Zoom AI Companion summaries:** `python3 tools/backfill_zoom_summaries.py` imports every AI Companion summary on the account in one pass. See [tools/BACKFILL_ZOOM_SUMMARIES_README.md](tools/BACKFILL_ZOOM_SUMMARIES_README.md).
- **Editing a recap that is still in its pull request:** each new recap has a source file, `meetings/src/YYYY-MM-DD.md`, holding its headline, tags, quick recap and topics. The pull request links to it. Edit that file and save: `rebuild-recaps.yml` renders the page, the card, the feed, the search index and the social card from it and pushes one commit to the pull request. Locally, `python3 tools/rebuild_recaps.py --og` does the same; leave out `--og` to skip the social card, which needs Playwright. Run it with Python 3.13 or later. Do not edit the generated HTML. See [tools/REBUILD_RECAPS_README.md](tools/REBUILD_RECAPS_README.md).

The two Zoom tools require Zoom Server-to-Server OAuth credentials in a local `.env` (the variable names are in the READMEs linked above).

### Adding a New CTF

Run `python3 tools/submit_ctf.py` to add a challenge to `ctfs.html` interactively. See [tools/SUBMIT_CTF_README.md](tools/SUBMIT_CTF_README.md) for the script, or [CONTRIBUTING_CTFS.md](CONTRIBUTING_CTFS.md) for the full contribution guide.

### Adding a Breach Kill Chain

A kill chain is one page under `breaches/` plus a card on `breach-timeline.html`. [CONTRIBUTING_KILL_CHAINS.md](CONTRIBUTING_KILL_CHAINS.md) is the full guide: what counts as a good source, how the page is laid out, and how it is registered. In outline:

1. Copy the newest page in `breaches/` and rewrite its content
2. Add the chain's card to `breach-timeline.html` with its `data-reported` date, then run `python3 tools/sync_breach_timeline_index.py`, which sorts the cards and rebuilds the index above them
3. Run `python3 tools/register_kill_chain.py --fix`, which writes the timeline's `ItemList` entry, the previous and next links and the sitemap entry. Then run `python3 tools/register_kill_chain.py --check`, which lists anything the chain still lacks
4. Add the chain's line to `CHAINS` in `tools/kill_chain_facets.py` (the platforms it ran on and who was behind it), then run `python3 tools/sync_kill_chain_index.py`, `python3 tools/build_kill_chain_json.py` and `python3 tools/sync_whats_new.py`. They write the kill chain index and the kill chain lists on the topic pages, `kill-chains.json`, and the what's new lists, and `validate-html.yml` fails a pull request in which any of them is out of date
5. Run `python3 tools/sync_chrome.py` and open a pull request

To nominate an incident without writing the page, open a new issue and pick the New Kill Chain Request form.

### Adding a Glossary Term

1. Open `glossary.html` and locate the right `<h2 id="...">` section (cloud models, compute/containers, IAM, network, data, detection, posture, vuln, compliance, attack, AI, ops, standards bodies).
2. Add a new `<dt>...</dt>` + `<dd>...</dd>` pair anywhere inside that section's `<dl class="glossary-list">`. Write an acronym as `ABBR (Long Form)`, or just `Term Name`; separate alternative names with a spaced slash. Do not write an `id`, a glossary link or any JSON-LD by hand.
3. Run `python3 tools/crosslink_glossary.py`. It will:
   - Add an `id="term-..."` to your new `<dt>`.
   - Hyperlink your new term wherever it appears in other definitions.
   - Hyperlink any existing terms that appear in your new definition.
4. Run `python3 tools/check_faq_jsonld_parity.py --fix`. It adds the `DefinedTerm` for the new entry to the glossary's JSON-LD, copied from the visible text.
5. Run `python3 tools/sync_counts.py`. It owns every place the glossary states its size (the search-bar placeholder, the descriptions, the visible count), so do not edit those numbers by hand.
6. Link the term from other pages and rebuild the "Used on N pages" lists. A bare run of `tools/crosslink_pages.py` rewrites the glossary links on every page, so follow the steps in the guide below to touch only the pages you mean to.

The scripts are idempotent and safe to re-run. [tools/CROSSLINK_GLOSSARY_README.md](tools/CROSSLINK_GLOSSARY_README.md#adding-a-new-glossary-term) is the full recipe, with the gate that checks each step.

### Customizing the Homepage

The homepage opens with four doors and the next-session strip. There is no resource-category grid. Edit `index.html`:
- Hero copy (`.hero--home`): the heading, the one-line lede, and one button that goes to the mailing list sign-up, where the Zoom link is sent
- The four `#doors` cards (learning path / topics / solo builder path / sessions)
- The next-session strip (`.next-session`) and its buttons. The stamped date is owned by `tools/sync_next_session.py`, so do not hand-edit it
- The stat strip. Its resource and deck counts sit in count markers owned by `tools/sync_counts.py`; the attendance and community figures are typed by hand
- The "New on the site" section (`#new`). The list between its `whats-new` markers is owned by `tools/sync_whats_new.py`, so do not hand-edit it
- The community, testimonials and about sections below it

### Fixing Words on an Existing Page

Run `python3 tools/edit_site.py` to open the site in your browser with an **Edit** button. Click any text that comes from a page file, change it and save. Saved edits go to a separate checkout (`../csoh-edits`, on the branch `site-edits`) and never to the live site. The repo's gates run after each save, and **Push** opens one pull request holding every saved edit. The editor changes words only: it adds no links, formatting, images or pages. Text that a tool writes (the menu and footer, counts, deck links, everything on `news.html`) cannot be edited there, and the editor names the tool that owns it. Push needs `git` and `gh` on the PATH, with `gh` signed in. See [tools/EDIT_SITE_README.md](tools/EDIT_SITE_README.md).

## 🤖 How Automation Works

This site uses **GitHub Actions workflows** to automate all major site updates. Every workflow file is commented line by line. They double as the teaching material behind [github-actions.html](https://csoh.org/github-actions.html), so read them if you want the full story.

The table below covers 19 of the <!--count:workflows-->25<!--/count-->. The six not listed here are `check-mobile-layout` (Playwright mobile-layout gate, Mon 07:20), `publish-recaps` (Zoom recap PR, Sat 15:00), `rebuild-recaps` (re-renders that PR when a recap's source file is edited), `weekly-docs-review` (rotating accuracy review that opens a PR with its fixes, Mon 15:00), and the two QA-pipeline workflows `deploy-qa` and `promote-qa`. For all <!--count:workflows-->25<!--/count--> in one table see [DEVELOPMENT.md, Workflows at a Glance](DEVELOPMENT.md#workflows-at-a-glance); for the QA pipeline see [.github/workflows/QA_PIPELINE_README.md](.github/workflows/QA_PIPELINE_README.md). Times are UTC. The mobile-layout check, the recap workflows and the documentation review each have a subsection further down, and the QA pipeline is under [QA Staging Site](#qa-staging-site).

**Content automation (writes to the site)**

| Workflow | When | What it does |
|---|---|---|
| [`update-news.yml`](.github/workflows/update-news.yml) | every 3h | Pulls <!--count:feeds-->63<!--/count--> RSS/Atom feeds, rewrites `news.html`, `feed.xml`, sitemap lastmod; opens a PR that auto-merges if the diff is news files only |
| [`update-calendar.yml`](.github/workflows/update-calendar.yml) | every 6h | Renders the CSOH Google Calendar's public feed into the cards on `calendar.html`; opens a PR that auto-merges if the diff is that page only |
| [`update-resources.yml`](.github/workflows/update-resources.yml) | Mon 14:00 | `claude-code-action` adds 2-3 fresh entries to each of the eight `resources-*.html` category pages. `tools/vet_new_resources.py` then drops any new card whose link does not load or is on `tools/removed_resources.json`. A second job opens the PR from those pages alone; it auto-merges unless the model also changed other files |
| [`resource-suggestion-pr.yml`](.github/workflows/resource-suggestion-pr.yml) | an issue is opened by a person; manual by issue number | Two jobs. The first holds no secret: `tools/resource_issue_to_card.py` reads the issue, does nothing unless it is the Resource Suggestion form, and builds one card from the form's answers for the matching `resources-*.html` category page, or declines. The second checks what the first handed it, then opens a PR that closes the issue when a person merges it, or comments on the issue with the reason no card was built. Nothing approves or merges the PR automatically |
| [`update-counts.yml`](.github/workflows/update-counts.yml) | Mon 07:30, and push to `main` on the files it counts | Recomputes every count on the site from the real cards and refreshes the count share-cards |
| [`normalize-urls.yml`](.github/workflows/normalize-urls.yml) | 1st of month, 08:00 | Deep URL-normalization pass; opens a PR for a human to approve and merge |
| [`site-update-deploy.yml`](.github/workflows/site-update-deploy.yml) | push to `main` on site files | Chained housekeeping commits: SRI, URL safety, normalization, schema, sitemap, previews |

**Deploy**

| Workflow | When | What it does |
|---|---|---|
| [`deploy.yml`](.github/workflows/deploy.yml) | push to `main` on site files | Builds from one commit, publishes active/active to AWS + GCP + Azure behind Cloudflare, keyless OIDC per cloud |
| [`pr-preview.yml`](.github/workflows/pr-preview.yml) | PR opened or updated from a branch in this repo (not forks, and not PRs opened by a bot); approval, changes requested or close; daily sweep | Builds the PR head into its own preview URL on the `csoh-site-preview` Cloud Run service and posts the link as a PR comment; removes it on approval, changes requested or close. Preview images never go to the production image repository. The daily run also carries the `watch-startup` job, which is not about previews: it reports workflow runs that GitHub rejected at startup (see below) |

**PR quality gates**

| Workflow | When | Blocks the PR? |
|---|---|---|
| [`lint.yml`](.github/workflows/lint.yml) | every PR, and push to `main` | Yes. Six jobs: `actionlint`, `ruff`, `yamllint`, the workflow-secret audit, the dark-mode mirror check, and the self-tests of the tools the job lists, mostly the ones that handle text from outside the repository |
| [`validate-html.yml`](.github/workflows/validate-html.yml) | every PR; push to `main` when HTML, Markdown, or a gate's inputs change; Mon 07:00 | Yes, with a PR comment. The W3C's HTML checker (the Nu Html Checker, run from a version-pinned jar whose checksum is verified) plus the repo gates listed in the workflow file |
| [`check-url-safety.yml`](.github/workflows/check-url-safety.yml) | every PR (the scan runs when HTML changed); Mon 06:30 | Yes. It fails on an unsafe link: a destination on the blocklist (redirects are followed first), a scheme other than http(s), or an address that cannot be read. Shortener domains, lookalike hostnames, throwaway TLDs and raw-IP hosts are listed in the report and do not fail the check |
| [`check-broken-links.yml`](.github/workflows/check-broken-links.yml) | PRs that touch `**.html` or `**.tf`, and Mon 06:00 | No. lychee crawl; findings go to the weekly tracking issue and nothing is posted on the PR |
| [`security-impact-review.yml`](.github/workflows/security-impact-review.yml) | PRs from anyone who is not the repo owner or `csoh-ci`; manual by PR number | No. Deterministic triage via [`tools/pr_security_triage.py`](tools/pr_security_triage.py) sets the verdict, an advisory review layer cannot change it, and both are posted as one PR comment. The run goes red, but it is not a required check |

**Periodic audits (report-only, never edit the site)**

| Workflow | When | Where the report lands |
|---|---|---|
| [`check-pagespeed.yml`](.github/workflows/check-pagespeed.yml) | Mon 14:00 | Row in `seo-audits/SCORECARD.md`; issue on regression |
| [`run-seo-audit.yml`](.github/workflows/run-seo-audit.yml) | Mon 14:15 | Row in `seo-audits/SCORECARD.md` + `seo-audits/YYYY-MM-DD.md`; issue on regression |
| [`check-meeting-staleness.yml`](.github/workflows/check-meeting-staleness.yml) | Mon 15:00 | Sticky issue labeled `meeting-staleness` |
| [`check-reading-list-staleness.yml`](.github/workflows/check-reading-list-staleness.yml) | 1st of month, 07:00 | Sticky issue labeled `reading-list-staleness` |
| [`check-conference-staleness.yml`](.github/workflows/check-conference-staleness.yml) | 1st of month, 14:00 | Sticky issue labeled `conference-staleness` for stale "Next:" dates on `conferences.html` |

### Site Housekeeping Workflow

**Workflow file:** `.github/workflows/site-update-deploy.yml`

**Triggers on pushes to `main` when these files change:**
- `**.html`. Note the double `*`: GitHub's `*` does not match `/`, so `'*.html'`
  would mean *root-level pages only* and a commit touching just `breaches/`,
  `meetings/`, `portfolio/`, `homelab/` or `howto/` would never trigger the
  workflow. That failure is silent: nothing errors, the push looks fine, and the
  change waits for the next unrelated commit.
- `style.css`, `search.css`, `breach-timeline.css`, `noscript.css`, `countdown.css`
- `main.js`, `theme.js`, `chat-resources.js`, `meetings.js`, `glossary.js`, `card-finder.js`, `page-finder.js`, `404.js`, `resources-hub.js`, `search-init.js`, `countdown.js`
- `resources-index.json`, `glossary-usage.json`, `vendor/**`, `fonts/**`, `chat-screenshots/**`, `img/**`
- `update_sri.py`, `csoh.ics`, `tools/sync_next_session.py`
- Manual trigger via the GitHub Actions tab

Re-derive the published set with `./tools/stage_site.sh /tmp/dist && find /tmp/dist -maxdepth 1`
when you add a file, and add it to `deploy.yml`'s filter, and to this one when a
housekeeping step acts on it. Widening a filter is always the safe direction: a
superfluous pattern costs one redundant deploy of identical bytes, a missing one
costs a change that never goes live.

**What it does (housekeeping only; the actual deploy is `deploy.yml`):**
- Runs as separate jobs, so the machine that follows links and loads other sites' pages never holds the key that can push. `check-links` and `capture-previews` name no secret; `commit-housekeeping` checks what they hand over and makes every commit. Why is in [SECURITY.md](SECURITY.md#outside-content-with-no-model-update-newsyml-and-normalize-urlsyml)
- Updates SRI hashes and cache-busting tags if CSS/JS changed (using `update_sri.py`)
- Checks URL safety, and stops everything after the SRI commit if unsafe URLs are detected (using `check_all_site_urls.py`)
- Normalizes URLs: strips tracking parameters, upgrades HTTP to HTTPS, resolves redirects (using `normalize_urls.py`)
- Regenerates the `VideoObject` JSON-LD on `presentations.html` (using `update_presentations_schema.py`)
- Syncs each recorded session's link and video schema onto its recap (using `sync_recap_videos.py`)
- Stamps the next session date (using `sync_next_session.py`)
- Rebuilds the meetings.html search index
- Copies the cloud headlines from `news.html` into `news-archive.html` and drops the ones older than its limit (using `sync_news_archive.py`)
- Refreshes `<lastmod>` dates in `sitemap.xml` from git history (using `update_sitemap.py`)
- Checks that every news source has an on-disk banner image (using `check_news_banners.py`)
- Generates preview images for new cards on the card pages (using `generate_preview.py`)
- Optimizes generated images, generates their WebP siblings, and makes each card's image follow `preview-mapping.json`, adding the image to a card that has none. It then wraps each card image that has a WebP sibling in `<picture>` (using `wrap_img_webp.py`)
- Each step that mutates files commits the change back to `main` with a CI-skip marker, so the next workflow run sees fresh state

**Why this is separate from the deploy:** these housekeeping commits carry a CI-skip marker, so they do NOT trigger `deploy.yml` (that would loop). `deploy.yml` runs independently from the original content push that started this workflow; the housekeeping commits land in `main` and ship with the next deploy. Splitting them keeps each workflow's responsibility narrow. New preview images are the one exception, because the deploy cannot regenerate them: when housekeeping pushes previews, its `redeploy-for-previews` job starts `deploy.yml`.

**The two workflows run at the same time, and the deploy re-derives what it
can so that nothing is lost.** Both start on the same push, in different
concurrency groups. Housekeeping then commits with a CI-skip marker, so anything
it generated missed the publish that triggered it. The deploy therefore derives
what it can for itself: its build re-stamps SRI, rebuilds both search indexes,
regenerates the presentations `VideoObject` schema and the recap recording
links, and stamps the next session date before staging, so `dist/` is
self-consistent whichever workflow finishes first. `update_sitemap.py` is deliberately **not** run in the deploy: it reads
commit dates from `git log`, and on the deploy's shallow checkout every path
would resolve to the same commit and every date would come back identical, a
plausible wrong answer and not an error. It stays in housekeeping, where the
clone is already deep, and its output ships with the next deploy.

**News updates** are handled by a separate scheduled workflow (`update-news.yml`) that runs every 3 hours and creates a PR with new articles. Once merged, the housekeeping workflow runs against the new content, and `deploy.yml` ships it. It runs as two jobs: `fetch-feeds` reads the feeds and holds no secret, and `open-pr` takes `news.html`, `feed.xml` and `sitemap.xml` from it by name and opens the pull request. Why is in [SECURITY.md](SECURITY.md#outside-content-with-no-model-update-newsyml-and-normalize-urlsyml).

### Standalone URL Normalization Workflow

**Workflow file:** `.github/workflows/normalize-urls.yml`

Housekeeping runs the URL normalization on each push that changes site files and commits the result straight to `main`. A **standalone monthly workflow** runs the same script and opens a pull request instead. Both read the pages at the repository root only; links on pages in subdirectories such as `breaches/` and `meetings/` are not normalized:

- **Schedule:** Monthly on the 1st at 08:00 UTC (also available via manual trigger)
- **What it does:**
  - Checks URL safety first, and stops if unsafe URLs are found
  - Strips tracking parameters (`utm_*`, `fbclid`, `gclid`, `msclkid`, etc.)
  - Upgrades HTTP links to HTTPS
  - Rewrites a link that redirects permanently (301 or 308) to the address it ends on
- **Output:** Creates a PR with a detailed report of all changes, left un-approved for a human to review and merge
- **Two jobs:** `normalize` requests the links and holds no secret. `open-pr` takes the rewritten root pages from it and opens the pull request, for the reason given in [SECURITY.md](SECURITY.md#outside-content-with-no-model-update-newsyml-and-normalize-urlsyml)

**Full docs:** See [tools/UPDATE_SRI_README.md](tools/UPDATE_SRI_README.md), [tools/GENERATE_PREVIEW_README.md](tools/GENERATE_PREVIEW_README.md), [tools/UPDATE_NEWS_README.md](tools/UPDATE_NEWS_README.md), and [tools/CHECK_URL_SAFETY_README.md](tools/CHECK_URL_SAFETY_README.md)

### Multi-Cloud Deploy Workflow

**Workflow file:** `.github/workflows/deploy.yml`

Builds the site from one commit, then publishes it active/active to three cloud origins behind Cloudflare. This is the workflow that actually publishes csoh.org to production.

**Triggers on pushes to `main` when these files change:** everything that is
published, plus what the build reads:
- The pages and assets `site-update-deploy.yml` watches (`**.html`, CSS, JS, `resources-index.json`, `glossary-usage.json`, `vendor/**`, `fonts/**`, images, screenshots, `csoh.ics`)
- `slides/**`, the deck PDFs. Housekeeping does not watch them, because none of its steps acts on a PDF
- `feed.xml`, `recaps.xml`, `whats-new.xml`, `sitemap.xml`, `robots.txt`, `llms.txt`, `humans.txt`, `manifest.json`, `security.txt`, `.well-known/**`
- `meetings-search-index.json`, `preview-mapping.json`, `kill-chains.json`, `kill-chains.schema.json`, `email-screenshots/**`, and `search-synonyms.json` (a build *input* to the search index and not a published file, but an edit to it still has to reach production)
- The five images that live at the repo root and not under `img/`: `favicon.png`, `banner.png`, `banner.webp`, `apple-touch-icon.png`, `apple-touch-icon-precomposed.png`. `img/**` does not reach them, so they are listed by name
- `Dockerfile`, `nginx.conf`, `nginx-security-headers.conf`, `infra/**`, `tools/stage_site.sh`, `tools/site-publish.filter`, and `.github/workflows/deploy.yml` itself
- The tools the build runs: `tools/build_search_index.py`, `tools/build_meetings_search_index.py`, `tools/sync_next_session.py`, `tools/sync_recap_videos.py`, `tools/update_presentations_schema.py`, `tools/jsonld_safe.py`
- Manual trigger via the GitHub Actions tab

**Deliberately not a trigger:** `search-index.json`. It is published, but the
build job regenerates it from site content on every run, so a commit is never
the reason it needs to ship.

**What it does: validate, build, fan out, then verify:**
- **validate** and **build** run side by side. The publish jobs wait for both, so a
  bad commit still fails before anything is published, and the gate's runtime overlaps the staging.
- **build:** stamps the next session date, rebuilds both search indexes, regenerates the presentations schema and the recap recording links, re-stamps SRI, and runs `tools/stage_site.sh` to produce `dist/` (the public file set, as `tools/site-publish.filter` defines it), uploaded as an artifact with `include-hidden-files: true`. **Only AWS and Azure consume that artifact.** GCP builds its container from a fresh checkout instead. The Dockerfile's first stage runs the same `tools/stage_site.sh`, so one filter decides what is public on all three origins.
- **publish-aws:** assumes an IAM role via OIDC, skips objects whose MD5 already matches the S3 ETag (`tools/prepare_s3_sync.py`), then `aws s3 sync --delete` to the private bucket, and invalidates CloudFront. Assets still upload before HTML.
- **publish-azure:** logs in via an Entra federated credential (OIDC), `az storage blob sync` into the `$web` static-website container.
- **publish-gcp:** builds the `Dockerfile` (a digest-pinned nginx alpine-slim image + `apk upgrade`), Trivy-scans (fails on fixable HIGH/CRITICAL), pushes the image to Artifact Registry, and deploys a Cloud Run revision pinned to the image digest. The scan runs **before** the push and the deploy, so a failing image is never published. When the commit's image is already in Artifact Registry (a commit promoted from QA, or a re-run), the job pulls that image, scans it and deploys it without building again. Auth is Workload Identity Federation, with no stored key.
- **purge-cloudflare:** runs only after all three origins are updated, clears the edge cache, then asserts the live site back against the repo. It re-derives every versioned asset's SRI hash from what the edge and each of the three origins serve, runs [`tools/check_edge_headers.py`](tools/check_edge_headers.py) to compare the security headers at the edge, at the CloudFront origin and at the Cloud Run origin against `infra/terraform/cloudflare/rules.tf`, and checks the `robots.txt` served by the edge and by each origin against the repo ([`tools/check_robots_parity.py`](tools/check_robots_parity.py)). Any mismatch fails the deploy. The header check exists because the Cloudflare ruleset carries `ignore_changes = [rules]`, so a header edit can pass `terraform apply` cleanly and ship nothing.

Every cloud uses **keyless OIDC**: there are no long-lived cloud credentials in the repo, and each cloud's trust is pinned to an exact `sub` claim naming a GitHub environment, so a job without `environment: production` cannot authenticate at all. Non-secret resource IDs come from repo Variables (see [infra/README.md](infra/README.md)).

**Edge in front of all three origins:** Cloudflare (Free plan + Load Balancing add-on) terminates TLS, caches, runs the WAF (free managed ruleset), sets security headers, applies legacy redirects, and load-balances active/active across the origins with health-check failover.

**Full architecture, cost, and cutover runbook:** [infra/README.md](infra/README.md). The full security walkthrough is the public teaching page [cloud-deployment.html](https://csoh.org/cloud-deployment.html). Security model and rotation: [SECURITY.md, Deployment Security](SECURITY.md#deployment-security).

### QA Staging Site

`qa.csoh.org` is a staging copy of the site, deployed from the **`qa` branch** to a
second Cloud Run service by `deploy-qa.yml`. `main` means production and
deploys the moment anything lands on it. QA is an addition, not a
redirection. Promotion is **Actions → Promote QA to production**
(`promote-qa.yml`), which fast-forwards `main`.

Work on QA in the `../csoh-qa` worktree, which stays permanently on `qa` (create
it once with `git worktree add ../csoh-qa qa`). Do not `git switch qa` in the
main checkout: several sessions share it, and switching moves all of them
mid-task.

Four things here are deliberate and look like mistakes:

- **`deploy-qa.yml` has no `paths:` filter, on purpose.** A third filter to keep
  in step with the other two is a third chance to repeat the `'*.html'` bug
  described above. `promote-qa.yml`'s "was this commit actually QA-tested?" gate
  also depends on every push to `qa` producing a run, so a filter would make
  filtered-out commits unpromotable.
- **The QA container config must stay identical to production's.** Promotion
  reuses the image QA built, from the shared Artifact Registry repo. A QA-only
  container setting silently turns promotion back into a rebuild. Anything
  QA-specific belongs at the Cloudflare edge.
- **QA is deliberately outside the load-balancer pool.** Pool membership means
  being health-checked around the clock, and a service that is always being
  probed never scales to zero.
- **The Host rewrite is a Worker, not an Origin Rule.** Cloud Run picks a service
  by `Host`, and Host Header Override is a paid-plan feature this zone does not
  have. The entitlement is checked at apply and not at plan, so the config
  validates and plans cleanly and then fails.

`qa.csoh.org` sits behind Cloudflare Access, but its origin's `*.run.app`
hostname is publicly reachable exactly as production's is. Access is not a
secrecy boundary, so do not stage anything there that would harm you if read early.

**Full docs**, including the Cloudflare token permission groups and the
registry race between the two deploy workflows:
[.github/workflows/QA_PIPELINE_README.md](.github/workflows/QA_PIPELINE_README.md).

### Setup Note

Workflows authenticate to GitHub via a **GitHub App** (`csoh-ci`) that mints short-lived (~1h) installation tokens inside the job that writes, plus a small fine-grained PAT (`CSOH_PAT`) used only to approve App-opened PRs (GitHub blocks self-approval). The full model (App config, ruleset bypass, why one PAT remains) is documented in [SECURITY.md, CI/CD Authentication](SECURITY.md#cicd-authentication). Setup / rotation steps for the PAT are in [tools/UPDATE_NEWS_README.md](tools/UPDATE_NEWS_README.md#setup-requirements).

`deploy.yml` does *not* use the GitHub App. It authenticates to each cloud via keyless OIDC (GCP Workload Identity Federation, an AWS IAM role, an Azure Entra federated credential) and only needs the auto-injected `GITHUB_TOKEN` (with `id-token: write` for the OIDC exchanges). There is no cloud-side credential to set up or rotate for any of the three.

### Weekly SEO Monitoring Workflows

Two complementary workflows run every Monday around 14:00 UTC to keep `seo-audits/SCORECARD.md` current without manual cadence. Both follow the same csoh-ci App + `CSOH_PAT` pattern as `update-news.yml`: PR-based update, auto-approved, auto-merged. The deploy and site-housekeeping workflows have path filters that do not match `seo-audits/`, so SCORECARD-only changes don't trigger a redeploy. Both file a tracking issue (label `regression`) when the new row is worse than the previous one. For PageSpeed that is any drop in Accessibility, Best Practices or SEO, or a Performance drop of 10 points or more that lands below 75. For the structural audit it is an overall score down by 2 points or more, or a higher number of critical issues.

**`check-pagespeed.yml`, Mondays 14:00 UTC**

Runs `tools/check_pagespeed.py` against `https://csoh.org/`, mobile + desktop in parallel, using Google's PageSpeed Insights v5 API. Captures the four Lighthouse category scores (Performance / Accessibility / Best Practices / SEO), lab Core Web Vitals (LCP, CLS, TBT, FCP, Speed Index), and for any category < 100 the specific failing audit IDs plus the failing DOM nodes' CSS selectors. A first job makes the calls and holds only the API key. A second job checks the row it produced, appends it to the PageSpeed Insights table in SCORECARD.md and opens the pull request. Requires `PSI_API_KEY` repo secret (free key from [console.cloud.google.com/apis/credentials](https://console.cloud.google.com/apis/credentials), restricted to "PageSpeed Insights API").

**`run-seo-audit.yml`, Mondays 14:15 UTC**

Runs `tools/run_seo_audit.py`, a deterministic structural SEO audit across every indexable HTML page, plus `robots.txt`, `sitemap.xml`, `manifest.json` and `feed.xml`. It checks titles and descriptions (length and duplicates), canonical, social cards, heading order, JSON-LD validity, image dimensions and lazy loading, page weight, unlinked pages, and sitemap agreement. Writes a per-day report under `seo-audits/YYYY-MM-DD.md` and appends a row to the Internal SEO audit table. Stdlib-only, no API costs, no LLM calls.

What the script can't judge (search intent, content depth, internal-linking strategy) is covered by the [weekly SEO review](docs/weekly-seo-review.md), which reads a few pages in depth each week.

**Full docs:** [tools/CHECK_PAGESPEED_README.md](tools/CHECK_PAGESPEED_README.md), [tools/RUN_SEO_AUDIT_README.md](tools/RUN_SEO_AUDIT_README.md).

### Monthly Reading-List Staleness Check

**Workflow file:** `.github/workflows/check-reading-list-staleness.yml`

Once a month, `tools/check_reading_list_staleness.py` walks every podcast / blog / newsletter / YouTube channel on `cloud-security-reading-list.html`, discovers its RSS/Atom feed, and flags anything whose newest post is older than the threshold. A source that fails with a timeout, HTTP 429 or a 5xx is checked again. A YouTube channel whose feed still fails is dated from the age of the newest upload on its Videos page. The reading list is hand-curated and opinionated, so this workflow **never edits the page**. It only opens (or updates) a single tracking issue with the report for a human to act on.

**Full docs:** [tools/CHECK_READING_LIST_STALENESS_README.md](tools/CHECK_READING_LIST_STALENESS_README.md).

### The other two staleness checks

Same shape, different content, and neither one edits the site either. Each opens or refreshes exactly one sticky issue:

- **`check-meeting-staleness.yml`** (Mondays 15:00 UTC) runs `tools/check_meeting_staleness.py` and files an issue labeled `meeting-staleness` when the newest recap page in `meetings/` is more than 14 days old, which is two missed Fridays. It catches an ingest that quietly stopped working, which no other check would notice.
- **`check-conference-staleness.yml`** (1st of the month, 14:00 UTC) runs `tools/check_conference_staleness.py` over the "Next:" dates on `conferences.html` and files an issue labeled `conference-staleness` for any that have passed. Conference dates rot in place: the link still resolves, so lychee stays quiet, but the page is advertising an event that already happened. It also scans the *visible text* of cards marked `ongoing` or `TBA`, whose `data-next-date` is deliberately never compared against today, so a past date in the visible text is still caught.

Both are deliberately `paths:`-filtered so that editing the content they watch does *not* re-trigger them. Only the script and the workflow file do.

### Workflow runs rejected at startup

GitHub can refuse a workflow before any job starts, for example when an Actions policy does not allow its trigger. The run ends as `startup_failure` with no jobs, no log and no comment, so the workflow cannot report it. The `watch-startup` job in `pr-preview.yml` (daily) runs `tools/check_workflow_startup.py` over the run list of every workflow and keeps one sticky issue labeled `workflow-startup`. The issue lists each rejected run with a link to its page, where the reason is, and closes itself when the report reads OK. It matters most for `security-impact-review.yml`: a run rejected there is a pull request that got no security review.

### Mobile Layout Check

**Workflow file:** `.github/workflows/check-mobile-layout.yml`

Starts on every pull request, on pushes to `main` that change HTML, CSS, JavaScript or the checker, on Mondays at 07:20 UTC, and by hand. On a pull request that changes nothing the layout depends on, it passes in a few seconds without opening a browser. Otherwise `tools/check_mobile_layout.py` serves the repo, opens the pages in its `DEFAULT_PAGES` list in headless Chromium at phone width (390x844), and fails when:

- a stylesheet did not load, or the browser refused one under SRI
- the page scrolls sideways
- with the hamburger menu open, a nav link falls outside the screen, a tap target is under 40px tall, or the rows of a dropdown do not line up
- the hero heading overflows

Its pull request trigger has no `paths:` filter so that it can be a required check: a workflow that a filter leaves out never starts and never reports, and a required check that never reports leaves the pull request waiting. It is separate from `validate-html.yml` because a change to `style.css` alone can break the menu without touching any HTML. To run it locally: `python3 tools/check_mobile_layout.py`, with `--screenshots DIR` to keep a picture of each page.

### Meeting Recap Workflows

**Workflow files:** `.github/workflows/publish-recaps.yml` and `.github/workflows/rebuild-recaps.yml`

- **`publish-recaps.yml`** (Saturdays 15:00 UTC, or by hand) pulls the Zoom AI Companion summary for every Friday session that is not yet on the site, so a missed week is picked up by the next run. `tools/backfill_zoom_summaries.py` turns each summary into a recap page, and `tools/rebuild_recaps.py --downstream` refreshes everything generated from the recap archive. That job holds the Zoom credentials and nothing that can push. A second job takes the changed files (`tools/rebuild_recaps.py --take`) and opens one pull request on the branch `publish-meeting-recaps`. Nothing approves or merges that pull request automatically: Zoom mis-hears names and states contested claims as fact, so a person reads each recap first. It needs the `ZOOM_ACCOUNT_ID`, `ZOOM_CLIENT_ID` and `ZOOM_CLIENT_SECRET` repo secrets and fails without them.
- **`rebuild-recaps.yml`** runs when a push to that branch changes a source file, `meetings/src/YYYY-MM-DD.md`, or by hand. It runs `tools/rebuild_recaps.py` and then `tools/generate_meeting_og_images.py`, which between them render the recap page, its card on `meetings.html`, `recaps.xml`, the meetings search index, the session blocks on topic pages and the social card from the source. It pushes the result back as one commit. The reviewer edits the source file and never the generated HTML.

The recipe for a reviewer is under [Adding a New Meeting Recap](#adding-a-new-meeting-recap).

### Weekly Documentation Review

**Workflow file:** `.github/workflows/weekly-docs-review.yml`

Every Monday at 15:00 UTC, or by hand, it reviews a slice of the site against [docs/EDITORIAL_STANDARDS.md](docs/EDITORIAL_STANDARDS.md). The slice is a capped list built in shell, so the model never picks its own scope: a short list of pages that are always reviewed, this week's share of a rotation that reaches every page of the site, and the most recently changed pages for as long as there is room under the cap. The run log says which share it took and how many weeks one pass over the site takes. Its jobs run in this order:

- **carry-forward** reads what the last run left: open findings, edits waiting in an open pull request, and findings a person declined.
- **judgment** is a model that reads the slice and the web and writes one report. Because it reads pages it does not control, it has no tool that edits and no credential that writes to the repo.
- **fix** is two more model sessions with no web access. The first proposes each edit as data (a page, the exact text to replace, the replacement). The second sees only the finding and both versions, and passes or fails each one.
- **open-pr** runs no model. `tools/docs_review.py` applies the edits that passed, one finding at a time, with the site gates after each, and opens or refreshes one pull request on the branch `docs-review/weekly`.

What could not be fixed is a checklist in the pull request description. Ticking an item declines it for good; the rest carry over to the next week. The pull request is never approved or merged automatically, and the branch is rebuilt on `main` every week, so do not push your own commits to it. A week with nothing to edit opens no pull request. Treat every finding as unverified until you have checked its `Source:` line. A push to `main` that changes the review's scripts, the editorial standard or the workflow file runs a different job, **mechanical**, which opens a small pull request with the date fixes `tools/check_docs_consistency.py --fix` makes by rule.

**Full docs:** [tools/DOCS_REVIEW_README.md](tools/DOCS_REVIEW_README.md) and [tools/DOCS_CONSISTENCY_README.md](tools/DOCS_CONSISTENCY_README.md).

## 🔍 SEO & Search Optimization

CSOH is engineered for organic discovery across traditional search (Google, Bing), AI search/answer engines (ChatGPT, Perplexity, Claude, Gemini), and social previews (LinkedIn, Twitter/X, Slack). The site uses no third-party scripts and no cross-site tracking, just clean semantic HTML, structured data, disciplined metadata, and a cookieless page-view counter (GoatCounter) whose script is served from this site.

### Schema.org structured data (<!--count:schema_types_floor-->40+<!--/count--> types)

**Page-level schema.** Each page declares what kind of thing it is:
- ✅ **Article** / **NewsArticle**: pillar pages and the news index, with `datePublished`, `dateModified`, `author`, `publisher`
- ✅ **HowTo** + **HowToStep**: step-by-step content (the learning path, the home lab guide, AI learning)
- ✅ **Course** + **CourseInstance**: learning-path roadmap and certifications comparison (Google Course rich result eligible)
- ✅ **FAQPage** + **Question** / **Answer**: <!--count:faq_pages-->82<!--/count--> pages with structured Q&A for featured snippets
- ✅ **CollectionPage**: resource hub pages eligible for sitelinks rich results
- ✅ **Event** + **VirtualLocation** + **Schedule**: weekly Friday Zoom session
- ✅ **VideoObject**: each YouTube talk on `presentations.html` and meeting recaps
- ✅ **DefinedTermSet**: the glossary, with <!--count:glossary_terms-->553<!--/count--> individual terms

**Entity schema.** Who/what is responsible for the content:
- ✅ **Organization**: CSOH itself, with founding date, contact point, sameAs links, search action
- ✅ **Person** + **ProfilePage**: founder bio with `jobTitle`, `worksFor`, `founder`, `knowsAbout`, `sameAs`
- ✅ **Author attribution**: pillar articles credit the Person via `@id` reference (E-E-A-T signal)
- ✅ **ItemList**: certifications comparison, news listings, and resource directories
- ✅ **BreadcrumbList**: navigation hierarchy on all but a few top-level pages (the home page, glossary, FAQ, topic map and policy pages are among those without one)

### Author authority (E-E-A-T)

- ✅ Dedicated bio page at `/about-shawn-nunley.html` with full Person schema
- ✅ Visible "About the author" card at the bottom of all pillar articles (<!--count:author_card_pages-->147<!--/count--> pages and counting)
- ✅ Visible byline + footer "Founded by" link site-wide
- ✅ `rel="author"` on every author link
- ✅ `sameAs` external profile links (LinkedIn, GitHub, csoh.org)

### Discoverability

- ✅ **`sitemap.xml`**: <!--count:sitemap_urls-->550<!--/count--> URLs, `<lastmod>` refreshed from git commit dates by the housekeeping workflow after a push to `main`, not by the deploy ([tools/update_sitemap.py](tools/update_sitemap.py))
- ✅ **`robots.txt`**: Allow: / for all major crawlers, plus explicit allow-rules for 21 AI/LLM bots (GPTBot, ClaudeBot, PerplexityBot, Google-Extended, Applebot-Extended, CCBot, MistralAI-User, Cohere, etc.)
- ✅ **RSS feed** (`feed.xml`) for the news aggregator
- ✅ **`humans.txt`** for human-readable credits, linked via `<link rel="author">`
- ✅ **`security.txt`** (RFC 9116) for vulnerability disclosure, at both `/.well-known/security.txt` and `/security.txt`
- ✅ Site-wide **canonical URLs** to consolidate ranking signals
- ✅ **Glossary cross-linking**: first occurrence of each of <!--count:glossary_terms-->553<!--/count--> terms auto-linked to the glossary across the top-level guides, breach pages, meeting recaps and how-to guides; `homelab/` and `portfolio/` are left out on purpose, and the beginner kill chain pages in `breaches/beginner/` carry only the glossary links written into them by hand ([tools/crosslink_pages.py](tools/crosslink_pages.py))

### Social previews

- ✅ **Open Graph** + **Twitter Card** meta on every indexable page (title, description, type, url, image)
- ✅ **Per-article social images**: <!--count:og_images-->411<!--/count--> unique 1200×630 JPG previews under `img/og/` (top-level pages via [tools/generate_og_images.py](tools/generate_og_images.py), plus `img/og/breaches/`, `img/og/howto/`, `img/og/portfolio/`, and <!--count:meetings-->128<!--/count--> meeting recaps in `img/og/meetings/` via [tools/generate_meeting_og_images.py](tools/generate_meeting_og_images.py)) so each page has its own LinkedIn/Slack/Twitter preview, not a generic site banner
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

- **[Interactive Resource Submission Tool](tools/SUBMIT_RESOURCE_README.md)**: Python script that validates the URL, adds the card and commits on a new branch, ready for a pull request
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
- **Slide decks** (the decks made from the how-to guides, the topic pages and the breach kill chains, and the outlines in `tools/decks/` they are built from): [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).

Linked resources and news articles belong to their owners and are linked with attribution. For commercial licensing, republication or permission to create derivatives, contact the site owner through [about-shawn-nunley.html](https://csoh.org/about-shawn-nunley.html).

Copyright © 2023-2027 Cloud Security Office Hours / Shawn Nunley
