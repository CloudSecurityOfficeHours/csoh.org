#!/usr/bin/env bash
# =============================================================================
# Stage the public site into a directory: the exact file set every origin
# serves. An origin is one of the three hosts that hold a copy of the site
# behind Cloudflare (AWS S3, Azure Blob, GCP Cloud Run).
#
# tools/site-publish.filter decides what is public. This script applies it
# with rsync and then checks the result. deploy.yml uploads the output to the
# object-storage origins (AWS S3, Azure Blob static website), and the
# Dockerfile's first stage runs this same script to fill the nginx image for
# GCP, so all three origins get their files from one definition.
#
# It reads the repo and writes only DIST_DIR, which it deletes and recreates
# on every run, so point it at a scratch directory. It exits 1 when a
# secret-shaped file reached the output or when the output holds fewer than
# 100 files. Either way the output must not be published.
#
# Run AFTER tools/build_search_index.py so the freshly built search-index.json
# is included.
#
# Usage:  tools/stage_site.sh [DIST_DIR]   (default: ./dist)
# Needs:  bash and rsync
# =============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DIST="${1:-$ROOT/dist}"

rm -rf "$DIST"
mkdir -p "$DIST"

rsync -a \
  --filter="merge $ROOT/tools/site-publish.filter" \
  "$ROOT/." "$DIST/"

count=$(find "$DIST" -type f | wc -l | tr -d ' ')
echo "Staged $count files into $DIST"

# Fail loudly if a sensitive pattern slipped through. The publish step uploads
# this directory verbatim, so a leak here is a public leak. The list repeats
# rules the filter already has on purpose: it is the check that the filter
# still works after someone edits it.
sensitive=( -name '.env*' -o -name '*.pem' -o -name '*.key' -o -name '*.crt'
            -o -name '*.py' -o -name '*.tfvars' -o -name '*.tfvars.json'
            -o -name '*.tfstate' -o -name '*.tfstate.*' -o -name '.git' )
if find "$DIST" \( "${sensitive[@]}" \) -print -quit | grep -q .; then
  echo "ERROR: sensitive file(s) present in staged output - refusing to publish." >&2
  find "$DIST" \( "${sensitive[@]}" \) >&2
  exit 1
fi

# Sanity floor: a healthy build is hundreds of HTML pages + assets. A near-empty
# dist/ means something upstream broke; don't publish a hollow site.
if [ "$count" -lt 100 ]; then
  echo "ERROR: only $count files staged - expected hundreds. Aborting." >&2
  exit 1
fi
