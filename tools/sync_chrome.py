#!/usr/bin/env python3
"""Stamp ONE canonical nav, header buttons, and footer onto every HTML page.

Why this exists
---------------
The site's "chrome" is what every page shares around its content: the logo,
the header buttons, the menu nav and the footer. It is copied into every
static page (no templating), so anything not stamped drifts. This script
makes the logo, the header buttons (the small-screen "Zoom link" button, the
hamburger and the theme toggle), the menu nav and the footer *byte-identical*
everywhere, with only two legitimate per-page differences preserved (both
apply to the nav/footer only; the logo and header buttons are the same lines
on every page):

  1. `../` path prefixes on pages inside a subdirectory (breaches/,
     meetings/, howto/ and so on). The two error pages get a leading `/`
     instead (see ROOT_ABSOLUTE_PAGES).
  2. The current-page markers (`aria-current="page"` on the active link and
     the `active` class on its dropdown toggle).

To change the nav, footer, logo or a header button, edit the CANON_*
constant below and run this script. A hand edit to a page is overwritten by
the next run. The pages it reads and writes are the ones site_pages() returns
(tools/site_pages.py): every .html file in the repo outside tools/.

Run from the repo root:

    python3 tools/sync_chrome.py           # stamp every page in place
    python3 tools/sync_chrome.py --check   # write nothing; exit 1 on drift

It is idempotent: running it twice changes nothing the second time.

`--check` is the CI gate, run by validate-html.yml. A page created by copying
another page inherits whatever chrome its source had on that day, so one
stale copy becomes the template for the next. tools/add_meeting.py builds
each recap from the previous one, so it calls process() from this module on
the page it writes. The gate fails on any page whose chrome differs from the
canonical blocks below, and on any page whose chrome can no longer be found.
tools/SYNC_CHROME_README.md has the longer explanation.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_pages import REPO, site_pages  # noqa: E402

# Pages that carry no site chrome on purpose: the full-screen countdown shown
# before a session, and the search-engine ownership file. Any other page that
# process() has to skip has lost a landmark the patterns anchor on, so its
# nav and footer would stop being updated without anyone noticing.
NO_CHROME_PAGES = frozenset({'countdown.html', 'google66d489593949bd4c.html'})

# The error pages are not served from their own URL. Every origin returns the
# 404 body in place, at whatever path was asked for, so /breaches/typo.html
# shows 404.html with links resolved against /breaches/. A relative link there
# points at a page that does not exist. On these two pages every internal link
# is written from the site root ("/about.html") so it works at any depth.
ROOT_ABSOLUTE_PAGES = frozenset({'404.html', '403.html'})

# --- Canonical logo block (first child of .header-content) -------------------
# This shape is the one the CSS is written for: `.logo` is the flex column,
# `.logo .logo-title` and `.logo p` are its descendants, and the tagline sits
# outside the link (clicking "Cloud Security Office Hours" shouldn't navigate).
# href="/" is root-relative, so unlike the nav this needs no ../ prefixing on
# subdirectory pages - add_prefix() skips it. Wrapping the svg in the link
# alongside the tagline would widen the block (231px vs 185px) enough to push
# the theme toggle onto a second header line. Keep the 12-space indent;
# LOGO_PATTERN consumes the existing indentation so this controls it fully.
CANON_LOGO = '''\
            <div class="logo">
                <a href="/" class="logo-link">
                    <svg class="logo-mark" viewBox="0 0 32 32" width="32" height="32" role="img" aria-label="CSOH logo"><defs><linearGradient id="lm-cloud" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#7dd3fc"/><stop offset="100%" stop-color="#0284c7"/></linearGradient></defs><path d="M7 19 a4 4 0 0 1 4-4 a6 6 0 0 1 11 0 a3.5 3.5 0 0 1 3.5 3.5 a3.5 3.5 0 0 1 -3.5 3.5 H8 a3.5 3.5 0 0 1 -1-7 z" fill="url(#lm-cloud)"/><path d="M11 13 L21 13 L21 18 a5 5.5 0 0 1 -5 5 a5 5.5 0 0 1 -5 -5 z" fill="#f59e0b"/><path d="M13.5 16.7 L15.3 18.4 L18.6 15" stroke="#fff" stroke-width="1.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>
                    <div class="logo-title">CSOH</div>
                </a>
                <p>Cloud Security Office Hours</p>
            </div>'''

# --- Canonical header buttons (between the logo and the nav) -----------------
# The hamburger and theme toggle live in every header but belong to neither the
# <nav> block nor the <footer>, so they are stamped here to keep both lines
# byte-identical everywhere, same as the nav and footer.
# They contain no links and no active state, so unlike the nav/footer there are
# no per-page differences: no ../ prefixing, no current-page markers. Keep the
# 12-space indent; the button patterns below consume the existing indentation
# so these lines control it fully.
#
# CANON_NAV_CTA_MOBILE is the "Zoom link" call to action (CTA) that process()
# writes on the line above the hamburger. style.css shows it only below
# 1024px, where the nav collapses and the CTA would otherwise be a tap inside
# the menu. Same href and same words as the one in the nav, so the site still
# has exactly one name for this action; only one of the two is ever visible,
# so nothing is announced twice.
CANON_NAV_CTA_MOBILE = ('            <a href="https://csoh.kit.com/39feb4f397" class="nav-cta nav-cta--mobile" '
                        'target="_blank" rel="noopener noreferrer">'
                        '<span class="nav-cta__lead">Get the </span>Zoom link</a>')

CANON_HAMBURGER = '            <button class="hamburger" aria-label="Toggle navigation" aria-controls="site-nav" aria-expanded="false">☰</button>'
# SVG icons (not emoji) so the toggle matches the logo mark. main.js swaps
# data-theme-icon between "dark" and "light"; CSS shows the matching glyph.
CANON_THEME_TOGGLE = (
    '            <button class="theme-toggle" aria-label="Switch to dark mode" data-theme-icon="dark">'
    '<svg class="theme-icon-moon" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false">'
    '<path fill="currentColor" d="M17.5 14.2A7.2 7.2 0 0 1 9.8 6.5 7.5 7.5 0 1 0 17.5 14.2z"/>'
    '</svg>'
    '<svg class="theme-icon-sun" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false">'
    '<circle cx="12" cy="12" r="4.2" fill="currentColor"/>'
    '<path fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
    'd="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.1 5.1l1.6 1.6M17.3 17.3l1.6 1.6M5.1 18.9l1.6-1.6M17.3 6.7l1.6-1.6"/>'
    '</svg>'
    '</button>'
)

# --- Canonical menu nav (root-relative, no active markers) -------------------
# Top level: Learn / Resources / Threat Intel / Careers / Community, then the
# Support + primary CTA pair (main.js injects "Search" ahead of them).
#
# This one says "Get the Zoom link" and not "Join ..." on purpose. It leaves
# the site for the mailing-list form, which is how a reader gets the link, so
# the label states what the click does. index.html keeps the same split: its
# "Get the Zoom link" button opens the form and its "Join the Friday session"
# button opens sessions.html.
#
# The five top-level items are fixed by a hard width constraint, not by taste.
# Measured at the 1024px breakpoint: logo 185px + toggle 36px + nav 786px =
# 1007px inside a 1009px content box. There is no room for a sixth item, so
# any reorganisation has to happen *inside* the dropdowns.
#
# Learn carries three single-axis columns - Foundations (concept), By Cloud
# (platform), The subject (the work) - and the pages that do not fit a column
# live on topics.html, reached by the .mega-all row. The third column leads
# with the learning path, the solo builder path and the how-to hub, then
# identity, workloads, detection, logging, working a finding, and the
# software supply chain. The pages on how this site is
# deployed (cloud-deployment, GitHub Actions, Terraform, Git) are not the
# front door, so they stay out of Learn and are listed under topics.html#build.
# Their entry point, cloud-deployment.html, and its companion
# how-csoh-org-is-secured.html sit in Community > Connect beside GitHub,
# because both walk through the repo that link opens. Without those entries
# the first is reachable only through the topic map, about.html and in-prose
# links, and the second only through about.html, the security policy, and
# in-prose links.
# The .mega-all row is the pattern for a mega menu that has a hub page: the
# hub, promoted out of a column to a full-width footer (Learn uses it for
# topics.html, Careers for cloud-security-careers.html). Community has no
# such row.
#
# The Resources dropdown lists the resources-<category>.html pages, one entry
# per category. CTF Challenges points at ctfs.html and not at
# resources-ctf-challenges.html because the dedicated page is the richer of
# the two. A new category page needs an entry here and a row in
# CATEGORY_PAGES in resources-hub.js, which forwards
# /resources.html?category= links to the category's page.
#
# The "What Practitioners Think" digests are one column in Community, so they
# can be found as a set, which is why that menu is 4col. The heading is "Session Digests" and not "From the Friday Sessions" for a
# mechanical reason: at 4 columns the longer label wraps to two lines while
# LIVE / ARCHIVE / CONNECT stay on one, which drops that column's first item
# a row below its neighbours. The provenance is carried by the featured
# item's tag underneath it instead.
#
# Deliberate de-duplication, so this does not drift back: mentorship.html is
# in Careers only (higher intent match than Community > Live), and
# chat-resources / contribute-resources are in Resources only. Threat Intel
# is current events only: news, threat research, breach kill chains with their
# index and slide decks, and the year in review. Cloud SOC, detection engineering, incident response,
# pentesting, and human risk are practice pages; they stay on topics.html
# (detection and response is also a Learn link). CTFs stay under Resources,
# so Threat Intel does not carry a second copy. learning-path.html is featured
# under Learn and repeated under Careers, because both a newcomer and someone
# hiring will look for it. Anything not in the nav must stay reachable from
# topics.html, what-practitioners-think.html, or cloud-security-careers.html.
#
# Keep the 12-space indent; NAV_PATTERN below consumes the existing
# indentation so this controls it fully.
CANON_NAV = """\
            <nav id="site-nav" aria-label="Main">
                <ul>
                    <li class="has-dropdown has-mega">
                      <button class="dropdown-toggle" aria-expanded="false" aria-haspopup="true">Learn <span class="caret" aria-hidden="true">▾</span></button>
                      <div class="dropdown-menu mega-menu mega-3col">
                        <div class="mega-col">
                          <span class="mega-heading">Foundations</span>
                          <ul>
                            <li><a href="what-is-cloud-security.html">What is Cloud Security?</a></li>
                            <li><a href="shared-responsibility-model.html">Shared Responsibility</a></li>
                            <li><a href="cspm-vs-cnapp.html">CSPM vs CNAPP</a></li>
                            <li><a href="cloud-security-best-practices.html">Best Practices</a></li>
                            <li><a href="vendor-landscape.html">Vendor Landscape</a></li>
                            <li><a href="glossary.html">Glossary</a></li>
                            <li><a href="faq.html">FAQ</a></li>
                          </ul>
                        </div>
                        <div class="mega-col">
                          <span class="mega-heading">By Cloud</span>
                          <ul>
                            <li><a href="aws-security.html">AWS Security</a></li>
                            <li><a href="azure-security.html">Azure Security</a></li>
                            <li><a href="gcp-security.html">GCP Security</a></li>
                            <li><a href="cloud-security-comparison.html">AWS vs Azure vs GCP</a></li>
                          </ul>
                        </div>
                        <div class="mega-col">
                          <span class="mega-heading">The subject</span>
                          <ul>
                            <li class="mega-featured"><a href="learning-path.html">Learning Path<span class="mega-tag">New to this, or changing careers</span></a></li>
                            <li class="mega-featured"><a href="cloud-security-for-solo-builders.html">Solo Builder Path<span class="mega-tag">Building your own product</span></a></li>
                            <li class="mega-featured"><a href="cloud-security-how-to.html">How-To Guides<span class="mega-tag">OPA &middot; regex &middot; jq &middot; Sigma</span></a></li>
                            <li><a href="iam.html">IAM &amp; identity</a></li>
                            <li><a href="topics.html#workloads">Workloads</a></li>
                            <li><a href="topics.html#detect-respond">Detection &amp; response</a></li>
                            <li><a href="cloud-logging.html">Logging &amp; telemetry</a></li>
                            <li><a href="working-a-finding.html">Working a finding</a></li>
                            <li><a href="software-supply-chain.html">Software supply chain</a></li>
                          </ul>
                        </div>
                        <a class="mega-all" href="topics.html">Browse every topic <span class="mega-all-arrow" aria-hidden="true">&rarr;</span></a>
                      </div>
                    </li>
                    <li class="has-dropdown">
                      <button class="dropdown-toggle" aria-expanded="false" aria-haspopup="true">Resources <span class="caret" aria-hidden="true">▾</span></button>
                      <ul class="dropdown-menu">
                        <li><a href="resources.html">Browse All Resources</a></li>
                        <li><a href="resources-security-tools.html">Security Tools</a></li>
                        <li><a href="resources-labs-training.html">Labs &amp; Training</a></li>
                        <li><a href="resources-certifications.html">Certifications</a></li>
                        <li><a href="ctfs.html">CTF Challenges</a></li>
                        <li><a href="resources-ai-security.html">AI Security</a></li>
                        <li><a href="resources-job-search.html">Job Search</a></li>
                        <li><a href="resources-newsletters.html">Newsletters</a></li>
                        <li><a href="resources-github-projects.html">GitHub Projects</a></li>
                        <li><a href="cloud-security-reading-list.html">Reading List</a></li>
                        <li><a href="chat-resources.html">Chat Resources</a></li>
                        <li><a href="contribute-resources.html">Add a Resource</a></li>
                      </ul>
                    </li>
                    <li class="has-dropdown">
                      <button class="dropdown-toggle" aria-expanded="false" aria-haspopup="true">Threat Intel <span class="caret" aria-hidden="true">▾</span></button>
                      <ul class="dropdown-menu">
                        <li><a href="news.html">News</a></li>
                        <li><a href="threat-research.html">Threat Research</a></li>
                        <li><a href="breach-timeline.html">Breach Kill Chains</a></li>
                        <li><a href="breach-kill-chain-index.html">Kill Chain Index</a></li>
                        <li><a href="breach-kill-chain-decks.html">Kill Chain Slide Decks</a></li>
                        <li><a href="cloud-breach-year-in-review.html">Year in Review</a></li>
                      </ul>
                    </li>
                    <li class="has-dropdown has-mega">
                      <button class="dropdown-toggle" aria-expanded="false" aria-haspopup="true">Careers <span class="caret" aria-hidden="true">▾</span></button>
                      <div class="dropdown-menu mega-menu mega-3col">
                        <div class="mega-col">
                          <span class="mega-heading">Getting Started</span>
                          <ul>
                            <li><a href="breaking-into-cloud-security.html">Breaking In</a></li>
                            <li><a href="learning-path.html">Learning Path</a></li>
                            <li><a href="cloud-security-certifications.html">Certifications</a></li>
                            <li><a href="cloud-security-degree-programs.html">Degree Programs</a></li>
                            <li><a href="cloud-security-home-lab.html">Home Lab</a></li>
                            <li><a href="cloud-security-portfolio-projects.html">Portfolio Projects</a></li>
                            <li><a href="cloud-security-reading-list.html">Reading List</a></li>
                            <li><a href="cloud-security-interview-questions.html">Interview Questions</a></li>
                            <li><a href="cloud-security-resume-guide.html">Resume Guide</a></li>
                            <li><a href="mentorship.html">Mentorship</a></li>
                          </ul>
                        </div>
                        <div class="mega-col">
                          <span class="mega-heading">Engineering Roles</span>
                          <ul>
                            <li><a href="cloud-security-engineer.html">Cloud Security Engineer</a></li>
                            <li><a href="cloud-security-architect.html">Security Architect</a></li>
                            <li><a href="cloud-security-platform-engineer.html">Platform / Security SRE</a></li>
                            <li><a href="cloud-security-appsec-engineer.html">AppSec / IaC Engineer</a></li>
                            <li><a href="cloud-security-cnapp-analyst.html">CSPM / CNAPP Analyst</a></li>
                            <li><a href="cloud-security-iam-architect.html">IAM / Identity Architect</a></li>
                            <li><a href="cloud-security-ai-security-engineer.html">AI Security Engineer</a></li>
                            <li><a href="cloud-security-leader.html">Security Leader / Manager</a></li>
                          </ul>
                        </div>
                        <div class="mega-col">
                          <span class="mega-heading">Specialist &amp; Field Roles</span>
                          <ul>
                            <li><a href="cloud-security-detection-engineer.html">Detection Engineer</a></li>
                            <li><a href="cloud-security-soc-analyst.html">SOC Analyst</a></li>
                            <li><a href="cloud-security-incident-responder.html">Incident Responder (DFIR)</a></li>
                            <li><a href="cloud-security-penetration-tester.html">Penetration Tester / Red Team</a></li>
                            <li><a href="cloud-security-grc-engineer.html">GRC / Compliance Engineer</a></li>
                            <li><a href="cloud-security-sales-engineer.html">Sales Engineer</a></li>
                            <li><a href="cloud-security-customer-success-engineer.html">Customer Success Engineer</a></li>
                          </ul>
                        </div>
                        <a class="mega-all" href="cloud-security-careers.html">All career guides <span class="mega-all-arrow" aria-hidden="true">&rarr;</span></a>
                      </div>
                    </li>
                    <li class="has-dropdown has-mega">
                      <button class="dropdown-toggle" aria-expanded="false" aria-haspopup="true">Community <span class="caret" aria-hidden="true">▾</span></button>
                      <div class="dropdown-menu mega-menu mega-4col">
                        <div class="mega-col">
                          <span class="mega-heading">Live</span>
                          <ul>
                            <li><a href="sessions.html">Friday Zoom Sessions</a></li>
                            <li><a href="calendar.html">Calendar</a></li>
                            <li><a href="community.html">Community &amp; Signal</a></li>
                            <li><a href="conferences.html">Conferences</a></li>
                            <li><a href="present.html">Present at CSOH</a></li>
                          </ul>
                        </div>
                        <div class="mega-col">
                          <span class="mega-heading">Archive</span>
                          <ul>
                            <li><a href="meetings.html">Meeting Recaps</a></li>
                            <li><a href="presentations.html">Presentations</a></li>
                            <li><a href="speakers.html">Guest Speakers</a></li>
                          </ul>
                        </div>
                        <div class="mega-col">
                          <span class="mega-heading">Session Digests</span>
                          <ul>
                            <li class="mega-featured"><a href="what-practitioners-think.html">What Practitioners Think<span class="mega-tag">All the session digests</span></a></li>
                            <li><a href="what-practitioners-think-about-ai-security.html">AI Security</a></li>
                            <li><a href="what-breaking-into-cloud-security-really-takes.html">Breaking In</a></li>
                            <li><a href="what-practitioners-think-about-vulnerability-management.html">Vulnerability Management</a></li>
                            <li><a href="what-practitioners-think-about-supply-chain-security.html">Supply Chain</a></li>
                            <li><a href="what-practitioners-think-about-security-regulation.html">Regulation</a></li>
                            <li><a href="what-practitioners-think-about-security-conferences.html">Attending Conferences</a></li>
                            <li><a href="what-practitioners-think-about-human-risk.html">Human Risk</a></li>
                            <li><a href="what-practitioners-think-about-identity.html">Identity &amp; Passwords</a></li>
                          </ul>
                        </div>
                        <div class="mega-col">
                          <span class="mega-heading">Connect</span>
                          <ul>
                            <li><a href="mailto:admin@csoh.org">Contact</a></li>
                            <li><a href="https://csoh.kit.com/39feb4f397" target="_blank" rel="noopener noreferrer">Mailing List</a></li>
                            <li><a href="https://github.com/CloudSecurityOfficeHours/csoh.org" target="_blank" rel="noopener noreferrer">GitHub</a></li>
                            <li><a href="cloud-deployment.html">How We Deploy</a></li>
                            <li><a href="how-csoh-org-is-secured.html">How We Secure It</a></li>
                            <li><a href="whats-new.html">What's New</a></li>
                            <li><a href="rss.html">RSS Feed</a></li>
                            <li><a href="contribute.html">Contribute</a></li>
                          </ul>
                        </div>
                      </div>
                    </li>
                    <li class="nav-coffee-item"><a href="https://buymeacoffee.com/csoh" class="nav-coffee" target="_blank" rel="noopener noreferrer" title="Support CSOH on Buy Me a Coffee" aria-label="Support CSOH on Buy Me a Coffee"><span class="nav-coffee-icon" aria-hidden="true"><svg class="nav-icon" viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" focusable="false"><path d="M2.8 6.2h8.4v3.4a3.6 3.6 0 0 1-3.6 3.6H6.4a3.6 3.6 0 0 1-3.6-3.6z"/><path d="M11.2 7.3h1.3a1.75 1.75 0 0 1 0 3.5h-1.3"/><path d="M5.6 2.2v1.7M8.4 2.2v1.7"/></svg></span> <span class="nav-coffee-label">Support</span></a></li>
                    <li class="nav-cta-item"><a href="https://csoh.kit.com/39feb4f397" class="nav-cta" target="_blank" rel="noopener noreferrer">Get the Zoom link →</a></li>
                </ul>
            </nav>"""

# --- Canonical footer (root-relative) ----------------------------------------
# The CSOH blurb, the Buy Me a Coffee ask beside it, and the legal row.
#
# Link columns belong in the top nav, which is reachable from every page
# without scrolling to the bottom. The coffee ask takes the other half of the
# row. Unlike the nav's deliberately quiet outline link, this one is a filled
# button: someone who has scrolled to the bottom has read the whole page, and
# there is no Zoom CTA down here for it to compete with.
#
# Keep the 2-space indent; FOOTER_PATTERN consumes the existing indentation.
CANON_FOOTER = """\
  <footer>
    <div class="footer-content">
      <div class="footer-section footer-about">
        <h3>CSOH</h3>
        <p>A free community for cloud security professionals. Weekly Zoom sessions and curated resources.</p>
      </div>
      <div class="footer-section footer-support">
        <h3>Support CSOH</h3>
        <p>Free since 2023, and staying that way. If it has helped you, a coffee covers the hosting.</p>
        <a href="https://buymeacoffee.com/csoh" class="footer-coffee" target="_blank" rel="noopener noreferrer"><span class="footer-coffee-icon" aria-hidden="true">&#9749;</span> Buy me a coffee</a>
      </div>
    </div>
    <div class="footer-bottom">
      <p>&copy; 2023-2027 Cloud Security Office Hours</p>
      <ul class="footer-legal">
        <li><a href="about.html">About</a></li>
        <li><a href="privacy.html">Privacy</a></li>
        <li><a href="code-of-conduct.html">Code of Conduct</a></li>
        <li><a href="security-policy.html">Security</a></li>
        <li><a href="accessibility.html">Accessibility</a></li>
        <li><a href="how-we-research.html#report">Report an error</a></li>
      </ul>
    </div>
  </footer>"""

# Match the menu nav: a <nav> with no class attribute, wrapping a <ul>. The
# breadcrumb uses `<nav class="breadcrumb-nav">` and a <ol>, so it fails both
# halves. Attributes are allowed through because the canonical nav carries
# `id` and `aria-label`; a bare-`<nav>` pattern would stop recognising this
# script's own output, silently breaking idempotency and the --check gate.
# Leading indentation is
# consumed so the replacement controls indent fully.
NAV_PATTERN = re.compile(
    r'(?m)^[ \t]*<nav(?![^>]*\bclass=)[^>]*>\s*<ul>[\s\S]*?</ul>\s*</nav>')
FOOTER_PATTERN = re.compile(r'(?m)^[ \t]*<footer>[\s\S]*?</footer>')
# Whole-line match for the mobile CTA, so process() can remove and re-emit it.
MOBILE_CTA_PATTERN = re.compile(r'(?m)^[ \t]*<a [^>]*class="nav-cta nav-cta--mobile"[^>]*>.*?</a>\n')

# Match the logo block: everything between the .header-content open tag and the
# hamburger button that follows it. Anchoring on those two fixed landmarks,
# and not on the logo's own markup, is what lets one pattern catch any
# drifted shape (with and without the svg, <a>-wrapped and <div>-wrapped). The
# open tag is kept via a capture group; the leading indentation of the block
# itself is consumed so CANON_LOGO controls it fully. The match also takes in
# the mobile CTA line, which sits between the logo and the hamburger;
# process() writes that line again when it replaces the hamburger.
LOGO_PATTERN = re.compile(
    r'(?ms)(<div class="header-content">\n)[ \t]*.*?\n(?=[ \t]*<button[^>]*class="hamburger")')

# Match a whole header-button line whatever its attribute drift or glyph
# encoding (literal vs HTML entity). The nav's dropdown buttons use different
# classes (dropdown-toggle) and never match. Leading indentation is consumed
# so the canonical lines control it, same as nav/footer.
HAMBURGER_PATTERN = re.compile(
    r'(?m)^[ \t]*<button[^>]*class="hamburger"[^>]*>[^<]*</button>')
THEME_TOGGLE_PATTERN = re.compile(
    r'(?ms)^[ \t]*<button[^>]*class="theme-toggle"[^>]*>.*?</button>')

# Build href -> enclosing top-level dropdown label, by scanning CANON_NAV.
# Each dropdown <button> starts a new section; every page href that follows
# belongs to it until the next button. A page listed in two menus
# (learning-path.html, cloud-security-reading-list.html) keeps the first.
# resources.html is the exception: its entry is set to None afterwards, so on
# that page the "Browse All Resources" link is marked current and no dropdown
# toggle gets the `active` class.
def _build_dropdown_map() -> dict[str, str | None]:
    out: dict[str, str | None] = {}
    current: str | None = None
    btn = re.compile(r'<button class="dropdown-toggle"[^>]*>([^<]+?)\s*<span')
    href = re.compile(r'<a href="([a-z0-9][a-z0-9\-]*\.html)"')
    for line in CANON_NAV.splitlines():
        m = btn.search(line)
        if m:
            current = m.group(1).strip()
            continue
        h = href.search(line)
        if h:
            out.setdefault(h.group(1), current)
    out['resources.html'] = None  # see the comment above this function
    return out

NAV_DROPDOWN = _build_dropdown_map()


def add_prefix(block: str, path: Path) -> str:
    """Rewrite the block's page links so they resolve from `path`'s directory.

    The canonical blocks link as if from the repo root ("about.html"). A page
    one directory down needs "../about.html", and an error page needs
    "/about.html" (see ROOT_ABSOLUTE_PAGES). Absolute, mailto:, fragment and
    root-relative links are left alone.
    """
    depth = len(path.relative_to(REPO).parts) - 1
    if depth == 0 and path.name in ROOT_ABSOLUTE_PAGES:
        prefix = '/'
    elif depth == 0:
        return block
    else:
        prefix = '../' * depth
    return re.sub(r'href="(?!https?:|mailto:|#|/|\.\./)', 'href="' + prefix, block)


def mark_active(nav: str, active_href: str | None) -> str:
    """Set aria-current on the active link and `active` on its dropdown toggle.

    Operates on the unprefixed nav (active_href is a bare 'name.html').

    The current-section marker is the `active` class and nothing else.
    `aria-expanded` is deliberately left at "false": it means "the menu this
    button controls is open right now", not "this is the section you are in",
    and the dropdown is closed on load. Stamping "true" would tell every
    screen reader the menu is already open. main.js owns the attribute
    from load onward (initDropdownNav sets it on click and clears it on close
    and on Escape); the only correct static value is "false". "You are here" is
    already carried by `aria-current="page"` on the link just below, and the
    visual pill is `.dropdown-toggle.active` in style.css.
    """
    if not active_href or active_href not in NAV_DROPDOWN:
        return nav
    link = f'<a href="{active_href}">'
    if link not in nav:
        return nav
    nav = nav.replace(link, f'<a href="{active_href}" aria-current="page">', 1)
    label = NAV_DROPDOWN.get(active_href)
    if label:
        old = (f'<button class="dropdown-toggle" aria-expanded="false" '
               f'aria-haspopup="true">{label} ')
        new = (f'<button class="dropdown-toggle active" aria-expanded="false" '
               f'aria-haspopup="true">{label} ')
        nav = nav.replace(old, new, 1)
    return nav


def active_href_for(path: Path) -> str | None:
    """The nav link to mark as current for this page.

    A page inside a subdirectory is not in the nav itself, so it highlights
    the hub page that lists it. A new subdirectory needs a line here to get a
    highlight; without one its pages are stamped with no item marked current.
    A root page returns its own filename, and mark_active() marks nothing
    when the nav has no link to it.
    """
    parent = path.parent.name
    if parent == 'breaches':
        return 'breach-timeline.html'
    # breaches/beginner/ holds the beginner versions of kill chains. They
    # highlight the same index as the chains they retell.
    if path.parent.parts[-2:] == ('breaches', 'beginner'):
        return 'breach-timeline.html'
    if parent == 'meetings':
        return 'meetings.html'
    if parent == 'portfolio':
        return 'cloud-security-portfolio-projects.html'
    if parent == 'homelab':
        return 'cloud-security-home-lab.html'
    if parent == 'howto':
        return 'cloud-security-how-to.html'
    # Every per-year review highlights the series hub in the nav, the same way
    # a breaches/ page highlights the kill-chain index.
    if path.name.startswith('cloud-breach-year-in-review-'):
        return 'cloud-breach-year-in-review.html'
    # A study guide highlights the certifications page that lists it, and the
    # news archive highlights the news page.
    if path.name.startswith('study-guide-'):
        return 'cloud-security-certifications.html'
    if path.name == 'news-archive.html':
        return 'news.html'
    # The kill chain data page is reached from the timeline, not the menu.
    if path.name == 'breach-kill-chain-data.html':
        return 'breach-timeline.html'
    return path.name


def build_nav(path: Path) -> str:
    return add_prefix(mark_active(CANON_NAV, active_href_for(path)), path)


def build_footer(path: Path) -> str:
    return add_prefix(CANON_FOOTER, path)


def process(path: Path, write: bool = True) -> str:
    """Return 'updated', 'unchanged', or 'skipped' for one file.

    With write=False nothing is written and 'updated' means "would change".
    """
    text = path.read_text(encoding='utf-8')
    # Test with the pattern that actually does the work, not a literal '<nav>'
    # substring. The canonical nav carries `id` and `aria-label`, so the
    # substring form would skip every page and exit 0, which reads like a
    # clean pass.
    if not NAV_PATTERN.search(text) or '<footer>' not in text:
        return 'skipped'
    new = text
    new, n_logo = LOGO_PATTERN.subn(lambda m: m.group(1) + CANON_LOGO + '\n', new, count=1)
    # Drop any existing mobile CTA so re-running never stacks copies, then let
    # the hamburger replacement re-emit it immediately above the button.
    new = MOBILE_CTA_PATTERN.sub('', new)
    new, n_burger = HAMBURGER_PATTERN.subn(
        lambda _: CANON_NAV_CTA_MOBILE + '\n' + CANON_HAMBURGER, new, count=1)
    new, n_toggle = THEME_TOGGLE_PATTERN.subn(lambda _: CANON_THEME_TOGGLE, new, count=1)
    new, n_nav = NAV_PATTERN.subn(lambda _: build_nav(path), new, count=1)
    new, n_foot = FOOTER_PATTERN.subn(lambda _: build_footer(path), new, count=1)
    if n_nav == 0 or n_foot == 0 or n_burger == 0 or n_toggle == 0 or n_logo == 0:
        return 'skipped'
    if new == text:
        return 'unchanged'
    if write:
        path.write_text(new, encoding='utf-8')
    return 'updated'


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--check', action='store_true',
                        help='write nothing; exit 1 if any page would change or cannot be stamped')
    args = parser.parse_args()

    results: dict[str, list[str]] = {'updated': [], 'unchanged': [], 'skipped': []}
    for p in site_pages():
        results[process(p, write=not args.check)].append(p.relative_to(REPO).as_posix())

    # A skip is only acceptable for the pages that are meant to have no chrome.
    unstampable = [f for f in results['skipped'] if f not in NO_CHROME_PAGES]
    drifted = results['updated']

    verb = 'would update' if args.check else 'updated'
    print(f"{verb}={len(drifted)} unchanged={len(results['unchanged'])} "
          f"skipped={len(results['skipped'])}")
    if unstampable:
        print('ERROR: cannot find the nav, footer, logo, hamburger or theme toggle on: '
              + ', '.join(unstampable), file=sys.stderr)
        print('  Restore the missing block from a sibling page, or add the page to '
              'NO_CHROME_PAGES if it is meant to have none.', file=sys.stderr)
    if args.check and drifted:
        print('ERROR: nav, footer or header buttons differ from the canonical blocks on: '
              + ', '.join(drifted), file=sys.stderr)
        print('  Run: python3 tools/sync_chrome.py', file=sys.stderr)
    return 1 if unstampable or (args.check and drifted) else 0


if __name__ == '__main__':
    sys.exit(main())
