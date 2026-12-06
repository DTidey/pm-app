#!/bin/sh
# Development proxy start-up check (packet 015). PM_DEV_HTTPS_PORT goes into the listen line and
# names the port of the Dex issuer, so it must be one plain port from 1 to 65535 with no leading
# zero. Compose already refuses a range or other text in the `target` of the port. This check
# also refuses 0, 65536 and a leading zero, which Compose accepts.
set -eu

port="${PM_DEV_HTTPS_PORT:-}"
case "$port" in
    "" | *[!0-9]* | 0*)
        echo "$0: PM_DEV_HTTPS_PORT must be a port from 1 to 65535, for example 8443." >&2
        exit 1
        ;;
esac
if [ "${#port}" -gt 5 ] || [ "$port" -gt 65535 ]; then
    echo "$0: PM_DEV_HTTPS_PORT must be a port from 1 to 65535, for example 8443." >&2
    exit 1
fi
