#!/usr/bin/env python3
"""Stamp data-lang="<language>" onto every `<div class="code-block"><pre>` block.

Why stamp it into the HTML rather than sniff the language in JavaScript:

  - The label renders from CSS `content: attr(data-lang)`, so a reader with
    JavaScript disabled still sees whether a block is shell or a policy file.
    Runtime detection gives them nothing.
  - It is reviewable in a diff and gateable in CI. A misclassification is a
    line someone can see and fix, not a heuristic firing invisibly in a
    browser.
  - It costs nothing at page load.

Only blocks of the form `<div class="code-block"><pre>` are stamped. The site
also carries a second shape, `<div class="code-block">` holding text broken by
<br>, and that shape is deliberately left alone: some of those are not code at
all (an email template on speakers.html, a resume line on the resume guide, a
bare feed URL on rss.html), so a language label would be a lie. They still get
a copy button at runtime; see initCodeBlocks() in main.js.

The language is worked out by classify(): a list of rules tried in order,
with OVERRIDES naming the blocks the rules get wrong. A block the rules
cannot place is stamped "text", which shows no label.

Usage:
    python3 tools/stamp_code_langs.py            # stamp in place
    python3 tools/stamp_code_langs.py --check    # exit 1 if anything would change
    python3 tools/stamp_code_langs.py --report   # print the classification table; writes nothing

Run it after adding or editing a code block on any page (every tracked .html
file outside tools/ is read). `--check` runs in validate-html.yml, and first
classifies the planted blocks in SELF_TEST, stopping if one comes out wrong.
Every mode exits 1 on a language outside KNOWN and on an OVERRIDES key that
matches no block (the block it named was edited).

Idempotent: running it twice changes nothing the second time.
"""

from __future__ import annotations

import argparse
import html as _html
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

# `<div class="code-block...">` immediately followed by `<pre>`. The class is
# matched with [^"]* so `code-block--rounded` is included; the attribute list
# is matched with [^>]* so a block that already carries data-lang re-stamps
# rather than gaining a second copy.
BLOCK_RE = re.compile(
    r'(<div class="code-block[^"]*")([^>]*)(>\s*<pre>)(.*?)(</pre>)', re.S)

DATA_LANG_RE = re.compile(r'\s*data-lang="([^"]*)"')

# The example queries on breach-kill-chain-data.html, command and output.
# tools/build_kill_chain_json.py writes these blocks with their labels. The
# output changes with the data, so a guess from its text could change with it
# and an OVERRIDES key would go stale: the label already there is kept.
LABELLED_RE = re.compile(r'<!-- (kill-chain-example:[^:]+):start -->.*?<!-- \1:end -->', re.S)

# Every language a block may be stamped with. A stamp outside this set fails
# the run. Most of them have an entry in CODE_LANGS in main.js, which colours
# the block; a language added here that main.js should colour needs its entry
# there too. `text` and `regex` have none: a regex block gets its label and a
# copy button but no colouring, and a text block gets the copy button alone
# (style.css shows no label for text).
KNOWN = {'bash', 'json', 'yaml', 'rego', 'hcl', 'sql', 'python',
         'xml', 'cedar', 'yara', 'cel', 'regex', 'text',
         # The SIEM query languages of the howto/ detection guides.
         'spl', 'kql', 'esql', 'eql', 'yara-l', 'sumo logic', 'datadog',
         # The cloud providers' own log query languages, CrowdStrike's CQL
         # and Velociraptor's VQL. main.js has no tokens for them, so like
         # regex they get a label and a copy button but no colouring. VQL
         # and CQL blocks read as SQL, SPL or shell to the heuristics, so
         # each one is named in OVERRIDES.
         'logs insights', 'cloud logging', 'cql', 'vql',
         # Input shown for reading in a language with no tokens here: a bare
         # JMESPath expression, an Azure role assignment condition and a Sumo
         # Logic Cloud SIEM rule expression. Each is named in OVERRIDES; as
         # text they would render unlabelled, like output.
         'jmespath', 'condition', 'cloud siem'}

# Shell verbs that make a block bash even when its first line is a comment.
SHELL_CMDS = (
    'aws', 'az', 'gcloud', 'kubectl', 'kind', 'docker', 'helm', 'terraform',
    'tflocal', 'awslocal', 'localstack', 'git', 'curl', 'brew', 'apt', 'dnf',
    'yum', 'pip', 'pip3', 'python3', 'python', 'npm', 'npx', 'cargo', 'go',
    'jq', 'yq', 'opa', 'conftest', 'regal', 'oscap', 'oscap-podman', 'yr',
    'sigma', 'trivy', 'checkov', 'prowler', 'grep', 'rg', 'sed', 'awk', 'cat',
    'echo', 'printf', 'mkdir', 'cd', 'ls', 'rm', 'cp', 'mv', 'chmod', 'export',
    'for', 'while', 'if', 'set', 'sudo', 'ssh', 'scp', 'openssl', 'xmllint',
    'bunzip2', 'tar', 'unzip', 'wget', 'stratus', 'kubescape', 'kube-bench',
    'lychee', 'html5validator', 'gh', 'make', 'bash', 'sh', 'source', 'test',
    'cedar', 'celpy', 'kind-config', 'terraform-local',
    'kyverno', 'cloudgoat', 'pipx',
)

