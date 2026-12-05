#!/usr/bin/env bash
#
# Shared helpers for the docs generation scripts.
#
# `latest_release_tag` resolves the newest release tag of a GitHub repo without
# relying on the rate-limited REST API: the `/releases/latest` web endpoint
# redirects to `/releases/tag/<tag>`, which works unauthenticated. The API is
# only a fallback, and it is authenticated when GITHUB_TOKEN/GH_TOKEN is set.

latest_release_tag() {
  local repo="$1"
  local url
  url="$(curl -fsSL -o /dev/null -w '%{url_effective}' \
    "https://github.com/$repo/releases/latest" 2>/dev/null || true)"
  case "$url" in
    *"/releases/tag/"*)
      printf '%s\n' "${url##*releases/tag/}"
      return 0
      ;;
  esac

  local token="${GITHUB_TOKEN:-${GH_TOKEN:-}}"
  local auth=()
  if [[ -n "$token" ]]; then
    auth=(-H "Authorization: Bearer $token")
  fi
  curl -fsSL \
    -H 'User-Agent: prima-docs' \
    -H 'Accept: application/vnd.github+json' \
    "${auth[@]}" \
    "https://api.github.com/repos/$repo/releases/latest" \
    | python3 -c 'import json,sys; print(json.load(sys.stdin)["tag_name"])'
}
