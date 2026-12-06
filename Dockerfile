# The container for the GCP (Cloud Run) origin: nginx serving the static site.
#
# Two stages. The first selects the public files; the second is the image that
# ships. Only the second stage's layers are pushed, so a file the first stage
# drops is not in the shipped image at all, not even in a lower layer where it
# could be extracted.
#
# THE BASE IMAGE is pinned to a tag and a digest. The tag says which release
# line we follow. The digest makes the build reproducible and tamper-evident:
# a tag can be re-pointed at different bytes, a digest cannot.
#
# Follow a tag that is still being rebuilt. The official image installs nginx
# from nginx.org's own package repository and does not leave that repository
# configured, so the `apk upgrade` below patches Alpine's packages and never
# nginx itself. A newer nginx only ever arrives as a newer base image.
# Dependabot watches both FROM lines (.github/dependabot.yml) and opens a pull
# request when the tag's digest moves; keep the two lines identical.
#
# The -slim variant leaves out the optional modules (XSLT, GeoIP, image
# filter, njs) and the libraries they pull in. nginx.conf loads none of them,
# and a library that is not in the image cannot need a CVE waiver.
#
# To update by hand:
#   docker buildx imagetools inspect nginx:1.31-alpine-slim   # prints the digest

# -----------------------------------------------------------------------------
# Stage 1: select the public files
# -----------------------------------------------------------------------------
# tools/stage_site.sh applies tools/site-publish.filter, the same script and
# the same filter that build the upload for the S3 and Azure origins. So one
# file decides what is public on all three origins. The script also refuses to
# continue if a secret-shaped file reached the output.
FROM nginx:1.31-alpine-slim@sha256:c293b28729906d97fa5302fce3bd79bd27a3ea9a5d9604e21c6ff0ebf14549fc AS public
RUN apk add --no-cache bash rsync
# .dockerignore keeps secrets, git metadata and bulk out of this COPY. It is a
# guard on the build context, not the definition of what is published.
COPY . /src
RUN /src/tools/stage_site.sh /public

# -----------------------------------------------------------------------------
# Stage 2: the image that ships
# -----------------------------------------------------------------------------
FROM nginx:1.31-alpine-slim@sha256:c293b28729906d97fa5302fce3bd79bd27a3ea9a5d9604e21c6ff0ebf14549fc

# Refresh Alpine's packages on top of the pinned base. The digest fixes the
# starting bytes; the packages inside it age, and this picks up their security
# fixes. Trivy scans the result in CI and fails the deploy on a fixable HIGH
# or CRITICAL finding.
RUN apk upgrade --no-cache

# nginx.conf holds the routing, caching and request-time deny rules. The
# security headers live in their own file so every location can `include`
# them: a location with any add_header of its own drops the ones it would
# otherwise inherit.
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY nginx-security-headers.conf /etc/nginx/conf.d/security-headers.conf

# Remove the pages the base image ships (its welcome page and 50x.html), so
# the document root holds exactly what stage 1 selected.
RUN rm -rf /usr/share/nginx/html/*
COPY --from=public /public/ /usr/share/nginx/html/

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