# Blocks the heuristics get wrong, keyed by a stable hash of their text.
# Add an entry here rather than weakening a rule: a rule loosened to fix one
# block silently re-labels every block it also matches.
#
# The key is block_key() of the block's text as a reader sees it: the text
# inside <pre> with its HTML entities decoded and the blank space at each end
# removed. Editing a block changes its key, so its entry here stops applying
# and the run fails until the entry is given the new key or removed.
OVERRIDES: dict[str, str] = {
    # Shell variables set before a command: the first line has no verb to match.
    'c183637832fa': 'bash',    # KEY_ID and SINCE on howto/leaked-aws-key.html
    # Genuine regular-expression samples on the regex guide. No heuristic can
    # separate these from shell without also mislabelling real scripts.
    'e26018153a7a': 'regex',   # the three too-broad / too-narrow URL patterns
    'e02184c59e86': 'regex',   # the A/B/C/D catastrophic-backtracking exercise
    # Tool OUTPUT rather than input: labelling these bash invites a reader to
    # paste them into a shell.
    'd22e81180d9a': 'text',    # `yr scan -s` match listing
    '5698e5b22db5': 'text',    # Sigma compiled to Splunk SPL
    'adaf4a9ed8d4': 'text',    # infra/terraform/ directory tree
    # Script output on howto/python-cloud-sdks.html whose `name: value` lines
    # read as YAML mapping keys to the heuristic.
    'ea93b8482117': 'text',    # security groups read from a sample response
    '2cdd948d8796': 'text',    # whoami.py as alice
    'f7f7e2b2e327': 'text',    # whoami.py as the auditor (shown twice)
    '22552a791347': 'text',    # whoami.py with leftover build-bot keys
    '783957bf9a23': 'text',    # last line of an AccessDenied traceback
    '734a97cb517f': 'text',    # stale access keys
    '2a2b66a6d1ad': 'text',    # Regions where no rule passes a GuardDuty finding on
    # Commands on the same page that open on an unquoted `AWS_PROFILE=...`,
    # `. ./file` or `unset`, none of which the shell rules key on. As text
    # they render unlabelled, like the output block under them.
    'b037d5b0252b': 'bash',    # AWS_PROFILE=auditor python3 whoami.py
    'a0e03d772142': 'bash',    # load build-bot.env, then whoami.py
    '6622ec499172': 'bash',    # unset the build-bot keys, export AWS_PROFILE
    # A command on homelab/break-and-detect-aws.html that opens on
    # `deactivate`, which the shell rules do not key on.
    'f54bc3f00509': 'bash',    # leave the Pacu environment
    # The how-to guides tell readers that a labelled block is input and an
    # unlabelled one is output. These blocks would otherwise break that.
    'f491c28fb035': 'jmespath',    # howto/jq-and-jmespath.html, exercise 2 answer
    'a1e1b86b058c': 'condition',   # howto/azure-policy.html, role assignment condition
    '909ac6363402': 'cloud siem',  # howto/sumo-logic-queries.html, step 11 rule
    '5cf39382fc0b': 'text',        # howto/elastic-esql-eql.html, the bulk load's reply
    # howto/yara-l-advanced.html: single YARA-L lines to put into a rule,
    # shown without the rule around them, so the yara-l rule (which wants
    # `rule name {` and `events:`) cannot see them.
    'e5c90bbfffda': 'yara-l',      # the `not ... in cidr` allowlist line
    '50226928baae': 'yara-l',      # the anchored re.regex() line
    # A GCP IAM condition: CEL, but with none of the macros the CEL rule keys on.
    '36e4e24eba33': 'cel',
    # howto/cel-policy-expressions.html: cel.py and kubectl output, which the
    # `->` and `error:` openings land on bash and YAML, and two `DOC=file
    # python3 ...` commands, which have no quote after the `=` for the
    # NAME=value rule to see.
    'b9f649a1c425': 'text',
    '6f2cda4302d8': 'text',
    '7017567bac61': 'text',
    'aadacb437fd3': 'text',
    '072a6e7c62de': 'bash',
    '0eebe63da033': 'bash',
    # A lone HCL attribute (`name = "..."`, spaces around the =) quoted without
    # its enclosing resource block. Broadening the HCL rule to catch it would
    # also swallow Python assignments, so it is named here instead.
    '85a87e511db4': 'hcl',
    # A security-group rule listing on the interview page. `Ingress:` at the
    # start of a line is a YAML mapping key to the heuristic, but this is a
    # description of a rule set, not a file anyone loads.
    '0904c9ff4b8d': 'text',
    # update_news.py's FEEDS list, quoted on contribute.html so a contributor
    # can see where to add a row. `FEEDS = [` has spaces around the `=`, which
    # the bash NAME=value rule deliberately excludes and the HCL rule needs a
    # `resource "..."` header for, so it reaches the end and lands on text.
    '032aef2d6a34': 'python',
    '5b5f9d81d992': 'python',
    # The policy report `kyverno apply --policy-report` prints on the Kyverno
    # guide: YAML, but output to read, not a file to save.
    '9a0ef8d062cd': 'text',
    # howto/semgrep-rules.html. A Semgrep pattern for a Python call, shown on
    # its own line: a bare call with no keyword the Python rule keys on.
    '940d779b87af': 'python',
    # Semgrep's scan summary. Its bullet lines read as shell to the fallback.
    '9069ab5979fb': 'text',
    # A Semgrep rule whose pattern quotes a Terraform `resource "..."` header,
    # which the HCL rule takes for a Terraform file.
    '18a649b64529': 'yaml',
    # howto/osquery-and-velociraptor.html: the VQL queries, which the SQL rule
    # would otherwise claim.
    'd1c3f8857709': 'vql', '3ac2c68bed27': 'vql', 'bffab4691b1d': 'vql',
    '1ad2707ee211': 'vql', '67534b3878ca': 'vql', '2cade0f1e694': 'vql',
    '7a7f984a7bbf': 'vql', 'da0754e979e2': 'vql', '0e9a78f15e58': 'vql',
    'e5d01a493563': 'vql', 'cb0ebc9e0828': 'vql', '8295c4537350': 'vql',
    '3831b499b3de': 'vql',
    # Its outputs that read as JSON or YAML (one-row VQL results, apt's
    # debconf notice, an excerpt of an artifact definition), and commands
    # that start with a word the shell rule does not know (time, velociraptor).
    '8d634db2877f': 'text', '518301807669': 'text', '9551455e3ef2': 'text',
    '59c95e703514': 'text', '70f3d4870df7': 'text', '44ed92507ed6': 'text',
    '4dff6b634ec2': 'text', '69771af1b513': 'text', '94997bace720': 'text',
    'fcffd75fd341': 'bash', '9ba7819f7eb5': 'bash',
    # An ~/.aws/config profile on portfolio/prowler-audit.html. INI, which
    # main.js has no tokens for; its `# In ~/.aws/config` comment and `=`
    # lines read as shell to the fallback, and bash would invite a paste.
    'd3401c9d2944': 'text',
    # validate-policy findings and an AWS CLI error on howto/iam-policy-languages.html.
    # JSON and a line starting `aws:` to the heuristic, but output to read.
    '97d170e1550e': 'text',    # `[]`, no findings (shown twice)
    '503813854e97': 'text',    # one RCP warning
    'af30dc2225cc': 'text',    # an RCP error and a warning
    '98d2836cb579': 'text',    # AWSOrganizationsNotInUseException
    # What `az graph query` prints on howto/kusto-kql.html: JSON, but output
    # to read, not a file to save.
    '8a97e79ae7ef': 'text',
    # howto/crowdstrike-logscale.html. CQL shares `| table` with SPL and
    # `field="value"` with shell assignments, and its function calls fall
    # through to the bash fallback, so no heuristic separates it safely.
    '0ed034859910': 'cql',     # eventName="StopLogging"
    'c4147888982f': 'cql',     # ... | table([...])
    '0e6de292e26e': 'cql',     # the OR-before-AND query
    '775ae995e9c5': 'cql',     # the parser
    '3075f4dd6255': 'cql',     # groupBy(#type, ...)
    'f0b277e4c434': 'cql',     # timeSource := if(...)
    'efc47bde9eee': 'cql',     # D1
    'e34c6e79c3c5': 'cql',     # D4, naive
    '86269ca5c309': 'cql',     # D4
    '4eecc2da70fa': 'cql',     # D2, naive
    'faeb3db6822f': 'cql',     # the error-code control
    'b25b2f3755dd': 'cql',     # D2
    '7ebadfa0dd44': 'cql',     # D2 in buckets
    '933b44abc82a': 'cql',     # D3, correlate()
    'f4a26dd171f5': 'cql',     # D5
    '160ec13dd52e': 'cql',     # test(eventName == StopLogging)
    '6102caf07b84': 'cql',     # distinct identities per address
}


