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
| Read the site, not the repository | [csoh.org](https://csoh.org) and its [topic map](https://csoh.org/topics.html) |

## About

Cloud Security Office Hours is a free community founded in February 2023. We meet on Zoom every Friday at 7am Pacific, share what we are learning, and maintain this site.

Everything on the site is free. It sets no cookies, runs no cross-site trackers and carries no advertising or sponsored content. The only analytics is GoatCounter, a page-view counter that uses no cookies. Hosting is offset by optional donations.

## Community and support

- **Join:** sign up at [csoh.kit.com](https://csoh.kit.com/39feb4f397) for the weekly Zoom link. The [Community page](https://csoh.org/community.html) covers the chat between Fridays.
- **Follow:** the news feed at [csoh.org/feed.xml](https://csoh.org/feed.xml). The [RSS page](https://csoh.org/rss.html) explains how to subscribe.
- **Ask:** email admin@csoh.org, open a [GitHub issue](https://github.com/CloudSecurityOfficeHours/csoh.org/issues), or bring the question to a Friday session.
- **Report a security problem:** see [SECURITY.md](SECURITY.md) and the [security policy](https://csoh.org/security-policy.html). Please do not open a public issue.
- **Support the project:** star the repository, share it, contribute, or [donate](https://buymeacoffee.com/csoh). Donations are optional.
- **Policies:** [Code of Conduct](https://csoh.org/code-of-conduct.html) and [Privacy Policy](https://csoh.org/privacy.html).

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

## License

This project uses three licenses, set out in [LICENSE](LICENSE):

- **Code** (HTML markup, CSS, JavaScript, Python, shell scripts, configuration): the MIT License.
- **Editorial content** (articles, guides, glossary entries, breach reconstructions, resource descriptions): [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/). You may share it with attribution. Commercial use and derivative works need permission.
- **Slide decks** (the decks made from the how-to guides and the breach kill chains, and the outlines in `tools/decks/` they are built from): [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).

Linked resources and news articles belong to their owners and are linked with attribution. For commercial licensing, republication or permission to create derivatives, contact the site owner through [about-shawn-nunley.html](https://csoh.org/about-shawn-nunley.html).

Copyright © 2023-2026 Cloud Security Office Hours / Shawn Nunley
