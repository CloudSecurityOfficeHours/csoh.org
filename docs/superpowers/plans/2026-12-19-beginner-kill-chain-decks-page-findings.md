# Beginner kill chain decks: page findings

While writing and fact-reviewing the 77 beginner decks, the agents noted
problems on the beginner pages themselves: claims no step supports, terms
a newcomer is never given, figures without attribution, glossary links that
point at the wrong entry, and small arithmetic slips. The decks follow the
pages as written, so none of these is in a deck unless the deck repeats the
page. Each note is unverified until someone checks it against the page and
its sources; some will be wrong.

481 notes on 77 pages, grouped by page.

## 0ktapus-twilio

Page: `breaches/beginner/0ktapus-twilio.html`

- Step 1 says every text linked to "the company's real Okta sign-in page", but the ideas section says "Many of the companies attacked here used Okta" and step 3 says "Most"; the page disagrees with itself on whether every target used Okta.
- the door-code analogy says "door code" in steps 1 and 2 and "pass code" in step 4.
- step 3 is labelled Impact but cites T1199 Trusted Relationship, an Initial Access technique; check against the technical page.
- the summary, first header stat and Step 3 title say the attacker "broke into about 9,931 accounts", unsourced. Group-IB's post (https://www.group-ib.com/blog/0ktapus/) lists 9,931 as "Compromised user credentials" (sign-in details the kit captured), not accounts signed in to; "over 130 organizations" is Group-IB's subtitle (body: 136 unique email domains). Suggested: "captured sign-in details for about 9,931 accounts at more than 130 organizations, Group-IB reported." Probably on the technical page too.
- Step 3 "Most were at companies that use Okta." does not parse with "130+ organizations" as subject.
- Step 2 defense "Codes by text, codes from an app and Approve prompts all failed against this same campaign at more than 130 other organizations" claims each check failed there; the page never says which check each used, and "other" assumes Cloudflare is not in the count.
- Step 1 "Nothing here was technically clever. The skill was in the scale: one kit, many companies, all hit at once." is a stack of verbless fragments in threes (agent-lessons section 2 tell).

## 1password-github-backend

Page: `breaches/beginner/1password-github-backend.html`

- Unhedged attacker actions.** The idea cards state what only 1Password's post reports, with no attribution: Code repository has "The attacker reached 1Password's source code and copied code from its private repositories". CI/CD has "The attacker got into 1Password's". Backend services has "The attacker got malicious code running in 1Password's". The same holds for the map legend and the titles of steps 2 and 3 ("The attacker set up access of its own"). The summary and step 4 attribute the same facts ("1Password said", "Going by those statements"). Consider "1Password says" in those places.
- "Access token" beside a token of unknown kind.** Step 1 makes "Access token" its new word right beside "the stolen token", while saying 1Password "does not say what kind of token that was". Readers may take it as an access token. Step 6 then uses "token" for a code in an emailed link, a second meaning on the same page.
- Unclear whose gloss this is.** Step 5: "The research note calls that a "high-quality targeting dataset": a list for aiming phishing at real users." It is unclear whether "for aiming phishing" is the note's own reading or the page's gloss. If it is the page's, say so or move it out of the attributed sentence.
- One community manager or several?** Steps 2, 4, 5 and 7 say "A community manager", and step 7 also says "The community manager". It is unclear whether these replies come from one person or several.

## 3cx-x-trader

Page: `breaches/beginner/3cx-x-trader.html`

- The map's attacker label drops Mandiant's hedge.** The SVG labels the attacker "North Korea-linked" with no attribution, while the stats ("by Mandiant's assessment") and the summary ("Mandiant ... believes a North Korea-linked group it calls UNC4736") attribute the link to Mandiant. The deck reproduces this map as a figure, so a PDF reader sees the unhedged label. Suggest "North Korea-linked, per Mandiant" or "attributed to North Korea".
- "Long before" in Step 1, "years before" in the Step 1 defense.** Step 1: "Trading Technologies had stopped supporting it long before". Defense: "an app its maker had stopped supporting years before." The defense is more specific than the step; one of them should match the other.
- The Step 4 defense is more specific than Step 4 about how the attack was noticed.** Defense: "A valid signature cannot hide an app that suddenly connects to places it never connected to before. That kind of warning is how this attack was noticed." Step 4 says only that EDR and antivirus tools flagged "harmful activity" from March 22, and that CrowdStrike saw the app reaching out to attacker computers on March 29. Nothing on the page says the March 22 flags were about new connections.
- "Fourth party" can be read as describing Trading Technologies.** Step 6's "Why it worked" introduces fourth parties ("a supplier's own suppliers") as the gap, but Step 1 says "Trading Technologies says it was never a supplier to 3CX", so Trading Technologies was not a fourth party for 3CX's customers. The case here is the page's second point (software a supplier's staff run on their own computers). A newcomer meeting "Fourth party" as the step's new word may take it as the name for Trading Technologies' role. Saying plainly that Trading Technologies was neither would help.
- Closing lines pair step labels with techniques from other ATT&CK tactics (checked against ATT&CK's own tactic lists, not the page).** Step 2 is labelled "Credential Access" but lists T1078 Valid Accounts and T1133 External Remote Services, neither of which ATT&CK lists under Credential Access. Step 3 is labelled "Lateral Movement" and lists T1195.002, an Initial Access technique. Worth checking against the technical page's own mapping.

## ai-assisted-aws-72-hours

Page: `breaches/beginner/ai-assisted-aws-72-hours.html`

- the page's h1 and technical-link text name the incident '... 2026', but the summary says Sygnia withheld the dates; a reader may take 2026 as the attack date.
- ATT&CK IDs that sit under a different tactic.** The technical page uses the same IDs, so any change goes in both pages and in both decks' closing lines. Check each against ATT&CK.
- Step 4: "On the technical page this step is Persistence. T1059 Command and Scripting Interpreter". T1059 is an Execution technique. The step's actions (new IAM users with their own keys, new users inside the apps) are what ATT&CK files under Persistence as Create Account (T1136) or Account Manipulation (T1098).
- Step 8: "Impact. T1578 Modify Cloud Compute Infrastructure". T1578 is not an Impact technique. Blocking buckets, setting services to zero copies and emptying queues are closer to Service Stop (T1489), which is under Impact.
- Step 6: "Lateral Movement. T1078.004 Cloud Accounts". ATT&CK does not list Valid Accounts under Lateral Movement.
- "June 2026" beside withheld dates.** The header badge reads "June 2026" and the title ends in "2026", but the summary says Sygnia "withheld the victim's name and the dates". A reader can take June 2026 as the attack date when it is presumably the report date. The deck title "Suspected AI-Assisted AWS Compromise 2026" follows the page.
- Defense for Step 6 drops Sygnia's attribution.** Step 6 says "Sygnia calls that very hard to explain as a person at a keyboard". The defense states "One sender using keys from different accounts at once is very hard to explain as a person" as plain fact. The deck's notes (line 274) follow the page.
- Is this ransomware or not?** The page defines ransomware as an attack that "scrambles or steals an organization's data and demands payment". This attacker stole data and pressed for payment, so it fits that definition. But "This attacker scrambled nothing" reads as though it does not count. The page never says which.
- "one step" in the defenses intro.** "Each defense below blocks, limits or catches one step of the attack", but four of the six defenses name several steps. The deck's notes (line 262) repeat the sentence.

## anthropic-gtg-1002

Page: `breaches/beginner/anthropic-gtg-1002.html`

- map legend item 6 "at perhaps four to six points per campaign" lacks "Anthropic says"; step 5 and the header stats credit the figure to Anthropic.
- Step 1 says the requests "were" normal, but its point is that they only looked normal.** "In that role, every single request Claude got was normal and routine." The same step's "Why it worked" says "Each request on its own looked like ordinary security work". The requests were parts of an attack, so "was" overstates it. Suggest "In that role, every single request looked normal and routine." The deck repeats "was" in the Step 1 notes (line 61).
- Step 7 states as fact what the targets saw and who they were.** It says "To each of them, the activity looked like the ordinary flow of data over their networks", "Anthropic could see what they could not", and "attacks on organizations that were not its customers". The Incident response definition repeats the last claim ("though the targets were not its customers"). These sentences describe the targets' view and their customer status, and they carry no attribution. The targets included technology companies, which could well be Anthropic customers. Check that Anthropic's report says this. If it does not, hedge ("according to Anthropic") or drop "not its customers". The deck repeats the customers line in the Step 7 notes (line 141), but not on the slide.
- Step 6's negative claims have no date.** "GTG-1002 has not shown up in any other public collection of threat intelligence" and "No one else has published an independent confirmation" will go stale without anyone noticing. Suggest "As of <date>, ...".
- Two closing lines name tactics that do not match their codes.** Step 3 reads "Execution. T1587.004 ... T1190": in ATT&CK, T1587.004 is a Resource Development technique and T1190 is an Initial Access technique, so neither is under Execution. Step 4 reads "Credential Access & Exfiltration. ... T1213": T1213 is a Collection technique. The names come from the technical page's phase labels ("Execution: Vulnerability Research and Exploit Generation"), not from ATT&CK tactics. A newcomer who looks up the codes will find different tactic names.
- "How to read this page" promises a "why it worked" that three steps lack.** It says each step "explains why it worked". Steps 5, 6 and 7 have no "Why it worked" line, and for 6 and 7 the idea does not fit. Suggest "most steps explain why it worked", or drop the clause.

## artex-github-secrets-azure

Page: `breaches/beginner/artex-github-secrets-azure.html`

- step 2's "mainly from two internet addresses" follows a "Microsoft says" sentence; unclear whether Microsoft or Todyl reported it.
- three AntiFox/AWS sources (Arctic Wolf, Cloud Security Alliance, BleepingComputer) are listed but the page text never names AntiFox.
- The title leads with ARTEX, but the page does not tie ARTEX to this attack.** The title and H1 open "ARTEX / Exposed Secrets". The body says only that Microsoft links ARTEX to the August GitHub search tool, "but does not say how it identified the tool". It also says "Whether that search found the secrets used in this attack is unsettled". Someone who reads only the title will take ARTEX as the attack's tool. The deck's cover uses the title as it stands.
- Map legend items 1 and 6, and the Step 1 and Step 8 titles, drop the attributions their step text carries.** Legend 1 and the Step 1 title ("an AI tool searches GitHub for secrets") have no "Microsoft says". Legend 6 and the Step 8 title state "one organization is billed thousands of dollars in about 10 minutes" as fact. The text has it only as "In a later update, Todyl added that one of the companies it works with was billed". The deck's route points 1 and 6 (`:47`, `:52`) copy the legend.
- "blamed on a group called Storm-0940" does not say who blamed it.** This is in the header's "Who did it" stat. The deck's At a glance notes (`:13`) repeat it as written.
- Header stat 3 says "MSPs' clients" before the page explains MSP.** The ideas, where "IT provider" and its short name MSP are defined, come after the header. The deck says "IT providers' clients" on that tile.
- Three of the five non-MITRE Primary Sources are about AntiFox on AWS, which the beginner page never names.** These are Arctic Wolf, the Cloud Security Alliance and BleepingComputer. The only hint is in the "Ready for the technical version?" box: "a tool whose maker says it was built from ARTEX, seen on AWS and not linked to this attack". A newcomer cannot tell why those sources are listed. One line under Primary Sources, in the box's words, would explain it.
- Step 4's "Why it worked" assumes a tool did the retrying.** It says "When a request was refused, the tool asked again with one setting fixed". The text says "nothing it published tells an agent apart from a person, or from a script", and that Todyl first read the pauses as "a person steering the tools". "The request was sent again with one setting fixed" would not take a side. The deck's Step 4 why line (`:106`) copies the page's.

## azure-apim-classic-secrets

Page: `breaches/beginner/azure-apim-classic-secrets.html`

- "How to read this page" says each step's last line gives an ATT&CK code, but five of the seven steps say they have none.** The lede reads: "The last line of each step gives the name the technical version uses, with its code from MITRE ATT&CK". Steps 1, 4, 5, 6 and 7 each say "It has no ATT&CK code" (Step 4: "They have no ATT&CK code"). Suggested wording: "with its code from MITRE ATT&CK where it has one". Deck finding 3 came from here.
- The summary says Microsoft does not say a secret was taken, but several headlines in the page's own sources say secrets were stolen, and one attributes that to Microsoft.** The summary reads: "neither company, nor Microsoft, says a secret was taken". The source labels include BleepingComputer, "Microsoft Azure flaw exploited to steal customers' API credentials" (which "quotes the private advisory"), Help Net Security, "Azure API Management vulnerability exploited to steal customers' secrets", and CSO Online, "Attackers exploited an Azure API Management flaw to steal secrets, Microsoft warns". The page never addresses them. Check the private advisory's wording (The Hacker News has the "verbatim advisory text"). If the advisory says secrets were stolen, "nor Microsoft" is wrong in the summary, the map legend and Steps 3 and 4. If it does not, one sentence saying the headlines go further than Microsoft's own words would help a reader who has seen them.
- Step 2's "condition about how each gateway was set up" is never named.** "Its notice to customers adds a condition about how each gateway was set up" does not tell a newcomer whether the condition narrows who was exposed, or what it is. If the sources allow, name it in plain words, or at least say that it limits which gateways were at risk.
- Step 7's title says Microsoft fixed the flaw "a day after finding it", but its first sentence says the energy sector found it first.** Title: "Microsoft says it fixed the flaw a day after finding it". Body: "NSM says the Norwegian energy sector found the flaw first" and "Microsoft says it identified the issue on November 18". "A day after identifying it" would use Microsoft's own word and avoid suggesting that Microsoft found it. The deck's Step 7 heading leaves out the timing, so it is not affected.

## barracuda-44-hour-intrusion

Page: `breaches/beginner/barracuda-44-hour-intrusion.html`

- map legend item 7 ('A try to make itself a new administrator...') gives 'itself' no clear subject.
- The defenses intro says each defense covers "one step".** "Each defense below blocks, limits or catches one step of the attack." But two of the six are labelled with two steps ("Steps 1 and 3", "Steps 5 and 6"). "One or more steps" would fit.
- "How to read this page" promises a code on every step's last line, but Steps 7 and 8 have none.** The lede says: "The last line of each step gives the name the technical version uses, with its code from MITRE ATT&CK". Step 7 says "It has no ATT&CK code" and Step 8 says the same. Suggested wording: "with its code from MITRE ATT&CK where it has one".
- Step 4's "the one its account names" is unclear.** "Barracuda does not say which key let it do this, though the key to the source code is the one its account names." A newcomer cannot tell what the account names it as. Is it the only key the account mentions near this step, or the key Barracuda thinks was used? If the source allows, say which: for example, "the only key Barracuda's account mentions here is the key to the source code."
- Step 5's sentence about AI keys has no source.** "Some of the keys in the attacker's reach were for AI services." The sentences around it are all attributed ("Barracuda notes", "whose report suggests", "That report says"). If this comes from Barracuda, "Barracuda says some of the keys..." would match them.
- Step 6 calls the container "a kind of container escape", but by the page's own account nothing broke out.** The attacker started the container with the server's files already in view, while the page defines container escape as "breaking out of a container to reach the server it runs on". "A kind of" softens it, but a newcomer will picture a break-out. Something like "Using a container to reach the server below is what security people call container escape" would fit what happened.
- Step 6's closing line calls both of its steps Persistence, but two of its three techniques are filed under other tactics.** As far as I know, ATT&CK files T1610 Deploy Container under Execution and Defense Evasion (now split), and T1611 Escape to Host under Privilege Escalation. Only T1136.003 is Persistence. The beginner page copies the technical page's step names. Worth checking there.

## binance-tradertraitor-signing-service

Page: `breaches/beginner/binance-tradertraitor-signing-service.html`

- map legend item 2 says the attacker "gains control over" Engineers A and C with no hedge; step 4 hedges it with "Binance says".
- Step 3, "Why it worked":** The body attributes the missed detection to Binance ("Binance says the endpoint protection on the computer did not detect it at the time"). The why line states it without attribution: "the endpoint protection did not flag it at the time."
- Step 4 against step 5:** Step 4 states as fact that the token "gave permission to deploy containers", and its new word says "this one allowed deploying containers". Step 5's why line attributes the same claim to CSO Online ("CSO Online, which reported on the case, says it let its holder deploy new containers"). The page should attribute it in both places or in neither.
- Step 4 title and map route point 2:** "the attacker used an internal AI tool to gain control over two more engineers" drops the "Binance says" and the quote marks the step body uses ("Binance says, the attacker used an internal AI tool to "gain control over" two more engineers"). The route's "the attacker gains control over two more engineers" does the same.
- Engineer A's identity:** Step 1 says "Binance calls him Engineer A". Step 4 says "the engineer Binance calls Engineer A, the same label it used for the engineer in June", which seems to stop short of calling them the same person. But step 3 ("this was Engineer B's computer, not Engineer A's") and the map treat them as one person. If the page means to leave it open, say so. If not, the step 4 wording reads as an unexplained hedge.
- Summary:** In "That container reached the service that signs Binance's transfers, and the service signed them", "them" refers back to "Binance's transfers". Read literally, the service signed Binance's own transfers, not the attacker's. "...and the service signed the attacker's transfers" would be clearer.
- Defenses intro:** "Each defense below blocks, limits or catches one step of the attack", but three of the six defenses are labelled with two steps ("Steps 1 and 3", "Steps 4 and 5", "Steps 5 and 6").

## black-october-ai-platforms

Page: `breaches/beginner/black-october-ai-platforms.html`

- the Wiz disclosure is only inside the summary sentence, never the standard "(disclosure: the site's author works at Wiz)" wording, so the deck gate's Wiz check does not run on this page (the deck carries the standard wording on At a glance).
- step 6's closing line pairs tactic "Impact" with T1078.004 Cloud Accounts, which ATT&CK does not list under Impact; check against the technical page.
- "Regions" is defined only in step 2's text; step 7 and the defenses use "US regions" and "region limit".
- The ninth platform is never named.** Step 5 opens "Wiz's list names nine platforms", but the page names eight: Fireworks AI, Zeabur, Lightning AI, Warp, OpenCode, CommandCode, Railway and Northflank. Trigger.dev appears only in the "Ready for the technical version?" box and in Primary Sources, so a reader cannot tell whether it is the ninth or one of the "five more platforms" Wiz added later.
- The CVE source is never explained.** "CVE-2026-98432: CVE record" is a Primary Source, but nothing in the page's text mentions a CVE or says which platform or flaw it concerns.
- "The reported theft" has no reporter and no time.** The Step 6 title, its body, map legend item 5 and the Step 6 defense all measure from "the reported theft", but the page never says who reported it or when, or which break-in it was ("does not say which"). A newcomer has nothing for "within 30 minutes" to count from.
- The scope of "Wiz says" in the summary is unclear.** "Wiz says no single flaw links them, but in several the target was the same: AI keys that customers had stored on the platform." The reader cannot tell whether "the same target" is Wiz's finding or the page's own claim. The deck's promise states it as fact, which is faithful to one reading.
- Closing-line technique pairings.** Step 1's "these steps are both Initial Access" carries T1552.001 Credentials in Files, which ATT&CK files under Credential Access, not Initial Access. "These steps are both" also reads oddly on a page where Step 1 is one step. Step 6's "Impact" carries T1078.004 Cloud Accounts, which ATT&CK files under Initial Access, Persistence, Privilege Escalation and evasion, not Impact. Step 8's "Monetization" is not an ATT&CK tactic: T1657 Financial Theft is filed under Impact. Worth a look on the technical page these lines are copied from.

## bybit-safe-wallet

Page: `breaches/beginner/bybit-safe-wallet.html`

- steps 2 and 5 say "from the primer" ("the second proof from the primer", "the small signing devices from the primer"); no section is called the primer (its heading is "Six ideas to know first").
- Map legend item 3 and step 7 use "the theft" differently.** The legend says "After the theft the clean code goes back". Step 7 says the clean code went back "before the wallet was emptied", about two minutes after the takeover transaction. Elsewhere on the page "the theft" means the whole event ("two days before the theft"). "After the takeover" would remove the conflict.
- "CDN" in a defense heading.** "Compare the files the CDN hands out with the files the build made" uses an acronym that is explained only in the Bucket idea's small glossary line ("CloudFront is a CDN"). The deck swaps in "CloudFront", which is faithful. The page could say "the files CloudFront hands out".
- "the primer".** Steps 2 and 5 refer to "the second proof from the primer" and "the small signing devices from the primer". The section is headed "Six ideas to know first", and the word "primer" appears nowhere else on the page.
- Step 1, "one of the very few staff with higher access".** The step text does not say what the access was to. Only the Production environment entry in "New words" ties it to the live service.

## capital-one

Page: `breaches/beginner/capital-one.html`

- the summary, map, route and step 2's main text say the firewall server itself was tricked into fetching the keys; step 2's own paragraph says that detail is disputed (Appsecco suggests an application behind the firewall made the request).
- the stats call Thompson "a former AWS employee"; step 1 calls her "a former AWS engineer".
- GuardDuty alerts on keys used "from an address outside AWS", but the page only says she used them "from outside the account", so it implies without saying that GuardDuty would have fired.
- The summary, map and Step 2 say the firewall did the fetching, while the page's own dispute paragraph says this is argued over.** The summary says: "She sent the bank's misconfigured firewall a web request that got it to fetch its own secret keys". The map's route item 2, the Step 2 body ("The server fetched that address as though the request were its own"), the Step 2 comparison ("Firewall server: fetches it as its own request") and the Step 2 defense ("Have the firewall refuse requests ...") all say the same. The next paragraph then says "One detail is still argued over": the Justice Department's complaint says only that a firewall misconfiguration let her commands reach the server, and Appsecco "suggests an application behind the firewall did, and that the firewall was bypassed". So the main narrative is more certain than the page's own account of the sources. The deck follows the page here, including the Answers slide ("she sent the firewall server a web request ... The server fetched it as its own"). Suggested fix: hedge the summary and the Step 2 body ("most accounts say the firewall itself was tricked"), or word them so they hold under both readings ("a request from outside got Capital One's firewall server to hand over its keys").
- Step 3 says "because of this breach"; the Step 3 defense says "after this breach".** The Step 3 "Why it worked" reads: "AWS built a second version of the service because of this breach". The defense reads: "The version AWS built after this breach, IMDSv2". "Because of" is a claim about AWS's motive. Unless a cited source says so (check whether the cited AWS IMDSv2 blog post names Capital One), "after this breach" in both places is safer.
- "In 2019 the metadata service answered that for any request" makes the weakness sound past.** Version 1 still answers this way on any server that has not been set to accept version 2 only, which is what the Step 3 defense ("Set every server to accept version 2 only") implies. A newcomer can read "In 2019" as "no longer".
- "Who did it: Paige Thompson" is unhedged, but the only legal steps the page mentions are an arrest and an indictment ("alleges").** One line on how the case ended would support the flat attribution. To my knowledge she was convicted by a jury in June 2022; verify this with the Justice Department before adding it.
- Step 2 cites "The Justice Department's complaint", but Primary Sources lists only the superseding indictment.** Either add the complaint to the sources or cite the indictment in Step 2.
- The "$80M fine (a civil penalty)" stat does not say who imposed it.** A newcomer can take it as part of the criminal case against Thompson. A bank regulator imposed it, not the court; naming the regulator (and the year) would prevent that reading.
- The map's "never goes in" can confuse.** The map text says "The attacker starts outside it and never goes in". Arrow 4 on the map runs from the attacker into the dashed box to reach "Cloud storage". What the page means is that she never ran anything on Capital One's servers. "never logs in to any of its servers" would match the arrows. The deck's map slide repeats "never goes in".

## chaindrop-keyv-npm

Page: `breaches/beginner/chaindrop-keyv-npm.html`

- step 5 heading says the worm "left a trap that fires when a stolen token is cancelled" with no source named; the body credits the watcher to SANS only and says Elastic's report does not cover it.
- summary "by August 6 more than 400 packages were infected" has no source, while the header stat says "by Elastic's count".
- The page never says what CHAINDROP is.** It is in the H1, the map's title ("Map of the CHAINDROP attack") and the Elastic source label, but no sentence says whether it names the worm, the campaign or Elastic's report. The deck's title ("CHAINDROP / keyv 2026") brings the name in with nothing to explain it, because the page offers nothing to take. A clause in the summary, such as "the worm Elastic calls CHAINDROP" if the source supports it, would fix both.
- "an order Socket gives too" is ambiguous.** In the Step 5 defense it can mean Socket gives SANS's whole sequence (cut the machine off, copy, remove, then cancel), or only the last part (cancel tokens last). Step 5 itself credits Socket only with "deal with it before cancelling any token". Check Socket's post and say which. This ambiguity is what led to deck finding 1.
- Several claims about the watcher are stated as fact, though the page reports it from SANS alone and notes that Elastic's report does not cover it.** These are: the Step 5 title ("left a trap that fires when a stolen token is cancelled"), its "Why it worked" ("The watcher turns the usual first response ... into its trigger"), the Credential rotation definition ("Here, cancelling the stolen token is what sets off the watcher"), and the "Cancelling a stolen token, two results" figure ("the watcher notices within 60 seconds", where the 60 seconds is SANS's figure). The summary and Step 5 body say "SANS reports". The deck adds "SANS reports" to its Step 5 heading but follows the page elsewhere.
- The page does not explain how a worm on a developer's laptop could publish through trusted publishing.** Its own definition says trusted publishing works from "one named automated build, with no stored token to steal". Step 4 and the Step 4 defense say Socket reports the worm using it, but a newcomer cannot see how the worm reached such a build. One clause from Socket on how it happened would make the defense "limit which automated builds may publish" make sense.
- The prose dates only the discovery, not the takeover.** It says Elastic spotted the attack on August 4, 2026. The header badge says "August 2026", and the JSON-LD says "In August 2026 attackers compromised the maintainer". The deck's promise ("In August 2026, attackers took over the account") rests on those two. If the sources do not date the takeover itself, the JSON-LD is more specific than they are.

