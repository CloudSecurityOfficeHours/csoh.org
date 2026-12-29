# --- What this file does ---
# It holds every Cloudflare rule for csoh.org. A "ruleset" is an ordered list
# of rules that Cloudflare runs at one point (a "phase") while it handles a
# request. Each ruleset here has its own banner comment:
#   - security headers, added to every response
#   - redirects for old addresses (www, retired pages, the old CMS tree,
#     section directories)
#   - page moves: a list of renamed pages, and the rule that reads the list
#   - cache rules: how long Cloudflare and browsers keep each kind of file
# A change here reaches Cloudflare only when someone runs `terraform apply` in
# this directory by hand. The security-header ruleset is the exception: an
# apply does not update it (see the `lifecycle` block on that resource).

# =============================================================================
# Response security headers - the edge equivalent of nginx-security-headers.conf
# -----------------------------------------------------------------------------
# Set once at Cloudflare, applied to every response regardless of which origin
# served it. This is the reference copy of the site's security headers:
# tools/check_edge_headers.py compares what the site serves with the values
# here. Two origins also set the same headers themselves, so keep the values
# in sync with nginx-security-headers.conf (GCP) and ../aws/cloudfront.tf (AWS).
# =============================================================================
# A "resource" block tells Terraform to CREATE and manage a real object in a
# cloud provider. The two quoted strings are the resource TYPE
# ("cloudflare_ruleset", defined by the Cloudflare provider) and a local NAME
# ("security_headers") we choose to refer to it elsewhere in this Terraform code.
# A "ruleset" is Cloudflare's ordered list of rules that run on traffic at a
# specific point in request/response handling (the "phase", set below).
resource "cloudflare_ruleset" "security_headers" {
  # "var.zone_id" reads the input variable named zone_id (declared in
  # variables.tf). A Cloudflare "zone" is one domain (csoh.org) and all its
  # settings; this ID says which domain this ruleset attaches to.
  zone_id = var.zone_id
  # Human-friendly name + description shown in the Cloudflare dashboard.
  name        = "csoh-security-headers"
  description = "Baseline security headers on every response (mirrors nginx-security-headers.conf)"
  # "zone" = this ruleset applies to the whole zone (the entire domain).
  kind = "zone"
  # The phase decides WHEN these rules run. This phase rewrites/adds headers on
  # the RESPONSE leaving Cloudflare, just before it reaches the visitor's browser.
  phase = "http_response_headers_transform"

  # A "rules" block is one rule inside the ruleset. A ruleset can hold several;
  # this one holds a single rule that fires on every response.
  rules {
    # "ref" is a stable internal handle for this rule (used by Cloudflare to
    # track it across updates). "description" is the dashboard label.
    ref         = "set_security_headers"
    description = "Set HSTS, CSP, and the rest on all responses"
    # "expression" is Cloudflare's rule language deciding which requests match.
    # "true" means "match everything" - these headers go on every response.
    expression = "true"
    # "rewrite" is the action for the headers phase: add/replace response headers.
    action = "rewrite"
    # The rule is live. Set false to keep it defined but turned off.
    enabled = true

    # "action_parameters" carries the details of what the action does - here, the
    # exact headers to set. Each "headers" block sets one response header.
    action_parameters {
      # Each header block has: "name" (the HTTP header), "operation" ("set"
      # means create-or-overwrite), and "value" (what to set it to).
      # HSTS: tells browsers to ONLY ever reach this site over HTTPS, for the
      # next year (max-age in seconds), including subdomains; "preload" opts into
      # browsers' built-in HTTPS-only lists.
      headers {
        name      = "Strict-Transport-Security"
        operation = "set"
        value     = "max-age=31536000; includeSubDomains; preload"
      }
      # "nosniff" stops browsers from guessing a file's type and running, say, a
      # text file as JavaScript - a common attack vector.
      headers {
        name      = "X-Content-Type-Options"
        operation = "set"
        value     = "nosniff"
      }
      # "DENY" forbids any other site from embedding this one in an <iframe>,
      # blocking clickjacking. (frame-ancestors in the CSP below does the same in
      # the modern way; this covers older browsers.)
      headers {
        name      = "X-Frame-Options"
        operation = "set"
        value     = "DENY"
      }
      # Controls how much of the current URL is sent as the "Referer" when users
      # click away: full URL to same-origin links, only the origin to other sites.
      headers {
        name      = "Referrer-Policy"
        operation = "set"
        value     = "strict-origin-when-cross-origin"
      }
      # Disables browser features the site never uses (camera, mic, location,
      # etc.). Empty "()" means "allow for no one", shrinking the attack surface.
      headers {
        name      = "Permissions-Policy"
        operation = "set"
        value     = "camera=(), microphone=(), geolocation=(), payment=(), usb=(), magnetometer=(), gyroscope=(), accelerometer=()"
      }
      # Content-Security-Policy (CSP): a strict allowlist of where the page may
      # load each kind of resource from. "'self'" = only this domain. Scripts,
      # styles, fonts, and network calls are locked to 'self'; images also allow
      # YouTube thumbnails + inline "data:" URIs; iframes from YouTube, the
      # Wayback Machine, and Google Docs/Drive (embedded presentation decks on
      # presentations.html); "frame-ancestors 'none'" blocks embedding; and
      # "object-src 'none'" bans plugins like Flash. This is the strongest single
      # defense against cross-site scripting (XSS).
      #
      # csoh.goatcounter.com is in img-src + connect-src for the cookieless
      # analytics beacon.
      #
      # NOTE: the lifecycle block below sets ignore_changes = [rules], so editing
      # this CSP value does NOT reach the edge on `terraform apply`. Update the
      # CSP in the Cloudflare dashboard, or temporarily drop ignore_changes for
      # one apply. An unapplied edit fails silently: a script still loads, but
      # a request to a host the live CSP lacks is blocked with no error you see.
      headers {
        name      = "Content-Security-Policy"
        operation = "set"
        value     = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' https://csoh.org https://img.youtube.com https://i.ytimg.com https://csoh.goatcounter.com data:; font-src 'self'; connect-src 'self' https://csoh.goatcounter.com; frame-src https://www.youtube.com https://web.archive.org https://docs.google.com https://drive.google.com; frame-ancestors 'none'; base-uri 'self'; form-action 'self'; object-src 'none'"
      }
      # COOP: isolates this site into its own browser process group so other
      # windows/tabs it opens (or that open it) can't share memory with it.
      headers {
        name      = "Cross-Origin-Opener-Policy"
        operation = "set"
        value     = "same-origin"
      }
      # CORP: tells browsers other sites may NOT load this site's resources
      # cross-origin, mitigating side-channel data leaks.
      headers {
        name      = "Cross-Origin-Resource-Policy"
        operation = "set"
        value     = "same-origin"
      }
    }
  }

  # A "lifecycle" block tunes how Terraform manages this resource.
  # "ignore_changes" lists attributes Terraform should STOP comparing against the
  # live cloud state - so differences there won't trigger an update. Here it is a
  # deliberate workaround for how the v4 provider orders headers (see below):
  lifecycle {
    # The cloudflare v4 provider reads a rule's headers back sorted alphabetically
    # by name, and its docs require them written in that order. The blocks above
    # are in a different order, so without ignore_changes every plan would show a
    # diff and an apply would end in "Provider produced inconsistent result after
    # apply". Block order does not change what the edge serves (check with curl).
    # Revisit when upgrading to the cloudflare v5 provider, where `headers` is a
    # map keyed by name, so there is no block order to match.
    #
    # KNOW WHAT THIS COSTS: `rules` is the only meaningful attribute of a
    # cloudflare_ruleset, so ignoring it makes this resource inert after
    # creation. Editing any header value above and running `terraform apply`
    # gives a clean plan and changes NOTHING at the edge. That matters more
    # here than it looks, because this ruleset is the only source of these
    # headers for the Azure origin - Azure Blob static websites cannot set
    # response headers at all. The GCP/nginx origin sets them independently via
    # nginx-security-headers.conf, and the AWS origin does too via
    # aws_cloudfront_response_headers_policy.security in aws/cloudfront.tf.
    # Keep all three copies of the values in step.
    #
    # Because Terraform cannot enforce this, CI asserts it from the outside
    # instead: tools/check_edge_headers.py parses the header values out of THIS
    # file and compares them against what csoh.org actually serves, and the
    # purge-cloudflare job in deploy.yml fails the deploy on any drift. So an
    # edit here still gets caught - it just has to be applied by hand in the
    # Cloudflare dashboard (or by dropping this block for one apply) first.
    ignore_changes = [rules]
  }
}

