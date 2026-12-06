#!/bin/sh
# Entry point of the runner image (packet 015). It makes a new NSS database in the temporary
# HOME that trusts only the throwaway CA of the run, then starts Playwright. Chromium on Linux
# reads its trust anchors from $HOME/.pki/nssdb. The certificate check stays on.
set -eu

: "${PM_E2E_BASE_URL:?PM_E2E_BASE_URL is not set. Run make e2e-dev.}"
ca_file=/run/pm-e2e/ca.pem
[ -r "$ca_file" ] || { echo "run-tests.sh: $ca_file is missing. Run make e2e-dev." >&2; exit 64; }

database="$HOME/.pki/nssdb"
mkdir -p "$database"
certutil -N -d "sql:$database" --empty-password
certutil -A -d "sql:$database" -n pm-app-e2e-throwaway-ca -t "C,," -i "$ca_file"

exec /e2e/node_modules/.bin/playwright test "$@"