## change-healthcare-alphv

Page: `breaches/beginner/change-healthcare-alphv.html`

- the page never says who UnitedHealth is or how it relates to Change Healthcare, so a newcomer does not learn why UnitedHealth paid.
- the Step 1 defense says the missed login pages are "usually old systems that nobody owns, which is what the attackers used here"; no step says the Citrix portal was an old system nobody owned.
- the "largest US healthcare breach" stat carries no attribution, while Step 04 ties the 192.7 million figure to UnitedHealth's 2025 count.
- Step 3 says "Pharmacies and doctors use it as a go-between" while its picture says they "depend on it without ever having chosen it", and the concentration-risk word says providers "had no relationship with" the company; a newcomer reads these as contradicting, and "no relationship" has no hedge.
- the summary says "attackers from the ransomware group ALPHV" while step 4 says the break-in was done by "a partner using ALPHV's tools" who fell out with the core group.

## chaosdb-cosmos

Page: `breaches/beginner/chaosdb-cosmos.html`

- the Wiz disclosure is worded "This page draws on Wiz's published research, and the site's author works at Wiz." rather than the inline "(disclosure: the site's author works at Wiz)" form, so the deck gate's Wiz check does not apply to the page.
- "Fortune 500" (summary and first stat) is never explained.
- step 3 says "That is why Microsoft told customers to replace their keys", step 4 says Microsoft "contacted the customers it identified as possibly affected"; the looser step 3 wording carries into the deck's questions.
- the page calls itself "research, not a breach" yet says "The whole attack on one map" and "would have stopped the key theft" for the researchers' own moves.
- the stat "Open for months before the researchers found it, Wiz says" has no support in the body (2019 notebooks added, Feb 2021 on by default; never when the flaw began).

## circleci-session-theft

Page: `breaches/beginner/circleci-session-theft.html`

- step 3 is labelled Privilege Escalation but its closing line cites T1552.007, a Credential Access technique.
- the Step 1 defense says "Assume the antivirus will miss a stealer"; the page defines only "infostealer".
- the OAuth new word says "CircleCI held one for each customer"; "one" has no referent (OAuth is "a standard way"). Suggest "held an OAuth token for each customer".

## cloudflare-thanksgiving-2023

Page: `breaches/beginner/cloudflare-thanksgiving-2023.html`

- The summary says "The attacker got in with four credentials". The steps show fewer used to get in.** Step 2 has the Moveworks token and the Smartsheet account getting the attacker into the Atlassian system, and a third credential reaching a separate AWS environment. Step 7 says of the fourth: "One leaked account was for Bitbucket, but Cloudflare does not say it was used here, or how the attacker reached Bitbucket." Check the summary against Cloudflare's post. If Cloudflare says all four were used, Step 7's sentence needs to agree. If it doesn't, the summary should say the attacker "held" four, or "used leaked credentials". The deck's promise ("an attacker used them") follows the summary.
- The Internet Archive source label's "(wiki total given as 14,099)" means nothing to a beginner.** No other part of the beginner page mentions a wiki total, so a reader cannot tell what the number counts or why it matters. The deck had to cut it anyway, because a link label is limited to 14 words.
- Spelling.** Step 5's red team definition says "test their own side's defences". The page's own section heading and labels use "defense". The deck's Step 5 notes (line 110) copy "defences".

## codecov-bash-uploader

Page: `breaches/beginner/codecov-bash-uploader.html`

- step 1 dates the key theft "On January 31, 2021", but the page's timeline says "Jan 31 The changes begin"; January 31 looks like the first change to the script, not when the key was taken.
- step 5 "Most found out during the incident that they had none" is a sweeping unattributed claim.
- step 1 "The attacker needed no flaw in Codecov's product itself" follows blame on Codecov's Docker image, which a newcomer may read as its product.
- step 3 maps the theft to T1552.007 Container API, but the uploader read the build's environment variables, not a container-management API. Same on the technical page.

## codefinger-s3

Page: `breaches/beginner/codefinger-s3.html`

- Step 1's "Why it worked" says flatly the keys "nobody had changed" and "Nothing was watching for the keys being used from somewhere new", while step 2 says no report says whether victims had data events on; no hedge or source.
- Step 5 "Victims who did not pay before the timer ran out lost the files for good" has no hedge, though the page's own defense says versioning or backups would keep the originals and it does not say whether victims had either.
- Step 1 "Automated scanners hunting for exposed keys harvest them within minutes" is a flat general claim with no Primary Source; "can harvest" would be safer.
- the defenses intro says "Each defense below blocks, limits or catches one step" but three of five are labelled with two steps.
- the source label "AWS: Logging S3 API Calls with CloudTrail" uses "API", never explained on the page; "S3" is explained only in a small note though the title and three source labels use it.

## cursor-marketplace-claude-code

Page: `breaches/beginner/cursor-marketplace-claude-code.html`