USED_OVERRIDES: set[str] = set()


def block_key(text: str) -> str:
    """Stable id for a block's content, used by OVERRIDES."""
    import hashlib
    return hashlib.sha1(text.strip().encode('utf-8')).hexdigest()[:12]


def _strip_leading_comments(lines: list[str]) -> list[str]:
    """Drop leading `#`, `//` and `-- ` comment lines, blank lines and a
    `---` line.

    Many blocks on this site open with a comment, so classifying on the
    first line alone would give all of those the same label.
    """
    out = list(lines)
    # '-- ' with the space is a SQL comment; '--flag' without one is a shell
    # option, and stripping that would hide the command being demonstrated.
    while out and (not out[0].strip()
                   or out[0].lstrip().startswith(('#', '//', '-- '))
                   or out[0].strip() == '---'):
        out.pop(0)
    return out


# The detection query languages on the howto/ SIEM guides are pipelines of
# `|`, which the bash fallback at the bottom of classify() would otherwise
# claim, and several of them share commands (`| where`, `| sort`, `| lookup`),
# so no rule may key on a command two of them write. Each rule below keys on
# something only that language writes. ES|QL and SPL are also case-sensitive
# here on purpose: Elastic documents ES|QL in capitals, and lowercase `| eval`
# is SPL.
ESQL_COMMANDS = (r'WHERE|EVAL|KEEP|DROP|STATS|SORT|LIMIT|RENAME|DISSECT|GROK'
                 r'|ENRICH|MV_EXPAND|LOOKUP JOIN|INLINESTATS|CHANGE_POINT|FORK'
                 r'|SAMPLE|COMPLETION|RERANK')