# =============================================================================
# Legacy redirects, issued at the edge so all three origins behave alike
# -----------------------------------------------------------------------------
# www -> apex, retired pages, the old /conc8/ CMS tree, and section
# directories. Rules evaluate top-to-bottom; redirect is terminating. Verify
# with curl after apply (see the cutover runbook in infra/README.md).
# =============================================================================
# A second ruleset, this time in the request-redirect phase. These rules look at
# the INCOMING request and send the browser a redirect before any origin is hit.
resource "cloudflare_ruleset" "redirects" {
  zone_id     = var.zone_id
  name        = "csoh-legacy-redirects"
  description = "301 redirects for the /csoh/ prefix and bare /index.php"
  kind        = "zone"
  # This phase runs early on the REQUEST and can issue redirects whose target is
  # computed from the request (hence "dynamic"), e.g. preserving the path.
  phase = "http_request_dynamic_redirect"

  # --- www.* and mta-sts.* -> apex (preserve path + query) ---
  # Rules are evaluated top-to-bottom; a redirect is "terminating" (it ends
  # processing and replies immediately), so order matters.
  rules {
    ref         = "www_to_apex"
    description = "www.csoh.org/* and mta-sts.csoh.org/* (except /.well-known/) -> csoh.org/*"
    # Match requests whose Host header is exactly www.csoh.org. In this
    # expression language "eq" means equals; the \" are escaped double-quotes
    # because the whole expression is itself a double-quoted string.
    #
    # mta-sts.csoh.org serves the whole site, because it points at the same
    # load balancer (dns_mail.tf), so search engines index its pages as copies.
    # Redirect everything there EXCEPT /.well-known/: mail servers read the
    # MTA-STS policy from that path, and RFC 8461 section 3.3 forbids them to
    # follow a redirect. Drop the exception and the policy stops existing, with
    # no error on our side. It shares this rule because the phase is full.
    expression = "http.host eq \"www.csoh.org\" or (http.host eq \"mta-sts.csoh.org\" and not starts_with(http.request.uri.path, \"/.well-known/\"))"
    action     = "redirect"
    enabled    = true
    action_parameters {
      # "from_value" describes a redirect whose destination is built dynamically.
      from_value {
        # HTTP 301 = permanent redirect (browsers/search engines remember it).
        status_code = 301
        # Keep any "?query=string" when redirecting.
        preserve_query_string = true
        # The destination URL, computed by an expression rather than hardcoded.
        target_url {
          # Build the destination from the PATH only, and hardcode the scheme
          # and host. Never derive it from the request's own scheme.
          #
          # The rule's expression matches http:// requests too, and this
          # dynamic-redirect phase runs BEFORE "Always Use HTTPS" (zone.tf). So
          # something like
          #   wildcard_replace(http.request.full_uri, "https://www.*", "https://$${1}")
          # does not match an http:// full_uri, returns it unchanged, and 301s
          # the request to itself forever, in cleartext, never reaching a
          # response that could carry HSTS. Check with
          # `curl -I http://www.csoh.org/about.html`: Location must be https.
          #
          # preserve_query_string above carries any "?query=string".
          expression = "concat(\"https://csoh.org\", http.request.uri.path)"
        }
      }
    }
  }

  # THIS PHASE IS FULL. It is capped at 10 rules on the Free plan, and
  # Cloudflare rejects the entire ruleset update at 11 with "exceeded the
  # maximum number of rules in the phase http_request_dynamic_redirect: N out
  # of 10 (50001)" - an atomic failure, so you find out at apply, not at plan.
  # A page that moves to a new address goes in the Bulk Redirect list
  # (cloudflare_list.page_moves, below this ruleset), which is account-scoped
  # and has its own quota. Use a rule here only for a pattern a list cannot
  # express, and merge rules that share a destination (as conc8_root does)
  # before adding one.

  # The bare PHP front-controller URLs (/index.php) are handled by conc8_root
  # below: same destination, same parameters, so no separate rule.

  # --- Retired career pages -> consolidated guide ---
  # Three entry-path pages whose content lives in
  # breaking-into-cloud-security.html. Their own files are not in the repo, so
  # without this rule the old addresses answer 404. The 301s live here because
  # only the edge sits in front of all three origins.
  rules {
    ref         = "retired_career_pages"
    description = "3 retired career pages -> breaking-into-cloud-security.html"
    # "in { ... }" is set membership: true if the path equals any listed value.
    # Members are space-separated, NOT comma-separated - a comma is a syntax
    # error in this expression language.
    expression = "http.request.uri.path in {\"/is-cloud-security-a-good-career.html\" \"/get-into-cloud-security-no-experience.html\" \"/help-desk-to-cloud-security.html\"}"
    action     = "redirect"
    enabled    = true
    action_parameters {
      from_value {
        status_code = 301
        # These pages never took query parameters; drop anything appended.
        preserve_query_string = false
        target_url { value = "https://csoh.org/breaking-into-cloud-security.html" }
      }
    }
  }

  # ---------------------------------------------------------------------------
  # Legacy Concrete CMS (/conc8/) - the bulk of the Search Console 404s
  # ---------------------------------------------------------------------------
  # The pre-static site ran Concrete CMS under /conc8/, whose front controller
  # put the page path after index.php (e.g. /conc8/index.php/blog/calendar).
  #
  # Google still has the whole tree, and its Search Console "Not found (404)"
  # report is where these URL shapes come from. The shapes, and what each rule
  # below covers:
  #
  #   /conc8/index.php/cloud-security-resources/<slug>   -> conc8_resources
  #   /conc8/index.php/resources/<slug>                  -> conc8_resources
  #   /conc8/index.php/blog/<slug>                        -> conc8_blog
  #   /conc8/index.php/kevin-mitnick                      -> conc8_mitnick
  #   /conc8, /conc8/, /conc8/index[.php] (+ query junk)  -> conc8_root
  #   /conc8/concrete/*                                   -> DELIBERATELY 404
  #
  # Two notes on what is NOT redirected:
  #
  #   - /conc8/concrete/* is Concrete's own installed source tree: vendor/,
  #     src/, themes/, and browsable directory listings. Google indexed some
  #     of them, including a stray error_log. None of it was ever content, none of
  #     it has a successor, and a 404 is the correct, honest answer.
  #   - /cdn-cgi/l/email-protection is a Cloudflare Email Obfuscation artifact,
  #     not our URL. Nothing to do.
  #
  # Every rule sets preserve_query_string = false on purpose. Many of those URLs
  # carry CMS pagination junk (?ccm_paging_p_b2968=3&ccm_order_by_b2968=RAND(
  # 1633498375)&...) because the CMS re-seeded RAND() on every render and so
  # minted a new URL each time Googlebot looked. Carrying
  # those params through the redirect would rebuild the same infinite crawl
  # space on the new URLs.
  # ---------------------------------------------------------------------------

  # Exact 1:1 match - the old Mitnick page still exists at a new path.
  rules {
    ref         = "conc8_mitnick"
    description = "/conc8/index.php/kevin-mitnick -> /kevin-mitnick.html"
    expression  = "http.request.uri.path eq \"/conc8/index.php/kevin-mitnick\""
    action      = "redirect"
    enabled     = true
    action_parameters {
      from_value {
        status_code           = 301
        preserve_query_string = false
        target_url { value = "https://csoh.org/kevin-mitnick.html" }
      }
    }
  }

  # 108 per-resource CMS pages. Each was a standalone page for one tool or link;
  # that content lives as cards on the resource category pages
  # (resources-<category>.html), and resources.html is the hub that links to
  # each of them, so it is the genuine successor rather than a stand-in. Not a
  # soft-404 pattern: the destination leads to what the old URL described.
  rules {
    ref         = "conc8_resources"
    description = "/conc8/index.php/{cloud-security-,}resources/* -> /resources.html"
    expression  = "starts_with(http.request.uri.path, \"/conc8/index.php/cloud-security-resources\") or starts_with(http.request.uri.path, \"/conc8/index.php/resources\")"
    action      = "redirect"
    enabled     = true
    action_parameters {
      from_value {
        status_code           = 301
        preserve_query_string = false
        target_url { value = "https://csoh.org/resources.html" }
      }
    }
  }

  # The old blog tree: /blog/calendar, /blog/presentations,
  # /blog/open-session-summaries, /blog/topic/207/podcasts. infra/README.md's
  # cutover step 4 verifies this one with curl.
  rules {
    ref         = "conc8_blog"
    description = "/conc8/index.php/blog/* -> /news.html"
    expression  = "starts_with(http.request.uri.path, \"/conc8/index.php/blog\")"
    action      = "redirect"
    enabled     = true
    action_parameters {
      from_value {
        status_code           = 301
        preserve_query_string = false
        target_url { value = "https://csoh.org/news.html" }
      }
    }
  }

  # The old CMS root and its front-controller spellings -> the new home page.
  # Matched by exact path (not a /conc8 prefix) so that /conc8/concrete/* falls
  # through to a 404 as described above. Query strings are ignored by an
  # http.request.uri.path test, so this one rule absorbs all 55 RAND() variants.
  # The bare /index.php and /index.php/ spellings share it: same destination,
  # status code and query-string handling, so they cost no extra rule slot.
  rules {
    ref         = "conc8_root"
    description = "/conc8 root + bare /index.php front-controller spellings -> home"
    expression  = "http.request.uri.path in {\"/conc8\" \"/conc8/\" \"/conc8/index\" \"/conc8/index.php\" \"/conc8/index.php/\" \"/index.php\" \"/index.php/\"}"
    action      = "redirect"
    enabled     = true
    action_parameters {
      from_value {
        status_code           = 301
        preserve_query_string = false
        target_url { value = "https://csoh.org/" }
      }
    }
  }

  # ---------------------------------------------------------------------------
  # Section directories -> their index page
  # ---------------------------------------------------------------------------
  # The site is flat files, so /meetings/ has no index document, and a section
  # directory would be a dead URL: the kind people type, link, and guess.
  # Without a rule here every origin answers 404 for a directory path. The
  # object stores hold no such key, and nginx.conf is written to answer the
  # same way ("Directories are not pages"), so the status does not depend on
  # which origin caught the request.
  #
  # The rules below cover meetings/, breaches/, portfolio/ and homelab/.
  # howto/ and breaches/beginner/ have none, and this phase has no room for
  # another rule (see the note above).
  #
  # They are separate rules rather than one wildcard_replace, because
  # only meetings/ follows the <dir>.html pattern. The targets come from
  # active_href_for() in tools/sync_chrome.py, which is the existing source of
  # truth for "which top-level page owns this subdirectory" - keep them in step.
  #
  # Each rule covers the bare and trailing-slash spellings both.
  rules {
    ref         = "dir_meetings"
    description = "/meetings[/] -> /meetings.html"
    expression  = "http.request.uri.path in {\"/meetings\" \"/meetings/\"}"
    action      = "redirect"
    enabled     = true
    action_parameters {
      from_value {
        status_code           = 301
        preserve_query_string = false
        target_url { value = "https://csoh.org/meetings.html" }
      }
    }
  }

  rules {
    ref         = "dir_breaches"
    description = "/breaches[/] -> /breach-timeline.html"
    expression  = "http.request.uri.path in {\"/breaches\" \"/breaches/\"}"
    action      = "redirect"
    enabled     = true
    action_parameters {
      from_value {
        status_code           = 301
        preserve_query_string = false
        target_url { value = "https://csoh.org/breach-timeline.html" }
      }
    }
  }

  rules {
    ref         = "dir_portfolio"
    description = "/portfolio[/] -> /cloud-security-portfolio-projects.html"
    expression  = "http.request.uri.path in {\"/portfolio\" \"/portfolio/\"}"
    action      = "redirect"
    enabled     = true
    action_parameters {
      from_value {
        status_code           = 301
        preserve_query_string = false
        target_url { value = "https://csoh.org/cloud-security-portfolio-projects.html" }
      }
    }
  }

  rules {
    ref         = "dir_homelab"
    description = "/homelab[/] -> /cloud-security-home-lab.html"
    expression  = "http.request.uri.path in {\"/homelab\" \"/homelab/\"}"
    action      = "redirect"
    enabled     = true
    action_parameters {
      from_value {
        status_code           = 301
        preserve_query_string = false
        target_url { value = "https://csoh.org/cloud-security-home-lab.html" }
      }
    }
  }
}