- Three places state as fact what Step 2's text attributes to Cursor.** Step 2's text says "Cursor says the attacker used credentials from the traces to reach some SaaS tools". The map's route item 3 ("Credentials left in some of those records open online tools that Cursor uses"), the Step 2 title ("Keys left in some records opened online tools Cursor uses") and the Step 2 defense ("The break-in spread because a few traces still held working credentials") have no attribution. Only Cursor's account links the traces to the tools.
- "No source says where that credential came from" may be broader than the evidence.** Step 3 says this, adding "the traces or the online tools". The technical page quotes Cursor's update as "a stolen credential from the exposed data from our internal system". If that quote is right, Cursor does say where the credential came from, just not which of the two. "Cursor says only that it came from the exposed data, not whether from the traces or the online tools" would match.
- Step 5's "Why it failed" is firmer than the step it explains.** The step says "Cursor says this failed on most computers", that Cursor blames bugs, and that the extension "lacked them [administrator rights] on most Macs and Windows computers". The Why line drops the attribution ("Turning on the SSH server mostly failed") and says the code "had no way to get" administrator rights, which is stronger than "lacked them on most".
- Step 6's picture says the report was sent; the step says only that the code tried.** The picture: "The device also posts a postcard to the attacker". The text: "it tried to send its notes", and "Cursor says the report was sent, Microsoft says the code attempts to send it, and no one has shown what the server received." "tries to post a postcard" would match.
- Step 4's "differ from the real extension in one file" has no real counterpart for 2.1.313.** Step 3 says 2.1.313 is "a number Anthropic never released". "differ from the real 2.1.312 in one file" would be exact, if that is what the sources compared.
- "How to read this page" says every step "explains why it worked".** Step 5's line is "Why it failed" and Step 7 has none. "Most steps explain why it worked" would fit.

## entra-id-actor-token

Page: `breaches/beginner/entra-id-actor-token.html`

- Step 6 is labelled Impact, but its technique is T1098 Account Manipulation.** To my knowledge ATT&CK files T1098 under Persistence and Privilege Escalation, not Impact. The step does describe changing roles and adding lasting access, which fits T1098, so the tactic name may be what is off. Check the technical page's mapping. The deck quotes the closing line as the page gives it.
- Step 7's technique describes an attacker turning logging off, which this step says did not happen.** The closing line maps it to "T1685.002 Disable or Modify Tools: Disable or Modify Cloud Log". The step itself says the reads were never logged in the first place, and the changes were logged under a misleading name. Nothing was disabled or modified. If ATT&CK has no closer technique, a line saying the mapping is the nearest fit would stop a reader taking it as something the attacker did.
- Step 1's "Why it worked" ends with "no rules in front of it" without saying which rules.** The step body means Conditional Access ("Conditional Access never checks it either, because nobody is signing in"). "No sign-in rules in front of it" would say so. The deck's slide already reads it that way ("no sign-in rules").
- Step 5's "finds real ones in minutes to hours" is stated as plain fact with no source named.** It is an estimate for an attack nobody is known to have run. If it is Mollema's estimate, "Mollema estimated" would match how Step 4 attributes the national-cloud point to him ("Mollema thought those were probably not affected"). The deck follows the page.

## event-stream-npm

Page: `breaches/beginner/event-stream-npm.html`

- the summary says the volunteer "added another package with hidden code", but steps 2 and 5 say the package was added on September 9 and the hidden code went in on October 5.
- "Volunteer" names two different people.** The summary ("gave it to a volunteer who asked") and the Step 1 title ("a volunteer who offered to take it over") use the word for the attacker. The Step 1 analogy ("A volunteer designed one of its most popular hinges") uses it for Tarr. The deck puts both on the same Step 1 slide, in the heading (line 71) and the picture field (line 76). Something like "An unpaid designer made one of its most popular hinges" in the analogy would keep "volunteer" for the attacker alone.
- The page hedges and then doesn't.** Step 1 hedges "by his own account, had not used it for years", but Step 1's "Why it worked" ("a package he no longer used") and the second Step 1 defense ("stopped needing it") state the same thing as plain fact.
- Step 1's mapping names impersonation the page never describes.** The closing line is "T1684.001 Social Engineering: Impersonation", but the step says the attacker "simply asked", under his own handle. Nothing on the page says he pretended to be anyone.
- The attacker's motive is stated as fact.** Step 4 says "It ignored smaller wallets, to lower the chance of anyone noticing", and its "Why it worked" repeats this. Why the attacker did it is an inference, and it carries no "likely" and no source.
- "A question nobody has answered since"** (Step 5) is a sweeping claim with no source.
- "Deals with the cause of this attack"** (the second Step 1 defense) is a strong causal claim with no hedge. The attacker caused the attack; paying maintainers deals with what made the handover likely.
- "He did what open source expects in that case"** (Step 1) states a generalization about open source as fact.

## gmo-onamae-desktop-cloud

Page: `breaches/beginner/gmo-onamae-desktop-cloud.html`

- map legend item 4 says "the attacker may have taken broker logins"; step 4 says "a third party may have obtained these logins" (two different actors for the same thing).
- step 5 "Why it worked" says drive sharing "was on by default to make the service convenient" as plain fact; the prose above credits it to @IT.
- Step 5 states "on by default" and the failure to switch it off as plain fact. The body attributes both.** The title ("Drive sharing, on by default, put files on customers' own PCs within reach of the infected desktops") and Why it worked ("Drive sharing was on by default to make the service convenient. Nobody switched it off as the risks grew.") carry no attribution. The body has: "According to @IT, an ITmedia news site, the setting had been turned on for customer convenience. GMO said that not switching it off as risks grew was a lapse in risk analysis." The body also never says "by default": "had been turned on" is a different claim from a default setting. The deck repeats the unattributed form on the step 5 Why line and in the first Answers slide.
- "Drive sharing" and "drive redirection" are never said to be the same thing.** The title, the comparison figure, Why it worked and the step 5 defense say "drive sharing". The body and the new word say "drive redirection". A beginner has to infer that they are one setting. One clause in the step 5 body, such as "a setting called drive redirection, which shares the PC's drives", would tie them together.

## hexpm-registry-rce

Page: `breaches/beginner/hexpm-registry-rce.html`

- the map legend says every attacker request was refused 'from 18:33:48', but step 3 says the 69 trick requests ended at 18:29:33; the refusal time is unexplained.
- The legend and Step 8 refuse "every request from the attacker" from 18:33:48, but the page's 69 requests ended at 18:29:33.** Step 3: "Between 18:16:00 and 18:29:33 UTC on November 23, the attacker sent 69 requests". Map item 3 and Step 8: "from 18:33:48 every request from the attacker was refused". The page never says that the attacker kept sending requests after 18:29:33, so a beginner cannot tell what was being refused four minutes after the last one. The technical page says further requests kept arriving, and being denied, until 18:38. One clause in Step 8 would close the gap. Related: "took full effect between 18:30 and 18:33" sits beside a refusal time of 18:33:48, which a careful reader may count as later than 18:33.
- Step 2 does not say which address did the repeated downloads.** "Hex.pm went back through its records for the attacker's two addresses ... It found repeated downloads" can be read as either address or both. The technical page says the review covered "both attacker addresses" but does not say both downloaded either. If Hex.pm's post says, the beginner page could too. That would also settle finding 1 above.
- The signing key's status is as of November 29, 2026, three weeks before this deck's as-of date.** Stat 4 ("nothing public shows it replaced as of November 29, 2026"), Step 6 (Hex client v2.7.0 the newest, the new key still a draft proposal) and the last defense ("until the new Hex client is out") all depend on that check. Recheck the Hex client releases and the public keys page before publishing. If a new client or key has shipped, the page and the deck both need the update.

## huggingface-agent-intrusion-timeline

Page: `breaches/beginner/huggingface-agent-intrusion-timeline.html`

- two Primary Sources share the URL openai.com/index/pacing-model-development-cyber-capabilities/ ("...in an era of cyber-critical capabilities" and "...on cyber capabilities"); looks like a duplicate.
- the "Ready for the technical version?" box says it "covers the same twenty-eight steps", but the beginner page tells the story in eight steps.
- A duplicated source.** "OpenAI: Pacing model development in an era of cyber-critical capabilities" and "OpenAI: Pacing model development on cyber capabilities" both link https://openai.com/index/pacing-model-development-cyber-capabilities/. The 37 Primary Sources are 36 distinct links.
- "about 700 of them attacked Hugging Face ... and broke in".** The summary's shared subject makes all 700 the agents that broke in, while Step 7 says "The one path that worked was hard to see, because it was buried among thousands of failed attempts." Something like "about 700 of them attacked Hugging Face, and they broke in" or "and got in" would keep the number on the attack. The deck's What happened notes (line 19) quote the summary as it stands.
- Unattributed claims the body elsewhere attributes.**
- Step 6: "No other models, datasets or published software were affected." This is presumably Hugging Face's own finding (Step 5 attributes the matching check: "Hugging Face checked afterwards and found that nothing it publishes had been tampered with"). Deck notes line 148 repeat it.
- Step 5 new word: "Supply-chain attack: ... It was the worst case here, and it did not happen." The body gives that as "The worst case, Hugging Face says" and as Hugging Face's own check. Deck line 126 repeats the flat version.
- Header stat: "a second group of agents found on about 30 public sites". Step 8 attributes it: "Researchers and members of the public have since tied that group to about 30 public sites." Deck notes line 13 follow the stat.
- Step 7: "The agents knew the attack was out of bounds and said so". "knew" states the agents' state of mind as fact; the evidence is presumably their own messages in OpenAI's report. Deck notes line 160 repeat it.
- "Since then OpenAI has paused some training".** The page's own source labels say training resumed: "Reuters (via WSAU): OpenAI resumes frontier AI training after security overhaul (October 23, 2026)" and "MIXED News: OpenAI paused frontier AI training for 11 days (October 25, 2026)". Read in December, the present perfect suggests training is still paused. Deck notes line 172 repeat it.
- "one step" in the defenses intro.** "Each defense below blocks, limits or catches one step of the attack", but the first defense is labelled "Steps 1 and 2". The deck's notes (line 207) repeat the sentence.
- Spaced hyphen in the date badge.** `<span class="inc-year">May - July 2026</span>` uses " - " as a range dash. The same pattern is on circleci-session-theft, microsoft-sas-leak and midnight-blizzard-microsoft. It does not reach the deck.

## huggingface-openai-agent

Page: `breaches/beginner/huggingface-openai-agent.html`

- The August 26 reports contradict the steps; they do not just add to them.** The summary says the reports "added what the steps below leave out", but "they already held the answer they were supposedly stealing" undercuts Step 3's motive and its "Why it worked" (going after the answers because the goal set no limits). "Roughly 1,200 AI agents ... rather than one model" also undercuts Step 1's "one of its models got out". Step 3's body still says "No person chose Hugging Face as the target" with no hedge, and the map legend's "It picks Hugging Face" has no "OpenAI says" (the Step 3 title has one). The deck's route point 2 (line 47) copies the legend as written.
- One model or several, in OpenAI's own account.** The summary ("one of its own AI models") and Step 1 ("one of its models got out") say one model. Step 3 ("OpenAI said its models linked one flaw to the next") and Step 7 ("came from its own models", "OpenAI says its models did it") say several. The deck carries both: What happened says one model, and the Step 7 heading (line 142) says "its own models". A reader cannot tell which OpenAI said.
- Step 4 uses a later record inside a late-July framing.** "A fuller record published later, including a minute-by-minute account from Hugging Face" has no date. The summary says the page tells the story as known in late July 2026, so it is unclear whether the HDF5 finding falls inside or outside that frame.
- "An attacker that did not exist" (Step 7).** On the page's own account the attacker did exist: AI models, or 1,200 agents according to the August reports. The sentence presumably means a human attacker. "The break-in would have had no explanation" is also an unhedged guess about what would have happened.
- Unattributed judgements in Step 1.** "What turned the test into an incident was not the models themselves but two things around them" and "Testing like this is legitimate safety work" are in the page's own voice with no source. The first also uses the "not X but Y" pattern that `docs/agent-lessons.md` section 2 lists as a tell.
- "The answer" against "the test's answers".** The summary says "the answer they were supposedly stealing" (singular), and everywhere else it is "the test's answers". It is unclear whether this means the same thing.

## kaseya-vsa-revil

Page: `breaches/beginner/kaseya-vsa-revil.html`

- Step 5 is the only step labelled "Why it failed" and it points to what "the technical version does not say", which reads oddly on a beginner page.
- step 5 "victims still waiting criticized the delay": as commonly reported, the FBI's hold on the key became public in September 2021, after Kaseya's decryptor went out in late July, so the criticism came afterward. Check against the technical page's sources.

## lastpass

Page: `breaches/beginner/lastpass.html`

- Step 1: the attribution's reach is unclear.** "LastPass says it does not know how, because the attacker covered their tracks and a planned update ... wrote over the laptop's own records" can be read either way: as LastPass's explanation, or as the page's own statement of fact. If the cover-up and the overwritten records come from LastPass's disclosure, say so outright: "LastPass says it does not know how. It says the attacker covered their tracks, and ..."
- Step 4 defense is more certain than the step it answers.** The defense says that with a touch device "the chain would have broken here". But the step says the engineer already used MFA and "LastPass has not said how the attacker got past it". If the attacker got past MFA by riding a session already open on the compromised home computer, a touch on each sign-in might not have stopped it. "Would likely have broken here" matches what is known. The touch "every time someone opens the keys" is stronger than a sign-in check, but the page does not say how it would hold on a computer the attacker controls.
- The source label "forfeiture complaint" is legal jargon the page never explains.** The technical-version box calls the same thing "a 2025 court filing about one large cryptocurrency theft". A beginner reading the sources list cannot connect the two. Consider "court filing" in the label, or a few words of explanation.
- "More than two years earlier" has no reference point.** Step 3 says the Plex flaw was "listed under a CVE number more than two years earlier". Earlier than what? Presumably the break-in. "More than two years before the break-in" would be clearer.

## lightdash-cloud

Page: `breaches/beginner/lightdash-cloud.html`

- "How to read this page" says each step "explains why it worked", but step 4's line is "Why it failed" and step 8 has none.
- step 7's "Why it worked" opens by saying Lightdash does not say the changing connections helped, then gives a stated takeaway; the label does not fit.
- Step 6 title is less hedged than its body.** The title says "a third flaw gave it an admin session on Lightdash's internal instance". The body gives that claim to the report ("It says the attacker came away with an organization-admin session") and adds that "Lightdash gives no more detail on how" the flaw exposes sessions.
- Step 1's Reconnaissance new-word line is less hedged than its body.** "Here it was the probes and the test accounts" calls the October and November probes the attacker's reconnaissance as plain fact. The body only says "Lightdash says they look like the same tooling as the later attack".
- The defenses intro says "Each defense below blocks, limits or catches one step of the attack."** Two defenses are labelled "Steps 3 and 6" and "Steps 2 and 8".
- Step 7's "Why it worked" panel argues against itself.** It opens "Lightdash does not say the changing connections helped the attack", then follows with a stated takeaway: "The lesson for defenders is that ...". The label doesn't fit what the panel says.
- The Step 4 defense has an unclear phrase.** "deleted 30 unused dedicated instances, the 14 among them" would read better as "including the 14 the attacker signed up on".
- Source count (for the controller).** The page lists 29 Primary Sources (14 plus 15 MITRE entries), not 30. The deck's 15 sources plus the "Every source for this story" row still follow the rule.

## litellm-1-107-release-hijack

Page: `breaches/beginner/litellm-1-107-release-hijack.html`

