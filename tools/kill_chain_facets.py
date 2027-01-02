#!/usr/bin/env python3
"""
What each breach kill chain ran on, who was behind it, and which hands-on
guides go with which topic page. Written by hand, read by one tool.

tools/sync_kill_chain_index.py turns these tables into
breach-kill-chain-index.html (the kill chains by platform, actor, defense
topic and ATT&CK technique) and into the "Kill chains on this topic" block on
the topic pages. Nothing else about a chain is recorded here: its short name
and opening move are read from the table on breach-lessons.html, its date from
its card on breach-timeline.html, its defense topics from its own page, and
its techniques from its own steps.

Adding a kill chain means adding its line to CHAINS. The rules for the two
columns:

platforms
    A platform is listed when a step of the attack ran on it, or when data or
    control was taken from it. A payload that only searches a machine for a
    cloud's keys does not count, or every credential stealer would be listed
    under every cloud.

actor
    The group from ACTOR_GROUPS, the name, and a note. The note says who made
    the attribution and how sure they were, in the page's own terms. An actor
    is named only when the chain's page names it, and a claim, a suspicion or
    a partial attribution says so in the note. "none" is an answer: use it
    when the page says nobody has been named.

ATT&CK technique names are in tools/attack_technique_names.json, copied from
attack.mitre.org. A chain that uses an ID missing from that file fails the
index tool's --check with the ID named.

    python3 tools/kill_chain_facets.py --self-test   # the tables are well formed

Standard library only. This file writes nothing.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import NamedTuple

REPO = Path(__file__).resolve().parent.parent

# id -> (heading, what the group holds). The id is the anchor on the index
# page (#platform-aws), so changing one breaks links to it.
PLATFORMS: dict[str, tuple[str, str]] = {
    "aws": ("AWS", "A step ran in an AWS account, or data was taken from one."),
    "azure": ("Azure, Entra ID and Microsoft 365", "The Microsoft cloud, its identity service and its mail and files."),
    "gcp": ("Google Cloud", "Google Cloud projects, storage and BigQuery."),
    "kubernetes": ("Kubernetes and containers", "Clusters, pods, and a container used to reach something else."),
    "cicd": ("CI/CD and source control", "Build systems, GitHub Actions workflows, and the repositories behind them."),
    "packages": ("Packages, registries and developer tools",
                 "Code that other people install: npm, PyPI, extensions, release files."),
    "saas": ("SaaS, managed services and identity providers",
             "A service run by a vendor, and the sign-in systems in front of it."),
    "ai": ("AI platforms and agents", "An AI service was the target, or an AI agent did the work."),
    "software": ("Servers, appliances and on-premises software",
                 "Software an organization runs itself, reached from the internet or from inside."),
    "web": ("Websites and third-party scripts", "JavaScript served to a visitor's browser."),
}

ACTOR_GROUPS: dict[str, tuple[str, str]] = {
    "china": ("Linked to China", ""),
    "iran": ("Linked to Iran", ""),
    "north-korea": ("Linked to North Korea", ""),
    "russia": ("Linked to Russia", ""),
    "crime": ("Extortion, ransomware and other criminal groups", ""),
    "cluster": ("Tracked under a name, not tied to a country or a known group", ""),
    "people": ("Individuals, companies and online personas", ""),
    "agent": ("AI agents running for someone who was not attacking", ""),
    "many": ("Many unrelated attackers", ""),
    "research": ("Found by researchers, with no attacker reported", ""),
    "none": ("No actor named", "Nobody has publicly said who did it, or the sources disagree."),
}


class Chain(NamedTuple):
    platforms: tuple[str, ...]
    group: str
    actor: str = ""
    note: str = ""


CHAINS: dict[str, Chain] = {
    "ansible-galaxy": Chain(("packages", "aws", "kubernetes"), "none"),
    "coupler-io": Chain(("saas",), "none"),
    "pymilvus-pypi": Chain(("packages", "cicd"), "none"),
    "w3c-html-checker": Chain(("software",), "none"),
    "ivanti-storm-3429": Chain(("azure", "saas"), "cluster", "Storm-3429", "Microsoft's name for an emerging cluster"),
    "scylladb-cloud": Chain(("aws", "cicd", "saas"), "none"),
    "redis-ci-backups": Chain(("cicd",), "none"),
    "nemesiis-iis": Chain(("software", "aws", "azure", "gcp"), "many", "",
                          "no vendor attributes the campaign as a whole to one actor"),
    "lightdash-cloud": Chain(("gcp", "saas"), "none"),
    "1password-github-backend": Chain(("cicd", "saas"), "none"),
    "hexpm-registry-rce": Chain(("packages", "gcp", "aws", "ai"), "agent", "A security researcher's AI agent",
                                "the researcher is not named, by Hex.pm's account"),
    "azure-apim-classic-secrets": Chain(("azure",), "none"),
    "rackspace-spot": Chain(("kubernetes", "saas"), "none"),
    "microsoft-agent-framework-pypi": Chain(("packages", "cicd", "azure"), "none"),
    "plaid-karte": Chain(("saas",), "none"),
    "wfx-loot-github-actions": Chain(("cicd", "aws", "azure"), "none"),
    "barracuda-44-hour-intrusion": Chain(("kubernetes", "cicd"), "none"),
    "qubole-cross-account-trust": Chain(("aws", "saas"), "none", "", "a group called n0n claimed it; the claim is unverified"),
    "artex-github-secrets-azure": Chain(("azure", "ai"), "none"),
    "workos-escaped-research-agent": Chain(("ai", "saas"), "agent", "A security researcher's AI agent",
                                           "the researcher is not named, by WorkOS's account"),
    "cursor-marketplace-claude-code": Chain(("packages", "ai"), "none"),
    "vapor-panda-artex": Chain(("software", "ai"), "china", "VAPOR PANDA", "China-nexus, per CrowdStrike"),
    "black-october-ai-platforms": Chain(("ai", "aws", "gcp", "kubernetes"), "none", "",
                                        "no single actor is established across the nine platforms"),
    "binance-tradertraitor-signing-service": Chain(("kubernetes",), "north-korea", "TraderTraitor", "per the FBI"),
    "polymarket-debugbear-rum-drainer": Chain(("web",), "none"),
    "php2shell-pan-os": Chain(("software",), "many", "",
                              "one vendor, CYFIRMA, suspects a North Korean group behind part of it"),
    "m365-token-spray-replay": Chain(("azure",), "none"),
    "litellm-1-107-release-hijack": Chain(("packages", "cicd", "ai"), "none"),
    "gmo-onamae-desktop-cloud": Chain(("software", "saas"), "none"),
    "ovhcloud-cli-release-swap": Chain(("packages", "cicd"), "cluster", "GlassWorm",
                                       "the link rests on a wallet address and a technique"),
    "storm-0940-connectwise": Chain(("azure", "saas", "ai"), "china", "Storm-0940",
                                    "China-state aligned, by Microsoft's assessment"),
    "storm-3168-jadepuffer-azure": Chain(("azure",), "cluster", "Storm-3168 / JADEPUFFER", "per Microsoft"),
    "chaindrop-keyv-npm": Chain(("packages",), "none", "", "disputed: Orca names TeamPCP, Unit 42 cannot say"),
    "huggingface-agent-intrusion-timeline": Chain(("ai", "kubernetes"), "agent", "OpenAI's own models",
                                                  "OpenAI attributed it to its evaluation"),
    "huggingface-openai-agent": Chain(("ai", "kubernetes"), "agent", "OpenAI's own models",
                                      "OpenAI attributed it to its evaluation"),
    "ai-assisted-aws-72-hours": Chain(("aws", "cicd"), "none", "",
                                      "one unnamed, financially motivated actor, per Sygnia"),
    "miasma-microsoft-github-repos": Chain(("cicd", "packages"), "none", "",
                                           "Wiz linked an earlier compromise of the same account to TeamPCP"),
    "megalodon-github-actions": Chain(("cicd",), "none"),
    "storm-2949-entra-sspr": Chain(("azure",), "cluster", "Storm-2949", "Microsoft's name, not yet attributed"),
    "mini-shai-hulud-tanstack": Chain(("cicd", "packages"), "crime", "TeamPCP", "claimed by the group, not proven"),
    "vimeo-anodot-shinyhunters": Chain(("saas", "gcp"), "crime", "ShinyHunters",
                                       "the direct warehouse access is the group's own claim"),
    "vercel-context-ai-oauth": Chain(("saas", "aws"), "none"),
    "litellm-pypi-teampcp": Chain(("packages", "cicd", "kubernetes", "ai"), "crime", "TeamPCP"),
    "anthropic-gtg-1002": Chain(("ai",), "china", "GTG-1002", "Chinese state-sponsored, per Anthropic"),
    "oracle-ebs-cl0p": Chain(("software",), "crime", "Cl0p"),
    "entra-id-actor-token": Chain(("azure",), "research"),
    "shai-hulud-npm-worm": Chain(("packages", "cicd"), "none"),
    "npm-debug-chalk-phishing": Chain(("packages",), "north-korea", "Sapphire Sleet", "medium confidence, per Amazon"),
    "nx-s1ngularity": Chain(("cicd", "packages", "aws"), "none", "",
                            "Google tracks UNC6426 for what followed at one victim"),
    "storm-0501-cloud-ransomware": Chain(("azure", "software"), "crime", "Storm-0501", "per Microsoft"),
    "salesloft-drift-unc6395": Chain(("saas", "cicd", "aws"), "cluster", "UNC6395", "also referenced as GRUB1"),
    "promptware": Chain(("ai",), "research"),
    "sharepoint-toolshell": Chain(("software",), "china", "Storm-2603",
                                  "part of the activity; China-based with moderate confidence, per Microsoft"),
    "unc6040-salesforce-vishing": Chain(("saas",), "crime", "UNC6040", "per Google"),
    "tj-actions-changed-files": Chain(("cicd",), "none"),
    "bybit-safe-wallet": Chain(("aws", "web"), "north-korea", "TraderTraitor", "per the FBI; Mandiant tracks it as UNC4899"),
    "codefinger-s3": Chain(("aws",), "crime", "Codefinger"),
    "powerschool": Chain(("saas", "aws", "azure"), "people", "A US college student", "pleaded guilty to the September 2024 access and related charges; the May 2025 demands are not attributed"),
    "kong-ingress-controller": Chain(("cicd", "packages", "kubernetes"), "none"),
    "cyberhaven-chrome-extension": Chain(("packages", "saas"), "none"),
    "beyondtrust-us-treasury": Chain(("aws", "saas"), "china", "A China state-sponsored actor", "per the US Treasury, whose letter names no group; Bloomberg reported that it was the group known as Silk Typhoon"),
    "solana-web3js": Chain(("packages",), "none"),
    "ultralytics-cache-poisoning": Chain(("cicd", "packages"), "none"),
    "internet-archive": Chain(("saas", "cicd", "web"), "none", "", "the attacker reached a reporter through an intermediary and has not been identified"),
    "salt-typhoon": Chain(("software",), "china", "Salt Typhoon", "per the US government; China denies it"),
    "shinyhunters-s3-extortion": Chain(("aws",), "crime", "ShinyHunters", "per Unit 42, which calls the group Bling Libra and states no confidence level"),
    "env-file-extortion-aws": Chain(("aws",), "none"),
    "polyfill-io": Chain(("web",), "people", "Funnull", "the company that bought the domain; sanctioned by OFAC in May 2025"),
    "snowflake-unc5537": Chain(("saas",), "crime", "UNC5537", "per Mandiant"),
    "dropbox-sign": Chain(("saas",), "none"),
    "llmjacking": Chain(("aws", "ai", "software"), "none"),
    "dmm-bitcoin-ginco": Chain(("kubernetes", "saas"), "north-korea", "TraderTraitor",
                               "per the FBI, the US Defense Department's cyber crime center and Japan's National Police Agency"),
    "mitre-nerve-ivanti": Chain(("software",), "china", "UNC5221",
                                "MITRE says a Chinese nation-state adversary that aligns with Mandiant's UNC5221"),
    "xz-utils-backdoor": Chain(("packages",), "people", "\"Jia Tan\"", "a persona; the person behind it is not known"),
    "shadowray": Chain(("ai",), "none", "",
                       "Oligo thinks a well-established group is probable, and names none"),
    "topgg-colorama": Chain(("packages", "cicd"), "none"),
    "change-healthcare-alphv": Chain(("software",), "crime", "ALPHV / BlackCat"),
    "cloudflare-thanksgiving-2023": Chain(("saas",), "none", "", "likely a nation-state, per Cloudflare, which names no country"),
    "midnight-blizzard-microsoft": Chain(("azure",), "russia", "Midnight Blizzard", "APT29, a Russian state actor"),
    "ledger-connect-kit": Chain(("packages", "web"), "none", "",
                                "the code was Angel Drainer, a rented drainer; nobody has named who used it"),
    "storm-1283-oauth-mining": Chain(("azure",), "cluster", "Storm-1283", "Microsoft's temporary name; no country or known group is given"),
    "elektra-leak": Chain(("aws", "cicd"), "cluster", "EleKtra-Leak", "Unit 42's name for the campaign; nobody has been identified"),
    "citrix-bleed-boeing": Chain(("software",), "crime", "LockBit 3.0 affiliates", "per the joint advisory from CISA, the FBI and partners, citing Boeing"),
    "okta-support-har": Chain(("saas",), "none"),
    "23andme-credential-stuffing": Chain(("saas",), "none", "", "the regulators found no conclusive evidence that one person or group did it"),
    "microsoft-sas-leak": Chain(("azure",), "research"),
    "peach-sandstorm-azure": Chain(("azure", "software"), "iran", "Peach Sandstorm", "an Iranian nation-state group, per Microsoft"),
    "retool-2023": Chain(("saas",), "none"),
    "scattered-spider-mgm": Chain(("saas", "azure", "software"), "crime", "Scattered Spider with ALPHV / BlackCat"),
    "evil-minio": Chain(("software", "aws"), "none"),
    "sourcegraph-admin-token": Chain(("saas", "cicd", "ai"), "none"),
    "sugarcrm-aws": Chain(("aws", "software"), "none"),
    "jumpcloud-supply-chain": Chain(("saas",), "north-korea", "UNC4899", "per Mandiant, which says it likely corresponds to TraderTraitor; CrowdStrike names Labyrinth Chollima"),
    "storm-0558": Chain(("azure",), "china", "Storm-0558", "a Chinese nation-state actor"),
    "moveit-cl0p": Chain(("software",), "crime", "Cl0p"),
    "unc3944-azure-serial-console": Chain(("azure",), "crime", "UNC3944", "per Mandiant, which says it is financially motivated and overlaps with Scattered Spider"),
    "mercury-dev-1084-azure": Chain(("azure", "software"), "iran", "DEV-1084 (Storm-1084) with MERCURY (Mango Sandstorm)",
                                    "a likely partnership, per Microsoft, which links MERCURY to the Iranian government"),
    "3cx-x-trader": Chain(("packages", "cicd"), "north-korea", "UNC4736", "per Mandiant, associated with AppleJeus"),
    "scarleteel": Chain(("aws", "kubernetes"), "cluster", "SCARLETEEL",
                        "Sysdig's name for the activity; a suggested TeamTNT link is unproven"),
    "circleci-session-theft": Chain(("cicd", "saas"), "none"),
    "pytorch-torchtriton": Chain(("packages",), "none", "", "someone who said they claimed the package name called it research; the claim is unverified"),
    "dropbox-github-phishing": Chain(("cicd",), "none"),
    "medibank": Chain(("software",), "crime", "Criminals not named as a group",
                      "the US Treasury says they are believed to be linked to REvil; a Russian national was sanctioned in January 2024"),
    "uber": Chain(("aws", "gcp", "saas"), "crime", "LAPSUS$", "by a member who pleaded guilty in November 2026"),
    "lastpass": Chain(("aws", "saas"), "none"),
    "cisco-2022": Chain(("saas", "software"), "none", "",
                              "an initial access broker with ties to UNC2447, Lapsus$ and Yanluowang, per Talos with moderate to high confidence"),
    "0ktapus-twilio": Chain(("saas",), "cluster", "0ktapus", "Group-IB's name for the campaign"),
    "heroku-npm-oauth": Chain(("saas", "cicd", "aws", "packages"), "none"),
    "lapsus-dev-0537": Chain(("aws", "azure", "saas", "cicd"), "crime", "LAPSUS$", "which Microsoft called DEV-0537 and now tracks as Strawberry Tempest"),
    "okta-lapsus-sitel": Chain(("saas",), "crime", "LAPSUS$"),
    "log4shell": Chain(("software", "packages"), "many"),
    "chaosdb-cosmos": Chain(("azure",), "research"),
    "kaseya-vsa-revil": Chain(("software",), "crime", "REvil", "carried out by its affiliates"),
    "colonial-pipeline": Chain(("software",), "crime", "DarkSide",
                               "the FBI named the ransomware; the affiliate that carried out the intrusion is not named"),
    "codecov-bash-uploader": Chain(("cicd", "gcp"), "none"),
    "solarwinds": Chain(("cicd", "software", "azure"), "russia", "APT29 / Cozy Bear",
                        "Russia's SVR, per the US and UK governments"),
    "capital-one": Chain(("aws",), "people", "A former AWS engineer", "convicted in June 2022"),
    "event-stream-npm": Chain(("packages",), "people", "\"right9ctrl\"", "the handle that asked for publish rights"),
    "equifax": Chain(("software",), "china", "Four members of China's People's Liberation Army",
                     "alleged in a US indictment announced in February 2020; no trial reported"),
    "notpetya": Chain(("software",), "russia", "Sandworm Team (GRU Unit 74455)",
                      "the Russian military, per the White House and the UK government; the unit is alleged in a US indictment"),
    "target-pos-malware": Chain(("software",), "none"),
    "mitnick-novell": Chain(("software",), "people", "Kevin Mitnick"),
}


class Topic(NamedTuple):
    label: str  # as it reads after "Kill chains on" and in a list
    extra: tuple[str, ...] = ()  # chains that teach the topic but do not list the page in their own topics box
    platform: str = ""  # every chain on this platform belongs to the topic too


# The topic pages that carry a block, and the heading each gets on the index.
# A page is here when at least one chain or one guide belongs to it.
TOPICS: dict[str, Topic] = {
    "aws-security.html": Topic("AWS security", platform="aws"),
    "azure-security.html": Topic("Azure security", platform="azure"),
    "gcp-security.html": Topic("Google Cloud security", platform="gcp"),
    "iam.html": Topic("identity and access management"),
    "non-human-identity.html": Topic("non-human identity"),
    "zero-trust.html": Topic("zero trust"),
    "human-risk.html": Topic("human risk", (
        "1password-github-backend", "binance-tradertraitor-signing-service", "storm-2949-entra-sspr",
        "npm-debug-chalk-phishing", "unc6040-salesforce-vishing", "xz-utils-backdoor", "scattered-spider-mgm",
        "ledger-connect-kit", "jumpcloud-supply-chain", "dropbox-github-phishing", "0ktapus-twilio", "uber", "event-stream-npm", "mitnick-novell")),
    "ci-cd.html": Topic("CI/CD security"),
    "software-supply-chain.html": Topic("software supply chain security", (
        "chaindrop-keyv-npm", "litellm-1-107-release-hijack", "litellm-pypi-teampcp", "microsoft-agent-framework-pypi",
        "mini-shai-hulud-tanstack", "npm-debug-chalk-phishing", "nx-s1ngularity", "ovhcloud-cli-release-swap",
        "pymilvus-pypi", "pytorch-torchtriton", "shai-hulud-npm-worm", "tj-actions-changed-files", "ultralytics-cache-poisoning",
        "xz-utils-backdoor", "polyfill-io", "log4shell", "3cx-x-trader", "solarwinds", "codecov-bash-uploader",
        "event-stream-npm")),
    "github-actions.html": Topic("GitHub Actions security"),
    "containers.html": Topic("container security"),
    "kubernetes.html": Topic("Kubernetes security", platform="kubernetes"),
    "serverless.html": Topic("serverless security", ("ai-assisted-aws-72-hours",)),
    "landing-zones.html": Topic("landing zones", (
        "qubole-cross-account-trust", "ai-assisted-aws-72-hours", "storm-0501-cloud-ransomware")),
    "network-security.html": Topic("network security"),
    "data-security.html": Topic("data security"),
    "api-security.html": Topic("API security"),
    "saas-security.html": Topic("SaaS security"),
    "vulnerability-management.html": Topic("vulnerability management"),
    "threat-modeling.html": Topic("threat modeling"),
    "backup-dr.html": Topic("backup and recovery"),
    "cloud-logging.html": Topic("cloud logging"),
    "detection-engineering.html": Topic("detection engineering"),
    "cloud-soc.html": Topic("the cloud SOC"),
    "incident-response.html": Topic("incident response"),
    "cloud-pentesting.html": Topic("cloud pentesting", (
        "entra-id-actor-token", "promptware", "microsoft-sas-leak", "chaosdb-cosmos", "capital-one")),
    "ai-ml-security.html": Topic("AI and ML security"),
    "mcp-security.html": Topic("MCP security"),
    "shared-responsibility-model.html": Topic("the shared responsibility model"),
    "grc.html": Topic("governance, risk and compliance"),
    "compliance-frameworks.html": Topic("compliance frameworks"),
}


class Guide(NamedTuple):
    path: str
    label: str
    kind: str  # "How-to", "Lab" or "Project"
    topics: tuple[str, ...]


# The hands-on pages, and the topic pages each one belongs on. Order is the
# order a block lists them in: a lab or project first, then the how-tos.
GUIDES: tuple[Guide, ...] = (
    Guide("homelab/localstack-aws-lab.html", "Free AWS lab with LocalStack", "Lab",
          ("aws-security.html", "iam.html", "data-security.html")),
    Guide("homelab/break-and-detect-aws.html", "Break it, then catch it: a vulnerable AWS lab", "Lab",
          ("aws-security.html", "incident-response.html", "cloud-pentesting.html", "iam.html")),
    Guide("homelab/break-and-detect-azure.html", "Break and detect in Azure", "Lab",
          ("azure-security.html", "incident-response.html", "cloud-logging.html", "non-human-identity.html", "iam.html")),
    Guide("homelab/break-and-detect-gcp.html", "Break and detect in Google Cloud", "Lab",
          ("gcp-security.html", "incident-response.html", "cloud-logging.html", "non-human-identity.html", "iam.html")),
    Guide("homelab/cloudtrail-siem-detection.html", "Build a CloudTrail-to-SIEM detection pipeline", "Lab",
          ("cloud-logging.html", "detection-engineering.html", "cloud-soc.html", "aws-security.html")),
    Guide("homelab/kubernetes-security-lab.html", "Kubernetes security lab: kind and Kubernetes Goat", "Lab",
          ("kubernetes.html", "containers.html", "cloud-pentesting.html", "service-mesh-security.html")),
    Guide("portfolio/aws-org-scps.html", "Build a multi-account AWS Organization with SCPs", "Project",
          ("landing-zones.html", "aws-security.html", "iam.html", "grc.html")),
    Guide("portfolio/recreate-capital-one.html", "Recreate the Capital One breach", "Project",
          ("incident-response.html", "network-security.html", "cloud-pentesting.html", "data-security.html")),
    Guide("portfolio/cloudgoat.html", "Walk every CloudGoat scenario", "Project",
          ("cloud-pentesting.html", "iam.html", "serverless.html")),
    Guide("portfolio/detection-lab.html", "Build five detections in a lab SIEM", "Project",
          ("detection-engineering.html", "cloud-soc.html")),
    Guide("portfolio/prowler-audit.html", "Run a Prowler audit and fix what it finds", "Project",
          ("vulnerability-management.html", "compliance-frameworks.html", "grc.html", "aws-security.html")),
    Guide("howto/iam-policy-languages.html", "IAM policy languages and Cedar", "How-to",
          ("iam.html", "aws-security.html", "api-security.html", "zero-trust.html")),
    Guide("howto/azure-policy.html", "Azure Policy definitions", "How-to",
          ("azure-security.html", "grc.html", "compliance-frameworks.html", "landing-zones.html")),
    Guide("howto/cel-policy-expressions.html", "CEL policy expressions", "How-to",
          ("gcp-security.html", "kubernetes.html", "iam.html")),
    Guide("howto/cloud-custodian.html", "Cloud Custodian policies", "How-to",
          ("landing-zones.html", "grc.html", "aws-security.html")),
    Guide("howto/python-cloud-sdks.html", "Python and the cloud SDKs", "How-to",
          ("aws-security.html", "non-human-identity.html", "serverless.html")),
    Guide("howto/kusto-kql.html", "Kusto Query Language (KQL)", "How-to",
          ("azure-security.html", "detection-engineering.html", "cloud-soc.html", "saas-security.html")),
    Guide("howto/cloud-native-log-queries.html", "CloudWatch Logs Insights and Cloud Logging queries", "How-to",
          ("cloud-logging.html", "gcp-security.html", "incident-response.html")),
    Guide("howto/yara-l.html", "YARA-L 2.0 for Google SecOps", "How-to",
          ("gcp-security.html", "detection-engineering.html")),
    Guide("howto/sql-for-security-data-lakes.html", "SQL for security data lakes", "How-to",
          ("cloud-logging.html", "detection-engineering.html", "data-security.html")),
    Guide("howto/sigma-and-yara.html", "Sigma and YARA rules", "How-to",
          ("detection-engineering.html", "cloud-soc.html")),
    Guide("howto/jq-and-jmespath.html", "jq and JMESPath", "How-to",
          ("incident-response.html", "cloud-logging.html", "cloud-soc.html")),
    Guide("howto/osquery-and-velociraptor.html", "osquery and Velociraptor", "How-to",
          ("incident-response.html", "containers.html")),
    Guide("howto/regex-for-security.html", "Regex for cloud security", "How-to",
          ("data-security.html", "network-security.html", "detection-engineering.html")),
    Guide("howto/leaked-aws-key.html", "Respond to a leaked AWS key", "How-to",
          ("incident-response.html", "aws-security.html", "iam.html", "non-human-identity.html", "cloud-soc.html")),
    Guide("howto/replace-ci-keys-with-oidc.html", "Replace CI keys with OIDC", "How-to",
          ("ci-cd.html", "github-actions.html", "software-supply-chain.html", "non-human-identity.html", "azure-security.html", "gcp-security.html")),
    Guide("howto/enforce-imdsv2.html", "Move an AWS organization to IMDSv2 only", "How-to",
          ("aws-security.html", "landing-zones.html", "network-security.html")),
    Guide("howto/close-public-storage.html", "Close public storage in three clouds", "How-to",
          ("data-security.html", "aws-security.html", "azure-security.html", "gcp-security.html")),
    Guide("howto/falco-rules.html", "Falco rules", "How-to",
          ("containers.html", "kubernetes.html", "detection-engineering.html")),
    Guide("howto/kyverno.html", "Kyverno policies", "How-to",
          ("kubernetes.html", "containers.html")),
    Guide("howto/opa-rego.html", "OPA and Rego", "How-to",
          ("ci-cd.html", "kubernetes.html", "api-security.html", "service-mesh-security.html")),
    Guide("howto/semgrep-rules.html", "Semgrep rules", "How-to",
          ("ci-cd.html", "github-actions.html", "vulnerability-management.html", "api-security.html")),
    Guide("howto/oval-and-scap.html", "OVAL and SCAP", "How-to",
          ("vulnerability-management.html", "compliance-frameworks.html")),
)

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DASH_RE = re.compile("[\u2013\u2014]| - ")


def problems(chains: dict[str, Chain] = CHAINS, topics: dict[str, Topic] = TOPICS,
             guides: tuple[Guide, ...] = GUIDES) -> list[str]:
    """What is wrong with the tables, taken on their own. Whether every chain
    on disk has a line is the index tool's question."""
    out = []
    for slug, c in chains.items():
        if not SLUG_RE.match(slug):
            out.append(f"{slug}: not a slug")
        if not c.platforms:
            out.append(f"{slug}: no platform")
        out += [f"{slug}: unknown platform {p!r}" for p in c.platforms if p not in PLATFORMS]
        if len(set(c.platforms)) != len(c.platforms):
            out.append(f"{slug}: a platform is listed twice")
        if c.group not in ACTOR_GROUPS:
            out.append(f"{slug}: unknown actor group {c.group!r}")
        if c.group in ("none", "many", "research"):
            if c.actor:
                out.append(f"{slug}: group {c.group!r} takes no actor name, and {c.actor!r} is given")
        elif not c.actor:
            out.append(f"{slug}: group {c.group!r} needs an actor name")
        out += [f"{slug}: a dash in {t!r}" for t in (c.actor, c.note) if DASH_RE.search(t)]
    for page, t in topics.items():
        out += [f"{page}: extra chain {s!r} has no line in CHAINS" for s in t.extra if s not in chains]
        if t.platform and t.platform not in PLATFORMS:
            out.append(f"{page}: unknown platform {t.platform!r}")
    seen = set()
    for g in guides:
        if g.path in seen:
            out.append(f"{g.path}: listed twice")
        seen.add(g.path)
        if g.kind not in ("Lab", "Project", "How-to"):
            out.append(f"{g.path}: unknown kind {g.kind!r}")
        if not g.topics:
            out.append(f"{g.path}: no topic")
    return out