EQL_CATEGORIES = (r'any|api|authentication|configuration|database|driver|email'
                  r'|file|host|iam|intrusion_detection|library|malware|network'
                  r'|package|process|registry|session|threat|vulnerability|web')
# Operators only KQL has among these languages. `lookup` is also SPL and Sumo
# Logic, `top` is SPL, and `sort by` / `order by` are Sumo Logic too, so none
# of those is here; KQL that sorts still opens with its table name.
KQL_OPERATORS = (r'summarize|project(?:-away|-keep|-rename|-reorder)?|extend'
                 r'|mv-expand|mv-apply|make-series|take|render|top-nested'
                 r'|join\s+kind\s*=|as\s+hint')
KQL_COMMANDS = (r'create|create-merge|create-or-alter|alter|drop|ingest|set'
                r'|set-or-append|set-or-replace|append|show|execute')
# Built-in metadata fields that open a Sumo Logic scope, and operators SPL and
# KQL do not have (`| count by` is Sumo; SPL writes `| stats count by`).
SUMO_SCOPE = r'_(?:sourceCategory|source|sourceHost|sourceName|collector|index|view|dataTier)\s*='
SUMO_OPERATORS = r'json\b|timeslice\b|count\s+by\b|count_distinct\s*\(|parse\s+(?:regex\b|")|transpose\b'
# SPL: `dedup`, `transaction`, `fields` and `sort` are Sumo Logic operators
# too, so they are not evidence of SPL on their own.
SPL_START = r'(?:index|sourcetype|source|eventtype|tag)\s*=|\|\s*(?:makeresults|tstats|inputlookup|rest|datamodel|metadata)\b'
SPL_OPERATORS = (r'stats|eventstats|streamstats|timechart|chart|eval|table|rex'
                 r'|spath|bin|mvexpand|fillnull|makeresults|tstats|inputlookup'
                 r'|outputlookup|appendpipe|foreach|xyseries|untable')


# CloudWatch Logs Insights opens on one of its commands, in lower case, and
# every later line is a `| command` or an indented continuation. `stats` and
# `fields` are SPL and Sumo Logic operators too, but those queries open with a
# search or a scope, never with the bare command.
LOGS_INSIGHTS_FIRST = r'(fields|filter|stats|sort|limit|parse|display|dedup)\s'
# The Google Cloud Logging query language is one Boolean filter over LogEntry
# fields, so it opens on `log_id(` or on a LogEntry field path compared with
# `=`, `:` or `!=`. A gcloud command carrying such a filter is still a command,
# and is decided before this is reached.
CLOUD_LOGGING_FIRST = (r'(log_id\(|(NOT\s+)?(jsonPayload|protoPayload)\.[\w.@"]+\s*(!?=|:|=~|!~)'
                       r'|logName\s*(=|:)|resource\.type\s*(=|:))')