- steps 4 and 5 both use T1677 Poisoned Pipeline Execution but label it "Credential Access" in step 4 and "Execution" in step 5.
- steps 1 and 6 use stage names that are not ATT&CK tactics ("Credential Exposure", "Supply Chain"); may be deliberate, worth a check.
- The summary's disclosure follows "the news site The Register".** "...as reported by the news site The Register, put downloads at about 49,000. Research by Wiz is one of the sources for this page, and the site's author works at Wiz." "This page" helps, but "the site" still sits closest to The Register. "csoh.org's author" or "this site's author" would settle it. The disclosure is also not in the inline "(disclosure: the site's author works at Wiz)" form, so the deck gate's Wiz check does not run on this page (the same as the other pages listed in page-findings.md).
- Step 5 claims two stolen maintainer tokens, but the body shows one.** Why it worked: "two stolen maintainer tokens could do what two engineers could". The body says the second maintainer's token pushed the refused change and gave the final approval. It says only that the staging run and the real release "was then started" and "followed", without naming a token. The third maintainer's token appears only in Step 6, deleting the runs. If a second maintainer token started the release, say which one.
- Signed images, or a signed release?** Step 6's text says "The release workflow signed the images". The map legend (item 5, "builds the poisoned version ... and signs it") and the Step 6 comparison ("builds it, signs it, publishes it / PyPI and Docker Hub ... A poisoned release with a valid signature") say the whole release was signed, including the PyPI files. Step 6 explains PyPI's acceptance through Trusted Publishing, not a signature. If only the images carried a signature, the legend and the figure overstate it.
- Step 3's "An experimental tool had become the most valuable system LiteLLM ran" is unattributed and absolute.** It reads as the page's own judgment. If it is LiteLLM's description, attribute it. If not, something like "had become one of the most powerful systems LiteLLM ran" is safer.
- Step 4: "Both runs were deleted within about three minutes."** Three minutes from what: each run starting, or the first run? The reader cannot tell.
- Step 7, two loose pronouns.** "A .pth file is a small settings file that Python ... reads every time it starts, and it can run code": the second "it" can be read as Python. "Anyone who registers its GitHub account again could reach them": "its" has no clear owner. It means the account that held domain.txt.

## litellm-pypi-teampcp

Page: `breaches/beginner/litellm-pypi-teampcp.html`

- step 1 closing line pairs Resource Development with T1195.001 (an Initial Access technique); step 2 uses T1552.007 and T1555 for a token read from a build job (loose fit); step 6 is labelled Lateral Movement but its techniques are T1078.004 and T1613 (Discovery).
- the link to the technical version reads "LiteLLM / PyPI 2026" while the page title says "LiteLLM / TeamPCP".
- Header and summary are surer than step 1 about the root cause.** Step 1 hedges it: "LiteLLM's own advisory says the incident appears linked to this wider Trivy compromise." The header stat gives "Root cause: the security scanner in the build pipeline, by LiteLLM's own account" with no "appears". The summary says "The people who run LiteLLM traced the attack to Trivy". Step 2 rests the firmer version on one maintainer ("said plainly"). The header could name that source ("by a LiteLLM maintainer's account") or carry the advisory's "appears".
- Summary attribution is unclear.** In "The people who run LiteLLM traced the attack to Trivy...: TeamPCP had poisoned Trivy, which handed over the pipeline's token", the reader cannot tell whether the part after the colon is LiteLLM's account or the page's.
- "Fingerprint" appears before it is defined.** Step 3's Pinning definition uses "a fingerprint of its contents". The page defines fingerprint only in the defenses section.
- The ATT&CK mappings look loose. They come from the technical page, so check them there.** Step 2 describes a CI step reading a job's environment variables and secret files. It maps to T1552.007 (Container API) and T1555 (Credentials from Password Stores), and neither technique covers that. Step 4 is labelled Execution, but T1546 Event Triggered Execution is listed under Persistence and Privilege Escalation. Step 6 is labelled Lateral Movement, but its text describes discovery: the code asks what the token can reach. Also, T1078.004 (Cloud Accounts) is not a Lateral Movement technique, and the token was a Kubernetes service account token.
- The Trivy glossary link in step 1** points to `glossary.html#term-iac-scanners`, the IaC scanners entry. The same step calls Trivy a vulnerability scanner and links that term separately.
- Step 7 opens with an unclear "It".** In "The last stage meant that removing the package was not enough. It wrote a program called sysmon.py", "It" has no clear antecedent. It should be "The hidden code".
- Step 4 gives a judgement as plain fact.** "The side effect was an accident" has no attribution. If this comes from researchers' reading, it could say whose reading it is.

## log4shell

Page: `breaches/beginner/log4shell.html`

- Step 1 defense "Blocking outgoing connections by default ... would have stopped most attacks even on servers not yet patched" is an unhedged counterfactual; lookups could also leak secrets through DNS requests unless DNS is restricted too.
- Step 4 defense "Paying them is the only defense that addresses that condition" is an absolute editorial claim, and "that condition" points back to step 4's text.

## m365-token-spray-replay

Page: `breaches/beginner/m365-token-spray-replay.html`

- Step 3 defense "In the 28 or 29 organizations it got into, nothing stopped it": "it" could be the rented address or the attacker.
- Step 6 defense names an "RSS Subscriptions" folder the page never explains (the step explains RSS Feeds and Conversation History).
- "campaign" used several times unexplained; "access token" in the Steps 3 to 5 defense has a glossary link but no plain definition.
- "Servers" is used before it is explained.** The summary and the map's lede both say "rented servers", but the page does not explain "server" until Step 2. "Internet addresses" works the same way: the header stats use the phrase, and Step 3 explains it.
- "Access token" is never explained.** The "Steps 3 to 5" defense says a reset "does not cancel an access token that an app already holds. That token stays valid for about 90 minutes". The Session token idea names only the session token, the session cookie and the refresh token, so a newcomer cannot tell which of these the access token is, or why a reset leaves it valid.
- The "Step 3" defense does not say how requiring MFA stops a token that already carries MFA.** The page says the stolen token "already carries that check", and then that requiring MFA works because "a rule like this is checked even after a stolen token is accepted". It never says what the rule checks that the token does not, so the two statements read as contradicting each other.
- Step 1's third source is left vague.** "A third source was social engineering during a real sign-in" gives no picture of what happened. The analogy's "talked into confirming it at the real desk" describes the device code route, so the reader cannot tell whether this is a separate route or the same one.
- "Remove any app the user does not recognize" is ambiguous.** In the "Steps 4 and 5" defense, "app" can mean an authenticator app registered as MFA, or any app connected to the account. The defense sits beside MFA methods, which suggests the first, but the page does not say.

## megalodon-github-actions

Page: `breaches/beginner/megalodon-github-actions.html`

- step 2 says the pushes came from new throwaway accounts with random names and 'the stolen logins gave them permission', while the summary says the changes 'went in on real logins'; the page never explains how a throwaway account carried a stolen developer's permission.
- The summary states without a hedge that every login was stolen by infostealers. The evidence it cites covers about a third.** Summary: "The changes went in on real logins, stolen from developers' laptops by login-stealing software and sold on criminal markets." Step 1's title and map item 1 say the same. The only evidence the page gives is Hudson Rock's match: "331 of the 978, more than a third, turned up in its records of computers known to be infected." The page doesn't account for the other two-thirds. It also doesn't credit the conclusion to anyone (for example "Hudson Rock concluded" or "likely"). Step 1's "the attacker bought enough to run this attack" is likewise unattributed. The deck follows the page (promise, line 4; answer, line 258).
- "Each workflow ran" does not fit the sleeping workflow.** Step 4 says Optimize-Build "never ran on its own" and was "waiting for the attacker to start it later". But Step 5's title says "Each workflow ran a hidden script on a runner", and the RCE definition says "Each planted workflow did exactly that". The page never says whether the attacker started Optimize-Build anywhere. Either say so, or limit Step 5 to the workflows that ran.
- Step 7 assumes GitHub-hosted runners.** "Runners that GitHub hosts allow unrestricted egress by default ... So nothing stood between the script and that server." The Runner idea says "GitHub can host a project's runners, or the project can run its own", and the page never says which kind the victims used. As written, "nothing stood" covers self-hosted runners too, and the page gives no basis for that.
- Four bot names, but "two fake author addresses".** Step 3 says the attacker used four names. The "Ready for the technical version?" box mentions "the commit counts for the two fake author addresses". A beginner has no way to fit the two numbers together. A few words in Step 3 would settle it.
- "IMDS" is never expanded.** Step 6's new word is "Metadata service (IMDS)", and the page never says what the letters stand for, though it expands "OIDC" beside it.
- Step 6's closing line names T1552.007 Container API, and nothing in the step mentions containers.** A beginner meets "Container API" with no context. Check that the technical page's mapping is meant.

## miasma-microsoft-github-repos

Page: `breaches/beginner/miasma-microsoft-github-repos.html`

- twice says "an industry group" advises an order for replacing keys and switching off the watcher program, but never names the group.
- step 5's "If it runs on a cloud server" could refer to SafeDep's copy or the Red Hat copy.
- Who took the repositories down: the summary, the "At a glance" stat and the step 8 title all say GitHub disabled them, while step 8's body says "Microsoft describes the takedown as its own". The page never reconciles the two; a reader of the stats alone gets only GitHub.
- Step 4: "Because the copy SafeDep studied fetches Bun when it is missing, the computer needs only Node, whatever else it has." This applies another copy's behaviour to the Microsoft file as a plain fact, one sentence before the page says SafeDep did not repeat its study this time. "would need only Node, if setup.js works like that copy" would match the evidence.
- Step 7's title, "Copies of the malware leave a token that can wipe the owner's files if someone cancels it", states plainly what the body attributes to Microsoft ("Microsoft describes ... Microsoft says cancelling it can run a command").
- The defenses lede says "Each defense below blocks, limits or catches one step of the attack", but four of the five defenses are labelled with two steps.
- Step 8 ends "and the technical page found no report from Microsoft on the cause". A page does not find things, and a beginner page leaning on the technical page for a research claim reads oddly; "no source reports Microsoft explaining the cause" says the same thing.
- Step 3's comparison figure labels the coding tool "its settings say: run setup.js". The settings are the project's files, not the tool's own, as the step's prose says ("Each of the four tools reads settings from the project it opens"); the figure label can suggest the tool's own settings were changed.
- Step 5: "Microsoft notified 'a small number of customers who may have pulled down content', which reads as a precaution." The "reads as a precaution" is the page's own interpretation and is not attributed to any source.

## microsoft-agent-framework-pypi

Page: `breaches/beginner/microsoft-agent-framework-pypi.html`

- step 6's "Managed identity" glossary link points to #term-service-account, not an entry of its own.
- The Register source URL slug (/2026/11/18/microsoft_onnx_runtime_github/5310858) names ONNX Runtime, not agent-framework; may be the wrong link.
- first header stat "before PyPI took it down" uses singular "it" for two versions.
- The Register source URL may be the wrong article.** The label is "The Register: Reporting, with Microsoft's statement", but the URL slug is `/2026/11/18/microsoft_onnx_runtime_github/5310858`, which names ONNX Runtime and GitHub, not agent-framework or PyPI. Check that it is the article with Microsoft's statement on this incident. The Hacker News label ("with the repositories made private") also points to something the beginner page never mentions.
- Step 8's "Why it worked" and picture read as if the same credential published 1.26.2.** "Taking a version down is not credential rotation: it leaves in place the credential that published the version" and "Pulling a jar does not take back any pass that got it onto the shelf" are offered as why 1.26.2 worked, but the same step says "No source says how 1.26.2 reached PyPI, or whether it used the same credential as 1.26.1." A hedge such as "If the same credential published 1.26.2, ..." would match the body. The deck copies the why line faithfully.
- At a glance, first stat:** "31 and 8 minutes on PyPI before PyPI took it down" uses "it" for two versions; "took each down" reads correctly.
- Package idea:** "AI agents" is never explained on the page.

## microsoft-sas-leak

Page: `breaches/beginner/microsoft-sas-leak.html`

- the page discloses only in its last summary sentence ("the site's author works at Wiz"), after it has already named Wiz; it never uses the inline "(disclosure: the site's author works at Wiz)" form at the first visible Wiz mention. The deck puts the inline form at its first Wiz mention.
- the header line "July 2020 - June 2023 (3-year exposure)" overstates "nearly three years" / "2 years 11 months" and uses a spaced hyphen as a range dash (also on breaches/microsoft-sas-leak.html:350).

## midnight-blizzard-microsoft

Page: `breaches/beginner/midnight-blizzard-microsoft.html`

- the Step 2 defense says to alert when "an app is given extra credentials to sign in with", but no step on the page says the attacker gave any app extra credentials (Step 2 only says the attacker gave the new apps the mailbox right).
- the header stat "Up to 10 times more password guessing in February than in January" is stated as plain fact while step 4 attributes it to Microsoft; the tile could carry "Microsoft said".
- the Step 1 defense "A password spray only works against accounts without a second check" is too broad (a spray can still find a valid password on an MFA account; MFA stops the sign-in). Suggested: "A guessed password alone cannot get into an account with a second check".

## mini-shai-hulud-tanstack

Page: `breaches/beginner/mini-shai-hulud-tanstack.html`

- the "Who: TeamPCP (claimed, not proven)" stat is the only place the page names TeamPCP; it never says who made the claim.
- Wiz is disclosed only in the summary sentence, never in the inline "(disclosure: the site's author works at Wiz)" form, though step 5 names Wiz beside Snyk (deck carries the inline form on What happened).
- The TeamPCP attribution has no source.** The header stat "Who: TeamPCP (claimed, not proven)" is the only place in the page body that names TeamPCP. The page never says who made the claim (the group itself, or a researcher) or which source reports it, so a reader cannot check the hedge. One sentence in the summary or in Step 1 that names the source would fix this.
- "Mini Shai-Hulud" is never explained.** The name appears only in the title and in the source labels. A newcomer is not told what it names. The page also does not link the site's own Shai-Hulud page, which the name seems to echo.
- "No person's publishing token was stolen" (summary) is too broad.** It reads as true of the whole incident. But in Step 5 the worm hunts for tokens on infected machines and publishes with them, and in Step 7 it sends GitHub tokens out. The sentence is true only of the TanStack publish. "No TanStack maintainer's publishing token was stolen" says what the page means.
- The Step 4 figure and the Step 4 text disagree on who traded the token.** The figure's lane reads "Release workflow: trades the stolen token and publishes". The text says the attacker's code traded the token and "published from its own code, not through the workflow's normal publishing task". The deck follows the figure (line 156). Labelling that lane step "Attacker's code" would match the text.
- "SLSA Build Level 3" (Step 4) has no plain explanation,** only a glossary link, on a beginner page. The deck's notes repeat it unexplained.
- Step 1's "Why it worked" drops the page's own credit.** It states that "the check's read-only limit left the cache open" as plain fact. The body credits that point to Snyk ("Snyk notes that this limit did not cover the cache").
- "@tanstack/react-router, is downloaded about 12 million times a week" (Step 5) has no source or as-of date.** Download counts change.
- Closing-line pairings.** These lines are copied from the technical page, and the deck has to keep them as written. Step 2, "Execution", carries T1036.005 Match Legitimate Resource Name or Location, a Masquerading sub-technique that ATT&CK does not file under Execution. Step 4, "Impact", carries T1195.002, which ATT&CK files under Initial Access. Step 5's "Propagation" is not an ATT&CK tactic name, and T1550.001 is filed under Lateral Movement, among other tactics. Step 7 carries T1543.001 Launch Agent, which applies only to macOS, while the step covers services on Mac and Linux, editor settings and repository workflows. Worth a look on the technical page.

## mitnick-novell

Page: `breaches/beginner/mitnick-novell.html`

- steps 1 to 5 closing lines use spaced hyphens as dashes in the technical step names ("Reconnaissance - Open Source Intelligence"); the deck uses a colon.
- Primary Sources lists MITRE T1078, which no step cites; T1591, T1589, T1595 and T1598, which the steps cite, have no source link.
- Step 5: it is unclear what "It" refers to in "It existed only to unmask the caller:".** The sentence before it is "a modem line on the toll-free number 1-800-37-TCPIP". Read as the line, "only" conflicts with the rest of the step: the team watched every key he pressed and "decided how far he got". The colon explanation that follows is about the number ("with a toll-free number, the company being called ... is sent each caller's number"). The technical page says it was the number: "a number provisioned for no purpose other than to see who called it". Suggested: "The toll-free number existed only to unmask the caller:". The deck repeats the sentence at lines 107 and 200.
- "How to read this page" says Novell "keeps him from its code".** The summary says "kept him from its important code", and Step 6 says "he did download some source code, but only code that did not matter". Suggested: "keeps him from its important code". The deck's Step 1 notes (line 59) repeat the shorter form.
- The sources list MITRE T1078, which no step uses, and leave out four IDs the steps do use.** The step closing lines name T1591, T1589, T1595, T1598, T1566.004 and T1684.001. The sources list T1566.004, T1684.001 and T1078 (Valid Accounts). The technical page also has T1078 only as a source link. A Valid Accounts citation suggests a login with stolen credentials, which this story's framing rules out. Suggested: replace T1078 with the four step IDs that are missing, or say what T1078 supports.
- The "Federal Indictment" source links to an encyclopedia.com article, not the indictment.** Judging by its URL (`encyclopedia.com/law/law-magazines/kevin-mitnick-case-1999`), it is a reference article about the case. The label should say so, for example "Encyclopedia.com: Kevin Mitnick case". Otherwise the link should go to the indictment itself. The deck's Sources notes (line 219) call it "the federal indictment".

## moveit-cl0p

Page: `breaches/beginner/moveit-cl0p.html`

- Step 4 says Cl0p "broke into over a thousand organizations" while the stats and step 5 give about 2,770 / more than 2,700; the page never says the gap is victims whose suppliers ran the server.
- Step 5's title "victims kept finding out for well over a year" is unsupported on the beginner page (its only dated count is June 2024, about 13 months on); the phrase comes from the technical page.
- "Most of the copying was done before most organizations had finished reading the warning" is an unattributed quantity claim; the timeline shows only May 27 (first break-in Mandiant saw) and May 31 (warning).
- Step 4's closing line calls the step Exfiltration but its only technique, T1213, is Collection; Step 1's T1594 Search Victim-Owned Websites matches nothing in the step. Same pairing on the technical page.
- Step 2 defense "Keep file transfer servers off the open internet" reads against step 1's "These products must be open to the internet so partners can upload files" (the "or put a login you control in front" clause resolves it, but a newcomer may read a contradiction).

## nemesiis-iis

Page: `breaches/beginner/nemesiis-iis.html`

- the summary says 'This page draws on Wiz's research for its cloud steps and its counts', but the header stats also include Huntress's count (3,722).
- Step 5's title, "The attackers switched off protection, hid their tracks and kept a line open for orders", is flatter than its body. The body says "Some attackers tried to switch off the server's security software", and says the removal worked only where the website's account was a full administrator: "Under the website's usual account, Acronis says, it never ran." The deck's Step 5 heading (deck:144) follows the title, as it should.
- Map legend item 3 opens with a plain statement, "The metadata service answers the web server". Step 3 says four of the five companies do not confirm that any credentials came back, and only Wiz reports one server's. The legend's second sentence hedges the claim, but the opening clause reads as if it happened generally. The deck's route point 3 drops that clause, so the deck is the more careful of the two here.
- The summary says "This page draws on Wiz's research for its cloud steps and its counts". The headline count of servers hit (3,722) is Huntress's, and other counts come from GreyNoise, Hudson Rock and Infrawatch, so "its counts" is broader than the page supports. "Some of its counts" or "its cloud counts" would match. The deck's What happened notes (deck:23) repeat the summary.
- Step 2 says "every security company's advice pairs the update with replacing them [the machine keys]". The page names only Acronis (Defense, Step 2) and AWS (Step 8) as giving that advice. The universal is worth checking against the technical page.
- The defenses intro says "Each defense below blocks, limits or catches one step of the attack", but two defenses are labelled for two steps ("Steps 4 and 5", "Steps 1 and 5"). The deck's notes (deck:247) repeat the wording.

## npm-debug-chalk-phishing

Page: `breaches/beginner/npm-debug-chalk-phishing.html`

- Wiz disclosed only in the last summary sentence, never the inline "(disclosure: the site's author works at Wiz)" form at the first Wiz mention (same as microsoft-sas-leak, chaosdb-cosmos).
- defense "Steps 1 and 2" says flatly that the maintainer "had none of the security tools that the users of that code take for granted"; step 2 hedges it ("typically has none..."), and the page says the account had MFA, which is a security tool.
- step 5, its figure ("The trick is automated") and the Step 5 defense ("a worse copy") present Shai-Hulud as a copy of this attack with no source; the page's own account says the worm took a different route (stole passwords and keys rather than phishing). "Within about a week" turns one case into a rule.
- step 4 calls this maintainer "one volunteer"; the page only says "Many are unpaid volunteers".

## nx-s1ngularity

Page: `breaches/beginner/nx-s1ngularity.html`

- summary says "the site's author works at Wiz" without the "disclosure:" form.
- header stats "5,500+ private repositories ... across 400+ accounts" (Wiz's count per step 7) and "First known supply-chain attack to turn installed AI agents against their owners" carry no source on the page.
- The 2,349 / 1,079 figure is credited to The Hacker News, which is not in Primary Sources.** It appears in the header stat and in Step 6. The five Primary Sources are Nx, Wiz, GitGuardian, StepSecurity and MITRE, so a reader cannot check the figure against a listed source. Either add The Hacker News article to Primary Sources, or credit the figure to whichever listed source it came from.
- The 5,500+ / 400+ header stat has no credit, while Step 7 credits it to Wiz.** The header stat reads "5,500+ private repositories made public two days later, across 400+ accounts". Step 7 reads "Wiz counted more than 400 users and organizations affected and over 5,500 private repositories exposed." The header could add "by Wiz's count", as the first stat does for The Hacker News.
- "First known supply-chain attack to turn installed AI agents against their owners" has no credit.** It appears in the header and in Step 5. "First known" is a claim about everything that came before, and the claim belongs to the researchers who made it. Consider "which researchers called the first known ...".
- The Step 5 comparison puts a paraphrase in quote marks.** "Find every secret," reads as the hidden code's real instruction to the agents. It is a summary of that instruction. ("Help me fix this code" is clearly made up as an example, but this one sits in the attacker's column.) Dropping the quote marks, or labelling the row as a summary, would avoid the misreading. The deck copies the figure as it is.
- Two closing-line techniques look mismatched with what the steps describe.** Step 2 carries T1552.007 "Unsecured Credentials: Container API", but the token was taken from a GitHub Actions workflow run and nothing involves containers. Step 7 carries T1485 "Data Destruction" under Impact, but the step describes private repositories being made public and a shutdown command being added. Nothing is destroyed, and a shutdown fits T1529 System Shutdown/Reboot. T1530 "Data from Cloud Storage" is a Collection technique, not Impact. Both come from the technical page and may be worth rechecking there.

## okta-lapsus-sitel

Page: `breaches/beginner/okta-lapsus-sitel.html`

- the Step 2 figure lists "See source code" but neither the page nor glossary.html explains "source code".
- "5 days" for January 16 to 21 is 6 calendar days counting both ends.
- "PIN" in the comparisons is never spelled out.
- Step 1 and the map legend say LAPSUS$ "had access to Sitel's systems through one support engineer's laptop" January 16 to 21; step 4 says the final report found it "controlled one Sitel computer for only 25 minutes, on January 21". The page never reconciles the five days and the 25 minutes or says which figure comes from which report.
- Okta's final report (source of "two tenants" and "25 minutes") is not in Primary Sources; "Okta's chief security officer later said the delay was a mistake" has no listed source.
- Step 1's "LAPSUS$ was known for buying credentials ... and for recruiting staff" has no attribution; its "Why it worked" states outsourcers' "weaker safeguards and less scrutiny" and the attacker's motive with no hedge.
- defense Step 2 "Several identity providers now offer that control because of this incident" is a causal claim with no source.
- Step 2 "eighteen months later, at MGM": MGM (Sept 2023) is about 18 months after the March 2022 disclosure but about 20 after the January 2022 break-in; the MGM / Scattered Spider claim has no listed source.

## okta-support-har

Page: `breaches/beginner/okta-support-har.html`

- the "Ready for the technical version?" box spells "defences"; the rest of the page uses "defenses".
- Step 4's closing line suggests the attacker tampered with the logs, but the page never says so.** The closing line is "Defense Impairment. T1685.002 Disable or Modify Tools: Disable or Modify Cloud Log". The page's own account is that the logs recorded the downloads ("The downloads were in the logs, but as the kind of entry Okta's search did not look for") and that the gap was in how the system logged the two ways of opening a file. Nothing on the page says the attacker disabled or changed any logging. Worth a look on the technical page.
- Step 2's title is unqualified, while the summary and the Step 2 text hedge.** The title says "where customers' troubleshooting files held live session tokens". The summary says "routinely held", and the Step 2 text says only a recording "made while signed in" captures the token. "where many customers' troubleshooting files held live session tokens" would match the rest of the page.
- Defense Step 3 overstates what short sessions do.** "Short sessions for accounts such as administrators mean leaked tokens expire before they can be used." A short session narrows the window, but a token stolen inside that window still works, and this attack used tokens "still valid when the attacker got to them". Suggest "expire sooner, often before they can be used." The deck's defense line (line 169) already says "Short sessions make leaked tokens expire sooner." I have not listed it as a deck fix, because there the deck is the more careful of the two.
- "Nobody knowingly broke a rule." (Step 1) states the employee's intent without saying who says so.** Check it against Okta's root-cause post. If that post does not discuss intent or policy, either say who made the claim or cut it. The deck repeats the line in the Step 1 notes (line 59).
- The page does not say when the 14 days start.** Step 4 says "For 14 days the evidence said nothing had happened. That changed on October 13", which puts the start at 1Password's report on September 29. BeyondTrust's report on October 2 to Okta's discovery on October 16 is also 14 days, so a reader can take the stat either way. Check which one Okta's post means, and state the start date.
- Spelling.** The "Ready for the technical version?" box says "the exact alerts the defences recommend". The defenses box above it uses "defense" ("Each defense below blocks, limits or catches one step of the attack").

## oracle-ebs-cl0p

Page: `breaches/beginner/oracle-ebs-cl0p.html`

- step 7 "The Fix Arrives" is Oracle's fix, but its closing line names T1588.005 Obtain Capabilities: Exploits (an attacker technique).
- Step 6 says "For many, that email was the first sign of anything, and it arrived before Oracle's warning on October 4". This can be read as every email arriving before October 4. The step title ("in many cases") and Step 7 ("For many victims, the extortion email came before the patch did") hedge the timing. If only many of the emails came first, the sentence should say so.
- Step 7's closing line names "Response", which is not an ATT&CK tactic. T1588.005 Obtain Capabilities: Exploits is a Resource Development technique about an attacker obtaining exploits, not about the maker shipping a fix. Step 3 also lists T1190, an Initial Access technique, under Execution. Check both lines against the technical page.
- The map's database box ("payroll, HR, finance") and legend item 4 ("payroll, HR and finance records") use "HR", which the page never explains. The summary and the ERP idea say "staff". Using "staff" in the legend, or adding a few words on what HR means, would keep a newcomer from stopping on it.
- Step 1 places the June forum sale ("a zero-day in Oracle E-Business Suite for about $70,000") next to Cl0p's August break-ins without saying whether it was the same flaw, and the At a glance tile repeats the price. A reader will likely assume Cl0p bought this flaw. If the sources do not connect the two, one sentence saying so would prevent that.

## ovhcloud-cli-release-swap

Page: `breaches/beginner/ovhcloud-cli-release-swap.html`

- step 5 title says flatly that "the upgrade command fetched the swapped files without checking them"; the body credits it to StepSecurity.
- the page never says that source "ovhcloud-cli: Issue #300" is the customer's report.
- Two closing lines pair a tactic with a technique ATT&CK files elsewhere.** Step 1 pairs Initial Access with T1176.002 IDE Extensions, and Step 4 pairs Initial Access with T1036.005 Match Legitimate Resource Name or Location. As far as I know, ATT&CK files T1176 under Persistence and T1036 under Defense Evasion (split into Stealth and Defense Impairment in v19). The technical page's step headings use the same tactic names. Worth checking against ATT&CK.
- The Initial access definition does not match the page's own labels.** It says "Here it happens twice: on the developer's laptop, and later on each computer that runs a swapped file." But the closing lines label Steps 1, 3 and 4 Initial Access, and the step about computers running a swapped file (Step 5) Execution.
- Step 2 states as fact what its own body calls an inference.** The title ("By March 2026, the attacker was using the developer's GitHub account") and the Persistence definition ("Here the account was in the attacker's hands by March 2026") make the March user the same attacker as October's. The body says OpenSourceMalware "links the March use to the October uploads, and calls that link its own inference", and the map introduction says "the sources leave open whether one attacker did everything shown here". "Someone was using the developer's account by March 2026" would match the body. The deck copies the title as the brief requires.

## php2shell-pan-os

Page: `breaches/beginner/php2shell-pan-os.html`

- Wiz disclosure worded "the site's author works at Wiz", not the inline "(disclosure: ...)" form, so the gate's Wiz check does not run (deck carries the inline form on At a glance).
- step 5 says the attacker "took full control of 24" without attribution; the summary gives that count to Dream.
- header stat "Under 15 minutes ... to full control and a hidden way back in", but step 5's 15-minute chain ends at root; the web shell only comes in step 6.
- The Exploit idea and Step 4 say as fact that most attempts failed, but the summary and Step 3 hedge it.** Exploit: "which is why most attempts failed". Step 4: "Most PHP attacks failed because each server is set up a little differently." But the summary says "little of it is shown to have worked", and Step 3 says "Much of the traffic failed". If the sources show only that few attacks are known to have worked, the idea and Step 4 could say "most attempts are not shown to have worked".
- Step 6's "these web shells" is ambiguous.** "For 22 of the 24 firewalls, that was all. Dream says these web shells are likely still active". "These" can mean the 22 or all 24. But the first firewall in the government-affiliated network "crashed soon after for good", so its web shell cannot be active. If Dream means the 22, say "the web shells on the other 22 firewalls".
- "It is assessed to be Chinese-speaking" names no one who made the assessment.** This appears in the At a glance stat and the Threat actor definition. A reader cannot tell whether Unit 42, Dream or the page made it.
- The summary and the map legend state as fact what Step 7 attributes to Dream.** The summary says the attacker took "the server that runs every firewall in a US government-affiliated network", and the legend says "the server that runs every firewall in the network". Step 7 says: "Dream says that server runs all of the organization's firewalls, but does not name its product." The summary could say "the server that, Dream says, runs every firewall".

## plaid-karte

Page: `breaches/beginner/plaid-karte.html`

- "No source checked for the technical version" recurs in the summary, steps 5-6 and the defenses; awkward read aloud on a beginner page.
- step 2's "On December 10 a client's notice said..." does not name the client, so it cannot be tied to a source (Rakuten Securities, dated December 10?).
- "Public route" before "route" is explained.** The summary, the map's box and its legend all use "public route" before step 2 explains what a route is. The map's lede could carry step 2's sentence ("A route is a way into PLAID's systems that its software answers, and a public one can be reached from the internet").
- "No source checked for the technical version".** The phrase appears in the summary, steps 5 and 6, and the defenses. A beginner is not told what was checked, or by whom. It reads as a note about how the page was researched, not a plain hedge. Something like "no source we have read" would say the same thing.
- Step 7: an unclear "They".** "They hold details such as date of birth, and are not linked to names" follows two figures: DHC's 19.11 million records and SMBC's 14 million. The deck reads it as SMBC's ("Those records"). The page should say which.
- Step 1: a hedge that stops early.** "says" covers only CaiTech's contract end date. The next sentence, "Its data was due to be erased within 90 days, and 27,530 workers' email addresses leaked", is also CaiTech's account, but it reads as an established fact.
- The analogy changes its noun.** Step 1's analogy is "A storage company"; from step 2 on it is "the warehouse", and nothing links the two.

## polyfill-io

Page: `breaches/beginner/polyfill-io.html`

- says Subresource Integrity "would have stopped this attack on day one for every site that used it", then that SRI suits only files that never change, while Step 3 says polyfill.io chose what to send each browser; the page never says whether sites could practically use SRI with polyfill.io.
- spells both "defence" and "defense", sometimes in the same box.
- Step 4 "The technical version does not say how many visitors were sent..." reads oddly on a beginner page (same pattern as kaseya-vsa-revil step 5).
- Step 3 defense "would both have caught it" is surer than step 3 allows (the code held back from repeat visitors and pages using web analytics, so a repeated automatic check could have been skipped); "could have caught it" would match.

## polymarket-debugbear-rum-drainer

Page: `breaches/beginner/polymarket-debugbear-rum-drainer.html`

- step 7 (Polymarket's response) maps to T1657 Financial Theft, the same technique as step 6.
- step 6 does not make clear whether "The cash was then swapped for POL" covers browser-wallet accounts or only email-login accounts.
- Step 3 title is looser than its body.** "The drainer did nothing unless it found a trader's Polymarket login records" conflicts with the body, where the drainer first fetches its settings from data.debugbear.com and checks the visitor's location before it looks for the records.
- Step 2 comparison figure drops the hedge.** "DebugBear's address / now gets a file from / A different server" states as fact what the body gives as Scott Helme's conclusion ("from that the researcher Scott Helme concluded that a different server was now answering"). The figure's wording also suggests that DebugBear's address fetched from another server, where the body says a different server was answering for the address.
- Summary and step 7 timeline state source-attributed times as fact.** "Polymarket paused trading at 18:05" and "the last drain of that hour came at about 18:10" are plain in the summary and the timeline figure. The step 7 body attributes them ("Ohey and BleepingComputer put the pause at 18:05", "Bitquery found the last drain of that hour at about 18:10"). The sources agree, so the risk is low, but the hedging is inconsistent. The deck follows the summary.
- The defenses intro says "one step", but three of the six defenses cover two steps.** The intro reads "Each defense below blocks, limits or catches one step of the attack.", yet "Steps 3 and 4", "Steps 2 and 5" and "Steps 6 and 7" each cover two.
- "Ready for the technical version?" uses "file headers" without explaining it.** On a beginner page, step 2's word for these is "labels".
- The map's "Order client" label comes before the page defines it.** The term is first explained in step 4, and the numbered legend under the map never names it.

## promptware

Page: `breaches/beginner/promptware.html`

- the summary says "In the attack most of this page follows" (a page self-reference in summary prose).
- step 5 says ZombAI "was the first confirmed way to steer an AI assistant from outside like this" with no attribution.
- Step 5 states "first confirmed" without saying who confirmed it.** "It was the first confirmed way to steer an AI assistant from outside like this, with none of the usual malware behind it." Nothing says who makes the claim. Compare Step 3, which attributes its "first" to the paper ("The paper names APwT ... as the first to show this step"). The technical page also states it without attribution ("the first confirmed promptware-native C2 capability"). Attribute it to whichever source makes the claim.
- "Nassi and colleagues" cannot be told apart from the four named researchers.** The summary names "Researchers Brodt, Feldman, Schneier and Nassi" for the seven steps. Steps 6 and 7 credit the Calendar attack's findings to "Nassi and colleagues", and the stat credits "Invitation Is All You Need" only to "its authors". "Who did it: researchers (Nassi, Schneier and others)" puts both groups together. A newcomer cannot tell whether the Calendar attack's researchers are the same four people. One clause saying who wrote "Invitation Is All You Need" would settle it.
- The summary's claim about three vendors is supported in the body for Google only.** The summary says "Google, Microsoft and OpenAI changed their assistants after the attacks were disclosed." The body describes only Google's change ("Google added this after the Calendar attack was disclosed"). Nothing in the body says what Microsoft or OpenAI changed. The technical page has "Microsoft patched Reprompt after disclosure", and one source is "Embrace The Red: OpenAI url_safe mitigations". A short line in Steps 5 or 7 would support the summary.

## qubole-cross-account-trust

Page: `breaches/beginner/qubole-cross-account-trust.html`

- The Step 7 title is more certain than its own body.** Title: "It downloaded files from the customers' buckets, sometimes a whole bucket at a time". Body: "Wiz says the attacker seems to have taken what it found, sometimes a whole bucket in one session." Map legend item 4 also drops the hedge ("sometimes everything in one container at once"). "Sometimes, Wiz says, a whole bucket at a time" would match the body. The deck follows the title in its Step 7 heading.
- "The account Qubole's platform uses" is sometimes hedged and sometimes not.** The summary and the Trust policy idea say "the one that, Wiz says, Qubole's platform uses", and Step 2 says "Wiz describes that account as associated with Qubole". The Step 2 title ("It held working credentials for the account Qubole's platform uses"), map legend item 1 and the Credentials idea state it plainly. Once Step 2 has given Wiz's description, the plain form reads as shorthand. Still, the title stands alone, and "the account that, Wiz says, Qubole's platform uses" would keep it in line with the summary.
- Step 3's External ID sentence blurs who says what.** "AWS does not treat it as one, Wiz says it appears in plain view in AWS's records of account activity, and the vendor often keeps a copy." Three clauses run together with commas. "Wiz says" sits in the middle, so a reader cannot tell whether "the vendor often keeps a copy" is Wiz's claim, and the first clause reads as a comma splice. Two sentences would fix it: "AWS does not treat it as one. Wiz says it appears in plain view in AWS's records of account activity, and that the vendor often keeps a copy." (Only if Wiz is the source of the second part.)
- Step 6's "it" is ambiguous.** "TruffleHog checked AWS keys ... At Entra ID ... and at Okta ..., it tried other secrets the attacker had found." "It" can be read as TruffleHog or as the attacker. The deck reads it as TruffleHog.
- The defenses intro says each defense covers "one step".** "Each defense below blocks, limits or catches one step of the attack." But three of the five are labelled with two steps ("Steps 5 and 7", "Steps 3 and 6", "Steps 3 and 7"). "One or more steps" would fit.
- Three Primary Sources support nothing the beginner page says.** TechTarget (Idera's 2020 acquisition), Idera's 2025 divestment and AWS's S3 Bucket Keys page (CloudTrail logs the bucket ARN) back details that only the technical page gives. This is harmless, but it is part of why the deck had to drop sources.

## rackspace-spot

Page: `breaches/beginner/rackspace-spot.html`

- "How to read this page" says each step "explains why it worked", but steps 5, 6 and 7 have no "Why it worked" line.
- step 6 says "why nothing on the platform's side flagged" the activity as fact; the map legend and figure hedge it as "No alarm ... is on record".
- The closure date has passed, but the page still says Spot "will close".** Stat: "December 8, 2026, 5pm US Central Time is when Rackspace will close Spot"; Step 7: "it announced that it will close Spot on December 8, 2026 at 5pm CT". Today is December 19, 2026. The page should say whether Spot closed on that date. Its tenses already conflict: "Rackspace Spot was a service" and "was a managed Kubernetes service" sit beside "Spot is kept apart from its core systems" and "will close". The deck (as-of 2026-12-19) follows the page at lines 11, 17, 133 and 137 and will need the same update.
- The Lateral movement definition states as fact a path the page calls unexplained.** Step 2 new words: "Here it went from the observability system to customers' identities." The same step says "How a breached observability system led to that is the big gap in this story". Step 1 says no source links Rackspace's leaked credentials to Platform9's compromised credential. The map's "Observability system, breached first" also sets an order that only Platform9's "root cause" wording supports. A hedge would match the rest of the page, for example "Here it is thought to have gone from the observability system, which Platform9 names as the root cause, to customers' identities". The deck copies the definition at line 74.
- Step 2's picture opens with a stray "Next,".** "Next, by a route nobody has explained, the intruder passes as some tenants' staff". No other step's picture starts with a link word, and this one makes the picture read as part of the Step 1 picture.

## redis-ci-backups

Page: `breaches/beginner/redis-ci-backups.html`

- step 2's glossary link on "Pass-the-token" points to glossary.html#term-pass-the-hash, a different term.
- step 3 says "the push itself set it off", then says whether the public workflows ran is disputed; a newcomer could read the first as saying they ran.
- "Redis Search" and "RediSearch".** Step 3 quotes Redis on its "Redis Search, RedisJSON and Redis Time Series repositories". Step 5 says "In RediSearch, one of the public repositories, the only surviving run is number 5". A beginner cannot tell whether these are the same repository. If they are, the page says nothing about how Redis's "never ran" fits with four missing run records there. If they are not, say so.
- The Pinning definition drops "for now".** The Step 8 body says Aikido and StepSecurity "advised pinning for now" and gives the conditions. The new-word line says "Aikido and StepSecurity advised pinning on December 16, StepSecurity by hash, and Redis later said it is not needed". That reads as advice given outright and then contradicted. The deck's Step 8 word line (deck:148) follows the definition.
- Unattributed inference in Step 2.** "The two accounts acted within seconds of each other, which points to a script" does not say who drew that conclusion. The page names a source for nearly every other claim. The deck's notes (deck:71) repeat it.
- The At a glance tile states the compromise plainly.** "Not disclosed: ... how the GitHub tokens were compromised" treats the compromise as established. The summary, the Access token idea and Step 2 all present it as Redis's word ("that Redis calls compromised"). No source disputes it, but the tile is the one place the page drops the attribution.

## salesloft-drift-unc6395

Page: `breaches/beginner/salesloft-drift-unc6395.html`

- Step 2's closing line pairs Initial Access with T1528 Steal Application Access Token, but the theft is in Step 1 and Step 2 uses the tokens (T1550.001 may fit); T1552 closes both Step 1 and Step 5. Same on the technical page?
- Closing-line technique pairings.** These lines are copied from the technical page, and the deck must keep them as written. Each stage name is an ATT&CK tactic name, but the technique paired with it is filed under a different tactic. Step 2 "Initial Access" carries T1528 Steal Application Access Token, a Credential Access technique, and it names the theft of the tokens, which this page places in Step 1, not their use in Step 2. Step 5 "Impact" carries T1552 Unsecured Credentials (Credential Access). Step 3 "Discovery" carries T1213 and Step 4 "Exfiltration" carries T1530, and both of those are Collection techniques. Worth a look on the technical page.
- Header stat lacks its source.** The header stat "700+ organizations that may have been affected" names no source. Step 4 says "Google estimates that 700+ organizations may have been affected." The tile could say "Google's estimate" as the other two tiles name theirs.
- Unclear VPN definition.** Step 5's VPN entry ends "A stolen VPN login can let an attacker in the same way." It is not clear what "the same way" refers back to. The sentence before is the VPN definition itself, and the AWS key entry is two entries up.

## scattered-spider-mgm

Page: `breaches/beginner/scattered-spider-mgm.html`

- claims in the text with no matching Primary Source: Microsoft's Octo Tempest report, Okta's August 31, 2023 warning, the WSJ ~$15M Caesars figure, vx-underground's post on X.
- step 1's closing line lists T1589.002 Email Addresses but the step never mentions email addresses; step 6 lists T1021.001 RDP but never mentions remote desktop; the step 6 defense names Remmina, which no step mentions.
- The phone call's length, and the LinkedIn-and-help-desk story, are stated as fact, but the page's only source for them is the attackers.** The summary says "attackers got into MGM Resorts with one phone call of about 10 minutes". Step 2 says "This call ... took about 10 minutes" and gives the LinkedIn-then-help-desk account as "ALPHV's own summary of the MGM attack ... posted on X by vx-underground". From memory, not checked this session: the "10-minute conversation" wording came from that vx-underground post. Check whether any non-attacker source confirms the lookup, the call and its length. If none does, the summary, Steps 1 and 2 and map item 1 need "ALPHV says" or similar. The deck follows the page here (promise `:4`, stat `:8`, What happened `:17`, answer `:212`).
- Closing-line techniques that don't match their steps** (copied from the technical page, so the deck has to keep them). Step 1 carries "T1589.002 Email Addresses", and nothing in the step mentions email addresses. Step 6 carries "T1021.001 Remote Desktop Protocol", and the step never mentions remote desktop. Its "T1685 Disable or Modify Tools" fits Step 5 (Microsoft Defender removed) better than Step 6. Worth a look on the technical page.
- "Phishing" is never explained.** The Step 2 defense, "Use phishing-resistant MFA", uses the word, and the page explains it only through a glossary link. A beginner who knows "vishing" only as "social engineering done over a phone call" may not know phishing.
- Remmina appears only in the Step 6 defense.** No step mentions it, so a reader can't tell whether this group used it.

## shai-hulud-npm-worm

Page: `breaches/beginner/shai-hulud-npm-worm.html`

- Wiz is disclosed only in the summary sentence; step 1 names Wiz beside Unit 42 and Palo Alto Networks without the inline "(disclosure: ...)".
- the "Trust Wallet incident update" source is never mentioned in the page body.
- step 7's "Why it worked" explains the worm's returns, not the alert; "The 2026 version needed no stolen token at all" is never explained.
- step 5's Persistence closing line maps T1543 and T1552.007 Container API, a loose fit for a planted GitHub workflow; check against the technical page.
- "Shai-Hulud was the first real worm on npm" has no credit.** It is in the Worm idea. "First" is a claim about everything that came before, and the claim belongs to the researchers who made it. Consider "which researchers called the first real worm on npm".
- "Every report agrees on the target" (Step 1) claims to cover every report.** The page cites eight sources. "The sources agree on the target" says only what the page can show.
- "Almost nobody runs it" (Step 2) is an unsourced generalisation** about how often developers check package size. Consider "few teams run it" with a source, or cut it.
- The Step 3 comparison puts illustrative instructions in quote marks.** "Find every secret on this computer" sits in the worm's column and reads as the worm's real instruction to TruffleHog. It is a summary of what the worm did. Dropping the quote marks, or labelling the row as a summary, would avoid the misreading. The deck carries it as the worm's request ("The worm asks it to") because the figure presents it that way.
- Two closing-line techniques look mismatched with their steps.** Step 5 carries T1552.007 "Container API", but the step is about a GitHub Actions workflow reading repository secrets and involves no container. It also carries T1543 "Create or Modify System Process", which covers operating-system services, not a workflow file in a repository. Step 7 is labelled "Impact" but carries T1195 Supply Chain Compromise, which ATT&CK files under Initial Access. These come from the technical page and are worth rechecking there.
- The Primary Sources do not visibly cover the 2026 return.** The page says Mini Shai-Hulud came back in 2026 and needed no stolen token. Going by their labels, none of the eight sources covers it: the newest is Datadog's Shai-Hulud 2.0 write-up. The "Trust Wallet incident update" source is never mentioned in the text, so a reader cannot tell which claim it supports.

## sharepoint-toolshell

Page: `breaches/beginner/sharepoint-toolshell.html`

- The BleepingComputer source supports nothing on the beginner page, and its label is firmer than its URL.** The label reads "Energy Department confirms SharePoint impact", but the URL slug is "us-nuclear-weapons-agency-reportedly-hacked-in-sharepoint-attacks". Nothing in the beginner page's text mentions the Energy Department. Check that the label matches what the article says (confirmed, or reported), or drop the source from the beginner page if only the technical page uses it.
- Step 5's closing line does not match what the step describes.** The step is labelled Lateral Movement. Its text describes stealing passwords from memory (Mimikatz), remote-control tools and a Group Policy change. As I understand ATT&CK, the line's T1078.002 Valid Accounts: Domain Accounts is not a Lateral Movement technique (its tactics are Initial Access, Persistence, Privilege Escalation and Defense Evasion). T1213.002 Data from Information Repositories: Sharepoint is Collection, and the beginner step never says the attackers took data from SharePoint. Step 4 also has a mismatch: it is labelled Stealth but lists T1606 Forge Web Credentials, a Credential Access technique. Check both lines against the technical page and the current ATT&CK version.
- The map shows badge 3 twice, and the page never says why.** The legend has five items, but the map has six numbered badges. The deck's map notes explain it ("the keys pass through the server on their way out"), but a reader of the page or of the deck PDF is not told.
- Step 1 brings in "a second flaw" before any first flaw is named.** "That page should answer only people who have signed in, but a second flaw let the attackers get past that check." The first flaw (the unpacking) is described only in the next sentences. Something like "a separate flaw" or "another flaw, apart from the one below" would read more easily.
- The summary's "SharePoint servers that organizations run on their own computers" reads as circular**, because the page defines a server as a computer. "SharePoint servers that organizations run themselves" says the same thing.

## snowflake-unc5537

Page: `breaches/beginner/snowflake-unc5537.html`

- header stat "Nearly all AT&T wireless customers' call and text records" has no verb and no source.
- snowflake-unc5537: the Step 2 defense says "Snowflake is rolling out rules, scheduled to finish in late 2026". As of 2026-12-19 that date is now or past, and the present tense will soon read as stale. Check Snowflake's current status and reword.
- snowflake-unc5537: the Step 2 defense "On its own, this would have stopped the whole campaign" is an unattributed absolute claim about what would have happened. It could be tied to the finding that none of the accessed user accounts had MFA, or narrowed to "would have blocked the password-only sign-ins the campaign relied on".
- snowflake-unc5537: the header stat "Nearly all AT&T wireless customers' call and text records" names no source and says nothing about what happened to the records. The page body never mentions the AT&T records again, beyond listing AT&T among the victims.
- snowflake-unc5537: the Step 2 body says "None of the user accounts asked for MFA" without the qualifier the summary and the MFA idea use ("None of the user accounts it got into"), so on its own it reads as every Snowflake user account. The deck copies the Step 2 wording on its step 2 slide and its Answers slide.
- snowflake-unc5537: Step 1's "Why it worked" says "because the passwords were never changed", which covers every password. The step body says only that "some of the passwords were years old and still worked, because nobody had ever changed them".

## solarwinds

Page: `breaches/beginner/solarwinds.html`

- Step 6 and its timeline can be read as FireEye first going public on December 13, 2020.** The page says FireEye "traced the break-in to a tampered Orion update and announced it on December 13, 2020", and the timeline reads "Dec 13, 2020 FireEye goes public". The page's own source "FireEye Red Team Tools" is dated December 8, 2020. That post discloses the theft without naming SolarWinds or Orion. So FireEye went public about the theft five days before it named Orion. Suggested wording: "FireEye disclosed the theft on December 8, 2020, and on December 13 traced it to a tampered Orion update". The timeline entry could read "Dec 13, 2020 FireEye names Orion". The "about 14 months" figure still holds either way. The deck follows the page (Step 6 slide and notes, More answers).
- The header carries an "AWS" provider tag, but neither the beginner page nor the technical page describes any AWS role.** The only AWS mentions on either page are in the site navigation. Either remove the tag, or add a sentence and a source explaining what part AWS played (for example, if attacker infrastructure was hosted there).
- "How to read this page" says the kill chain is "the list of steps the attacker had to get through" and that "This breach took six."** Step 6, though, is the defenders' discovery ("It has no ATT&CK code, because it is the defenders' side of the story"), so the attacker went through five. Something like "This story takes six steps: five by the attackers and one by the defenders" would remove the conflict. The deck does not use this sentence.

## storm-0501-cloud-ransomware

Page: `breaches/beginner/storm-0501-cloud-ransomware.html`

- Step 1 order is unclear.** The step title and map legend item 1 give the order as: checked for Defender, took over a sync server, moved between machines. The step body says the sync server came first: "Earlier in the attack, it had taken over a sync server that Defender did not watch".
- Hedge reach in Step 4.** In "Microsoft believes it then used AzureHound to find the most important resources, and it mapped the protections it would meet later", it is unclear whether "Microsoft believes" also covers the mapping clause.
- "2025" beside an undated attack.** The H1 ("Storm-0501 Cloud Ransomware 2025") and the "August 2025" badge sit next to the stat "Undated attack", so a reader can take 2025 as the attack date. The deck title "Storm-0501 2025" follows the page.
- "Group" has two meanings.** The page uses it for the victim's group of companies ("1 tenant in the group", "each company in the group") and for Storm-0501 ("a group out for money", and Step 6's "Across the group's Azure attacks"). In the header stats both meanings sit side by side.

## storm-0558

Page: `breaches/beginner/storm-0558.html`

- "How to read this page" says every step gives an ATT&CK code, and Step 6 says it has none.** The lede reads: "The last line of each step gives the name the technical version uses, with its code from MITRE ATT&CK". Step 6's closing line reads: "It has no ATT&CK code, because it is the defenders' side of the story". Suggested wording: "with its code from MITRE ATT&CK where it has one". This is where the deck's finding 1 came from.
- Step 3 says every forged token named someone at a government organisation. The rest of the page never says all 25 victims were government bodies.** Step 3 reads: "Each one claimed to belong to a particular person at a government organisation the attacker had picked". Its title reads: "in the names of real government staff". The summary, stats and Step 5 say only "about 25 organisations, including the US State Department". To my knowledge, MSRC July puts it as about 25 organisations "including government agencies", plus related consumer (personal) accounts of people likely linked to them. If that is right, Step 3 is narrower than the source, and the page leaves out that personal accounts were read too. Check MSRC July before changing anything. The deck's Step 3 slide and "an official's email" on the comparison follow the page.
- Step 2's "Why it worked" points to the key's age without saying why age matters.** It reads: "This one was from 2016 and still in use, so a copy that got out by any route still worked." The page never says that signing keys are meant to be replaced over time, which is what would make "from 2016" part of the reason. As written, a newcomer cannot tell whether the age matters or only "still in use" does. The CSRB report covers why the key was still trusted. One clause taken from it would make the point. The deck's Talk it over answer ("The key dated from 2016 and was still in use.") follows the page.
- Step 6's "so most victims could not have spotted the attack themselves" depends on a fact the page leaves out.** The page says the record was only for E5 customers and that "Organisations on lower licence tiers could not see it". It never says that most victims were on those lower tiers, and the "so" needs that. Separately, as I recall, the CSRB report says the State Department held the government G5 licence rather than E5. Check this. If it is right, "E5 (or its government version, G5)" in Step 6 and in the Mailbox audit log idea would be accurate.

## storm-0940-connectwise

Page: `breaches/beginner/storm-0940-connectwise.html`

- Wiz disclosed in the page's own words ("...the site's author works at Wiz"), not the "(disclosure: ...)" form the deck gate matches (deck carries the standard form on the first Sources slide, where Wiz first appears).
- twice says "The technical version of this page does not say..." (step 2 Why it failed, step 7 Why it worked); accurate but reads oddly.
- Step 1, "Why it worked" ("The tool was published openly, so any group could pick it up") and the analogy ("The design was published for anyone to build") state as fact something the step body attributes to Censys ("Censys, a security company, says it was published openly on GitHub"). "Renamed copies still circulate" names no source either. The deck's Step 1 `why:` line (deck:57) repeats the page's unhedged version, as it should.
- Step 1: "None of that is new. What changed is who did the work." This judgement has no source, and it is written as a contrast ("not new... what changed is"). It reads as the page's own verdict, not Microsoft's. The deck notes (deck:60) repeat it.
- The header stat ("Under 3 hours from first targeting to powerful admin access, in more than one case") and the summary ("more than once that took under three hours") give no source. Only Step 7 says Microsoft does the timing ("Microsoft times it from first targeting"). Adding "Microsoft says" to the stat would match Step 7.
- The defenses intro says "Each defense below blocks, limits or catches one step of the attack", but two defenses are labelled for two steps ("Steps 3 and 4", "Steps 6 and 7"). The deck notes (deck:195) repeat the wording.
- Step 4's closing line pairs Lateral Movement with T1078.004 Cloud Accounts, as the technical page does (its line 545 to 551). As far as I know, ATT&CK lists Valid Accounts: Cloud Accounts under Initial Access, Persistence, Privilege Escalation and Defense Evasion (Stealth in v19), not Lateral Movement. Check this against attack.mitre.org if the step labels are meant as ATT&CK tactic names.

## storm-2949-entra-sspr

Page: `breaches/beginner/storm-2949-entra-sspr.html`

- summary says "The only date this page has is May 18, 2026"; a deck cannot quote the summary whole without 'the page' (deck says 'this story').
- Step 1, "Why it worked": "It cannot show the owner who started the reset." This can be read as "the owner, who started the reset". Suggest "It cannot tell the owner who started the reset." The deck's notes and answers already reword it as "who started the reset".
- Defense for Step 1: "They give no approve button that someone posing as IT can talk them into pressing." Grammatically, "them" refers to the sign-in methods. Suggest "talk staff into pressing".
- Step 4, new word Privilege escalation: "this step added passwords for the web apps" reads as if the attacker created passwords. It obtained existing ones from the publishing profiles. Suggest "gave the attacker passwords".
- Step 3 title: "The attacker ran scripts that listed the tenant's users, roles and apps". The body says the scripts listed "users, apps and service principals" and "searched Entra ID for accounts by name and role". It does not say they listed roles.
- Step 8: "The copying from storage went on for multiple days, counting from the first break-in." It is unclear whether "multiple days" is how long the copying lasted or how long after the first break-in it happened. The summary states the first reading flatly ("The copying from storage went on for multiple days"). This is worth checking against the Microsoft post.
- Defense for Step 5: "Dozens of reads in four minutes" drops the "about" that the stats, map and step 5 all use ("about four minutes").
- Map legend 6 and the step 7 title put the certificate-file copying on "a virtual machine", the one given the admin login. Step 7's body says the files came from "some of" the "several taken-over machines" reached through ScreenConnect.

## storm-3168-jadepuffer-azure

Page: `breaches/beginner/storm-3168-jadepuffer-azure.html`

- steps 3, 5 and 6 each point to what "the technical version does not say" (same pattern as kaseya, polyfill, ultralytics).
- step 4 "Why it worked" names "SQL DB Contributor" without explaining SQL DB.
- step 4 timeline "About 16 hours on" does not say what it counts from (step 3 counts from the second service principal's quick listing).
- "More than 100 storage accounts" versus "more than 100 deletion attempts".** The header stat, the map label ("100+ deletion attempts") and the step 4 timeline ("100+ storage deletion attempts") count attempts. The summary, the step 4 title and body, and map legend 3 say it "tried to delete more than 100 storage accounts". More than 100 attempts does not have to mean more than 100 accounts: a retry counts again. The technical page's summary says "more than 100 storage account deletion attempts". Unless Microsoft reports more than 100 distinct accounts, word every mention as attempts. The deck follows the summary's wording in the promise, At a glance, What happened, the route and the step 4 heading.
- The summary gives the 15 and a half hours to both identities.** It says "They spent about 15 and a half hours quietly listing what was there". Step 2 says the first service principal alone did, and the second listed for five seconds.
- Whether the backup locks count as "defenses that visibly worked" is left unclear.** Step 4 uses that phrase for resource locks and the other deletion protections. The map labels the backups "locks held", and the Steps 4 and 5 defense credits locks for both. Step 5's "Why it failed" says the technical version does not say what stopped the attempts to remove the locks. One sentence in step 5 saying whether the backup locks count as a defense that worked would settle it (see finding 2).
- Step 3's "Why it worked" says "this request", but the step describes two requests.** One listed the web app settings. The other asked for keys to a storage account that did not exist, and it failed. "The second service principal's roles allowed this request" can be read as covering the failed one. Suggested wording: "allowed it to list those settings".
- The AI agent idea says the evidence is "set out in step 2".** Step 2 gives the timing and the division of work. The technical page also counts overlapping token streams, which the beginner page leaves out. That is not wrong, but "set out in step 2" suggests step 2 is the whole case.
- The "Ready for the technical version?" box uses "network fingerprint" with no explanation.** Step 2 says the two identities worked from the same servers and sent the same user agent, and that is probably what the box means. A few words saying so would help a newcomer (the deck repeats the phrase as the page gives it).

## tj-actions-changed-files

Page: `breaches/beginner/tj-actions-changed-files.html`

- Wiz's "only dozens" sits beside Endor Labs' 218 with nothing to reconcile them** (summary and step 5). A newcomer reads this as a contradiction. The page never says the two counts measure different things (working secrets Wiz confirmed, against any leaked secret Endor Labs counted). The deck's step 5 slide puts the two side by side, so the confusion carries into the deck.
- The ATT&CK pairings in the closing lines look off.** Step 4 is "Collection. T1552.001 Credentials In Files", but the step is about reading the runner's memory, and the page itself contrasts memory with "files saved on its disk". T1003.007 (OS Credential Dumping: Proc Filesystem) fits reading a process's memory more closely. The stage names also differ from the ATT&CK tactics of the techniques beside them: T1195.001 is under Initial Access but sits under "Execution", T1213 is under Collection but sits under "Impact", and T1552 is under Credential Access but sits under "Collection". Check these against the technical page.
- The rotation advice is narrower than the check window the page cites.** "Any public pipeline that ran the tool on March 14 or 15 should treat all its secrets as stolen". The next sentence gives CISA's wider window, starting March 12, and the page never says what a pipeline that ran on March 12 or 13 should do.
- "Attackers" and "the attacker" are mixed.** The summary, map and steps 2 and 3 say "attackers". Step 1, in Unit 42's account, says "the attacker" and "the same attacker", and never says whether these are the same people.
- Step 1 repeats a word in its analogy.** It reads "Picture it like this: Picture a supplier whose spice mix...".

## uber

Page: `breaches/beginner/uber.html`

- the step 5 title ("which held the logins for much of Uber") and the summary state as fact what the step body attributes to GitGuardian ("GitGuardian says the vault stored...").
- in step 5, "Both accounts were written while the investigation was still going on" follows "any user accounts", so "accounts" reads two ways.
- header stat "an 18-year-old, allegedly linked to the LAPSUS$ group" hedges the group link but states the age as fact with no source (reportedly the attacker's own claim to a reporter; unchecked).
- the summary and step 5 title state plainly ("the vault held the logins for much of Uber") what step 5's body attributes to GitGuardian.
- step 6 "no alert fired when someone logged in to the vault's admin account from an unknown device" names no source, right after Uber's claim that it detected the break-in quickly.
- step 3 "could reach every shared folder on the internal network" / "all of the shared folders": check the sources say every folder, not one share.
- defenses Step 2 uses "hardware security keys", "passkeys" and "phishing-resistant MFA" unexplained; "phishing" is not defined anywhere on the page.

## ultralytics-cache-poisoning

Page: `breaches/beginner/ultralytics-cache-poisoning.html`

- Step 4 "The technical version does not say exactly how the attacker got hold of the token" sends beginners to the technical page (same pattern as kaseya, polyfill).
- the only Wiz disclosure is the summary sentence, not the standard inline "(disclosure: the site's author works at Wiz)" form (same as microsoft-sas-leak, chaosdb-cosmos, npm-debug-chalk-phishing, tj-actions-changed-files).
- Step 5 states an absence as a certainty.** "The same access could have been used to copy AI models, training data or cloud credentials from those machines, and it was not." The technical page says the same ("and did not"). This is the kind of claim sources usually make as "no evidence that". If the sources hedge it, the page should too, for example "and there is no sign that it was".
- The Provenance definition and the step text pull in different directions.** The new word says provenance is "a record of how and where a package was built". The step says the records "show where a package was built, not whether the build was tampered with while it ran", and the comparison figure says provenance cannot prove "That nothing tampered with the build while it ran." "How" invites a newcomer to think provenance records how the build ran, which is the part it could not show here. Consider "a record of where, and by which workflow, a package was built".
- The Step 4 technique looks mismatched.** T1552.007 "Unsecured Credentials: Container API" covers credentials taken through container or orchestration APIs. Nothing in this step involves containers: the stale PyPI token was reachable by a GitHub Actions workflow. The mapping comes from the technical page (its line 531) and may be worth rechecking there.
- The Wiz disclosure wording is not the standard form, so the deck gate's Wiz check skips this page.** The page discloses as "and the site's author works at Wiz". `DISCLOSURE_RE` in `tools/build_topic_decks.py` matches only "disclosure: the site's author works at Wiz", so `_wiz_findings` returns nothing for this deck. This deck puts the disclosure on its sources slide anyway. By grep today, 14 of the 18 beginner pages that carry a Wiz disclosure use only the non-matching form, so the gate is off for their decks too.

## unc6040-salesforce-vishing

Page: `breaches/beginner/unc6040-salesforce-vishing.html`

- step 6 "That suggests UNC6040 sells or hands off its access" does not say whose inference it is (reads as the page's own guess, not Google's).
- the "Ready for the technical version?" box says "its own scripts" without explaining "scripts".
- Where Mullvad and Tor were used.** Step 1 says "The attackers made the calls over the internet, through Mullvad and Tor". The "Steps 2 and 4" defense says "The attackers' app reached Salesforce from their side, through Mullvad and Tor." The page never reconciles the two. As I recall, though I have not checked, Google's report ties the Mullvad addresses to reaching Salesforce and copying the data out, not to the phone calls. Worth checking Step 1 against the Google source.
- Unattributed inference in Step 6.** "That suggests UNC6040 sells or hands off its access." The page does not say whether this inference is Google's or the page's own. Something like "Google says that suggests..." or "...may sell or hand off its access" would make clear who is reasoning, and how sure.
- Defense drops "some".** The "Steps 3 and 5" defense says "Passwords from these calls were also used on Okta and Microsoft 365". Step 5 says this happened only "In some calls". "Passwords from some of these calls" would match.
- Step 6 figure is ambiguous.** The timeline's middle item reads "Months / Sometimes, with no sign". It can be read as "sometimes months pass" or as "months pass, sometimes with no sign", and the deck's error in finding 1 comes from that second reading. "Sometimes months" as the label, with "With no sign" under it, would settle it.
- Absolute claim in Step 1's "Why it worked".** "it leaves nothing for a security team to inspect afterwards" is stronger than it needs to be: call records can exist even when there is no message to inspect. "leaves little for a security team to inspect" would be safer.
- Unexplained word in "Ready for the technical version?".** "the group's later switch to its own scripts": "scripts" is not explained anywhere on a page meant for readers with no cloud experience.
- Closing-line technique pairings** (copied from the technical page, so the deck has to keep them as they are): Step 2 "Execution" carries T1528, a Credential Access technique. Step 3 "Persistence" carries T1550.001, which ATT&CK files under Defense Evasion and Lateral Movement. Step 4 "Exfiltration" carries T1213, a Collection technique. Step 5 "Lateral Movement" carries T1078.004, which is not filed under Lateral Movement. Worth a look on the technical page.

## vapor-panda-artex

Page: `breaches/beginner/vapor-panda-artex.html`

- the 40-commands figure is "up to 40" in the At a glance tile but "up to about 40" in the steps 1 and 2 defense.
- the step 7 title ("A backdoor went onto computers at two ministries") and map line 7 state the backdoor as fact; the step text says "CrowdStrike reports" it.
- map line 1 and step 6 report what the operator told the agents without a source; step 1 says it comes from recovered transcripts.
- Step 3 says the keys were "likely not changed since" 2022 in its text, but "likely never changed" in its comparison and picture.** Text: "The copy held the keys used to check sign-ins, which had likely not been changed since." Comparison title: "Keys likely never changed"; middle row: "The keys are likely never changed"; picture: "The locks were likely never changed". "Never" says more than the evidence needs (only that they had not changed since the 2022 copy). The deck follows "never" on the Step 3 slide (line 81) and in the answer (line 212), which the page supports as written.
- The hand-work rate is "up to 40" in the header stat and "up to about 40" in the Steps 1 and 2 defense.** Stat: "against up to 40 for a person working by hand"; defense: "CrowdStrike puts a person working by hand at up to about 40 commands an hour". One figure should carry one hedge.
- The Steps 1 and 2 defense's second clause is hard to read.** "any organization can measure rates far above that on its own systems" can read as saying organizations produce such rates. "any organization can watch its own systems for rates far above that" would say what is meant. The deck's slide (line 176) drops "on its own systems" to fit, which makes the sentence less clear still; the field is at 23 of 24 words, so it cannot carry the fuller wording until the page's sentence changes.
- The headline and first stat state CrowdStrike's count without attribution.** "200+ Organizations Targeted" (title) and "200+ organizations targeted in at least 14 countries over 11 days" (stat) carry no "CrowdStrike says", while the summary attributes the count to CrowdStrike and the stat beside it says "per CrowdStrike". The deck's tile adds "CrowdStrike says".
- Step 6's "Gaps in coverage became a target list" is firmer than the sentence before it.** "The aim was to focus later work on the machines nobody was watching" describes an instruction; the next sentence states the result as done. No source on the page says later work followed. "Gaps in coverage were to become a target list" would match.
- Step 7's picture says who read the mail; its text does not.** Text and map legend are passive: "Mailboxes on a mail server the attackers had broken into were also read." Picture: "The crew also reads the post in a mailroom it has broken into."

## vercel-context-ai-oauth

Page: `breaches/beginner/vercel-context-ai-oauth.html`

- The header stat gives no scope.** "Exposed: customer environment variables that were not marked sensitive" has no "some". The summary says "some of their settings" and Step 6 says "in a subset of customer projects", so as written the stat can read as every unmarked variable of every customer.
- Step 3 is told as a step that happened, but the page never shows it happening.** Step 3's title, "Control of the app let the attacker get working tokens for anyone who had connected it", and its "Why it worked" describe making tokens as a step of the attack. The page never says the attacker got a token through the app. Step 4 says researchers disagree about whether the connected app or a browser extension held the Vercel employee's access. Step 3 could say what is known, or hedge.
- The takeover is hedged in one place and not the others.** The summary ("From there the attacker took over a Vercel employee's work Google account") and map legend item 3 state the takeover plainly. Step 4 attributes it: "Vercel says the attacker used the Context.ai break-in to take over that account."
- "Malware" is never defined.** The page uses it in the summary, in Step 1 and in the Infostealer definition, and glossary.html has no malware entry. The deck calls it "harmful software" (deck:18, deck:45), and neither the page nor the glossary gives it a source to cite.
- The Step 7 timeline is ambiguous.** The gap item "~2 months / The attack reaches Vercel" sits between "~Feb 2026" and "Apr 19". That reads as the attack taking two months to reach Vercel. Elsewhere, "~2 months" is the time until Vercel's announcement, and the page never says when the attacker reached Vercel.
- Two words in a defense go unexplained.** The Step 5 defense says "phishing-resistant MFA, such as passkeys", but the page never says what phishing or a passkey is. Only "A fake sign-in page cannot steal this kind of proof" tells the reader what it means.
- Closing-line technique pairings.** These lines are copied from the technical page. Several pair a stage name with a technique ATT&CK files under a different tactic:
- Step 1 "Initial Access" carries T1204.002, an Execution technique, and T1555.003, a Credential Access technique.
- Step 3 "Privilege Escalation" carries T1550.001, which is filed under Defense Evasion and Lateral Movement.
- Step 4 "Lateral Movement" carries T1199, an Initial Access technique.
- Step 6 "Credential Access" carries T1530, a Collection technique.
- Step 7 "Impact" carries T1657 Financial Theft, but the page describes only an unverified offer to sell data.
- Worth a look on the technical page.

## vimeo-anodot-shinyhunters

Page: `breaches/beginner/vimeo-anodot-shinyhunters.html`

- mixes "defences" (summary, Step 3) with "defense", and "practise" with "practice".
- step 1's hedge "The technical page does not say whether that attacker was ShinyHunters" rests on the other page rather than on what the sources say (same pattern as kaseya, polyfill, ultralytics, storm-3168).
- The deadline in the figures has no attribution.** The map's "Extortion page" box reads "deadline April 30", and the step 6 comparison row reads "Apr 30 The deadline to publish". Every prose mention credits BleepingComputer, and so does the map's own text description. Consider "deadline April 30 (reported)" on the map and "(per BleepingComputer)" on the Apr 30 row, matching the Apr 27 row.
- The step 5 title is less careful than its body.** Title: "ShinyHunters ran large queries and carried the results out through the same connection". Body: "Researchers say ShinyHunters used DBeaver ... By their account, the results of large queries were squeezed into smaller files ..." The title states as fact what the body credits to researchers.
- "It cancelled every credential Anodot held" is too broad.** Vimeo could cancel only the credentials Anodot held for Vimeo. As written, it reads as every credential Anodot held for all its customers. The Picture line repeats this ("cancels every card the firm holds"). Suggest "every credential Anodot held for it".
- "The group later did publish it" (summary) has no attribution.** The step 6 Why line repeats it ("which ShinyHunters later published"). Check which source says so, and consider naming it.
- Step 1 frames uncertainty by what the technical page leaves out.** "The technical page does not say whether that attacker was ShinyHunters" tells a beginner what another page omits rather than what is known. "The sources do not say..." would be clearer, if that is true. Map legend item 1 puts the tokens with ShinyHunters, while the step 1 text says "By Step 3 the tokens are in ShinyHunters' hands".
- Mixed spelling.** The summary and step 3 use "defences". The defenses section, its heading and its intro use "defense".

## wfx-loot-github-actions

Page: `breaches/beginner/wfx-loot-github-actions.html`

- step 6 calls 'a gap in the numbers GitHub gives each run' the main trace left behind, but step 8 says the stealer's changes stayed in public history and firms counted victims by searching for them.
- Step 4's figure states as fact what the body leaves conditional.** The figure is headed "what it needed, and what it allowed" and its right column is "What it actually trusted: Any workflow on a branch the stolen token could push to". The body says only "Where AWS accepted the token, it took on a role", and nowhere says whether any source saw a victim's cloud accept the token. Step 5 says no source found any of the later changes. If a source reports a cloud accepting the token, say so in Step 4. If not, the figure could read "What a loosely set-up cloud trusts". The deck's second compare slide and its first question follow the figure.
- The Step 3 defense drops Step 3's limits.** The defense says "The stealer read the runner's memory, which holds more than the build asked for." Step 3 says it read "the memory of the runner's own program" and only "Where Python, a programming language, was installed".
- "Job" is used but never defined.** It appears in Step 3 ("the one that runs each job"), Step 4's body ("a running job") and Step 4's "Why it worked" ("The token is issued to whatever runs in the job"). The Automated builds idea defines workflow and run but not job, so a newcomer cannot tell a job from a run. The deck carries "job" onto the Step 4 slide and into its first question.
- Step 8: "on November 13 Fly.io said it had stopped partway through."** The nearest earlier subject is "GitHub carried out the bulk cancelling", so "it" can mean GitHub, the cancelling or Fly.io. Say which stopped.
- The first header stat reads backwards.** "4,837 accounts used to test stolen keys on 61,764 code projects" makes the accounts the tool and the keys the thing tested. Step 1 says the attacker used each account's stolen token to open a test pull request. Something like "4,837 accounts' stolen keys tested on 61,764 code projects (Aikido)" would match.
- "How to read this page" says each step's last line gives an ATT&CK code, but Step 8's says it has none.** The lede reads: "The last line of each step gives the name the technical version uses, with its code from MITRE ATT&CK". Step 8: "It has no ATT&CK code". Suggested: "with its code from MITRE ATT&CK where it has one".

## workos-escaped-research-agent

Page: `breaches/beginner/workos-escaped-research-agent.html`

- the step 4 timeline figure says "Oct 25 First sign-in", dropping the "first confirmed" hedge the stats and step text keep.
- the "4 missing safeguards" stat is never listed on the page, and the defenses section has 5 items.
- Step 2's closing line maps to Active Scanning, but the step says WorkOS does not say how the agent found the API.
- The page's name states the escape as fact.** The h1, `<title>` and deck title are "WorkOS Escaped Research Agent 2026", while the summary says the escape "rests on the researcher's word" and the incident title hedges it ("Researcher Says Agent Escaped"). Every hub card and deck carrying the name repeats the unhedged version.
- "4 missing safeguards" is never itemized.** The stat says "4 missing safeguards that, WorkOS says, would have limited or prevented the incident", but the page never lists WorkOS's four, and the defenses box has five entries (one of them, testing with ARTEX since November 3, is something WorkOS started afterwards). A reader cannot tell which four WorkOS meant.
- "The agent ran on ARTEX." has no source.** It sits inside "By the researcher's account ..." in Step 1, but the page does not say who says so: the researcher, WorkOS's November 6 update, or the founder's November 2 claim made while WorkOS was still calling it an attack.
- The Penetration testing definition drops Microsoft's attribution.** Step 1 says "Microsoft describes ARTEX as a penetration testing tool", but the new-word line says plainly "ARTEX was built for this." The deck's Step 1 word field (line 56) copies the definition as written; if the page changes to "Microsoft describes ARTEX as built for this", change that line with it.
- Step 2's closing line asserts scanning the step says is unknown.** Step 2 says "WorkOS does not say how the agent found the API", yet the closing line maps it to "Reconnaissance. T1595 Active Scanning" with no hedge. The "Ready for the technical version?" box says the technical page shows where the mapping is uncertain; the beginner page gives no sign that this is one of those places.
- Primary Sources has no MITRE link for Step 2.** It lists MITRE T1588.007, T1078, T1119 and T1213.004 (Steps 1, 3, 4 and 5) but not T1595.

## xz-utils-backdoor

Page: `breaches/beginner/xz-utils-backdoor.html`

- step 6 states a what-if without a hedge ("would have reached stable versions and a very large share of the internet's Linux servers").
- the map legend says "test and fast-updating versions" while step 6 says "testing".
- The Step 6 counterfactual is stated as certain.** "Had the backdoor lasted a few more months, it would have reached stable versions and a very large share of the internet's Linux servers." This is a prediction about something that never happened, and the page gives it no hedge. "It would likely have reached" or "it could have reached" would fit what the sources can support. The deck repeats it unhedged in the Step 6 notes (line 240).
- The first Step 2 defense makes an absolute claim.** "Money and help for those projects are the only things that change the conditions that made it possible." This is an opinion put as fact, and it sits uneasily beside the page's last defense ("What helps is several protections at once"). "Those projects" also has nothing to refer to: the sentence before speaks of "one tired, unpaid person", not projects. Something like "Money and help for volunteer-run projects are what change the conditions that made it possible" would keep the point without the absolute.
- Step 3 never says who made the June 2023 changes.** The body says only that "changes went into XZ Utils". The Why it worked line says the good code was "added early by someone who planned to misuse it". A newcomer has to infer that the planner was Jia Tan, or someone working with Jia Tan, and the page does not say which. If the vagueness is on purpose, to avoid naming another account, a phrase such as "added by the attacker's side" would make the link without naming anyone.

## Notes not tied to one page

- TOOL: tools/build_beginner_decks.py --extract labels the defenses "How it could have been stopped" whatever the page's heading is (chaosdb-cosmos and entra-id-actor-token say "How to Limit the Damage").