def self_test() -> int:
    ok = Chain(("aws",), "none")
    cases = {
        "an unknown platform": problems({"a": Chain(("mainframe",), "none")}, {}, ()),
        "no platform": problems({"a": Chain((), "none")}, {}, ()),
        "a repeated platform": problems({"a": Chain(("aws", "aws"), "none")}, {}, ()),
        "an unknown group": problems({"a": Chain(("aws",), "aliens", "Zed")}, {}, ()),
        "a named group with no name": problems({"a": Chain(("aws",), "crime")}, {}, ()),
        "a name on an unnamed group": problems({"a": Chain(("aws",), "none", "Zed")}, {}, ()),
        "a dash in a note": problems({"a": Chain(("aws",), "crime", "Zed", "claimed - not proven")}, {}, ()),
        "an extra chain that is not listed": problems({"a": ok}, {"iam.html": Topic("x", ("b",))}, ()),
        "a guide listed twice": problems({"a": ok}, {}, (GUIDES[0], GUIDES[0])),
    }
    failed = [name for name, found in cases.items() if not found]
    if problems({"a": ok}, {"iam.html": Topic("x", ("a",))}, (GUIDES[0],)):
        failed.append("a clean table is reported")
    for name in failed:
        print(f"SELF-TEST FAILED: {name}", file=sys.stderr)
    real = problems()
    for p in real:
        print(f"ERROR: {p}", file=sys.stderr)
    if failed or real:
        return 1
    print(f"OK: {len(cases)} planted defects caught; {len(CHAINS)} chains, {len(TOPICS)} topics, {len(GUIDES)} guides")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Check the kill chain tables. Data only; nothing is written.")
    ap.add_argument("--self-test", action="store_true", help="run planted controls, then check the tables")
    ap.parse_args()
    return self_test()


if __name__ == "__main__":
    sys.exit(main())