def _detection_language(first: str, body_text: str) -> str | None:
    """Classify a SIEM query block, or return None if it is not one."""
    if re.match(LOGS_INSIGHTS_FIRST, first) and \
       all(re.match(r'(\||\s)', ln) for ln in body_text.splitlines()[1:] if ln.strip()):
        return 'logs insights'
    if re.match(CLOUD_LOGGING_FIRST, first):
        return 'cloud logging'
    if re.match(r'(FROM|ROW|SHOW|TS)\s', first) and \
       re.search(r'(^|\s)\|\s*(' + ESQL_COMMANDS + r')\b', body_text, re.M):
        return 'esql'
    if re.search(r'^\s*(sequence|sample)\s+(by\s|with\s+maxspan|\[)', body_text, re.M) or \
       re.match(r'(' + EQL_CATEGORIES + r')\s+where\s', first):
        return 'eql'
    # A Sumo Logic scope opening the query is decisive: no other language here
    # starts with a `_sourceCategory=`-style metadata field. Tested before the
    # operators, which the languages share more than their names suggest.
    if re.match(SUMO_SCOPE, first):
        return 'sumo logic'
    if re.search(r'(^|\s)\|\s*(' + KQL_OPERATORS + r')\b', body_text, re.M) or \
       re.match(r'\.(' + KQL_COMMANDS + r')\s', first):
        return 'kql'
    if re.match(SUMO_SCOPE, first) or \
       re.search(r'(^|\s)\|\s*(' + SUMO_OPERATORS + r')', body_text, re.M):
        return 'sumo logic'
    if re.match(SPL_START, first) or \
       re.search(r'(^|\s)\|\s*(' + SPL_OPERATORS + r')\b', body_text, re.M):
        return 'spl'
    # KQL that uses only operators it shares with SPL (`| where`, `| count`)
    # still opens with a bare table name on a line of its own, or a `let`.
    # Tested after SPL, whose searches open with `index=` or a quoted term.
    if (re.fullmatch(r'[A-Za-z_]\w*', first) and
            re.search(r'^\s*\|\s*\w', body_text, re.M)) or \
       re.match(r'let\s+\w+\s*=.*;$', first):
        return 'kql'
    # Datadog log search: `source:cloudtrail @evt.name:StopLogging`. A YAML key
    # is followed by a space, which is what keeps `source: x` out of this.
    if re.match(r'-?(@[\w.]+|source|service|host|status|env):[^\s]', first):
        return 'datadog'
    return None


# Planted blocks for --check, which classifies these before the real pages.
# The SIEM rules are the likeliest to be loosened later, and a loosened rule
# fails quietly: blocks change label and the page still renders. Each language
# has a positive case, and the shell cases are the near misses: a command that
# carries a query must stay bash.
SELF_TEST = [
    ('spl', 'index=cloudtrail eventName=StopLogging\n| table _time, eventName'),
    ('spl', 'index="cloudtrail" errorCode=*\n| stats count by errorCode'),
    ('kql', 'AWSCloudTrail\n| summarize count() by SourceIpAddress'),
    ('kql', 'AWSCloudTrail\n| where EventName == "StopLogging"'),
    ('kql', '.create table RawCloudTrail (Record: dynamic)'),
    ('esql', 'FROM logs-aws.cloudtrail-*\n| STATS n = COUNT(*) BY source.ip'),
    ('eql', 'sequence by user.name\n  with maxspan=10m\n  [iam where true]\n  [iam where true]'),
    ('yara-l', 'rule r {\n  events:\n    $e.metadata.product_event_type = "X"\n  condition:\n    $e\n}'),
    ('yara', 'rule r {\n  strings:\n    $a = "x"\n  condition:\n    $a\n}'),
    ('sumo logic', '_sourceCategory=aws/cloudtrail\n| json "eventName" as event_name'),
    # `sort by` is Sumo Logic as well as KQL; the scope decides.
    ('sumo logic', '_sourceCategory=lab/aws/cloudtrail\n| count_distinct(arn) as n by ip\n| sort by n'),
    ('kql', 'AWSCloudTrail\n| where ErrorCode != ""\n| sort by TimeGenerated asc'),
    # A Terraform monitor that embeds a Sumo Logic query is Terraform.
    ('hcl', 'resource "sumologic_monitor" "m" {\n  query = <<-EOT\n    _sourceCategory=x\n    | json "a"\n  EOT\n}'),
    # A Sentinel analytics rule is YAML, though its query field is KQL.
    ('yaml', 'id: 1b2c3d4e-0000-4000-8000-000000000000\nname: Denied burst\nquery: |\n  AWSCloudTrail\n  | summarize n = count() by SourceIpAddress\n  | where n >= 5'),
    # A test report opening on a log level is output, not YAML.
    ('text', 'INFO: Testing analysis items in .\nLab.CloudTrail.TrailTampering\n    [PASS] backup-svc stops the trail'),
    # kyverno CLI results: the `->` must not make them bash, nor the summary YAML.
    ('text', 'Applying 1 policy rule(s) to 5 resource(s)...\npolicy p -> resource shop/Pod/root failed:\n1 -  denied'),
    ('text', 'pass: 10, fail: 0, warn: 2, error: 0, skip: 0\n0'),
    ('bash', 'kyverno test tests/'),
    # Falco alert output, with a `<NA>` that looks like a shell redirect.
    ('text', '2026-09-27T18:57:33.415876851+0000: Warning /etc/shadow read (command=cat /etc/shadow) k8s_pod_name=<NA>'),
    ('datadog', 'source:cloudtrail @evt.name:StopLogging'),
    ('text', ' action | ip\n--------+-----------\n Stop   | 192.0.2.1'),
    ('bash', "curl -s localhost:9200/_query -d '{\"query\":\"FROM x | STATS n = COUNT(*)\"}'"),
    ('bash', "docker exec lab splunk search 'index=x | stats count by y'"),
    ('bash', 'cat events.log | sort | uniq -c'),
    ('sql', 'SELECT eventName, count(*)\nFROM ct\nGROUP BY eventName'),
    # Python's `with` and `from` are SQL's words too.
    ('python', 'import json\nfrom collections import Counter\n\nwith open("f.json") as f:\n    doc = json.load(f)'),
    ('logs insights', 'filter eventName = "StopLogging"\n| fields eventTime, sourceIPAddress'),
    ('logs insights', 'stats count(*) as events, count(eventName) as parsed'),
    ('logs insights', 'filter a = 1 and b = 2\n  and c = 3\n| stats count(*) as n by d\n| filter n >= 5'),
    ('cloud logging', 'log_id("cloudtrail-lab")\njsonPayload.eventName="StopLogging"'),
    ('cloud logging', 'jsonPayload.eventName="StopLogging"'),
    ('cloud logging', 'protoPayload.methodName="SetIamPolicy"\nprotoPayload.serviceName="iam.googleapis.com"'),
    # The near misses: commands that carry either language stay bash, and a
    # YAML key called filter stays YAML.
    ('bash', "aws logs start-query --log-group-name g --query-string 'filter a = 1 | stats count(*)'"),
    ('bash', "gcloud logging read 'log_id(\"x\") jsonPayload.a=\"b\"' --limit=5"),
    ('yaml', 'filter: errorCode\nfields: [a, b]'),
]