# =============================================================================
# Page moves - one renamed page per list item (Bulk Redirects)
# -----------------------------------------------------------------------------
# The dynamic-redirect ruleset above is at its 10-rule cap, so a page that
# changes address gets a line in this list instead. Bulk Redirects are a
# different product with their own quota: on the Free plan, 5 lists, 15 rules
# and 10,000 URL redirects per ACCOUNT. One list and one rule serve every
# future rename, so adding a move never needs another rule.
#
# Both resources are account-scoped, like the load balancer pool. That is why
# they take account_id, and why the token needs two ACCOUNT permissions the
# zone-scoped rulesets above do not: Account Filter Lists (Edit) for the list,
# and Bulk URL Redirects (Edit) for the rule that reads it. Without them the
# apply fails on these two resources only.
#
# Order at the edge: Single Redirects (the ruleset above) run first, Bulk
# Redirects later. If both match a request, the single redirect wins, so never
# list a source here that a rule above already matches.
#
# Verify after apply. The first must answer 301 with the new address in
# `location`, the second 200:
#   curl -sI https://csoh.org/cloud-breach-year-in-review-2026-h1.html | grep -iE '^(HTTP|location)'
#   curl -sI https://csoh.org/cloud-breach-year-in-review-2026.html    | head -1
# =============================================================================
# A list is a named set of values that rule expressions can test against. Kind
# "redirect" makes each item a source/target pair.
resource "cloudflare_list" "page_moves" {
  account_id = var.account_id
  # Letters, digits and underscores only: the rule below refers to the list as
  # $csoh_page_moves, and that reference is an identifier, not a string.
  name        = "csoh_page_moves"
  description = "Old page addresses and where each page lives now"
  kind        = "redirect"

  # The 2026 year review was published at a "-h1" address while the year was
  # still running. The complete review lives at the address without the suffix.
  item {
    value {
      redirect {
        # No scheme on the source: Cloudflare then matches http and https alike.
        # A source cannot carry a query string.
        source_url = "csoh.org/cloud-breach-year-in-review-2026-h1.html"
        target_url = "https://csoh.org/cloud-breach-year-in-review-2026.html"
        # 301 = moved permanently, so search engines transfer the old address's
        # standing to the new one.
        status_code = 301
        # In the v4 provider these four switches are the strings "enabled" and
        # "disabled", not booleans. All off: match this exact host and path,
        # and send every visitor to the one target with no query string carried.
        include_subdomains    = "disabled"
        subpath_matching      = "disabled"
        preserve_query_string = "disabled"
        preserve_path_suffix  = "disabled"
      }
    }
    comment = "2026 year review: provisional address to permanent one"
  }
}

