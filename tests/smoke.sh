#!/usr/bin/env bash
# UbeROS Layer-1 curl smoke test (WP-15).
# Verifies the single-ingress proxy routes to every backend and that S1 health
# holds. Intended for CI and quick local checks; the browser criteria (S2-S6)
# are covered by the Playwright suite in ./acceptance.
set -euo pipefail

PORT="${UBEROS_PORT:-8080}"
BASE="http://localhost:${PORT}"
fail=0

# Secure-by-default stacks (UBEROS_AUTH=basic) challenge unauthenticated
# requests with 401. Use env credentials when provided, else the
# installer-generated config/.initial-credentials, so the same smoke
# passes against both auth-off (local dev) and auth-on (default) stacks.
SMOKE_USER="${UBEROS_SMOKE_USER:-}"
SMOKE_PASS="${UBEROS_SMOKE_PASS:-}"
if [ -z "${SMOKE_USER}" ] && [ -f "config/.initial-credentials" ]; then
  SMOKE_USER="$(grep '^user: ' config/.initial-credentials | head -n1 | cut -d' ' -f2)"
  SMOKE_PASS="$(grep '^password: ' config/.initial-credentials | head -n1 | cut -d' ' -f2)"
fi
CURL_AUTH=()
if [ -n "${SMOKE_USER}" ] && [ -n "${SMOKE_PASS}" ]; then
  CURL_AUTH=(-u "${SMOKE_USER}:${SMOKE_PASS}")
fi

echo "== S1: service health =="
# Health can lag container start (start_period); poll briefly before failing.
for _ in $(seq 1 15); do
  if ! docker compose ps --format '{{.Service}}={{.Health}}' | grep -vq '=healthy'; then
    break
  fi
  sleep 2
done
docker compose ps --format '{{.Service}} -> {{.Health}}'
if docker compose ps --format '{{.Service}}={{.Health}}' | grep -q '=[^h]'; then
  echo "ERROR: at least one service is not healthy" >&2
  fail=1
fi

# route -> expected acceptable HTTP status codes (space separated)
check() {
  local path="$1"; shift
  local code
  code="$(curl -s ${CURL_AUTH[@]+"${CURL_AUTH[@]}"} -o /dev/null -w '%{http_code}' "${BASE}${path}")"
  for expected in "$@"; do
    if [[ "${code}" == "${expected}" ]]; then
      echo "OK   ${path} -> ${code}"
      return 0
    fi
  done
  echo "FAIL ${path} -> ${code} (expected: $*)" >&2
  fail=1
}

echo "== proxy routing =="
check /healthz 200
check / 200
check /gzweb/ 200
check /sim/turtlesim/novnc/ 200
check /terminal/ 200
check /editor/ 200 302

if [ "${#CURL_AUTH[@]}" -ne 0 ]; then
  anon_code="$(curl -s -o /dev/null -w '%{http_code}' "${BASE}/")"
  if [[ "${anon_code}" == "401" ]]; then
    echo "OK   / unauthenticated -> 401 (expected 401 when auth is on)"
  else
    echo "FAIL / unauthenticated -> ${anon_code} (expected 401 when auth is on)" >&2
    fail=1
  fi
fi

if [[ "${fail}" -ne 0 ]]; then
  echo "SMOKE FAILED" >&2
  exit 1
fi
echo "SMOKE OK"