def classify(raw: str) -> str:
    """Infer a language for one code block. First match wins, so order matters."""
    text = _html.unescape(raw).strip()
    if not text:
        return 'text'
    if (key := block_key(text)) in OVERRIDES:
        USED_OVERRIDES.add(key)
        return OVERRIDES[key]

    lines = text.splitlines()
    body = _strip_leading_comments(lines)
    body_text = '\n'.join(body).strip()
    first = body[0].strip() if body else ''
    low = text.lower()

    # --- shell heredocs win outright ---------------------------------------
    # `cat > demo.yar <<'EOF'` is a bash command whose payload happens to be
    # YARA. Classifying on the payload would label the block yara and hide
    # the fact that the reader is meant to run it.
    if re.search(r'<<-?\s*[\'"]?\w+[\'"]?\s*$', text, re.M) and \
       re.match(r'^\s*(cat|tee|read)\b', text, re.M):
        return 'bash'

    # --- unambiguous structural markers first -----------------------------
    if first.startswith('<?xml') or re.match(r'^<[a-zA-Z!/]', first):
        return 'xml'

    if first[:1] in '{[':
        try:
            json.loads(body_text)
            return 'json'
        except Exception:
            pass  # a JSON-ish fragment, or HCL/Rego using braces

    # A rendered results table is output, not input. The ASCII rule under a
    # header (`-----+-----`) or box-drawing borders give it away, and without
    # this the `|` column separators land it on bash, inviting a reader to
    # paste a query result into a shell.
    if re.search(r'^[ \t]*[-+]*-{3,}\+-{3,}[-+]*[ \t]*$', body_text, re.M) or \
       re.search(r'[─-╿]', body_text):
        return 'text'

    # Log lines are output too: every line opening with a timestamp, as Falco
    # prints its alerts (`2026-09-27T18:57:33...+0000: Warning ...` or
    # `10:09:03.000000000: Critical ...`). A `<NA>` in one would otherwise
    # land it on bash at the bottom of this function.
    if all(re.match(r'\s*(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}|\d{2}:\d{2}:\d{2}[.,:])', ln)
           for ln in body if ln.strip()):
        return 'text'
    # A tool's report that opens on a log level (`INFO: Testing analysis items`,
    # as panther_analysis_tool prints) is output. The YAML rule below would
    # otherwise read the level as a mapping key; a YAML file never opens on an
    # all-capitals key like these.
    if re.match(r'(INFO|WARNING|WARN|ERROR|DEBUG|CRITICAL|FATAL):\s', first):
        return 'text'
    # The kyverno CLI's results are output. `kyverno apply` opens on
    # `Applying N policy rule(s) to N resource(s)...` and closes on a
    # `pass: N, fail: N, ...` summary; the `->` in its result lines would
    # otherwise land the block on bash, and an opening `Warning: <file>:`
    # deprecation notice or a bare summary line on YAML.
    if re.search(r'^Applying \d+ policy rule\(s\) to \d+ resource\(s\)', body_text, re.M) or \
       re.search(r'^pass: \d+, fail: \d+, warn: \d+, error: \d+, skip: \d+', body_text, re.M):
        return 'text'

    # --- languages with a distinctive keyword ------------------------------
    if re.search(r'^\s*package\s+[\w.]+\s*$', body_text, re.M) or \
       re.search(r'\b(deny|allow|violation)\s+contains\b', body_text) or \
       re.search(r'^\s*(default\s+\w+\s*:=|import\s+rego\.v1)', body_text, re.M):
        return 'rego'

    # YARA-L is shaped like YARA (`rule name {` ... `condition:`) but always
    # has an `events:` section, which YARA never does, so it must be tested
    # first or the YARA rule below claims it.
    if re.search(r'^\s*rule\s+\w+\s*\{', body_text, re.M) and \
       re.search(r'^\s*events:\s*$', body_text, re.M):
        return 'yara-l'

    if re.search(r'^\s*rule\s+\w+', body_text, re.M) and 'condition:' in low:
        return 'yara'

    if re.search(r'^\s*(permit|forbid)\s*\(', body_text, re.M) or \
       re.search(r'^\s*entity\s+\w+\s*[;={in]', body_text, re.M) or \
       re.search(r'^\s*action\s+[\w, ]+appliesTo\b', body_text, re.M):
        return 'cedar'

    # SIEM query languages, before SQL: a wrapped EQL `with maxspan=10m` line
    # starts with WITH, which the SQL rule below would claim. Never for a shell
    # command, though: `curl ... -d search='index=x | stats count'` is a
    # command the reader runs, even though it carries SPL.
    verb = first.split()[0].rstrip(':') if first.split() else ''
    is_shell = verb in SHELL_CMDS or first.startswith(('$ ', './', '#!/'))
    # A Terraform resource that embeds a detection query (a monitor or a rule)
    # is still Terraform. Its header decides, before the query inside it can.
    if re.match(r'(resource|provider|variable|module|output|data)\s+"', first) or \
       re.match(r'terraform\s*\{', first):
        return 'hcl'
    # A rule file that opens on a YAML key (`id:`, `title:`, `- rule:`) is YAML
    # even when a field inside it holds a query: a Sentinel analytics rule's
    # `query: |` carries KQL pipes that would otherwise claim the whole block.
    # No query language here opens with `key: value`; Datadog's `source:x`
    # has no space after the colon, so it is not caught.
    yaml_first = bool(re.match(r'[\w.$-]+:(\s|$)', first)) or first.startswith('- ')
    if not is_shell and not yaml_first and (lang := _detection_language(first, body_text)):
        return lang

    # SQL needs FROM as well as the leading verb. Without it, `with:` in a
    # GitHub Actions workflow matches the case-insensitive WITH, and every
    # workflow YAML block is labelled SQL.
    # A block that opens with a Python import is Python: its `with` and
    # `from` are the same words.
    python_first = bool(re.match(r'(import\s+[\w.]+|from\s+[\w.]+\s+import\s)', first))
    if not python_first and re.search(r'^\s*(SELECT|WITH)\b', body_text, re.M | re.I) and \
       re.search(r'\bFROM\b', body_text, re.I):
        return 'sql'
    if re.search(r'^\s*(CREATE\s+(TABLE|DATABASE|EXTERNAL)|INSERT\s+INTO|MSCK'
                 r'|DROP\s+TABLE|ALTER\s+TABLE|SHOW\s+(TABLES|PARTITIONS))\b',
                 body_text, re.M | re.I):
        return 'sql'

    if re.search(r'^\s*(resource|provider|variable|module|output|data)\s+"',
                 body_text, re.M) or re.search(r'^\s*terraform\s*\{', body_text, re.M):
        return 'hcl'

    # --- shell before YAML: `kubectl get pods -o yaml` is a command --------
    if is_shell:
        return 'bash'
    # NAME=value at the start of a line, with no spaces around the `=`.
    # HCL writes `attribute_condition = "..."` with spaces, so it is excluded.
    if re.search(r'^[A-Za-z_][A-Za-z0-9_]*=[\"$\'(]', body_text, re.M):
        return 'bash'

    # --- YAML: a mapping key at the start of a line, no shell verbs --------
    if re.match(r'^[\w.$-]+:(\s|$)', first) or first.startswith('- ') or \
       lines[0].strip() == '---':
        return 'yaml'

    # An HCL fragment: a bare `name {` header whose body is `key = value`.
    # terraform.html quotes `condition { ... }` and `target_url { ... }`
    # without the enclosing resource block.
    if re.search(r'^\s*\w+\s*\{\s*$', body_text, re.M) and \
       re.search(r'^\s+\w+\s+=\s', body_text, re.M):
        return 'hcl'

    if re.search(r'^\s*(import|from|def|class)\s', body_text, re.M) or \
       re.search(r'^\s*(print|re\.\w+)\(', body_text, re.M):
        return 'python'

    # CEL: a single boolean expression using CEL's macros and operators, with
    # no statement structure around it.
    if re.search(r'\.(all|exists|exists_one|filter|map)\(\w+,', body_text) or \
       re.search(r'\bhas\([\w.]+\)', body_text):
        return 'cel'

    # Command substitution, checked only after YAML and HCL. `${...}` alone is
    # not enough: HCL interpolates with it and GitHub Actions writes `${{ }}`,
    # so matching on it alone would label every workflow and every Terraform
    # fragment as bash.
    if '$(' in body_text:
        return 'bash'

    # There is deliberately no heuristic for `regex`. A rule loose enough to
    # catch one (a short block, one holding a backslash, ^ or $) also matches
    # shell scripts, scanner output, and a directory tree. Genuine regex
    # blocks are named in OVERRIDES instead, where the choice is visible and
    # reviewable.

    if re.search(r'[|$>]|\s--?\w', body_text):
        return 'bash'
    return 'text'


