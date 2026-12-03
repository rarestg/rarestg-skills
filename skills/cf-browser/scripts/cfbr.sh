#!/usr/bin/env bash
# cfbr.sh — Thin wrapper around the Cloudflare Browser Run REST API (Quick Actions).
# Usage:
#   cfbr.sh <endpoint> '<json_body>'                    POST; prints the JSON response
#   cfbr.sh screenshot|pdf '<json_body>' [outfile]      POST; writes the binary to outfile
#   cfbr.sh crawl/<job_id>[?query]                      GET (no body); crawl job status/results
# Example: cfbr.sh markdown '{"url":"https://example.com"}'
#
# Requires CF_ACCOUNT_ID and CF_API_TOKEN (or Wrangler's CLOUDFLARE_ACCOUNT_ID and
# CLOUDFLARE_API_TOKEN). HTTP errors exit non-zero and print the error body.

set -euo pipefail

usage="Usage: cfbr.sh <endpoint> ['<json_body>'] [outfile]"
endpoint="${1:?$usage}"
body="${2:-}"

account="${CF_ACCOUNT_ID:-${CLOUDFLARE_ACCOUNT_ID:-}}"
token="${CF_API_TOKEN:-${CLOUDFLARE_API_TOKEN:-}}"
: "${account:?Set CF_ACCOUNT_ID (or CLOUDFLARE_ACCOUNT_ID)}"
: "${token:?Set CF_API_TOKEN (or CLOUDFLARE_API_TOKEN)}"

url="https://api.cloudflare.com/client/v4/accounts/$account/browser-run/$endpoint"
auth=(-H "Authorization: Bearer $token")

if [ -z "$body" ]; then
  # No body: GET, used to poll crawl jobs (crawl/<job_id>).
  curl -sS --fail-with-body "${auth[@]}" "$url"
  exit
fi

case "$endpoint" in
  screenshot | pdf)
    # Binary endpoints return raw bytes. Download to a temp file next to the
    # destination and move it into place only on success, so a failed request
    # (whose body is a JSON error) never touches an existing file.
    if [ "$endpoint" = pdf ]; then default_out=output.pdf; else default_out=screenshot.png; fi
    outfile="${3:-$default_out}"
    tmp="$(mktemp "$(dirname "$outfile")/.cfbr.XXXXXX")"
    trap 'rm -f "$tmp"' EXIT
    if ! curl -sS --fail-with-body -X POST "$url" "${auth[@]}" \
      -H "Content-Type: application/json" -d "$body" --output "$tmp"; then
      echo "cfbr.sh: $endpoint request failed:" >&2
      cat "$tmp" >&2
      echo >&2
      exit 1
    fi
    mv "$tmp" "$outfile"
    echo "$outfile"
    ;;
  *)
    curl -sS --fail-with-body -X POST "$url" "${auth[@]}" \
      -H "Content-Type: application/json" -d "$body"
    ;;
esac
