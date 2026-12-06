#!/bin/sh
# Entry point of the runner image (packet 015). It makes a new NSS database in the temporary
# HOME that trusts only the throwaway CA of the run, starts the TCP pass-through to the proxy on
# the e2e network, then starts Playwright. Chromium on Linux reads its trust anchors from
# $HOME/.pki/nssdb. The certificate check stays on.
set -eu

: "${PM_E2E_BASE_URL:?PM_E2E_BASE_URL is not set. Run make e2e-dev.}"
: "${PM_E2E_PORT:?PM_E2E_PORT is not set. Run make e2e-dev.}"
: "${PM_E2E_PROXY_HOST:?PM_E2E_PROXY_HOST is not set. Run make e2e-dev.}"
ca_file=/run/pm-e2e/ca.pem
[ -r "$ca_file" ] || { echo "run-tests.sh: $ca_file is missing. Run make e2e-dev." >&2; exit 64; }

database="$HOME/.pki/nssdb"
mkdir -p "$database"
certutil -N -d "sql:$database" --empty-password
certutil -A -d "sql:$database" -n pm-app-e2e-throwaway-ca -t "C,," -i "$ca_file"

node /e2e/forward.mjs "$PM_E2E_PORT" "$PM_E2E_PROXY_HOST" &
# Wait until the pass-through accepts connections: at most 100 checks.
attempts=0
until node -e "require('node:net').connect($PM_E2E_PORT, '127.0.0.1')
    .on('connect', () => process.exit(0)).on('error', () => process.exit(1))"; do
    attempts=$((attempts + 1))
    [ "$attempts" -lt 100 ] || { echo "run-tests.sh: the pass-through did not start." >&2; exit 1; }
    sleep 0.1
done

/e2e/node_modules/.bin/playwright test "$@"