# Every .html file git tracks, outside tools/ (whose templates are never
# served).
def target_files() -> list[Path]:
    out = subprocess.run(['git', 'ls-files', '*.html'],
                         capture_output=True, text=True, cwd=REPO).stdout.split()
    return [REPO / f for f in out if not f.startswith('tools/')]


def process(path: Path, apply: bool) -> tuple[int, int, Counter]:
    """Return (blocks seen, blocks whose stamp would change, language tally)."""
    text = path.read_text(encoding='utf-8')
    new, seen, changed, tally = stamp(text)
    if apply and new != text:
        path.write_text(new, encoding='utf-8')
    return seen, changed, tally


def stamp(text: str) -> tuple[str, int, int, Counter]:
    """The page stamped, then the three things process() returns."""
    seen = changed = 0
    tally: Counter = Counter()
    labelled = [m.span() for m in LABELLED_RE.finditer(text)]

    def repl(m: re.Match) -> str:
        nonlocal seen, changed
        seen += 1
        head, attrs, mid, body, close = m.groups()
        own = DATA_LANG_RE.search(attrs)
        if own and any(start < m.start() < end for start, end in labelled):
            lang = own.group(1)
        else:
            lang = classify(body)
        tally[lang] += 1
        cleaned = DATA_LANG_RE.sub('', attrs)
        new_attrs = f'{cleaned} data-lang="{lang}"'
        if new_attrs != attrs:
            changed += 1
        return f'{head}{new_attrs}{mid}{body}{close}'

    new = BLOCK_RE.sub(repl, text)
    return new, seen, changed, tally