# A list does nothing until a rule reads it. This ruleset holds that rule. An
# account has exactly one root ruleset per phase, so if a Bulk Redirect rule was
# ever created in the dashboard, import that ruleset before applying; creating
# a second one is rejected.
resource "cloudflare_ruleset" "page_moves" {
  account_id  = var.account_id
  name        = "csoh-page-moves"
  description = "301 each address in the csoh_page_moves list to its new page"
  # "root" is the account-level entry point for a phase (the zone rulesets
  # above use kind "zone").
  kind = "root"
  # The Bulk Redirects phase. Not the same phase as http_request_dynamic_redirect.
  phase = "http_request_redirect"

  rules {
    ref         = "page_moves"
    description = "Redirect any address listed in csoh_page_moves"
    # full_uri is scheme + host + path + query. "in $name" is list membership.
    expression = "http.request.full_uri in $csoh_page_moves"
    action     = "redirect"
    enabled    = true
    action_parameters {
      # from_list looks the request up in the list and uses that item's target.
      # The key must be the same field the expression tests.
      from_list {
        name = cloudflare_list.page_moves.name
        key  = "http.request.full_uri"
      }
    }
  }
}

# =============================================================================
# Cache rules - uniform caching across all three origins
# -----------------------------------------------------------------------------
# The object-storage origins (S3, Azure) don't emit the Cache-Control headers
# the nginx container (the GCP origin) does, so we set caching at the edge
# instead, the same for all three. edge_ttl controls Cloudflare's cache;
# browser_ttl sets the Cache-Control max-age sent to the client. Mirrors the
# nginx tiers: search.html 60s, HTML/XML 1h, assets 1y. A last rule turns
# caching off for qa.csoh.org.
# =============================================================================
# The cache ruleset, in the cache-settings phase. These rules decide how long
# each kind of file is cached, at Cloudflare's edge AND in the visitor's
# browser.
resource "cloudflare_ruleset" "cache" {
  zone_id     = var.zone_id
  name        = "csoh-cache"
  description = "Edge + browser cache tiers (mirrors nginx Cache-Control)"
  kind        = "zone"
  # This phase runs on the request and lets us override caching behavior before
  # Cloudflare decides whether to serve from cache or fetch from an origin.
  phase = "http_request_cache_settings"

  # Tier 1: the search page. It must stay fresh, so cache it only briefly.
  rules {
    ref         = "cache_search_html"
    description = "search.html - effectively uncached (60s)"
    # Match exactly the /search.html path, on a production hostname. See the
    # QA rule at the bottom of this ruleset for why every tier here carries
    # that host exclusion.
    expression = "http.request.uri.path eq \"/search.html\" and http.host ne \"qa.${var.zone_name}\""
    # This action sets the caching rules carried in action_parameters below.
    action  = "set_cache_settings"
    enabled = true
    action_parameters {
      # Allow this response to be cached at all.
      cache = true
      # "edge_ttl" = how long Cloudflare's edge servers keep the cached copy.
      edge_ttl {
        # "override_origin" = ignore whatever Cache-Control the origin sent and
        # use our "default" instead. Needed because S3/Azure don't send the
        # Cache-Control values the nginx origin does.
        mode = "override_origin"
        # TTL ("time to live") in seconds: 60s = 1 minute.
        default = 60
      }
      # "browser_ttl" = the max-age Cloudflare puts in Cache-Control for the
      # visitor's browser. Same 60s short window here.
      browser_ttl {
        mode    = "override_origin"
        default = 60
      }
    }
  }

  # Tier 2: static assets (CSS/JS/images). These rarely change and are safe to
  # cache for a very long time.
  rules {
    ref         = "cache_assets_immutable"
    description = "CSS/JS/images - 1 year immutable"
    # Match by file extension. "in { ... }" tests whether the URL's extension is
    # one of the listed values (space-separated set).
    expression = "http.request.uri.path.extension in {\"css\" \"js\" \"png\" \"jpg\" \"jpeg\" \"gif\" \"webp\" \"svg\" \"ico\"} and http.host ne \"qa.${var.zone_name}\""
    action     = "set_cache_settings"
    enabled    = true
    action_parameters {
      cache = true
      edge_ttl {
        mode = "override_origin"
        # 31536000 seconds = 365 days (1 year).
        default = 31536000
      }
      browser_ttl {
        mode    = "override_origin"
        default = 31536000
      }
    }
  }

  # Tier 3: pages and text documents. These change more often than assets, so
  # cache for a moderate window.
  rules {
    ref         = "cache_html_xml_short"
    description = "HTML/XML/JSON/TXT + extensionless pages - 1 hour, revalidate"
    # Match by extension, PLUS the extensionless cases. That last part matters:
    # http.request.uri.path.extension is empty for "/" and for any clean URL
    # like "/about". Without the extensionless tests those match no cache rule,
    # fall through to Cloudflare's default, which does NOT cache HTML, and
    # return cf-cache-status: DYNAMIC, sending every home-page request to an
    # origin. "json" and "txt" cover /search-index.json, the largest file on
    # the site, which /search.html fetches each time a visitor opens it.
    #
    # ends_with() and eq are plain string functions, not regex - the zone is on
    # a Cloudflare plan without regex support in rule expressions, so `matches`
    # is not available here.
    #
    # The trailing "and path ne /search.html" is load-bearing. Cache rules apply
    # the LAST matching rule, not the first, so without it this rule would
    # override the 60-second search.html rule above it and serve search.html
    # with max-age=3600. The exclusion makes the outcome independent of rule
    # ordering.
    #
    # Parentheses are required: `and` binds tighter than `or`, so without them
    # the exclusion would attach only to the last `or` branch.
    expression = "(http.request.uri.path.extension in {\"html\" \"xml\" \"json\" \"txt\"} or http.request.uri.path.extension eq \"\" or ends_with(http.request.uri.path, \"/\")) and http.request.uri.path ne \"/search.html\" and http.host ne \"qa.${var.zone_name}\""
    action     = "set_cache_settings"
    enabled    = true
    action_parameters {
      cache = true
      edge_ttl {
        mode = "override_origin"
        # 3600 seconds = 1 hour.
        default = 3600
      }
      browser_ttl {
        mode    = "override_origin"
        default = 3600
      }
    }
  }

  # QA: never cache anything on qa.csoh.org.
  #
  # Without this, tier 3 above would hold a QA page at the edge for an hour,
  # which makes the environment useless for its one job - you push a fix, reload,
  # and see the old page with no indication why. QA traffic is a handful of
  # requests from a handful of people, so there is nothing to gain by caching it.
  #
  # ON PLACEMENT: cache rules apply the LAST matching rule, not the first (see
  # the search.html exclusion in tier 3). So this does NOT rely on sitting at
  # the bottom. Every tier above carries `and http.host ne "qa.csoh.org"`,
  # which makes their match sets DISJOINT from this one: no request can
  # satisfy both a tier rule and this rule, so which one comes last stops
  # mattering. Moving this block, or inserting a fourth tier below it, cannot
  # break QA caching. Prefer that shape over a carefully ordered list;
  # ordering is a comment that does not run.
  rules {
    ref         = "cache_qa_bypass"
    description = "qa.csoh.org - bypass cache entirely"
    expression  = "http.host eq \"qa.${var.zone_name}\""
    action      = "set_cache_settings"
    enabled     = true
    action_parameters {
      # false = do not cache this response at the edge at all, and do not serve
      # it from cache. Every QA request reaches the Cloud Run QA service.
      cache = false
    }
  }
}

# (There is deliberately no `http_request_origin` ruleset here. Routing
# qa.csoh.org to the QA Cloud Run service needs the Host header rewritten, and
# an Origin Rule is the natural way to do that - but Host Header Override is a
# PAID-PLAN feature, and this zone is on Free. Terraform reports it as
# `not entitled to use the HostHeader override` at apply time, not at plan time,
# so the config validates and plans cleanly right up until it fails. The rewrite
# is done by a Worker instead; see qa.tf.)