def self_test() -> None:
    """Refuse to give a verdict if a planted block is misclassified."""
    wrong = [(want, got, text.splitlines()[0])
             for want, text in SELF_TEST
             if (got := classify(_html.escape(text, quote=False))) != want]
    if wrong:
        for want, got, line in wrong:
            print(f'SELF-TEST FAILED: expected {want}, got {got}: {line}')
        print('A classifier rule changed behaviour; fix it before trusting --check.')
        sys.exit(1)
    # The same block twice: its label is kept inside a generator's markers and
    # corrected outside them.
    block = '<div class="code-block" data-lang="text"><pre>valid: 2 chains</pre></div>'
    marked = f'<!-- kill-chain-example:x:start -->{block}<!-- kill-chain-example:x:end -->'
    if stamp(marked + block)[0] != marked + block.replace('"text"', '"yaml"'):
        print("SELF-TEST FAILED: a label inside a generator's markers must be kept, and one outside them corrected")
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument('--check', action='store_true',
                        help='write nothing; exit 1 if any block would change')
    parser.add_argument('--report', action='store_true',
                        help='write nothing; print the classification table')
    args = parser.parse_args()
    check, report = args.check, args.report
    if check:
        self_test()
    total = changed_total = 0
    tally: Counter = Counter()
    changed_files: list[str] = []

    for path in sorted(target_files()):
        seen, changed, t = process(path, apply=not (check or report))
        total += seen
        changed_total += changed
        tally.update(t)
        if changed:
            changed_files.append(f'{path.relative_to(REPO).as_posix()} ({changed})')

    # An OVERRIDES key is a hash of the block's text, so editing that block
    # silently detaches its override and the block reverts to a heuristic
    # guess. Make that loud rather than invisible.
    stale = set(OVERRIDES) - USED_OVERRIDES
    unknown = {k for k in tally if k not in KNOWN}
    print(f'{total} code blocks; '
          f'{"would update" if (check or report) else "updated"} {changed_total}')
    if report or check:
        for lang, n in tally.most_common():
            flag = '  <-- not in KNOWN' if lang in unknown else ''
            print(f'  {n:4d}  {lang}{flag}')
    if stale:
        print(f'ERROR: OVERRIDES keys matching no block (the block was edited, '
              f'so its override no longer applies): {sorted(stale)}')
        print('Re-run with --report to find the new hash, or drop the entry.')
        sys.exit(1)
    if unknown:
        print(f'ERROR: languages not in KNOWN (main.js cannot render them): '
              f'{sorted(unknown)}')
        sys.exit(1)
    if check and changed_total:
        print('Stale data-lang stamps in: ' + ', '.join(changed_files[:12]))
        print('Run: python3 tools/stamp_code_langs.py')
        sys.exit(1)


if __name__ == '__main__':
    main()
